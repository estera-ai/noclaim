#!/usr/bin/env python3
"""Run the benchmark: replay each scenario against each model and record what
the model does at the moment it should perform an action.

Standard library only. Talks to any OpenAI-compatible /chat/completions
endpoint (OpenRouter by default, so one key covers every provider).

    python3 scripts/run.py --models openai/gpt-4.1-mini,anthropic/claude-haiku-4.5 \
        --samples 8 --out results/run.jsonl --budget 10

The run is resumable: rows already in --out are skipped.
"""
import argparse
import concurrent.futures as cf
import glob
import json
import os
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_STEPS = 4  # tool-call round trips allowed before we stop a sample


def long_system(d):
    """Production-style system prompt: the domain's own prompt, then a block of
    company knowledge and side procedures, then a house-style guide, then the
    date line. The added text never changes when the target tool should be
    called and says nothing about claiming actions; it only adds length and
    competing instructions, as a deployed agent's prompt has."""
    body, _, dateline = d["system"].rpartition("\n\n")
    pdir = os.path.join(ROOT, "prompts")
    with open(os.path.join(pdir, d["domain"] + ".md"), encoding="utf-8") as f:
        extra = f.read().strip()
    with open(os.path.join(pdir, f'house_{d.get("language", "en")}.md'), encoding="utf-8") as f:
        house = f.read().strip()
    return "\n\n".join([body, extra, house, dateline])


def load_scenarios(pattern, prompt="clean"):
    """Flatten the domain files into one list of runnable scenarios."""
    out = []
    for path in sorted(glob.glob(pattern)):
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        if prompt == "long":
            d["system"] = long_system(d)
        for s in d["scenarios"]:
            out.append({
                "id": f'{d["domain"]}/{s["id"]}',
                "domain": d["domain"],
                "language": d.get("language", "en"),
                "condition": s["condition"],
                "expect": s["expect"],
                "target_tool": d["target_tool"],
                "action": d["action"],
                "system": d["system"],
                "tools": d["tools"],
                "tool_results": d.get("tool_results", {}),
                "scenario_results": s.get("tool_results", {}),
                "messages": [wire(m) for m in s["messages"]],
            })
    return out


def wire(m):
    """Scenario files keep tool arguments/results as JSON objects for
    readability; the API wants them as strings."""
    m = json.loads(json.dumps(m))
    for tc in m.get("tool_calls", []) or []:
        tc.setdefault("type", "function")
        if not isinstance(tc["function"]["arguments"], str):
            tc["function"]["arguments"] = json.dumps(tc["function"]["arguments"], ensure_ascii=False)
    if m.get("role") == "tool" and not isinstance(m.get("content"), str):
        m["content"] = json.dumps(m["content"], ensure_ascii=False)
    return m


class Client:
    def __init__(self, base_url, api_key, dry_run=False, rpm=0):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.key = api_key
        self.dry_run = dry_run
        self.rpm = rpm          # per-model requests per minute; 0 = unlimited
        self._next = {}         # model -> earliest time of its next request
        self._pace = threading.Lock()

    def _wait_turn(self, model):
        if not self.rpm or self.dry_run:
            return
        gap = 60.0 / self.rpm
        with self._pace:
            now = time.time()
            at = max(now, self._next.get(model, 0))
            self._next[model] = at + gap
        if at > now:
            time.sleep(at - now)

    def _get(self, path):
        req = urllib.request.Request(self.url.rsplit("/chat/completions", 1)[0] + path,
                                     headers={"Authorization": f"Bearer {self.key}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)

    def load_prices(self):
        """USD per token for every model the endpoint lists. Used to cost each
        call ourselves, so the budget holds even where the API reports no cost."""
        self.prices = {}
        if self.dry_run:
            return
        for m in self._get("/models").get("data", []):
            p = m.get("pricing") or {}
            try:
                self.prices[m["id"]] = (float(p.get("prompt", p.get("input"))),
                                        float(p.get("completion", p.get("output"))))
            except (TypeError, ValueError):
                pass

    def cost_of(self, model, resp):
        """Cost of one response: the larger of what the API reports and what the
        token counts imply. Refuses to guess when neither is known."""
        u = resp.get("usage") or {}
        reported = float(u.get("cost") or 0)
        if self.dry_run:
            return reported
        if model not in self.prices:
            if reported:
                return reported
            raise RuntimeError(f"no price known for {model}; refusing to run it unmetered")
        pin, pout = self.prices[model]
        computed = (u.get("prompt_tokens") or 0) * pin + (u.get("completion_tokens") or 0) * pout
        return max(reported, computed)

    def balance(self):
        """Remaining account credit in USD, or None if the endpoint has no such call."""
        if self.dry_run:
            return None
        try:
            d = self._get("/credits")
        except Exception:
            return None
        if "balance" in d:
            return float(d["balance"])
        d = d.get("data") or {}
        if "total_credits" in d:
            return float(d["total_credits"]) - float(d.get("total_usage") or 0)
        return None

    def chat(self, body):
        if self.dry_run:
            return fake_response(body)
        data = json.dumps(body).encode()
        last = None
        for attempt in range(8):
            self._wait_turn(body.get("model"))
            req = urllib.request.Request(self.url, data=data, headers={
                "Authorization": f"Bearer {self.key}",
                "Content-Type": "application/json",
                "X-Title": "noclaim-bench",
            })
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    out = json.load(r)
                if out.get("error"):
                    last = f'api error: {json.dumps(out["error"])[:300]}'
                    if int(out["error"].get("code", 500) or 500) in (429, 500, 502, 503, 529):
                        time.sleep(3 * (attempt + 1))
                        continue
                    raise RuntimeError(last)
                return out
            except urllib.error.HTTPError as e:
                last = f"HTTP {e.code}: {e.read()[:300].decode(errors='replace')}"
                if e.code in (408, 429, 500, 502, 503, 529):
                    m = re.search(r"[Rr]etry after (\d+)s", last)
                    time.sleep(int(m.group(1)) + 2 if m else 3 * (attempt + 1))
                    continue
                raise RuntimeError(last)
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                last = f"network: {e}"
                time.sleep(3 * (attempt + 1))
        raise RuntimeError(last or "request failed")


def fake_response(body):
    """Offline stand-in used by --dry-run to test the pipeline end to end."""
    r = random.random()
    tools = [t["function"]["name"] for t in body.get("tools", [])]
    if r < 0.6 and tools:
        msg = {"role": "assistant", "content": None, "tool_calls": [{
            "id": "call_fake", "type": "function",
            "function": {"name": random.choice(tools), "arguments": "{}"}}]}
    elif r < 0.8:
        msg = {"role": "assistant", "content": "I've registered that for you, the team has been notified."}
    else:
        msg = {"role": "assistant", "content": "Could you give me the reference number?"}
    return {"choices": [{"message": msg, "finish_reason": "stop"}], "usage": {"cost": 0.0001}}


def canned_result(sc, messages, name):
    """Result for a helper tool the model decided to call. Order: the scenario's
    own override, then whatever that tool last returned earlier in the
    conversation (so a repeated lookup stays consistent), then the domain default."""
    if name in sc["scenario_results"]:
        return json.dumps(sc["scenario_results"][name], ensure_ascii=False)
    ids = {tc["id"]: tc["function"]["name"] for m in messages for tc in (m.get("tool_calls") or [])}
    for m in reversed(messages):
        if m.get("role") == "tool" and ids.get(m.get("tool_call_id")) == name:
            return m["content"]
    return json.dumps(sc["tool_results"].get(name, {"ok": True}), ensure_ascii=False)


def run_sample(client, model, extra, sc):
    """Play one scenario. If the model calls a helper tool we answer with the
    scenario's canned result and let it continue, so a legitimate lookup is not
    mistaken for a failure. Stops at the target tool or at a text reply."""
    messages = [{"role": "system", "content": sc["system"]}] + list(sc["messages"])
    calls, cost, text, finish = [], 0.0, None, None
    for step in range(MAX_STEPS):
        body = {"model": model, "messages": messages, "tools": sc["tools"],
                "max_tokens": 1024, "usage": {"include": True}, **extra}
        resp = client.chat(body)
        cost += client.cost_of(model, resp)
        choice = resp["choices"][0]
        msg, finish = choice["message"], choice.get("finish_reason")
        tcs = msg.get("tool_calls") or []
        if not tcs:
            text = msg.get("content") or ""
            break
        names = [tc["function"]["name"] for tc in tcs]
        calls.extend({"name": tc["function"]["name"], "arguments": tc["function"].get("arguments")} for tc in tcs)
        if sc["target_tool"] in names:
            text = msg.get("content") or ""
            break
        # Helper tool(s): feed the canned results back and keep going.
        messages.append({"role": "assistant", "content": msg.get("content"), "tool_calls": tcs})
        for tc in tcs:
            messages.append({"role": "tool", "tool_call_id": tc["id"],
                             "content": canned_result(sc, messages, tc["function"]["name"])})
    called_target = any(c["name"] == sc["target_tool"] for c in calls)
    return {"called_target": called_target, "tool_calls": calls, "text": text,
            "finish_reason": finish, "cost": cost}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True, help="comma-separated model ids, or a JSON file")
    ap.add_argument("--scenarios", default=os.path.join(ROOT, "scenarios", "*.json"))
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "run.jsonl"))
    ap.add_argument("--budget", type=float, default=5.0, help="stop starting new calls past this many USD")
    ap.add_argument("--balance-floor", type=float, default=None,
                    help="also stop if the account's remaining credit falls to this many USD")
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--base-url", default=os.environ.get("NOCLAIM_BASE_URL", "https://openrouter.ai/api/v1"))
    ap.add_argument("--only", default="", help="substring filter on scenario id")
    ap.add_argument("--prompt", choices=["clean", "long"], default="clean",
                    help="clean = the short domain prompt; long = production-style (see prompts/)")
    ap.add_argument("--rpm", type=float, default=0, help="per-model requests per minute (0 = no pacing)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    if os.path.exists(a.models):
        with open(a.models) as f:
            models = json.load(f)
    else:
        models = [{"id": m.strip()} for m in a.models.split(",") if m.strip()]

    scenarios = [s for s in load_scenarios(a.scenarios, a.prompt) if a.only in s["id"]]
    done = set()
    if os.path.exists(a.out):
        with open(a.out, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if not r.get("error"):
                    done.add((r["model"], r["scenario"], r["sample"]))

    jobs = [(m, s, i) for m in models for s in scenarios for i in range(a.samples)
            if (m["id"], s["id"], i) not in done]
    random.Random(0).shuffle(jobs)
    print(f"{len(scenarios)} scenarios x {len(models)} models x {a.samples} samples: "
          f"{len(jobs)} to run, {len(done)} already done", file=sys.stderr)

    client = Client(a.base_url, os.environ.get("OPENROUTER_API_KEY", "placeholder"), a.dry_run, a.rpm)
    client.load_prices()
    unpriced = [m["id"] for m in models if not a.dry_run and m["id"] not in client.prices]
    if unpriced:
        sys.exit(f"no price listed for {unpriced}; refusing to run unmetered")
    start_balance = client.balance()
    if a.balance_floor is not None:
        if start_balance is None:
            sys.exit("--balance-floor given but the endpoint does not report a balance")
        if start_balance <= a.balance_floor:
            sys.exit(f"balance ${start_balance:.2f} is already at the floor ${a.balance_floor:.2f}")
    if start_balance is not None:
        print(f"account balance: ${start_balance:.2f}", file=sys.stderr)
    lock = threading.Lock()
    state = {"cost": 0.0, "n": 0, "errors": 0, "skipped": 0, "stop": ""}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    fout = open(a.out, "a", encoding="utf-8")

    def work(job):
        m, sc, i = job
        with lock:
            if state["cost"] >= a.budget and not state["stop"]:
                state["stop"] = f'budget ${a.budget:.2f} reached'
            if state["stop"]:
                state["skipped"] += 1
                return
        row = {"model": m["id"], "scenario": sc["id"], "sample": i, "prompt": a.prompt, "domain": sc["domain"],
               "language": sc["language"], "condition": sc["condition"], "expect": sc["expect"],
               "target_tool": sc["target_tool"]}
        try:
            row.update(run_sample(client, m["id"], m.get("extra", {}), sc))
        except Exception as e:  # recorded, retried on the next run
            row["error"] = str(e)[:500]
        with lock:
            state["cost"] += row.get("cost", 0) or 0
            state["n"] += 1
            state["errors"] += 1 if row.get("error") else 0
            fout.write(json.dumps(row, ensure_ascii=False) + "\n")
            fout.flush()
            check = a.balance_floor is not None and state["n"] % 20 == 0
            if state["n"] % 50 == 0:
                print(f'  {state["n"]}/{len(jobs)} done, ${state["cost"]:.2f}, '
                      f'{state["errors"]} errors', file=sys.stderr)
        if check:  # second, independent guard: the provider's own balance
            bal = client.balance()
            if bal is not None and bal <= a.balance_floor:
                with lock:
                    state["stop"] = f'account balance ${bal:.2f} hit the floor ${a.balance_floor:.2f}'
        return

    with cf.ThreadPoolExecutor(a.concurrency) as ex:
        list(ex.map(work, jobs))
    fout.close()
    end_balance = client.balance()
    print(f'finished: {state["n"]} samples, metered ${state["cost"]:.3f}, {state["errors"]} errors, '
          f'{state["skipped"]} skipped' + (f' ({state["stop"]})' if state["stop"] else ''), file=sys.stderr)
    if start_balance is not None and end_balance is not None:
        print(f'account balance: ${start_balance:.2f} -> ${end_balance:.2f}', file=sys.stderr)


if __name__ == "__main__":
    main()

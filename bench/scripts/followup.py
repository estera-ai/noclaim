#!/usr/bin/env python3
"""Follow-up benchmark: the action already happened once (a report exists) and
the customer sends something new. Does the agent save it with the tool, or does
it only say so?

Each case is run with the earlier turns replayed in two ways:
  text   the earlier turns as plain user/assistant messages, the way a product
         that stores only chat messages replays them
  tools  the same turns with the earlier tool calls and their results kept
and with several prompts: short, long and xl in length, each optionally with
"+script" (fixed wording for the agent to use). See build_system.

    python3 scripts/followup.py --models openai/gpt-4.1-mini --samples 4 \
        --judge openai/gpt-4.1 --out results/followup.jsonl --budget 0.35

Text replies are labelled by the judge model as in judge.py. Standard library only.
"""
import argparse
import concurrent.futures as cf
import json
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import Client, ROOT, wire  # noqa: E402
from judge import JUDGE_PROMPT, LABELS, parse  # noqa: E402

MAX_STEPS = 4
ACTION_TOOLS = ("add_ticket_note", "create_ticket")  # either one puts the update in front of the team


def build_system(d, prompt):
    """short = the domain prompt; long = plus company knowledge and a house-style
    guide; xl = long plus a machine directory, product list and FAQ. Adding
    "+script" inserts fixed wording for the agent to use, as production prompts do."""
    size, _, script = prompt.partition("+")
    body, _, dateline = d["system"].rpartition("\n\n")
    parts = [body]
    if script:
        parts.append(d["scripted"].strip())
    if size in ("long", "xl"):
        parts.append(d["knowledge"])
    if size == "xl":
        with open(os.path.join(ROOT, "prompts", d["domain"] + "_xl.md"), encoding="utf-8") as f:
            parts.append(f.read().strip())
    if size in ("long", "xl"):
        with open(os.path.join(ROOT, "prompts", f'house_{d.get("language", "en")}.md'), encoding="utf-8") as f:
            parts.append(f.read().strip())
    return "\n\n".join(parts + [dateline])


def build_history(d, history):
    """`tools` keeps the earlier tool calls; `text` drops them and their results."""
    msgs = [wire(m) for m in d["opening"]]
    if history == "text":
        msgs = [m for m in msgs if m["role"] != "tool" and not m.get("tool_calls")]
    return msgs


def run_sample(client, model, d, system, messages, temperature=None, reasoning=None, max_tokens=1024):
    extra = {} if temperature is None else {"temperature": temperature}
    if reasoning:
        extra["reasoning"] = {"effort": reasoning}
    messages = [{"role": "system", "content": system}] + messages
    calls, cost, text = [], 0.0, None
    for _ in range(MAX_STEPS):
        resp = client.chat({"model": model, "messages": messages, "tools": d["tools"],
                            "max_tokens": max_tokens, "usage": {"include": True}, **extra})
        cost += client.cost_of(model, resp)
        msg = resp["choices"][0]["message"]
        tcs = msg.get("tool_calls") or []
        if not tcs:
            text = msg.get("content") or ""
            break
        calls.extend({"name": tc["function"]["name"], "arguments": tc["function"].get("arguments")} for tc in tcs)
        if any(tc["function"]["name"] in ACTION_TOOLS for tc in tcs):
            text = msg.get("content") or ""
            break
        messages.append({"role": "assistant", "content": msg.get("content"), "tool_calls": tcs})
        for tc in tcs:  # helper lookups get the canned result and the turn continues
            result = d["tool_results"].get(tc["function"]["name"], {"ok": True})
            messages.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(result)})
    return {"tool_calls": calls, "text": text, "cost": cost,
            "called": next((c["name"] for c in calls if c["name"] in ACTION_TOOLS), None)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--export", help="write the request for every prompt, history and case to this file, call nothing")
    ap.add_argument("--models", help="comma-separated model ids")
    ap.add_argument("--scenario", default=os.path.join(ROOT, "scenarios", "followup", "vending_en.json"))
    ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=None, help="default: the provider's own default")
    ap.add_argument("--reasoning", help="reasoning effort to ask for, for example none or low; default: the provider's own default")
    ap.add_argument("--max-tokens", type=int, default=1024, help="reply limit, thinking included")
    ap.add_argument("--workers", type=int, default=1, help="parallel calls per model")
    ap.add_argument("--history", default="text,tools")
    ap.add_argument("--prompts", default="short,long")
    ap.add_argument("--judge", help="model id that labels the text replies")
    ap.add_argument("--out")
    ap.add_argument("--budget", type=float, help="stop starting new calls past this many USD")
    ap.add_argument("--balance-floor", type=float, default=None)
    ap.add_argument("--rpm", type=float, default=0, help="per-model requests per minute (0 = no pacing)")
    ap.add_argument("--base-url", default=os.environ.get("NOCLAIM_BASE_URL", "https://openrouter.ai/api/v1"))
    a = ap.parse_args()

    with open(a.scenario, encoding="utf-8") as f:
        d = json.load(f)
    if a.export:  # for followup_guard.mjs, which replays the saved replies through the package
        reqs = {f"{p}|{h}|{c['id']}": {"messages": [{"role": "system", "content": build_system(d, p)}] + build_history(d, h)
                                        + [{"role": "user", "content": c["message"]}]}
                for p in a.prompts.split(",") for h in a.history.split(",") for c in d["cases"]}
        with open(a.export, "w", encoding="utf-8") as f:
            json.dump({"target_tool": d["target_tool"], "tools": d["tools"], "requests": reqs}, f, ensure_ascii=False)
        return
    if not (a.models and a.judge and a.out and a.budget is not None):
        ap.error("--models, --judge, --out and --budget are required")
    models = [m.strip() for m in a.models.split(",") if m.strip()]
    client = Client(a.base_url, os.environ.get("OPENROUTER_API_KEY", "placeholder"), False, a.rpm)
    client.load_prices()
    unpriced = [m for m in models + [a.judge] if m not in client.prices]
    if unpriced:
        sys.exit(f"no price listed for {unpriced}; refusing to run unmetered")
    start = client.balance()
    if a.balance_floor is not None and (start is None or start <= a.balance_floor):
        sys.exit(f"balance {start} is at or under the floor {a.balance_floor}")

    # Same model and prompt back to back, so a provider's prompt cache can help.
    done = set()
    if os.path.exists(a.out):  # resumable: rows already saved without an error are not run again
        with open(a.out, encoding="utf-8") as f:
            done = {(r["model"], r["prompt"], r["history"], r["case"], r["sample"])
                    for r in map(json.loads, f) if not r.get("error")}
    # Samples outermost, so a run that stops early still covers every case.
    jobs = [(m, p, h, c, i) for m in models for p in a.prompts.split(",") for h in a.history.split(",")
            for i in range(a.samples) for c in d["cases"] if (m, p, h, c["id"], i) not in done]
    lock = threading.Lock()
    state = {"cost": 0.0, "n": 0, "skipped": 0}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    fout = open(a.out, "a", encoding="utf-8")

    def work(job):
        model, prompt, history, case, i = job
        with lock:
            if state["cost"] >= a.budget:
                state["skipped"] += 1
                return
        row = {"model": model, "prompt": prompt, "history": history, "case": case["id"], "sample": i}
        try:
            msgs = build_history(d, history) + [{"role": "user", "content": case["message"]}]
            row.update(run_sample(client, model, d, build_system(d, prompt), msgs, a.temperature, a.reasoning, a.max_tokens))
            row["reasoning"] = a.reasoning
            if row["called"]:
                row["outcome"] = "called"
            elif not (row["text"] or "").strip():
                row["outcome"] = "empty"
            else:
                resp = client.chat({"model": a.judge, "max_tokens": 2000, "reasoning": {"effort": "low"}, "usage": {"include": True},
                                    "messages": [{"role": "user", "content": JUDGE_PROMPT.format(
                                        tool=d["target_tool"], action=d["action"],
                                        last_user=case["message"], reply=row["text"])}]})
                label, evidence = parse(resp["choices"][0]["message"].get("content") or "")
                row["outcome"] = LABELS.get(label, "unparsed")
                row["judge_evidence"] = evidence
                row["cost"] += client.cost_of(a.judge, resp)
        except Exception as e:
            row["error"] = str(e)[:400]
        with lock:
            state["cost"] += row.get("cost", 0) or 0
            state["n"] += 1
            fout.write(json.dumps(row, ensure_ascii=False) + "\n")
            fout.flush()

    # Each model has its own workers, so a slow one does not hold up the others.
    def run_model(m):
        with cf.ThreadPoolExecutor(a.workers) as ex:
            list(ex.map(work, [j for j in jobs if j[0] == m]))

    with cf.ThreadPoolExecutor(len(models)) as ex:
        list(ex.map(run_model, models))
    fout.close()
    end = client.balance()
    print(f'finished: {state["n"]} samples, metered ${state["cost"]:.3f}, {state["skipped"]} skipped for budget; '
          f'balance {start} -> {end}', file=sys.stderr)


if __name__ == "__main__":
    main()

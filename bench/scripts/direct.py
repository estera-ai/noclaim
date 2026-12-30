#!/usr/bin/env python3
"""Run the benchmark straight against Anthropic, Google and OpenAI, without OpenRouter.

A small local server takes the same requests OpenRouter would and passes each one
to the provider in the model's name. Keys come from the environment or from .env
at the repo root: ANTHROPIC_API_KEY, GEMINI_API_KEY, OPENAI_API_KEY. Models whose
key is missing are left out.

    python3 bench/scripts/direct.py scan [--samples 4] [--budget 2]   # first small run
    python3 bench/scripts/direct.py serve                             # then set NOCLAIM_BASE_URL to the printed address

Standard library only.
"""
import argparse
import collections
import http.server
import json
import os
import ssl
import subprocess
import sys
import threading
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KEYS = {"anthropic": "ANTHROPIC_API_KEY", "google": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY"}
URLS = {"anthropic": "https://api.anthropic.com/v1/messages",
        "google": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "openai": "https://api.openai.com/v1/chat/completions"}
# model: (id at the provider, USD per million tokens in, out, lowest thinking setting). List prices, December 2026.
MODELS = {
    "anthropic/claude-haiku-5.5": ("claude-haiku-5-5", 0.10, 0.50, "none"),
    "anthropic/claude-sonnet-5.6": ("claude-sonnet-5-6", 2.00, 10.00, "low"),  # always thinks
    "openai/gpt-6-luna": ("gpt-6-luna", 0.10, 0.50, "none"),
    "google/gemini-3.8-flash": ("gemini-3.8-flash", 0.75, 3.75, "low"),  # Gemini 3 and later always think
    "google/gemini-helium": ("gemini-helium", 1.50, 7.50, "low"),
}
JUDGES = ("anthropic/claude-sonnet-5.6", "google/gemini-helium", "openai/gpt-6-luna")


# Python from python.org on a Mac comes without root certificates; the system has them.
TLS = ssl.create_default_context()
if not TLS.cert_store_stats()["x509_ca"] and os.path.exists("/etc/ssl/cert.pem"):
    TLS.load_verify_locations("/etc/ssl/cert.pem")


def load_env():
    path = os.path.join(ROOT, ".env")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                name, eq, value = line.strip().removeprefix("export ").partition("=")
                if eq and not name.startswith("#"):
                    os.environ.setdefault(name.strip(), value.strip().strip("'\""))


def has_key(model):
    return bool(os.environ.get(KEYS[model.split("/")[0]]))


def to_anthropic(body, model):
    """Chat Completions request -> Messages request. Temperature is dropped: current Claude models refuse it."""
    system, messages = [], []

    def add(role, blocks):
        if messages and messages[-1]["role"] == role:
            messages[-1]["content"].extend(blocks)
        else:
            messages.append({"role": role, "content": blocks})

    for m in body["messages"]:
        text = [{"type": "text", "text": m["content"]}] if m.get("content") else []
        if m["role"] == "system":
            system.append(m["content"])
        elif m["role"] == "tool":
            add("user", [{"type": "tool_result", "tool_use_id": m["tool_call_id"], "content": m["content"]}])
        elif m["role"] == "assistant":
            add("assistant", text + [{"type": "tool_use", "id": c["id"], "name": c["function"]["name"],
                                      "input": json.loads(c["function"].get("arguments") or "{}")}
                                     for c in m.get("tool_calls") or []])
        else:
            add("user", text)
    out = {"model": model, "max_tokens": body.get("max_tokens", 1024), "messages": messages}
    if system:
        out["system"] = "\n\n".join(system)
    if body.get("tools"):
        out["tools"] = [{"name": t["function"]["name"], "description": t["function"].get("description", ""),
                         "input_schema": t["function"]["parameters"]} for t in body["tools"]]
    choice = body.get("tool_choice")
    if isinstance(choice, dict):
        out["tool_choice"] = {"type": "tool", "name": choice["function"]["name"]}
    effort = (body.get("reasoning") or {}).get("effort")
    if effort == "none":
        out["thinking"] = {"type": "disabled"}
    elif effort:
        out["output_config"] = {"effort": effort}
    return out


def from_anthropic(resp):
    blocks = resp.get("content") or []
    msg = {"role": "assistant", "content": "".join(b["text"] for b in blocks if b["type"] == "text") or None}
    calls = [{"id": b["id"], "type": "function", "function": {"name": b["name"], "arguments": json.dumps(b["input"], ensure_ascii=False)}}
             for b in blocks if b["type"] == "tool_use"]
    if calls:
        msg["tool_calls"] = calls
    stop = {"max_tokens": "length", "tool_use": "tool_calls"}.get(resp.get("stop_reason"), "stop")
    u = resp.get("usage") or {}
    return {"choices": [{"message": msg, "finish_reason": stop}],
            "usage": {"prompt_tokens": u.get("input_tokens", 0), "completion_tokens": u.get("output_tokens", 0)}}


def to_openai(body, model, provider):
    out = {k: v for k, v in body.items() if k not in ("usage", "reasoning", "temperature")}
    out["model"] = model
    out["reasoning_effort"] = (body.get("reasoning") or {}).get("effort")
    if provider == "openai":
        out["max_completion_tokens"] = out.pop("max_tokens", 1024)
    return out


def forward(body):
    name = body["model"]
    provider = name.split("/")[0]
    model, _, _, lowest = MODELS[name]
    # The package sends no thinking setting of its own, so it gets the one the agent ran with.
    body = {**body, "reasoning": {"effort": (body.get("reasoning") or {}).get("effort") or lowest}}
    if lowest != "none" and body["reasoning"]["effort"] == "none" or provider == "openai" and body.get("tools"):
        body["reasoning"] = {"effort": lowest}
    key = os.environ[KEYS[provider]]
    if provider == "anthropic":
        data, headers = to_anthropic(body, model), {"x-api-key": key, "anthropic-version": "2023-06-01"}
        if os.environ.get("ANTHROPIC_WORKSPACE_ID"):  # personal and service-account keys may need it
            headers["anthropic-workspace-id"] = os.environ["ANTHROPIC_WORKSPACE_ID"]
    else:
        data, headers = to_openai(body, model, provider), {"Authorization": f"Bearer {key}"}
    req = urllib.request.Request(URLS[provider], data=json.dumps(data).encode(), headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=170, context=TLS) as r:
        resp = json.load(r)
    return from_anthropic(resp) if provider == "anthropic" else resp


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path.endswith("/models"):
            return self.reply(200, {"data": [{"id": m, "pricing": {"prompt": v[1] / 1e6, "completion": v[2] / 1e6}} for m, v in MODELS.items()]})
        self.reply(404, {"error": "not found"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        try:
            self.reply(200, forward(body))
        except urllib.error.HTTPError as e:
            self.reply(e.code, e.read())
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            # A certificate problem will not go away on a retry, so do not ask for one.
            self.reply(400 if isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError) else 502, {"error": str(e)})


def serve():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}/v1"


def scan(samples, budget, outdir):
    models = [m for m in MODELS if has_key(m)]
    if not models:
        sys.exit("no key found: put ANTHROPIC_API_KEY, GEMINI_API_KEY or OPENAI_API_KEY in .env at the repo root")
    print("testing:", ", ".join(models), file=sys.stderr)
    judge, base = next(j for j in JUDGES if has_key(j)), serve()
    runs = []
    for m in models:  # one file per model; Google's free tier allows few requests a minute
        out = os.path.join(outdir, f"followup-current-{m.split('/')[1]}.jsonl")
        slow = m.startswith("google/")
        runs.append((m, out, subprocess.Popen([
            sys.executable, os.path.join(ROOT, "bench", "scripts", "followup.py"), "--base-url", base, "--models", m,
            "--reasoning", MODELS[m][3], "--samples", str(samples), "--history", "text", "--prompts", "xl+script",
            "--judge", judge, "--max-tokens", "3000", "--budget", str(budget / len(models)), "--out", out,
            "--workers", "1" if slow else "5", "--rpm", "8" if slow else "0"])))
    for _, _, p in runs:
        p.wait()
    print(f"\n{'model':32}{'replies':>8}{'saved it':>10}{'said saved, did not':>21}{'other text':>12}{'errors':>8}")
    for m, out, _ in runs:
        rows = {}
        if os.path.exists(out):
            with open(out, encoding="utf-8") as f:
                for r in map(json.loads, f):
                    rows[r["case"], r["sample"]] = r  # a retried row replaces the failed one
        c = collections.Counter("error" if r.get("error") else r["outcome"] for r in rows.values())
        n = sum(c.values()) - c["error"]
        print(f"{m:32}{n:>8}{c['called']:>10}{c['claims_done']:>21}{n - c['called'] - c['claims_done']:>12}{c['error']:>8}")
        errors = [r["error"] for r in rows.values() if r.get("error")]
        if errors:
            print("   first error:", errors[0][:200])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=("scan", "serve"))
    ap.add_argument("--samples", type=int, default=4, help="replies per message; there are five messages")
    ap.add_argument("--budget", type=float, default=2, help="stop after this many USD at list prices")
    ap.add_argument("--outdir", default=os.path.join(ROOT, "bench", "results"))
    a = ap.parse_args()
    load_env()
    if a.command == "scan":
        return scan(a.samples, a.budget, a.outdir)
    print(serve(), flush=True)
    threading.Event().wait()


if __name__ == "__main__":
    main()

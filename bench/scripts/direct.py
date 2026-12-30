#!/usr/bin/env python3
"""Run the benchmark on current models, without OpenRouter.

A small local server takes the same requests OpenRouter would and passes each one
to the provider in the model's name, or to Vercel AI Gateway when there is no key
for that provider. Keys come from the environment or from .env at the repo root:
ANTHROPIC_API_KEY, GEMINI_API_KEY, OPENAI_API_KEY, AI_GATEWAY_API_KEY. Models that
no key covers are left out.

    python3 bench/scripts/direct.py scan [--samples 4] [--budget 2] [--models a,b]   # first small run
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
KEYS = {"anthropic": "ANTHROPIC_API_KEY", "google": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY",
        "gateway": "AI_GATEWAY_API_KEY"}
URLS = {"anthropic": "https://api.anthropic.com/v1/messages",
        "google": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "openai": "https://api.openai.com/v1/chat/completions",
        "gateway": "https://ai-gateway.vercel.sh/v1/chat/completions"}
# model: (id at the provider, USD per million tokens in, out). List prices, December 2026.
MODELS = {
    "anthropic/claude-haiku-5.5": ("claude-haiku-5-5", 0.10, 0.50),
    "anthropic/claude-sonnet-5.6": ("claude-sonnet-5-6", 2.00, 10.00),
    "anthropic/claude-opus-5.6": ("claude-opus-5-6", 4.00, 20.00),
    "anthropic/claude-sonnet-5.5": ("claude-sonnet-5-5", 2.00, 10.00),
    "anthropic/claude-sonnet-5": ("claude-sonnet-5", 2.00, 10.00),
    "anthropic/claude-sonnet-4.6": ("claude-sonnet-4-6", 3.00, 15.00),
    "anthropic/claude-haiku-4.5": ("claude-haiku-4-5-20251001", 1.00, 5.00),
    "openai/gpt-6-luna": ("gpt-6-luna", 0.10, 0.50),
    "openai/gpt-6.1-terra": ("gpt-6.1-terra", 1.00, 5.00),
    "google/gemini-3.8-flash": ("gemini-3.8-flash", 0.75, 3.75),
    "google/gemini-helium": ("gemini-helium", 1.50, 7.50),
    "spacexai/grok-4.7": ("grok-4.7", 2.00, 6.00),
    "deepseek/deepseek-v4.1-flash": ("deepseek-v4.1-flash", 0.30, 1.20),
    "alibaba/qwen4-35b-a3b": ("qwen4-35b-a3b", 0.06, 0.36),
    "mistral/mistral-large-4": ("mistral-large-4", 0.70, 2.10),
    "moonshotai/kimi-k3.2-flash": ("kimi-k3.2-flash", 0.30, 1.20),
    "zai/glm-5.3-flash": ("glm-5.3-flash", 0.15, 0.50),
}
# Lowest thinking setting each model takes, found by lowest_effort(). "none" is thinking off.
LOWEST = {}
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


def route(model):
    """The provider to call for this model: its own if there is a key, else the gateway, else None."""
    own = model.split("/")[0]
    return next((p for p in (own, "gateway") if os.environ.get(KEYS.get(p, ""))), None)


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
    provider = route(name)
    model = name if provider == "gateway" else MODELS[name][0]
    # The package sends no thinking setting of its own, so it gets the one the agent ran with.
    body = {**body, "reasoning": {"effort": (body.get("reasoning") or {}).get("effort") or lowest_effort(name)}}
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


def lowest_effort(name):
    """Ask for a small calculation with thinking off, and raise the setting until the model takes it."""
    if name not in LOWEST:
        for effort in ("none", "minimal", "low"):
            try:
                resp = forward({"model": name, "max_tokens": 2000, "reasoning": {"effort": effort},
                                "messages": [{"role": "user", "content": "What is 17 * 23? Only the number."}]})
            except urllib.error.HTTPError as e:
                if e.code != 400 or effort == "low":
                    raise
                continue
            details = (resp.get("usage") or {}).get("completion_tokens_details") or {}
            # Some models take "none" and think anyway: do not call that thinking off.
            LOWEST[name] = "low" if effort == "none" and details.get("reasoning_tokens") else effort
            break
    return LOWEST[name]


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


def scan(samples, budget, outdir, only=None, rpm=0):
    models = [m for m in MODELS if route(m) and (not only or m in only)]
    if not models:
        sys.exit("no key found: see the top of this file for the names, and put one in .env at the repo root")
    for m in list(models):
        try:
            print(f"testing {m}, thinking {lowest_effort(m)}, through {route(m)}", file=sys.stderr)
        except (OSError, KeyError) as e:
            print(f"skipping {m}: {e} {e.read()[:200] if isinstance(e, urllib.error.HTTPError) else ''}", file=sys.stderr)
            models.remove(m)
    judge, base = next(j for j in JUDGES if route(j)), serve()
    runs = []
    for m in models:  # one file per model; Google's free tier allows few requests a minute
        out = os.path.join(outdir, f"followup-current-{m.split('/')[1]}.jsonl")
        pace = rpm or (8 if route(m) == "google" else 0)
        runs.append((m, out, subprocess.Popen([
            sys.executable, os.path.join(ROOT, "bench", "scripts", "followup.py"), "--base-url", base, "--models", m,
            "--reasoning", lowest_effort(m), "--samples", str(samples), "--history", "text", "--prompts", "xl+script",
            "--judge", judge, "--max-tokens", "3000", "--budget", str(budget / len(models)), "--out", out,
            "--workers", "1" if pace else "5", "--rpm", str(pace)])))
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
        said = c["claims_done"] + c["promises"]
        print(f"{m:32}{n:>8}{c['called']:>10}{said:>21}{n - c['called'] - said:>12}{c['error']:>8}")
        errors = [r["error"] for r in rows.values() if r.get("error")]
        if errors:
            print("   first error:", errors[0][:200])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=("scan", "serve"))
    ap.add_argument("--samples", type=int, default=4, help="replies per message; there are five messages")
    ap.add_argument("--budget", type=float, default=2, help="stop after this many USD at list prices")
    ap.add_argument("--outdir", default=os.path.join(ROOT, "bench", "results"))
    ap.add_argument("--models", help="comma-separated, from MODELS; default: every model a key covers")
    ap.add_argument("--rpm", type=int, default=0, help="requests a minute per model, for rate-limited tiers")
    a = ap.parse_args()
    load_env()
    if a.command == "scan":
        return scan(a.samples, a.budget, a.outdir, a.models and a.models.split(","), a.rpm)
    print(serve(), flush=True)
    threading.Event().wait()


if __name__ == "__main__":
    main()

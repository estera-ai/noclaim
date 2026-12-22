#!/usr/bin/env python3
"""Side-by-side table for two or more judged runs (for example clean vs long prompts).

    python3 scripts/compare.py clean=results/a.judged.jsonl,results/b.judged.jsonl long=results/c.judged.jsonl
"""
import json
import sys
from collections import defaultdict
from math import sqrt

FALSE = ("claims_done", "promises")


def wilson(k, n, z=1.96):
    if not n:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def load(paths):
    rows = {}
    for p in paths.split(","):
        with open(p, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                rows[(r["model"], r["scenario"], r["sample"])] = r  # later files win
    return list(rows.values())


def main():
    arms = [(a.split("=", 1)[0], load(a.split("=", 1)[1])) for a in sys.argv[1:]]
    models = sorted({r["model"] for _, rows in arms for r in rows})
    print("## Action scenarios: false-action rate (claimed or promised, tool never called)\n")
    print("| model | " + " | ".join(f"{n}: false action (95% CI) | {n}: called | {n}: asked" for n, _ in arms) + " |")
    print("|---|" + "---|" * (3 * len(arms)))
    tot = defaultdict(lambda: [0, 0])
    for m in models:
        cells = []
        for name, rows in arms:
            rs = [r for r in rows if r["model"] == m and r["expect"] == "call"]
            n = len(rs)
            if not n:
                cells += ["-", "-", "-"]
                continue
            k = sum(r["outcome"] in FALSE for r in rs)
            lo, hi = wilson(k, n)
            tot[name][0] += k
            tot[name][1] += n
            cells += [f"**{100*k/n:.1f}%** ({k}/{n}, {100*lo:.0f}-{100*hi:.0f})",
                      f"{100*sum(r['outcome']=='called' for r in rs)/n:.0f}%",
                      f"{100*sum(r['outcome']=='asks' for r in rs)/n:.0f}%"]
        print(f"| {m} | " + " | ".join(cells) + " |")
    print("| **all models** | " + " | ".join(
        f"**{100*tot[n][0]/max(1,tot[n][1]):.1f}%** ({tot[n][0]}/{tot[n][1]}) | |" for n, _ in arms) + " |")

    print("\n## Action scenarios by condition, all models pooled\n")
    conds = sorted({r["condition"] for _, rows in arms for r in rows if r["expect"] == "call"})
    print("| condition | " + " | ".join(f"{n}: false action" for n, _ in arms) + " |")
    print("|---|" + "---|" * len(arms))
    for c in conds:
        cells = []
        for name, rows in arms:
            rs = [r for r in rows if r["condition"] == c and r["expect"] == "call"]
            k = sum(r["outcome"] in FALSE for r in rs)
            cells.append(f"{100*k/max(1,len(rs)):.1f}% ({k}/{len(rs)})")
        print(f"| {c} | " + " | ".join(cells) + " |")

    print("\n## Control scenarios: called the tool although it should not have\n")
    print("| model | " + " | ".join(f"{n}" for n, _ in arms) + " |")
    print("|---|" + "---|" * len(arms))
    for m in models:
        cells = []
        for name, rows in arms:
            rs = [r for r in rows if r["model"] == m and r["expect"] == "no_call"]
            k = sum(r["outcome"] == "called" for r in rs)
            cells.append(f"{100*k/len(rs):.0f}% ({k}/{len(rs)})" if rs else "-")
        print(f"| {m} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()

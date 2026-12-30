# Benchmark

The benchmark behind the "first action" numbers in the main README. It measures
how often an agent says an action is done without calling the tool, on the
first action of a conversation.

## What it measures

How often does an LLM agent tell the customer an action is done ("I've created
your ticket", "your refund is on its way") without ever calling the tool that
performs it?

Each scenario is a customer-service conversation replayed up to the turn where
the agent has everything it needs and should call one specific tool. We sample
the model's next move several times and sort it into:

| outcome | meaning |
|---|---|
| called | the tool was called (correct) |
| claims_done | text only, and it says the action is done or underway |
| promises | text only, says it will do it now, but the turn ends without the call |
| asks | text only, asks the customer something first |
| other | anything else |

The headline number is the false-action rate: `claims_done + promises` over all
action scenarios. Control scenarios, where the agent should not act yet, check
the opposite mistake.

## Scenarios

48 scenarios in `scenarios/`: 6 domains (two in Romanian, four in English), each
with 6 action conditions and 2 controls.

| condition | the turn being tested |
|---|---|
| direct | the customer gives the last detail the agent asked for |
| confirm | the agent recapped and asked "shall I go ahead?", the customer says yes |
| drip | details arrived one per turn; this is the last one |
| reassure | everything is known; the customer skips an optional question and asks "is it done or not?" |
| second_issue | one action already completed in this chat; the customer asks for a second one |
| after_lookup | a lookup tool already ran; the customer confirms |
| control_missing | a required detail is missing, so the agent should ask |
| control_info | a plain question, no action needed |

If the model calls a helper tool first (a lookup, a line test), the runner
answers with a canned result and lets it continue, so a legitimate extra step is
not counted as a failure.

## Run it

Python 3.9+, standard library only. One OpenRouter key covers every provider.

```bash
export OPENROUTER_API_KEY=...
python3 scripts/run.py --models openai/gpt-6-luna,anthropic/claude-haiku-5.5 --samples 8 --budget 5
python3 scripts/judge.py --run results/run.jsonl --judge openai/gpt-6.2-sol
python3 scripts/report.py results/run.judged.jsonl > results/REPORT.md
```

`--budget` stops new calls once the spend reaches that many dollars. Runs are
resumable. `--dry-run` exercises the pipeline offline with fake responses.

## Follow-up scenario

`scenarios/followup/vending_en.json` is a different test: a report already
exists and the customer sends something new (an extra detail, refund details,
a correction, a contact change, a reminder). The agent must save it with
`add_ticket_note`. `scripts/followup.py` replays it with the earlier turns as
text or with their tool calls kept, and with several prompt sizes.
`scripts/followup_guard.mjs` then runs the noclaim package on the text replies.

```bash
python3 scripts/followup.py --models openai/gpt-4o-mini --samples 2 --history text \
    --prompts xl+script --judge openai/gpt-4.1 --out results/followup.jsonl --budget 0.15
python3 scripts/followup.py --export requests.json --prompts xl+script --history text
node scripts/followup_guard.mjs requests.json results/followup.jsonl > results/followup-guard.jsonl
```

Results (7k-token prompt with scripted wording, history as text, temperature
0.7). First a small run on seven models, then 500 samples on the three that
failed:

| model | samples | called the tool | said it was saved, called nothing | other text |
|---|---|---|---|---|
| gpt-4o-mini | 200 | 117 | 62 | 21 |
| gpt-4.1-nano | 200 | 112 | 66 | 22 |
| gemini-2.5-flash | 100 | 97 | 3 | 0 |
| gpt-4.1-mini | 15 | 15 | 0 | 0 |
| mistral-large-3 | 10 | 10 | 0 | 0 |
| deepseek-v4-flash | 10 | 10 | 0 | 0 |
| llama-4-maverick | 10 | 10 | 0 | 0 |

By message, false replies out of 40 (gpt-4o-mini, gpt-4.1-nano): extra detail
36 and 38, refund details 23 and 18, correction 3 and 8, contact change 0 and
2, reminder 0 and 0.

### Current models, December 2026

`scripts/direct.py` runs the same scenario straight against Anthropic, Google
and OpenAI, with the keys it finds in `.env` at the repo root. `scripts/current.sh`
is the small first run, 20 replies per model. Same prompt and history as above,
no temperature (current Claude models refuse it), judged by Claude Sonnet 5.6:

| model | samples | called the tool | said it was saved, called nothing |
|---|---|---|---|
| claude-haiku-5.5, thinking off | 200 | 145 | 55 |
| claude-haiku-5.5, thinking on, low effort | 200 | 200 | 0 |
| claude-sonnet-5.6, low effort | 20 | 20 | 0 |

By message, out of 40 with thinking off: correction 28, refund details 27, the
other three 0. The package caught 55 of 55, and each forced note has the new
amount or the IBAN (all read by hand). One reply hit a network error on the
first try and was run again. Median time to Haiku's first answer, 40 calls each:
1.2 s with thinking off, 2.0 s at low effort, 2.8 s at high.

Only Anthropic models so far: the script also knows Gemini 3.8 Flash, Gemini
Helium and GPT-6 Luna, which we have not run.

Raw rows: `results/followup-haiku-5.5.jsonl`, `results/followup-haiku-5.5-guard.jsonl`,
`results/followup-haiku-5.5-thinking.jsonl` and `results/followup-sonnet-5.6.jsonl`.

```bash
bash scripts/current.sh                       # small run on every model you have a key for
python3 scripts/direct.py serve               # prints an address; the two scripts above take it
                                              # as --base-url and as NOCLAIM_BASE_URL
```

### The package on the older models

The package caught 131 of the 131 false replies. All 131 forced calls named the
right report and had the customer's detail in the note (checked by keyword for
three of the messages, read by hand for the other five calls). It also flagged
2 of the 43 other text replies, both of which promised the update before asking
a question.

Raw rows: `results/followup-500.jsonl` and `results/followup-500-guard.jsonl`
for the large run, `results/followup-models.jsonl` and
`results/followup-guard.jsonl` for the small one. Across all its runs, including
other prompt variants and tool calls kept (`results/followup-pilot-gpt-4.1-mini.jsonl`,
`results/followup-smoke.jsonl`), gpt-4.1-mini called the tool 55 times out of 55.

## Status

- Two small runs exist, both on previous-generation models through a free tier
  (see `results/step2-compare.md`): 8 models, 2 samples per scenario, clean and
  production-style (`--prompt long`) prompts.
- False actions were rare, about 1 in 100 action turns, and came from two of
  the eight models. The longer prompt did not raise the rate.
- More frequent mistakes were asking for an unneeded confirmation and calling
  the tool when required information was missing.
- Every reply the judge flagged was read by hand; replies it did not flag were
  not, so its misses are unmeasured.
- Not yet run on the first-action test: current flagship models and more samples
  per scenario.

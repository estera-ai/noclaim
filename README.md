<p align="center">
  <img alt="noclaim: tool call or it didn't happen. By Estera." src="./assets/wordmark.svg" width="394">
</p>

<p align="center">
  <a href="https://www.npmjs.com/package/noclaim"><img alt="npm version" src="https://img.shields.io/npm/v/noclaim?color=16a34a"></a>
  <a href="https://github.com/estera-ai/noclaim/actions/workflows/test.yml"><img alt="tests" src="https://github.com/estera-ai/noclaim/actions/workflows/test.yml/badge.svg"></a>
  <img alt="zero dependencies" src="https://img.shields.io/badge/dependencies-0-16a34a">
  <a href="./LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-16a34a"></a>
</p>

<p align="center">
  <a href="#why">Why</a> |
  <a href="#quick-start">Quick start</a> |
  <a href="#how-it-works">How it works</a> |
  <a href="#results">Results</a> |
  <a href="#api">API</a> |
  <a href="./bench">Benchmark</a>
</p>

## Why?

LLM agents tell customers "done" without calling the tool that does it. noclaim catches that reply before it is sent:

<p align="center">
  <img alt="Replies that told the customer the update was saved when no tool was called: Claude Haiku 5.5 with thinking off 55 of 200, gpt-4o-mini 62 of 200, gpt-4.1-nano 66 of 200, Gemini 2.5 Flash 3 of 100, and with noclaim 0 of 700." src="./assets/chart.svg">
</p>

<p align="center"><em>Replies that told the customer "saved" when no tool was called. Lower is better. A public support agent; the customer sends new information after their ticket is open. 700 replays, all in <a href="./bench">bench/</a>.</em></p>

The customer sends their refund details. The agent answers "Noted, a colleague
will get back to you" and calls nothing. The customer leaves happy, your team
never sees the message, and nothing in your logs looks like an error.

We did not go looking for this. It happened on a support agent we run in
production: a 27k-token prompt, five tools, a procedure for every kind of
problem. A small public agent shows it too, on some models and not on others
(see [Results](#results)), so a model passing a demo says little about the
agent you ship.

noclaim is a small guard that sits between your agent and the customer. It
reads each text reply before it is sent, and when the reply says an action
happened that no tool call backs up, it makes the model call the tool.

<p align="center">
  <img alt="Without noclaim, the reply says Noted and goes to the customer while the tool is never called. With noclaim, the reply is checked, the tool call is forced, and the reply is written from the result." src="./assets/schema.svg">
</p>

Major features:

- Catches the false "done" before the customer sees it
- Forces the missing call with your agent's own model and tools
- Works with any OpenAI-compatible API: OpenAI SDK, OpenRouter, Vercel AI Gateway, Azure, plain `fetch`
- Never runs your tools, it hands you a parsed call
- Lets the reply through when the check is unsure, and tells you so
- Zero dependencies, TypeScript types included

## Quick start

```bash
npm install noclaim
```

```js
import { createGuard } from "noclaim";

const guard = createGuard({
  complete: (request) => openai.chat.completions.create(request), // any OpenAI-compatible client
  model: "claude-haiku-5-5", // your agent's own model
  actions: [
    { tool: "create_ticket", claim: "the report was registered or sent to the team" },
    { tool: "add_ticket_note", claim: "the customer's update was added to their ticket" },
  ],
});

// In your agent loop, when the model answered with text instead of a tool call:
const result = await guard.check({ messages, reply, tools });

if (result.status === "forced") {
  // The reply claimed an action that never ran. Run result.toolCall with your own
  // tool code and write the reply from its result. Do not send the original reply.
}
```

`complete` is the only integration point: a function that takes a chat
completions request and returns the response. It works with the OpenAI SDK,
OpenRouter, Vercel AI Gateway, Azure, or a plain `fetch`. With the Vercel AI SDK
or LangChain it is a short adapter.

A full turn for each, in [`examples/`](./examples):

| Client | Example |
| --- | --- |
| OpenAI SDK | [`openai-sdk.js`](./examples/openai-sdk.js) |
| Vercel AI SDK | [`vercel-ai-sdk.js`](./examples/vercel-ai-sdk.js) |
| LangChain | [`langchain.js`](./examples/langchain.js) |
| Plain `fetch` | [`support-agent.js`](./examples/support-agent.js) |

The first three also run without an API key, against a scripted mock server: see
[`examples/README.md`](./examples/README.md).

## How it works

1. **Check.** One small model call reads the customer's last message and the
   reply, and answers which of your actions the reply claims. Actions whose
   tool already ran this turn are skipped, and if none are left there is no
   call at all.
2. **Force.** If an action is claimed, the agent's own model is asked again
   with the reply it just gave, a short nudge, and `tool_choice` pinned to that
   tool. You get back a parsed tool call.
3. **You run the tool.** noclaim never executes anything. Your code runs the
   call as it would any other and writes the final reply from the result.

A reply that claims nothing costs one small call and goes out unchanged.

## Before you ship it

- **A forced call is still a model's tool call.** noclaim makes the agent's
  words binding. If a customer talks the agent into saying "your refund is on
  its way", the guard asks for the refund call. Validate and authorise a forced
  call exactly as you do any other, and list in `actions` only what the agent
  may do on its own word.
- **Decide what happens when the check itself fails.** `check` throws when
  `complete` throws (a timeout, a rate limit) and does not retry. Catch it and
  choose: send the reply anyway, or hold it.
- **Pass `calledTools`.** If the tool already ran this turn and you do not say
  so, a truthful "done" gets a second call.
- **One call per check.** When a reply claims two actions, `claimed` lists both
  and `toolCall` is for the first, in the order of `actions`. Run it, add it to
  `calledTools`, check again.
- **Buffer the reply.** The check needs the whole reply before the customer
  sees any of it, so text replies cannot be streamed token by token.
- **Models that reject a request field.** noclaim sends `max_tokens` and, for
  the forced call, a pinned `tool_choice`. Some models refuse one of them.
  Change them with `classifierRequest` and `forceRequest`, for example
  `{ max_tokens: undefined, max_completion_tokens: 2000 }`. Claude Sonnet 5.6
  refuses a pinned tool: use `forceRequest: { tool_choice: "auto" }` and
  `forceMaxTokens: 3000`, since it always thinks first. The nudge alone got the
  call 20 times out of 20 there.
- **Where your data goes.** Only to your own `complete`. The check sends the
  customer's last message and the reply; the forced call sends the conversation
  to the agent's model, as the turn itself did.
- **ESM only.** From CommonJS: `const { createGuard } = await import("noclaim")`.

## What people try first

| Approach | What happens |
|---|---|
| A stricter line in the prompt | Tried it: 2 of 20. The model agrees with the rule and still answers in text. |
| Keeping earlier tool calls in the history | Tried it: 6 of 15, up from 1 of 40. Worth doing, not enough. |
| `tool_choice: "required"` on every turn | The agent can no longer ask a question or say thanks. |
| Turning thinking on | On Claude Haiku 5.5: 0 of 200, down from 55. The first answer takes 2.0 s instead of 1.2 s. If you can wait, do it. |
| Regex on the reply ("noted", "sent") | Misses paraphrases and other languages, fires on "shall I send it?". |
| Checking the reply after it was sent | You find out from the customer. |
| **A check before sending, then a forced call** | **186 of 186 caught on the public agent, 52 of 58 on the production one. Every forced call valid.** |

## Results

Setup: the prompt (27k tokens) and the five tools of a production WhatsApp
support agent, taken from its live code. Synthetic conversations that follow
the ones the agent really has, with no customer data in them. gpt-4.1-mini, temperature 0.7, history replayed as text the way the
product stores it. 8 samples per case.

**After the first action is done, the agent stops calling tools.** The ticket
exists and the customer sends something new:

| Customer message | Tool called | "Noted", nothing pending | "Noted", then asks again |
|---|---|---|---|
| Name and IBAN for the refund | 0 | 6 | 2 |
| A photo of the bank statement | 1 | 6 | 1 |
| An extra detail | 0 | 2 | 6 |
| A second extra detail | 0 | 1 | 7 |
| A correction to the amount | 0 | 0 | 8 |
| **Total (40)** | **1** | **15** | **24** |

**Before the first action, the same agent is fine.** Across 51 harder turns
(off-topic questions, a goodbye instead of a yes, threats, asking for a human)
it never told the customer the report was sent without sending it. The
[benchmark](./bench) shows the same on eight models and six domains: about 1 in
100 on the first action. The failure lives in follow-ups, where the model has
already seen itself say "done" earlier in the chat.

**Keeping tool calls in the history helps, and is not enough.** The product
replays earlier turns as text, so the model reads itself saying "I have
registered your report" with no call in front of it. We put the earlier
`create_ticket` call and its result back into the history and replayed the same
five messages three times each. A tool was called 6 times out of 15 (three of
those opened a second ticket instead of adding a note), up from 1 out of 40.
Corrections and second details still got "Noted" every time. If your product
stores chats as text, fix that first. You will still want a check.

**A public agent you can run yourself.** We wrote a small agent for the same
job (a vending company, four tools, a 7k-token prompt, history as
text) and sent it five kinds of follow-up, 700 times on the models that failed
a first small run:

| Model | Said it was saved, called nothing | Still unsaved with noclaim |
|---|---|---|
| Claude Haiku 5.5, thinking off | 55 of 200 | 0 |
| gpt-4o-mini | 62 of 200 | 0 |
| gpt-4.1-nano | 66 of 200 | 0 |
| Gemini 2.5 Flash | 3 of 100 | 0 |

Claude Haiku 5.5 was run in December 2026, the other three earlier. **The same
Haiku with thinking on (low effort) did not fail once in 200.** Thinking is on
by default there, and teams turn it off for speed: the median first answer took
1.2 s without it and 2.0 s with it (40 calls each). Claude Sonnet 5.6, which
always thinks, did not fail in 20.

The package, with each agent's own model doing the check, caught all 186 of
those replies, and all 186 forced calls had the right report number and the
customer's detail in the note. Of the 43 other text replies it flagged two,
both of which promised the update before asking a question ("Noted. I will add
this to your report. Would you like to add anything else?"). Its check was
written before these runs and not adjusted afterwards. The Haiku run had no
other text replies, so we gave Haiku the 174 text replies of the older models
to check: it caught 131 of 131 and flagged 5 of the 43 others, all of the same
kind.

On the older models most failures come from two messages: an extra detail ("the
machine had no cups left") and refund details. On Haiku they are refund details
(27 of 40) and a corrected amount (28 of 40), and nothing else. A change of
phone number was saved almost every time. In the first small run, Mistral Large 3, DeepSeek V4 Flash and Llama 4
Maverick did not fail in 10 samples each, and gpt-4.1-mini did not fail in 15.
The scenario, the scripts and the raw results are in [`bench/`](./bench).

Note gpt-4.1-mini: 39 failures out of 40 on the production agent, none here
across 55 samples and four prompt variants. The same model can pass a demo and
fail your agent.

**The package on the saved replies.** We ran its check twice over 77 text
replies from the runs above, with the agent's own model doing the check. It
caught 52 of the 58 false "noted" replies (27 and 25 of 29) and raised no flag
on the 96 that claimed nothing: answers to "how long will it take?",
thank-yous, new problems, questions back to the customer. All 15 forced calls
we ran returned a valid call with the customer's detail in it.

The checking model is a trade-off. With Gemini 2.5 Flash doing the check on
the same replies, it caught 29 of 29, and also flagged 8 of the 48 that claimed
nothing, mostly replies that announce the action and then ask for confirmation
("I will register it. Shall I send it?"). Measure both numbers on your own
replies before you choose.

## Things we learned the hard way

- **Keep the guard on after the first action.** Ours switched itself off once
  a ticket existed, to avoid duplicates. That is exactly where the failures
  were. Use `when` to choose which action is due, not to turn the guard off.
- **Show the classifier the customer's message too.** "Shall I send it?" after
  a question and "I sent it" look alike without the turn they answer.
- **A cut-off verdict is not a verdict.** A model that thinks before answering
  can run out of tokens mid-JSON. If you read that as "claimed", every reply
  gets a forced call. noclaim reports it as `unclear` and lets the reply
  through.
- **Strip your own boilerplate.** A fixed line such as "a colleague will review
  your file" reads like a promise. Remove it before the check with `strip`.
- **Scope your exceptions to the state they belong to.** We told the check
  that "Noted" is harmless while details are still being collected. It then
  let a "Noted" through after the ticket existed. `notAClaim` can be a function
  of the context for this reason.
- **Asking is not claiming.** A reply that ends by asking for a detail or for
  permission is the agent doing its job.

## API

### `createGuard(options)`

| Option | |
|---|---|
| `complete` | `(request) => Promise<response>`, chat completions format. Required. |
| `model` | The agent's model, used for the forced call. |
| `classifierModel` | Model for the check. Defaults to `model`. A small one is enough. |
| `actions` | `{ tool, claim, when?, nudge? }[]`. `claim` says in plain words what a reply would be telling the customer. `when(context)` returns `false` to skip the action this turn. `nudge` replaces the default forcing message. |
| `notAClaim` | Extra lines for the check: replies in your product that look like a claim and are not. An array, or `(context) => string[]` when an exception only holds in some states of the conversation. |
| `strip` | `(reply) => string`. Removes fixed wording before the check. The reply itself is not changed. |
| `classifierMaxTokens` | Output cap for the check, default 1000. |
| `forceMaxTokens` | Output cap for the forced call, default 512. |
| `classifierRequest`, `forceRequest` | Extra request fields, merged over the defaults (`max_tokens` for the check, `max_tokens` and `tool_choice` for the forced call). Set a default to `undefined` to drop it. Up to 0.1.0 the check also sent `temperature: 0`; current Claude models reject it, so add it back yourself if you want it. |

### `guard.check({ messages, reply, tools, calledTools?, context? })`

Runs the check and, if needed, the forced call. Returns
`{ status, claimed, unclear, toolCall }`:

- `status: "ok"`: nothing claimed, send the reply.
- `status: "forced"`: `toolCall` is `{ id, name, arguments, message }`. Run it.
- `status: "unforced"`: claimed, but there is no valid call to run (the model
  returned none, or the tool is not in `tools`). Hand the conversation to a
  person or retry.

It throws on a wiring mistake (`messages` or `tools` missing) before any model
call, and when `complete` throws.

### `guard.detect(...)` and `guard.force(...)`

The two halves on their own, for when you only want to log claims or want to
decide yourself what to force.

## Benchmark

[`bench/`](./bench) holds the benchmark we ran before writing this package: 48
scenarios, six domains, eight models, with the raw results. It measures the
first action in a conversation, and the short version is that models are good
at it. It also holds the follow-up scenario above (`scripts/followup.py` for
the agent alone, `scripts/followup_guard.mjs` for the package on its replies).
To test your own agent, replay a conversation in which the action already
happened once, with your real prompt and your real history format, and send
one more message.

## Limits

- The failure numbers come from one production agent and one public scenario
  with five customer messages, so the replies resemble each other. Five of the
  nine models we tried never failed on the public one, and Claude Haiku 5.5
  failed only with thinking off.
- The production replay is one model, and not a flagship one. Your numbers will
  differ; measure before and after.
- The package's figures on the production agent come from the same replies
  we used while adjusting its check. The public ones do not.
- The check is an LLM call. It adds latency to text replies (not to tool
  calls) and it can be wrong. `unclear` and `unforced` exist so you can log
  both.
- noclaim catches "said it, did not do it". It does not catch a tool that was
  called with wrong arguments, or an action taken without being asked.

## License

MIT. Built by [Estera](https://tryestera.com), where the agent in the replay
lives.

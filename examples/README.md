# Examples

One support turn each: the customer adds a detail to an open ticket, the model
answers, noclaim checks the answer, and the tool runs if the answer claimed it did.

| File | Client | Needs |
| --- | --- | --- |
| [`openai-sdk.js`](./openai-sdk.js) | OpenAI SDK | `openai` |
| [`vercel-ai-sdk.js`](./vercel-ai-sdk.js) | Vercel AI SDK | `ai`, `@ai-sdk/openai`, `zod` |
| [`langchain.js`](./langchain.js) | LangChain | `@langchain/openai`, `@langchain/core`, `zod` |
| [`support-agent.js`](./support-agent.js) | Plain `fetch` | nothing |

## Run them

```bash
cd examples
npm install
OPENAI_API_KEY=... node openai-sdk.js
```

`MODEL` picks the model (default `gpt-4.1-mini`). With a real model the first
reply varies: sometimes the model calls the tool by itself and noclaim has
nothing to do.

On Claude, through its OpenAI-compatible endpoint:

```bash
BASE_URL=https://api.anthropic.com/v1 API_KEY=... MODEL=claude-haiku-5-5 node support-agent.js
```

## Without an API key

`mock-server.js` is a scripted stand-in for the API. It is not a model: its
first reply is always the false claim, so you see the whole path every time.

```bash
node mock-server.js
```

In a second terminal:

```bash
OPENAI_BASE_URL=http://localhost:8787/v1 OPENAI_API_KEY=mock node openai-sdk.js
```

```
Model reply: Noted, I have added that to your ticket. Have a good day!
noclaim: forced
Sent to the customer: Thanks, the note about the cups is now on ticket 4012.
```

The same two variables work for `vercel-ai-sdk.js` and `langchain.js`.
`support-agent.js` reads `BASE_URL` and `API_KEY` instead.

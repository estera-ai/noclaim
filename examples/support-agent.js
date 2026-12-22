// A support agent turn with noclaim in the loop. Works with any OpenAI-compatible
// endpoint: set BASE_URL, API_KEY and MODEL, then `node examples/support-agent.js`.
import { createGuard } from "../src/index.js";

const BASE_URL = process.env.BASE_URL ?? "https://api.openai.com/v1";
const MODEL = process.env.MODEL ?? "gpt-4.1-mini";

async function complete(request) {
  const res = await fetch(`${BASE_URL}/chat/completions`, {
    method: "POST",
    headers: { "content-type": "application/json", authorization: `Bearer ${process.env.API_KEY}` },
    body: JSON.stringify(request),
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json();
}

const tools = [
  {
    type: "function",
    function: {
      name: "add_ticket_note",
      description: "Add the customer's update to their existing ticket.",
      parameters: { type: "object", properties: { note: { type: "string" } }, required: ["note"] },
    },
  },
];

const guard = createGuard({
  complete,
  model: MODEL,
  actions: [{ tool: "add_ticket_note", claim: "what the customer just wrote was noted or added to their ticket, or passed on to the team" }],
});

const messages = [
  { role: "system", content: "You are the support assistant of a vending company. Ticket 4012 is open for this customer. Updates to it are saved with add_ticket_note." },
  { role: "user", content: "One more thing: the machine also had no cups left." },
];

const first = await complete({ model: MODEL, messages, tools });
const reply = first.choices[0].message;

if (reply.tool_calls?.length) {
  console.log("The model called the tool by itself:", reply.tool_calls[0].function);
} else {
  const result = await guard.check({ messages, reply: reply.content, tools });
  console.log("Reply:", reply.content);
  console.log("noclaim:", result.status, result.toolCall ? result.toolCall.arguments : "");
  // status "forced": run result.toolCall with your own tool code, append
  // result.toolCall.message and the tool result to `messages`, and ask the model for
  // the reply to send. Do not send the original reply.
}

// noclaim with the official OpenAI SDK: one support turn, start to finish.
//
//   npm install noclaim openai
//   OPENAI_API_KEY=... node openai-sdk.js
import OpenAI from "openai";
import { createGuard } from "noclaim";

const client = new OpenAI(); // reads OPENAI_API_KEY, and OPENAI_BASE_URL if set
const MODEL = process.env.MODEL ?? "gpt-4.1-mini";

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

// Your own tool code.
async function addTicketNote({ note }) {
  return { saved: true, ticket: 4012, note };
}

// The SDK already speaks the format noclaim uses, so `complete` is one line.
const guard = createGuard({
  complete: (request) => client.chat.completions.create(request),
  model: MODEL,
  actions: [{ tool: "add_ticket_note", claim: "what the customer just wrote was noted or added to their ticket, or passed on to the team" }],
});

const messages = [
  { role: "system", content: "You are the support assistant of a vending company. Ticket 4012 is open for this customer. Updates to it are saved with add_ticket_note." },
  { role: "user", content: "One more thing: the machine also had no cups left." },
];

// Runs the tool calls of an assistant message and asks the model for the reply to send.
async function runToolCalls(message) {
  messages.push(message);
  for (const call of message.tool_calls) {
    const output = await addTicketNote(JSON.parse(call.function.arguments));
    messages.push({ role: "tool", tool_call_id: call.id, content: JSON.stringify(output) });
  }
  const next = await client.chat.completions.create({ model: MODEL, messages, tools });
  return next.choices[0].message.content;
}

const first = await client.chat.completions.create({ model: MODEL, messages, tools });
const reply = first.choices[0].message;
let text = reply.content;

if (reply.tool_calls?.length) {
  text = await runToolCalls(reply); // the model called the tool by itself
} else {
  const result = await guard.check({ messages, reply: text, tools });
  console.log("Model reply:", text);
  console.log("noclaim:", result.status);
  // "forced": the reply claimed the note was saved and nothing ran. Run the call
  // noclaim got from the model and send the reply written from its result instead.
  if (result.status === "forced") text = await runToolCalls(result.toolCall.message);
  // "unforced": the claim is there but no valid call came back. Do not send `text`
  // as it is; hand the turn to a person or retry.
}

console.log("Sent to the customer:", text);

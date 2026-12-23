// noclaim with the Vercel AI SDK: one support turn, start to finish.
//
//   npm install noclaim ai @ai-sdk/openai zod
//   OPENAI_API_KEY=... node vercel-ai-sdk.js
import { generateText, isStepCount, tool } from "ai";
import { openai } from "@ai-sdk/openai";
import { z } from "zod";
import { createGuard } from "noclaim";

const model = openai.chat(process.env.MODEL ?? "gpt-4.1-mini"); // any AI SDK model works here
const SYSTEM = "You are the support assistant of a vending company. Ticket 4012 is open for this customer. Updates to it are saved with add_ticket_note.";

const tools = {
  add_ticket_note: tool({
    description: "Add the customer's update to their existing ticket.",
    inputSchema: z.object({ note: z.string() }),
    execute: async ({ note }) => ({ saved: true, ticket: 4012, note }), // your own tool code
  }),
};
// The same tools without `execute`, for noclaim's forced call: the SDK then returns the
// call instead of running it, and this file runs it once, below.
const definitions = Object.fromEntries(Object.entries(tools).map(([name, t]) => [name, { ...t, execute: undefined }]));

// noclaim sends chat completions requests. This turns one into a generateText call and
// the result back. Messages pass through as they are; the system message moves to
// `instructions`, where the AI SDK wants it.
async function complete({ messages, max_tokens, temperature, tool_choice }) {
  const forced = tool_choice?.function?.name;
  const result = await generateText({
    model,
    instructions: messages.filter((m) => m.role === "system").map((m) => m.content).join("\n") || undefined,
    messages: messages.filter((m) => m.role !== "system"),
    maxOutputTokens: max_tokens,
    temperature,
    ...(forced && { tools: definitions, toolChoice: { type: "tool", toolName: forced } }),
  });
  const tool_calls = result.toolCalls.map((call) => ({
    id: call.toolCallId,
    type: "function",
    function: { name: call.toolName, arguments: JSON.stringify(call.input) },
  }));
  return { choices: [{ finish_reason: result.finishReason, message: { role: "assistant", content: result.text, tool_calls } }] };
}

const guard = createGuard({
  complete,
  model: "unused", // `complete` above always calls `model`
  actions: [{ tool: "add_ticket_note", claim: "what the customer just wrote was noted or added to their ticket, or passed on to the team" }],
});

const messages = [{ role: "user", content: "One more thing: the machine also had no cups left." }];

// With `execute` set, the SDK runs the tools the model calls and continues to the reply.
const first = await generateText({ model, instructions: SYSTEM, messages, tools, stopWhen: isStepCount(3) });
let text = first.text;

const result = await guard.check({
  messages: [{ role: "system", content: SYSTEM }, ...messages],
  reply: text,
  tools: Object.keys(tools).map((name) => ({ name })),
  calledTools: first.steps.flatMap((step) => step.toolCalls.map((call) => call.toolName)), // not checked again
});
console.log("Model reply:", text);
console.log("noclaim:", result.status);

// "forced": the reply claimed the note was saved and nothing ran. Run the call noclaim
// got from the model and send the reply written from its result instead.
if (result.status === "forced") {
  const { id, name, arguments: input } = result.toolCall;
  const output = await tools[name].execute(input, { toolCallId: id, messages });
  messages.push(
    { role: "assistant", content: [{ type: "tool-call", toolCallId: id, toolName: name, input }] },
    { role: "tool", content: [{ type: "tool-result", toolCallId: id, toolName: name, output: { type: "json", value: output } }] },
  );
  text = (await generateText({ model, instructions: SYSTEM, messages, tools })).text;
}
// "unforced": the claim is there but no valid call came back. Do not send `text` as it
// is; hand the turn to a person or retry.

console.log("Sent to the customer:", text);

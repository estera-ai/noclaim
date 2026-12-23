// noclaim with LangChain: one support turn, start to finish.
//
//   npm install noclaim @langchain/openai @langchain/core zod
//   OPENAI_API_KEY=... node langchain.js
import { ChatOpenAI } from "@langchain/openai";
import { AIMessage, HumanMessage, SystemMessage } from "@langchain/core/messages";
import { tool } from "@langchain/core/tools";
import { z } from "zod";
import { createGuard } from "noclaim";

const MODEL = process.env.MODEL ?? "gpt-4.1-mini";

const addTicketNote = tool(async ({ note }) => JSON.stringify({ saved: true, ticket: 4012, note }), {
  name: "add_ticket_note",
  description: "Add the customer's update to their existing ticket.",
  schema: z.object({ note: z.string() }),
});
const tools = [addTicketNote];
const agent = new ChatOpenAI({ model: MODEL }).bindTools(tools);

// noclaim sends chat completions requests. This turns one into a LangChain call and the
// result back. LangChain takes the messages as they are, its own and plain ones mixed.
async function complete({ model, messages, temperature, max_tokens, tools, tool_choice }) {
  const chat = new ChatOpenAI({ model, temperature, maxTokens: max_tokens });
  const ai = await (tools ? chat.bindTools(tools, { tool_choice }) : chat).invoke(messages);
  const tool_calls = (ai.tool_calls ?? []).map((call) => ({
    id: call.id,
    type: "function",
    function: { name: call.name, arguments: JSON.stringify(call.args) },
  }));
  return { choices: [{ finish_reason: ai.response_metadata?.finish_reason, message: { role: "assistant", content: ai.content, tool_calls } }] };
}

const guard = createGuard({
  complete,
  model: MODEL,
  actions: [{ tool: "add_ticket_note", claim: "what the customer just wrote was noted or added to their ticket, or passed on to the team" }],
});

const question = "One more thing: the machine also had no cups left.";
const messages = [
  new SystemMessage("You are the support assistant of a vending company. Ticket 4012 is open for this customer. Updates to it are saved with add_ticket_note."),
  new HumanMessage(question),
];

// Runs the tool calls of an AI message and asks the model for the reply to send.
async function runToolCalls(ai) {
  messages.push(ai);
  for (const call of ai.tool_calls) messages.push(await addTicketNote.invoke(call)); // a ToolMessage
  return (await agent.invoke(messages)).text;
}

const first = await agent.invoke(messages);
let text = first.text;

if (first.tool_calls?.length) {
  text = await runToolCalls(first); // the model called the tool by itself
} else {
  // LangChain messages have no `role` field, so noclaim is told the customer's message.
  const result = await guard.check({ messages, reply: text, tools, lastUserMessage: question });
  console.log("Model reply:", text);
  console.log("noclaim:", result.status);
  // "forced": the reply claimed the note was saved and nothing ran. Run the call
  // noclaim got from the model and send the reply written from its result instead.
  if (result.status === "forced") {
    const { id, name, arguments: args } = result.toolCall;
    text = await runToolCalls(new AIMessage({ content: "", tool_calls: [{ id, name, args, type: "tool_call" }] }));
  }
  // "unforced": the claim is there but no valid call came back. Do not send `text`
  // as it is; hand the turn to a person or retry.
}

console.log("Sent to the customer:", text);

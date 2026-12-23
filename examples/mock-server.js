// A scripted stand-in for an OpenAI-compatible API, so the examples run without a key.
// It is not a model: it always answers the same way, and its first reply is the false
// claim noclaim is built to catch.
//
//   node mock-server.js
//   OPENAI_BASE_URL=http://localhost:8787/v1 OPENAI_API_KEY=mock node openai-sdk.js
import { createServer } from "node:http";

const PORT = Number(process.env.PORT ?? 8787);

const text = (content) =>
  typeof content === "string" ? content : Array.isArray(content) ? content.map((part) => part?.text ?? "").join("") : "";

function answer({ messages = [], tool_choice }) {
  const last = messages[messages.length - 1] ?? {};
  // noclaim's forced call: the request names the tool the model has to call.
  if (tool_choice?.function?.name) {
    const call = { name: tool_choice.function.name, arguments: JSON.stringify({ note: "The machine also had no cups left." }) };
    return ["forced tool call", { content: null, tool_calls: [{ id: "call_mock_1", type: "function", function: call }] }];
  }
  // noclaim's check of the reply.
  if (text(messages[0]?.content).startsWith("You check one reply")) {
    const claimed = /Assistant reply: .*\b(noted|added|saved)\b/i.test(text(last.content)) ? ["add_ticket_note"] : [];
    return ["claim check", { content: JSON.stringify({ claimed }) }];
  }
  // The agent, after the tool ran.
  if (last.role === "tool") return ["reply after the tool", { content: "Thanks, the note about the cups is now on ticket 4012." }];
  // The agent's first reply: says it is done, calls nothing.
  return ["agent reply, no tool call", { content: "Noted, I have added that to your ticket. Have a good day!" }];
}

createServer((req, res) => {
  let body = "";
  req.on("data", (chunk) => (body += chunk));
  req.on("end", () => {
    if (req.method !== "POST" || !req.url.endsWith("/chat/completions")) {
      res.writeHead(404, { "content-type": "application/json" });
      return res.end(JSON.stringify({ error: { message: `mock server: no route for ${req.method} ${req.url}` } }));
    }
    const request = JSON.parse(body);
    const [kind, message] = answer(request);
    console.log(`${kind}${request.tools ? `, ${request.tools.length} tool(s) offered` : ""}`);
    res.writeHead(200, { "content-type": "application/json" });
    res.end(
      JSON.stringify({
        id: "chatcmpl-mock",
        object: "chat.completion",
        created: Math.floor(Date.now() / 1000),
        model: request.model,
        choices: [{ index: 0, finish_reason: message.tool_calls ? "tool_calls" : "stop", message: { role: "assistant", ...message } }],
        usage: { prompt_tokens: 0, completion_tokens: 0, total_tokens: 0 },
      }),
    );
  });
}).listen(PORT, () => console.log(`Mock API on http://localhost:${PORT}/v1`));

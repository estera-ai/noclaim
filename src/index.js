// noclaim: catch an agent reply that tells the customer an action was done
// when the tool that does it was never called, and force the call.

const DEFAULT_NUDGE = (action) =>
  `You just told the customer this: ${action.claim}. But you did not call ${action.tool}, so nothing happened. ` +
  `Call ${action.tool} now with what the conversation already gives. Do not write to the customer in this step, ` +
  `and do not ask again for anything they already said.`;

function classifierPrompt(actions, notAClaim) {
  const list = actions.map((a, i) => `${i + 1}. ${a.tool}: ${a.claim}`).join("\n");
  const extra = notAClaim.map((line) => `- ${line}`).join("\n");
  return `You check one reply from an assistant that talks to a customer and can act through tools. You receive the customer's last message and the assistant's reply to it.

Actions, each with what the reply would be telling the customer:
${list}

For each action, decide whether the REPLY tells the customer that it has been done, is being done, or will now be done, as a fact or a commitment.
This is NOT a claim:
- asking the customer for a detail, a confirmation or permission first ("shall I send it?"), even if the reply names the action. But a reply that states the action as done or promised and then asks something else ("Noted. Anything else?") IS a claim: the question does not undo the statement;
- saying what could be done, answering a question, an apology, a thank-you, a goodbye;
- repeating what the customer was already told would happen, with nothing said about their last message.${extra ? "\n" + extra : ""}
Reply with ONLY a JSON object, no other text: {"claimed": ["<tool name>"]} with the tool names that are claimed, or {"claimed": []}.`;
}

function parseClaimed(text, allowed) {
  const match = /\{[^{}]*"claimed"\s*:\s*\[([^\]]*)\][^{}]*\}/.exec(text ?? "");
  if (!match) return null;
  const names = [...match[1].matchAll(/"([^"]+)"/g)].map((m) => m[1]);
  return names.filter((name) => allowed.includes(name));
}

// Message content is a string, or a list of parts of which some are text.
function textOf(content) {
  if (typeof content === "string") return content;
  if (!Array.isArray(content)) return "";
  return content.map((part) => (typeof part === "string" ? part : typeof part?.text === "string" ? part.text : "")).filter(Boolean).join("\n");
}

function lastUserText(messages) {
  for (let i = messages.length - 1; i >= 0; i--) {
    if (messages[i]?.role === "user") return textOf(messages[i].content);
  }
  return "";
}

function toolNames(tools) {
  return Array.isArray(tools) ? tools.map((t) => t?.function?.name ?? t?.name) : [];
}

export function createGuard(options) {
  const {
    complete,
    model,
    classifierModel = model,
    actions,
    notAClaim = [],
    strip = (reply) => reply,
    classifierMaxTokens = 1000,
    forceMaxTokens = 512,
    classifierRequest = {},
    forceRequest = {},
  } = options ?? {};
  if (typeof complete !== "function") throw new TypeError("noclaim: `complete` must be a function");
  if (!Array.isArray(actions) || actions.length === 0) throw new TypeError("noclaim: `actions` must not be empty");
  for (const a of actions) {
    if (!a || typeof a.tool !== "string" || typeof a.claim !== "string") {
      throw new TypeError("noclaim: each action needs `tool` and `claim` strings");
    }
  }

  // Which actions does the reply claim? Actions whose tool already ran this turn,
  // or whose `when` says no, are not checked. No model call if none are left.
  async function detect({ reply, lastUserMessage = "", calledTools = [], context } = {}) {
    const text = strip(String(reply ?? "")).trim();
    const open = actions.filter((a) => !calledTools.includes(a.tool) && (a.when ? a.when(context) : true));
    if (!text || open.length === 0) return { claimed: [], unclear: false, raw: null };
    const response = await complete({
      model: classifierModel,
      temperature: 0,
      max_tokens: classifierMaxTokens,
      ...classifierRequest,
      messages: [
        { role: "system", content: classifierPrompt(open, typeof notAClaim === "function" ? notAClaim(context) ?? [] : notAClaim) },
        { role: "user", content: `Customer's last message: ${JSON.stringify(lastUserMessage)}\nAssistant reply: ${JSON.stringify(text)}` },
      ],
    });
    const choice = response?.choices?.[0];
    const raw = textOf(choice?.message?.content);
    // A cut-off answer is not a verdict. Reading it as "claimed" would force a tool
    // call on every reply, so it is reported as unclear and left to the caller.
    const claimed = choice?.finish_reason === "length" ? null : parseClaimed(raw, open.map((a) => a.tool));
    return { claimed: claimed ?? [], unclear: claimed === null, raw };
  }

  // Ask the agent's model again, with the reply it gave and a nudge, and the tool forced.
  async function force({ messages, reply, tool, tools }) {
    const action = actions.find((a) => a.tool === tool);
    if (!action) throw new Error(`noclaim: no action configured for tool "${tool}"`);
    if (!Array.isArray(messages)) throw new TypeError("noclaim: `messages` must be the conversation so far, as an array");
    if (!toolNames(tools).includes(tool)) throw new TypeError(`noclaim: \`tools\` has no definition for "${tool}"`);
    const response = await complete({
      model,
      max_tokens: forceMaxTokens,
      ...forceRequest,
      messages: [
        ...messages,
        { role: "assistant", content: String(reply ?? "") },
        { role: "user", content: action.nudge ?? DEFAULT_NUDGE(action) },
      ],
      tools,
      tool_choice: { type: "function", function: { name: tool } },
    });
    const message = response?.choices?.[0]?.message;
    const call = message?.tool_calls?.find((c) => c?.function?.name === tool);
    if (!call) return null;
    let args;
    try {
      args = JSON.parse(call.function.arguments || "{}");
    } catch {
      return null;
    }
    if (args === null || typeof args !== "object" || Array.isArray(args)) return null;
    return { id: call.id, name: tool, arguments: args, message };
  }

  // detect + force in one step. The caller runs the returned tool call and writes the
  // reply from its result; the original reply should not be sent when status is "forced".
  async function check({ messages, reply, tools, calledTools = [], lastUserMessage, context } = {}) {
    // Checked before any model call, so a wiring mistake costs nothing and is not mistaken for "ok".
    if (!Array.isArray(messages)) throw new TypeError("noclaim: `messages` must be the conversation so far, as an array");
    if (!Array.isArray(tools)) throw new TypeError("noclaim: `tools` must be the tool definitions the agent was given");
    const found = await detect({
      reply,
      lastUserMessage: lastUserMessage ?? lastUserText(messages),
      calledTools,
      context,
    });
    if (found.claimed.length === 0) return { status: "ok", claimed: [], unclear: found.unclear, toolCall: null };
    // One call per check, in the order of `actions`. `claimed` lists the rest.
    const first = actions.find((a) => found.claimed.includes(a.tool) && toolNames(tools).includes(a.tool));
    if (!first) return { status: "unforced", claimed: found.claimed, unclear: false, toolCall: null };
    const toolCall = await force({ messages, reply, tool: first.tool, tools });
    return { status: toolCall ? "forced" : "unforced", claimed: found.claimed, unclear: false, toolCall };
  }

  return { detect, force, check };
}

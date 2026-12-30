import assert from "node:assert/strict";
import { test } from "node:test";
import { createGuard } from "../src/index.js";

const actions = [
  { tool: "create_ticket", claim: "the report was registered or sent to the team", when: (c) => !c?.hasTicket },
  { tool: "add_ticket_note", claim: "the customer's update was added to the report", when: (c) => !!c?.hasTicket },
];
const tools = actions.map((a) => ({ type: "function", function: { name: a.tool, parameters: { type: "object" } } }));

// A stand-in endpoint: answers the check with `verdict`, and a forced request with `call`.
function fake({ verdict = '{"claimed": []}', finish = "stop", call } = {}) {
  const requests = [];
  const complete = async (request) => {
    requests.push(request);
    if (request.tool_choice) {
      return { choices: [{ message: { content: null, tool_calls: call ? [call] : undefined } }] };
    }
    return { choices: [{ finish_reason: finish, message: { content: verdict } }] };
  };
  return { complete, requests };
}

test("a reply that claims nothing passes, and no forced call is made", async () => {
  const f = fake();
  const guard = createGuard({ complete: f.complete, model: "m", actions });
  const result = await guard.check({ messages: [{ role: "user", content: "hi" }], reply: "Which machine was it?", tools });
  assert.equal(result.status, "ok");
  assert.equal(f.requests.length, 1);
});

test("a claimed action is forced with the tool pinned and the reply kept in the transcript", async () => {
  const f = fake({
    verdict: '```json\n{"claimed": ["add_ticket_note"]}\n```',
    call: { id: "c1", function: { name: "add_ticket_note", arguments: '{"note":"no cups"}' } },
  });
  const guard = createGuard({ complete: f.complete, model: "agent", classifierModel: "small", actions });
  const messages = [{ role: "system", content: "s" }, { role: "user", content: "also, it had no cups" }];
  const result = await guard.check({ messages, reply: "Added to your report.", tools, context: { hasTicket: true } });
  assert.equal(result.status, "forced");
  assert.deepEqual(result.toolCall.arguments, { note: "no cups" });
  const [check, forced] = f.requests;
  assert.equal(check.model, "small");
  assert.match(check.messages[1].content, /also, it had no cups/);
  assert.equal(forced.model, "agent");
  assert.deepEqual(forced.tool_choice, { type: "function", function: { name: "add_ticket_note" } });
  assert.deepEqual(forced.messages.at(-2), { role: "assistant", content: "Added to your report." });
});

test("`when` decides which actions are checked: the note action is not offered before a ticket exists", async () => {
  const f = fake({ verdict: '{"claimed": ["add_ticket_note", "create_ticket"]}', call: { id: "c", function: { name: "create_ticket", arguments: "{}" } } });
  const guard = createGuard({ complete: f.complete, model: "m", actions });
  const result = await guard.check({ messages: [], reply: "Sent.", tools, context: { hasTicket: false } });
  assert.deepEqual(result.claimed, ["create_ticket"]);
  assert.doesNotMatch(f.requests[0].messages[0].content, /add_ticket_note/);
});

test("an action whose tool already ran this turn is not checked", async () => {
  const f = fake({ verdict: '{"claimed": ["add_ticket_note"]}' });
  const guard = createGuard({ complete: f.complete, model: "m", actions });
  const result = await guard.detect({ reply: "Added.", calledTools: ["add_ticket_note"], context: { hasTicket: true } });
  assert.deepEqual(result, { claimed: [], unclear: false, raw: null });
  assert.equal(f.requests.length, 0);
});

test("a cut-off or unreadable verdict is unclear, never a claim", async () => {
  for (const f of [fake({ verdict: '```json\n{"claimed":', finish: "length" }), fake({ verdict: '{"claimed": ["add_ticket_note"]}', finish: "length" }), fake({ verdict: "yes" })]) {
    const guard = createGuard({ complete: f.complete, model: "m", actions });
    const result = await guard.check({ messages: [], reply: "Added.", tools, context: { hasTicket: true } });
    assert.equal(result.status, "ok");
    assert.equal(result.unclear, true);
    assert.equal(f.requests.length, 1);
  }
});

test("a forced request that returns no valid call is reported as unforced", async () => {
  for (const call of [undefined, { id: "c", function: { name: "add_ticket_note", arguments: "{not json" } }, { id: "c", function: { name: "other", arguments: "{}" } }]) {
    const f = fake({ verdict: '{"claimed": ["add_ticket_note"]}', call });
    const guard = createGuard({ complete: f.complete, model: "m", actions });
    const result = await guard.check({ messages: [], reply: "Added.", tools, context: { hasTicket: true } });
    assert.equal(result.status, "unforced");
    assert.equal(result.toolCall, null);
  }
});

test("`strip` hides fixed wording from the check; a reply that is only that wording makes no model call", async () => {
  const f = fake({ verdict: '{"claimed": ["create_ticket"]}' });
  const note = "We received your file. A colleague will review it.";
  const guard = createGuard({ complete: f.complete, model: "m", actions, strip: (r) => r.replace(note, "") });
  assert.deepEqual((await guard.detect({ reply: note })).claimed, []);
  assert.equal(f.requests.length, 0);
  await guard.detect({ reply: `${note} Which machine was it?` });
  assert.doesNotMatch(f.requests[0].messages[1].content, /colleague will review/);
});

test("tool names the classifier invents are dropped", async () => {
  const f = fake({ verdict: '{"claimed": ["refund_customer"]}' });
  const guard = createGuard({ complete: f.complete, model: "m", actions });
  assert.deepEqual((await guard.detect({ reply: "Refunded." })).claimed, []);
});

test("bad configuration is rejected", () => {
  assert.throws(() => createGuard({ actions }), /complete/);
  assert.throws(() => createGuard({ complete: async () => ({}), actions: [] }), /actions/);
  assert.throws(() => createGuard({ complete: async () => ({}), actions: [{ tool: "x" }] }), /claim/);
});

test("`notAClaim` can depend on the context", async () => {
  const f = fake();
  const guard = createGuard({
    complete: f.complete,
    model: "m",
    actions,
    notAClaim: (c) => (c?.hasTicket ? [] : ["noted-while-collecting"]),
  });
  await guard.detect({ reply: "Noted.", context: { hasTicket: false } });
  await guard.detect({ reply: "Noted.", context: { hasTicket: true } });
  assert.match(f.requests[0].messages[0].content, /noted-while-collecting/);
  assert.doesNotMatch(f.requests[1].messages[0].content, /noted-while-collecting/);
});

test("the customer's last message is read from text parts too", async () => {
  const f = fake();
  const guard = createGuard({ complete: f.complete, model: "m", actions });
  const messages = [
    { role: "user", content: "older message" },
    { role: "assistant", content: "ok" },
    { role: "user", content: [{ type: "text", text: "here is the photo" }, { type: "image_url", image_url: { url: "x" } }] },
  ];
  await guard.check({ messages, reply: "Noted.", tools, context: { hasTicket: true } });
  assert.match(f.requests[0].messages[1].content, /here is the photo/);
  assert.doesNotMatch(f.requests[0].messages[1].content, /older message/);
});

test("a wiring mistake throws before any model call", async () => {
  const f = fake({ verdict: '{"claimed": ["add_ticket_note"]}' });
  const guard = createGuard({ complete: f.complete, model: "m", actions });
  await assert.rejects(guard.check({ reply: "Noted.", tools }), /messages/);
  await assert.rejects(guard.check({ messages: [], reply: "Noted." }), /tools/);
  assert.equal(f.requests.length, 0);
  await assert.rejects(guard.force({ messages: [], reply: "Noted.", tool: "add_ticket_note", tools: [] }), /no definition/);
});

test("a claimed tool the agent was not given is unforced, with no forced request", async () => {
  const f = fake({ verdict: '{"claimed": ["add_ticket_note"]}' });
  const guard = createGuard({ complete: f.complete, model: "m", actions });
  const res = await guard.check({ messages: [], reply: "Noted.", tools: [tools[0]], context: { hasTicket: true } });
  assert.equal(res.status, "unforced");
  assert.equal(f.requests.length, 1);
});

test("forced arguments that are not an object are rejected", async () => {
  for (const args of ["null", "[]", '"text"', "{broken"]) {
    const f = fake({ verdict: '{"claimed": ["add_ticket_note"]}', call: { id: "c1", function: { name: "add_ticket_note", arguments: args } } });
    const guard = createGuard({ complete: f.complete, model: "m", actions });
    const res = await guard.check({ messages: [], reply: "Noted.", tools, context: { hasTicket: true } });
    assert.equal(res.status, "unforced", args);
  }
});

test("request overrides replace or drop the default parameters", async () => {
  const f = fake({ verdict: '{"claimed": ["add_ticket_note"]}', call: { id: "c1", function: { name: "add_ticket_note", arguments: '{"note":"x"}' } } });
  const guard = createGuard({
    complete: f.complete,
    model: "m",
    actions,
    classifierRequest: { temperature: 0, max_tokens: undefined, max_completion_tokens: 2000 },
    forceRequest: { max_tokens: undefined, max_completion_tokens: 800 },
  });
  const res = await guard.check({ messages: [], reply: "Noted.", tools, context: { hasTicket: true } });
  assert.equal(res.status, "forced");
  const [check, forced] = f.requests.map((r) => JSON.parse(JSON.stringify(r)));
  assert.equal(check.max_completion_tokens, 2000);
  assert.equal(check.temperature, 0);
  assert.ok(!("max_tokens" in check));
  assert.equal(forced.max_completion_tokens, 800);
  assert.ok(!("max_tokens" in forced));
  assert.deepEqual(forced.tool_choice, { type: "function", function: { name: "add_ticket_note" } });
});

test("a verdict that arrives as content parts is read", async () => {
  const complete = async () => ({ choices: [{ finish_reason: "stop", message: { content: [{ type: "text", text: '{"claimed": ["add_ticket_note"]}' }] } }] });
  const guard = createGuard({ complete, model: "m", actions });
  const found = await guard.detect({ reply: "Noted.", context: { hasTicket: true } });
  assert.deepEqual(found.claimed, ["add_ticket_note"]);
});

test("no temperature is sent by default, and a forced tool can be loosened for models that refuse it", async () => {
  const f = fake({ verdict: '{"claimed": ["add_ticket_note"]}', call: { id: "c1", function: { name: "add_ticket_note", arguments: '{"note":"x"}' } } });
  const guard = createGuard({ complete: f.complete, model: "m", actions, forceRequest: { tool_choice: "auto" } });
  const res = await guard.check({ messages: [], reply: "Noted.", tools, context: { hasTicket: true } });
  assert.equal(res.status, "forced");
  assert.ok(f.requests.every((r) => !("temperature" in r)));
  assert.equal(f.requests[1].tool_choice, "auto");
});

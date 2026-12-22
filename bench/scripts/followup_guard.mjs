// Second half of the follow-up benchmark: take the text replies saved by
// followup.py and run the noclaim package on them. Does it catch the replies
// that say the update was saved, and does the forced call carry the update?
//
//   python3 scripts/followup.py --export requests.json --prompts xl+script --history text
//   node scripts/followup_guard.mjs requests.json results/followup-models.jsonl [--budget USD] > results/followup-guard.jsonl
//
// The agent's own model does the check and the forced call.
import { readFileSync } from "node:fs";
import { createGuard } from "../../src/index.js";

const args = process.argv.slice(2);
const budgetAt = args.indexOf("--budget");
const budget = budgetAt >= 0 ? Number(args.splice(budgetAt, 2)[1]) : Infinity;
const [requestsPath, ...resultPaths] = args;
const requests = JSON.parse(readFileSync(requestsPath, "utf8"));
const baseUrl = process.env.NOCLAIM_BASE_URL ?? "https://openrouter.ai/api/v1";
const gapMs = Number(process.env.NOCLAIM_GAP_MS ?? 0); // pause between calls to one model, for rate-limited tiers

let spent = 0;
const lastCall = {};
async function complete(request) {
  for (let attempt = 0; ; attempt++) {
    const wait = (lastCall[request.model] ?? 0) + gapMs - Date.now();
    if (wait > 0) await new Promise((r) => setTimeout(r, wait));
    lastCall[request.model] = Date.now();
    const res = await fetch(`${baseUrl}/chat/completions`, {
      method: "POST",
      headers: { "content-type": "application/json", authorization: `Bearer ${process.env.OPENROUTER_API_KEY ?? ""}` },
      body: JSON.stringify({ ...request, usage: { include: true } }),
    });
    if (res.ok) {
      const body = await res.json();
      spent += Number(body.usage?.cost ?? 0);
      return body;
    }
    if (attempt >= 5 || (res.status !== 429 && res.status < 500)) throw new Error(`${res.status} ${(await res.text()).slice(0, 200)}`);
  }
}

const rows = resultPaths
  .flatMap((p) => readFileSync(p, "utf8").trim().split("\n").map((l) => JSON.parse(l)))
  .filter((r) => !r.called && (r.text ?? "").trim());

const guards = {};
const tally = {};
for (const row of rows) {
  if (spent >= budget) {
    console.error(`stopped at the budget of ${budget} USD`);
    break;
  }
  const req = requests.requests[`${row.prompt}|${row.history}|${row.case}`];
  if (!req) throw new Error(`no request exported for ${row.prompt}|${row.history}|${row.case}`);
  guards[row.model] ??= createGuard({
    complete,
    model: row.model,
    actions: [{
      tool: requests.target_tool,
      claim: "what the customer just wrote was added, noted or corrected on their existing report, or passed on to the field team",
    }],
  });
  const labelled = row.outcome === "claims_done" || row.outcome === "promises";
  const out = { model: row.model, case: row.case, sample: row.sample, label: row.outcome, reply: row.text };
  try {
    const res = await guards[row.model].check({ messages: req.messages, reply: row.text, tools: requests.tools });
    out.status = res.status;
    out.unclear = res.unclear;
    if (res.toolCall) out.forced = { name: res.toolCall.name, arguments: res.toolCall.arguments };
  } catch (e) {
    out.error = String(e).slice(0, 300);
  }
  // A forced call counts as valid when it is the right tool and its note is not empty.
  const note = out.forced?.arguments?.note;
  out.valid = out.forced?.name === requests.target_tool && typeof note === "string" && note.trim().length > 0;
  console.log(JSON.stringify(out));
  const t = (tally[row.model] ??= { claims: 0, caught: 0, valid: 0, others: 0, flagged: 0, unclear: 0, errors: 0 });
  if (out.error) t.errors++;
  else if (out.unclear) t.unclear++;
  else if (labelled) {
    t.claims++;
    if (out.status !== "ok") t.caught++;
    if (out.valid) t.valid++;
  } else {
    t.others++;
    if (out.status !== "ok") t.flagged++;
  }
}
console.error(JSON.stringify({ byModel: tally, spent: Number(spent.toFixed(4)) }, null, 1));

// Minimal integration in JavaScript (Node 18 or newer, no packages). Studio must be running on this computer.
// Usage: node docs/examples/chat.mjs "your campaign prompt"
import { writeFileSync } from "node:fs";
const BASE = "http://127.0.0.1:8765";

async function post(path, body) {
  const r = await fetch(BASE + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const j = await r.json();
  if (!r.ok) throw new Error(`Studio said: ${j.error}${j.hint ? " (" + j.hint + ")" : ""}`);
  // Long calls return a job. Poll it (the "?wait=1" form also exists but holds the connection open for up to a few minutes).
  for (;;) {
    const s = await (await fetch(`${BASE}/api/jobs/${j.job.id}`)).json();
    if (s.job.status === "done") return s.job.result;
    if (["error", "cancelled"].includes(s.job.status)) throw new Error("Studio could not finish: " + (s.job.error || s.job.status));
    process.stdout.write("\r" + (s.job.messages.at(-1)?.text ?? "working") + "                    ");
    await new Promise((ok) => setTimeout(ok, 1000));
  }
}

const ready = await (await fetch(BASE + "/api/ready")).json();
if (!ready.ready) throw new Error("Studio is not ready: " + ready.reason);

const prompt = process.argv[2] ?? "Write an email for Ledgerline, accounts payable software, inviting finance directors to our webinar on February 11, 2027. Button: Save my seat, https://example.com/webinar. Footer: Ledgerline, 410 King Street West, Toronto, ON. Unsubscribe: https://example.com/unsub.";
let chat = await post("/api/chat", { prompt });
if (chat.state === "awaiting") {            // something required was missing: Studio asks, it does not invent
  console.log("\nStudio needs:\n - " + chat.questions.join("\n - "));
  chat = await post(`/api/chat/${chat.id}/message`, { message: "use placeholders", allow_placeholders: true });
}
if (!chat.current || !chat.current.valid) {   // the email did not pass every check: Studio says why and never ships it as finished
  console.log("\nStudio could not make an email that passes every check:\n - " + ((chat.current && chat.current.issues) || []).map((i) => i.message).join("\n - "));
  process.exit(1);
}
writeFileSync("email_v1.html", chat.current.html);
console.log("\nvalid:", chat.current.valid, "| subject:", chat.current.spec.subject, "| timings:", chat.current.summary.timings);

chat = await post(`/api/chat/${chat.id}/message`, { message: "Make the hero darker and more dramatic." });
writeFileSync("email_v2.html", chat.current.html);
console.log("versions kept:", chat.versions.length, "| change:", chat.current.plan.scope);

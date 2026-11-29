# Local API

Base URL: `http://127.0.0.1:8765`. The service answers only on this computer. It is not exposed to the internet and has no authentication because it never leaves the loopback interface; do not forward the port. Machine readable description: `GET /api/openapi.json` (also `docs/openapi.json`).

All bodies are JSON. Errors have the shape `{"error": "plain English", "hint": "what to do"}` with a 4xx or 5xx status.

Long operations return a job. Poll `GET /api/jobs/{id}`, or add `?wait=1` to block until the job finishes.

| Method and path | Purpose |
|---|---|
| `GET /api/health` | Is it running |
| `GET /api/model` | Model, pinned revision, adapter hash check, environment, pipeline settings |
| `GET /api/schema`, `GET /api/samples` | Brief schema and 68 verified sample briefs |
| `POST /api/briefs/parse` | `{text}` to brief fields; reports what is still missing, invents nothing |
| `POST /api/briefs/validate` | Check a brief |
| `POST /api/generate` | `{brief | form | text, model: specialized|base, temperature?, seed?}` returns a job whose result holds the spec, rendered HTML, validity, attempts, time and versions |
| `POST /api/validate` | `{spec, brief}` returns `{valid, issues}` |
| `POST /api/render` | `{spec, brief}` returns HTML; refuses specifications that fail validation |
| `GET /api/history`, `GET /api/history/{id}`, `POST /api/history/{id}/edit`, `/delete` | Saved generations |
| `GET /api/eval/sets`, `POST /api/evaluations` | Start `quick`, `original44`, `final24` or `custom` runs |
| `POST /api/evaluations/import` | Parse JSON, JSONL or CSV briefs |
| `GET /api/evaluations`, `/{id}`, `/{id}/brief/{briefId}`, `/{id}/export?format=json|csv|txt` | Results and exports |
| `POST /api/comparisons`, `GET /api/comparisons`, `/{id}`, `/{id}/export` | Comparisons with provenance labels |
| `POST /api/blind`, `GET /api/blind`, `/{id}`, `POST /{id}/vote`, `/{id}/reveal`, `GET /{id}/export` | Blind sessions |
| `POST /api/materials`, `GET /api/materials`, `/{id}` | Material import |
| `GET/POST /api/external-models` | Optional configured models (off by default) |
| `GET /api/research`, `/api/research/recorded`, `/api/story` | Content behind the Understand page |

## Evaluation submit and retrieve
```
POST /api/evaluations  {"set":"custom","briefs":[...],"model":"specialized","name":"my run"}
 -> {"job": {...}, "run_id": "eval-..."}
GET  /api/evaluations/{run_id}            -> summary and per brief outcomes
GET  /api/evaluations/{run_id}/export?format=csv
```

## Examples
`docs/examples/generate.py`, `docs/examples/evaluate.py`, `docs/examples/curl.sh`.

## Natural language (version 1.2)
The model reads your prompt, designs the email, and keeps the conversation so you can ask for changes. Your original text is stored word for word in the conversation record.

| Method and path | Purpose |
|---|---|
| `GET /api/ready` | Readiness check: can this computer generate now, what is loaded (`design_model`, `prompt_reader`) |
| `POST /api/chat` | `{prompt, allow_placeholders?}` starts a conversation. Returns a job; the result is the conversation: `state` (`ready` or `awaiting`), `questions`, `interpretation` (the structured brief, what was kept, recovered, left out and why, what was assumed), `versions`, `current` (spec, rendered `html`, validity, attempts, time) |
| `GET /api/chats`, `GET /api/chat/{id}` | Saved conversations (`?full=1` adds the model's raw text) |
| `POST /api/chat/{id}/message` | `{message, allow_placeholders?}`. Answers a question, or asks for a change in plain language ("make the hero dark", "shorter subject"). The model decides whether it is a whole email change or one element; each change is a new version and the previous one is kept |
| `POST /api/chat/{id}/regenerate` | `{target}`: `email`, `subject`, `preheader`, or a section number |
| `POST /api/interpret` | `{prompt}` returns only the reading of the prompt, with no email designed. Useful for checking what the model understood |
| `GET /api/sample-prompts` | Prompts written for testing, with invented companies |
| `POST /api/comparisons` | Now also accepts `{prompt, sources, configured, configured_free, pasted}`. The prompt is read once; every model receives the same campaign. `configured_free` models receive your original prompt unchanged and write free-form HTML. `pasted` is `[{label, html}]`, for example output from Claude |

What happens when something is missing: if the prompt has no button link, footer address or unsubscribe link, the conversation comes back with `state: "awaiting"` and plain English `questions`. Nothing is invented. Send the answers as a message, or send `allow_placeholders: true` to use clearly marked placeholders.

Every result says which visual instructions the model followed by itself (`followed_by_model`) and which the Studio had to apply after the model (`directives_applied`), so the model is never credited with the Studio's work.

Minimal example: `docs/examples/chat.py`. curl: `docs/examples/curl_chat.sh`.

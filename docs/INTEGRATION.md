# Integration guide

How to call Veryn Model Studio from another program. This is a local, experimental interface for evaluation. It is not a hosted service, has no authentication and is not hardened for production use.

Every example in `docs/examples/` was run against a live Studio on the test Mac; the results are in [RELEASE_ASSURANCE.md](RELEASE_ASSURANCE.md).

## 1. Start it

| How | Command |
|---|---|
| Double click (macOS) | `Launch Veryn Model Studio.command` |
| From a terminal | `.venv/bin/python -m studio.server` |

| Variable | Default | Meaning |
|---|---|---|
| `STUDIO_PORT` | `8765` | Port |
| `STUDIO_HOST` | `127.0.0.1` | Address to listen on. Leave it on loopback unless you have a reason. |
| `STUDIO_HOME` | `~/Veryn Model Studio Data` | Where conversations, history and evaluations are stored |
| `HF_HOME` | Hugging Face default | Where the base model is cached |

## 2. Check readiness

```
GET /api/ready
{"ready": true, "studio_version": "1.2.0", "api": "1.2", "busy": false,
 "loaded": {"design_model": "specialized", "prompt_reader": "base"}}
```

`ready: false` carries a plain-English `reason`. The server answers within a second of starting; the models load on the first request.

## 3. Submit a prompt

```
POST /api/chat            {"prompt": "<your campaign prompt>", "allow_placeholders": false}
```

The call returns a job immediately. Either poll `GET /api/jobs/{id}` until `status` is `done`, or add `?wait=1` to hold the connection until it finishes. The result is the conversation:

| Field | Meaning |
|---|---|
| `id` | Conversation id |
| `state` | `ready`, or `awaiting` when something required is missing (see `questions`) |
| `questions` | Plain-English questions. Nothing is invented. |
| `interpretation` | The brief that was read from your prompt, plus what was kept, recovered, removed, assumed or left as a placeholder |
| `current` | The latest valid version: `spec`, `html`, `valid`, `issues`, `summary.timings`, `directives_applied`, `studio_repairs` |
| `versions` | Every version, in order. Rejected changes are listed under `rejected`. |

## 4. Continue the conversation

```
POST /api/chat/{id}/message   {"message": "Change the button to say Book a private demo and do not touch anything else."}
POST /api/chat/{id}/message   {"message": "Give me three substantially different creative directions."}
POST /api/chat/{id}/regenerate {"target": "email"}     # a full redesign, only when you ask for it
```

The service decides the scope of a message (the whole email, subject, preview text, one section, the button, or directions) and returns `current.plan.scope`. A change that cannot be made cleanly leaves the current email untouched; the reply says why.

## 5. Retrieve the HTML

`current.html` is one self-contained email HTML document. `GET /api/chat/{id}` returns it again at any time, and each entry of `versions` holds its own `html`.

## 6. Errors

Errors are JSON, `{"error": "plain English", "hint": "what to do"}`, with these statuses.

| Status | When |
|---|---|
| 400 | Missing or empty `prompt` or `message` |
| 403 | Request did not come from this computer |
| 404 | Unknown conversation, job or route |
| 413 | A prompt longer than 40,000 characters (about 6,600 words) |
| 500 | Unexpected failure, with a plain reason. Details are in the Studio log. |

A job can also end as `error` or `cancelled`; `job.error` explains. If the prompt reader cannot produce a usable brief, the job fails with a message that says so; it does not guess.

## 7. Formats

Requests and responses are UTF-8 JSON. HTML is a string inside the JSON. Evaluation runs export as JSON, CSV or text. `docs/openapi.json` (and `GET /api/openapi.json`) describes every route.

## 8. Examples

| Language | File |
|---|---|
| Python (standard library) | `docs/examples/chat.py` |
| JavaScript (Node 18 or newer, no packages) | `docs/examples/chat.mjs` |
| curl | `docs/examples/curl_chat.sh` |

## 9. Latency and hardware

Measured numbers, with the hardware they were measured on, are in [RELEASE_ASSURANCE.md](RELEASE_ASSURANCE.md#performance). In short, on an Apple M5 with 16 GB: a standard campaign takes 22 to 31 seconds, a complex campaign 47 to 121 seconds, and a conversational revision 1 to 25 seconds. Reading a prompt takes a fraction of the time it takes to design the email, and both depend on prompt length. The first request after starting loads two models and takes longer. A single worker processes one job at a time; further requests queue.

## 10. Local network use

By default the service listens on `127.0.0.1` and refuses requests that do not come from this computer. To let another machine on a trusted local network call it, set `STUDIO_HOST` to the address to listen on. There is no authentication, so do this only on a network you control. Do not expose the port to the internet. Hosted or production use is out of scope for this release.

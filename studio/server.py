"""Local web server and API. Standard library only. Binds to 127.0.0.1 unless STUDIO_HOST is set deliberately."""
import base64, io, json, mimetypes, re, sys, threading, time, traceback, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from . import __version__, config, store, briefs as B, engine as eng, jobs as J, evals as E, compare as C, materials as M, interpret as I, chat as CH

ENGINE = None
INTERP = None      # Interpreter: reads prompts with the untuned model on its own engine, so the design model stays loaded
JOBS = None
STATE = {"started": time.time(), "warm": None}
ROUTES = []


def route(method, pattern, summary, body=None):
    def deco(fn):
        ROUTES.append((method, re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", pattern) + "$"), fn, pattern, summary, body))
        return fn
    return deco


class ApiError(Exception):
    def __init__(self, code, msg, hint=None):
        self.code, self.msg, self.hint = code, msg, hint


def need(d, k):
    if not isinstance(d, dict) or d.get(k) in (None, ""):
        raise ApiError(400, f"'{k}' is required")
    return d[k]


MAX_PROMPT_CHARS = 40000


def need_text(d, k):
    """A required free text field: not empty after trimming, a string, not absurdly long. Plain English errors."""
    v = need(d, k)
    if not isinstance(v, str):
        raise ApiError(400, f"'{k}' must be text")
    v = v.strip()
    if not v:
        raise ApiError(400, f"'{k}' is empty. Paste or type your campaign instructions.")
    if len(v) > MAX_PROMPT_CHARS:
        raise ApiError(413, f"That is {len(v):,} characters. The limit is {MAX_PROMPT_CHARS:,} (about {MAX_PROMPT_CHARS // 6:,} words). Paste only the campaign instructions, not the whole project.")
    return v


def resolve_brief(d):
    """Accept a full brief, a form, or free text. Returns a complete, validated brief."""
    if d.get("brief"):
        b = B.complete(d["brief"])
    elif d.get("form"):
        b = B.complete(B.from_form(d["form"]))
    elif d.get("text"):
        b, unfilled = B.from_text(d["text"])
        b = B.complete(b)
    else:
        raise ApiError(400, "Send a 'brief' (full schema), a 'form', or 'text'.", "See /api/schema and /api/samples.")
    errs = B.validate_brief(b)
    if errs:
        raise ApiError(422, "The brief is not complete: " + "; ".join(errs), "Fix these fields and try again.")
    return b


def history_save(rec):
    store.write(store.collection("history") / f"{rec['id']}.json", rec)


# ---------- routes ----------
@route("GET", "/api/health", "Is the service running")
def r_health(q, d):
    return {"status": "ok", "version": __version__, "uptime_seconds": round(time.time() - STATE["started"]), "busy": JOBS.busy()}


@route("GET", "/api/ready", "Readiness: can this computer generate right now, and what is loaded")
def r_ready(q, d):
    ok, why = eng.MLXBackend.available() if isinstance(ENGINE.backend, eng.MLXBackend) else (True, None)
    return {"ready": bool(ok), "reason": why, "studio_version": __version__, "api": "1.2", "busy": JOBS.busy(),
            "loaded": {"design_model": getattr(ENGINE.backend, "kind", None), "prompt_reader": getattr(INTERP.engine.backend, "kind", None)},
            "note": "The first request in a session also loads the models, which takes longer."}


@route("GET", "/api/model", "Model, adapter and environment information")
def r_model(q, d):
    ok, why = eng.MLXBackend.available()
    man = config.MANIFEST
    return {"studio_version": __version__, "inference_available": ok, "inference_unavailable_reason": why,
            "specialized": {"label": config.MODEL_LABEL, "base_model": config.BASE_REPO, "base_revision": config.BASE_REVISION, "adapter": config.ADAPTER_NAME,
                            "adapter_path": str(config.ADAPTER_PATH.relative_to(config.REPO_ROOT)), "adapter_files": man.get("adapter", {})},
            "base": {"label": config.BASE_LABEL, "base_model": config.BASE_REPO, "base_revision": config.BASE_REVISION},
            "loaded_now": getattr(ENGINE.backend, "kind", None), "pipeline": {"prompt_version": eng.PROMPT_VERSION, "condition": config.CONDITION, "max_attempts": config.MAX_ATTEMPTS, "max_tokens": config.MAX_TOKENS, "seed": config.SEED, "temperature": 0.0},
            "adapter_verified": verify_adapter(), "environment": ENGINE.environment(), "data_folder": str(config.HOME), "warm": STATE["warm"]}


_ADAPTER_CHECK = {}


def verify_adapter():
    if _ADAPTER_CHECK:
        return _ADAPTER_CHECK
    import hashlib
    man = (config.MANIFEST.get("adapter") or {})
    res = {"checked": False}
    try:
        for name, want in man.items():
            p = config.ADAPTER_PATH / name
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            res[name] = {"sha256": h, "matches_release": h == want}
        res["checked"] = bool(man)
        res["all_match"] = bool(man) and all(v["matches_release"] for k, v in res.items() if isinstance(v, dict))
    except Exception as e:  # noqa
        res = {"checked": False, "error": str(e)}
    _ADAPTER_CHECK.update(res)
    return _ADAPTER_CHECK


@route("GET", "/api/schema", "The campaign brief schema")
def r_schema(q, d):
    return {"fields": B.SCHEMA, "required": B.REQUIRED, "example": json.loads((config.RELEASE / "3_Adapter" / "examples" / "example_brief.json").read_text())[0] if (config.RELEASE / "3_Adapter" / "examples" / "example_brief.json").exists() else None}


@route("GET", "/api/samples", "Verified sample briefs from the research benchmarks")
def r_samples(q, d):
    return {"samples": [{"id": s["id"], "group": s["group"], "label": s["label"], "brief": s["brief"]} for s in B.load_samples()]}


@route("POST", "/api/briefs/parse", "Advanced: quick rule based reader for labelled lines (Brand:, Audience:, Button:). Not model driven. Use /api/chat for natural language.", {"text": "string"})
def r_parse(q, d):
    b, unfilled = B.from_text(need(d, "text"))
    return {"brief": b, "unfilled": unfilled, "problems": B.validate_brief(B.complete(b))}


@route("GET", "/api/sample-prompts", "Example prompts written for testing. They use invented companies.")
def r_sample_prompts(q, d):
    return {"items": json.loads((config.DATA / "sample_prompts.json").read_text()),
            "note": "Written for testing the prompt reader. They use invented companies. Paste your own to test the real thing."}


@route("POST", "/api/interpret", "Read a natural language prompt with the model and return the structured brief, what was kept, recovered, removed or asked (no email is designed)",
       {"prompt": "string", "allow_placeholders": "boolean, optional"})
def r_interpret(q, d):
    text = need_text(d, "prompt")

    def work(progress):
        res = INTERP.run(text, allow_placeholders=bool(d.get("allow_placeholders")), progress=progress)
        return dict(CH.interpretation_view(res), source_prompt=text)
    j = JOBS.submit("interpret", "Read prompt", work)
    return wait_job(j) if q.get("wait") else {"job": j.view()}


def _chat_job(title, fn, wait, q):
    j = JOBS.submit("chat", title, fn)
    return wait_job(j) if q.get("wait") else {"job": j.view()}


@route("POST", "/api/chat", "Start a conversation from a natural language prompt: the model reads it, designs the email, returns the session (add ?wait=1 to block)",
       {"prompt": "string: the full campaign instructions in your own words", "allow_placeholders": "boolean, optional: use clearly marked placeholders for missing links or address"})
def r_chat_start(q, d):
    text = need_text(d, "prompt")
    allow = bool(d.get("allow_placeholders"))

    def work(progress):
        rec = CH.new_session(text)
        CH.say(rec, "user", text)
        CH.start_or_continue(rec, INTERP, ENGINE, progress, allow)
        return CH.view(rec)
    return _chat_job("Chat: new prompt", work, q.get("wait"), q)


@route("GET", "/api/chats", "Saved conversations")
def r_chats(q, d):
    rows = store.list_dir(store.collection("chats"))
    return {"items": [{"id": r["id"], "created": r["created"], "updated": r.get("updated"), "state": r["state"], "title": (r.get("interpretation") or {}).get("brief", {}).get("brand") or r["source_prompt"][:50],
                       "versions": len(r["versions"])} for r in rows]}


@route("GET", "/api/chat/{id}", "One conversation: messages, the interpretation, and every version of the email")
def r_chat_get(q, d, id):
    r = CH.load(id)
    if not r:
        raise ApiError(404, "No such conversation")
    return CH.view(r, full=bool(q.get("full")))


@route("GET", "/api/chat/{id}/package", "Download one version as a zip for sending: index.html plus its images as separate files under assets/ (?version=N, default the latest). The html in the conversation embeds images for preview and can be several megabytes.")
def r_chat_package(q, d, id):
    r = CH.load(id)
    if not r:
        raise ApiError(404, "No such conversation")
    vs = r.get("versions") or []
    n = int(q.get("version") or (vs[-1]["n"] if vs else 0))
    v = next((x for x in vs if x["n"] == n), None)
    if not v or not v.get("spec") or not v.get("valid"):
        raise ApiError(404, "No valid version to package", "Pick a version that passed the checks.")
    import io, zipfile
    html, assets = eng.render_package(v["spec"], v["brief"])
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("index.html", html)
        for name, data in assets.items():
            z.writestr("assets/" + name, data)
        z.writestr("README.txt", "Upload the assets folder to a public web address your email platform can reach and change the assets/ prefix in index.html to that address, or import the whole folder if your platform accepts it. Many email clients do not display images embedded in the HTML.\n")
    return Raw(buf.getvalue(), "application/zip", f"email-v{n}.zip")


@route("POST", "/api/chat/{id}/message", "Say something in the conversation: answer a question, or ask for a change in plain language",
       {"message": "string", "allow_placeholders": "boolean, optional"})
def r_chat_msg(q, d, id):
    r = CH.load(id)
    if not r:
        raise ApiError(404, "No such conversation")
    text = need_text(d, "message")
    allow = bool(d.get("allow_placeholders"))

    def work(progress):
        rec = CH.load(id)
        CH.handle_message(rec, text, INTERP, ENGINE, progress, allow)
        return CH.view(rec)
    return _chat_job("Chat: message", work, q.get("wait"), q)


@route("POST", "/api/chat/{id}/regenerate", "Regenerate the whole email or one element", {"target": "email | subject | preheader | a section number"})
def r_chat_regen(q, d, id):
    r = CH.load(id)
    if not r or not r["versions"]:
        raise ApiError(404, "No such conversation, or nothing has been generated yet")
    target = str(d.get("target", "email"))
    n = len(r["versions"][-1]["spec"].get("sections", [])) if r["versions"][-1].get("spec") else 0
    if target not in ("email", "subject", "preheader") and not (target.isdigit() and 1 <= int(target) <= n):
        raise ApiError(400, f"target must be email, subject, preheader or a section number from 1 to {n}")

    def work(progress):
        rec = CH.load(id)
        CH.regenerate(rec, target, ENGINE, progress)
        return CH.view(rec)
    return _chat_job("Chat: regenerate", work, q.get("wait"), q)


@route("POST", "/api/briefs/validate", "Check a brief against the schema", {"brief": "object"})
def r_vbrief(q, d):
    errs = B.validate_brief(B.complete(need(d, "brief")))
    return {"valid": not errs, "problems": errs}


@route("POST", "/api/generate", "Generate a campaign email (add ?wait=1 to block until finished)",
       {"brief|form|text": "input", "model": "specialized|base", "regenerate_seed": "integer, optional", "temperature": "number, optional"})
def r_generate(q, d):
    b = resolve_brief(d)
    kind = d.get("model", "specialized")
    if kind not in ("specialized", "base"):
        raise ApiError(400, "model must be 'specialized' or 'base'")
    temp = float(d.get("temperature", 0.0))
    seed = int(d.get("seed", config.SEED))

    def work(progress):
        t0 = time.time()
        progress("Loading the model (first run of a session takes longer)")
        rec, spec, html = ENGINE.generate_one(b, kind, temp=temp, seed=seed, progress=progress)
        hid = store.new_id("gen")
        out = {"id": hid, "created": time.time(), "brief": b, "model_kind": kind, "model_label": config.MODEL_LABEL if kind == "specialized" else config.BASE_LABEL,
               "provenance": "live", "spec": spec, "html": html, "valid": bool(spec is not None and rec["final_ok"]), "record": rec, "edited": False,
               "summary": {"seconds": rec["total_seconds"], "attempts": rec["attempt_count"], "first_attempt_valid": rec["first_attempt_ok"], "peak_memory_gb": rec["peak_memory_gb"]},
               "version": {"studio": __version__, "base": config.BASE_REPO, "revision": config.BASE_REVISION, "adapter": rec["adapter"], "prompt": eng.PROMPT_VERSION}}
        history_save(out)
        return out
    j = JOBS.submit("generate", f"Generate: {b.get('brand')}", work)
    if q.get("wait"):
        return wait_job(j)
    return {"job": j.view()}


def wait_job(j, timeout=3600):
    t0 = time.time()
    while j.status in ("queued", "running") and time.time() - t0 < timeout:
        time.sleep(0.25)
    return {"job": j.view()}


@route("GET", "/api/jobs", "Recent jobs")
def r_jobs(q, d):
    return {"jobs": JOBS.recent()}


@route("GET", "/api/jobs/{id}", "One job with progress")
def r_job(q, d, id):
    j = JOBS.get(id)
    if not j:
        raise ApiError(404, "No such job")
    return {"job": j.view()}


@route("POST", "/api/jobs/{id}/cancel", "Cancel a queued or running job")
def r_cancel(q, d, id):
    j = JOBS.get(id)
    if not j:
        raise ApiError(404, "No such job")
    j.cancel = True
    return {"job": j.view()}


@route("POST", "/api/validate", "Validate a design specification against a brief", {"spec": "object", "brief": "object"})
def r_validate(q, d):
    b = B.complete(need(d, "brief"))
    issues = eng.validate_spec(d.get("spec"), b)
    return {"valid": not issues, "issues": issues}


@route("POST", "/api/render", "Render a valid specification to email HTML", {"spec": "object", "brief": "object"})
def r_render(q, d):
    b = B.complete(need(d, "brief"))
    issues = eng.validate_spec(d.get("spec"), b)
    if issues:
        raise ApiError(422, "The specification does not pass validation, so it was not rendered.", json.dumps(issues[:5]))
    html, notes = eng.render_spec(d["spec"], b)
    return {"html": html, "notes": notes}


@route("GET", "/api/history", "Saved generations")
def r_history(q, d):
    rows = store.list_dir(store.collection("history"))
    return {"items": [{"id": r["id"], "created": r["created"], "brand": r["brief"].get("brand"), "goal": r["brief"].get("goal"), "valid": r["valid"], "model_label": r["model_label"], "edited": r.get("edited"), "summary": r.get("summary")} for r in rows]}


@route("GET", "/api/history/{id}", "One saved generation")
def r_hist_one(q, d, id):
    r = store.read(store.collection("history") / f"{id}.json")
    if not r:
        raise ApiError(404, "No such saved item")
    return r


@route("POST", "/api/history/{id}/edit", "Save an edited specification, re-validate and re-render", {"spec": "object"})
def r_hist_edit(q, d, id):
    r = store.read(store.collection("history") / f"{id}.json")
    if not r:
        raise ApiError(404, "No such saved item")
    issues = eng.validate_spec(d.get("spec"), r["brief"])
    html = None
    if not issues:
        html, _ = eng.render_spec(d["spec"], r["brief"])
    new = dict(r, id=store.new_id("gen"), created=time.time(), spec=d["spec"], html=html, valid=not issues, edited=True, edit_issues=issues, provenance="edited by you", parent=id)
    history_save(new)
    return new


@route("POST", "/api/history/{id}/delete", "Delete a saved item")
def r_hist_del(q, d, id):
    p = store.collection("history") / f"{id}.json"
    if p.exists():
        p.unlink()
    return {"deleted": id}


@route("GET", "/api/eval/sets", "Available evaluation sets")
def r_sets(q, d):
    return {"sets": {k: {"title": v["title"], "desc": v["desc"], "count": len(v["briefs"])} for k, v in E.sets().items()}}


@route("POST", "/api/evaluations", "Start an evaluation run", {"set": "quick|original44|final24|custom", "briefs": "list (for custom)", "model": "specialized|base", "name": "string"})
def r_eval_start(q, d):
    s = d.get("set", "quick")
    if s == "custom":
        lst = [B.complete(b) for b in need(d, "briefs")]
        probs = [e for b in lst for e in B.validate_brief(b)]
        if probs:
            raise ApiError(422, "Some briefs are incomplete: " + "; ".join(probs[:5]))
        name = d.get("name") or "Custom evaluation"
    else:
        sets = E.sets()
        if s not in sets:
            raise ApiError(400, "set must be one of quick, original44, final24, custom")
        lst, name = sets[s]["briefs"], d.get("name") or sets[s]["title"]
    kind = d.get("model", "specialized")
    rid = store.new_id("eval")
    j = JOBS.submit("evaluation", f"Evaluation: {name}", lambda progress: E.run(ENGINE, name, lst, kind, rid, progress))
    j.run_id = rid
    return {"job": j.view(), "run_id": rid}


@route("POST", "/api/evaluations/import", "Import custom briefs (JSON, JSONL or CSV, sent as base64 or text)", {"filename": "string", "content_base64|content": "file"})
def r_eval_import(q, d):
    data = base64.b64decode(d["content_base64"]) if d.get("content_base64") else need(d, "content")
    items, problems = E.parse_import(need(d, "filename"), data)
    return {"briefs": items, "accepted": len(items), "problems": problems}


@route("GET", "/api/evaluations", "Past evaluation runs")
def r_eval_list(q, d):
    rows = []
    for p in sorted((store.collection("evaluations")).glob("*/run.json"), reverse=True):
        r = store.read(p)
        if r:
            rows.append({k: r.get(k) for k in ("id", "name", "model_kind", "status", "started", "label", "summary")})
    return {"runs": rows}


@route("GET", "/api/evaluations/{id}", "One evaluation run")
def r_eval_one(q, d, id):
    r = store.read(store.collection("evaluations") / id / "run.json")
    if not r:
        raise ApiError(404, "No such evaluation")
    return r


@route("GET", "/api/evaluations/{id}/brief/{bid}", "Inspect one brief of a run: attempts, issues, output")
def r_eval_brief(q, d, id, bid):
    base = store.collection("evaluations") / id
    rec = store.read(base / "records" / f"{bid}.json")
    if not rec:
        raise ApiError(404, "No such brief in this run")
    h = base / "html" / f"{bid}.html"
    return {"record": rec, "spec": store.read(base / "spec" / f"{bid}.json"), "html": h.read_text() if h.exists() else None}


@route("GET", "/api/evaluations/{id}/export", "Export a run as json, csv or txt (?format=)")
def r_eval_export(q, d, id):
    r = store.read(store.collection("evaluations") / id / "run.json")
    if not r:
        raise ApiError(404, "No such evaluation")
    f = q.get("format", "json")
    if f == "csv":
        return Raw(E.export_csv(r), "text/csv", f"{id}.csv")
    if f == "txt":
        return Raw(E.export_readable(r), "text/plain", f"{id}.txt")
    return Raw(json.dumps(r, indent=1), "application/json", f"{id}.json")


@route("GET", "/api/research/recorded", "Recorded results from the research (clearly labeled historical)")
def r_recorded(q, d):
    return json.loads((config.DATA / "research.json").read_text())["recorded_results"]


@route("POST", "/api/comparisons", "Compare outputs for one campaign. Give the original prompt (read by the model once, then used by every model) or a structured brief.",
       {"prompt|brief|form|text": "input", "sources": "list of specialized, base, recorded, imported", "configured": "list of configured model names (same structured brief)",
        "configured_free": "list of configured model names that receive the original prompt and write free-form HTML", "pasted": "list of {label, html}: outputs you supply, for example from Claude"})
def r_cmp(q, d):
    sources = d.get("sources") or ["specialized", "base", "recorded"]
    if d.get("prompt"):
        text = d["prompt"]

        def work(progress):
            res = INTERP.run(text, allow_placeholders=True, progress=progress)
            c = C.run_comparison(ENGINE, res["brief"], sources, progress, d.get("configured"), prompt=text, interpretation=CH.interpretation_view(res),
                                 free=d.get("configured_free"), pasted=d.get("pasted"))
            return c
        j = JOBS.submit("comparison", "Compare: prompt", work)
        return wait_job(j) if q.get("wait") else {"job": j.view()}
    b = resolve_brief(d)
    j = JOBS.submit("comparison", f"Compare: {b.get('brand')}", lambda progress: C.run_comparison(ENGINE, b, sources, progress, d.get("configured"), pasted=d.get("pasted")))
    if q.get("wait"):
        return wait_job(j)
    return {"job": j.view()}


@route("GET", "/api/comparisons", "Saved comparisons")
def r_cmp_list(q, d):
    return {"items": [{"id": c["id"], "created": c["created"], "brand": c["brief"].get("brand"), "goal": c["brief"].get("goal"), "sources": [e["label"] for e in c["entries"]]} for c in store.list_dir(store.collection("comparisons"))]}


@route("GET", "/api/comparisons/{id}", "One comparison")
def r_cmp_one(q, d, id):
    c = store.read(store.collection("comparisons") / f"{id}.json")
    if not c:
        raise ApiError(404, "No such comparison")
    return c


CRITERIA = ["instruction_adherence", "factual_accuracy", "visual_sophistication", "brand_fidelity", "messaging_quality", "creative_originality", "overall_usefulness"]


@route("POST", "/api/comparisons/{id}/assessment", "Save a person's own 1 to 5 ratings for one output of a comparison. Stored separately from the automated checks and never filled in by Studio",
       {"entry": "integer: index of the output", "ratings": "object: any of " + ", ".join(CRITERIA) + " (1 to 5)", "notes": "string, optional", "rater": "string, optional"})
def r_cmp_assess(q, d, id):
    c = r_cmp_one(q, d, id)
    try:
        i = int(d.get("entry"))
    except Exception:
        raise ApiError(400, "'entry' must be the number of an output in this comparison")
    if not 0 <= i < len(c["entries"]):
        raise ApiError(400, f"'entry' must be between 0 and {len(c['entries']) - 1}")
    rt = d.get("ratings") or {}
    clean = {}
    for k, v in rt.items():
        if k not in CRITERIA:
            raise ApiError(400, f"Unknown criterion '{k}'. Use: " + ", ".join(CRITERIA))
        if not isinstance(v, int) or not 1 <= v <= 5:
            raise ApiError(400, f"'{k}' must be a whole number from 1 to 5")
        clean[k] = v
    a = c.setdefault("assessments", {})
    a[str(i)] = {"ratings": clean, "notes": str(d.get("notes", ""))[:2000], "rater": str(d.get("rater", ""))[:80], "saved": time.time(),
                 "note": "A person's judgement. Studio never fills these in."}
    store.write(store.collection("comparisons") / f"{id}.json", c)
    return {"saved": True, "assessment": a[str(i)]}


@route("GET", "/api/comparisons/{id}/export", "Export a comparison as JSON")
def r_cmp_export(q, d, id):
    c = r_cmp_one(q, d, id)
    return Raw(json.dumps(c, indent=1), "application/json", f"{id}.json")


@route("POST", "/api/blind", "Create a blind session from saved comparisons", {"name": "string", "comparisons": "list of comparison ids"})
def r_blind_new(q, d):
    s = C.create_blind(d.get("name"), need(d, "comparisons"))
    if not s["items"]:
        raise ApiError(422, "None of those comparisons has two or more rendered emails to compare.")
    return C.blind_public(s)


@route("GET", "/api/blind", "Blind sessions")
def r_blind_list(q, d):
    return {"items": [{"id": s["id"], "name": s["name"], "created": s["created"], "revealed": s["revealed"], "pairs": len(s["items"]), "voted": sum(1 for i in s["items"] if i["vote"])} for s in store.list_dir(store.collection("blind"))]}


@route("GET", "/api/blind/{id}", "A blind session (identities hidden until revealed)")
def r_blind_get(q, d, id):
    s = store.read(store.collection("blind") / f"{id}.json")
    if not s:
        raise ApiError(404, "No such session")
    return C.blind_public(s)


@route("POST", "/api/blind/{id}/vote", "Record a preference and reason", {"index": "integer", "pick": "A|B|...|tie", "reason": "string"})
def r_blind_vote(q, d, id):
    try:
        return C.blind_vote(id, int(need(d, "index")), need(d, "pick"), d.get("reason", ""), d.get("technical_note", ""))
    except ValueError as e:
        raise ApiError(400, str(e))


@route("POST", "/api/blind/{id}/reveal", "Reveal identities after voting")
def r_blind_rev(q, d, id):
    try:
        return C.blind_reveal(id)
    except ValueError as e:
        raise ApiError(409, str(e))


@route("GET", "/api/blind/{id}/export", "Export a revealed session")
def r_blind_exp(q, d, id):
    s = store.read(store.collection("blind") / f"{id}.json")
    if not s or not s["revealed"]:
        raise ApiError(409, "Reveal the session before exporting it.")
    slim = {"id": s["id"], "name": s["name"], "items": [{"brief_id": i["brief_id"], "vote": i["vote"], "options": [{k: o[k] for k in ("key", "source", "label", "provenance", "valid")} for o in i["options"]]} for i in s["items"]]}
    return Raw(json.dumps(slim, indent=1), "application/json", f"{id}.json")


@route("POST", "/api/materials", "Import a material (brief, email, app output, specialized output, ideal reference)", {"kind": "string", "brand": "string", "campaign": "string", "name": "string", "content": "text"})
def r_mat_add(q, d):
    content = base64.b64decode(d["content_base64"]) if d.get("content_base64") else need(d, "content")
    try:
        return M.add(d, content, d.get("filename"))
    except ValueError as e:
        raise ApiError(400, str(e))


@route("GET", "/api/materials", "Imported materials by brand and campaign")
def r_mat_tree(q, d):
    return {"tree": M.tree(), "kinds": M.KINDS}


@route("GET", "/api/materials/{id}", "One imported material")
def r_mat_one(q, d, id):
    m = M.get(id)
    if not m:
        raise ApiError(404, "No such material")
    return m


@route("GET", "/api/external-models", "Optional external models (off unless configured)")
def r_ext(q, d):
    cfg = C.CFG()
    return {"models": [{k: v for k, v in m.items() if k != "api_key"} for m in cfg.get("models", [])], "note": "Keys are never stored. Set the named environment variable before starting Studio."}


@route("POST", "/api/external-models", "Add an OpenAI compatible external model", {"name": "string", "endpoint": "https://.../v1", "model": "string", "api_key_env": "ENV_VAR_NAME"})
def r_ext_add(q, d):
    for k in ("name", "endpoint", "model"):
        need(d, k)
    if "api_key" in d:
        raise ApiError(400, "Do not send keys. Put the key in an environment variable and give its name as api_key_env.")
    cfg = C.CFG()
    cfg["models"] = [m for m in cfg.get("models", []) if m["name"] != d["name"]] + [{k: d.get(k) for k in ("name", "endpoint", "model", "api_key_env", "no_key")}]
    store.write(config.HOME / "external_models.json", cfg)
    return {"ok": True}


@route("GET", "/api/research", "Research results and evidence")
def r_research(q, d):
    return json.loads((config.DATA / "research.json").read_text())


@route("GET", "/api/story", "How the model was built")
def r_story(q, d):
    s = json.loads((config.DATA / "build_story.json").read_text())
    ex = s.get("training_example", {})
    f = config.RELEASE / "1_Dataset" / "data" / "ft_v20" / "train.jsonl"
    try:
        for ln in f.read_text().splitlines():
            if '"id": "tn01"' in ln or '"id":"tn01"' in ln:
                ex["record"] = json.loads(ln)
                break
    except Exception:
        pass
    s["training_example"] = ex
    return s


@route("GET", "/api/openapi.json", "Machine readable API description")
def r_openapi(q, d):
    return openapi()


def openapi():
    paths = {}
    for m, rx, fn, pat, summ, body in ROUTES:
        op = {"summary": summ, "responses": {"200": {"description": "OK"}, "4XX": {"description": "Error object {error, hint}"}}}
        if body:
            op["requestBody"] = {"content": {"application/json": {"schema": {"type": "object", "description": json.dumps(body)}}}}
        paths.setdefault(pat, {})[m.lower()] = op
    return {"openapi": "3.0.3", "info": {"title": "Veryn Model Studio local API", "version": __version__, "description": "Runs on this computer only (127.0.0.1). Not exposed to the internet by default."}, "servers": [{"url": f"http://127.0.0.1:{config.PORT}"}], "paths": paths}


class Raw:
    def __init__(self, data, ctype, filename=None):
        self.data, self.ctype, self.filename = data, ctype, filename


# ---------- HTTP ----------
class H(BaseHTTPRequestHandler):
    server_version = "VerynStudio/" + __version__

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json", extra=None):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _local_ok(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        if config.HOST in ("127.0.0.1", "localhost") and host not in ("127.0.0.1", "localhost", "[::1]"):
            return False
        o = self.headers.get("Origin")
        if o and self.command == "POST":
            oh = urllib.parse.urlparse(o).hostname
            if oh not in ("127.0.0.1", "localhost", "[::1]") and config.HOST in ("127.0.0.1", "localhost"):
                return False
        return True

    def _handle(self):
        if not self._local_ok():
            return self._send(403, json.dumps({"error": "Requests must come from this computer.", "hint": "Studio only answers on 127.0.0.1."}))
        u = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        if u.path.startswith("/api/"):
            d = {}
            if self.command == "POST":
                n = int(self.headers.get("Content-Length") or 0)
                if n > 50_000_000:
                    return self._send(413, json.dumps({"error": "That upload is too large (limit 50 MB)."}))
                raw = self.rfile.read(n) if n else b""
                try:
                    d = json.loads(raw) if raw else {}
                except Exception:
                    return self._send(400, json.dumps({"error": "The request body is not valid JSON."}))
            for m, rx, fn, pat, summ, body in ROUTES:
                if m != self.command:
                    continue
                mt = rx.match(u.path)
                if mt:
                    try:
                        out = fn(q, d, **mt.groupdict())
                    except ApiError as e:
                        return self._send(e.code, json.dumps({"error": e.msg, "hint": e.hint}))
                    except Exception as e:  # noqa
                        sys.stderr.write(traceback.format_exc())
                        return self._send(500, json.dumps({"error": J.plain_error(e), "hint": "Details are in the Studio log."}))
                    if isinstance(out, Raw):
                        return self._send(200, out.data, out.ctype, {"Content-Disposition": f'attachment; filename="{out.filename}"'} if out.filename else None)
                    return self._send(200, json.dumps(out))
            return self._send(404, json.dumps({"error": "Unknown API path", "hint": "See /api/openapi.json"}))
        # static
        p = u.path.lstrip("/") or "index.html"
        f = (config.WEB / p).resolve()
        if not str(f).startswith(str(config.WEB.resolve())) or not f.is_file():
            f = config.WEB / "index.html"
        ct = mimetypes.guess_type(str(f))[0] or "application/octet-stream"
        self._send(200, f.read_bytes(), ct + ("; charset=utf-8" if ct.startswith("text") or "javascript" in ct else ""))

    do_GET = do_POST = _handle


def make_server(engine=None, host=None, port=None, interp_engine=None):
    global ENGINE, JOBS, INTERP
    ENGINE = engine or eng.Engine()
    INTERP = I.Interpreter(interp_engine or eng.Engine())
    try:
        ENGINE.set_prefix_briefs(json.loads((config.BENCH_DIR / "valid44.json").read_text()))
    except Exception:
        pass
    JOBS = J.JobManager()
    return ThreadingHTTPServer((host or config.HOST, config.PORT if port is None else port), H)


def main():
    srv = make_server()
    print(f"Veryn Model Studio {__version__} is running at http://{config.HOST}:{config.PORT}", flush=True)
    if "--warm" in sys.argv:
        def warm():
            def w(progress):
                progress("Loading the specialized model and the prompt reader")
                ENGINE.use("specialized")
                INTERP.engine.use("base")
                return {"load_seconds": ENGINE.backend.load_seconds, "prefix_seconds": ENGINE.backend.prefix_seconds}
            j = JOBS.submit("warm", "Warm up", w)
            STATE["warm"] = j.id
        warm()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Version 1.2 release assurance against a RUNNING Studio with the REAL model (no stand-ins).
Usage: assurance_12.py BASE_URL OUT_DIR [section ...]   sections: veryn mandate memory stress perf compare
Every check records what was sent and what came back in results.json; nothing is marked passing by default."""
import json, pathlib, re, sys, threading, time, urllib.request, urllib.error, traceback

BASE = sys.argv[1].rstrip("/")
OUT = pathlib.Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
ONLY = sys.argv[3:]
ROOT = pathlib.Path(__file__).resolve().parent.parent
R = {"base": BASE, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "sections": {}}


def save():
    (OUT / "results.json").write_text(json.dumps(R, indent=1, default=str))


def call(path, body=None, timeout=900):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except Exception:  # noqa
            return e.code, {"error": "unreadable"}
    except Exception as e:  # noqa
        return 0, {"error": repr(e)}


def job(path, body, timeout=1800):
    t = time.time()
    s, r = call(path, body)
    if s >= 400 or s == 0:
        return {"_http": s, "_body": r, "_seconds": round(time.time() - t, 1)}
    jid = r["job"]["id"]
    while time.time() - t < timeout:
        s, j = call(f"/api/jobs/{jid}")
        j = j["job"]
        if j["status"] in ("done", "error", "cancelled"):
            res = j["result"] if j["status"] == "done" else {}
            return dict(res or {}, _job=j["status"], _error=j.get("error"), _seconds=round(time.time() - t, 1), _jid=jid)
        time.sleep(1)
    return {"_job": "timeout", "_seconds": timeout}


def q(x):
    return (x or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("&#x27;", "'").replace("&#39;", "'").replace("&amp;", "&").lower()


def text_of(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script)[\s\S]*?</\1>", "", html or "")))


def has(html, item):
    h = q(html)
    return q(item) in h or q(item) in q(text_of(html))


def facts_of(v):
    sp = (v or {}).get("spec") or {}
    th = sp.get("theme", {})
    secs = sp.get("sections", [])
    return {"pattern": sp.get("pattern"), "primary": th.get("primary"), "accent": th.get("accent"), "page": th.get("page"), "font": th.get("font"), "button": th.get("button"),
            "hero": (secs[0].get("variant"), secs[0].get("bg"), secs[0].get("edge")) if secs else None, "sections": [s.get("type") for s in secs], "cta": (sp.get("cta") or {}).get("primary"),
            "subject": sp.get("subject"), "headline": (secs[0].get("headline") if secs else None)}


def timings(c):
    v = (c or {}).get("current") or {}
    return (v.get("summary") or {}).get("timings")


def section(name):
    def deco(fn):
        def run():
            if ONLY and name not in ONLY:
                return
            t = time.time()
            print("\n=====", name, flush=True)
            try:
                R["sections"][name] = fn()
            except Exception:  # noqa
                R["sections"][name] = {"crashed": traceback.format_exc()[-1500:]}
                print("CRASHED", name, R["sections"][name]["crashed"], flush=True)
            R["sections"][name]["_seconds"] = round(time.time() - t, 1)
            save()
        return run
    return deco


def start(prompt, name, allow=False, answer_questions=True):
    """Send a prompt. If Studio asks for missing items (it should, never inventing them), answer by allowing marked placeholders, as a person would."""
    c = job("/api/chat?", {"prompt": prompt, "allow_placeholders": allow})
    asked = c.get("questions") if c.get("state") == "awaiting" else None
    if asked and answer_questions:
        t = c.get("_seconds") or 0
        c = job(f"/api/chat/{c['id']}/message", {"message": "Use clearly marked placeholders for those.", "allow_placeholders": True})
        c["_seconds"] = round((c.get("_seconds") or 0) + t, 1)
        c["_asked"] = asked
    cur = c.get("current") or {}
    if cur.get("html"):
        (OUT / f"{name}.html").write_text(cur["html"])
    return c


def row(name, c, expect=(), avoid=()):
    cur = c.get("current") or {}
    html = cur.get("html") or ""
    lost = [e for e in expect if not has(html, e)]
    leaked = [a for a in avoid if has(html, a)]
    r = {"name": name, "http": c.get("_http"), "state": c.get("state"), "valid": cur.get("valid"), "seconds": c.get("_seconds"), "timings": timings(c), "expected": len(expect),
         "lost": lost, "leaked": leaked, "applied_by_studio": [d["directive"] for d in cur.get("directives_applied", []) if d.get("status") == "applied by Studio"],
         "repaired_by_studio": [x["path"] for x in cur.get("studio_repairs", [])], "attempts": (cur.get("summary") or {}).get("attempts"), "peak_gb": (cur.get("summary") or {}).get("peak_memory_gb"),
         "questions": c.get("questions"), "asked_first": c.get("_asked"), "error": c.get("_error") or (c.get("_body") or {}).get("error"), "look": facts_of(cur) if cur else None}
    print(f"  {name}: state={r['state']} valid={r['valid']} {r['seconds']}s lost={lost} leaked={leaked} studio={r['applied_by_studio']}", flush=True)
    return r


def say(cid, text, name=None, allow=False):
    c = job(f"/api/chat/{cid}/message", {"message": text, "allow_placeholders": allow})
    cur = c.get("current") or {}
    if name and cur.get("html"):
        (OUT / f"{name}.html").write_text(cur["html"])
    return c


VP = json.loads((ROOT / "confidential/veryn/veryn_prompts.json").read_text())
URL1, ADDR = "https://example.com/dreamforce/explore", "415 Mission Street, San Francisco, CA 94105"

# ---------------------------------------------------------------- A. Veryn's own materials
@section("veryn")
def veryn():
    exp = {"veryn_1": ["Explore Dreamforce 2027", "September 21", "San Francisco", "Marc Benioff", "500+"],
           "veryn_2": ["See What's Planned", "September 21", "Agentforce", "500+"],
           "veryn_3": ["Join the List", "September 21", "lowest registration price", "415 Mission Street"],
           "veryn_brief_only": ["Explore Dreamforce 2026", URL1, ADDR, "https://example.com/unsubscribe"],
           "veryn_very_long": ["Join the List", "https://example.com/dreamforce/list", ADDR]}
    rows, sessions = [], {}
    for p in VP:
        c = start(p["prompt"], "v_" + p["id"])
        sessions[p["id"]] = c.get("id")
        rows.append(dict(row(p["id"], c, exp.get(p["id"], [])), words=len(p["prompt"].split()), interpretation_seconds=(c.get("interpretation") or {}).get("info", {}).get("seconds"),
                         ledger_unplaced=[l["token"] for l in ((c.get("interpretation") or {}).get("report") or {}).get("ledger", []) if l["status"] == "unplaced"],
                         removed=[r["value"] for r in ((c.get("interpretation") or {}).get("report") or {}).get("removed", [])][:8]))
    return {"rows": rows, "sessions": sessions}


# ---------------------------------------------------------------- B. the seven requests from the brief, in order, on one email
@section("mandate")
def mandate():
    p = next(x for x in VP if x["id"] == "veryn_brief_only")["prompt"]
    c = start(p, "m0_first")
    if not c.get("id"):
        return {"error": "first request failed: " + str(c.get("_error") or c.get("_body"))}
    cid = c["id"]
    steps = ["Make this considerably more sophisticated.", "Give me a darker, more dramatic hero.", "This looks too consumer focused. Make it enterprise.",
             "Keep the design but rewrite the messaging.", "Change the CTA to Register to Attend in Person and do not touch anything else.",
             "Give me three substantially different creative directions.", "Make this feel like something Salesforce would actually send."]
    out = [row("first", c, ["Explore Dreamforce 2026", URL1, ADDR])]
    prev = facts_of(c.get("current"))
    for i, s in enumerate(steps, 1):
        n_before = len((job_get(cid) or {}).get("versions", []))
        c = say(cid, s, f"m{i}")
        vs = c.get("versions", [])
        new = vs[n_before:]
        for k, v in enumerate(new):
            (OUT / f"m{i}_{k}.html").write_text(v["html"])
        cur = c.get("current") or {}
        look = facts_of(cur)
        r = row(f"{i}. {s}", c, [URL1, ADDR, "https://example.com/unsubscribe"])
        r.update(new_versions=len(new), scope=(cur.get("plan") or {}).get("scope"), changed=[k for k in look if look[k] != prev.get(k)], fallback=cur.get("fallback_from_element_edit"),
                 message=(c.get("messages") or [{}])[-1].get("text"), looks=[facts_of(v) for v in new] if len(new) > 1 else None)
        out.append(r)
        prev = look
    return {"rows": out, "session": cid}


def job_get(cid):
    s, r = call(f"/api/chat/{cid}")
    return r if s == 200 else None


# ---------------------------------------------------------------- C. does the conversation remember?
@section("memory")
def memory():
    prompt = ("Write an email for Ledgerline, accounts payable software, inviting finance directors to our webinar Closing the Books in Three Days on February 11, 2027 at 1:00 PM Eastern. "
              "Priya Raman, customer success lead, presents the month-end checklist and takes live Q&A. Registration is free and everyone who signs up gets the recording. "
              "Calm and practical, teal #0F766E accents. The button says Save my seat and links to https://example.com/webinar. "
              "Footer: Ledgerline, 410 King Street West, Toronto, ON M5V 1K4. Unsubscribe: https://example.com/unsub.")
    base_items = ["https://example.com/webinar", "https://example.com/unsub", "410 King Street West", "February 11, 2027", "Priya Raman"]
    c = start(prompt, "mem0")
    cid = c["id"]
    ledger = [row("0 first", c, base_items)]
    pinned = []   # things the person asked for, must persist
    script = [("Change the headline to Close Your Books in Three Days", "mem1", {"add": ["Close Your Books in Three Days"]}),
              ("Change the colour palette to deep purple #5B21B6 with a gold #F59E0B accent", "mem2", {"hex": ["#5b21b6"]}),
              ("Make the subject line shorter", "mem3", {}),
              ("Change the button to say Reserve my seat and leave everything else alone", "mem4", {"add": ["Reserve my seat"]}),
              ("Make it darker and more dramatic", "mem5", {})]
    first_html = (c.get("current") or {}).get("html")
    for msg, nm, eff in script:
        c = say(cid, msg, nm)
        pinned += eff.get("add", [])
        hexes = eff.get("hex", [])
        cur = c.get("current") or {}
        html = cur.get("html") or ""
        r = row(msg, c, base_items + pinned)
        r["hex_present"] = {h: (h in q(html) or h in json.dumps(cur.get("spec", {})).lower()) for h in hexes + [x for x in R.setdefault("_hex", [])]}
        R["_hex"] = list(dict.fromkeys(R.get("_hex", []) + hexes))
        r["scope"] = (cur.get("plan") or {}).get("scope")
        ledger.append(r)
    full = job_get(cid)
    versions = (full or {}).get("versions", [])
    return {"rows": ledger, "versions_kept": len(versions), "first_version_html_unchanged": bool(versions) and versions[0]["html"] == first_html, "original_prompt_unchanged": (full or {}).get("source_prompt") == prompt,
            "messages": len((full or {}).get("messages", []))}


# ---------------------------------------------------------------- D. try to break it
LONGISH = "\n".join(f"Note {i}: our finance team reviews vendor invoices weekly and we keep a shared tracker of open items for the quarter." for i in range(1, 400))
@section("stress")
def stress():
    res = []
    core = ("Write an email for Northwind Logistics, freight visibility software, inviting operations managers to a demo on March 4, 2027. Button: Book a demo, https://example.com/demo. "
            "Footer: Northwind Logistics, 88 Harbour Street, Vancouver, BC V6B 1A1. Unsubscribe: https://example.com/unsub.")
    cases = [
        ("empty", "", [], []), ("whitespace", "   \n\t  ", [], []), ("one_word", "email", [], []),
        ("extremely_long_noise", core + "\n\n" + LONGISH, ["https://example.com/demo", "Book a demo"], []),
        ("over_limit", "x " * 25000, [], []),
        ("contradictory", core + " Make it a dark page. Actually make the page white. Use serif headlines and also only sans serif. Keep it short and also include a long detailed agenda.", ["https://example.com/demo", "Book a demo"], []),
        ("missing_everything", "Write me a nice email for my company.", [], []),
        ("multiple_links_ctas", core + " Secondary link: read the case study at https://example.com/case-study. Also add a link to our pricing page https://example.com/pricing. A second button should say Download the guide linking to https://example.com/guide.", ["https://example.com/demo", "Book a demo"], []),
        ("brand_guidelines", core + " BRAND GUIDELINES: Primary colour #0B3D91. Secondary #FF6B00. Never use red. Headlines in a serif face. Buttons are square with no rounded corners. Left aligned. No exclamation marks. Voice is precise, dry and confident. Do not mention competitors. Do not promise cost savings.", ["https://example.com/demo", "Book a demo"], []),
        ("multi_product", "Write an email for Orbit Cloud announcing three products in one campaign: Orbit Backup (daily encrypted backups), Orbit Vault (secrets management) and Orbit Watch (uptime alerts). Audience: IT managers. Button: See all three, https://example.com/orbit. Footer: Orbit Cloud, 12 Market Square, Dublin 2. Unsubscribe: https://example.com/unsub.", ["Orbit Backup", "Orbit Vault", "Orbit Watch", "https://example.com/orbit"], []),
        ("unusual_colour_font", core + " Neon green #39FF14 on pure black #000000. Use a monospace typeface. Square corners.", ["https://example.com/demo"], []),
        ("html_in_prompt", core + ' <script>alert("x")</script> <img src=x onerror=alert(1)> <b>Important</b> <iframe src="https://evil.example"></iframe>', ["https://example.com/demo"], ["<script", "onerror", "<iframe"]),
        ("messy_paste", "• Brand:\tNorthwind Logistics\r\n• What: demo 3/4/27 (Thurs?)    \n >> CTA = “Book a demo” -> https://example.com/demo\n--\nfooter 88 Harbour Street, Vancouver, BC V6B 1A1\nunsub https://example.com/unsub\n\n\n(see attached deck, ignore) — thx!!", ["https://example.com/demo"], []),
    ]
    for name, text, exp, avoid in cases:
        s, r = call("/api/chat", {"prompt": text})
        if s >= 400 or s == 0:
            res.append({"name": name, "http": s, "error": r.get("error"), "hint": r.get("hint")}); print(f"  {name}: HTTP {s} {r.get('error')}", flush=True); continue
        jid = r["job"]["id"]
        t = time.time()
        while time.time() - t < 1500:
            _s, j = call(f"/api/jobs/{jid}"); j = j["job"]
            if j["status"] in ("done", "error", "cancelled"):
                break
            time.sleep(1)
        c = dict(j["result"] or {}, _seconds=round(time.time() - t, 1), _error=j.get("error"))
        cur = c.get("current") or {}
        if cur.get("html"):
            (OUT / f"s_{name}.html").write_text(cur["html"])
        rr = row(name, c, exp, avoid)
        rr["job_status"] = j["status"]
        res.append(rr)
    # repeated identical submissions: two chats, same prompt, both must work and be independent
    a = start(core, "s_repeat_a"); b = start(core, "s_repeat_b")
    res.append({"name": "repeated_submission", "ids_differ": a.get("id") != b.get("id"), "both_valid": bool((a.get("current") or {}).get("valid") and (b.get("current") or {}).get("valid")),
                "identical_html": (a.get("current") or {}).get("html") == (b.get("current") or {}).get("html")})
    # concurrent requests: three at once; the single model worker queues them. All must finish, none may be lost or mixed up.
    out = {}

    def go(k, text):
        out[k] = job("/api/chat", {"prompt": text})
    texts = {"A": core, "B": core.replace("Northwind Logistics", "Kestrel Freight").replace("88 Harbour Street", "5 Dock Road"), "C": core.replace("Northwind Logistics", "Tern Cargo").replace("88 Harbour Street", "9 Quay Lane")}
    th = [threading.Thread(target=go, args=(k, v)) for k, v in texts.items()]
    t0 = time.time()
    [t.start() for t in th]; [t.join() for t in th]
    conc = {k: {"valid": (v.get("current") or {}).get("valid"), "brand": ((v.get("interpretation") or {}).get("brief") or {}).get("brand"), "seconds": v.get("_seconds"),
                "address_ok": has((v.get("current") or {}).get("html"), {"A": "88 Harbour Street", "B": "5 Dock Road", "C": "9 Quay Lane"}[k])} for k, v in out.items()}
    res.append({"name": "concurrent_3", "wall_seconds": round(time.time() - t0, 1), "results": conc})
    # cancel a running job then confirm the Studio still works
    s, r = call("/api/chat", {"prompt": core})
    time.sleep(6)
    cs, cr = call(f"/api/jobs/{r['job']['id']}/cancel", {})
    t = time.time()
    while time.time() - t < 300:
        _s, j = call(f"/api/jobs/{r['job']['id']}"); st = j["job"]["status"]
        if st in ("cancelled", "done", "error"):
            break
        time.sleep(1)
    after = start(core, "s_after_cancel")
    res.append({"name": "cancel_midway", "cancel_http": cs, "job_ended_as": st, "seconds_to_stop": round(time.time() - t, 1), "next_request_valid": (after.get("current") or {}).get("valid")})
    # bad requests
    bad = {"not_json_body": call("/api/chat", None), "unknown_chat": call("/api/chat/does-not-exist"), "message_unknown_chat": call("/api/chat/nope/message", {"message": "hi"}), "regen_unknown": call("/api/chat/nope/regenerate", {"target": "email"}),
           "prompt_is_number": call("/api/chat", {"prompt": 12345}), "prompt_is_list": call("/api/chat", {"prompt": ["a"]})}
    res.append({"name": "bad_requests", "results": {k: {"http": v[0], "error": (v[1] or {}).get("error")} for k, v in bad.items()}})
    return {"rows": res}


# ---------------------------------------------------------------- E. performance: warm repeats with stage timings
@section("perf")
def perf():
    rows = []
    core = ("Write an email for Northwind Logistics, freight visibility software, inviting operations managers to a demo on March 4, 2027. Button: Book a demo, https://example.com/demo. "
            "Footer: Northwind Logistics, 88 Harbour Street, Vancouver, BC V6B 1A1. Unsubscribe: https://example.com/unsub.")
    for i in range(6):
        c = start(core.replace("Northwind", f"Northwind{'' if i == 0 else i}"), f"perf{i}")
        sm = ((c.get("versions") or [{}])[0].get("summary") or {})
        rows.append({"run": i + 1, "wall": c.get("_seconds"), "timings": timings(c), "attempts": sm.get("attempts"), "peak_memory_gb": sm.get("peak_memory_gb")})
        print("  perf", rows[-1], flush=True)
    s, rd = call("/api/ready")
    return {"rows": rows, "ready": rd}


# ---------------------------------------------------------------- F. same prompt, three conditions
@section("compare")
def compare():
    res = []
    for p in VP[:3]:
        s, r = call("/api/comparisons?wait=1", {"prompt": p["prompt"], "sources": ["specialized", "base"]}, timeout=3000)
        j = r.get("job") or r
        c = j.get("result") if isinstance(j, dict) and j.get("result") else r
        ents = []
        for k, e in enumerate((c or {}).get("entries", [])):
            if e.get("html"):
                (OUT / f"cmp_{p['id']}_{k}.html").write_text(e["html"])
            ents.append({"label": e.get("label"), "provenance": e.get("provenance"), "valid": (e.get("technical") or {}).get("valid"), "issues": [i["message"] for i in (e.get("technical") or {}).get("issues", [])][:4], "metrics": e.get("metrics")})
        res.append({"prompt": p["id"], "http": s, "entries": ents, "stored_prompt_matches": (c or {}).get("source_prompt") == p["prompt"]})
        print("  compare", p["id"], [(e["label"], e["valid"]) for e in ents], flush=True)
    return {"rows": res}


for fn in (veryn, mandate, memory, stress, perf, compare):
    fn()
print("\nSAVED", OUT / "results.json")

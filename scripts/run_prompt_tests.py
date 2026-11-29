"""Live prompt tests against a RUNNING Studio, through its public local API only.
Usage: python scripts/run_prompt_tests.py http://127.0.0.1:8791 OUT_DIR
Records, for every prompt: the original text, the interpretation, the design, the render, and every expected instruction that was lost
(in interpretation or in design). It never edits a result to look better."""
import json, pathlib, re, sys, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = sys.argv[1].rstrip("/")
OUT = pathlib.Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)


def call(path, body=None, timeout=3600):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def job(path, body):
    s, r = call(path + ("&" if "?" in path else "?") + "wait=1", body)
    if s != 200:
        return {"http_error": s, **r}
    j = r["job"]
    return j["result"] if j["status"] == "done" else {"job_error": j.get("error"), "status": j["status"]}


def text_of(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or "")).lower()


def check(item, v):
    """present | lost_in_design | not_checkable for an expected item, judged on the FINAL spec and HTML."""
    spec, html = v.get("spec") or {}, (v.get("html") or "")
    th, secs = spec.get("theme", {}), spec.get("sections", [])
    low = item.lower()
    if item.startswith("#"):
        return "present" if low in json.dumps(th).lower() or low in html.lower() else "lost_in_design"
    rules = {"dark": lambda: th.get("page") == "dark" or (secs and secs[0].get("bg") in ("dark", "primary")),
             "serif": lambda: th.get("font") in ("serif_headline", "editorial"), "pill": lambda: th.get("button") == "pill",
             "curved": lambda: any(s.get("edge") in ("curve", "wave", "dip", "slant") for s in secs), "square": lambda: th.get("corners") == "square"}
    if low in rules:
        return "present" if rules[low]() else "lost_in_design"
    if low in ("mono", "cream"):
        return "not_checkable"
    q = lambda x: x.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"').replace("&#x27;", "'").replace("&#39;", "'")
    t = q(text_of(html)).lower()
    return "present" if (re.sub(r"\s+", " ", q(low)) in t or q(low) in q(html.lower())) else "lost_in_design"


def df_prompt(b):
    f = " ".join(b["facts"])
    return (f"Write an email for {b['brand']}, {b['brand_description']}. It goes to {b['audience']}. Goal: {b['goal']} Tone: {b['tone']}. {f} "
            f"Look: {b['visual_brief']} The button says {b['cta']['label']} and links to {b['cta']['url']}. "
            f"Footer: {b['footer']['company']}, {b['footer']['address']}. Unsubscribe link: {b['footer']['unsubscribe_url']}")


def main():
    cases = json.loads((ROOT / "tests/prompts/prompts.json").read_text())
    _p1 = ROOT / "confidential/veryn/p1_dreamforce.json"
    cases = (json.loads(_p1.read_text()) if _p1.exists() else []) + cases
    for b in json.loads((ROOT / "confidential/veryn/dreamforce/briefs.json").read_text()):
        cases.append({"id": "dreamforce_" + b["id"], "title": "Dreamforce brief " + b["id"] + " rewritten as a prose prompt", "prompt": df_prompt(b),
                      "expect": [b["cta"]["label"], b["cta"]["url"], b["footer"]["address"]] + b["must_include"] + re.findall(r"#[0-9A-Fa-f]{6}", b["visual_brief"]), "avoid": ["guaranteed roi", "% off"]})
    s, ready = call("/api/ready"); (OUT / "ready.json").write_text(json.dumps(ready, indent=1)); print("READY", ready, flush=True)
    results, sessions = [], {}
    for c in cases:
        t = time.time(); print("\n==", c["id"], flush=True)
        r = job("/api/chat", {"prompt": c["prompt"]})
        sec = round(time.time() - t, 1)
        if "state" not in r:
            results.append({"id": c["id"], "error": r}); print("   ERROR", str(r)[:300]); continue
        rec = {"id": c["id"], "title": c["title"], "seconds": sec, "state": r["state"], "questions": r["questions"], "session": r["id"], "original_prompt_preserved": r["source_prompt"] == c["prompt"]}
        sessions[c["id"]] = r["id"]
        cur = r.get("current")
        if cur:
            flat = json.dumps(cur["brief"]).lower()
            rec.update({"valid": cur["valid"], "first_attempt_valid": cur["summary"]["first_attempt_valid"], "attempts": cur["summary"]["attempts"], "design_seconds": cur["summary"]["seconds"],
                        "issues": [i["message"] for i in cur["issues"]], "directives_applied": cur["directives_applied"], "followed_by_model": cur["followed_by_model"]})
            items = {}
            for x in c["expect"]:
                in_brief = x.lower() in flat or x.lower().replace("-", " ") in flat
                items[x] = "lost_in_interpretation" if not in_brief else (check(x, cur) if cur["valid"] else "no_valid_email")
            rec["expected_items"] = items
            rec["avoided_ok"] = {a: a.lower() not in text_of(cur.get("html")) for a in c.get("avoid", [])}
            (OUT / f"{c['id']}_v1.html").write_text(cur.get("html") or "")
        rec["interpretation"] = {"ledger_non_kept": [l for l in r["interpretation"]["report"]["ledger"] if l["status"] != "kept"], "removed": r["interpretation"]["report"]["removed"],
                                 "inferred": r["interpretation"]["report"]["inferred"], "brief": r["interpretation"]["brief"]}
        results.append(rec)
        print("   ", rec["state"], rec.get("valid"), sec, "s; items:", {k: v for k, v in rec.get("expected_items", {}).items() if v != "present"}, flush=True)
    # missing information path: answer with placeholders
    p4 = next((x for x in results if x["id"] == "p4_missing_info"), None)
    if p4 and p4["state"] == "awaiting":
        r = job(f"/api/chat/{p4['session']}/message", {"message": "(use placeholders for the missing items)", "allow_placeholders": True})
        p4["after_placeholders"] = {"state": r.get("state"), "valid": (r.get("current") or {}).get("valid"), "placeholders": r["interpretation"]["report"]["placeholders"] if r.get("interpretation") else None}
        if r.get("current") and r["current"].get("html"):
            (OUT / "p4_missing_info_v1.html").write_text(r["current"]["html"])
    # conversational revisions
    revs = []
    for rv in json.loads((ROOT / "tests/prompts/revisions.json").read_text()):
        sid = sessions.get(rv["base"])
        if not sid:
            continue
        before = call(f"/api/chat/{sid}")[1]
        t = time.time(); r = job(f"/api/chat/{sid}/message", {"message": rv["message"]}); sec = round(time.time() - t, 1)
        cur = r.get("current") or {}
        prev = before["versions"][-1]
        row = {"base": rv["base"], "message": rv["message"], "expected_scope": rv["kind"], "scope_chosen": (cur.get("plan") or {}).get("scope"), "section": (cur.get("plan") or {}).get("section_number"),
               "seconds": sec, "valid": cur.get("valid"), "versions": len(r.get("versions", [])), "subject_before": prev["spec"]["subject"] if prev.get("spec") else None,
               "subject_after": (cur.get("spec") or {}).get("subject"), "element_changes": cur.get("element_changes"), "issues": [i["message"] for i in cur.get("issues", [])],
               "plan_note": (cur.get("plan_info") or {}).get("note"), "brief_look_after": cur.get("brief", {}).get("visual_brief", "")[-260:],
               "facts_added": [f for f in cur.get("brief", {}).get("facts", []) if f not in prev["brief"]["facts"]], "html_changed": (cur.get("html") != prev.get("html"))}
        revs.append(row); print("REV", rv["message"][:50], "->", row["scope_chosen"], row["valid"], flush=True)
        if cur.get("html"):
            (OUT / f"rev_{rv['base']}_{len(revs)}.html").write_text(cur["html"])
    # element regeneration through the API
    sid = sessions.get("p2_unseen_webinar")
    regen = []
    if sid:
        for tgt in ("preheader", "email"):
            r = job(f"/api/chat/{sid}/regenerate", {"target": tgt}); cur = r.get("current") or {}
            regen.append({"target": tgt, "valid": cur.get("valid"), "versions": len(r.get("versions", [])), "label": cur.get("label")})
    # same prompt, three models (original untuned, specialized); the free-form arm needs a configured connection
    p1 = next((c for c in cases if c["id"] == "p1_dreamforce_dark_hero"), cases[0])
    cmp_ = job("/api/comparisons", {"prompt": p1["prompt"], "sources": ["specialized", "base"]})
    comparison = {"entries": [{"label": e["label"], "provenance": e["provenance"], "valid": e["technical"]["valid"], "issues": [i["message"] for i in e["technical"]["issues"]][:4], "metrics": e["metrics"]} for e in cmp_.get("entries", [])],
                  "same_prompt_stored": cmp_.get("source_prompt") == p1["prompt"], "error": cmp_.get("job_error")}
    for i, e in enumerate(cmp_.get("entries", [])):
        if e.get("html"):
            (OUT / f"compare_p1_{i}.html").write_text(e["html"])
    # error handling and ready
    errs = {"empty_prompt": call("/api/chat", {"prompt": ""}), "bad_section": call(f"/api/chat/{sid}/regenerate", {"target": "99"}) if sid else None, "unknown_chat": call("/api/chat/nope")}
    errs = {k: {"http": v[0], "body": v[1]} for k, v in errs.items() if v}
    out = {"base_url": BASE, "ready": ready, "cases": results, "revisions": revs, "regeneration": regen, "comparison": comparison, "api_errors": errs}
    (OUT / "results.json").write_text(json.dumps(out, indent=1)); print("\nSAVED", OUT / "results.json")


if __name__ == "__main__":
    main()

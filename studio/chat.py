"""Conversational campaign sessions (Studio 1.2).

A session starts with the person's own prompt. The model interprets it (interpret.py), the specialized model designs the
email, deterministic checks validate it, and the person can then ask for changes in plain language. Every version, the
interpretation, and every instruction is kept in the session record, together with what the model followed on its own and
what the Studio had to apply after the model.
"""
import copy, json, re, time
from . import config, store, briefs as B, engine as eng, interpret as I

HEX = I.HEX_RE


# ---------------- explicit directives ----------------
def _lum(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4  # noqa: E731
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _contrast_white(h):
    return 1.05 / (_lum(h) + 0.05)


def _expand(h):
    h = h.lower()
    return "#" + "".join(c * 2 for c in h[1:]) if len(h) == 4 else h


def apply_directives(spec, brief):
    """Honor explicit, checkable visual instructions the model did not follow. Only the theme and section background/edge fields
    change, each change is re-validated, and every change is reported as made by the Studio, not by the model.
    Returns (spec, applied, followed_by_model)."""
    vis = brief.get("visual_brief", "")
    low = vis.lower()
    applied, followed = [], []
    spec = copy.deepcopy(spec)
    theme = spec.setdefault("theme", {})
    carried = {i["message"] for i in eng.validate_spec(spec, brief)}   # notes the model's own design already carries; a directive is judged on what it adds

    def attempt(label, why, mutate, check):
        nonlocal spec
        if check(spec):
            followed.append({"directive": label, "evidence": why})
            return
        trial = copy.deepcopy(spec)
        before = mutate(trial)
        if [i for i in eng.validate_spec(trial, brief) if i["message"] not in carried]:
            applied.append({"directive": label, "status": "not applied", "why": "the change broke a validation rule, so it was left out", "your_words": why})
            return
        applied.append({"directive": label, "status": "applied by Studio", "model_chose": before, "your_words": why})
        spec = trial

    lab = str((brief.get("cta") or {}).get("label", "")).strip()
    if lab and lab != "Learn more" and isinstance(spec.get("cta"), dict):
        def m_l(sp):
            b = sp["cta"].get("primary"); sp["cta"]["primary"] = lab; return b
        attempt(f"button label \"{lab}\"", "the button wording you gave", m_l, lambda sp: str(sp["cta"].get("primary", "")).strip().lower() == lab.lower())
    hexes = []
    for h in HEX.findall(vis):
        h = _expand(h)
        if h not in hexes:
            hexes.append(h)
    if hexes:
        dark = [h for h in hexes if _contrast_white(h) >= 4.5]
        prim = dark[0] if dark else None
        acc = next((h for h in hexes if h != prim), None)
        tp, ta = str(theme.get("primary", "")).lower(), str(theme.get("accent", "")).lower()
        if prim:
            def m_p(sp):
                b = sp["theme"].get("primary"); sp["theme"]["primary"] = prim; return b
            attempt(f"primary colour {prim}", f"you gave {prim}", m_p, lambda sp: str(sp["theme"].get("primary", "")).lower() == prim)
        if acc:
            def m_a(sp):
                b = sp["theme"].get("accent"); sp["theme"]["accent"] = acc; return b
            attempt(f"accent colour {acc}", f"you gave {acc}", m_a, lambda sp: str(sp["theme"].get("accent", "")).lower() == acc)
    if re.search(r"\bdark (?:mode|page|theme|canvas)\b|\bdark background\b|\bnight mode\b", low):
        def m_pg(sp):
            b = sp["theme"].get("page"); sp["theme"]["page"] = "dark"; return b
        attempt("dark page", "dark mode or dark page", m_pg, lambda sp: sp["theme"].get("page") == "dark")
    if re.search(r"dark[^.;]{0,40}\bhero\b|\bhero\b[^.;]{0,60}\b(?:dark|near[- ]black|deep navy|black)\b|\bopen with a dark\b", low) and spec.get("sections") and spec["sections"][0].get("type") == "hero":
        def m_h(sp):
            b = sp["sections"][0].get("bg"); sp["sections"][0]["bg"] = "dark"; return b
        attempt("dark hero", "dark hero", m_h, lambda sp: sp["sections"][0].get("bg") in ("dark", "primary") or sp["theme"].get("page") == "dark")
    if re.search(r"(?<!sans)(?<!sans-)(?<!sans )serif", low) and not re.search(r"\bsans[- ]serif (?:headline|heading|everywhere)", low):
        def m_f(sp):
            b = sp["theme"].get("font"); sp["theme"]["font"] = "serif_headline"; return b
        attempt("serif headlines", "serif", m_f, lambda sp: sp["theme"].get("font") in ("serif_headline", "editorial"))
    if re.search(r"\bpill\b", low):
        def m_b(sp):
            b = sp["theme"].get("button"); sp["theme"]["button"] = "pill"; return b
        attempt("pill button", "pill-shaped button", m_b, lambda sp: sp["theme"].get("button") == "pill")
    if re.search(r"square corners|sharp corners", low):
        def m_c(sp):
            b = sp["theme"].get("corners"); sp["theme"]["corners"] = "square"; return b
        attempt("square corners", "square corners", m_c, lambda sp: sp["theme"].get("corners") == "square")
    elif re.search(r"rounded (?:corners|cards)|soft rounded|round corners", low):
        def m_c2(sp):
            b = sp["theme"].get("corners"); sp["theme"]["corners"] = "round"; return b
        attempt("rounded corners", "rounded corners", m_c2, lambda sp: sp["theme"].get("corners") in ("soft", "round"))
    if re.search(r"curved (?:section )?edges?|curved dividers?|wave", low) and spec.get("sections"):
        def m_e(sp):
            b = sp["sections"][0].get("edge"); sp["sections"][0]["edge"] = "curve"; return b
        attempt("curved edge", "curved edges", m_e, lambda sp: any(s.get("edge") in ("curve", "wave", "dip") for s in sp["sections"]))
    if re.search(r"left[- ]aligned", low):
        def m_l(sp):
            b = sp["theme"].get("align"); sp["theme"]["align"] = "left"; return b
        attempt("left aligned", "left-aligned", m_l, lambda sp: sp["theme"].get("align") == "left")
    elif re.search(r"cent(?:er|re)d", low):
        def m_ce(sp):
            b = sp["theme"].get("align"); sp["theme"]["align"] = "center"; return b
        attempt("centred", "centered", m_ce, lambda sp: sp["theme"].get("align") == "center")
    return spec, applied, followed


EM_RE = re.compile(r"^(?P<path>sections\[\d+\])\.headline_em must be words that appear inside the headline exactly")
LIST_RE = re.compile(r"^(?P<path>[\w\.\[\]]+) must be a list of (?P<lo>\d+) to (?P<hi>\d+)")
LINK_RE = re.compile(r"^(?P<path>[\w\.\[\]]+)\.link '(?P<val>.*)' is not an available link label")
ENUM_RE = re.compile(r"^(?P<path>[\w\.\[\]]+) must be one of \[(?P<allowed>.*)\]$")
TONE_WORDS = {"dark", "light", "black", "white", "blue", "navy", "bold", "dramatic", "minimal dark", "night"}


_FILLER = {"for", "to", "the", "of", "a", "an", "in", "on", "at", "by", "and", "with", "our", "your", "is", "are", "be", "will"}


def drop_words(text, lim):
    """Fit a label into lim characters by deleting words only (never rewording): filler words first, then the longest plain lowercase word.
    Numbers, capitalised names and anything containing a digit are never deleted. Returns "" when it cannot fit."""
    words = text.split()
    def joined():
        return " ".join(words)
    for w in [w for w in list(words) if w.lower() in _FILLER]:
        if len(joined()) <= lim:
            break
        words.remove(w)
    while len(joined()) > lim:
        cands = [w for w in words if w.isalpha() and w.islower()]
        if not cands:
            return ""
        words.remove(max(cands, key=len))
    out = joined()
    return out if 3 <= len(out) <= lim and out != text else ""


def repair_enum(rec, brief, engine=None, progress=None):
    """Last resort when every attempt failed only because the model wrote a colour or mood word where a layout name belongs
    (a recorded evaluation failure: hero variant "dark"). Takes the last attempt's own specification, replaces just that value,
    re-runs every validator and renders. Returns (spec, html, repairs) or None. Reported as made by the Studio, never by the model."""
    last = (rec.get("attempts") or [None])[-1]
    if not last or not last.get("raw"):
        return None
    cand, perr = eng.extract_json(last["raw"])
    if perr or not isinstance(cand, dict):
        return None
    cand, _ = eng.normalize(cand, brief)
    issues = eng.check_schema(cand, brief)
    repairs = []
    for msg in issues:
        ml = LINK_RE.match(msg)
        if ml:
            got = eng.get_path(cand, ml["path"] + ".link")
            if not got or not isinstance(got[0], dict):
                return None
            item = got[0]
            val = str(item.get("link", ""))
            labels = re.findall(r"use one of: (.*)$", msg)
            labels = [x.strip() for x in labels[0].split(",")] if labels else []
            known = list(brief.get("block_links") or []) + [brief.get("cta") or {}] + ([brief["secondary_cta"]] if brief.get("secondary_cta") else [])
            by_url = {str(l.get("url", "")).rstrip("/").lower(): str(l.get("label", "")).strip().lower() for l in known if l.get("url")}
            if val.rstrip("/").lower() in by_url and by_url[val.rstrip("/").lower()] in labels:
                item["link"] = by_url[val.rstrip("/").lower()]
                repairs.append({"path": ml["path"] + ".link", "model_wrote": val, "studio_used": item["link"], "why": "the model wrote the address where a link name belongs, so the matching link name was used"})
            else:
                item.pop("link", None)
                repairs.append({"path": ml["path"] + ".link", "model_wrote": val, "studio_used": "(no link)", "why": "the model linked an address your brief does not provide for this item, so the link was removed rather than invented or guessed"})
            continue
        if msg.startswith("cta.secondary is not available"):
            cta = cand.get("cta")
            if not isinstance(cta, dict) or "secondary" not in cta:
                return None
            repairs.append({"path": "cta.secondary", "model_wrote": str(cta.get("secondary")), "studio_used": "(no second button)", "why": "your brief names one button, so the extra one was removed and nothing else changed"})
            cta.pop("secondary", None)
            continue
        ln = LENMSG_RE.match(msg)
        if ln and ln["path"] == "cta.primary" and (brief.get("cta") or {}).get("label") and len(brief["cta"]["label"]) <= int(ln["lim"]):
            cta = cand.get("cta")
            if not isinstance(cta, dict):
                return None
            repairs.append({"path": "cta.primary", "model_wrote": str(cta.get("primary")), "studio_used": brief["cta"]["label"], "why": "the button text was too long for a button, so the button wording from your brief was used and nothing else changed"})
            cta["primary"] = brief["cta"]["label"]
            continue
        if ln:
            if engine is None:
                return None
            got = eng.get_path(cand, ln["path"])
            if not got or not isinstance(got[0][got[1]], str):
                return None
            before, lim = got[0][got[1]], int(ln["lim"])
            (progress or (lambda *_: None))(f"Shortening {ln['path']}")
            after = rewrite_text(engine, before, f"Say the same thing as a short label of one to three words, at most {lim} characters. Keep the meaning and every number or name.", lim, brief, progress or (lambda *_: None), ln["path"])
            if not after or len(after) > lim or after == before:
                head = re.split(r"\s*(?::|;|,|\s-\s|\s\u2014\s|\s\(|\sto\s|\swith\s|\sand\s)", before, maxsplit=1)[0].strip()
                after = head if 3 <= len(head) <= lim and head != before else ""
            if not after:
                after = drop_words(before, lim)
            if not after:
                rec["length_repair_note"] = f"could not shorten {ln['path']} ({before!r}, limit {lim})"
                return None
            got[0][got[1]] = after
            repairs.append({"path": ln["path"], "model_wrote": before, "studio_used": after, "why": f"the label was {len(before)} characters and the layout holds {lim}, so it was shortened and nothing else changed"})
            continue
        me = EM_RE.match(msg)
        if me:
            got = eng.get_path(cand, me["path"])
            if not got or not isinstance(got[0], dict):
                return None
            sec = got[0]
            repairs.append({"path": me["path"], "model_wrote": str(sec.get("headline_em", "")), "studio_used": "(no emphasis)", "why": "the emphasised words were not inside the headline, so the emphasis was removed and no wording was changed"})
            sec.pop("headline_em", None)
            sec.pop("em_style", None)
            continue
        mr = LIST_RE.match(msg)
        if mr:
            got = eng.get_path(cand, mr["path"])
            if not got or not isinstance(got[0], dict) or not isinstance(got[0].get(got[1]), list):
                return None
            lst, hi = got[0][got[1]], int(mr["hi"])
            if len(lst) <= hi:
                return None
            got[0][got[1]] = lst[:hi]
            repairs.append({"path": mr["path"], "model_wrote": f"{len(lst)} items", "studio_used": f"the first {hi}", "why": f"the layout allows at most {hi} here, so the items beyond the first {hi} were dropped; nothing was rewritten"})
            continue
        m = ENUM_RE.match(msg)
        if not m:
            return None
        got = eng.get_path(cand, m["path"])
        if not got:
            return None
        cur = str(got[0][got[1]]).strip().lower()
        allowed = re.findall(r"'([^']+)'", m["allowed"])
        if cur in allowed or m["path"].endswith(".type") or not allowed:
            return None
        if cur in TONE_WORDS:
            pick = "banner" if "banner" in allowed else allowed[0]
        elif m["path"].endswith(".variant"):
            import difflib
            close = difflib.get_close_matches(cur, allowed, 1, 0.5)
            pick = close[0] if close else ("banner" if "banner" in allowed else allowed[0])
        else:
            return None
        got[0][got[1]] = pick
        repairs.append({"path": m["path"], "model_wrote": cur, "studio_used": pick, "why": f'"{cur}" describes a look, not a layout name; the layout name {pick!r} was used and the look is applied from your visual direction'})
        parent = eng.get_path(cand, m["path"].rsplit(".", 1)[0]) if "." in m["path"] else None
        if cur in ("dark", "black", "night", "dramatic"):
            sect = got[0]
            if isinstance(sect, dict):
                sect["bg"] = "dark"
    if not eng.check_schema(cand, brief):
        # wording the person required that the model left out is added word for word in a short closing text block, never reworded
        fx = eng.check_facts(cand, brief)
        miss_msgs = [i for i in fx if i.get("code") == "missing_required"]
        if miss_msgs and len(miss_msgs) == len(fx):
            items = [x.strip() for x in miss_msgs[0]["message"].split(": ", 1)[1].split(";") if x.strip()]
            secs = cand.get("sections")
            if items and isinstance(secs, list):
                at = next((i for i in range(len(secs) - 1, -1, -1) if secs[i].get("type") not in ("cta", "fine")), len(secs) - 1) + 1
                secs.insert(at, {"type": "text", "heading": "", "body": " ".join(x if x[-1] in ".!?" else x + "." for x in items)})
                repairs.append({"path": f"sections[{at}]", "model_wrote": "(left out)", "studio_used": "; ".join(items), "why": "your brief requires this wording and the model left it out, so it was added exactly as written in a short text block and nothing else changed"})
    if not repairs:
        return None
    left = eng.check_schema(cand, brief)
    if not left:
        left = eng.check_facts(cand, brief)
    if not left:
        left = eng.coverage_issues(cand, brief)
    if left:
        rec["length_repair_note"] = "after the repair the email still failed: " + "; ".join(x["message"][:110] if isinstance(x, dict) else str(x)[:110] for x in left[:3])
        return None
    html, _ = eng.render_spec(cand, brief)
    return cand, html, repairs


LENMSG_RE = re.compile(r"^(?P<path>[\w\.\[\]]+) is too long \((?P<n>\d+) characters, max (?P<lim>\d+)\)")


# ---------------- versions ----------------
def _summary(rec):
    inf = rec["total_seconds"]
    wall = rec.get("wall_seconds", inf)
    rend = rec.get("render_seconds", 0.0)
    return {"timings": {"model_inference_s": inf, "render_s": rend, "validation_and_other_s": round(max(0.0, wall - inf - rend), 2), "design_wall_s": wall}, "seconds": rec["total_seconds"], "attempts": rec["attempt_count"], "first_attempt_valid": rec["first_attempt_ok"], "peak_memory_gb": rec["peak_memory_gb"]}


def make_version(engine, brief, progress, n, label, instruction=None, plan=None, temp=0.0, seed=config.SEED, apply_dir=True):
    rec, spec, html = engine.generate_one(brief, "specialized", temp=temp, seed=seed, progress=progress)
    applied, followed = [], []
    valid = bool(spec is not None and rec["final_ok"])
    enum_repairs = []
    if not valid:
        try:
            fixed = repair_enum(rec, brief, engine, progress)
        except Exception:  # noqa
            fixed = None
        if fixed:
            spec, html, enum_repairs = fixed
            valid = True
            rec["final_issues"] = []
    if valid and apply_dir:
        progress("Checking your visual instructions against the design")
        spec, applied, followed = apply_directives(spec, brief)
        html, _ = eng.render_spec(spec, brief)
    return {"n": n, "label": label, "created": time.time(), "brief": brief, "spec": spec, "html": html, "valid": valid, "issues": rec["final_issues"],
            "summary": _summary(rec), "length_repair_note": rec.get("length_repair_note"), "instruction": instruction, "plan": plan, "directives_applied": applied, "followed_by_model": followed, "studio_repairs": enum_repairs,
            "attempts": [{"attempt": a["attempt"], "ok": a["ok"], "seconds": a["seconds"], "issues": a["issues"]} for a in rec["attempts"]],
            "model": {"base": config.BASE_REPO, "revision": config.BASE_REVISION, "adapter": rec["adapter"], "prompt": eng.PROMPT_VERSION}}


TEXT_KEYS = ("eyebrow", "headline", "sub", "heading", "body", "text", "title")


def section_text_paths(spec, n):
    s = spec["sections"][n - 1]
    return [f"sections[{n - 1}].{k}" for k in TEXT_KEYS if isinstance(s.get(k), str) and s.get(k).strip()]


FIELD_ROLE = {"subject": "the email subject line", "preheader": "the preview text shown after the subject in an inbox", "eyebrow": "the short label above a headline",
              "headline": "the main headline of a section", "sub": "the supporting line under a headline", "heading": "a section heading",
              "body": "the body copy of a section", "text": "the text of a callout", "title": "a title"}


def rewrite_text(engine, before, note, lim, brief, progress, path="", context="", temp=0.0, seed=config.SEED):
    """One field at a time, with its role and its length limit. Over-length answers get one stricter retry, then the old text is kept."""
    role = FIELD_ROLE.get(path.split(".")[-1].split("[")[0], "a piece of email copy")
    req = [x for x in brief.get("must_include", []) if x.lower() in str(before).lower()]
    facts = " | ".join(brief.get("facts", []))[:900]

    def ask(extra=""):
        msgs = [{"role": "user", "content": (f"You are editing ONE piece of an email: {role}. Current text: {before}\n"
                                              + (f"Other copy in this email, for context only (do not copy it into this piece): {context}\n" if context else "")
                                              + f"Instruction from the person: {note}\n"
                                              f"Facts you may use, add nothing new: {facts}\n"
                                              f"Keep these exact items unchanged: {'; '.join(req) if req else '(none)'}\n"
                                              f"Write only the new text for this one piece, at most {lim} characters. If the instruction does not apply to this piece, return the current text unchanged. "
                                              f"Return only the text, no quotes.{extra}")}]
        text, _m = engine.backend.gen(msgs, temp=temp, seed=seed, max_tokens=160)
        return eng._tidy_line(text)

    out = ask()
    if len(out) > lim:
        out = ask(f" Your last answer was too long. The limit is {lim} characters; aim for {int(lim * 0.7)}.")
    return out if 0 < len(out) <= lim else before


def new_issues(version, issues):
    """A change is judged on what it introduces. Notes the current email already carried (for example a faithfulness note on text the person did not touch) do not block an unrelated change."""
    before = {i["message"] for i in (version.get("issues") or [])}
    return [i for i in issues if i["message"] not in before]


def revise_element(engine, version, plan, instruction, progress, n, temp=0.0, seed=config.SEED):
    """Rewrite one line, one section or the button text, validate the whole email, re-render. Nothing else in the email changes."""
    engine.use("specialized")
    spec = copy.deepcopy(version["spec"])
    brief = copy.deepcopy(version["brief"])
    note = (plan.get("rewrite_note") or instruction).strip()
    sc = plan["scope"]
    changes = []
    if sc == "cta":
        label = str(plan.get("cta_label") or "").strip()
        if not label:
            progress("Writing the new button text")
            label = rewrite_text(engine, spec.get("cta", {}).get("primary", ""), note, 28, brief, progress, "title", "", temp, seed)
        label = label[:28]
        before = spec.get("cta", {}).get("primary")
        if label and label != before:
            spec.setdefault("cta", {})["primary"] = label
            changes.append({"path": "cta.primary", "before": before, "after": label})
            brief.setdefault("cta", {})["label"] = label
    else:
        if sc == "subject":
            targets = [("subject", 60)]
        elif sc == "preheader":
            targets = [("preheader", 100)]
        else:
            targets = [(p, eng.LIM.get(p.split(".")[-1], 200)) for p in section_text_paths(spec, plan["section_number"])]
        ctx = " / ".join(str(spec.get(k, "")) for k in ("subject",))
        for path, lim in targets:
            r = eng.get_path(spec, path)
            if not r:
                continue
            before = r[0][r[1]]
            progress(f"Rewriting {path}")
            after = rewrite_text(engine, before, note, lim, brief, progress, path, ctx, temp, seed)
            if after and after != before:
                r[0][r[1]] = after
                changes.append({"path": path, "before": before, "after": after})
    issues = new_issues(version, eng.validate_spec(spec, brief)) if changes else [{"code": "nochange", "message": "the rewrite left the text unchanged"}]
    ok = not issues
    html = eng.render_spec(spec, brief)[0] if ok else None
    if ok:  # later whole-email revisions must keep wording the person asked for
        for c in changes:
            txt = str(c["after"]).strip()
            if c["path"] != "cta.primary" and 3 <= len(txt) <= 90 and txt not in brief.get("must_include", []):
                brief.setdefault("must_include", []).append(txt)
            if c["path"] != "cta.primary" and 3 <= len(txt) <= 90 and txt not in brief.setdefault("pinned", []):
                brief["pinned"].append(txt)
    return {"n": n, "label": f"Revised {sc}" + (f" {plan['section_number']}" if plan.get("section_number") else ""), "created": time.time(), "brief": brief if ok else version["brief"],
            "spec": spec if ok else version["spec"], "html": html if ok else version["html"], "valid": ok, "issues": issues, "summary": version.get("summary"),
            "instruction": instruction, "plan": plan, "element_changes": changes, "directives_applied": version.get("directives_applied", []),
            "followed_by_model": version.get("followed_by_model", []), "studio_repairs": version.get("studio_repairs", []), "attempts": [], "model": version.get("model"),
            "rejected_spec": spec if not ok else None}


LITERAL_RE = re.compile(r"^\s*(?:please\s+)?(?:change|set|make|update|replace|rename)\s+(?:the\s+)?(?P<what>main headline|hero headline|headline|subject line|subject|preheader|preview text|subheadline|sub headline)\s+(?:to|so it says|so that it says|say|read|as)\s*:?\s*[\"\u201c\u2018']?(?P<val>.+?)[\"\u201d\u2019']?[.!]?\s*$", re.I | re.S)


def literal_edit(version, text, n):
    """A request that spells out the new wording ("Change the headline to ...") is applied as written, with no model call.
    Returns a new version dict, or None when the message is not of that form."""
    m = LITERAL_RE.match(text.strip())
    if not m:
        return None
    what, val = m.group("what").lower(), m.group("val").strip()
    if not val or len(val) > 160 or "\n" in val:
        return None
    spec = copy.deepcopy(version["spec"])
    brief = copy.deepcopy(version["brief"])
    if what.startswith("subject"):
        path, scope, lim = "subject", "subject", 60
    elif what in ("preheader", "preview text"):
        path, scope, lim = "preheader", "preheader", 100
    else:
        key = "sub" if what.replace(" ", "").startswith("subhead") else "headline"
        idx = next((i for i, sec in enumerate(spec.get("sections", [])) if sec.get("type") == "hero" and isinstance(sec.get(key), str)), None)
        if idx is None:
            idx = next((i for i, sec in enumerate(spec.get("sections", [])) if isinstance(sec.get(key), str)), None)
        if idx is None:
            return None
        path, scope, lim = f"sections[{idx}].{key}", "section", eng.LIM.get(key, 120)
    r = eng.get_path(spec, path)
    if not r:
        return None
    before = r[0][r[1]]
    plan = {"scope": scope, "section_number": (int(re.search(r"\[(\d+)\]", path).group(1)) + 1) if scope == "section" else None, "literal": True,
            "rewrite_note": text.strip(), "visual_change": "", "tone_change": "", "add_facts": [], "remove_facts": [], "cta_label": ""}
    changes = []
    issues = []
    if len(val) > lim:
        issues = [{"code": "too_long", "message": f"that wording is {len(val)} characters and this line holds {lim}"}]
    elif val == before:
        issues = [{"code": "nochange", "message": "the line already says that"}]
    else:
        r[0][r[1]] = val
        changes.append({"path": path, "before": before, "after": val})
        if path.endswith(".headline") and r[0].get("headline_em") and str(r[0]["headline_em"]) not in val:
            changes.append({"path": path + "_em", "before": r[0]["headline_em"], "after": None})  # emphasis words must sit inside the headline
            r[0].pop("headline_em", None)
            r[0].pop("em_style", None)
        # the wording is the person's own, so it counts as a supplied fact for the checks
        if val not in brief.get("facts", []):
            brief.setdefault("facts", []).append(val if val[-1] in ".!?" else val + ".")
        issues = new_issues(version, eng.validate_spec(spec, brief))
    ok = not issues
    html = eng.render_spec(spec, brief)[0] if ok else None
    if ok and 3 <= len(val) <= 90 and val not in brief.get("must_include", []):
        brief.setdefault("must_include", []).append(val)
    if ok and val not in brief.setdefault("pinned", []):
        brief["pinned"].append(val)
    return {"n": n, "label": "Revised " + ("subject" if scope == "subject" else "preheader" if scope == "preheader" else what), "created": time.time(),
            "brief": brief if ok else version["brief"], "spec": spec if ok else version["spec"], "html": html if ok else version["html"], "valid": ok, "issues": issues,
            "summary": version.get("summary"), "instruction": text, "plan": plan, "element_changes": changes, "directives_applied": version.get("directives_applied", []),
            "followed_by_model": version.get("followed_by_model", []), "studio_repairs": version.get("studio_repairs", []), "attempts": [], "model": version.get("model"),
            "rejected_spec": spec if not ok else None}


# ---------------- session record ----------------
def path_for(cid):
    return store.collection("chats") / f"{cid}.json"


def load(cid):
    return store.read(path_for(cid))


def save(rec):
    rec["updated"] = time.time()
    store.write(path_for(rec["id"]), rec)
    return rec


def new_session(prompt):
    return {"id": store.new_id("chat"), "created": time.time(), "updated": time.time(), "source_prompt": prompt, "extra_prompt": [], "messages": [], "versions": [],
            "state": "new", "questions": [], "interpretation": None}


def say(rec, role, text, **meta):
    rec["messages"].append({"role": role, "text": text, "t": time.time(), **meta})


def full_text(rec):
    return rec["source_prompt"] + "".join("\n\nAdditional details from the person: " + x for x in rec["extra_prompt"])


def interpretation_view(res):
    rep = res["report"]
    return {"report": rep, "model_json": res["model_json"], "info": {k: v for k, v in res["info"].items() if k not in ("raw_output", "raw_output_retry")},
            "raw_output": res["info"].get("raw_output"), "brief": res["brief"]}


def start_or_continue(rec, interp, engine, progress, allow_placeholders=False):
    """Interpret everything the person has said so far. Ask when something required is missing, otherwise design the email."""
    _t0 = time.time()
    res = interp.run(full_text(rec), allow_placeholders=allow_placeholders, progress=progress)
    rec["interpretation"] = interpretation_view(res)
    q = res["report"]["questions"]
    if q:
        rec["state"], rec["questions"] = "awaiting", q
        say(rec, "studio", "I need a little more before I can design this. I will not invent these:\n- " + "\n- ".join(q), questions=q)
        return save(rec)
    rec["state"], rec["questions"] = "ready", []
    rep = res["report"]
    notes = []
    if rep["placeholders"]:
        notes.append("Placeholders used (clearly marked): " + ", ".join(p["field"] for p in rep["placeholders"]))
    if rep["inferred"]:
        notes.append("I assumed: " + "; ".join(f"{x['field']} = {x['value']}" for x in rep["inferred"]))
    say(rec, "studio", "I read your prompt and designed the email. " + " ".join(notes), interpretation=True)
    v = make_version(engine, res["brief"], progress, len(rec["versions"]) + 1, "First design", instruction=None)
    tm = v["summary"]["timings"]
    tm["interpret_s"] = res["info"]["seconds"]
    tm["total_until_email_s"] = round(time.time() - _t0, 1)
    rec["versions"].append(v)
    return save(rec)


def _scope_text(plan):
    return plan["scope"] + (f" {plan['section_number']}" if plan.get("section_number") else "")


def handle_message(rec, text, interp, engine, progress, allow_placeholders=False):
    say(rec, "user", text)
    if rec["state"] in ("awaiting", "new") or not rec["versions"]:
        rec["extra_prompt"].append(text)
        return start_or_continue(rec, interp, engine, progress, allow_placeholders)
    cur = next((x for x in reversed(rec["versions"]) if x.get("valid")), rec["versions"][-1])
    lit = literal_edit(cur, text, len(rec["versions"]) + 1)
    if lit is not None:
        if lit["valid"]:
            rec["versions"].append(lit)
            say(rec, "studio", f"Changed: {_scope_text(lit['plan'])}. Applied exactly as you wrote it, with no other change.", version=lit["n"])
        else:
            rec.setdefault("rejected", []).append(lit)
            say(rec, "studio", "That change did not pass the checks, so your current email is unchanged and nothing else was touched. " + "; ".join(i["message"] for i in lit["issues"][:2]), rejected=True)
        return save(rec)
    plan, pinfo = I.plan_revision(interp.engine, cur["brief"], cur["spec"], text, progress)
    plan_note = pinfo.get("note")
    pi = {"model": pinfo["model"], "seconds": pinfo["seconds"], "note": plan_note, "raw_output": pinfo["raw_output"]}
    if plan["scope"] == "directions":
        return directions(rec, cur, text, interp, engine, progress, pi)
    if plan["scope"] == "email":
        nb = I.revise_brief(cur["brief"], plan, text)
        v = make_version(engine, nb, progress, len(rec["versions"]) + 1, "Revised design", instruction=text, plan=plan)
    else:
        v = revise_element(engine, cur, plan, text, progress, len(rec["versions"]) + 1)
    v["plan_info"] = pi
    msg = f"Changed: {_scope_text(plan)}."
    if plan_note:
        msg += " " + plan_note.strip()
    if v["valid"]:
        rec["versions"].append(v)
        say(rec, "studio", msg, version=v["n"])
    else:
        rec.setdefault("rejected", []).append(v)
        say(rec, "studio", "That change did not pass the checks, so your current email is unchanged and nothing else was touched. " + "; ".join(i["message"] for i in v["issues"][:2]) + " You can reword the request, or choose Regenerate, The whole email, if you want a full redesign.", rejected=True)
    return save(rec)


def directions(rec, cur, text, interp, engine, progress, pi, n=3):
    """Three substantially different creative directions: the untuned base model writes the directions, the specialized model designs each one."""
    progress("Thinking up three different creative directions")
    ds, note = I.propose_directions(interp.engine, cur["brief"], text, n, progress)
    made = []
    for k, d in enumerate(ds, 1):
        progress(f"Designing direction {k} of {len(ds)}")
        nb = I.revise_brief(cur["brief"], {"scope": "email", "visual_change": d["look"], "tone_change": d.get("tone", ""), "add_facts": [], "remove_facts": []}, text)
        v = make_version(engine, nb, progress, len(rec["versions"]) + len(made) + 1, f"Direction {k}: {d['name']}", instruction=text, plan={"scope": "directions", "direction": d})
        v["plan_info"] = pi
        made.append(v)
    ok = [v for v in made if v["valid"]]
    rec["versions"].extend(ok)
    say(rec, "studio", f"Made {len(ok)} of {len(made)} directions: " + "; ".join(v["label"] for v in ok) + ("." if len(ok) == len(made) else ". The others did not pass the checks."), versions=[v["n"] for v in ok])
    if not ok:
        rec.setdefault("rejected", []).extend(made)
    return save(rec)


def regenerate(rec, target, engine, progress, seed=None):
    cur = rec["versions"][-1]
    seed = seed or int(time.time()) % 100000
    if target == "email":
        v = make_version(engine, cur["brief"], progress, len(rec["versions"]) + 1, "New variation", instruction="regenerate the whole email", temp=0.7, seed=seed)
        say(rec, "studio", "Generated a new variation of the whole email.", version=v["n"])
    else:
        if target in ("subject", "preheader"):
            plan = {"scope": target, "section_number": None, "rewrite_note": "Write a fresh alternative with the same meaning."}
        else:
            plan = {"scope": "section", "section_number": int(target), "rewrite_note": "Write a fresh alternative with the same meaning and the same facts."}
        v = revise_element(engine, cur, plan, "regenerate " + str(target), progress, len(rec["versions"]) + 1, temp=0.7, seed=seed)
        say(rec, "studio", f"Regenerated {target}." + ("" if v["valid"] else " It did not pass the checks, so the previous email is kept."), version=v["n"])
    if v["valid"]:
        rec["versions"].append(v)
    else:
        rec.setdefault("rejected", []).append(v)
    return save(rec)


def view(rec, full=False):
    """The session as the interface and API show it. Large raw model text is only included when asked for."""
    out = {k: rec[k] for k in ("id", "created", "updated", "state", "questions", "source_prompt", "extra_prompt", "messages")}
    out["interpretation"] = {k: v for k, v in (rec.get("interpretation") or {}).items() if full or k != "raw_output"} if rec.get("interpretation") else None
    out["versions"] = []
    for v in rec["versions"]:
        x = dict(v)
        if not full:
            x.pop("rejected_spec", None)
            if x.get("plan_info"):
                x["plan_info"] = {k: y for k, y in x["plan_info"].items() if k != "raw_output"}
        out["versions"].append(x)
    out["current"] = out["versions"][-1] if out["versions"] else None
    return out

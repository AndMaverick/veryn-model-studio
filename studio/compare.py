"""Model comparison and blind evaluation.
Every output carries an explicit provenance label: LIVE (generated now on this computer), RECORDED (shipped with the research,
generated earlier), IMPORTED (supplied by the user), or CONFIGURED (live from a model the user configured)."""
import json, os, random, re, time, urllib.request
from . import config, store, engine as eng, briefs as B

LABELS = {"live": "Live: generated just now on this computer", "recorded": "Recorded: shipped with the research, not generated now",
          "imported": "Imported: supplied by you", "configured": "Live: configured external model"}


def recorded_claude(brief_id):
    d = store.read(config.RECORDED_CLAUDE, {}) or {}
    return d.get(brief_id)


def recorded_v20n(brief_id):
    return store.read(config.RECORDED_V20N_VALID44 / f"{brief_id}.json")


def tech(spec, brief):
    if spec is None:
        return {"valid": False, "issues": [{"code": "none", "message": "no output"}]}
    iss = eng.validate_spec(spec, brief)
    return {"valid": not iss, "issues": iss}


def entry(source, label, kind, spec, brief, html=None, metrics=None, note=None):
    t = tech(spec, brief) if spec is not None else {"valid": None, "issues": []}
    if spec is not None and html is None and t["valid"]:
        try:
            html, _ = eng.render_spec(spec, brief)
        except Exception as e:  # noqa
            t["render_error"] = repr(e)
    return {"source": source, "label": label, "provenance": kind, "provenance_text": LABELS[kind], "spec": spec, "html": html,
            "technical": t, "metrics": metrics or {}, "note": note}


def recorded_entries(brief):
    out = []
    c = recorded_claude(brief["id"])
    if c is not None:
        out.append(entry("claude_recorded", "Claude (recorded output, earlier research run)", "recorded", c, brief,
                         note="Recorded from a Claude reference run in the Final 24 benchmark. It is a frontier benchmark, not generated now."))
    v = recorded_v20n(brief["id"])
    if v is not None:
        out.append(entry("v20n_recorded", "Specialized Ministral (recorded greedy reference run)", "recorded", v, brief))
    return out


def live_entry(engine, brief, kind, progress):
    rec, spec, html = engine.generate_one(brief, kind, progress=progress)
    label = config.MODEL_LABEL if kind == "specialized" else config.BASE_LABEL
    e = entry(kind, label, "live", spec, brief, html=html, metrics={"seconds": rec["total_seconds"], "attempts": rec["attempt_count"], "first_attempt_valid": rec["first_attempt_ok"],
              "peak_memory_gb": rec["peak_memory_gb"], "tokens": rec["total_generation_tokens"]})
    if spec is None:
        e["technical"] = {"valid": False, "issues": rec["final_issues"]}
    return e


def imported_entries(brief_id):
    d = store.collection("materials") / "app_outputs"
    out = []
    for o in store.list_dir(d):
        if o.get("brief_id") == brief_id:
            b = o.get("_brief") or None
            out.append({"source": "imported:" + o["id"], "label": o["name"], "provenance": "imported", "provenance_text": LABELS["imported"], "spec": o.get("spec"),
                        "html": o.get("html"), "technical": o.get("technical", {"valid": None, "issues": []}), "metrics": {}, "note": o.get("note")})
    return out


# ---- optional configured external model (OpenAI compatible chat endpoint). Off unless the user configures it. ----
CFG = lambda: store.read(config.HOME / "external_models.json", {"models": []})  # noqa: E731


class RemoteBackend:
    """Same interface as the local backend so the identical generate/validate/retry loop applies."""
    def __init__(self, cfg):
        self.cfg, self.kind = cfg, "remote"
        self.prefix = self.base_cache = None
        self.load_seconds = 0

    def load(self, kind, prefix=None):
        if not os.environ.get(self.cfg.get("api_key_env", "")) and not self.cfg.get("no_key"):
            raise RuntimeError(f"No credentials: set the environment variable {self.cfg.get('api_key_env')} before starting Studio.")

    def gen(self, messages, temp=0.0, seed=config.SEED, max_tokens=config.MAX_TOKENS):
        body = json.dumps({"model": self.cfg["model"], "messages": messages, "temperature": temp, "max_tokens": max_tokens}).encode()
        req = urllib.request.Request(self.cfg["endpoint"].rstrip("/") + "/chat/completions", data=body, headers={"Content-Type": "application/json"})
        k = os.environ.get(self.cfg.get("api_key_env", ""))
        if k:
            req.add_header("Authorization", "Bearer " + k)
        t = time.time()
        with urllib.request.urlopen(req, timeout=300) as r:
            o = json.loads(r.read())
        text = o["choices"][0]["message"]["content"]
        u = o.get("usage", {})
        return text, {"seconds": round(time.time() - t, 1), "generation_tokens": u.get("completion_tokens"), "prompt_tokens": u.get("prompt_tokens"),
                      "cached_prompt_tokens": 0, "prompt_tps": 0, "generation_tps": 0, "peak_memory_gb": None}


def configured_entry(cfg, brief, progress):
    e = eng.Engine(RemoteBackend(cfg))
    rec, spec, html = e.generate_one(brief, "remote", progress=progress)
    r = entry("configured:" + cfg["name"], cfg["name"] + " (configured)", "configured", spec, brief, html=html,
              metrics={"seconds": rec["total_seconds"], "attempts": rec["attempt_count"], "first_attempt_valid": rec["first_attempt_ok"]})
    if spec is None:
        r["technical"] = {"valid": False, "issues": rec["final_issues"]}
    return r


FREE_SYSTEM = "You are a senior B2B email designer. Follow the request exactly. Return one complete HTML email document only, with inline styles and table layout suitable for Outlook. No commentary."


def free_entry(cfg, prompt, progress):
    """The configured model gets the person's original prompt word for word and writes HTML freely, with no Studio schema. Not validated against the schema."""
    be = RemoteBackend(cfg)
    be.load("remote")
    progress(f"Asking {cfg['name']} with your original prompt")
    text, m = be.gen([{"role": "system", "content": FREE_SYSTEM}, {"role": "user", "content": prompt}], max_tokens=6000)
    html = re.sub(r"^```(?:html)?\s*|\s*```$", "", text.strip(), flags=re.I)
    return {"source": "free:" + cfg["name"], "label": cfg["name"] + " (your prompt, free-form HTML)", "provenance": "configured", "provenance_text": LABELS["configured"],
            "spec": None, "html": html, "technical": {"valid": None, "issues": []}, "metrics": {"seconds": m["seconds"], "tokens": m.get("generation_tokens")},
            "note": "Received your original prompt exactly as written and chose its own structure. The Studio's schema checks do not apply to free-form HTML."}


def pasted_entries(pasted):
    out = []
    for i, p in enumerate(pasted or []):
        if str(p.get("html", "")).strip():
            out.append({"source": f"pasted:{i}", "label": p.get("label") or f"Supplied output {i + 1}", "provenance": "imported", "provenance_text": LABELS["imported"],
                        "spec": None, "html": p["html"], "technical": {"valid": None, "issues": []}, "metrics": {}, "note": "Supplied by you. Shown as received; the Studio's schema checks do not apply."})
    return out


def run_comparison(engine, brief, sources, progress, configured=None, prompt=None, interpretation=None, free=None, pasted=None):
    """sources: any of specialized, base, recorded, imported, configured names. Every live model receives the same campaign."""
    entries = []
    for s in ("specialized", "base"):
        if s in sources:
            entries.append(live_entry(engine, brief, s, progress))
    if "recorded" in sources:
        entries += recorded_entries(brief)
    if "imported" in sources:
        entries += imported_entries(brief["id"])
    for cfg in (CFG().get("models") or []):
        if cfg["name"] in (configured or []):
            entries.append(configured_entry(cfg, brief, progress))
    entries += pasted_entries(pasted)
    for cfg in (CFG().get("models") or []):
        if cfg["name"] in (free or []):
            if not prompt:
                raise RuntimeError("A free-form comparison needs the original prompt.")
            entries.append(free_entry(cfg, prompt, progress))
    cid = store.new_id("cmp")
    rec = {"id": cid, "created": time.time(), "brief": brief, "entries": entries, "source_prompt": prompt, "interpretation": interpretation,
           "note": "Technical validity is checked by code. Creative preference is a separate human judgment and is not inferred from any count."}
    store.write(store.collection("comparisons") / f"{cid}.json", rec)
    return rec


# ---- blind sessions ----
def create_blind(name, cmp_ids):
    items = []
    for cid in cmp_ids:
        c = store.read(store.collection("comparisons") / f"{cid}.json")
        if not c:
            continue
        es = [e for e in c["entries"] if e.get("html")]
        if len(es) < 2:
            continue
        random.shuffle(es)
        items.append({"comparison": cid, "brief_id": c["brief"]["id"], "brief_summary": c["brief"]["goal"],
                      "options": [{"key": "ABCDEFGH"[i], "html": e["html"], "source": e["source"], "label": e["label"], "provenance": e["provenance"], "valid": e["technical"]["valid"]} for i, e in enumerate(es)],
                      "vote": None})
    sid = store.new_id("blind")
    s = {"id": sid, "name": name or "Blind comparison", "created": time.time(), "items": items, "revealed": False}
    store.write(store.collection("blind") / f"{sid}.json", s)
    return s


def blind_public(s):
    """What the evaluator may see: letters and rendered emails only until the session is revealed."""
    out = {"id": s["id"], "name": s["name"], "revealed": s["revealed"], "items": []}
    for it in s["items"]:
        o = {"index": len(out["items"]), "brief_id": it["brief_id"] if s["revealed"] else None, "brief_summary": it["brief_summary"], "voted": it["vote"] is not None,
             "options": [{"key": x["key"], "html": x["html"]} for x in it["options"]]}
        if s["revealed"]:
            o["options"] = [dict(x_pub, source=x["source"], label=x["label"], provenance=x["provenance"], technically_valid=x["valid"]) for x_pub, x in zip(o["options"], it["options"])]
            o["vote"] = it["vote"]
        out["items"].append(o)
    return out


def blind_vote(sid, idx, pick, reason, technical_note=""):
    s = store.read(store.collection("blind") / f"{sid}.json")
    it = s["items"][idx]
    if pick not in [o["key"] for o in it["options"]] and pick != "tie":
        raise ValueError("Pick one of the letters, or tie.")
    it["vote"] = {"pick": pick, "reason": reason, "time": time.time(), "technical_note": technical_note}
    store.write(store.collection("blind") / f"{sid}.json", s)
    return blind_public(s)


def blind_reveal(sid, force=False):
    s = store.read(store.collection("blind") / f"{sid}.json")
    if not force and any(i["vote"] is None for i in s["items"]):
        raise ValueError("Finish voting on every pair before revealing, so the identities cannot influence your picks.")
    s["revealed"] = True
    store.write(store.collection("blind") / f"{sid}.json", s)
    wins = {}
    for it in s["items"]:
        if it["vote"] and it["vote"]["pick"] != "tie":
            src = next(o for o in it["options"] if o["key"] == it["vote"]["pick"])["label"]
            wins[src] = wins.get(src, 0) + 1
    return {"session": blind_public(s), "preference_counts": wins, "note": "Preference counts are human creative judgments from this session only. They are separate from technical validity and are not a benchmark of quality."}

"""Materials import: organize by brand and campaign. Importing never trains anything and is kept apart from training and benchmark data."""
import json, time, re
from . import store, config, briefs as B, engine as eng

KINDS = ["email", "brief", "app_output", "specialized_output", "ideal_reference", "other"]


def root():
    return store.collection("materials")


def add(meta, content, filename=None):
    kind = meta.get("kind", "other")
    if kind not in KINDS:
        raise ValueError("kind must be one of " + ", ".join(KINDS))
    mid = store.new_id("mat")
    rec = {"id": mid, "kind": kind, "brand": (meta.get("brand") or "Unsorted").strip(), "campaign": (meta.get("campaign") or "General").strip(),
           "objective": (meta.get("objective") or "").strip(), "name": meta.get("name") or filename or mid, "created": time.time(), "filename": filename,
           "note": "Imported material. Stored separately from training and benchmark data. Importing does not train or change the model."}
    text = content.decode("utf-8", "replace") if isinstance(content, bytes) else content
    if kind == "brief":
        try:
            o = json.loads(text)
            o = o[0] if isinstance(o, list) else o
            o = B.complete(o)
            rec["problems"] = B.validate_brief(o)
            rec["brief"] = o
        except Exception:
            rec["brief"] = None
            rec["problems"] = ["This is not a JSON brief; it is stored as a reference document."]
            rec["text"] = text[:200000]
    elif kind in ("app_output", "specialized_output", "ideal_reference"):
        rec["brief_id"] = meta.get("brief_id", "")
        t = text.strip()
        if t.startswith("{"):
            try:
                rec["spec"] = json.loads(t)
            except Exception:
                rec["html"] = t
        else:
            rec["html"] = t
        if rec.get("spec") is not None and meta.get("brief"):
            rec["technical"] = {"valid": not eng.validate_spec(rec["spec"], meta["brief"]), "issues": eng.validate_spec(rec["spec"], meta["brief"])}
        sub = "app_outputs"
        store.write(root() / sub / f"{mid}.json", rec)
        store.write(root() / "index" / f"{mid}.json", {k: rec[k] for k in ("id", "kind", "brand", "campaign", "objective", "name", "created", "brief_id")})
        return rec
    else:
        rec["html" if "<html" in text.lower() or "<table" in text.lower() else "text"] = text[:2000000]
    store.write(root() / "items" / f"{mid}.json", rec)
    store.write(root() / "index" / f"{mid}.json", {k: rec.get(k) for k in ("id", "kind", "brand", "campaign", "objective", "name", "created")})
    return rec


def tree():
    idx = store.list_dir(root() / "index", newest_first=False)
    t = {}
    for r in idx:
        t.setdefault(r["brand"], {}).setdefault(r["campaign"], []).append(r)
    return t


def get(mid):
    return store.read(root() / "items" / f"{mid}.json") or store.read(root() / "app_outputs" / f"{mid}.json")

"""Runs the creative gallery prompts once each, with default settings, against a running Studio. No retries, no hand editing.
Usage: gallery_run.py BASE_URL OUT_DIR
Every prompt is run exactly once and every outcome is recorded, including failures."""
import json, pathlib, sys, time, urllib.request, urllib.error

BASE, OUT = sys.argv[1], pathlib.Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
ROOT = pathlib.Path(__file__).resolve().parent.parent
PROMPTS = {p["id"]: p for p in json.loads((ROOT / "data/sample_prompts.json").read_text())}
ORDER = ["g1_enterprise_announcement", "g2_product_launch", "g3_conference", "g4_lifecycle", "g5_ambitious", "p2_unseen_webinar", "p3_many_constraints", "p5_messy_pasted"]


def call(path, body=None, timeout=1800):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def run_job(path, body):
    t = time.time()
    s, r = call(path, body)
    if s >= 400:
        return {"_error": r.get("error"), "_seconds": round(time.time() - t, 1)}
    jid = r["job"]["id"]
    while True:
        s, j = call(f"/api/jobs/{jid}")
        j = j["job"]
        if j["status"] in ("done", "error", "cancelled"):
            return dict(j.get("result") or {}, _status=j["status"], _error=j.get("error"), _seconds=round(time.time() - t, 1))
        time.sleep(1)


def save(name, c):
    (OUT / f"{name}.json").write_text(json.dumps(c, indent=1))
    cur = (c or {}).get("current") or {}
    if cur.get("html"):
        (OUT / f"{name}.html").write_text(cur["html"])
    for v in (c or {}).get("versions", []):
        if v.get("html"):
            (OUT / f"{name}_v{v['n']}.html").write_text(v["html"])


def package(name, c):
    """Downloads the sendable package for the latest valid version and returns its size, so the size of the embedded preview and the package can be compared."""
    cur = (c or {}).get("current") or {}
    if not c.get("id") or not cur.get("valid"):
        return {}
    try:
        with urllib.request.urlopen(f"{BASE}/api/chat/{c['id']}/package?version={cur['n']}", timeout=300) as r:
            data = r.read()
    except Exception as e:  # noqa
        return {"package_error": repr(e)}
    (OUT / f"{name}.zip").write_bytes(data)
    import zipfile, io
    zf = zipfile.ZipFile(io.BytesIO(data))
    return {"preview_html_bytes": len(cur.get("html") or ""), "package_bytes": len(data), "package_html_bytes": zf.getinfo("index.html").file_size, "package_images": len([n for n in zf.namelist() if n.startswith("assets/")])}


summary = []
for pid in ORDER:
    p = PROMPTS[pid]
    c = run_job("/api/chat", {"prompt": p["prompt"]})
    save(pid, c)
    cur = c.get("current") or {}
    summary.append({"id": pid, "title": p["title"], "state": c.get("state"), "valid": cur.get("valid"), "seconds": c.get("_seconds"), "error": c.get("_error"),
                    "attempts": (cur.get("summary") or {}).get("attempts"), "timings": (cur.get("summary") or {}).get("timings"),
                    "applied_by_studio": [d for d in cur.get("directives_applied", [])] if cur else [], "repaired_by_studio": cur.get("studio_repairs", []) if cur else [], **package(pid, c)})
    print(pid, c.get("state"), cur.get("valid"), c.get("_seconds"), flush=True)
    if pid == "g2_product_launch" and c.get("id"):
        r = run_job(f"/api/chat/{c['id']}/message", {"message": "Change the button to say Book a private demo and do not touch anything else."})
        save(pid + "_cta_revision", r)
        summary.append({"id": pid + "_cta_revision", "title": "Targeted change: button text only", "state": r.get("state"), "valid": (r.get("current") or {}).get("valid"), "seconds": r.get("_seconds")})
    if pid == "g5_ambitious" and c.get("id"):
        r = run_job(f"/api/chat/{c['id']}/message", {"message": "Give me three substantially different creative directions."})
        save(pid + "_directions", r)
        summary.append({"id": pid + "_directions", "title": "Three creative directions", "state": r.get("state"), "versions": len(r.get("versions", [])), "seconds": r.get("_seconds")})
(OUT / "summary.json").write_text(json.dumps(summary, indent=1))
print("done", len(summary))

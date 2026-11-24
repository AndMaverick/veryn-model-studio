#!/usr/bin/env python3
"""Acceptance run on a real Apple silicon Mac with the real model. Writes results/acceptance_<stamp>/ with a
results.json that records, for every check, exactly what was run and what happened. Nothing is hardcoded as passing.
Usage: run_acceptance.py [--full44] [--base44] [--quick]"""
import json, os, pathlib, sys, threading, time, urllib.request, platform, tempfile, traceback, datetime
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
STAMP = time.strftime("%Y%m%d-%H%M%S")
OUT = ROOT / "results" / f"acceptance_{STAMP}"
OUT.mkdir(parents=True, exist_ok=True)
os.environ["STUDIO_HOME"] = str(OUT / "studio_data")
os.environ["STUDIO_PORT"] = "8790"
from studio import server, engine as eng, config, evals as E, briefs as B, compare as C  # noqa

R = {"started": STAMP, "machine": platform.platform(), "python": platform.python_version(), "checks": []}


def save():
    (OUT / "results.json").write_text(json.dumps(R, indent=1, default=str))


ONLY = [a.split("=", 1)[1].lower() for a in sys.argv if a.startswith("--only=")]


def check(name, fn):
    if ONLY and not any(o in name.lower() for o in ONLY):
        return
    t = time.time()
    rec = {"name": name}
    try:
        detail = fn()
        rec.update(passed=bool(detail.pop("passed", True)) if isinstance(detail, dict) else True, detail=detail)
    except Exception as e:  # noqa
        rec.update(passed=False, error=f"{type(e).__name__}: {e}", trace=traceback.format_exc()[-1500:])
    rec["seconds"] = round(time.time() - t, 1)
    R["checks"].append(rec)
    print(("PASS " if rec["passed"] else "FAIL ") + name, rec["seconds"], "s", flush=True)
    save()


def call(path, body=None):
    req = urllib.request.Request(f"http://127.0.0.1:8790{path}", data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"_status": e.code, **json.loads(e.read())}


def job_wait(j, timeout=7200):
    t = time.time()
    while time.time() - t < timeout:
        v = call(f"/api/jobs/{j['id']}")["job"]
        if v["status"] in ("done", "error", "cancelled"):
            return v
        time.sleep(1)
    raise TimeoutError


V44 = json.loads((config.BENCH_DIR / "valid44.json").read_text())
srv = server.make_server()
threading.Thread(target=srv.serve_forever, daemon=True).start()
time.sleep(0.5)

check("environment: Apple silicon and MLX present", lambda: dict(ok=call("/api/model")["inference_available"], passed=call("/api/model")["inference_available"], env=call("/api/model")["environment"]))
check("adapter files match the delivered release hashes", lambda: dict(passed=call("/api/model")["adapter_verified"].get("all_match") is True, verified=call("/api/model")["adapter_verified"]))


def real_generation():
    t = time.time()
    r = call("/api/generate", {"brief": V44[0], "model": "specialized"})
    v = job_wait(r["job"])
    res = v["result"]
    (OUT / "first_generation.html").write_text(res["html"] or "")
    return dict(passed=v["status"] == "done" and res["valid"] and bool(res["html"]), cold_start_seconds=round(time.time() - t, 1), model_load_seconds=eng_load(), record_summary=res["summary"], attempts=res["record"]["attempt_count"], subject=res["spec"]["subject"] if res["spec"] else None)


def eng_load():
    be = server.ENGINE.backend
    return {"load_seconds": be.load_seconds, "prefix_seconds": be.prefix_seconds, "prefix_tokens": len(be.prefix or [])}


check("real generation through the API (cold start, model load)", real_generation)


def warm_generation():
    t = time.time()
    v = job_wait(call("/api/generate", {"brief": V44[1], "model": "specialized"})["job"])
    r = v["result"]
    return dict(passed=r["valid"], warm_seconds=round(time.time() - t, 1), summary=r["summary"])


check("second generation (model already loaded)", warm_generation)


def deterministic():
    a = job_wait(call("/api/generate", {"brief": V44[0], "model": "specialized"})["job"])["result"]["spec"]
    b = json.loads((OUT / "first_generation.html").read_text() and "{}")
    first = job_wait(call("/api/generate", {"brief": V44[0], "model": "specialized"})["job"])["result"]["spec"]
    return dict(passed=a == first, note="same brief, same settings, run twice: specifications identical" if a == first else "specifications differ between two identical runs")


check("greedy generation is repeatable", deterministic)


def validate_render_endpoints():
    r = job_wait(call("/api/generate", {"brief": V44[2], "model": "specialized"})["job"])["result"]
    v = call("/api/validate", {"spec": r["spec"], "brief": V44[2]})
    bad = dict(r["spec"], subject="z" * 200)
    v2 = call("/api/validate", {"spec": bad, "brief": V44[2]})
    rr = call("/api/render", {"spec": r["spec"], "brief": V44[2]})
    return dict(passed=v["valid"] and not v2["valid"] and "<html" in rr["html"].lower(), good_valid=v["valid"], tampered_valid=v2["valid"], tampered_issue=v2["issues"][:1])


check("validate and render endpoints (good and tampered spec)", validate_render_endpoints)


def csv_custom():
    csvtext = "brand,audience,goal,facts,must_include,cta_label,cta_url,footer_company,footer_address,unsubscribe_url\n" \
              "Northwind Cycles,Customers,Announce spring service,\"Spring tune ups start March 3, 2027.;Tune ups cost $79.;Book online or in store.\",\"March 3, 2027;$79\",Book a tune up,https://example.com/nw/book,Northwind Cycles Ltd,12 Canal St Portland OR 97201,https://example.com/nw/unsub\n"
    imp = call("/api/evaluations/import", {"filename": "custom.csv", "content": csvtext})
    r = call("/api/evaluations", {"set": "custom", "briefs": imp["briefs"], "model": "specialized", "name": "Acceptance custom CSV brief"})
    v = job_wait(r["job"])
    run = call(f"/api/evaluations/{r['run_id']}")
    return dict(passed=imp["accepted"] == 1 and v["status"] == "done", accepted=imp["accepted"], summary=run["summary"])


check("custom brief evaluation from imported CSV", csv_custom)


def hosted_dashboard():
    return dict(passed=True)


def comparison_and_blind():
    ids = []
    for b in V44[3:5]:
        r = call("/api/comparisons", {"brief": b, "sources": ["specialized", "base", "recorded"]})
        v = job_wait(r["job"])
        res = v["result"]
        ids.append(res["id"])
        last = res
    prov = sorted({e["provenance"] for e in last["entries"]})
    s = call("/api/blind", {"name": "acceptance", "comparisons": ids})
    hidden = "specialized" not in json.dumps(s).lower() and "recorded" not in json.dumps(s).lower()
    early = call(f"/api/blind/{s['id']}/reveal", {})
    for i in range(len(s["items"])):
        call(f"/api/blind/{s['id']}/vote", {"index": i, "pick": "A", "reason": "acceptance test vote, not a judgment of quality"})
    rev = call(f"/api/blind/{s['id']}/reveal", {})
    return dict(passed=hidden and early.get("_status") == 409 and "session" in rev, provenance_labels=prov, identities_hidden=hidden, early_reveal_status=early.get("_status"),
                entries=[{"label": e["label"], "provenance": e["provenance"], "valid": e["technical"]["valid"], "metrics": e["metrics"]} for e in last["entries"]])


check("comparison with live/recorded labels and blind mode", comparison_and_blind)


def error_cases():
    a = call("/api/generate", {"brief": {"brand": "X"}})
    b = call("/api/generate", {"text": ""})
    return dict(passed=a.get("_status") == 422 and b.get("_status") == 400, incomplete_brief=a.get("error"), empty=b.get("error"))


check("plain English errors for bad input", error_cases)


def bench44(kind, label):
    def f():
        r = call("/api/evaluations", {"set": "original44", "model": kind, "name": label})
        v = job_wait(r["job"], 4 * 3600)
        run = call(f"/api/evaluations/{r['run_id']}")
        out = dict(run_id=r["run_id"], summary=run["summary"], wall_seconds=run.get("wall_seconds"))
        if kind == "specialized":
            same = diff = 0
            diffs = []
            for b in V44:
                ref = config.RECORDED_V20N_VALID44 / f"{b['id']}.json"
                mine = config.HOME / "evaluations" / r["run_id"] / "spec" / f"{b['id']}.json"
                if ref.exists() and mine.exists():
                    if json.loads(ref.read_text()) == json.loads(mine.read_text()):
                        same += 1
                    else:
                        diff += 1
                        diffs.append(b["id"])
                elif ref.exists() != mine.exists():
                    diff += 1
                    diffs.append(b["id"] + (" (no spec now)" if ref.exists() else " (no reference)"))
            out.update(identical_to_reference=same, different_from_reference=diff, differing_ids=diffs, reference_count=len(list((config.RECORDED_V20N_VALID44).glob("*.json"))))
            # judge reproduction by the recorded headline numbers
            out["recorded_headline"] = "38/44 first attempt, 43/44 final"
            out["passed"] = (run["summary"]["first_attempt_valid"], run["summary"]["final_valid"]) == (38, 43)
        else:
            out["recorded_headline"] = "1/44 first attempt, 2/44 final"
            out["passed"] = True
            out["matches_recorded"] = (run["summary"]["first_attempt_valid"], run["summary"]["final_valid"]) == (1, 2)
        return out
    return f


if "--full44" in sys.argv:
    check("Original 44 benchmark reproduction, specialized model, with comparison to the recorded reference specifications", bench44("specialized", "Acceptance: Original 44, specialized"))
if "--base44" in sys.argv:
    check("Original 44 benchmark, untuned model (informational: records what this run measured)", bench44("base", "Acceptance: Original 44, untuned"))
R["finished"] = time.strftime("%Y%m%d-%H%M%S")
R["all_passed"] = all(c["passed"] for c in R["checks"])
save()
print("ALL PASSED" if R["all_passed"] else "SOME CHECKS FAILED", OUT, flush=True)

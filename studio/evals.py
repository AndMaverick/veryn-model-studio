"""Evaluation runs: Quick, Original 44 benchmark, Custom. Metrics are always computed from real records, never stored constants."""
import csv, io, json, statistics, time
from . import config, briefs, store, engine as eng


def parse_import(name, data):
    """Parse a JSON, JSONL or CSV upload into a list of briefs. Returns (briefs, problems)."""
    text = data.decode("utf-8-sig") if isinstance(data, bytes) else data
    items = []
    n = name.lower()
    try:
        if n.endswith(".jsonl"):
            items = [json.loads(l) for l in text.splitlines() if l.strip()]
        elif n.endswith(".csv"):
            for row in csv.DictReader(io.StringIO(text)):
                row = {k.strip(): v for k, v in row.items() if k}
                items.append(briefs.from_form(row))
        else:
            o = json.loads(text)
            items = o if isinstance(o, list) else (o.get("briefs") if isinstance(o, dict) and "briefs" in o else [o])
    except Exception as e:
        return [], [f"The file could not be read ({type(e).__name__}: {str(e)[:120]}). Use JSON, JSONL or CSV."]
    out, problems, seen = [], [], set()
    for i, b in enumerate(items):
        b = briefs.complete(b) if isinstance(b, dict) else b
        errs = briefs.validate_brief(b)
        if errs:
            problems.append(f"Brief {i + 1} ({b.get('id', '?') if isinstance(b, dict) else '?'}): " + "; ".join(errs))
            continue
        if b["id"] in seen:
            b = dict(b, id=b["id"] + f"-{i + 1}")
        seen.add(b["id"])
        out.append(b)
    return out, problems


def sets():
    quick = [s["brief"] for s in briefs.load_samples() if s["group"] == "Final 24 benchmark"][:6]
    return {"quick": {"title": "Quick check", "desc": "6 briefs from the Final 24 benchmark. A few minutes.", "briefs": quick},
            "original44": {"title": "Original 44 benchmark", "desc": "The 44 held out briefs used in the research. About 45 to 90 minutes.", "briefs": json.loads((config.BENCH_DIR / "valid44.json").read_text())},
            "final24": {"title": "Final 24 benchmark", "desc": "The 24 briefs in three creative tiers.", "briefs": json.loads((config.BENCH_DIR / "final24b.json").read_text())}}


def summarize(records, meta=None):
    n = len(records)
    if not n:
        return {"briefs": 0}
    reasons = {}
    for r in records:
        for i in r.get("final_issues", []):
            k = i["message"][:90]
            reasons[k] = reasons.get(k, 0) + 1
    fa = sum(1 for r in records if r["first_attempt_ok"])
    fin = sum(1 for r in records if r["final_ok"])
    fin_faith = sum(1 for r in records if r["final_faithful_ok"])
    facts_ok = sum(1 for r in records if not any("must appear" in i["message"] for i in r.get("final_issues", [])) and r["final_ok"])
    s = {"briefs": n, "first_attempt_valid": fa, "first_attempt_rate": round(fa / n, 3), "final_valid": fin, "final_rate": round(fin / n, 3),
         "final_valid_and_required_facts_all_present": fin_faith, "required_fact_adherence": round(fin_faith / n, 3),
         "required_fact_adherence_note": "Share of briefs whose final email passes every check including all required phrases and coverage.",
         "median_seconds": round(statistics.median(r["total_seconds"] for r in records), 1), "mean_attempts": round(sum(r["attempt_count"] for r in records) / n, 2),
         "attempt_histogram": {str(k): sum(1 for r in records if r["attempt_count"] == k) for k in sorted({r["attempt_count"] for r in records})},
         "failure_reasons": dict(sorted(reasons.items(), key=lambda x: -x[1])[:15])}
    if meta:
        s.update(meta)
    return s


def run(engine, name, brief_list, kind, run_id, progress, temp=0.0, seed=config.SEED, save_outputs=True):
    d = store.collection("evaluations") / run_id
    d.mkdir(parents=True, exist_ok=True)
    started = time.time()
    recs = []
    env = engine.environment()
    meta = {"id": run_id, "name": name, "model_kind": kind, "model": config.BASE_REPO, "revision": config.BASE_REVISION,
            "adapter": config.ADAPTER_PATH.name if kind == "specialized" else None, "adapter_label": config.ADAPTER_NAME if kind == "specialized" else None,
            "prompt_version": eng.PROMPT_VERSION, "condition": config.CONDITION, "max_attempts": config.MAX_ATTEMPTS, "max_tokens": config.MAX_TOKENS,
            "temperature": temp, "seed": seed, "environment": env, "label": "live run on this computer", "started": started, "status": "running"}
    store.write(d / "run.json", dict(meta, summary={"briefs": 0}))
    for i, b in enumerate(brief_list):
        progress(f"Brief {i + 1} of {len(brief_list)}: {b.get('brand', b['id'])}", done=i, total=len(brief_list))
        rec, spec, html = engine.generate_one(b, kind, temp=temp, seed=seed, progress=lambda m: progress(f"{b['id']}: {m}"))
        recs.append(rec)
        if save_outputs and spec is not None:
            store.write(d / "spec" / f"{b['id']}.json", spec)
            if html:
                (d / "html").mkdir(exist_ok=True)
                (d / "html" / f"{b['id']}.html").write_text(html)
        store.write(d / "records" / f"{b['id']}.json", rec)
        store.write(d / "run.json", dict(meta, summary=summarize(recs), status="running"))
    meta.update({"finished": time.time(), "wall_seconds": round(time.time() - started, 1), "status": "done"})
    out = dict(meta, summary=summarize(recs), briefs=[{"id": r["brief_id"], "first_ok": r["first_attempt_ok"], "final_ok": r["final_ok"], "attempts": r["attempt_count"], "seconds": r["total_seconds"], "issues": [i["message"] for i in r["final_issues"]]} for r in recs])
    store.write(d / "run.json", out)
    progress("Finished", done=len(brief_list), total=len(brief_list))
    return out


def export_csv(run):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["brief_id", "first_attempt_valid", "final_valid", "attempts", "seconds", "final_issues"])
    for b in run.get("briefs", []):
        w.writerow([b["id"], b["first_ok"], b["final_ok"], b["attempts"], b["seconds"], " | ".join(b["issues"])])
    return buf.getvalue()


def export_readable(run):
    s = run.get("summary", {})
    L = [f"Evaluation: {run.get('name')}", f"Run id: {run['id']}", f"Model: {run.get('model_kind')} ({run.get('model')} @ {str(run.get('revision'))[:8]})",
         f"Adapter: {run.get('adapter') or 'none (untuned base model)'}", f"Prompt version: {run.get('prompt_version')}; condition {run.get('condition')}; max attempts {run.get('max_attempts')}; max tokens {run.get('max_tokens')}; temperature {run.get('temperature')}; seed {run.get('seed')}",
         f"Environment: {json.dumps(run.get('environment'))}", f"Label: {run.get('label')}", "",
         f"Briefs processed: {s.get('briefs')}", f"First attempt valid: {s.get('first_attempt_valid')} ({s.get('first_attempt_rate')})",
         f"Final valid after up to {run.get('max_attempts')} attempts: {s.get('final_valid')} ({s.get('final_rate')})",
         f"Required facts all present and fully valid: {s.get('final_valid_and_required_facts_all_present')} ({s.get('required_fact_adherence')})",
         f"Mean attempts: {s.get('mean_attempts')}; median seconds per brief: {s.get('median_seconds')}", "", "Failure reasons (final):"]
    L += [f"  {v} x {k}" for k, v in (s.get("failure_reasons") or {}).items()] or ["  none"]
    L += ["", "Per brief:"] + [f"  {b['id']}: first={'ok' if b['first_ok'] else 'fail'} final={'ok' if b['final_ok'] else 'FAIL'} attempts={b['attempts']} {b['seconds']}s" for b in run.get("briefs", [])]
    return "\n".join(L)

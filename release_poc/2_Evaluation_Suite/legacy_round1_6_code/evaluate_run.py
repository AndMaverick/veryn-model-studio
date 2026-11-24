"""Score one or more generation runs. Reads records/*.json (and optional overflow.json) and prints a per-pattern table with Wilson 95% intervals.
Usage: python evaluate_run.py RUN_DIR [RUN_DIR ...] [--md out.md] [--json out.json]
Metrics (all deterministic; none of them is a visual or copywriting quality score):
  valid_first   first attempt parses and passes the schema
  faithful_first first attempt passes schema AND the deterministic fact checks (no retry feedback used)
  final_ok      passes after up to N attempts (retry feedback only quotes validator messages)
  pattern_first / pattern_final  chosen pattern equals the brief's pattern (meaningful for condition B; trivially true for A)
  no_overflow   mobile (375px) render has no horizontal overflow, from overflow.json when present
  loops         any attempt hit the token limit"""
import argparse, json, math, pathlib, collections
PATTERNS = ["notice", "announcement", "roundup", "event", "lifecycle", "promo"]


def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def load(run):
    run = pathlib.Path(run); recs = [json.load(open(f)) for f in sorted((run / "records").glob("*.json"))]
    ov = json.load(open(run / "overflow.json")) if (run / "overflow.json").exists() else None
    return recs, ov


def score(recs, ov):
    out = {}
    groups = collections.defaultdict(list)
    for r in recs: groups[r["pattern_expected"]].append(r); groups["ALL"].append(r)
    for g, L in groups.items():
        n = len(L)
        def cnt(f): return sum(1 for r in L if f(r))
        m = {"n": n,
             "valid_first": cnt(lambda r: r["first_attempt_schema_ok"]), "faithful_first": cnt(lambda r: r["first_attempt_ok"]), "final_ok": cnt(lambda r: r["final_ok"]),
             "pattern_first": cnt(lambda r: r.get("first_pattern") == r["pattern_expected"]), "pattern_final": cnt(lambda r: r["chosen_pattern"] == r["pattern_expected"]),
             "loops": cnt(lambda r: any(a.get("hit_token_limit") for a in r["attempts"])),
             "mean_seconds": round(sum(r["total_seconds"] for r in L) / n, 1), "mean_tokens": round(sum(r["total_generation_tokens"] for r in L) / n),
             "peak_mem_gb": max(r["peak_memory_gb"] for r in L), "mean_attempts": round(sum(r["attempt_count"] for r in L) / n, 2)}
        if ov is not None:
            have = [r for r in L if r["brief_id"] in ov]
            m["overflow_checked"] = len(have); m["no_overflow"] = sum(1 for r in have if not ov[r["brief_id"]].get("mobile_overflow"))
        out[g] = m
    fails = [{"id": r["brief_id"], "pattern": r["pattern_expected"], "first_issues": [i["code"] + ": " + i["message"][:140] for i in r["attempts"][0]["issues"]][:3],
              "final_ok": r["final_ok"]} for r in recs if not r["first_attempt_ok"]]
    return out, fails


def fmt(k, n):
    lo, hi = wilson(k, n); return f"{k}/{n} ({100*k/n:.0f}%, CI {100*lo:.0f}-{100*hi:.0f})" if n else "0/0"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--md"); ap.add_argument("--json")
    a = ap.parse_args(); allres = {}; md = []
    for run in a.runs:
        recs, ov = load(run); sc, fails = score(recs, ov); allres[run] = {"scores": sc, "first_attempt_failures": fails}
        md.append(f"## {run}\n\n| group | n | valid first | faithful first | final ok | pattern first | pattern final | no overflow | loops | s/brief | tokens | attempts |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
        for g in PATTERNS + ["ALL"]:
            if g not in sc: continue
            m = sc[g]; n = m["n"]
            md.append(f"| {g} | {n} | {fmt(m['valid_first'],n)} | {fmt(m['faithful_first'],n)} | {fmt(m['final_ok'],n)} | {fmt(m['pattern_first'],n)} | {fmt(m['pattern_final'],n)} | "
                      + (fmt(m['no_overflow'], m['overflow_checked']) if 'no_overflow' in m else "not measured") + f" | {m['loops']} | {m['mean_seconds']} | {m['mean_tokens']} | {m['mean_attempts']} |")
        md.append(f"\nPeak memory {sc['ALL']['peak_mem_gb']} GB. First-attempt failures: " + (", ".join(f['id'] for f in fails) or "none") + "\n")
    text = "\n".join(md); print(text)
    if a.md: pathlib.Path(a.md).write_text(text)
    if a.json: json.dump(allres, open(a.json, "w"), indent=1)

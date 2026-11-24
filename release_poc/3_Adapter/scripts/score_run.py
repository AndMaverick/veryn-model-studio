"""Score one or more generation output folders.

Usage: python score_run.py OUTDIR [OUTDIR ...]
Each OUTDIR is a folder written by generate_structured12.py (it contains records/*.json).
Prints, pooled over all folders given: valid on first attempt, valid after retries,
median seconds per attempt, mean seconds per brief (retries included), peak memory.
"""
import json, pathlib, statistics, sys

def main(dirs):
    recs = []
    for d in dirs:
        for f in sorted(pathlib.Path(d, "records").glob("*.json")):
            recs.append(json.loads(f.read_text()))
    if not recs:
        sys.exit("no records found")
    n = len(recs)
    first = sum(bool(r["first_attempt_ok"]) for r in recs)
    final = sum(bool(r["final_ok"]) for r in recs)
    att = [a["seconds"] for r in recs for a in r["attempts"]]
    per_brief = [r["total_seconds"] for r in recs]
    peak = max((r.get("peak_memory_gb") or 0) for r in recs)
    print(f"generations           : {n}")
    print(f"valid on first attempt: {first}/{n} ({100*first/n:.1f}%)")
    print(f"valid after retries   : {final}/{n} ({100*final/n:.1f}%)")
    print(f"median s per attempt  : {statistics.median(att):.1f}")
    print(f"mean s per brief      : {statistics.mean(per_brief):.1f} (retries included)")
    print(f"peak memory (GB)      : {peak:.2f}")

if __name__ == "__main__":
    main(sys.argv[1:])

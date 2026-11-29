"""Live test of prompt interpretation on the real local model. Usage: python scripts/test_interpret.py OUT_DIR [case_id ...]
Writes interpretations.json and prints, for every case, which expected items survived into the brief and which were lost."""
import json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio import engine as eng, interpret as I, briefs as B  # noqa: E402


def main():
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    only = sys.argv[2:]
    cases = json.loads((ROOT / "tests/prompts/prompts.json").read_text())
    e = eng.Engine(); ip = I.Interpreter(e)
    res = []
    for c in cases:
        if only and c["id"] not in only:
            continue
        t = time.time()
        try:
            r = ip.run(c["prompt"], allow_placeholders=False, progress=lambda m, *a: print("   ", m, flush=True))
        except Exception as ex:  # noqa
            print(c["id"], "ERROR", ex); res.append({"id": c["id"], "error": str(ex)}); continue
        flat = I._flat(r["brief"]) + " " + json.dumps(r["brief"]).lower()
        lost = [x for x in c["expect"] if x.lower() not in flat]
        print(f"\n== {c['id']}  {round(time.time()-t,1)}s  asked={r['report']['questions']}\n   lost: {lost}\n   removed: {[(x['field'], x['value'][:50]) for x in r['report']['removed']]}\n   ledger non-kept: {[(l['kind'], l['token'], l['status']) for l in r['report']['ledger'] if l['status'] != 'kept']}")
        res.append({"id": c["id"], "seconds": round(time.time() - t, 1), "lost_from_brief": lost, **r})
    (out / "interpretations.json").write_text(json.dumps(res, indent=1))
    print("\nSAVED", out / "interpretations.json")


if __name__ == "__main__":
    main()

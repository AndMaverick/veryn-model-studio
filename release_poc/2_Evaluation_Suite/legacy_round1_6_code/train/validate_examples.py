"""Validate authored examples: schema, facts, lengths, brand/fact leakage against the benchmark. Usage: python validate_examples.py ds_notice_a ds_notice_b ..."""
import importlib, json, re, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
from email_spec2 import check_schema, check_facts
bench = json.load(open(HERE.parent / "bench/bench60.json"))
bench_brands = {b["brand"].lower() for b in bench}
bench_facts = {re.sub(r"\W+", " ", f.lower()).strip() for b in bench for f in b["facts"]}


def validate(ex):
    b, s = ex["brief"], ex["spec"]
    probs = [f"schema: {e}" for e in check_schema(s, b)]
    if not probs:
        probs += [f"facts: {i['code']}: {i['message']}" for i in check_facts(s, b)]
    if not (30 <= len(s["subject"]) <= 65):
        probs.append(f"subject length {len(s['subject'])}")
    if not (40 <= len(s["preheader"]) <= 110):
        probs.append(f"preheader length {len(s['preheader'])}")
    if s["pattern"] != b["pattern"]:
        probs.append("pattern mismatch")
    if b["brand"].lower() in bench_brands:
        probs.append("brand overlaps benchmark")
    for f in b["facts"]:
        if re.sub(r"\W+", " ", f.lower()).strip() in bench_facts:
            probs.append("fact sentence duplicates a benchmark fact")
    return probs


if __name__ == "__main__":
    total = bad = 0
    for mod in sys.argv[1:]:
        m = importlib.import_module(mod)
        for name in dir(m):
            v = getattr(m, name)
            if isinstance(v, list) and v and isinstance(v[0], dict) and "spec" in v[0]:
                for e in v:
                    total += 1; p = validate(e)
                    if p:
                        bad += 1; print(e["id"], p)
    print(f"{total} examples, {bad} with problems")

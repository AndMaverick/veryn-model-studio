"""Assemble the original training set: validate, check leakage and diversity, split, and write chat-format JSONL.
Usage: python build_dataset.py [out_dir]   (default ../data/ft_v1)"""
import importlib, json, re, sys, hashlib, pathlib, collections, itertools
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
from validate_examples import validate, bench
import prompting2
MODS = ["ds_notice_a", "ds_notice_b", "ds_ann_a", "ds_ann_b", "ds_round_a", "ds_round_b", "ds_event_a", "ds_event_b", "ds_life_a", "ds_life_b", "ds_promo_a", "ds_promo_b", "ds_complex", "ds_complex2", "ds_verbatim", "ds_restyle"]
PATTERNS = ["notice", "announcement", "roundup", "event", "lifecycle", "promo"]
VAL_POS = [2, 7, 12, 22, 26, 29]
FORCE_VAL = {b['id'] for b in json.load(open(HERE.parent / 'data' / 'ft_v1' / 'valid_briefs.json'))} | {'tav3','tev3','tlv3','tnv3','tpv3','trv3'}   # keep the 24 round-1 validation briefs in validation so adapters stay comparable, plus one new verbatim example per pattern          # positions within each pattern's 24 sorted ids: 3 simple-batch examples and 1 complex example
out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "data" / "ft_v1"
out.mkdir(parents=True, exist_ok=True)

exs = []
for mod in MODS:
    m = importlib.import_module(mod)
    for name in dir(m):
        v = getattr(m, name)
        if isinstance(v, list) and v and isinstance(v[0], dict) and "spec" in v[0]:
            exs += v
ids = [e["id"] for e in exs]
assert len(ids) == len(set(ids)), "duplicate ids"
problems = {e["id"]: validate(e) for e in exs if validate(e)}
assert not problems, problems

# leakage: brand names, fact word-shingles, subject overlap with the benchmark
def toks(s): return re.findall(r"[a-z0-9$%]+", s.lower())
def shingles(s, n=5): t = toks(s); return {" ".join(t[i:i + n]) for i in range(len(t) - n + 1)}
bsh = set().union(*[shingles(f) for b in bench for f in b["facts"]])
bsub = {b["brand"].lower() for b in bench}
leaks = []
for e in exs:
    b = e["brief"]
    if b["brand"].lower() in bsub: leaks.append((e["id"], "brand"))
    ov = set().union(*[shingles(f) for f in b["facts"]]) & bsh
    if ov: leaks.append((e["id"], "5-gram overlap: " + "; ".join(sorted(ov)[:2])))
    if any(b["goal"].lower() == x["goal"].lower() for x in bench): leaks.append((e["id"], "goal duplicates benchmark"))
brands = collections.Counter(e["brief"]["brand"].lower() for e in exs)
dup_brands = [b for b, c in brands.items() if c > 1]
primaries = collections.Counter(e["spec"]["theme"]["primary"].lower() for e in exs)

# split
by_pat = collections.defaultdict(list)
for e in exs: by_pat[e["brief"]["pattern"]].append(e)
train, val = [], []
for p in PATTERNS:
    L = sorted(by_pat[p], key=lambda e: e["id"])
    assert len(L) == 42, (p, len(L))
    for i, e in enumerate(L):
        (val if e['id'] in FORCE_VAL else train).append(e)
for e in train: e["split"] = "train"
for e in val: e["split"] = "valid"

def rows(items):
    r = []
    for e in items:
        for cond in ("A", "B"):
            prompt = prompting2.build_prompt(e["brief"], cond, example=False)
            r.append({"id": e["id"], "condition": cond, "messages": [{"role": "user", "content": prompt}, {"role": "assistant", "content": json.dumps(e["spec"], ensure_ascii=False, separators=(",", ":"))}]})
    return r
def w(name, items):
    with open(out / name, "w") as f:
        for r in items: f.write(json.dumps(r, ensure_ascii=False) + "\n")
trr, var = rows(train), rows(val)
import random
random.Random(7).shuffle(trr)
w("train.jsonl", trr); w("valid.jsonl", var)
json.dump([{"id": e["id"], "split": e["split"], "brief": e["brief"], "spec": e["spec"]} for e in train + val], open(out / "examples.json", "w"), indent=1, ensure_ascii=False)

# diversity stats
def sec_types(e): return [s["type"] for s in e["spec"]["sections"]]
st = collections.Counter(t for e in exs for t in set(sec_types(e)))
hv = collections.Counter(s.get("variant") for e in exs for s in e["spec"]["sections"] if s["type"] == "hero")
th = {k: collections.Counter(e["spec"]["theme"][k] for e in exs) for k in ("page", "font", "corners", "button", "density")}
nsec = collections.Counter(len(e["spec"]["sections"]) for e in exs)
firsts = collections.Counter(tuple(sec_types(e)[:2]) for e in exs)
plens = [len(r["messages"][0]["content"]) for r in trr]; clen = [len(r["messages"][1]["content"]) for r in trr]
stats = {"examples": len(exs), "train": len(train), "valid": len(val), "rows_train": len(trr), "rows_valid": len(var),
         "per_pattern_train": {p: sum(1 for e in train if e["brief"]["pattern"] == p) for p in PATTERNS},
         "per_pattern_valid": {p: sum(1 for e in val if e["brief"]["pattern"] == p) for p in PATTERNS},
         "section_type_coverage(examples using type)": dict(st), "hero_variants": dict(hv), "theme_choices": {k: dict(v) for k, v in th.items()},
         "sections_per_email": dict(sorted(nsec.items())), "distinct_primary_colors": len(primaries), "most_common_first_two_sections": [[list(k), c] for k, c in firsts.most_common(5)],
         "duplicate_brands": dup_brands, "leaks": leaks, "prompt_chars_mean": sum(plens) // len(plens), "completion_chars_mean": sum(clen) // len(clen), "completion_chars_max": max(clen),
         "with_secondary_cta": sum(1 for e in exs if e["spec"]["cta"].get("secondary")), "with_missing_info": sum(1 for e in exs if e["brief"].get("missing_info")),
         "with_block_links": sum(1 for e in exs if e["brief"].get("block_links")),
         "bench_sha256_16": hashlib.sha256(open(HERE.parent / "bench/bench60.json", "rb").read()).hexdigest()[:16]}
json.dump(stats, open(out / "dataset_stats.json", "w"), indent=1)
print(json.dumps(stats, indent=1))

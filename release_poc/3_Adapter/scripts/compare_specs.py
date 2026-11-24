"""Compare generated specifications against reference ones.
Usage: python compare_specs.py GENERATED_SPEC_DIR REFERENCE_SPEC_DIR
Reports how many briefs produced an identical specification (greedy decoding is deterministic
on the same hardware and software versions) and lists the ones that differ."""
import json, pathlib, sys
g, r = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
same = diff = missing = 0
for f in sorted(r.glob("*.json")):
    gf = g / f.name
    if not gf.exists():
        missing += 1; print("missing", f.name); continue
    if json.loads(gf.read_text()) == json.loads(f.read_text()): same += 1
    else: diff += 1; print("differs", f.name)
print(f"identical {same}, different {diff}, missing {missing}")

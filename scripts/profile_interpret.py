#!/usr/bin/env python3
"""Where does prompt reading time go, and does the prefix cache change the answer? Real model, Apple silicon.
Usage: profile_interpret.py OUTDIR"""
import json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio import engine as eng, interpret as I  # noqa
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
VP = {p["id"]: p["prompt"] for p in json.loads((ROOT / "confidential/veryn/veryn_prompts.json").read_text())}
SP = {p["id"]: p["prompt"] for p in json.loads((ROOT / "tests/prompts/prompts.json").read_text())}
cases = {"short_p2": SP["p2_unseen_webinar"], "veryn_brief_only": VP["veryn_brief_only"], "veryn_1_long": VP["veryn_1"], "veryn_very_long": VP["veryn_very_long"]}
E_ = eng.Engine()
it = I.Interpreter(E_)
rows = []
t = time.time(); E_.use("base"); load_s = round(time.time() - t, 1)
print("load_base_seconds", load_s, flush=True)
be = E_.backend
orig = be.ensure_prefix
for mode in ("no_cache", "cache"):
    for name, text in cases.items():
        if mode == "no_cache":
            be.ensure_prefix = lambda *a, **k: None; be.base_cache = None; be.prefix = None
        else:
            be.ensure_prefix = orig
        t = time.time(); res = it.run(text, allow_placeholders=True); wall = round(time.time() - t, 1)
        i = res["info"]
        rows.append({"mode": mode, "case": name, "wall_s": wall, "model_s": i["seconds"], "prompt_tokens": i.get("prompt_tokens"), "prompt_tps": i.get("prompt_tps"), "gen_tokens": i["generation_tokens"],
                     "gen_tps": i.get("generation_tps"), "attempts": i["attempts"], "raw": i["raw_output"], "prefix_cached_tokens": len(be.prefix or [])})
        print(mode, name, {k: v for k, v in rows[-1].items() if k != "raw"}, flush=True)
same = {n: next(r for r in rows if r["mode"] == "no_cache" and r["case"] == n)["raw"] == next(r for r in rows if r["mode"] == "cache" and r["case"] == n)["raw"] for n in cases}
print("identical_output_with_cache", same)
(OUT / "profile.json").write_text(json.dumps({"rows": rows, "identical": same, "load_base_s": load_s}, indent=1))

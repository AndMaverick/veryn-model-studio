"""Spec v2 generation with a local MLX model. Never rewrites facts: failures are fed back to the model verbatim, every attempt is stored.
Usage (from scripts/):
  python generate_structured2.py --label base_A --condition A --briefs ../data/benchmark/bench60.json --out ../experiments/exp010_bench/base_A
Condition A: pattern given.  Condition B: model chooses the pattern.
Reports first-attempt status and final status per brief. Resume-safe: briefs with an existing result file are skipped."""
import argparse, json, pathlib, platform, re, sys, time, yaml
import mlx.core as mx
from huggingface_hub import snapshot_download
from mlx_lm import load, stream_generate
from mlx_lm.sample_utils import make_sampler, make_logits_processors

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from email_spec2 import check_schema, check_facts, normalize
from email_renderer2 import render2
from prompting2 import build_prompt, PROMPT_VERSION

root = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--label", required=True)
ap.add_argument("--condition", choices=["A", "B"], required=True)
ap.add_argument("--briefs", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--model-key", default="primary")
ap.add_argument("--adapter", default=None)
ap.add_argument("--max-tokens", type=int, default=2200)
ap.add_argument("--max-attempts", type=int, default=3)
ap.add_argument("--temp", type=float, default=0.0)
ap.add_argument("--seed", type=int, default=1234)
ap.add_argument("--rep-penalty", type=float, default=None)
ap.add_argument("--only", default=None)
ap.add_argument("--limit", type=int, default=None)
ap.add_argument("--no-example", action="store_true")
args = ap.parse_args()

cfg = yaml.safe_load(open(root / "config/model.yaml"))[args.model_key]
briefs = json.load(open((root / "scripts" / args.briefs).resolve() if not pathlib.Path(args.briefs).is_absolute() else args.briefs))
if args.only:
    keep = set(args.only.split(",")); briefs = [b for b in briefs if b["id"] in keep]
if args.limit:
    briefs = briefs[:args.limit]
out = (root / "scripts" / args.out).resolve() if not pathlib.Path(args.out).is_absolute() else pathlib.Path(args.out)
for d in ("raw", "spec", "html", "records"):
    (out / d).mkdir(parents=True, exist_ok=True)


def extract_json(text):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    i = t.find("{")
    if i < 0:
        return None, "no JSON object found"
    depth = 0; in_s = False; esc = False
    for j in range(i, len(t)):
        ch = t[j]
        if in_s:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': in_s = False
        elif ch == '"': in_s = True
        elif ch == "{": depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(t[i:j + 1]), None
                except Exception as e:
                    return None, f"JSON parse error: {e}"
    return None, "JSON object not closed (output was cut off or unbalanced)"


def loop_ratio(t):
    sh = [t[i:i + 30] for i in range(0, max(1, len(t) - 30), 10)]
    return round(len(set(sh)) / max(1, len(sh)), 3)


local = snapshot_download(cfg["repo"], revision=cfg.get("revision"))
t0 = time.time()
model, tok = load(local, tokenizer_config={"fix_mistral_regex": True}, adapter_path=args.adapter) if "mistral" in cfg["repo"].lower() or "ministral" in cfg["repo"].lower() else load(local, adapter_path=args.adapter)
load_s = round(time.time() - t0, 1)
print(f"[{args.label}] model={cfg['repo']} adapter={args.adapter} loaded {load_s}s, {len(briefs)} briefs, prompt {PROMPT_VERSION}", flush=True)


def gen(messages):
    prompt = tok.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
    mx.random.seed(args.seed)
    kw = {"logits_processors": make_logits_processors(repetition_penalty=args.rep_penalty)} if args.rep_penalty else {}
    try: mx.reset_peak_memory()
    except Exception: pass
    t = time.time(); text = ""; last = None
    for r in stream_generate(model, tok, prompt=prompt, max_tokens=args.max_tokens, sampler=make_sampler(temp=args.temp, top_p=1.0), **kw):
        text += r.text; last = r
    pk = getattr(mx, "get_peak_memory", None)
    return text, {"seconds": round(time.time() - t, 1), "generation_tokens": getattr(last, "generation_tokens", None),
                  "prompt_tokens": getattr(last, "prompt_tokens", None), "peak_memory_gb": round(pk() / 1e9, 2) if pk else None}


for n, b in enumerate(briefs, 1):
    rf = out / "records" / f"{b['id']}.json"
    if rf.exists():
        print(f"[{n}/{len(briefs)}] {b['id']}: already done, skipping", flush=True); continue
    msgs = [{"role": "user", "content": build_prompt(b, args.condition, example=not args.no_example)}]
    attempts = []; spec = None
    for a in range(1, args.max_attempts + 1):
        text, m = gen(msgs)
        (out / "raw" / f"{b['id']}__try{a}.txt").write_text(text, encoding="utf-8")
        cand, perr = extract_json(text)
        issues = []
        if perr:
            issues.append({"code": "json", "message": perr})
        else:
            cand_n, repairs = normalize(cand)
            for e in check_schema(cand_n, b):
                issues.append({"code": "schema", "message": e})
            if not issues:
                issues += check_facts(cand_n, b)
            spec = cand_n
            m['pattern'] = cand_n.get('pattern') if isinstance(cand_n, dict) else None
        m.update({"attempt": a, "issues": issues, "ok": not issues, "hit_token_limit": (m["generation_tokens"] or 0) >= args.max_tokens, "distinct_ratio": loop_ratio(text)})
        attempts.append(m)
        if not issues:
            break
        msgs = msgs + [{"role": "assistant", "content": text},
                       {"role": "user", "content": "Fix these problems and return the complete corrected JSON object only. Keep every required detail and do not remove facts to avoid a problem: " + " | ".join(i["message"] for i in issues)}]
    final_ok = attempts[-1]["ok"]
    rec = {"brief_id": b["id"], "pattern_expected": b["pattern"], "condition": args.condition, "label": args.label, "model": cfg["repo"], "adapter": args.adapter,
           "prompt_version": PROMPT_VERSION, "attempts": attempts, "first_attempt_ok": attempts[0]["ok"],
           "first_attempt_schema_ok": not any(i["code"] in ("json", "schema") for i in attempts[0]["issues"]),
           "final_ok": final_ok, "attempt_count": len(attempts), "chosen_pattern": (spec or {}).get("pattern"), "first_pattern": attempts[0].get("pattern"),
           "total_seconds": round(sum(x["seconds"] for x in attempts), 1), "total_generation_tokens": sum(x["generation_tokens"] or 0 for x in attempts),
           "peak_memory_gb": max((x["peak_memory_gb"] or 0) for x in attempts), "rendered": False, "final_issues": attempts[-1]["issues"]}
    if spec is not None and not any(i["code"] in ("json", "schema") for i in attempts[-1]["issues"]):
        (out / "spec" / f"{b['id']}.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
        try:
            h, notes = render2(spec, b)
            (out / "html" / f"{b['id']}.html").write_text(h, encoding="utf-8"); rec["rendered"] = True; rec["render_notes"] = notes
        except Exception as e:
            rec["render_error"] = repr(e)
    rf.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(f"[{n}/{len(briefs)}] {b['id']}: first_ok={rec['first_attempt_ok']} final_ok={final_ok} attempts={len(attempts)} pattern={rec['chosen_pattern']} tok={rec['total_generation_tokens']} {rec['total_seconds']}s", flush=True)
meta = {"label": args.label, "condition": args.condition, "model": cfg["repo"], "revision": cfg.get("revision"), "adapter": args.adapter, "load_seconds": load_s,
        "mlx": mx.__version__, "machine": platform.platform(), "temp": args.temp, "seed": args.seed, "max_tokens": args.max_tokens, "max_attempts": args.max_attempts,
        "rep_penalty": args.rep_penalty, "prompt_version": PROMPT_VERSION, "briefs": [b["id"] for b in briefs]}
(out / "generation_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
print("Saved", out)

"""Spec v6 (creative) generation; L14 and later. Rendering is optional (skipped when Pillow is missing). Spec v3 generation (Phase A reliability build) with a local MLX model. Differences from generate_structured2: validators/renderer v3 (mono font, optional event time + location, logged theme defaults),
targeted retry feedback that quotes the source fact for missing required text, one-field repair for text-over-limit failures (the model rewrites only that field; limits and facts are still checked), and shorter retry context.
Original docstring: Spec v2 generation with a local MLX model. Never rewrites facts: failures are fed back to the model verbatim, every attempt is stored.
Usage (from scripts/):
  python generate_structured2.py --label base_A --condition A --briefs ../data/benchmark/bench60.json --out ../experiments/exp010_bench/base_A
Condition A: pattern given.  Condition B: model chooses the pattern.
Reports first-attempt status and final status per brief. Resume-safe: briefs with an existing result file are skipped."""
import argparse, json, pathlib, platform, re, sys, time, yaml
import mlx.core as mx
from huggingface_hub import snapshot_download
from mlx_lm import load, stream_generate
from mlx_lm.sample_utils import make_sampler, make_logits_processors
from mlx_lm.models.cache import make_prompt_cache

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from email_spec10 import coverage_issues, check_schema, check_facts, normalize, extract_json, length_only, repair_feedback, get_path, LEN_RE, LIM
try:
    from email_renderer11 import render11
except Exception as _e:
    render11 = None; print('renderer6 unavailable (render later elsewhere):', _e, flush=True)
import copy
import prompting10
build_prompt, PROMPT_VERSION = prompting10.build_prompt, prompting10.PROMPT_VERSION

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
ap.add_argument("--no-cache", action="store_true")
ap.add_argument("--no-example", action="store_true")
ap.add_argument("--no-field-repair", action="store_true")
ap.add_argument("--no-targeted-feedback", action="store_true")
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


def _tidy_line(t):
    t = re.sub(r"^[\"'`\s]+|[\"'`\s]+$", "", t.strip().split("\n")[0])
    return re.sub(r"\s+", " ", t)


def loop_ratio(t):
    sh = [t[i:i + 30] for i in range(0, max(1, len(t) - 30), 10)]
    return round(len(set(sh)) / max(1, len(sh)), 3)


local = snapshot_download(cfg["repo"], revision=cfg.get("revision"))
t0 = time.time()
model, tok = load(local, tokenizer_config={"fix_mistral_regex": True}, adapter_path=args.adapter) if "mistral" in cfg["repo"].lower() or "ministral" in cfg["repo"].lower() else load(local, adapter_path=args.adapter)
load_s = round(time.time() - t0, 1)
print(f"[{args.label}] model={cfg['repo']} adapter={args.adapter} loaded {load_s}s, {len(briefs)} briefs, prompt {PROMPT_VERSION}", flush=True)


import re as _re
MISS_RE = _re.compile(r"these required items must appear exactly as written: (.*?)(?: \| |$)")
def _leaves(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield from _leaves(v, f"{path}.{k}" if path else k)
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from _leaves(v, f"{path}[{i}]")
    elif isinstance(o, str): yield path, o
def _words(t): return set(_re.findall(r"[a-z0-9]{3,}", t.lower()))
def missing_only(issues):
    return bool(issues) and all(i["message"].startswith("these required items must appear exactly as written") for i in issues)
def missing_items(issues):
    out = []
    for i in issues:
        out += [x.strip() for x in i["message"].split("as written: ",1)[1].split(" | ")[0].split("; ") if x.strip()]
    return out
def pick_field(spec, brief, phrase):
    facts = [f for f in brief.get("facts", []) if phrase.lower() in f.lower()] or brief.get("facts", [])
    fw = _words(" ".join(facts))
    best = None
    for path, text in _leaves(spec.get("sections", [])):
        key = path.split(".")[-1].split("[")[0]
        if key not in ("body", "text", "sub", "note", "desc", "detail", "title", "label", "headline", "heading", "items") and not _re.search(r"items\[\d+\]$", path): continue
        if key in ("button", "eyebrow"): continue
        sc = len(_words(text) & fw)
        if sc >= 2 and (best is None or sc > best[0]): best = (sc, "sections" + ("" if path.startswith("[") else ".") + path, text)
    return best


def _encode(prompt):
    ads = tok.bos_token is None or not prompt.startswith(tok.bos_token)
    return tok.encode(prompt, add_special_tokens=ads)


def _common_prefix():
    """Longest token prefix shared by the first prompts of all briefs (the fixed instructions); cached once."""
    toks = [_encode(tok.apply_chat_template([{"role": "user", "content": build_prompt(b, args.condition)}], add_generation_prompt=True, tokenize=False)) for b in briefs]
    P = toks[0]
    for t in toks[1:]:
        k = 0
        while k < min(len(P), len(t)) and P[k] == t[k]: k += 1
        P = P[:k]
    return P[:-1] if len(P) > 1 else P


PREFIX, BASE_CACHE, PREFIX_S = None, None, 0.0
if not args.no_cache and len(briefs) > 1:
    PREFIX = _common_prefix()
    t0 = time.time(); BASE_CACHE = make_prompt_cache(model)
    for i in range(0, len(PREFIX), 512):
        model(mx.array(PREFIX[i:i + 512])[None], cache=BASE_CACHE)
    mx.eval([c.state for c in BASE_CACHE]); PREFIX_S = round(time.time() - t0, 1)
    print(f"prefix cache: {len(PREFIX)} tokens prefilled once in {PREFIX_S}s", flush=True)


def gen(messages):
    prompt = tok.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
    mx.random.seed(args.seed)
    kw = {"logits_processors": make_logits_processors(repetition_penalty=args.rep_penalty)} if args.rep_penalty else {}
    try: mx.reset_peak_memory()
    except Exception: pass
    ids = _encode(prompt); cached = 0; pc = None
    if BASE_CACHE is not None and ids[:len(PREFIX)] == PREFIX:
        pc = copy.deepcopy(BASE_CACHE); cached = len(PREFIX); ids = ids[len(PREFIX):]
    t = time.time(); text = ""; last = None
    ckw = {"prompt_cache": pc} if pc is not None else {}
    for r in stream_generate(model, tok, prompt=mx.array(ids), max_tokens=args.max_tokens, sampler=make_sampler(temp=args.temp, top_p=1.0), **ckw, **kw):
        text += r.text; last = r
    pk = getattr(mx, "get_peak_memory", None)
    return text, {"seconds": round(time.time() - t, 1), "generation_tokens": getattr(last, "generation_tokens", None),
                  "prompt_tokens": (getattr(last, "prompt_tokens", None) or 0) + cached, "cached_prompt_tokens": cached,
                  "prompt_tps": round(getattr(last, "prompt_tps", 0) or 0, 1), "generation_tps": round(getattr(last, "generation_tps", 0) or 0, 1),
                  "peak_memory_gb": round(pk() / 1e9, 2) if pk else None}


# Crash guards: malformed model output (common from an untuned model) must count as an invalid attempt, never stop a run.
_cs_raw, _cf_raw, _nm_raw = check_schema, check_facts, normalize


def check_schema(spec, brief):
    try:
        return _cs_raw(spec, brief)
    except Exception as e:  # noqa
        return [f"validator could not read the output ({type(e).__name__})"]


def check_facts(spec, brief):
    try:
        return _cf_raw(spec, brief)
    except Exception as e:  # noqa
        return [{"code": "facts", "message": f"validator could not read the output ({type(e).__name__})"}]


def normalize(spec, brief):
    try:
        return _nm_raw(spec, brief)
    except Exception:  # noqa
        return spec, []


for n, b in enumerate(briefs, 1):
    rf = out / "records" / f"{b['id']}.json"
    if rf.exists():
        print(f"[{n}/{len(briefs)}] {b['id']}: already done, skipping", flush=True); continue
    msgs = [{"role": "user", "content": build_prompt(b, args.condition)}]
    attempts = []; spec = None
    for a in range(1, args.max_attempts + 1):
        text, m = gen(msgs)
        (out / "raw" / f"{b['id']}__try{a}.txt").write_text(text, encoding="utf-8")
        cand, perr = extract_json(text)
        issues = []
        if perr:
            issues.append({"code": "json", "message": perr})
        else:
            cand_n, repairs = normalize(cand, b)
            for e in check_schema(cand_n, b):
                issues.append({"code": "schema", "message": e})
            if not issues:
                issues += check_facts(cand_n, b)
            spec = cand_n
            m['pattern'] = cand_n.get('pattern') if isinstance(cand_n, dict) else None
        m["strict_ok"] = not issues  # validity before any field repair; this is what first_attempt_ok reports
        if issues and not perr and not args.no_field_repair and length_only(issues) and isinstance(cand_n, dict):
            frs = []
            for i in issues:
                g = LEN_RE.match(i["message"]); r = get_path(cand_n, g["path"])
                if not r: continue
                before = r[0][r[1]]; lim = int(g["m"])
                req = [x for x in b.get("must_include", []) if x.lower() in str(before).lower()]
                fmsgs = [{"role": "user", "content": f"Rewrite this email text in at most {lim} characters. Keep the same meaning and keep these exact items unchanged: {'; '.join(req) if req else '(none)'}. Do not add new facts. Return only the rewritten text, no quotes.\n\nText: {before}"}]
                ftext, fm = gen(fmsgs); after = _tidy_line(ftext)
                r[0][r[1]] = after; frs.append({"path": g["path"], "limit": lim, "before": before, "after": after, "seconds": fm["seconds"], "generation_tokens": fm["generation_tokens"]})
            iss2 = [{"code": "schema", "message": e} for e in check_schema(cand_n, b)]
            if not iss2: iss2 += check_facts(cand_n, b)
            m["field_repairs"] = frs; m["issues_before_field_repair"] = issues
            issues = iss2; spec = cand_n

        if issues and not perr and not args.no_field_repair and missing_only(issues) and isinstance(cand_n, dict):
            mrs = []
            for phrase in missing_items(issues):
                pf = pick_field(cand_n, b, phrase)
                if not pf: continue
                path = pf[1]; r = get_path(cand_n, path)
                if not r: continue
                before = r[0][r[1]]; key = path.split(".")[-1].split("[")[0]; lim = LIM.get(key, 400)
                fmsgs = [{"role": "user", "content": f"Rewrite this email text so it contains the exact words \"{phrase}\" (copy them exactly, same spelling and case). Keep the same meaning, use at most {lim} characters, and do not add new facts. Return only the rewritten text, no quotes.\n\nText: {before}"}]
                ftext, fm = gen(fmsgs); after = _tidy_line(ftext)
                if phrase.lower() in after.lower() and len(after) <= lim:
                    r[0][r[1]] = after; mrs.append({"path": path, "phrase": phrase, "before": before, "after": after})
            iss2 = [{"code": "schema", "message": e} for e in check_schema(cand_n, b)]
            if not iss2: iss2 += check_facts(cand_n, b)
            m["required_repairs"] = mrs; m["issues_before_required_repair"] = issues
            issues = iss2; spec = cand_n
        core_issues = list(issues); cov = []
        if not core_issues and isinstance(cand_n, dict): cov = coverage_issues(cand_n, b)
        m["core_ok"] = not core_issues; m["cov_issues"] = cov
        m["spec_snapshot"] = copy.deepcopy(cand_n) if (not core_issues and isinstance(cand_n, dict)) else None
        issues = core_issues + cov
        m.update({"attempt": a, "issues": issues, "ok": not issues, "hit_token_limit": (m["generation_tokens"] or 0) >= args.max_tokens, "distinct_ratio": loop_ratio(text)})
        attempts.append(m)
        if not issues:
            break
        fb = [i["message"] for i in issues] if (args.no_targeted_feedback or perr) else repair_feedback(issues, b, cand_n if isinstance(cand_n, dict) else None)
        msgs = [msgs[0], {"role": "assistant", "content": text},
                {"role": "user", "content": "Fix these problems and return the complete corrected JSON object only. Keep every required detail and do not remove facts to avoid a problem: " + " | ".join(fb)}]
    clean = [x for x in attempts if x["ok"]]; core = [x for x in attempts if x["core_ok"]]
    chosen = clean[-1] if clean else (core[-1] if core else attempts[-1])
    if chosen["core_ok"]: spec = chosen["spec_snapshot"]
    final_ok = chosen["core_ok"]; final_faithful = chosen["ok"]
    rec = {"brief_id": b["id"], "pattern_expected": b["pattern"], "condition": args.condition, "label": args.label, "model": cfg["repo"], "adapter": args.adapter,
           "prompt_version": PROMPT_VERSION, "attempts": attempts, "first_attempt_ok": attempts[0]["strict_ok"], "first_attempt_ok_with_field_repair": attempts[0]["ok"],
           "first_attempt_schema_ok": not any(i["code"] in ("json", "schema") for i in attempts[0]["issues"]),
           "final_ok": final_ok, "final_faithful_ok": final_faithful, "first_attempt_faithful_ok": attempts[0]["ok"], "attempt_count": len(attempts), "chosen_pattern": (spec or {}).get("pattern"), "first_pattern": attempts[0].get("pattern"),
           "total_seconds": round(sum(x["seconds"] for x in attempts), 1), "total_generation_tokens": sum(x["generation_tokens"] or 0 for x in attempts),
           "peak_memory_gb": max((x["peak_memory_gb"] or 0) for x in attempts), "rendered": False, "final_issues": chosen["issues"]}
    if spec is not None and final_ok:
        (out / "spec" / f"{b['id']}.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
        if render11 is not None:
            try:
                h, notes, _a = render11(spec, b, asset_dir=None, asset_base="assets/", inline=True)
                (out / "html" / f"{b['id']}.html").write_text(h, encoding="utf-8"); rec["rendered"] = True; rec["render_notes"] = notes
            except Exception as e:
                rec["render_error"] = repr(e)
    rf.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(f"[{n}/{len(briefs)}] {b['id']}: first_ok={rec['first_attempt_ok']} final_ok={final_ok} attempts={len(attempts)} pattern={rec['chosen_pattern']} tok={rec['total_generation_tokens']} {rec['total_seconds']}s", flush=True)
meta = {"label": args.label, "condition": args.condition, "model": cfg["repo"], "revision": cfg.get("revision"), "adapter": args.adapter, "load_seconds": load_s,
        "mlx": mx.__version__, "machine": platform.platform(), "temp": args.temp, "seed": args.seed, "max_tokens": args.max_tokens, "max_attempts": args.max_attempts,
        "rep_penalty": args.rep_penalty, "prompt_version": PROMPT_VERSION, "generator": "v10_cached", "prefix_cache_tokens": len(PREFIX) if PREFIX else 0, "prefix_cache_seconds": PREFIX_S, "field_repair": not args.no_field_repair, "targeted_feedback": not args.no_targeted_feedback, "briefs": [b["id"] for b in briefs]}
(out / "generation_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
print("Saved", out)

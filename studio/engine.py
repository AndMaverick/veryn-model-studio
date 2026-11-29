"""Inference engine. Wraps the verified release pipeline (prompts, validators, normalizers, retry loop, renderer).

The generation loop in generate_one() is a line for line port of release_poc/3_Adapter/scripts/generate_structured12.py
(the script that produced every reported result). The only differences are that the model stays loaded between briefs,
progress is reported through a callback, and attempts are returned instead of written to disk. tests/ and the
44 brief reproduction check that the outputs stay identical to the recorded reference run.

All MLX work must stay on one thread (MLX streams are per thread), so the job worker owns the engine.
"""
import copy, json, pathlib, platform, re, sys, time
from . import config

sys.path.insert(0, str(config.RELEASE_SCRIPTS))
from email_spec10 import coverage_issues, check_schema as _cs_raw, check_facts as _cf_raw, normalize as _nm_raw, extract_json, length_only, repair_feedback, get_path, LEN_RE, LIM  # noqa: E402
import prompting10  # noqa: E402
try:
    from email_renderer11 import render11  # noqa: E402
except Exception as _e:  # Pillow or numpy missing
    render11 = None
    RENDER_ERROR = repr(_e)
else:
    RENDER_ERROR = None

build_prompt, PROMPT_VERSION = prompting10.build_prompt, prompting10.PROMPT_VERSION


# Crash guards identical to the release script: malformed model output is an invalid attempt, never a crash.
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


def validate_spec(spec, brief):
    """Return a list of {code, message}; empty means the specification passes every check."""
    if not isinstance(spec, dict):
        return [{"code": "schema", "message": "the specification must be a JSON object"}]
    issues = [{"code": "schema", "message": e} for e in check_schema(spec, brief)]
    if not issues:
        issues += check_facts(spec, brief)
    if not issues:
        issues += coverage_issues(spec, brief)
    return issues


def render_spec(spec, brief):
    if render11 is None:
        raise RuntimeError("The renderer needs Pillow and numpy (" + (RENDER_ERROR or "missing") + ").")
    html, notes, _assets = render11(spec, brief, asset_dir=None, asset_base="assets/", inline=True)
    return html, notes


def render_package(spec, brief):
    """The same email with its images as separate PNG files (assets/<name>.png) instead of embedded data. Returns (html, {filename: bytes}).
    The embedded form used for previews can be several megabytes and many email clients do not show it; this form is for sending."""
    if render11 is None:
        raise RuntimeError("The renderer needs Pillow and numpy (" + (RENDER_ERROR or "missing") + ").")
    html, _notes, assets = render11(spec, brief, asset_dir=None, asset_base="assets/", inline=False)
    return html, assets


# ---- generation helpers (copied from the release script) ----
def _tidy_line(t):
    t = re.sub(r"^[\"'`\s]+|[\"'`\s]+$", "", t.strip().split("\n")[0])
    return re.sub(r"\s+", " ", t)


def loop_ratio(t):
    sh = [t[i:i + 30] for i in range(0, max(1, len(t) - 30), 10)]
    return round(len(set(sh)) / max(1, len(sh)), 3)


MISS_RE = re.compile(r"these required items must appear exactly as written: (.*?)(?: \| |$)")


def _leaves(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from _leaves(v, f"{path}.{k}" if path else k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from _leaves(v, f"{path}[{i}]")
    elif isinstance(o, str):
        yield path, o


def _words(t):
    return set(re.findall(r"[a-z0-9]{3,}", t.lower()))


def missing_only(issues):
    return bool(issues) and all(i["message"].startswith("these required items must appear exactly as written") for i in issues)


def missing_items(issues):
    out = []
    for i in issues:
        out += [x.strip() for x in i["message"].split("as written: ", 1)[1].split(" | ")[0].split("; ") if x.strip()]
    return out


def pick_field(spec, brief, phrase):
    facts = [f for f in brief.get("facts", []) if phrase.lower() in f.lower()] or brief.get("facts", [])
    fw = _words(" ".join(facts))
    best = None
    for path, text in _leaves(spec.get("sections", [])):
        key = path.split(".")[-1].split("[")[0]
        if key not in ("body", "text", "sub", "note", "desc", "detail", "title", "label", "headline", "heading", "items") and not re.search(r"items\[\d+\]$", path):
            continue
        if key in ("button", "eyebrow"):
            continue
        sc = len(_words(text) & fw)
        if sc >= 2 and (best is None or sc > best[0]):
            best = (sc, "sections" + ("" if path.startswith("[") else ".") + path, text)
    return best


# ---- backend ----
class MLXBackend:
    """Loads Ministral (pinned revision) with or without the adapter and generates with a cached shared prefix."""

    def __init__(self):
        self.kind = None
        self.model = self.tok = None
        self.prefix = None
        self.base_cache = None
        self.prefix_seconds = 0.0
        self.load_seconds = 0.0
        self.local_path = None

    @staticmethod
    def available():
        try:
            import mlx.core  # noqa: F401
            import mlx_lm  # noqa: F401
            return True, None
        except Exception as e:  # noqa
            return False, repr(e)

    def load(self, kind, prefix_prompts=None):
        if self.kind == kind and self.model is not None:
            return
        import gc
        import mlx.core as mx
        from huggingface_hub import snapshot_download
        from mlx_lm import load
        self.model = self.tok = self.base_cache = None
        self._prefix_key = None
        gc.collect()
        try:
            mx.clear_cache()
        except Exception:  # noqa
            pass
        t0 = time.time()
        self.local_path = snapshot_download(config.BASE_REPO, revision=config.BASE_REVISION)
        adapter = str(config.ADAPTER_PATH) if kind == "specialized" else None
        self.model, self.tok = load(self.local_path, tokenizer_config={"fix_mistral_regex": True}, adapter_path=adapter)
        self.load_seconds = round(time.time() - t0, 1)
        self.kind = kind
        self._build_prefix(prefix_prompts)

    def _encode(self, prompt):
        tok = self.tok
        ads = tok.bos_token is None or not prompt.startswith(tok.bos_token)
        return tok.encode(prompt, add_special_tokens=ads)

    def _build_prefix(self, briefs):
        import mlx.core as mx
        from mlx_lm.models.cache import make_prompt_cache
        self.prefix, self.base_cache, self.prefix_seconds = None, None, 0.0
        if not briefs or len(briefs) < 2:
            return
        toks = [self._encode(self.tok.apply_chat_template([{"role": "user", "content": build_prompt(b, config.CONDITION)}], add_generation_prompt=True, tokenize=False)) for b in briefs]
        P = toks[0]
        for t in toks[1:]:
            k = 0
            while k < min(len(P), len(t)) and P[k] == t[k]:
                k += 1
            P = P[:k]
        P = P[:-1] if len(P) > 1 else P
        t0 = time.time()
        cache = make_prompt_cache(self.model)
        for i in range(0, len(P), 512):
            self.model(mx.array(P[i:i + 512])[None], cache=cache)
        mx.eval([c.state for c in cache])
        self.prefix, self.base_cache, self.prefix_seconds = P, cache, round(time.time() - t0, 1)

    def ensure_prefix(self, key, contents):
        """Cache the model state for the shared opening of a family of prompts (the fixed instructions and example of the prompt reader).
        The cache is used only when a prompt starts with exactly those tokens, so output is unchanged; it only skips re-reading them."""
        if getattr(self, "_prefix_key", None) == key and self.base_cache is not None:
            return
        import mlx.core as mx
        from mlx_lm.models.cache import make_prompt_cache
        toks = [self._encode(self.tok.apply_chat_template([{"role": "user", "content": c}], add_generation_prompt=True, tokenize=False)) for c in contents]
        P = toks[0]
        for t in toks[1:]:
            k = 0
            while k < min(len(P), len(t)) and P[k] == t[k]:
                k += 1
            P = P[:k]
        P = P[:-1] if len(P) > 1 else P
        t0 = time.time()
        cache = make_prompt_cache(self.model)
        for i in range(0, len(P), 512):
            self.model(mx.array(P[i:i + 512])[None], cache=cache)
        mx.eval([c.state for c in cache])
        self.prefix, self.base_cache, self.prefix_seconds, self._prefix_key = P, cache, round(time.time() - t0, 1), key

    def gen(self, messages, temp=0.0, seed=config.SEED, max_tokens=config.MAX_TOKENS):
        import mlx.core as mx
        from mlx_lm import stream_generate
        from mlx_lm.sample_utils import make_sampler
        prompt = self.tok.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        mx.random.seed(seed)
        try:
            mx.reset_peak_memory()
        except Exception:  # noqa
            pass
        ids = self._encode(prompt)
        cached = 0
        pc = None
        if self.base_cache is not None and ids[:len(self.prefix)] == self.prefix:
            pc = copy.deepcopy(self.base_cache)
            cached = len(self.prefix)
            ids = ids[len(self.prefix):]
        t = time.time()
        text = ""
        last = None
        ckw = {"prompt_cache": pc} if pc is not None else {}
        for r in stream_generate(self.model, self.tok, prompt=mx.array(ids), max_tokens=max_tokens, sampler=make_sampler(temp=temp, top_p=1.0), **ckw):
            text += r.text
            last = r
        pk = getattr(mx, "get_peak_memory", None)
        return text, {"seconds": round(time.time() - t, 1), "generation_tokens": getattr(last, "generation_tokens", None),
                      "prompt_tokens": (getattr(last, "prompt_tokens", None) or 0) + cached, "cached_prompt_tokens": cached,
                      "prompt_tps": round(getattr(last, "prompt_tps", 0) or 0, 1), "generation_tps": round(getattr(last, "generation_tps", 0) or 0, 1),
                      "peak_memory_gb": round(pk() / 1e9, 2) if pk else None}


class Engine:
    def __init__(self, backend=None):
        self.backend = backend or MLXBackend()
        self.prefix_briefs = None

    def set_prefix_briefs(self, briefs):
        self.prefix_briefs = briefs

    def ready_info(self):
        ok, err = MLXBackend.available() if isinstance(self.backend, MLXBackend) else (True, None)
        return {"inference_available": ok, "reason": err, "loaded": getattr(self.backend, "kind", None)}

    def use(self, kind):
        self.backend.load(kind, self.prefix_briefs)

    def generate_one(self, brief, kind="specialized", temp=0.0, seed=config.SEED, max_attempts=config.MAX_ATTEMPTS,
                     max_tokens=config.MAX_TOKENS, progress=None, field_repair=True, targeted_feedback=True):
        """Generate, validate and render one email. Returns (record, spec_or_None, html_or_None)."""
        P = progress or (lambda *_: None)
        _wall0 = time.time()
        self.use(kind)
        gen = lambda msgs: self.backend.gen(msgs, temp=temp, seed=seed, max_tokens=max_tokens)  # noqa: E731
        b = brief
        msgs = [{"role": "user", "content": build_prompt(b, config.CONDITION)}]
        attempts = []
        spec = None
        for a in range(1, max_attempts + 1):
            P(f"Attempt {a} of {max_attempts}: the model is writing the design specification")
            text, m = gen(msgs)
            cand, perr = extract_json(text)
            issues = []
            cand_n = None
            if perr:
                issues.append({"code": "json", "message": perr})
            else:
                P(f"Attempt {a}: checking the specification against the brief")
                cand_n, _repairs = normalize(cand, b)
                for e in check_schema(cand_n, b):
                    issues.append({"code": "schema", "message": e})
                if not issues:
                    issues += check_facts(cand_n, b)
                spec = cand_n
                m["pattern"] = cand_n.get("pattern") if isinstance(cand_n, dict) else None
                m["normalizations"] = _repairs
            m["strict_ok"] = not issues
            if issues and not perr and field_repair and length_only(issues) and isinstance(cand_n, dict):
                frs = []
                for i in issues:
                    g = LEN_RE.match(i["message"])
                    r = get_path(cand_n, g["path"])
                    if not r:
                        continue
                    before = r[0][r[1]]
                    lim = int(g["m"])
                    req = [x for x in b.get("must_include", []) if x.lower() in str(before).lower()]
                    fmsgs = [{"role": "user", "content": f"Rewrite this email text in at most {lim} characters. Keep the same meaning and keep these exact items unchanged: {'; '.join(req) if req else '(none)'}. Do not add new facts. Return only the rewritten text, no quotes.\n\nText: {before}"}]
                    ftext, fm = gen(fmsgs)
                    after = _tidy_line(ftext)
                    r[0][r[1]] = after
                    frs.append({"path": g["path"], "limit": lim, "before": before, "after": after, "seconds": fm["seconds"], "generation_tokens": fm["generation_tokens"]})
                iss2 = [{"code": "schema", "message": e} for e in check_schema(cand_n, b)]
                if not iss2:
                    iss2 += check_facts(cand_n, b)
                m["field_repairs"] = frs
                m["issues_before_field_repair"] = issues
                issues = iss2
                spec = cand_n
            if issues and not perr and field_repair and missing_only(issues) and isinstance(cand_n, dict):
                mrs = []
                for phrase in missing_items(issues):
                    pf = pick_field(cand_n, b, phrase)
                    if not pf:
                        continue
                    path = pf[1]
                    r = get_path(cand_n, path)
                    if not r:
                        continue
                    before = r[0][r[1]]
                    key = path.split(".")[-1].split("[")[0]
                    lim = LIM.get(key, 400)
                    fmsgs = [{"role": "user", "content": f"Rewrite this email text so it contains the exact words \"{phrase}\" (copy them exactly, same spelling and case). Keep the same meaning, use at most {lim} characters, and do not add new facts. Return only the rewritten text, no quotes.\n\nText: {before}"}]
                    ftext, fm = gen(fmsgs)
                    after = _tidy_line(ftext)
                    if phrase.lower() in after.lower() and len(after) <= lim:
                        r[0][r[1]] = after
                        mrs.append({"path": path, "phrase": phrase, "before": before, "after": after})
                iss2 = [{"code": "schema", "message": e} for e in check_schema(cand_n, b)]
                if not iss2:
                    iss2 += check_facts(cand_n, b)
                m["required_repairs"] = mrs
                m["issues_before_required_repair"] = issues
                issues = iss2
                spec = cand_n
            core_issues = list(issues)
            cov = []
            if not core_issues and isinstance(cand_n, dict):
                cov = coverage_issues(cand_n, b)
            m["core_ok"] = not core_issues
            m["cov_issues"] = cov
            m["spec_snapshot"] = copy.deepcopy(cand_n) if (not core_issues and isinstance(cand_n, dict)) else None
            issues = core_issues + cov
            m.update({"attempt": a, "issues": issues, "ok": not issues, "hit_token_limit": (m["generation_tokens"] or 0) >= max_tokens, "distinct_ratio": loop_ratio(text), "raw": text})
            attempts.append(m)
            if not issues:
                break
            P(f"Attempt {a} found {len(issues)} problem(s); asking the model to fix them")
            fb = [i["message"] for i in issues] if (not targeted_feedback or perr) else repair_feedback(issues, b, cand_n if isinstance(cand_n, dict) else None)
            msgs = [msgs[0], {"role": "assistant", "content": text},
                    {"role": "user", "content": "Fix these problems and return the complete corrected JSON object only. Keep every required detail and do not remove facts to avoid a problem: " + " | ".join(fb)}]
        clean = [x for x in attempts if x["ok"]]
        core = [x for x in attempts if x["core_ok"]]
        chosen = clean[-1] if clean else (core[-1] if core else attempts[-1])
        if chosen["core_ok"]:
            spec = chosen["spec_snapshot"]
        final_ok = chosen["core_ok"]
        final_faithful = chosen["ok"]
        rec = {"brief_id": b.get("id"), "pattern_expected": b.get("pattern"), "condition": config.CONDITION, "model_kind": kind,
               "model": config.BASE_REPO, "revision": config.BASE_REVISION, "adapter": config.ADAPTER_PATH.name if kind == "specialized" else None,
               "prompt_version": PROMPT_VERSION, "attempts": [{k: v for k, v in x.items() if k not in ("spec_snapshot",)} for x in attempts],
               "first_attempt_ok": attempts[0]["strict_ok"], "first_attempt_ok_with_field_repair": attempts[0]["ok"],
               "first_attempt_schema_ok": not any(i["code"] in ("json", "schema") for i in attempts[0]["issues"]),
               "final_ok": final_ok, "final_faithful_ok": final_faithful, "first_attempt_faithful_ok": attempts[0]["ok"], "attempt_count": len(attempts),
               "chosen_pattern": (spec or {}).get("pattern") if isinstance(spec, dict) else None, "first_pattern": attempts[0].get("pattern"),
               "total_seconds": round(sum(x["seconds"] for x in attempts), 1), "total_generation_tokens": sum(x["generation_tokens"] or 0 for x in attempts),
               "peak_memory_gb": max((x["peak_memory_gb"] or 0) for x in attempts), "rendered": False, "final_issues": chosen["issues"],
               "temperature": temp, "seed": seed}
        html = None
        if spec is not None and final_ok:
            P("Rendering the email")
            _r0 = time.time()
            try:
                html, notes = render_spec(spec, b)
                rec["render_seconds"] = round(time.time() - _r0, 2)
                rec["rendered"] = True
                rec["render_notes"] = notes
            except Exception as e:  # noqa
                rec["render_error"] = repr(e)
        else:
            spec = spec if (spec is not None and final_ok) else None
        rec["wall_seconds"] = round(time.time() - _wall0, 2)
        return rec, spec, html

    def environment(self):
        info = {"machine": platform.platform(), "python": platform.python_version(), "prompt_version": PROMPT_VERSION}
        try:
            import mlx.core as mx
            import mlx_lm
            info["mlx"] = mx.__version__
            info["mlx_lm"] = getattr(mlx_lm, "__version__", "unknown")
        except Exception:  # noqa
            info["mlx"] = None
        return info

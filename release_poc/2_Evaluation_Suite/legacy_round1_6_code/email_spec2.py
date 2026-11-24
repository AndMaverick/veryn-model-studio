"""Email spec v2: composable sections. Standard library only.

The model emits a spec (theme + ordered sections). Code renders it. This module holds:
  SCHEMA_TEXT        compact schema shown to the model
  normalize(spec)    cosmetic cleanup only (markdown, emoji, whitespace). Returns (spec, repairs). NEVER changes meaning,
                     never truncates, never fills in missing content.
  check_schema(spec, brief)    structural errors (types, enums, lengths, link labels)
  check_facts(spec, brief)     deterministic factual validation against the brief (numbers, must_include, prohibited,
                               unsupported claims, urgency, quotes, stats, pricing, event details, placeholders)
Semantic review (does the copy contradict the brief in ways phrases cannot catch?) is a separate step, see semantic_review.py.
"""
import re

PATTERNS = ["notice", "announcement", "roundup", "event", "lifecycle", "promo"]
THEME_ENUMS = {
    "page": ["light", "warm", "cool", "dark"],
    "surface": ["white", "tint"],
    "font": ["sans", "serif_headline", "editorial"],
    "density": ["compact", "comfortable", "airy"],
    "corners": ["square", "soft", "round"],
    "button": ["solid", "pill", "outline"],
    "align": ["left", "center"],
}
BG = ["none", "tint", "primary", "accent", "dark"]
HERO_VARIANTS = ["text", "band", "banner", "stat", "minimal"]
MOCK_KINDS = ["list", "cards", "toggle"]
TONES = ["info", "warn", "good"]
SECTION_TYPES = ["hero", "text", "cards", "alternating", "stats", "quote", "event", "pricing", "offer", "steps", "list", "callout", "mock", "cta", "fine"]
HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

# text field limits (max characters). Over-limit text is an ERROR, never silently truncated.
LIM = {"subject": 75, "preheader": 130, "eyebrow": 40, "headline": 120, "sub": 220, "heading": 80, "body": 420, "title": 90, "label": 40,
       "link": 40, "value": 24, "text": 400, "who": 90, "date": 70, "time": 50, "zone": 40, "format": 80, "speaker": 140, "agenda": 110,
       "name": 40, "price": 40, "note": 160, "footnote": 260, "deadline": 100, "state": 16, "item": 160, "cta": 40}

SCHEMA_TEXT = """{
 "pattern": "notice" | "announcement" | "roundup" | "event" | "lifecycle" | "promo",
 "subject": "35-60 characters",
 "preheader": "40-100 characters, adds information beyond the subject",
 "theme": {"primary": "#hex dark enough for white text", "accent": "#hex",
   "page": "light"|"warm"|"cool"|"dark", "surface": "white"|"tint", "font": "sans"|"serif_headline"|"editorial",
   "density": "compact"|"comfortable"|"airy", "corners": "square"|"soft"|"round", "button": "solid"|"pill"|"outline", "align": "left"|"center"},
 "sections": [ 2 to 9 sections in reading order, each {"type": ..., "bg": "none"|"tint"|"primary"|"accent"|"dark" (optional), ...fields}:
   {"type":"hero","variant":"text"|"band"|"banner"|"stat"|"minimal","eyebrow":"","headline":"","sub":"","stat":{"value":"","label":""},"button":true|false}
   {"type":"text","heading":"","body":""}
   {"type":"cards","heading":"","cols":2|3,"items":[{"label":"","title":"","body":"","link":""}]}
   {"type":"alternating","items":[{"visual":"mock"|"number"|"none","label":"","title":"","body":"","link":""}]}
   {"type":"stats","heading":"","items":[{"value":"","label":""}]}
   {"type":"quote","text":"","who":""}
   {"type":"event","date":"","time":"","zones":[""],"format":"","speaker":"","agenda":[""]}
   {"type":"pricing","items":[{"name":"","price":"","note":"","featured":true|false}],"footnote":""}
   {"type":"offer","value":"","label":"","note":"","deadline":""}
   {"type":"steps","heading":"","items":[{"title":"","body":""}]}
   {"type":"list","heading":"","items":[""]}
   {"type":"callout","tone":"info"|"warn"|"good","text":""}
   {"type":"mock","kind":"list"|"cards"|"toggle","title":"","rows":[{"label":"","state":""}]}
   {"type":"cta","variant":"button"|"banner","headline":"","secondary":true|false}
   {"type":"fine","text":""} ],
 "cta": {"primary": "button label", "secondary": "optional second button label"}
}"""


def _strings(o):
    if isinstance(o, str):
        return [o]
    if isinstance(o, dict):
        return [x for v in o.values() for x in _strings(v)]
    if isinstance(o, list):
        return [x for v in o for x in _strings(v)]
    return []


EMOJI = re.compile("[\U0001F000-\U0001FFFF☀-➿⬀-⯿️‍]")


def _tidy(s):
    s = re.sub(r"\*\*|__|`", "", s)
    s = EMOJI.sub("", s)
    return re.sub(r"\s+", " ", s).strip()


def normalize(spec):
    """Cosmetic cleanup only: strip markdown emphasis, emoji and extra whitespace in every string. Logged, never silent."""
    repairs = []

    def walk(o):
        if isinstance(o, str):
            t = _tidy(o)
            if t != o.strip():
                repairs.append("cosmetic cleanup")
            return t
        if isinstance(o, dict):
            return {k: walk(v) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v) for v in o]
        return o
    return walk(spec), sorted(set(repairs))


def _ck(errs, path, val, key, required=False):
    if val in (None, ""):
        if required:
            errs.append(f"{path} is required")
        return
    if not isinstance(val, str):
        errs.append(f"{path} must be text")
    elif len(val) > LIM[key]:
        errs.append(f"{path} is too long ({len(val)} characters, max {LIM[key]}); shorten it without dropping required facts")


def allowed_link_labels(brief):
    labs = {l["label"].strip().lower() for l in brief.get("block_links", []) or []}
    labs.add(brief["cta"]["label"].strip().lower())
    if brief.get("secondary_cta"):
        labs.add(brief["secondary_cta"]["label"].strip().lower())
    return labs


def check_schema(spec, brief):
    errs = []
    if not isinstance(spec, dict):
        return ["spec is not an object"]
    if spec.get("pattern") not in PATTERNS:
        errs.append(f"pattern must be one of {PATTERNS}")
    for k in ("subject", "preheader"):
        _ck(errs, k, spec.get(k), k, True)
    th = spec.get("theme")
    if not isinstance(th, dict):
        errs.append("theme missing")
    else:
        for k in ("primary", "accent"):
            if not (isinstance(th.get(k), str) and HEX.match(th[k])):
                errs.append(f"theme.{k} must be a hex color like #1d4ed8")
        for k, opts in THEME_ENUMS.items():
            if th.get(k) not in opts:
                errs.append(f"theme.{k} must be one of {opts}")
    secs = spec.get("sections")
    if not isinstance(secs, list) or not (2 <= len(secs) <= 9):
        errs.append("sections must be a list of 2 to 9 sections")
        secs = [] if not isinstance(secs, list) else secs
    links = allowed_link_labels(brief)
    for i, s in enumerate(secs):
        p = f"sections[{i}]"
        if not isinstance(s, dict) or s.get("type") not in SECTION_TYPES:
            errs.append(f"{p}.type must be one of {SECTION_TYPES}")
            continue
        t = s["type"]
        if s.get("bg") not in (None, *BG):
            errs.append(f"{p}.bg must be one of {BG}")
        items = s.get("items")
        if t in ("cards", "alternating", "stats", "pricing", "steps", "list") and (not isinstance(items, list) or not items or len(items) > 6):
            errs.append(f"{p}.items must be a list of 1 to 6")
            items = []
        if t == "hero":
            if s.get("variant") not in HERO_VARIANTS:
                errs.append(f"{p}.variant must be one of {HERO_VARIANTS}")
            _ck(errs, f"{p}.headline", s.get("headline"), "headline", True)
            for k in ("eyebrow", "sub"):
                _ck(errs, f"{p}.{k}", s.get(k), k)
            if s.get("variant") == "stat" and not (isinstance(s.get("stat"), dict) and s["stat"].get("value")):
                errs.append(f"{p}.stat.value is required for variant stat")
        elif t == "text":
            _ck(errs, f"{p}.body", s.get("body"), "body", True); _ck(errs, f"{p}.heading", s.get("heading"), "heading")
        elif t in ("cards", "alternating"):
            if t == "cards" and s.get("cols") not in (2, 3):
                errs.append(f"{p}.cols must be 2 or 3")
            for j, it in enumerate(items or []):
                q = f"{p}.items[{j}]"
                if not isinstance(it, dict):
                    errs.append(f"{q} must be an object"); continue
                _ck(errs, f"{q}.title", it.get("title"), "title", True)
                for k in ("label", "body", "link"):
                    _ck(errs, f"{q}.{k}", it.get(k), k)
                if it.get("link") and it["link"].strip().lower() not in links:
                    errs.append(f"{q}.link '{it['link']}' is not an available link label; use one of: " + ", ".join(sorted(links)))
                if t == "alternating" and it.get("visual") not in ("mock", "number", "none"):
                    errs.append(f"{q}.visual must be mock, number or none")
        elif t == "stats":
            for j, it in enumerate(items or []):
                if not isinstance(it, dict) or not it.get("value") or not it.get("label"):
                    errs.append(f"{p}.items[{j}] needs value and label")
                else:
                    _ck(errs, f"{p}.items[{j}].value", it["value"], "value"); _ck(errs, f"{p}.items[{j}].label", it["label"], "label")
        elif t == "quote":
            _ck(errs, f"{p}.text", s.get("text"), "text", True); _ck(errs, f"{p}.who", s.get("who"), "who", True)
        elif t == "event":
            _ck(errs, f"{p}.date", s.get("date"), "date", True); _ck(errs, f"{p}.time", s.get("time"), "time", True)
            for k in ("format", "speaker"):
                _ck(errs, f"{p}.{k}", s.get(k), k)
            for z in (s.get("zones") or []):
                _ck(errs, f"{p}.zones", z, "zone")
            for a in (s.get("agenda") or []):
                _ck(errs, f"{p}.agenda", a, "agenda")
        elif t == "pricing":
            for j, it in enumerate(items or []):
                if not isinstance(it, dict) or not it.get("name") or not it.get("price"):
                    errs.append(f"{p}.items[{j}] needs name and price")
                else:
                    for k in ("name", "price", "note"):
                        _ck(errs, f"{p}.items[{j}].{k}", it.get(k), k)
            _ck(errs, f"{p}.footnote", s.get("footnote"), "footnote")
        elif t == "offer":
            _ck(errs, f"{p}.value", s.get("value"), "value", True)
            for k in ("label", "note", "deadline"):
                _ck(errs, f"{p}.{k}", s.get(k), k)
        elif t == "steps":
            for j, it in enumerate(items or []):
                if not isinstance(it, dict) or not it.get("title"):
                    errs.append(f"{p}.items[{j}] needs a title")
                else:
                    _ck(errs, f"{p}.items[{j}].title", it["title"], "title"); _ck(errs, f"{p}.items[{j}].body", it.get("body"), "body")
        elif t == "list":
            for j, it in enumerate(items or []):
                _ck(errs, f"{p}.items[{j}]", it, "item", True)
        elif t == "callout":
            _ck(errs, f"{p}.text", s.get("text"), "text", True)
            if s.get("tone") not in TONES:
                errs.append(f"{p}.tone must be one of {TONES}")
        elif t == "mock":
            if s.get("kind") not in MOCK_KINDS:
                errs.append(f"{p}.kind must be one of {MOCK_KINDS}")
            rows = s.get("rows")
            if not isinstance(rows, list) or not rows or len(rows) > 5:
                errs.append(f"{p}.rows must be a list of 1 to 5")
            else:
                for j, r in enumerate(rows):
                    if not isinstance(r, dict) or not r.get("label"):
                        errs.append(f"{p}.rows[{j}] needs a label")
                    else:
                        _ck(errs, f"{p}.rows[{j}].label", r["label"], "title"); _ck(errs, f"{p}.rows[{j}].state", r.get("state"), "state")
        elif t == "cta":
            if s.get("variant") not in ("button", "banner"):
                errs.append(f"{p}.variant must be button or banner")
            _ck(errs, f"{p}.headline", s.get("headline"), "heading")
        elif t == "fine":
            _ck(errs, f"{p}.text", s.get("text"), "text", True)
    ct = spec.get("cta")
    if not isinstance(ct, dict) or not isinstance(ct.get("primary"), str) or not ct["primary"].strip():
        errs.append("cta.primary (button label) is required")
    else:
        _ck(errs, "cta.primary", ct["primary"], "cta"); _ck(errs, "cta.secondary", ct.get("secondary"), "cta")
        if ct.get("secondary") and not brief.get("secondary_cta"):
            errs.append("cta.secondary is not available for this brief; remove it")
    return errs


# ------------------------------------------------------------------ factual validation (deterministic)
NUM = re.compile(r"\$\d[\d,]*(?:\.\d+)?|\d+(?:\.\d+)?%|\b\d[\d,]*(?:\.\d+)?\b")
UNSUPPORTED = {
    "trial": ["free trial", "trial"], "guarantee": ["guarantee", "money-back", "money back", "risk-free", "no risk"],
    "cancel": ["cancel anytime", "cancel any time"], "card": ["credit card", "no card"],
    "retro": ["retroactive"], "scarcity": ["limited seats", "limited spots", "limited availability", "while supplies", "selling fast", "first-come", "first come", "only a few"],
    "claims": ["#1", "best-in-class", "industry-leading", "award-winning", "market-leading", "world-class", "trusted by", "thousands of", "millions of", "customers love", "proven to"],
    "outcomes": ["increase revenue", "save hours", "save time", "reduce costs", "boost productivity", "10x", "double your", "cut your",
                 "close deals", "close faster", "cut costs", "cost savings", "save money", "improve your", "increase your", "boost your", "higher conversion", "more leads",
                 "better results", "drive growth", "faster results", "faster than", "work faster", "get more done", "fewer errors", "reduce errors", "higher roi", "better decisions"],
    "hype": ["seamless", "effortless", "revolutionize", "game-changing", "game changer", "transform your", "unlock", "supercharge", "next-level", "cutting-edge", "state-of-the-art", "best-in-class"],
}
URGENCY = ["act now", "don't miss", "dont miss", "hurry", "last chance", "ending soon", "ends soon", "today only", "before it's too late", "running out", "expires soon", "limited time", "don't wait", "while it lasts"]


def _norm(s):
    s = s.lower().replace("’", "'").replace("–", "-").replace("—", "-").replace(" ", " ")
    return re.sub(r"\s+", " ", s).strip()


def email_text(spec):
    parts = [spec.get("subject", ""), spec.get("preheader", "")]
    for s in spec.get("sections", []) or []:
        parts += _strings({k: v for k, v in s.items() if k not in ("type", "bg", "variant", "kind", "tone", "visual", "cols", "featured", "button", "secondary")})
    ct = spec.get("cta") or {}
    parts += [x for x in (ct.get("primary"), ct.get("secondary")) if isinstance(x, str)]
    return "\n".join(p for p in parts if p)


def check_facts(spec, brief):
    """Returns list of {code, message, severity}. severity 'error' triggers a retry; nothing is rewritten here."""
    out = []
    add = lambda code, msg: out.append({"code": code, "message": msg})
    text = email_text(spec); nt = _norm(text)
    facts_text = " ".join(brief["facts"]) + " " + brief["cta"]["label"] + " " + brief["brand"] + " " + (brief.get("secondary_cta") or {}).get("label", "")
    nf = _norm(facts_text)
    # numbers
    allowed = {n.replace(",", "") for n in NUM.findall(facts_text)}
    extra = sorted({n for n in NUM.findall(text) if n.replace(",", "") not in allowed and len(n.replace(",", "").strip("$%")) > 1})
    if extra:
        add("invented_number", "these numbers are not in the facts, remove them: " + ", ".join(extra))
    # must include
    miss = [m for m in brief.get("must_include", []) if _norm(m) not in nt]
    if miss:
        add("missing_required", "these required items must appear exactly as written: " + "; ".join(miss))
    # prohibited
    for p in brief.get("prohibited", []):
        hit = [ph for ph in p.get("phrases", []) if re.search(r"(?<![a-z0-9])" + re.escape(_norm(ph)) + r"(?![a-z0-9])", nt)]
        if hit:
            add("prohibited_claim", f"prohibited claim ({p['claim']}): remove " + ", ".join(hit))
    # unsupported generic claims
    bad = []
    for group, phrases in UNSUPPORTED.items():
        for ph in phrases:
            if _norm(ph) in nt and _norm(ph) not in nf:
                if group == "trial" and ph == "trial" and "free trial" in bad:
                    continue
                bad.append(ph)
    if bad:
        add("unsupported_claim", "not supported by the facts, remove: " + ", ".join(bad))
    urg = [u for u in URGENCY if _norm(u) in nt and _norm(u) not in nf]
    if urg:
        add("misleading_urgency", "urgency wording not supported by the facts, remove: " + ", ".join(urg))
    # quotes
    for s in spec.get("sections", []) or []:
        if s.get("type") == "quote":
            q = _norm(s.get("text", "")).strip("\"' ")
            if q not in nf:
                add("fabricated_quote", "quote text is not in the facts; only use a quote supplied in the brief, verbatim")
        if s.get("type") == "stats":
            for it in s.get("items", []):
                v = _norm(str(it.get("value", "")))
                if v and v not in nf:
                    add("invented_stat", f"stat value '{it.get('value')}' is not in the facts")
        if s.get("type") == "pricing":
            for it in s.get("items", []):
                v = _norm(str(it.get("price", "")))
                if v and v not in nf:
                    add("invented_price", f"price '{it.get('price')}' is not in the facts")
        if s.get("type") == "event":
            for k in ("date", "time"):
                v = _norm(str(s.get(k, "")))
                if v and v not in nf:
                    add("event_detail_mismatch", f"event {k} '{s.get(k)}' does not match the facts; copy it exactly")
            for z in s.get("zones", []) or []:
                if _norm(z) not in nf:
                    add("event_detail_mismatch", f"time zone line '{z}' does not match the facts; copy it exactly")
        if s.get("type") == "offer":
            v = _norm(str(s.get("value", "")))
            if v and v not in nf:
                add("invented_offer", f"offer value '{s.get('value')}' is not in the facts")
    # placeholders, urls, markdown
    if re.search(r"\[[^\]]{1,50}\]", text) or "](" in text or re.search(r"\{\{|\}\}|lorem ipsum|\bTBD\b|\bXXX\b", text, re.I):
        add("placeholder", "text contains a [placeholder], markdown link or template marker; write plain text")
    urls = [m.group(0) for m in re.finditer(r"https?://\S+|www\.\S+|[a-z0-9._%+-]+@[a-z0-9.-]+|\b[a-z0-9-]+\.(?:com|io|co|net|org|example)\b\S*", text, re.I)]
    urls = [u for u in urls if _norm(u.rstrip(".,;)")) not in nf]
    if urls:
        add("url_in_text", "do not write URLs or web addresses in the text unless the facts contain them exactly: " + ", ".join(urls))
    if "!" in text:
        add("exclamation", "remove exclamation marks")
    return out

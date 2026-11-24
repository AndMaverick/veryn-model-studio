"""Email spec v6 (creative): spec5 plus image slots, shapes, edges, badges, portraits, logos, tiles. Composable sections. Standard library only.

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
    "font": ["sans", "serif_headline", "editorial", "mono"],
    "density": ["compact", "comfortable", "airy"],
    "corners": ["square", "soft", "round"],
    "button": ["solid", "pill", "outline"],
    "align": ["left", "center"],
}
BG = ["none", "tint", "primary", "accent", "dark"]
HERO_VARIANTS = ["text", "band", "banner", "stat", "minimal", "poster", "split", "framed", "scene"]
SHAPES = ["plain", "rounded", "circle", "blob", "arch", "tv", "dither"]
ART_KINDS = ["gradient", "waves", "dots", "rings", "sunburst", "skyline", "mosaic", "petals", "network", "stripes"]
EDGES = ["flat", "curve", "dip", "wave", "slant"]
ASSET_KINDS = ["photo", "portrait", "logo", "illustration"]
MOCK_KINDS = ["list", "cards", "toggle", "chart", "window", "timeline"]
TONES = ["info", "warn", "good"]
SECTION_TYPES = ["hero", "text", "cards", "alternating", "stats", "quote", "event", "pricing", "offer", "steps", "list", "callout", "mock", "cta", "fine", "portraits", "logos", "tiles"]
HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

# text field limits (max characters). Over-limit text is an ERROR, never silently truncated.
LIM = {"subject": 75, "preheader": 130, "eyebrow": 40, "headline": 120, "sub": 220, "heading": 80, "body": 420, "title": 90, "label": 40,
       "link": 40, "value": 24, "text": 400, "who": 90, "date": 70, "time": 50, "zone": 40, "format": 80, "speaker": 140, "agenda": 110,
       "location": 100, "name": 40, "price": 40, "note": 160, "footnote": 260, "deadline": 100, "state": 16, "item": 160, "cta": 40, "alt": 90, "badge": 24, "em": 80, "caption": 90}

SCHEMA_TEXT = """{
 "pattern": "notice" | "announcement" | "roundup" | "event" | "lifecycle" | "promo",
 "subject": "35-60 characters",
 "preheader": "40-100 characters, adds information beyond the subject",
 "theme": {"primary": "#hex dark enough for white text", "accent": "#hex",
   "page": "light"|"warm"|"cool"|"dark", "surface": "white"|"tint", "font": "sans"|"serif_headline"|"editorial",
   "density": "compact"|"comfortable"|"airy", "corners": "square"|"soft"|"round", "button": "solid"|"pill"|"outline", "align": "left"|"center"},
 "sections": [ 2 to 9 sections in reading order, each {"type": ..., "bg": "none"|"tint"|"primary"|"accent"|"dark" (optional), ...fields}:
   {"type":"hero","variant":"text"|"band"|"banner"|"stat"|"minimal"|"poster"|"split"|"framed"|"scene","eyebrow":"","chip":true|false,"headline":"","headline_em":"words inside the headline to emphasize","sub":"","badge":"short fact from the brief, max 24 characters","stat":{"value":"","label":""},"button":true|false,"image":IMAGE}
   {"type":"text","heading":"","body":"","image":IMAGE}
   {"type":"cards","heading":"","cols":2|3,"items":[{"label":"","title":"","body":"","link":""}]}
   {"type":"alternating","items":[{"visual":"mock"|"number"|"none","image":IMAGE,"label":"","title":"","body":"","link":""}]}
   {"type":"stats","heading":"","items":[{"value":"","label":""}]}
   {"type":"quote","text":"","who":""}
   {"type":"event","date":"","time":"","zones":[""],"format":"","speaker":"","agenda":[""]}
   {"type":"pricing","items":[{"name":"","price":"","note":"","featured":true|false}],"footnote":""}
   {"type":"offer","value":"","label":"","note":"","deadline":""}
   {"type":"steps","heading":"","items":[{"title":"","body":""}]}
   {"type":"list","heading":"","items":[""]}
   {"type":"callout","tone":"info"|"warn"|"good","text":""}
   {"type":"mock","kind":"list"|"cards"|"toggle"|"chart"|"window"|"timeline","title":"","rows":[{"label":"","state":""}]}
   {"type":"cta","variant":"button"|"banner","headline":"","secondary":true|false}
   {"type":"portraits","heading":"","items":[{"name":"","title":"","art":"asset id, optional"}]}
   {"type":"logos","heading":"","items":[{"name":"","art":"asset id, optional"}]}
   {"type":"tiles","heading":"","items":[{"art":"art style or asset id","shape":SHAPE,"caption":""}]}
   {"type":"fine","text":""} ],
   any section may also have "edge": "flat"|"curve"|"dip"|"wave"|"slant" (shape of its bottom edge where it meets the next section),
   IMAGE = {"art":"asset id from the brief, or one of: gradient, waves, dots, rings, sunburst, skyline, mosaic, petals, network, stripes","shape":SHAPE,"side":"left"|"right","alt":""},
   SHAPE = "plain"|"rounded"|"circle"|"blob"|"arch"|"tv"|"dither",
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


TIME_RE = re.compile(r"\b\d{1,2}(:\d{2})?\s?(a\.?m\.?|p\.?m\.?)\b|\bnoon\b|\bmidnight\b|\b\d{1,2}:\d{2}\b", re.I)


def brief_has_time(brief):
    """An event time can only be required when the brief's facts contain a clock time."""
    return any(TIME_RE.search(f) for f in brief.get("facts", []))


DEFAULT_THEME = {"surface": "white", "font": "sans", "density": "comfortable", "corners": "soft", "button": "solid", "align": "left", "page": "light"}
FONT_ALIASES = {"monospace": "mono", "courier": "mono", "serif": "serif_headline", "sans-serif": "sans", "sans_serif": "sans"}


def normalize(spec, brief=None):
    """Mechanical cleanup only, always logged: tidy whitespace/markdown/emoji; map font aliases; fill MISSING theme enum fields with documented defaults
    (never overrides a valid choice); derive a missing accent from the primary. Never touches facts, copy or claims."""
    spec, repairs = _normalize_text(spec)
    th = spec.get("theme") if isinstance(spec, dict) else None
    if isinstance(th, dict):
        f = th.get("font")
        if isinstance(f, str) and f.strip().lower() in FONT_ALIASES:
            th["font"] = FONT_ALIASES[f.strip().lower()]; repairs.append("font alias mapped")
        for k, d in DEFAULT_THEME.items():
            if k in THEME_ENUMS and th.get(k) not in THEME_ENUMS[k]:
                th[k] = d; repairs.append(f"theme.{k} defaulted to {d}")
        if isinstance(th.get("primary"), str) and HEX.match(th["primary"]) and not (isinstance(th.get("accent"), str) and HEX.match(th["accent"])):
            th["accent"] = th["primary"]; repairs.append("theme.accent defaulted to primary")
    if isinstance(spec, dict) and brief is not None and not brief_has_time(brief):
        for sec in spec.get("sections", []) if isinstance(spec.get("sections"), list) else []:
            if isinstance(sec, dict) and sec.get("type") == "event" and isinstance(sec.get("time"), str) and sec["time"].strip() \
                    and not any(str(m).lower() in sec["time"].lower() for m in brief.get("must_include", [])) and not any(sec["time"].strip().lower() in str(f).lower() for f in brief.get("facts", [])):
                sec["time"] = ""; repairs.append("removed event time not supported by the facts (brief has no clock time)")
    return spec, sorted(set(repairs))


def _normalize_text(spec):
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
            if not (isinstance(s.get("variant"), str) and s.get("variant") in HERO_VARIANTS):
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
            _ck(errs, f"{p}.date", s.get("date"), "date", True); _ck(errs, f"{p}.time", s.get("time"), "time", brief_has_time(brief))
            for k in ("format", "speaker", "location"):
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
            if s.get("location") and _norm(str(s["location"])) not in nf:
                add("event_detail_mismatch", f"event location '{s['location']}' does not match the facts; copy it exactly")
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


# ---------------------------------------------------------------- generation helpers (shared by the generator and the offline replay)
import json as _json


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
                    return _json.loads(t[i:j + 1]), None
                except Exception as e:
                    return None, f"JSON parse error: {e}"
    return None, "JSON object not closed (output was cut off or unbalanced)"


LEN_RE = re.compile(r"^(?P<path>.+?) is too long \((?P<n>\d+) characters, max (?P<m>\d+)\)")
PATH_TOKEN = re.compile(r"([A-Za-z_]+)|\[(\d+)\]")


def get_path(spec, path):
    """Resolve 'sections[2].items[1].title' in a spec; returns (container, key) or None."""
    cur = spec; toks = [(a or int(b)) for a, b in PATH_TOKEN.findall(path)]
    try:
        for t in toks[:-1]:
            cur = cur[t]
        return cur, toks[-1]
    except Exception:
        return None


def length_only(issues):
    """True when every issue is a text-too-long schema issue (these can be repaired one field at a time)."""
    return bool(issues) and all(i["code"] == "schema" and LEN_RE.match(i["message"]) for i in issues)


def repair_feedback(issues, brief, spec=None):
    """Targeted retry message. Quotes the source fact for each missing required item so the model can copy it exactly. Never edits content itself."""
    out = []
    facts = brief.get("facts", [])
    for i in issues:
        m = i["message"]
        if i["code"] == "missing_required" and ": " in m:
            for item in [x.strip() for x in m.split(": ", 1)[1].split(";") if x.strip()]:
                src = next((f for f in facts if _norm(item) in _norm(f)), None)
                out.append(f"Add the exact text \"{item}\" somewhere in the email" + (f" (it comes from the fact: \"{src}\")" if src else "") + "; copy it character for character")
        elif LEN_RE.match(m):
            g = LEN_RE.match(m)
            cur = ""
            if spec is not None:
                r = get_path(spec, g["path"])
                if r:
                    try: cur = r[0][r[1]]
                    except Exception: cur = ""
            out.append(f"{g['path']} has {g['n']} characters but the limit is {g['m']}. Rewrite only that field in at most {g['m']} characters, keeping its meaning" + (f" (current text: \"{cur}\")" if cur else ""))
        elif i["code"] == "event_detail_mismatch" and "event time" in m and not brief_has_time(brief):
            out.append("The facts give no clock time for this event. Leave the event time empty (do not put the venue or date there) and put the venue in the location field")
        else:
            out.append(m)
    return out


def repetition_issues(spec, min_words=5):
    """Quality check (not a fact check): the same sentence appearing in more than one place. Returns messages; empty when none."""
    import re as _r
    seen, out = {}, []
    for p, t in _walk_strings(spec.get("sections", []), "sections"):
        for sent in _r.split(r"(?<=[.!?])\s+", t):
            k = _r.sub(r"[^a-z0-9 ]", "", sent.lower()).strip()
            if len(k.split()) >= min_words:
                if k in seen and seen[k] != p: out.append(f"the sentence '{sent.strip()[:80]}' appears in both {seen[k]} and {p}; say it once")
                seen.setdefault(k, p)
    return out


def _walk_strings(o, path):
    if isinstance(o, str): yield path, o
    elif isinstance(o, dict):
        for k, v in o.items(): yield from _walk_strings(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from _walk_strings(v, f"{path}[{i}]")


# ---------------------------------------------------------------------------------------------- unsupported content check
_STOP = set("this that with from your have will been they their them what when which would there about into than then also each more some such only over just like make made does done here these those were are the and for you our not can may all any one two its per via".split())


def _cw(t):
    return {w for w in re.findall(r"[a-z0-9$%.]+", t.lower()) if len(w) >= 3 and w not in _STOP}


def _stem(w):
    return re.sub(r"(ing|ed|es|s|ly)$", "", w)


_SKIP_KEYS = {"edge", "image", "art", "shape", "side", "headline_em", "chip", "alt", "badge", "type", "variant", "bg", "tone", "kind", "visual", "pattern", "theme", "stat", "link", "button", "eyebrow", "label", "name", "state", "who", "cols", "secondary", "featured"}


def _text_fields(o, path, out):
    if isinstance(o, str):
        out.append((path, o))
    elif isinstance(o, dict):
        for k, v in o.items():
            if k not in _SKIP_KEYS:
                _text_fields(v, f"{path}.{k}", out)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            _text_fields(v, f"{path}[{i}]", out)


COVERAGE_MIN = 0.5
MIN_WORDS = 3


def coverage_issues(spec, brief):
    """Flags sentences of at least 4 content words where fewer than half the content words (stemmed) appear anywhere in the brief's facts, goal, audience,
    brand, call to action or required items. Catches invented descriptive claims ('one click', 'practice with your own documents'). Heuristic: a flag means
    'unsupported, rewrite or remove', not a proof of error. Quality check; it is not part of the Nov 5 validity definition."""
    src = {_stem(w) for w in _cw(" ".join(list(brief.get("facts", [])) + [brief.get("brand", ""), brief.get("goal", ""), brief.get("audience", ""), brief.get("cta", {}).get("label", "")] + list(brief.get("must_include", []))))}
    fields = []
    _text_fields(spec.get("sections", []), "sections", fields)
    out = []
    for p, t in fields:
        for sent in re.split(r"(?<=[.!?])\s+", t):
            w = [_stem(x) for x in _cw(sent)]
            if len(w) >= MIN_WORDS:
                cov = sum(x in src for x in w) / len(w)
                if cov < COVERAGE_MIN:
                    out.append({"code": "unsupported_content", "message": f"{p}: the sentence '{sent.strip()[:90]}' adds content that is not in the facts; rewrite it using only the facts or remove it"})
    return out



# ====================================================================================== creative extensions (spec6)
_DROP = {"edge", "headline_em", "chip", "shape", "art", "side"}


def _drop(o):
    if isinstance(o, dict):
        return {k: _drop(v) for k, v in o.items() if k not in _DROP}
    if isinstance(o, list):
        return [_drop(v) for v in o]
    return o


def email_text(spec):
    parts = [spec.get("subject", ""), spec.get("preheader", "")]
    for s in spec.get("sections", []) or []:
        parts += _strings({k: _drop(v) for k, v in s.items() if k not in ("type", "bg", "variant", "kind", "tone", "visual", "cols", "featured", "button", "secondary") and k not in _DROP})
    ct = spec.get("cta") or {}
    parts += [x for x in (ct.get("primary"), ct.get("secondary")) if isinstance(x, str)]
    return "\n".join(p for p in parts if p)


def asset_ids(brief):
    return {a.get("id") for a in (brief.get("assets") or []) if isinstance(a, dict) and a.get("id")}


def check_creative(spec, brief):
    errs = []
    ids = asset_ids(brief)
    secs = spec.get("sections") if isinstance(spec.get("sections"), list) else []

    def img(p, im):
        if im in (None, "", {}):
            return
        if not isinstance(im, dict):
            errs.append(f"{p} must be an object with art, shape, side and alt"); return
        a = im.get("art")
        if not (isinstance(a, str) and (a in ART_KINDS or a in ids)):
            errs.append(f"{p}.art must be one of {ART_KINDS}" + (f" or an asset id from the brief ({sorted(ids)})" if ids else ""))
        if not (isinstance(im.get("shape"), str) and im.get("shape") in SHAPES):
            errs.append(f"{p}.shape must be one of {SHAPES}")
        if im.get("side") not in (None, "", "left", "right"):
            errs.append(f"{p}.side must be left or right")
        _ck(errs, f"{p}.alt", im.get("alt"), "alt")

    for i, s in enumerate(secs):
        if not isinstance(s, dict):
            continue
        p = f"sections[{i}]"
        if s.get("edge") not in (None, "", *EDGES):
            errs.append(f"{p}.edge must be one of {EDGES}")
        t = s.get("type")
        if t == "hero":
            img(f"{p}.image", s.get("image"))
            if s.get("variant") in ("split", "scene") and not s.get("image"):
                errs.append(f"{p}.image is required for variant {s.get('variant')}")
            _ck(errs, f"{p}.badge", s.get("badge"), "badge")
            em = s.get("headline_em")
            if em:
                if not isinstance(em, str) or em not in str(s.get("headline", "")):
                    errs.append(f"{p}.headline_em must be words that appear inside the headline exactly")
        elif t in ("text",):
            img(f"{p}.image", s.get("image"))
        elif t == "alternating":
            for j, it in enumerate(s.get("items") or []):
                if isinstance(it, dict) and it.get("image"):
                    img(f"{p}.items[{j}].image", it["image"])
        elif t in ("portraits", "logos", "tiles"):
            items = s.get("items")
            if not isinstance(items, list) or not (1 <= len(items) <= (4 if t != "logos" else 6)):
                errs.append(f"{p}.items must be a list of 1 to {4 if t != 'logos' else 6}"); continue
            _ck(errs, f"{p}.heading", s.get("heading"), "heading")
            for j, it in enumerate(items):
                q = f"{p}.items[{j}]"
                if not isinstance(it, dict):
                    errs.append(f"{q} must be an object"); continue
                if t in ("portraits", "logos"):
                    _ck(errs, f"{q}.name", it.get("name"), "name", True)
                    if t == "portraits":
                        _ck(errs, f"{q}.title", it.get("title"), "title")
                    if it.get("art") and not (isinstance(it["art"], str) and it["art"] in ids):
                        errs.append(f"{q}.art must be an asset id from the brief")
                else:
                    if not (isinstance(it.get("art"), str) and (it.get("art") in ART_KINDS or it.get("art") in ids)):
                        errs.append(f"{q}.art must be one of {ART_KINDS} or an asset id")
                    if not (isinstance(it.get("shape"), str) and it.get("shape") in SHAPES):
                        errs.append(f"{q}.shape must be one of {SHAPES}")
                    _ck(errs, f"{q}.caption", it.get("caption"), "caption")
    return errs


def creative_facts(spec, brief):
    out = []
    nf = _norm(" ".join(brief["facts"]) + " " + " ".join(brief.get("must_include", [])) + " " + brief["brand"])
    for s in spec.get("sections", []) or []:
        if not isinstance(s, dict):
            continue
        if s.get("type") == "hero" and s.get("badge") and _norm(str(s["badge"])) not in nf:
            out.append({"code": "invented_badge", "message": f"badge '{s['badge']}' must be words copied from the facts"})
        if s.get("type") in ("portraits", "logos"):
            for it in s.get("items", []) or []:
                if isinstance(it, dict):
                    if it.get("name") and _norm(str(it["name"])) not in nf:
                        out.append({"code": "invented_name", "message": f"name '{it['name']}' is not in the facts; only use names the brief provides"})
                    if it.get("title") and _norm(str(it["title"])) not in nf:
                        out.append({"code": "invented_name", "message": f"title '{it['title']}' is not in the facts; copy it exactly or remove it"})
    return out


_check_schema5 = check_schema
_check_facts5 = check_facts


def check_schema(spec, brief):
    e = _check_schema5(spec, brief)
    if isinstance(spec, dict):
        for i, sec in enumerate(spec.get("sections", []) or []):
            if isinstance(sec, dict):
                for k in ("agenda", "zones", "items"):
                    if k in sec and isinstance(sec[k], str):
                        e.append(f"sections[{i}].{k} must be a list, not a string")
    return e + (check_creative(spec, brief) if isinstance(spec, dict) else [])


def check_facts(spec, brief):
    return _check_facts5(spec, brief) + creative_facts(spec, brief)

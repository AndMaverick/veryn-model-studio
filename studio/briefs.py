"""Campaign brief handling: the real schema, form and natural language normalization, verified samples."""
import json, re, uuid
from . import config

REQUIRED = ["brand", "audience", "goal", "facts", "cta", "footer"]
SCHEMA = {
    "brand": "Company or product name (text)", "brand_description": "One line on what the brand does (text)", "industry": "Industry (text)",
    "audience": "Who receives the email (text)", "goal": "What the email should achieve (text)", "tone": "Voice, e.g. plain, helpful (text)",
    "facts": "List of true statements the email may use. Nothing outside this list may be claimed.",
    "must_include": "List of exact phrases that must appear in the email (dates, amounts, names)",
    "prohibited": "List of {claim, phrases[]} the email must never imply",
    "missing_info": "List of things that are unknown and must not be invented",
    "cta": "{label, url} the button text and link", "visual_brief": "Plain description of the look wanted",
    "tags": "Short topic tags", "footer": "{company, address, unsubscribe_url}", "pattern": "Optional: notice, announcement, roundup, event, lifecycle or promo (the model chooses when blank)",
}


def load_samples():
    """Verified sample briefs: the 24 final24b briefs and the 44 held out briefs, as shipped in the release."""
    out = []
    labels = {}
    try:
        labels = json.loads((config.BENCH_DIR / "final24b_labels.json").read_text())
    except Exception:
        pass
    for f, group in (("final24b.json", "Final 24 benchmark"), ("valid44.json", "Original 44 benchmark")):
        try:
            for b in json.loads((config.BENCH_DIR / f).read_text()):
                out.append({"id": b["id"], "group": group, "label": f"{b['brand']}: {b['goal']}", "brief": b})
        except Exception:
            pass
    return out


def _lines(v):
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    return [x.strip(" -*•\t") for x in re.split(r"\n|;", str(v or "")) if x.strip(" -*•\t")]


def from_form(f):
    """Build a brief from the structured form fields (strings or lists)."""
    b = {"id": f.get("id") or "app-" + uuid.uuid4().hex[:8], "brand": str(f.get("brand", "")).strip(),
         "brand_description": str(f.get("brand_description", "")).strip(), "industry": str(f.get("industry", "")).strip(),
         "audience": str(f.get("audience", "")).strip(), "goal": str(f.get("goal", "")).strip(), "tone": str(f.get("tone", "")).strip() or "clear, friendly",
         "facts": _lines(f.get("facts")), "must_include": _lines(f.get("must_include")), "prohibited": [], "missing_info": _lines(f.get("missing_info")),
         "cta": {"label": str(f.get("cta_label", "")).strip(), "url": str(f.get("cta_url", "")).strip()},
         "visual_brief": str(f.get("visual_brief", "")).strip() or "Clean and modern.", "tags": _lines(f.get("tags")),
         "footer": {"company": str(f.get("footer_company", "") or f.get("brand", "")).strip(), "address": str(f.get("footer_address", "")).strip(),
                    "unsubscribe_url": str(f.get("unsubscribe_url", "")).strip()}}
    if f.get("pattern"):
        b["pattern"] = str(f["pattern"]).strip()
    pr = f.get("prohibited")
    if isinstance(pr, list) and pr and isinstance(pr[0], dict):
        b["prohibited"] = pr
    else:
        for line in _lines(pr):
            b["prohibited"].append({"claim": line, "phrases": [line]})
    return b


def validate_brief(b):
    """Plain English problems with a brief (empty list means usable)."""
    errs = []
    if not isinstance(b, dict):
        return ["The brief must be a JSON object."]
    for k in REQUIRED:
        v = b.get(k)
        if v in (None, "", [], {}):
            errs.append(f"'{k}' is missing")
    if isinstance(b.get("cta"), dict):
        for k in ("label", "url"):
            if not str(b["cta"].get(k, "")).strip():
                errs.append(f"cta.{k} is missing")
    elif "cta" in b and b["cta"]:
        errs.append("cta must be an object with label and url")
    if isinstance(b.get("footer"), dict):
        for k in ("company", "address", "unsubscribe_url"):
            if not str(b["footer"].get(k, "")).strip():
                errs.append(f"footer.{k} is missing")
    elif b.get("footer"):
        errs.append("footer must be an object with company, address and unsubscribe_url")
    if "facts" in b and not isinstance(b["facts"], list):
        errs.append("facts must be a list")
    for k in ("must_include", "missing_info", "tags"):
        if k in b and not isinstance(b[k], list):
            errs.append(f"{k} must be a list")
    if isinstance(b.get("must_include"), list) and isinstance(b.get("facts"), list):
        ft = " ".join(b["facts"]).lower() + " " + str(b.get("cta", {}).get("label", "")).lower()
        for m in b["must_include"]:
            if str(m).lower() not in ft and str(m).lower() not in str(b.get("brand", "")).lower():
                errs.append(f"must_include '{m}' does not appear in the facts, so the model cannot be expected to use it")
    return errs


def complete(b):
    """Fill harmless defaults for optional keys so every downstream tool sees the full schema."""
    b = dict(b)
    b.setdefault("id", "app-" + uuid.uuid4().hex[:8])
    for k, d in (("brand_description", ""), ("industry", ""), ("tone", "clear, friendly"), ("must_include", []), ("prohibited", []), ("missing_info", []), ("visual_brief", "Clean and modern."), ("tags", [])):
        b.setdefault(k, d)
    return b


DATE_RE = re.compile(r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.? \d{1,2}(?:, \d{4})?\b")
MONEY_RE = re.compile(r"\$\d[\d,]*(?:\.\d+)?(?:\s?(?:million|billion|k|M))?")
PCT_RE = re.compile(r"\b\d+(?:\.\d+)?%")
URL_RE = re.compile(r"https?://\S+")


def from_text(text):
    """Rule based reading of a free-form description into the brief fields.
    It never invents facts: every fact is a sentence the person wrote. Anything not found is reported in 'unfilled'.
    Labeled lines such as 'Brand: X', 'Audience: Y', 'Button: Z' are used when present."""
    text = (text or "").strip()
    labeled = {}
    body = []
    for ln in text.splitlines():
        m = re.match(r"\s*(brand|company|audience|goal|tone|button|cta|link|url|address|unsubscribe|industry|look|style|visual|avoid|never say|must include|include)\s*[:=-]\s*(.+)", ln, re.I)
        if m:
            labeled.setdefault(m.group(1).lower(), []).append(m.group(2).strip())
        elif ln.strip():
            body.append(ln.strip())
    first = lambda *ks: next((labeled[k][0] for k in ks if k in labeled), "")  # noqa: E731
    prose = " ".join(body)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", prose) if s.strip()]
    facts = [s if s[-1] in ".!?" else s + "." for s in sentences]
    must = []
    for m in labeled.get("must include", []) + labeled.get("include", []):
        must += [x.strip() for x in re.split(r";|,(?!\d{3})", m) if x.strip()]
    for s in facts:
        for rx in (DATE_RE, MONEY_RE, PCT_RE):
            for m in rx.findall(s):
                if m not in must:
                    must.append(m)
    brand = first("brand", "company")
    if not brand:
        m = re.match(r"\s*([A-Z][\w&'.-]*(?:\s+[A-Z][\w&'.-]*){0,3})\s+(?:is|are|will|has|have|announces|launches|invites|introduces)\b", prose)
        brand = m.group(1) if m else ""
    url = first("url", "link") or (URL_RE.findall(text) or [""])[0]
    f = {"brand": brand, "audience": first("audience"), "goal": first("goal") or (sentences[0] if sentences else ""), "tone": first("tone"),
         "industry": first("industry"), "facts": facts, "must_include": must, "cta_label": first("button", "cta"), "cta_url": url,
         "footer_company": brand, "footer_address": first("address"), "unsubscribe_url": first("unsubscribe"),
         "visual_brief": first("look", "style", "visual"), "prohibited": labeled.get("avoid", []) + labeled.get("never say", [])}
    b = from_form(f)
    unfilled = [k for k in REQUIRED if not b.get(k) or (isinstance(b[k], dict) and not all(b[k].values()))]
    return b, unfilled

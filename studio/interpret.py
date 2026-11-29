"""Natural language prompt interpretation (Studio 1.2).

The model reads the person's own words and writes the structured campaign brief. Deterministic code then
checks the model's work against the original text so that nothing is silently lost or invented:

  1. Grounding: facts, URLs, addresses and emails the model returns must actually appear in the prompt.
     Anything it made up is removed and reported.
  2. Ledger: concrete tokens in the prompt (URLs, hex colours, dates, amounts, percentages, quoted phrases,
     style and layout words) are traced into the brief. A token the model dropped is recovered from the
     original sentence and reported as 'recovered', or reported as 'unplaced' if it cannot be placed.
  3. Questions: required items that cannot be taken from the prompt (button link, address, unsubscribe link) are
     asked for. Nothing is invented. A person may choose clearly marked placeholders instead.

The original prompt is always stored word for word next to the brief and shown beside the interpretation.
"""
import json, re, time
from . import config, briefs as B

PROMPT_VERSION = "interpret_v1"

HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b")
URL_RE = re.compile(r"https?://[^\s)\]>\"'“”]+")
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
QUOTE_RE = re.compile(r"[\"“]([^\"”\n]{3,90})[\"”]")
STYLE_WORDS = ["dark", "dramatic", "cinematic", "serif", "sans-serif", "monospace", "bold", "minimal", "minimalist", "gradient", "curved", "curve", "wave",
               "rounded", "pill", "poster", "editorial", "airy", "compact", "playful", "luxury", "luxurious", "neon", "monochrome", "vibrant", "muted",
               "illustration", "illustrated", "photography", "full-bleed", "split", "centered", "centred", "left-aligned", "uppercase", "wordmark",
               "glassmorphism", "grain", "geometric", "futuristic", "warm", "cool", "pastel", "high contrast", "high-contrast", "oversized", "display"]
FONT_RE = re.compile(r"\b(?:font|typeface|type)\s*(?:of|:|is|in)?\s*([A-Z][A-Za-z]+(?:\s[A-Z][A-Za-z]+)?)|\b([A-Z][A-Za-z]+(?:\s[A-Z][A-Za-z]+)?)\s+(?:font|typeface)\b")
STOP = set("the a an and or of to for in on at with by from is are be will that this it as your you our we their they can may have has".split())

EXAMPLE_REQUEST = """Write a launch email for Northline Freight's new Dock Scheduler. It goes to warehouse operations managers at mid-size distributors. Facts: Dock Scheduler cuts truck wait times with live bay assignments, it integrates with the Northline TMS, and it is available from March 3, 2027. Do not promise cost savings. Make it feel industrial and confident: charcoal with an amber accent, a bold poster-style hero, no stock photos. Button: See Dock Scheduler, link https://example.com/dock. Footer: Northline Freight, 88 Harbor Rd, Tacoma, WA 98402, unsubscribe https://example.com/unsub"""
EXAMPLE_ANSWER = {
    "brand": "Northline Freight", "brand_description": "Freight and warehouse software", "industry": "Logistics software",
    "audience": "Warehouse operations managers at mid-size distributors", "goal": "Announce the launch of Dock Scheduler", "tone": "confident, industrial",
    "facts": ["Dock Scheduler cuts truck wait times with live bay assignments.", "Dock Scheduler integrates with the Northline TMS.", "Dock Scheduler is available from March 3, 2027."],
    "must_include": ["Dock Scheduler", "March 3, 2027"], "prohibited": [{"claim": "promises of cost savings", "phrases": ["cost savings", "save money", "reduce costs"]}],
    "cta_label": "See Dock Scheduler", "cta_url": "https://example.com/dock",
    "visual_direction": "Industrial and confident: charcoal with an amber accent, a bold poster-style hero, no stock photos.",
    "footer_company": "Northline Freight", "footer_address": "88 Harbor Rd, Tacoma, WA 98402", "unsubscribe_url": "https://example.com/unsub", "not_stated": []}

SCHEMA_TEXT = """{
 "brand": "company or product name",
 "brand_description": "one line on what the brand does, only if stated or obvious, else empty",
 "industry": "",
 "audience": "who receives the email",
 "goal": "what the email should achieve",
 "tone": "voice in a few words",
 "facts": ["every claim the email may make, one per item, copied from the request with exact names, numbers and dates"],
 "must_include": ["exact words that must appear in the email: dates, product names, required wording"],
 "prohibited": [{"claim": "something the email must never say or imply", "phrases": ["short literal words that would signal it"]}],
 "cta_label": "button text",
 "cta_url": "button link, copied exactly",
 "visual_direction": "ALL creative direction in the person's own words: colours (keep every hex code), fonts, hero treatment, layout, mood, imagery",
 "footer_company": "", "footer_address": "", "unsubscribe_url": "",
 "not_stated": ["important items the request does not say, such as a missing link"]
}"""


def build_prompt(text):
    return f"""You turn a marketing request into a structured campaign brief for an email design system. Return ONLY one JSON object.

Rules:
- Copy names, numbers, dates, links, addresses and hex colours exactly as written. Never invent them.
- If the request does not say something, use "" or [] and list it in "not_stated". Do not guess links or addresses.
- Put every creative instruction (colours, fonts, hero, layout, mood, imagery) in "visual_direction", keeping the person's wording. Do not turn instructions into facts.
- "facts" are only things the email may claim about the brand, product, event or offer.
- Constraints such as "do not promise savings" go in "prohibited", each with a few short literal phrases that would signal the claim.
- Do not add creative direction the person did not give. Do not use the company postal address as an event location. Never put double quotes inside a string; use single quotes.

Structure:
{SCHEMA_TEXT}

Example request:
{EXAMPLE_REQUEST}

Example JSON:
{json.dumps(EXAMPLE_ANSWER, indent=1)}

Now the real request.

REQUEST:
{text.strip()}

JSON:"""


# ---------------- deterministic checks ----------------
def _text(v):
    """Readable text from whatever the model returned (string, list or nested object)."""
    if isinstance(v, dict):
        return "; ".join(_text(x) for x in v.values() if x not in (None, "", [], {}))
    if isinstance(v, list):
        return "; ".join(_text(x) for x in v if x not in (None, ""))
    return str(v if v is not None else "").strip()


INSTRUCTION_RE = re.compile(r"^\W*(?:write|create|make|design|draft|build|compose|open|use|keep|avoid|add|include|button|cta|footer|address|unsubscribe|subscribe|link|brand|audience|objective|goal|tone|look|style|design|creative direction|constraints?|key facts|facts?|do not|don't|never|please|ok|the button|the email|it should|it goes|it must|i want|i need|you are|exact wording|below it|above it|never say|must appear|must include|the hero|the headline|the subject|open with|then|also)\b", re.I)
LABEL_RE = re.compile(r"^\W*[A-Z][A-Z ]{2,24}:")


META_RE = re.compile(r"(?:^\W*(?:role|task|rules?|output|process|format|flow|inputs?|constraints?)\b|\b(?:you are|your (?:task|job)|you must|must (?:contain|include|be|establish|identify|appear|span)|should (?:make|connect|explain|identify|be)|will (?:prioriti[sz]e|be selected)|we (?:want|will)|the (?:final )?output|html email|module|supporting images?|preserve|apply a|prefer a|pair the|achieve impact|give each|tie each|ask the recipient|briefly restate|for example|campaign should|each email|messaging should|conversion goal|footer carries|buttons? are|the campaign (?:is|prioriti[sz]es|targets|will|uses)|this campaign|\\d+[- ]email (?:sequence|series|campaign)|stage \\d|emails? \\d+\\s*[\u2013-]\\s*\\d+|(?:the|a) (?:warm )?(?:email )?list is for|prioriti[sz]es (?:cios|it directors|heads|the audience)|does not satisfy|non-negotiable|campaign brief)\b)", re.I)


def is_instruction(sentence):
    return bool(INSTRUCTION_RE.match(sentence) or LABEL_RE.match(sentence))


def is_meta(sentence):
    """Sentences that tell a designer or a model what to do, or describe the brief itself, are not claims about the campaign."""
    return bool(META_RE.search(sentence))


def lenient_json(text):
    """Parse the model's JSON, repairing the common slips: unescaped double quotes and raw line breaks inside a string."""
    from email_spec10 import extract_json
    obj, err = extract_json(text)
    if obj is not None:
        return obj, None
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    i = t.find("{")
    if i < 0:
        return None, err
    body = t[i:]
    out, in_s = [], False
    for k, ch in enumerate(body):
        if ch == '"':
            prev = body[k - 1] if k else ""
            nxt = body[k + 1:k + 8].lstrip()[:1]
            if not in_s:
                in_s = True
                out.append(ch)
            elif prev != "\\" and (nxt in (",", "}", "]", ":", "") or body[k + 1:k + 2] in ("\n", "\r")):
                in_s = False
                out.append(ch)
            else:
                out.append("'")
        elif in_s and ch in "\n\r\t":
            out.append({"\n": "\\n", "\r": "\\r", "\t": "\\t"}[ch])
        else:
            out.append(ch)
    fixed = "".join(out)
    obj, err2 = extract_json(fixed)
    return obj, (None if obj is not None else err)


def _norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[-\u2010-\u2015]", " ", str(s or "").lower()))


def is_creative(sentence):
    low = _norm(sentence)
    return bool(HEX_RE.search(sentence) or any(re.search(r"(?<![a-z])" + re.escape(_norm(w)) + r"(?:s|es)?(?![a-z])", low) for w in STYLE_WORDS) or FONT_RE.search(sentence))


def _words(s):
    return {w for w in re.findall(r"[a-z0-9$%]{3,}", _norm(s)) if w not in STOP}


def sentences(text):
    out = []
    for ln in re.split(r"\n+", text):
        ln = ln.strip(" -*•\t")
        if not ln:
            continue
        out += [p.strip() for p in re.split(r"(?<=[.!?])\s+(?=[A-Z\"“#])", ln) if p.strip()]
    return out


def _flat(brief):
    parts = [brief.get(k, "") for k in ("brand", "brand_description", "industry", "audience", "goal", "tone", "visual_brief")]
    parts += brief.get("facts", []) + brief.get("must_include", []) + [p.get("claim", "") for p in brief.get("prohibited", [])]
    parts += [brief.get("cta", {}).get("label", ""), brief.get("cta", {}).get("url", "")]
    parts += list(brief.get("footer", {}).values())
    return _norm(" ".join(str(p) for p in parts))


def source_tokens(text):
    """Concrete things in the prompt that must not vanish: (kind, token)."""
    toks = []
    for m in URL_RE.findall(text):
        toks.append(("link", m.rstrip(".,;")))
    for m in EMAIL_RE.findall(text):
        toks.append(("email", m))
    for m in HEX_RE.findall(text):
        toks.append(("colour", m.lower()))
    for rx, kind in ((B.DATE_RE, "date"), (B.MONEY_RE, "amount"), (B.PCT_RE, "percentage")):
        for m in rx.findall(text):
            toks.append((kind, m))
    for m in QUOTE_RE.findall(text):
        toks.append(("quoted wording", m))
    low = _norm(text)
    for w in STYLE_WORDS:
        if re.search(r"(?<![a-z])" + re.escape(w) + r"(?:s|es)?(?![a-z])", low):
            toks.append(("style", w))
    for m in FONT_RE.findall(text):
        f = (m[0] or m[1]).strip()
        if f and f.lower() not in ("sans", "serif", "the", "a", "that", "this", "our"):
            toks.append(("font", f))
    seen, out = set(), []
    for k, t in toks:
        if (k, t.lower()) not in seen:
            seen.add((k, t.lower()))
            out.append((k, t))
    return out


def _window(sent, tok, before=6, after=4):
    """A short run of the person's own words around a token: up to `before` words before it and `after` words after it."""
    i = sent.lower().find(tok.lower())
    if i < 0:
        return None
    pre = sent[:i].split()[-before:]
    post = sent[i + len(tok):].split()[:after]
    out = " ".join(pre + [tok] + post).strip(" ,;:-")
    return (out[0].upper() + out[1:]) if out else None


def _sentence_with(text, tok):
    for s in sentences(text):
        if tok.lower() in s.lower():
            return s[:320]
    return None


def grounded(item, source_norm, source_words, need=0.6):
    """True when most of the content words of item occur in the source."""
    w = _words(item)
    if not w:
        return True
    return len(w & source_words) / len(w) >= need


def build_brief(raw, text, allow_placeholders=False):
    """Turn the model's JSON into a brief, verify it against the prompt and return (brief, report)."""
    src_n = _norm(text)
    src_w = _words(text)
    rep = {"removed": [], "ledger": [], "inferred": [], "placeholders": [], "questions": []}
    g = lambda k: (raw.get(k) if isinstance(raw, dict) else None)  # noqa: E731
    s = lambda k: _text(g(k))  # noqa: E731

    def lines(k):
        v = g(k)
        v = v if isinstance(v, list) else ([v] if v else [])
        return [str(x).strip() for x in v if str(x).strip()]

    # grounding of literal items: never keep a link, address or email that is not in the prompt
    def literal(k, val):
        if val and _norm(val) not in src_n and val.rstrip("/").lower() not in src_n:
            rep["removed"].append({"field": k, "value": val, "why": "does not appear in your prompt, so it was not used"})
            return ""
        return val
    cta_url = literal("cta_url", s("cta_url"))
    unsub = literal("unsubscribe_url", s("unsubscribe_url"))
    address = literal("footer_address", s("footer_address"))
    facts = []
    src_sents = [x for x in sentences(text) if not is_instruction(x) and not is_creative(x)]
    for f in lines("facts"):
        if is_meta(f):
            rep["removed"].append({"field": "facts", "value": f[:120], "why": "this describes how to write or build the email, not a claim about the campaign, so it was kept out of the facts"})
        elif f.strip().endswith("?") or len(f.split()) < 2:
            rep["removed"].append({"field": "facts", "value": f, "why": "this is a question or a fragment, not a claim, so it was kept out of the facts"})
        elif is_instruction(f):
            rep["removed"].append({"field": "facts", "value": f, "why": "this reads as an instruction, not a claim, so it was kept out of the facts"})
        elif address and address.lower() in f.lower():
            rep["removed"].append({"field": "facts", "value": f, "why": "this is the footer address, not a claim about the campaign"})
        elif grounded(f, src_n, src_w, 0.6):
            facts.append(f if f[-1] in ".!?" else f + ".")
        else:
            fw = _words(f)
            best = max(src_sents, key=lambda x: len(fw & _words(x)) / max(1, len(fw)), default=None)
            if best and fw and len(fw & _words(best)) / len(fw) >= 0.5 and not is_meta(best) and not is_instruction(best):
                facts.append(best if best[-1] in ".!?" else best + ".")
                rep["ledger"].append({"kind": "fact", "token": f[:70], "status": "recovered", "where": "replaced by your own sentence, because the model had reworded it"})
            else:
                rep["removed"].append({"field": "facts", "value": f, "why": "not supported by your prompt, so it was not used as a fact"})
    # coverage sweep: claim sentences of the prompt that no fact carries
    fact_words = [(_words(x)) for x in facts]
    swept = 0
    for sent in src_sents:
        if is_meta(sent) or swept >= 6 or len(facts) >= 20:
            continue
        w = _words(sent)
        if sent.strip().endswith("?") or len(w) < 5 or URL_RE.search(sent) and len(w) < 8 or (address and address.lower() in sent.lower()):
            continue
        if not any(len(w & fw) / len(w) >= 0.5 for fw in fact_words):
            facts.append(sent if sent[-1] in ".!?" else sent + ".")
            fact_words.append(w)
            swept += 1
            rep["ledger"].append({"kind": "fact", "token": sent[:70], "status": "recovered", "where": "your sentence was not in the model's facts, so it was added"})
    must = []
    for m in lines("must_include"):
        if re.fullmatch(r"\W*(?:unsubscribe|manage (?:email )?preferences|privacy (?:statement|policy)|terms(?: of (?:use|service))?|view (?:this )?(?:email )?in (?:a |your )?browser)\W*", m, re.I):
            rep["removed"].append({"field": "must_include", "value": m, "why": "the footer has one unsubscribe link and no other footer links, so this label cannot be required as wording"})
            continue
        if address and (address.lower() in m.lower() or _norm(m) in (_norm(s("footer_company")), _norm(address))):
            rep["removed"].append({"field": "must_include", "value": m[:120], "why": "the footer already carries the company and address exactly, so it is not repeated as a required phrase"})
            continue
        if URL_RE.search(m) or HEX_RE.search(m) or EMAIL_RE.search(m) or _norm(m) == _norm(s("cta_label")):
            continue
        if _norm(m) in src_n:
            must.append(m)
        else:
            rep["removed"].append({"field": "must_include", "value": m, "why": "not found word for word in your prompt"})
    prohibited = []
    for p in (g("prohibited") if isinstance(g("prohibited"), list) else []):
        if isinstance(p, dict) and str(p.get("claim", "")).strip():
            ph = [str(x).strip() for x in (p.get("phrases") or []) if str(x).strip()] or [str(p["claim"]).strip()]
            prohibited.append({"claim": str(p["claim"]).strip(), "phrases": ph[:6]})
        elif isinstance(p, str) and p.strip():
            prohibited.append({"claim": p.strip(), "phrases": [p.strip()]})
    # a prohibition only counts when the prompt itself forbids something near those words; the model's own guesses, which can
    # contradict the supplied copy, are dropped
    NEG = re.compile(r"\b(?:do not|don't|never|avoid|must not|mustn't|without|no promises|not promise|prohibit(?:ed)?|forbid(?:den)?|cannot|can't|off[- ]limits|steer clear)\b", re.I)
    pro_sents = [x for x in re.split(r"(?<=[.!?])\s+|\n+", text) if x.strip()]
    grounded_pro = []
    for pr in prohibited:
        words = [w for w in re.findall(r"[a-z]{4,}", (pr["claim"] + " " + " ".join(pr["phrases"])).lower())]
        hit = False
        for sn in pro_sents:
            sl = sn.lower()
            if NEG.search(sn) and (any(ph.lower() in sl for ph in pr["phrases"]) or sum(w in sl for w in set(words)) >= 2):
                hit = True
                break
        if hit:
            grounded_pro.append(pr)
        else:
            rep["removed"].append({"field": "prohibited", "value": pr["claim"][:120], "why": "your prompt does not forbid this, so it was not used as a rule"})
    prohibited = grounded_pro
    # a fact that states what the person said must not be claimed is not a fact
    for pr in prohibited:
        for ph in pr["phrases"]:
            if len(ph.split()) >= 3:
                keep = []
                for fct in facts:
                    if ph.lower() in fct.lower():
                        rep["removed"].append({"field": "facts", "value": fct[:120], "why": f'it contains "{ph}", which your prompt says must not be claimed'})
                    else:
                        keep.append(fct)
                facts = keep
    keep_f = []
    for fct in facts:
        if is_meta(fct):
            rep["removed"].append({"field": "facts", "value": fct[:120], "why": "this is an instruction about how to build the email, not something the email says"})
        else:
            keep_f.append(fct)
    facts = keep_f
    must = [m for m in must if not re.fullmatch(r"[a-z]+", m)]
    # keep only the model's visual sentences that rest on the person's words; the rest is the model's own invention
    vis_src = _text(g("visual_direction"))
    vis_keep = []
    for part in [x.strip() for x in re.split(r"(?<=[.;])\s+|\n", vis_src) if x.strip()]:
        if grounded(part, src_n, src_w, 0.6):
            vis_keep.append(part)
        else:
            rep["removed"].append({"field": "visual direction", "value": part[:120], "why": "the model added this look; you did not ask for it"})
    visual = " ".join(vis_keep)
    form = {"brand": s("brand"), "brand_description": s("brand_description"), "industry": s("industry"), "audience": s("audience"), "goal": s("goal"),
            "tone": s("tone"), "facts": facts, "must_include": must, "cta_label": s("cta_label"), "cta_url": cta_url,
            "visual_brief": visual, "footer_company": s("footer_company") or s("brand"), "footer_address": address, "unsubscribe_url": unsub}
    b = B.from_form(form)
    b["prohibited"] = prohibited
    b["id"] = "chat-" + str(int(time.time()))[-7:]
    if not b["visual_brief"] or b["visual_brief"] == "Clean and modern.":
        b["visual_brief"] = ""
    # ledger: trace every concrete token of the prompt into the brief
    flat = _flat(b)
    recovered_visual = []
    for kind, tok in source_tokens(text):
        t = _norm(tok)
        if kind == "link":
            where = "button or footer link" if t in flat else None
            if where:
                rep["ledger"].append({"kind": kind, "token": tok, "status": "kept", "where": where})
            else:
                rep["ledger"].append({"kind": kind, "token": tok, "status": "unplaced", "where": "a link in your prompt was not matched to the button or footer"})
            continue
        if kind == "email":
            rep["ledger"].append({"kind": kind, "token": tok, "status": "kept" if t in flat else "unplaced", "where": "brief" if t in flat else "not used (emails are not placed in the email body)"})
            continue
        if kind in ("date", "amount", "percentage") and t not in _norm(" ".join(b["facts"])):
            # the validator checks dates and amounts against the facts, so a date that only sits in the goal is not enough
            sent = _sentence_with(text, tok)
            clause = _window(sent or text, tok)
            if kind == "date" and clause:
                tail = re.match(r"\s*((?:at|from|starting at|beginning at)\s+[^.;,]{3,40})", (sent or text)[(sent or text).lower().find(tok.lower()) + len(tok):])
                clause = "Date and time: " + tok + (" " + tail.group(1).strip() if tail else "")
            if clause and clause not in " ".join(b["facts"]):
                b["facts"].append(clause if clause[-1] in ".!?" else clause + ".")
            if kind != "percentage" and tok not in b["must_include"] and _norm(tok) in src_n:
                b["must_include"].append(tok)
            rep["ledger"].append({"kind": kind, "token": tok, "status": "recovered", "where": "added to the facts from your own words, so it can be checked in the email"})
            continue
        if t in flat:
            rep["ledger"].append({"kind": kind, "token": tok, "status": "kept", "where": "visual direction" if t in _norm(b["visual_brief"]) else "brief"})
            continue
        sent = _sentence_with(text, tok)
        if kind in ("colour", "style", "font"):
            if sent and sent not in recovered_visual:
                recovered_visual.append(sent)
            rep["ledger"].append({"kind": kind, "token": tok, "status": "recovered", "where": "added to the visual direction from your sentence"})
        elif kind in ("date", "amount", "percentage", "quoted wording") and sent and not is_instruction(sent) and not is_creative(sent) and not is_meta(sent):
            if sent not in " ".join(b["facts"]):
                b["facts"].append(sent if sent[-1] in ".!?" else sent + ".")
            if kind != "percentage" and tok not in b["must_include"] and _norm(tok) in src_n:
                b["must_include"].append(tok)
            rep["ledger"].append({"kind": kind, "token": tok, "status": "recovered", "where": "added to the facts from your sentence"})
        else:
            rep["ledger"].append({"kind": kind, "token": tok, "status": "unplaced", "where": "could not be placed"})
    if recovered_visual:
        b["visual_brief"] = (b["visual_brief"] + " " + " ".join(recovered_visual)).strip()
    if len(b["visual_brief"]) > 900:
        b["visual_brief"] = b["visual_brief"][:900].rsplit(" ", 1)[0]
        rep["ledger"].append({"kind": "length", "token": "visual direction", "status": "trimmed", "where": "kept the first 900 characters of the visual direction"})
    if not b["visual_brief"]:
        b["visual_brief"] = "Clean and modern."
        rep["inferred"].append({"field": "visual direction", "value": "Clean and modern.", "why": "your prompt gave no look and feel"})
    # must_include has to be traceable to a fact (the validators require it)
    ft = _norm(" ".join(b["facts"]) + " " + b["cta"]["label"] + " " + b["brand"])
    for m in list(b["must_include"]):
        if _norm(m) not in ft:
            sent = _sentence_with(text, m)
            if sent and not is_instruction(sent) and not is_creative(sent) and not is_meta(sent):
                b["facts"].append(sent if sent[-1] in ".!?" else sent + ".")
            else:
                b["must_include"].remove(m)
    b["must_include"] = [m for m in b["must_include"] if not re.fullmatch(r"[a-z]+", m)]   # a bare lowercase word is a theme the person mentioned, not wording the email must contain
    # a product name that carries a version ("Northwind Identity 4.0") is part of the name, so its number must be usable in the email
    fts = _norm(" ".join(b["facts"]))
    for mv in re.finditer(r"\b((?:[A-Z][A-Za-z0-9&]*\s){1,3}v?\d+(?:\.\d+)+)\b", text):
        name = mv.group(1)
        if _norm(name) not in fts and not is_instruction(name):
            b["facts"].append(f"The release is named {name}.")
            rep["ledger"].append({"kind": "product", "token": name, "status": "recovered", "where": "your product name carries a version number, so it was added to the facts"})
            fts += " " + _norm(name)
    # benefits the person listed in brackets ("three concrete benefits (a close checklist that tracks itself, ...)") are claims the email must be able to make
    for ml in re.finditer(r"\b(?:benefits?|features?|capabilities|points?|reasons?|highlights?|things)\s*\(([^()]{8,300})\)", text, re.I):
        for item in re.split(r"\s*(?:,|;|\band\b)\s*", ml.group(1)):
            item = item.strip(" .")
            if len(item.split()) >= 2 and _norm(item) not in _norm(" ".join(b["facts"])) and not is_instruction(item):
                b["facts"].append(item[0].upper() + item[1:] + ".")
                rep["ledger"].append({"kind": "fact", "token": item[:70], "status": "recovered", "where": "a benefit you listed in brackets was added to the facts"})
    # required fields: infer when reasonable, otherwise ask
    if not b["brand"]:
        rep["questions"].append("Which brand or company is this email from?")
    if not b["audience"]:
        b["audience"] = "Business decision makers"
        rep["inferred"].append({"field": "audience", "value": b["audience"], "why": "your prompt did not name the audience"})
    if not b["goal"]:
        b["goal"] = "Inform the reader and invite one clear next step"
        rep["inferred"].append({"field": "goal", "value": b["goal"], "why": "your prompt did not state a goal"})
    if not b["facts"]:
        rep["questions"].append("What should the email say? I found no facts to use, and I will not invent any.")
    if not b["cta"]["label"]:
        b["cta"]["label"] = "Learn more"
        rep["inferred"].append({"field": "button label", "value": "Learn more", "why": "your prompt did not name the button"})
    PH = {"cta_url": "https://example.com/replace-this-link", "footer_address": "[Company address to be added]", "unsubscribe_url": "https://example.com/unsubscribe"}
    asks = {"cta_url": ("What link should the button go to?", b["cta"]["url"]), "footer_address": ("What postal address goes in the footer?", b["footer"]["address"]),
            "unsubscribe_url": ("What is the unsubscribe link?", b["footer"]["unsubscribe_url"])}
    for k, (q, val) in asks.items():
        if val:
            continue
        if allow_placeholders:
            if k == "cta_url":
                b["cta"]["url"] = PH[k]
            elif k == "footer_address":
                b["footer"]["address"] = PH[k]
            else:
                b["footer"]["unsubscribe_url"] = PH[k]
            rep["placeholders"].append({"field": k, "value": PH[k]})
        else:
            rep["questions"].append(q)
    if not b["footer"]["company"]:
        b["footer"]["company"] = b["brand"]
    b = B.complete(b)
    rep["not_stated_by_model"] = lines("not_stated")
    return b, rep


class Interpreter:
    """Runs the interpretation on the untuned Ministral (instruction following intact). The specialized adapter stays reserved for design."""

    def __init__(self, engine):
        self.engine = engine

    def run(self, text, allow_placeholders=False, progress=None, max_tokens=1400):
        P = progress or (lambda *_: None)
        self.engine.use("base")
        P("Reading your prompt with the model")
        prompt = build_prompt(text)
        be = self.engine.backend
        if hasattr(be, "ensure_prefix"):
            try:
                be.ensure_prefix("interpret-" + PROMPT_VERSION, [build_prompt("alpha request one"), build_prompt("beta something else entirely")])
            except Exception:  # noqa  (a cache problem must never block a request)
                pass
        out, m = self.engine.backend.gen([{"role": "user", "content": prompt}], temp=0.0, max_tokens=max_tokens)
        raw, err = lenient_json(out)
        info = {"model": config.BASE_REPO, "revision": config.BASE_REVISION, "adapter": None, "prompt_version": PROMPT_VERSION, "seconds": m["seconds"],
                "generation_tokens": m["generation_tokens"], "prompt_tokens": m.get("prompt_tokens"), "prompt_tps": m.get("prompt_tps"), "generation_tps": m.get("generation_tps"),
                "raw_output": out, "json_error": err, "attempts": 1}
        if err:
            P("The model's answer was not valid JSON; asking once more")
            out2, m2 = self.engine.backend.gen([{"role": "user", "content": prompt}, {"role": "assistant", "content": out},
                                                {"role": "user", "content": "That was not valid JSON (" + err + "). Return the complete JSON object only."}], temp=0.0, max_tokens=max_tokens)
            raw, err = lenient_json(out2)
            info.update({"seconds": round(info["seconds"] + m2["seconds"], 1), "raw_output_retry": out2, "json_error": err, "attempts": 2})
        if err or not isinstance(raw, dict):
            raise RuntimeError("The model could not turn this prompt into a brief (" + (err or "no object") + "). Try shortening it or use the structured form.")
        P("Checking the interpretation against your original words")
        brief, rep = build_brief(raw, text, allow_placeholders)
        return {"brief": brief, "report": rep, "model_json": raw, "info": info, "source_prompt": text}


# ---------------- conversational revision ----------------
PLAN_SCHEMA = """{
 "scope": "email" | "subject" | "preheader" | "section" | "cta" | "directions",
 "section_number": 1-based number of the section to change, or null,
 "visual_change": "new look, colour, layout or hero direction, in the person's words, or empty",
 "tone_change": "new tone, or empty",
 "add_facts": ["new claims the person supplied, copied exactly"],
 "remove_facts": ["claims the person wants removed, copied from the current facts"],
 "cta_label": "the new button text when the person gives it or clearly implies it, else empty",
 "rewrite_note": "what to change in the text, in the person's words"
}"""


def outline(spec):
    rows = [f"subject: {spec.get('subject', '')}", f"preheader: {spec.get('preheader', '')}"]
    for i, s in enumerate(spec.get("sections", []), 1):
        t = s.get("type")
        h = s.get("headline") or s.get("heading") or s.get("text") or ""
        rows.append(f"section {i}: {t}{' / ' + s['variant'] if s.get('variant') else ''}: {str(h)[:90]}")
    return "\n".join(rows)


def build_plan_prompt(brief, spec, instruction):
    return f"""A person is revising a marketing email through conversation. Decide what their latest message changes. Return ONLY one JSON object.

Current email outline:
{outline(spec)}

Current look: {brief.get('visual_brief')}
Current tone: {brief.get('tone')}
Current facts:
{chr(10).join('- ' + f for f in brief.get('facts', []))}

Scope rules: "subject" or "preheader" when only that line changes; "section" when one named part (hero, headline, a section number, the button area) changes; "cta" when only the button text changes; "directions" when the person asks for several different options, versions or creative directions; "email" for anything about the overall look, colours, tone, layout, length, audience or several parts, including making it more sophisticated, more enterprise, or like a named company's emails.
Copy new facts exactly as the person wrote them. Never invent facts.

Structure:
{PLAN_SCHEMA}

LATEST MESSAGE:
{instruction.strip()}

JSON:"""


DIRECTIONS_RE = re.compile(r"\b(?:two|three|four|\d+|several|a few|some|multiple)\s+(?:\w+\s+){0,2}?(?:different|distinct|alternative|separate)\s+(?:\w+\s+)?(?:creative\s+)?(?:directions?|options?|versions?|concepts?|looks?|designs?|takes?)\b|\b(?:alternative|different)\s+(?:creative\s+)?directions\b", re.I)


def plan_revision(engine, brief, spec, instruction, progress=None):
    P = progress or (lambda *_: None)
    if DIRECTIONS_RE.search(instruction):
        # a request for several different directions is recognised from the words themselves, so it cannot be lost to an unreadable plan
        return ({"scope": "directions", "section_number": None, "visual_change": "", "tone_change": "", "add_facts": [], "remove_facts": [], "cta_label": "", "rewrite_note": instruction.strip()},
                {"raw_output": "", "seconds": 0.0, "note": "recognised from your words: a request for several directions", "model": config.BASE_REPO, "adapter": None})
    engine.use("base")
    P("Working out what to change")
    out, m = engine.backend.gen([{"role": "user", "content": build_plan_prompt(brief, spec, instruction)}], temp=0.0, max_tokens=500)
    raw, err = lenient_json(out)
    plan = {"scope": "email", "section_number": None, "visual_change": "", "tone_change": "", "add_facts": [], "remove_facts": [], "cta_label": "", "rewrite_note": instruction.strip()}
    note = None
    if isinstance(raw, dict):
        for k in plan:
            if k in raw and raw[k] not in (None,):
                plan[k] = raw[k]
    else:
        note = "The model's plan was not readable, so the whole email is being revised from your message."
    if plan["scope"] not in ("email", "subject", "preheader", "section", "cta", "directions"):
        plan["scope"] = "email"
    n = len(spec.get("sections", []))
    try:
        plan["section_number"] = int(plan["section_number"]) if plan["section_number"] not in (None, "", "null") else None
    except Exception:
        plan["section_number"] = None
    if plan["scope"] == "section" and not (plan["section_number"] and 1 <= plan["section_number"] <= n):
        plan["scope"] = "email"
        note = (note or "") + " The section you meant was unclear, so the whole email is being revised."
    for k in ("add_facts", "remove_facts"):
        plan[k] = [str(x).strip() for x in plan[k] if str(x).strip()] if isinstance(plan[k], list) else []
    # facts the person supplies must be in their message; facts to remove must be current facts
    plan["cta_label"] = str(plan.get("cta_label") or "").strip().strip("\"'")
    if plan["cta_label"] and _norm(plan["cta_label"]) not in _norm(instruction):
        plan["cta_label"] = ""  # a button label must come from the person's own words, otherwise it is written afterwards
    inst_n = _norm(instruction)
    keep = []
    for f in plan["add_facts"]:
        (keep.append(f) if grounded(f, inst_n, _words(instruction)) else None)
    plan["add_facts"] = keep
    cur = {_norm(f): f for f in brief.get("facts", [])}
    plan["remove_facts"] = [cur[_norm(f)] for f in plan["remove_facts"] if _norm(f) in cur]
    return plan, {"raw_output": out, "seconds": m["seconds"], "note": note, "model": config.BASE_REPO, "adapter": None}


def revise_brief(brief, plan, instruction):
    """New brief for a whole-email revision. The latest instruction is appended and stated to take precedence; earlier direction is kept."""
    b = json.loads(json.dumps(brief))
    new_hex = HEX_RE.findall(instruction)
    if new_hex:
        # colours the person gives now replace the earlier ones, otherwise the old palette is applied again on the next revision
        b["visual_brief"] = re.sub(r"\s{2,}", " ", HEX_RE.sub("", b["visual_brief"])).strip()
        vc = str(plan.get("visual_change") or "")
        if not all(h.lower() in vc.lower() for h in new_hex):
            plan = dict(plan, visual_change=(vc + " " + instruction.strip()[:300]).strip())
    if plan.get("visual_change"):
        b["visual_brief"] = (b["visual_brief"] + " REVISION (overrides earlier direction where they conflict): " + plan["visual_change"]).strip()
    elif plan["scope"] == "email":
        b["visual_brief"] = (b["visual_brief"] + " REVISION: " + instruction.strip()[:300]).strip()
    if plan.get("tone_change"):
        b["tone"] = str(plan["tone_change"])
    pinned = {_norm(x) for x in b.get("pinned", [])}  # wording the person set earlier is never removed by a later revision
    for f in plan.get("remove_facts", []):
        if any(pn and pn in _norm(f) for pn in pinned):
            continue
        b["facts"] = [x for x in b["facts"] if x != f]
        b["must_include"] = [m for m in b["must_include"] if _norm(m) not in _norm(f)]
    for f in plan.get("add_facts", []):
        b["facts"].append(f if f[-1] in ".!?" else f + ".")
    if len(b["visual_brief"]) > 1200:
        b["visual_brief"] = b["visual_brief"][-1200:]
    b["id"] = brief.get("id", "chat") + "-r"
    return b


DIRECTION_SEEDS = ["a restrained, editorial direction led by typography", "a bold, high contrast, dramatic direction", "a bright, structured, product-led direction"]


def propose_directions(engine, brief, instruction, n=3, progress=None):
    """The untuned base model writes n distinct creative directions (look and tone) for the same campaign."""
    P = progress or (lambda *_: None)
    engine.use("base")
    P("Writing three different creative directions")
    prompt = f"""A marketing email needs {n} substantially different creative directions for the same campaign. Return ONLY a JSON list of {n} objects, each {{"name": "2 to 4 words", "look": "one or two sentences on palette, hero treatment, typography and layout", "tone": "a few words"}}.
Make them genuinely different from each other in colour, layout and mood. Suggested spread: {'; '.join(DIRECTION_SEEDS[:n])}.
Use only visual and tonal choices. Do not mention any facts, numbers, names, links or claims. Keep it suitable for {brief.get('audience', 'the audience')}.
Current look: {brief.get('visual_brief')}
The person said: {instruction.strip()}

JSON:"""
    out, m = engine.backend.gen([{"role": "user", "content": prompt}], temp=0.0, max_tokens=600)
    raw = None
    try:
        t = re.sub(r"^```(?:json)?\s*|\s*```$", "", out.strip(), flags=re.I)
        raw = json.loads(t[t.index("["):t.rindex("]") + 1])
    except Exception:  # noqa
        lj, _e = lenient_json(out)
        raw = next((v for v in lj.values() if isinstance(v, list)), None) if isinstance(lj, dict) else None
    ds = []
    if isinstance(raw, list):
        for x in raw:
            if isinstance(x, dict) and str(x.get("look", "")).strip():
                ds.append({"name": str(x.get("name") or f"Direction {len(ds) + 1}")[:40].strip(), "look": str(x["look"]).strip()[:400], "tone": str(x.get("tone", ""))[:60]})
    note = None
    k = 0
    while len(ds) < n:
        ds.append({"name": ["Editorial", "Dramatic", "Product-led"][k % 3], "look": DIRECTION_SEEDS[k % 3].capitalize() + ".", "tone": ""})
        note = "The model's directions were not readable, so standard starting points were used."
        k += 1
    return ds[:n], note

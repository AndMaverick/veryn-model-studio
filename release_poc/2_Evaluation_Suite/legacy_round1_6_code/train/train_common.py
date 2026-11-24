"""Authoring helpers for the original training set. Briefs and specs here are written from scratch for training; no archived emails are used.
Brands and facts are fictional and must not overlap the held-out benchmark (checked by build_dataset.py)."""
import re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "bench"))
from bench_common import brief as _brief


def T(primary, accent, page="light", surface="white", font="sans", density="comfortable", corners="soft", button="solid", align="left"):
    return {"primary": primary, "accent": accent, "page": page, "surface": surface, "font": font, "density": density, "corners": corners, "button": button, "align": align}


def S(pattern, subject, preheader, theme, sections, cta, cta2=None):
    c = {"primary": cta}
    if cta2:
        c["secondary"] = cta2
    return {"pattern": pattern, "subject": subject, "preheader": preheader, "theme": theme, "sections": sections, "cta": c}


def _d(**k):
    return {a: b for a, b in k.items() if b not in (None, "", [], False) or a in ("featured",)}


def hero(variant, headline, sub=None, eyebrow=None, bg=None, stat=None, button=False):
    return _d(type="hero", variant=variant, headline=headline, sub=sub, eyebrow=eyebrow, bg=bg, stat=stat, button=button)


def text(body, heading=None, bg=None):
    return _d(type="text", heading=heading, body=body, bg=bg)


def it(title, body=None, label=None, link=None, visual=None):
    return _d(title=title, body=body, label=label, link=link, visual=visual)


def cards(items, cols=3, heading=None, bg=None):
    return _d(type="cards", heading=heading, cols=cols, items=items, bg=bg)


def alt(items, bg=None):
    return _d(type="alternating", items=items, bg=bg)


def stats(items, heading=None, bg=None):
    return _d(type="stats", heading=heading, items=[{"value": v, "label": l} for v, l in items], bg=bg)


def quote(t, who, bg=None):
    return _d(type="quote", text=t, who=who, bg=bg)


def event(date, time, zones=None, format=None, speaker=None, agenda=None, bg=None):
    return _d(type="event", date=date, time=time, zones=zones, format=format, speaker=speaker, agenda=agenda, bg=bg)


def pricing(items, footnote=None, bg=None):
    return _d(type="pricing", items=[_d(name=n, price=p, note=no, featured=f) for n, p, no, f in items], footnote=footnote, bg=bg)


def offer(value, label=None, note=None, deadline=None, bg=None):
    return _d(type="offer", value=value, label=label, note=note, deadline=deadline, bg=bg)


def steps(items, heading=None, bg=None):
    return _d(type="steps", heading=heading, items=[_d(title=t, body=b) for t, b in items], bg=bg)


def lst(items, heading=None, bg=None):
    return _d(type="list", heading=heading, items=items, bg=bg)


def callout(t, tone="info", bg=None):
    return _d(type="callout", tone=tone, text=t, bg=bg)


def mock(kind, title, rows, bg=None):
    return _d(type="mock", kind=kind, title=title, rows=[_d(label=l, state=s) for l, s in rows], bg=bg)


def cta(variant="button", headline=None, secondary=False, bg=None):
    return _d(type="cta", variant=variant, headline=headline, secondary=secondary, bg=bg)


def fine(t, bg=None):
    return _d(type="fine", text=t, bg=bg)


def ex(id, pattern, brand, desc, industry, audience, goal, tone, facts, must, prohibited, cta_, visual, tags, spec, links=None, secondary=None, missing=None, split="train"):
    b = _brief(id, pattern, brand, desc, industry, audience, goal, tone, facts, must, prohibited, cta_, visual, tags, links=links, secondary=secondary, missing=missing)
    b["split"] = split
    return {"id": id, "split": split, "brief": b, "spec": spec}


def P(claim, phrases):
    return (claim, phrases.split(","))

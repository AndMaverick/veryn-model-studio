"""Spec10 = spec9 plus two logged, mechanical layout/format normalizations (no facts or claims are added or removed):
1. cards.cols outside {2,3} is set to the nearest valid column count for the number of items.
2. a pattern name that is a plain synonym of one of the six (e.g. launch -> announcement) is mapped to it.
3. a one or two digit stat (1..12) whose spelled-out number appears in the facts (and the digit does not) is written as that word, e.g. '5' -> 'Five'."""
import re
import email_spec9 as S9
from email_spec9 import *  # noqa

WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve"}


def _facts_text(brief):
    return " ".join(brief.get("facts", [])) + " " + brief.get("cta", {}).get("label", "")


PATTERN_ALIASES = {"launch": "announcement", "product": "announcement", "release": "announcement", "news": "announcement", "feature": "announcement",
                   "update": "notice", "policy": "notice", "change": "notice", "alert": "notice", "account": "notice",
                   "digest": "roundup", "newsletter": "roundup", "recap": "roundup", "summary": "roundup", "list": "roundup",
                   "webinar": "event", "conference": "event", "meetup": "event", "invitation": "event", "invite": "event",
                   "onboarding": "lifecycle", "welcome": "lifecycle", "nurture": "lifecycle", "renewal": "lifecycle", "reminder": "lifecycle",
                   "sale": "promo", "offer": "promo", "discount": "promo", "promotion": "promo", "deal": "promo"}


def normalize(spec, brief=None):
    spec, repairs = S9.normalize(spec, brief)
    if isinstance(spec, dict) and isinstance(spec.get("pattern"), str) and spec["pattern"].strip().lower() in PATTERN_ALIASES:
        a = PATTERN_ALIASES[spec["pattern"].strip().lower()]; repairs.append("format: pattern '%s' mapped to '%s'" % (spec["pattern"], a)); spec["pattern"] = a
    if isinstance(spec, dict) and isinstance(spec.get("sections"), list):
        for sec in spec["sections"]:
            if isinstance(sec, dict) and sec.get("type") == "cards" and sec.get("cols") not in (2, 3):
                n = len(sec.get("items", []) or [])
                sec["cols"] = 3 if n % 3 == 0 and n else 2
                repairs.append("layout: cards.cols set to %d for %d items" % (sec["cols"], n))
    if isinstance(spec, dict) and brief is not None:
        ft = _facts_text(brief)

        def walk(o):
            if isinstance(o, dict):
                for k, v in list(o.items()):
                    if k in ("value", "stat") and isinstance(v, str) and re.fullmatch(r"\d{1,2}", v.strip()):
                        d = int(v.strip()); w = WORDS.get(d)
                        if w and re.search(r"\b" + w + r"\b", ft, re.I) and not re.search(r"(?<![\d,.])" + str(d) + r"(?![\d,])", ft):
                            o[k] = w.capitalize(); repairs.append("format: stat '%s' written as '%s' (as in the facts)" % (v.strip(), w.capitalize()))
                    else:
                        walk(v)
            elif isinstance(o, list):
                for x in o: walk(x)
        walk(spec)
    return spec, sorted(set(repairs))

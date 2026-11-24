"""Spec v7 = spec6 + expressive typography on heroes: scale ("standard" | "display") and em_style ("italic" | "underline" | "color").
Both optional, so every spec6 spec stays valid."""
import email_spec6 as S6
from email_spec6 import *  # noqa
from email_spec6 import _SKIP_KEYS, _DROP

SCALES = ["standard", "display"]
EM_STYLES = ["italic", "underline", "color"]
_DROP.update({"scale", "em_style"}); _SKIP_KEYS.update({"scale", "em_style"})
SCHEMA_TEXT = S6.SCHEMA_TEXT.replace('"headline_em":"words inside the headline to emphasize",', '"headline_em":"words inside the headline to emphasize","em_style":"italic"|"underline"|"color","scale":"standard"|"display",')
assert SCHEMA_TEXT != S6.SCHEMA_TEXT
SCHEMA_TEXT += '\nTYPOGRAPHY: scale "display" makes the hero headline very large; use it only when the headline is short and the moment deserves poster-scale type. em_style picks how headline_em is emphasized (italic is the default). Restraint is a valid choice: many emails need neither.'
_cs6, _cf6 = S6.check_schema, S6.check_facts


def check_schema(spec, brief):
    e = _cs6(spec, brief)
    if isinstance(spec, dict):
        for i, s in enumerate(spec.get("sections", []) or []):
            if isinstance(s, dict) and s.get("type") == "hero":
                p = f"sections[{i}]"
                if s.get("scale") is not None and s["scale"] not in SCALES: e.append(f"{p}.scale must be one of {SCALES}")
                if s.get("em_style") is not None and s["em_style"] not in EM_STYLES: e.append(f"{p}.em_style must be one of {EM_STYLES}")
                if s.get("em_style") and not s.get("headline_em"): e.append(f"{p}.em_style needs headline_em")
                if s.get("scale") == "display" and len(str(s.get("headline", ""))) > 48: e.append(f"{p}.scale display needs a headline of at most 48 characters")
    return e


check_facts = _cf6

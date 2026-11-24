"""Spec v8 = spec7 + the renderer-10 design range: hero variants stage / type / stat2 and art styles mesh, riso, contour, bauhaus, glass, aurora, ribbons, orbit.
All additions are optional values of existing fields, so every spec7 spec stays valid."""
import email_spec7 as S7
import email_spec6 as S6
from email_spec7 import *  # noqa

NEW_HERO = ["stage", "type", "stat2"]
NEW_ART = ["mesh", "riso", "contour", "bauhaus", "glass", "aurora", "ribbons", "orbit"]
for _v in NEW_HERO:
    if _v not in S6.HERO_VARIANTS: S6.HERO_VARIANTS.append(_v)
for _a in NEW_ART:
    if _a not in S6.ART_KINDS: S6.ART_KINDS.append(_a)
SCHEMA_TEXT = S7.SCHEMA_TEXT.replace('|"poster"|"split"|"framed"|"scene"', '|"poster"|"split"|"framed"|"scene"|"stage"|"type"|"stat2"')
SCHEMA_TEXT = SCHEMA_TEXT.replace("sunburst, skyline, mosaic, petals, network, stripes", "sunburst, skyline, mosaic, petals, network, stripes, mesh, riso, contour, bauhaus, glass, aurora, ribbons, orbit")
assert SCHEMA_TEXT != S7.SCHEMA_TEXT and '"stage"' in SCHEMA_TEXT and "aurora" in SCHEMA_TEXT
SCHEMA_TEXT += ('\nHERO COMPOSITIONS: "stage" sets the headline over full-bleed layered art (needs image.art); "type" is a typographic poster with no art; '
                '"stat2" sets a monumental numeral (needs stat.value, copied from the facts) over layered art.')
_cs7, _cf7 = S7.check_schema, S7.check_facts


def check_schema(spec, brief):
    e = _cs7(spec, brief)
    if isinstance(spec, dict):
        for i, s in enumerate(spec.get("sections", []) or []):
            if isinstance(s, dict) and s.get("type") == "hero":
                p = f"sections[{i}]"
                if s.get("variant") == "stage" and not s.get("image"): e.append(f"{p}.image is required for variant stage")
                if s.get("variant") == "stat2" and not (isinstance(s.get("stat"), dict) and s["stat"].get("value")): e.append(f"{p}.stat.value is required for variant stat2")
    return e


check_facts = _cf7

"""Spec v9 = spec8 + hero variant "mark" and art styles slices, shapes, collage, glyph, tiles8, interface, pixels, scene."""
import email_spec8 as S8
import email_spec6 as S6
from email_spec8 import *  # noqa

NEW_HERO9 = ["mark"]
NEW_ART9 = ["interface", "pixels", "scene", "slices", "shapes", "collage", "glyph", "tiles8"]
for _v in NEW_HERO9:
    if _v not in S6.HERO_VARIANTS: S6.HERO_VARIANTS.append(_v)
for _a in NEW_ART9:
    if _a not in S6.ART_KINDS: S6.ART_KINDS.append(_a)
SCHEMA_TEXT = S8.SCHEMA_TEXT.replace('|"stage"|"type"|"stat2"', '|"stage"|"type"|"stat2"|"mark"')
SCHEMA_TEXT = SCHEMA_TEXT.replace("aurora, ribbons, orbit", "aurora, ribbons, orbit, interface, pixels, scene, slices, shapes, collage, glyph, tiles8")
assert '"mark"' in SCHEMA_TEXT and "tiles8" in SCHEMA_TEXT
SCHEMA_TEXT += ('\nMORE ART: interface = product window with chart; scene = illustrated landscape with balloons; shapes/collage = flat geometric compositions; '
                'slices = angled ribbon panels; glyph = code-glyph texture; tiles8 = portrait and card mosaic; pixels = pixel grid. '
                '"mark" sets the headline as a monumental uppercase wordmark over bold art (needs image.art).')
_cs8 = S8.check_schema


def check_schema(spec, brief):
    e = _cs8(spec, brief)
    if isinstance(spec, dict):
        for i, s in enumerate(spec.get("sections", []) or []):
            if isinstance(s, dict) and s.get("type") == "hero" and s.get("variant") == "mark" and not s.get("image"):
                e.append(f"sections[{i}].image is required for variant mark")
    return e

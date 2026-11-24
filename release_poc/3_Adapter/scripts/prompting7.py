"""Prompt builder for spec7 (creative judgment). Same as prompting2 (v3) plus: an AVAILABLE ASSETS block when the brief lists assets, the spec6 schema, and one rule line.
The creative knowledge is meant to come from training, so the prompt only states what the fields are and what is allowed."""
import json
import prompting2 as P2
from email_spec7 import SCHEMA_TEXT

PROMPT_VERSION = "v7_judgment"

EXTRA_RULES = """- Decide how much visual drama this message deserves from its tone, audience and stakes: some emails call for poster-scale type, a bold hero and decoration, others for calm and text. Both are good design when chosen on purpose.
- Image slots, shapes, edges, badges, portraits, logos and tiles are design choices: use them when they serve this message and brand, and keep restraint when they do not.
- An image "art" value must be an asset id listed under Available assets or one of the listed art styles. Names, titles and badge text must be copied from the facts."""


def render_assets(b):
    a = b.get("assets") or []
    if not a:
        return ""
    lines = "\n".join(f'- {x["id"]} ({x.get("kind", "photo")}): {x.get("description", "")}' for x in a)
    return f"\n\nAvailable assets (reference by id; do not invent others):\n{lines}"


def build_prompt(b, condition, example=False):
    give = condition == "A"
    choose = "" if give else "\n" + P2.PATTERN_GUIDE + '\nChoose the pattern that best fits the brief and set "pattern" accordingly.\n'
    guide = P2.PATTERN_GUIDE + "\n" if give else ""
    rules = P2.RULES + "\n" + EXTRA_RULES
    return f"""You are a senior B2B email marketer and designer. Plan ONE marketing email as a JSON specification. A separate program renders it to HTML, so do not write HTML.

{P2.render_brief(b, give)}{render_assets(b)}
{choose}
{guide}{rules}

Return ONLY one JSON object with this structure:
{SCHEMA_TEXT}
"""

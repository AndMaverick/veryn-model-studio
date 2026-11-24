"""Prompt builder for spec v2 generation. Shared by generation, dataset building and training so prompts are identical everywhere."""
import json
from email_spec2 import SCHEMA_TEXT

PROMPT_VERSION = "v3"
PATTERN_GUIDE = """Campaign patterns and typical compositions (you may adapt them):
- notice: account or policy change. Calm and text-led. Often: hero(minimal or text), pricing or list, callout, text. Neutral palette. No hype.
- announcement: new feature or news. Often: hero(band, banner or stat), cards or alternating, callout, cta. One confident brand color.
- roundup: several items, each with its own link. Often: hero(text), cards or list, optional stats. Compact and scannable.
- event: webinar, conference, workshop. Often: hero(stat or band), event panel with date, time and time zones, agenda, callout. Date block is the focus.
- lifecycle: onboarding, nudge, renewal, receipt. Often: hero(text), mock or steps, callout. Friendly, specific next steps.
- promo: offer or sale. Often: hero, offer block with the deal and deadline, list of terms, fine print. Only claim what the facts say."""

RULES = """RULES
- Use ONLY the facts. Never invent numbers, prices, discounts, dates, names, quotes, customers, results, features, plans, trials or guarantees.
- Every item under "Required details" must appear in the email exactly as written.
- Never make any claim listed under "Do not claim". Do not state anything listed under "Not provided".
- No urgency wording unless the facts contain a real deadline. No exclamation marks, no emoji, no markdown, no [brackets], no URLs in text.
- Link labels (the "link" field of items) may only be taken from "Available link labels". Do not invent links.
- Only add a quote, stats or pricing section if the facts contain that material verbatim.
- Choose sections and an order that fit the campaign. Keep restraint where the facts are thin; do not pad with filler.
- Choose theme colors that fit this brand and the visual brief. Make design choices on purpose: vary section types, backgrounds and hero style to suit the message.
- Subject 35-60 characters; preheader 40-100 characters and adds information the subject does not."""


def render_brief(b, give_pattern):
    facts = "\n".join(f"- {f}" for f in b["facts"])
    req = "\n".join(f"- {m}" for m in b.get("must_include", []))
    dont = "\n".join(f"- {p['claim']} (for example: {', '.join(p['phrases'][:3])})" for p in b.get("prohibited", [])) or "- (none listed)"
    miss = "\n".join(f"- {m}" for m in b.get("missing_info", [])) or "- (nothing flagged)"
    labels = [l["label"] for l in b.get("block_links", []) or []]
    labels = labels + [b["cta"]["label"]] + ([b["secondary_cta"]["label"]] if b.get("secondary_cta") else [])
    pat = f"Campaign pattern (fixed): {b['pattern']}\n" if give_pattern else ""
    sec = f'\nSecondary call to action label: "{b["secondary_cta"]["label"]}"' if b.get("secondary_cta") else ""
    return f"""BRIEF
Brand: {b['brand']} ({b['brand_description']})
Audience: {b['audience']}
Goal: {b['goal']}
Tone: {b['tone']}
{pat}Visual brief: {b['visual_brief']}

FACTS
{facts}

Required details (must appear exactly as written):
{req}

Do not claim:
{dont}

Not provided (do not state or guess):
{miss}

Primary call to action label: "{b['cta']['label']}"{sec}
Available link labels: {"; ".join(labels)}"""


def build_prompt(b, condition, example=True):
    give = condition == "A"
    choose = "" if give else "\n" + PATTERN_GUIDE + '\nChoose the pattern that best fits the brief and set "pattern" accordingly.\n'
    guide = PATTERN_GUIDE + "\n" if give else ""
    ex = EXAMPLE if example else ""
    return f"""You are a senior B2B email marketer and designer. Plan ONE marketing email as a JSON specification. A separate program renders it to HTML, so do not write HTML.

{render_brief(b, give)}
{choose}
{guide}{RULES}

Return ONLY one JSON object with this structure:
{SCHEMA_TEXT}
{ex}"""


EXAMPLE = """
EXAMPLE of a good result for a different brief (a fictional roundup). Follow its discipline and structure, not its content:
{"pattern":"roundup","subject":"Three guides for your Q4 planning","preheader":"A checklist, a template and a short explainer, each a few minutes to read.",
 "theme":{"primary":"#14532d","accent":"#facc15","page":"warm","surface":"white","font":"serif_headline","density":"comfortable","corners":"soft","button":"solid","align":"left"},
 "sections":[{"type":"hero","variant":"text","eyebrow":"Q4 reading list","headline":"Three short guides worth your time","sub":"Pick the one that matches where you are."},
  {"type":"cards","cols":3,"items":[{"label":"Checklist","title":"Quarter-end close","body":"A one-page list of what to check.","link":"Get the checklist"},{"label":"Template","title":"Headcount plan","body":"A simple sheet to start from.","link":"Get the template"},{"label":"Explainer","title":"Reading a forecast","body":"Five minutes, no jargon.","link":"Read the explainer"}]},
  {"type":"callout","tone":"info","text":"All three are free to read in your browser."}],
 "cta":{"primary":"Browse all guides"}}
"""

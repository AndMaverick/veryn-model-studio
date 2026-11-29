"""TEST ONLY fixtures for the conversation tests. The prompt is built from a verified benchmark brief so that the scripted design backend
(which replays the recorded specification for that brief) can answer. These test Studio's code, not the model."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from studio import config

B0 = json.loads((config.BENCH_DIR / "valid44.json").read_text())[0]
FACTS = "\n".join(B0["facts"])
PROMPT_OK = f"""Brand: {B0['brand']}
Audience: {B0['audience']}
Goal: {B0['goal']}
{FACTS}
Look: Green with sage. Open with a dark hero and a pill-shaped button.
Button: {B0['cta']['label']} url: {B0['cta']['url']}
address: {B0['footer']['address']}
unsubscribe: {B0['footer']['unsubscribe_url']}"""
PROMPT_MISSING = f"""Brand: {B0['brand']}
Audience: {B0['audience']}
Goal: {B0['goal']}
{FACTS}
Look: Green with sage.
Button: {B0['cta']['label']}"""


def reading(missing=False):
    return {"brand": B0["brand"], "brand_description": B0["brand_description"], "industry": B0["industry"], "audience": B0["audience"], "goal": B0["goal"], "tone": B0["tone"],
            "facts": B0["facts"], "must_include": B0["must_include"], "prohibited": B0["prohibited"], "cta_label": B0["cta"]["label"], "cta_url": "" if missing else B0["cta"]["url"],
            "visual_direction": "Green with sage." if missing else "Green with sage. Open with a dark hero and a pill-shaped button.",
            "footer_company": B0["footer"]["company"], "footer_address": "" if missing else B0["footer"]["address"],
            "unsubscribe_url": "" if missing else B0["footer"]["unsubscribe_url"], "not_stated": []}


READINGS = {PROMPT_OK: reading(), PROMPT_MISSING: reading(True),
            PROMPT_MISSING + "\n\nAdditional details from the person: (use placeholders)": reading(True)}

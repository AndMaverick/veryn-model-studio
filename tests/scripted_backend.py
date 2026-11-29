"""TEST ONLY. A stand-in backend that replays the recorded V20n reference specifications so the server, API, UI and
bookkeeping can be tested in a container with no Apple silicon. It is never used by the app. Results produced with it
say nothing about the model and are never reported as model results."""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from studio import config


class ScriptedBackend:
    def __init__(self, break_first=False):
        self.kind, self.prefix, self.base_cache, self.load_seconds, self.prefix_seconds = None, None, None, 0, 0
        self.briefs = {b["id"]: b for b in json.loads((config.BENCH_DIR / "valid44.json").read_text())}
        self.calls = 0
        self.break_first = break_first

    def load(self, kind, prefix=None):
        self.kind = kind

    def gen(self, messages, temp=0.0, seed=0, max_tokens=2200):
        self.calls += 1
        text = messages[0]["content"]
        if "Rewrite this email text" in text or "You are editing ONE piece" in text:
            return "A clear and plain subject line for tests", {"seconds": 0.2, "generation_tokens": 8, "peak_memory_gb": 1.0}
        for bid, b in self.briefs.items():
            if json.dumps(b["facts"][0])[1:-1] in text or b["facts"][0] in text:
                if self.kind == "base":
                    return "I would write a lovely email about this!", {"seconds": 1.0, "generation_tokens": 9, "peak_memory_gb": 2.0}
                spec = json.loads((config.RECORDED_V20N_VALID44 / f"{bid}.json").read_text())
                out = json.dumps(spec)
                if self.break_first and self.calls == 1:
                    out = out[:40]
                return out, {"seconds": 0.5, "generation_tokens": 100, "prompt_tokens": 10, "cached_prompt_tokens": 0, "prompt_tps": 0, "generation_tps": 0, "peak_memory_gb": 1.0}
        return "{}", {"seconds": 0.1, "generation_tokens": 2, "peak_memory_gb": 0}


class ScriptedInterpBackend:
    """TEST ONLY. Stands in for the prompt reading model: returns a fixed reading for the test prompts. It tests Studio's checking and
    conversation code, not the model. Real prompt reading is measured live on Apple silicon (scripts/test_interpret.py)."""
    def __init__(self, readings):
        self.readings = readings   # {prompt_text: model_json}
        self.kind, self.prefix, self.base_cache, self.load_seconds, self.prefix_seconds = None, None, None, 0, 0
        self.prompts = []

    def load(self, kind, prefix=None):
        self.kind = kind

    def gen(self, messages, temp=0.0, seed=0, max_tokens=2200):
        t = messages[-1]["content"]
        self.prompts.append(t)
        m = {"seconds": 0.1, "generation_tokens": 5, "peak_memory_gb": 1.0}
        if "A person is revising a marketing email" in t:
            latest = t.split("LATEST MESSAGE:")[1].split("JSON:")[0].lower()
            if "button" in latest:
                return json.dumps({"scope": "cta", "section_number": None, "visual_change": "", "tone_change": "", "add_facts": [], "remove_facts": [], "cta_label": "Book a demo", "rewrite_note": ""}), m
            if "directions" in latest:
                return json.dumps({"scope": "directions", "section_number": None, "visual_change": "", "tone_change": "", "add_facts": [], "remove_facts": [], "rewrite_note": ""}), m
            if "headline" in latest:
                return json.dumps({"scope": "section", "section_number": 1, "visual_change": "", "tone_change": "", "add_facts": [], "remove_facts": [], "rewrite_note": "make the headline punchier"}), m
            if "subject" in latest:
                return json.dumps({"scope": "subject", "section_number": None, "visual_change": "", "tone_change": "", "add_facts": [], "remove_facts": [], "rewrite_note": "shorter"}), m
            return json.dumps({"scope": "email", "section_number": None, "visual_change": "darker and more dramatic", "tone_change": "", "add_facts": [], "remove_facts": [], "rewrite_note": ""}), m
        req = t.split("REQUEST:\n", 1)[1].rsplit("\n\nJSON:", 1)[0] if "REQUEST:\n" in t else ""
        for k, v in self.readings.items():
            if k.strip() == req.strip():
                return json.dumps(v), m
        return "{}", m

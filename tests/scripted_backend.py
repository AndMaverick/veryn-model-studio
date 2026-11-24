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

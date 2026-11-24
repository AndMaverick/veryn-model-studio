"""Paths and pinned constants. Nothing here changes model behavior; the release package is read, never modified."""
import os, pathlib, json

REPO_ROOT = pathlib.Path(os.environ.get("STUDIO_REPO_ROOT", pathlib.Path(__file__).resolve().parent.parent))
RELEASE = REPO_ROOT / "release_poc"                  # immutable original technical package (see release_poc/README.txt)
ADAPTER_DIR = RELEASE / "3_Adapter"
RELEASE_SCRIPTS = ADAPTER_DIR / "scripts"            # validators, prompts, renderer, imported unmodified
ADAPTER_PATH = ADAPTER_DIR / "adapters" / "V20_r16_s8_l16_lr1e5_it600_prefix_v20"
BENCH_DIR = ADAPTER_DIR / "data" / "benchmark"
EVAL_DIR = RELEASE / "2_Evaluation_Suite"
RECORDED_CLAUDE = EVAL_DIR / "reference_specs" / "claude_specs_final24b_v3.json"
RECORDED_V20N_VALID44 = EVAL_DIR / "reference_outputs" / "V20n_valid44_greedy" / "spec"
DATA = REPO_ROOT / "data"
WEB = REPO_ROOT / "web"

MANIFEST = json.loads((DATA / "model_manifest.json").read_text()) if (DATA / "model_manifest.json").exists() else {}
BASE_REPO = "mlx-community/Ministral-3-3B-Instruct-2512-4bit"
BASE_REVISION = "a962dcb09eee4169c890e544c9eb938f1113fdee"   # pinned: the snapshot used for every reported result
ADAPTER_NAME = "V20n (adapter V20_r16_s8_l16_lr1e5_it600_prefix_v20, with logged normalizers)"
MODEL_LABEL = "Specialized Ministral (V20n)"
BASE_LABEL = "Original Ministral (untuned)"

HOME = pathlib.Path(os.environ.get("STUDIO_HOME", pathlib.Path.home() / "Veryn Model Studio Data"))
for d in ("history", "evaluations", "comparisons", "blind", "materials", "imports"):
    (HOME / d).mkdir(parents=True, exist_ok=True)

HOST = os.environ.get("STUDIO_HOST", "127.0.0.1")     # local only by default
PORT = int(os.environ.get("STUDIO_PORT", "8765"))
MAX_TOKENS, MAX_ATTEMPTS, SEED, CONDITION = 2200, 3, 1234, "B"   # identical to the verified evaluation configuration

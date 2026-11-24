# Technical reference

## Design principle
Studio is a shell around the verified implementation in `release_poc/`. The prompts, schema, validators, normalizers, renderer and adapter are imported from `release_poc/3_Adapter/scripts` unmodified. The retry loop in `studio/engine.py` is a line for line port of `generate_structured12.py` (the script that produced every reported result), with three differences: the model stays loaded between briefs, progress is reported through a callback, and results are returned instead of written to a folder. `scripts/run_acceptance.py --full44` checks the port by rerunning the 44 held out briefs and comparing each specification with the recorded reference output.

## Model
- Base: `mlx-community/Ministral-3-3B-Instruct-2512-4bit`, pinned to revision `a962dcb09eee4169c890e544c9eb938f1113fdee` (the release config left the revision unpinned; Studio pins it in `studio/config.py` without editing the release).
- Adapter: `release_poc/3_Adapter/adapters/V20_r16_s8_l16_lr1e5_it600_prefix_v20` (LoRA rank 16, scale 8, 16 layers, lr 1e-5, 600 iterations, seed 5, max sequence 3,584). Together with the logged normalizers this is called V20n. `adapters.safetensors` sha256 `9bc0ca1025f0cd55799e3efdeefe0555a7bb34284e7eab4802981a0a18c3abc9`. Studio verifies all adapter files against `data/model_manifest.json` and shows the result in the model status.
- The adapter is never retrained, overwritten or edited. "Original Ministral" is the same base without the adapter.
- Pipeline settings (same as the research): prompt `v10_prefix`, condition B (the model chooses the email pattern), greedy decoding, seed 1234, max 2,200 tokens per attempt, up to 3 attempts with targeted repair feedback, field level repairs for over length text and missing required phrases, crash guards that turn malformed output into an invalid attempt.

## Components
| Path | Role |
|---|---|
| `studio/engine.py` | Persistent MLX engine, generation loop, validation and rendering helpers |
| `studio/jobs.py` | One worker thread owns the model (MLX streams belong to the thread that made them); jobs run in order |
| `studio/server.py` | Standard library HTTP server, JSON API, OpenAPI description, static UI |
| `studio/briefs.py` | Brief schema, form and plain English reading, verified samples |
| `studio/evals.py` | Evaluation sets, import (JSON, JSONL, CSV), metrics, exports |
| `studio/compare.py` | Comparisons with provenance labels, optional external models, blind sessions |
| `studio/materials.py` | Material import, kept apart from training and benchmark data |
| `web/` | Single page interface, no build step, no external requests |
| `data/` | Research evidence, build story, model manifest |
| `launch/`, `scripts/` | Launcher, preflight, model fetch and verification, acceptance runner |

## Data on disk
`~/Veryn Model Studio Data/` (override with `STUDIO_HOME`): `history/`, `evaluations/<run>/{run.json,records/,spec/,html/}`, `comparisons/`, `blind/`, `materials/`, `external_models.json`, `studio.log`. All JSON, readable and portable.

## Security
- Binds to 127.0.0.1. Requests whose Host or Origin is not local are refused (DNS rebinding and cross-site protection).
- Email previews are shown in iframes with an empty `sandbox` attribute (no scripts, no same-origin access).
- No credentials are stored. External model keys are read from an environment variable named in the config; the API refuses a request that contains a key.
- Upload limit 50 MB. Imported materials never reach the training or benchmark folders.

## Reproducibility
Greedy decoding with fixed seed, pinned base revision, hash verified adapter, versions of MLX and mlx-lm pinned in `requirements.txt` (copied from the release lock file). Every run records model, revision, adapter, prompt version, settings and environment.

## Extension points (not built)
Model registry beyond two models, Veryn specific refinement as a separate training stage, hosted runtime, human review workflow. See HOSTED_EVALUATION.md.

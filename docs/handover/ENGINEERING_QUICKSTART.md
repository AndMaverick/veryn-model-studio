# Veryn Model Studio: engineering quickstart

## Shape of the system
- `studio/engine.py`: line for line port of the delivered generation pipeline (`generate_structured12.py`). Condition B prompt, greedy decoding, seed 1234, 2,200 token cap, up to 3 attempts with field repairs, prefix KV cache. Validation (`validate_spec`) and rendering (`render_spec`) are the same code that scored the benchmark.
- `studio/server.py`: stdlib `ThreadingHTTPServer`, 42 routes, local only (Host and Origin checks). A single worker thread owns the MLX model because MLX streams are per thread. One model is resident at a time, switching between the specialized adapter and the untuned base.
- `studio/jobs.py`, `store.py`: in-memory job queue and file based JSON storage under `~/Veryn Model Studio Data`.
- `studio/evals.py`, `compare.py`, `materials.py`: evaluation runs, side by side and blind comparison (keys stay server side), material import.
- `web/`: vanilla JS single page app. No build step.
- `data/model_manifest.json`: SHA-256 of every base model file (12 files, 2,779,152,776 bytes) and of the adapter. `scripts/fetch_model.py` verifies on every launch.
- API: `docs/API.md`, `docs/openapi.json`, `docs/examples/`.

## Run it from source
```
bash "Launch Veryn Model Studio.command"      # installs uv, a venv and pinned deps, fetches and verifies the model, starts on 127.0.0.1:8765
python -m studio.server --warm --port 8765     # inside .venv, to run it yourself
python -m pytest tests -q                      # plumbing tests with a scripted stand-in model (no MLX needed)
python scripts/run_acceptance.py               # real model acceptance run (Apple silicon only)
```
Environment: `STUDIO_PORT`, `STUDIO_HOST`, `STUDIO_HOME`, `HF_HOME`, `STUDIO_NO_BROWSER`.

## Pins
Base `mlx-community/Ministral-3-3B-Instruct-2512-4bit` at `a962dcb09eee4169c890e544c9eb938f1113fdee`. Adapter `V20_r16_s8_l16_lr1e5_it600_prefix_v20`, `adapters.safetensors` sha256 `9bc0ca1025f0cd55799e3efdeefe0555a7bb34284e7eab4802981a0a18c3abc9`. Python packages pinned in `requirements.txt`.

## Measured behavior
- Original 44 briefs through the app: 38/44 first attempt and 43/44 final; all 43 produced specifications identical to the recorded reference outputs. Untuned: 1/44 and 2/44.
- About 7 s per email once loaded, 3.1 to 3.4 GB peak memory on a 16 GB MacBook Air.
- The 94% and 100% figures on the 24 brief set came from briefs used to pick between versions; treat the 44 brief result as the conservative estimate.

## Limits to know
- Greedy decoding returns the same email for the same brief; "Try a variation" samples and is outside the benchmarked configuration.
- The model writes a design specification and a deterministic renderer draws the HTML. It does not place images, and it only knows facts you put in the brief.
- Needs Apple silicon. Other machines can browse recorded results but cannot generate.
- Hosted evaluation is documented in `docs/HOSTED_EVALUATION.md`, not built.
- Phase 2 would add: evaluation on Veryn's real campaigns, specialization on Veryn material, production hosting and integration. None of that exists in this release.

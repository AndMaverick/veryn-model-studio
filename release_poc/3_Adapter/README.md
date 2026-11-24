# 3_Adapter: runnable project folder

Contents
- adapters/V20_r16_s8_l16_lr1e5_it600_prefix_v20/   the shipped LoRA adapter (weights, adapter_config.json, train_config.yaml, train_result.json, train.log)
- scripts/       generation, prompting, validators (email_spec*), renderer (email_renderer*), training (train_adapter.py), scoring (score_run.py, compare_specs.py, palette_match.py)
- data/ft_v20/   training and validation files for the shipped adapter
- data/benchmark/  final24b.json (24 briefs) and valid44.json (44 held-out briefs)
- config/model.yaml   base model reference
- setup.sh, quickstart.sh, run_eval.sh, examples/

Requirements
- A Mac with Apple silicon (the package was built and tested on an M5 MacBook Air, macOS 26.6). MLX runs only on Apple silicon.
- About 4 GB free memory, about 3 GB disk for the base model download, internet access to Hugging Face for that download.
- Python 3.11 (setup.sh creates it with uv). Dependencies: mlx-lm, pyyaml, pillow, numpy, huggingface_hub. requirements.lock lists the exact versions used for the reported results (MLX 0.32.4, mlx-lm 0.32.2). setup.sh installs current versions of the libraries; a fresh install on November 22, 2026 differed only in minor transformers, filelock and pyyaml versions. For an exact match run: uv pip install --python .venv/bin/python -r requirements.lock

Steps
1. bash setup.sh                         creates .venv and downloads mlx-community/Ministral-3-3B-Instruct-2512-4bit
2. bash quickstart.sh                    generates and renders one email from examples/example_brief.json into results/quickstart/html/
3. bash run_eval.sh valid44 adapter greedy      reproduces the 44 brief greedy run and prints the scores
   bash run_eval.sh valid44 base greedy         the same run with the untuned base model (the baseline)
   bash run_eval.sh valid44 adapter 1           a sampled run (temperature 0.3, seed 1)
   python3 scripts/palette_match.py ../2_Evaluation_Suite/reference_outputs/V20n_final24b_6runs/greedy/spec 30      automated palette match on final24b (no model needed)
4. To retrain: cd scripts && ../.venv/bin/python train_adapter.py --name NAME --data data/ft_v20 --rank 16 --scale 8 --layers 16 --lr 1e-5 --iters 600 --dropout 0.05 --seed 5 --eval-every 200 --save-every 200 --max-seq 3584
   (about 2 hours 9 minutes on the test machine)

Using your own brief
Copy examples/example_brief.json, edit the fields (brand, goal, tone, facts, must_include, prohibited, cta, visual_brief, footer) and pass it to quickstart.sh.

Expected result on valid44, greedy: 38/44 valid on first attempt, 43/44 after retries (see the evaluation document). Greedy decoding is deterministic on the same hardware and software versions. Another machine or newer library versions can change individual outputs slightly.

Known assumptions
- The generator folder layout is relative: run scripts from inside this folder as the shell scripts do.
- The Hugging Face tokenizer prints a warning about the Mistral regex pattern. Training and inference use the same loader, so they are consistent.
- The license of the 4-bit conversion should be confirmed on its Hugging Face page. Mistral lists the original model under Apache 2.0.
- Fresh environment check (November 22, 2026): the package was unzipped into a new folder, setup.sh built a new environment and downloaded the base model from Hugging Face, and quickstart.sh generated and rendered an email.
- A validator fix is included: malformed model output (common from the untuned model) now counts as an invalid attempt instead of stopping the run. It does not change how valid outputs are scored (checked against the 43 reference specifications).

"""Train one LoRA adapter with mlx-lm and record its config and loss curve. One process at a time on the 16 GB Mac.
Usage (from scripts/): ../.venv/bin/python train_adapter.py --name L1_r8_s8_lr1e5 --rank 8 --scale 8 --layers 8 --lr 1e-5 --iters 240 --dropout 0.05
Never touches earlier adapters: refuses to overwrite an existing adapter directory."""
import argparse, json, pathlib, re, subprocess, sys, time, yaml, platform
from huggingface_hub import snapshot_download
root = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--name", required=True); ap.add_argument("--data", default="data/ft_v1")
ap.add_argument("--rank", type=int, default=8); ap.add_argument("--scale", type=float, default=8.0); ap.add_argument("--dropout", type=float, default=0.05)
ap.add_argument("--layers", type=int, default=8); ap.add_argument("--lr", type=float, default=1e-5); ap.add_argument("--iters", type=int, default=240)
ap.add_argument("--batch", type=int, default=1); ap.add_argument("--max-seq", type=int, default=3072); ap.add_argument("--wd", type=float, default=0.0)
ap.add_argument("--eval-every", type=int, default=40); ap.add_argument("--save-every", type=int, default=80); ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--model-key", default="primary")
a = ap.parse_args()
out = root / "adapters" / a.name
if out.exists():
    sys.exit(f"{out} exists; choose a new --name (adapters are never overwritten)")
out.mkdir(parents=True)
cfg = yaml.safe_load(open(root / "config/model.yaml"))[a.model_key]
local = snapshot_download(cfg["repo"], revision=cfg.get("revision"))
n_val = sum(1 for _ in open(root / a.data / "valid.jsonl"))
conf = {"model": local, "train": True, "data": str(root / a.data), "fine_tune_type": "lora", "num_layers": a.layers, "batch_size": a.batch,
        "iters": a.iters, "val_batches": n_val, "learning_rate": a.lr, "steps_per_report": 10, "steps_per_eval": a.eval_every, "save_every": a.save_every,
        "adapter_path": str(out), "max_seq_length": a.max_seq, "grad_checkpoint": True, "mask_prompt": True, "seed": a.seed,
        "lora_parameters": {"rank": a.rank, "scale": a.scale, "dropout": a.dropout}, "optimizer": "adamw", "optimizer_config": {"adamw": {"weight_decay": a.wd}}}
yaml.safe_dump(conf, open(out / "train_config.yaml", "w"))
t0 = time.time()
log = open(out / "train.log", "w")
p = subprocess.Popen([sys.executable, "-m", "mlx_lm", "lora", "--config", str(out / "train_config.yaml")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
for line in p.stdout:
    sys.stdout.write(line); log.write(line); log.flush()
rc = p.wait()
txt = open(out / "train.log").read()
train_curve = [(int(m.group(1)), float(m.group(2))) for m in re.finditer(r"Iter (\d+): Train loss ([\d.]+)", txt)]
val_curve = [(int(m.group(1)), float(m.group(2))) for m in re.finditer(r"Iter (\d+): Val loss ([\d.]+)", txt)]
peak = re.findall(r"Peak mem ([\d.]+) GB", txt)
res = {"name": a.name, "returncode": rc, "args": vars(a), "seconds": round(time.time() - t0, 1), "train_curve": train_curve, "val_curve": val_curve,
       "peak_mem_gb": max(map(float, peak)) if peak else None, "platform": platform.platform(), "base_model": cfg["repo"], "revision": cfg.get("revision"),
       "note": "val loss is next-token loss on completion tokens only (mask_prompt)"}
json.dump(res, open(out / "train_result.json", "w"), indent=1)
print(json.dumps({k: res[k] for k in ("name", "returncode", "seconds", "peak_mem_gb")}), "val:", val_curve)

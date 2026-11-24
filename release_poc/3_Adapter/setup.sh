#!/bin/bash
cd "$(dirname "$0")" || exit 1
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
[ -d .venv ] || uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python mlx-lm pyyaml pillow numpy huggingface_hub
.venv/bin/python -c "from huggingface_hub import snapshot_download; snapshot_download('mlx-community/Ministral-3-3B-Instruct-2512-4bit')"
echo SETUP DONE $(date)

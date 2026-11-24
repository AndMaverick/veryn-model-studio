#!/bin/bash
# Generate one email from a brief and render it.
# Usage: bash quickstart.sh [path/to/briefs.json]    (default: examples/example_brief.json)
# The briefs file is a JSON list of briefs in the format of data/benchmark/valid44.json.
cd "$(dirname "$0")" || exit 1
export HF_HUB_DISABLE_XET=1
BR=${1:-examples/example_brief.json}
(cd scripts && ../.venv/bin/python generate_structured12.py --label quickstart --condition B --briefs ../$BR --out ../results/quickstart --adapter ../adapters/V20_r16_s8_l16_lr1e5_it600_prefix_v20) || exit 1
echo; echo "Rendered email(s):"; ls results/quickstart/html/

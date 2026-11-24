#!/bin/bash
# Usage: bash run_eval.sh [valid44|final24b] [adapter|base] [greedy|SEED]
# Runs the evaluation, writes results/<set>_<model>_<mode>/ and prints the scores.
cd "$(dirname "$0")" || exit 1
export HF_HUB_DISABLE_XET=1
SET=${1:-valid44}; MODEL=${2:-adapter}; MODE=${3:-greedy}
ADAPTER=adapters/V20_r16_s8_l16_lr1e5_it600_prefix_v20
OUT=results/${SET}_${MODEL}_${MODE}
ARGS=(--label ${SET}_${MODEL}_${MODE} --condition B --briefs ../data/benchmark/${SET}.json --out ../$OUT)
[ "$MODEL" = adapter ] && ARGS+=(--adapter ../$ADAPTER)
[ "$MODE" != greedy ] && ARGS+=(--temp 0.3 --seed "$MODE")
(cd scripts && ../.venv/bin/python generate_structured12.py "${ARGS[@]}") || exit 1
.venv/bin/python scripts/score_run.py $OUT

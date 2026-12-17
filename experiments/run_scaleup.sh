#!/bin/bash
# Exp 2 scale-up probe: same architecture families at 2x width, all tiers incl. PD, then replay.
set -u
python -m gatedrtl.sweep --task popcount --param W=128 --out results/raw/sweep_popcount_W128.jsonl
python -m gatedrtl.sweep --task lzc --param W=64 --out results/raw/sweep_lzc_W64.jsonl
python experiments/analyze_sweep.py results/raw/sweep_popcount_W128.jsonl --md results/sweep_popcount_W128.md > /dev/null
python experiments/analyze_sweep.py results/raw/sweep_lzc_W64.jsonl --md results/sweep_lzc_W64.md > /dev/null
python experiments/replay_pd.py results/raw/sweep_popcount_W128.jsonl results/raw/sweep_lzc_W64.jsonl --objective adp --seeds 500 --md results/exp2_replay_scaleup.md
echo SCALEUP_DONE

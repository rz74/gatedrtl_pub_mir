#!/bin/bash
# Architecture-family sweeps through all tiers (incl. PD), then a per-task summary. Run inside the container.
set -u
TASKS=${TASKS:-"popcount lzc rotl crc32"}
VER=${VER:-v1}
for t in $TASKS; do
  extras=$(ls tasks/$t/variants/bug_*.sv)
  python -m gatedrtl.sweep --task $t --extra $extras --out results/raw/sweep_${t}_${VER}.jsonl
  python experiments/analyze_sweep.py results/raw/sweep_${t}_${VER}.jsonl --md results/sweep_${t}_${VER}.md > /dev/null
done
echo ALLDONE

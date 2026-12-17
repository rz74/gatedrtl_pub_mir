#!/bin/bash
# Exp 1: evolutionary search over RTL mutations under different correctness gates.
# Every child is evaluated by every tier, so the ground truth of whatever each gate selects is known.
# Seeds are the outer loop, so an interrupted run still has complete (task x gate) coverage for early seeds.
# Run inside the container:  bash experiments/exp1_pilot.sh
set -u
OUT=${OUT:-results/raw/exp1_pilot}
mkdir -p $OUT
TASKS=${TASKS:-"popcount lzc rotl crc32"}
GATES=${GATES:-"sim_weak sim_strong formal"}
SEEDS=${SEEDS:-"0 1"}
GENS=${GENS:-8}
LAM=${LAM:-6}
for s in $SEEDS; do
  for t in $TASKS; do
    for g in $GATES; do
      f=$OUT/${t}_${g}_s${s}.jsonl
      if [ -s "$f" ] && grep -q "\"kind\": \"generation\", \"gen\": $GENS," "$f"; then echo "skip $f"; continue; fi
      rm -f "$f"
      python -m gatedrtl.optimizers.evolve --task $t --gate $g --objective area --seed $s \
        --generations $GENS --lam $LAM --mu 6 --out $f
    done
  done
done
echo EXP1_DONE

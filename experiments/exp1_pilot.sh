#!/bin/bash
# Exp 1 pilot: evolutionary search over RTL mutations under different correctness gates.
# Every child is evaluated by every tier, so the ground truth of whatever each gate selects is known.
# Run inside the container:  bash experiments/exp1_pilot.sh
set -u
OUT=results/raw/exp1_pilot
mkdir -p $OUT
TASKS=${TASKS:-"popcount lzc rotl crc32"}
GATES=${GATES:-"sim_weak sim_strong formal"}
SEEDS=${SEEDS:-"0 1"}
GENS=${GENS:-8}
LAM=${LAM:-6}
for t in $TASKS; do
  for g in $GATES; do
    for s in $SEEDS; do
      f=$OUT/${t}_${g}_s${s}.jsonl
      [ -s "$f" ] && grep -q "\"gen\": $GENS," "$f" && { echo "skip $f"; continue; }
      rm -f "$f"
      python -m gatedrtl.optimizers.evolve --task $t --gate $g --objective area --seed $s \
        --generations $GENS --lam $LAM --mu 6 --out $f
    done
  done
done
echo EXP1_PILOT_DONE

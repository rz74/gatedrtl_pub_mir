#!/bin/bash
# Post-Exp-1 pipeline: finish any interrupted Exp 1 v2 runs, sweep the remaining tasks through PD, measure the PD
# noise floor, PD-label the formally correct candidate pool, replay selective-PD policies, regenerate the report.
set -u
OUT=results/raw/exp1_v2 TASKS="popcount lzc rotl crc32 mul fifo arbiter" GATES="sim_weak sim_published sim_strong formal" \
  SEEDS="0 1 2" GENS=8 LAM=6 bash experiments/exp1_pilot.sh
TASKS="crc32 mul fifo arbiter" VER=v2 bash experiments/run_sweeps.sh
for t in popcount lzc rotl crc32 mul fifo arbiter; do
  python -m gatedrtl.sweep --task $t --only-family reference --tiers lint,synth,pd --pd-seeds 1,2,3 \
    --out results/raw/pdnoise_$t.jsonl
done
python experiments/label_pd.py results/raw/exp1_v2/*.jsonl results/raw/exp1_pilot/*.jsonl \
  results/raw/sweep_*_v1.jsonl results/raw/sweep_*_v2.jsonl --out results/raw/pdpool_v2.jsonl --max-per-task 30
python experiments/replay_pd.py results/raw/pdpool_v2.jsonl --objective adp --seeds 500 --md results/exp2_replay.md
python experiments/replay_pd.py results/raw/pdpool_v2.jsonl --objective area --seeds 500 --md results/exp2_replay_area.md
python experiments/make_report.py > /dev/null
echo AFTER_DONE

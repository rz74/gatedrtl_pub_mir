#!/bin/bash
# Exp 5 Stage D on one GPU pod: the frozen expert-iteration settings (docs/PREREG.md, Exp 5) for seeds 1-3 in turn.
# Each seed is a full run of experiments/pod_exp5_ei.sh (base eval at round 0, ei eval at round 3).
#   JOBS=<vCPUs - 2> bash experiments/pod_exp5_d.sh > build/pod_exp5_d.log 2>&1
set -u
cd /workspace/gatedrtl
: "${JOBS:?set JOBS explicitly: nproc reports the host CPUs}"
for s in ${SEEDS:-1 2 3}; do
    echo "=== stage D seed $s start $(date -u)"
    PROBLEMS=problems/v2/visible_d.jsonl SEED=$s ROUNDS=3 NTRAIN=4 NEVAL=16 CAP=4 MAXREPIPE=2 EPOCHS=3 \
        EVAL_ROUNDS="0 3" JOBS=$JOBS bash experiments/pod_exp5_ei.sh > "build/pod_exp5_ei_s$s.log" 2>&1
    echo "=== stage D seed $s exit $? $(date -u) $(grep -h 'eval score' "build/pod_exp5_ei_s$s.log" | tr '\n' ' ')"
    rm -rf "runs/ei_s$s"/sft_r*/merged   # disk: keep adapters only
done
echo "=== stage D done $(date -u)"

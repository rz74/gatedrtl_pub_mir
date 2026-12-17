#!/bin/bash
# Exp 5 expert iteration on one GPU pod (inside gatedrtl-rl, repo at /workspace/gatedrtl).
# Round r: serve the current model, sample the train problems (NTRAIN each) and the eval problems (NEVAL each), score
# every sample, keep the train successes of all rounds so far (experiments/ei_data.py), and LoRA-fine-tune the BASE
# model on them (thinking traces included) for the next round. Round 0 samples the base model; the last round only
# evaluates.
#   SEED=1 ROUNDS=3 JOBS=12 bash experiments/pod_exp5_ei.sh > build/pod_exp5_ei.log 2>&1
set -u
cd /workspace/gatedrtl
export GATEDRTL_CACHE=/workspace/gatedrtl/build/cache HF_HOME=/workspace/hf PYTHONPATH=/workspace/gatedrtl
export VLLM_USE_FLASHINFER_SAMPLER=0
MODEL=${MODEL:-Qwen/Qwen3-14B}
export PROBLEMS=${PROBLEMS:-problems/v2/visible.jsonl}
SEED=${SEED:-1}
ROUNDS=${ROUNDS:-3}
NTRAIN=${NTRAIN:-16}
NEVAL=${NEVAL:-8}
CAP=${CAP:-4}
MAXREPIPE=${MAXREPIPE:-}           # at most this many re-pipelined examples per problem (empty: no limit)
MAXTOK=${MAXTOK:-16384}
EVAL_ROUNDS=${EVAL_ROUNDS:-all}   # rounds that sample the eval problems, e.g. "0 3" (default: every round)
EPOCHS=${EPOCHS:-1}               # SFT passes over each round's data
START=${START:-0}                 # resume: rounds < START are done; fine-tune for round START from their samples
JOBS=${JOBS:?set JOBS explicitly: nproc reports the host CPUs}
R=runs/ei_s$SEED
mkdir -p build "$R"
nvidia-smi --query-gpu=timestamp,memory.used,utilization.gpu --format=csv -l 30 > "build/gpu_ei_s$SEED.csv" &
SMI=$!
echo "=== ei start $(date -u) model=$MODEL seed=$SEED rounds=$ROUNDS ntrain=$NTRAIN neval=$NEVAL eval_rounds=$EVAL_ROUNDS epochs=$EPOCHS start=$START cap=$CAP maxrepipe=$MAXREPIPE problems=$PROBLEMS jobs=$JOBS"
python - <<'EOF' > "build/warm_ei.log" 2>&1   # start designs into the EDA cache once, before parallel scoring
import os
from experiments.problem_sampling import load_problems, score
for p in load_problems(os.environ.get("PROBLEMS", "problems/v2/visible.jsonl"), "all"):
    print(p["problem_id"], score({"problem": p, "answer": "```systemverilog\n" + p["start_rtl"] + "\n```"})["status"])
EOF
sft() {   # sft <round>: fine-tune the base on the successes of every round's train samples so far
    python experiments/ei_data.py "$R"/r*_train.jsonl --problems "$PROBLEMS" --cap "$CAP" ${MAXREPIPE:+--max-repipe "$MAXREPIPE"} \
        --out "$R/data_r$1.jsonl"
    /opt/rl/bin/python -m gatedrtl.rl.train_sft --model "$MODEL" --data "$R/data_r$1.jsonl" --seed "$SEED" \
        --epochs "$EPOCHS" --thinking --loss-chunk 2048 --max-len $((MAXTOK + 2048)) --out "$R/sft_r$1" \
        > "build/sft_ei_s${SEED}_r$1.log" 2>&1
    echo "=== r$1 sft exit $? $(date -u) $(cat "$R/sft_r$1/summary.json" 2> /dev/null | tr -d '\n ')"
    [ -d "$R/sft_r$1/merged" ]
}
CUR=$MODEL
if [ "$START" -gt 0 ]; then
    rm -rf "$R/sft_r$START"
    sft "$START" || { echo "=== no merged model, stopping"; exit 1; }
    CUR=$R/sft_r$START/merged
fi
for r in $(seq "$START" "$ROUNDS"); do
    /opt/rl/bin/vllm serve "$CUR" --served-model-name policy --max-model-len $((MAXTOK + 4096)) \
        --gpu-memory-utilization 0.90 --seed "$SEED" > "build/vllm_ei_s${SEED}_r$r.log" 2>&1 &
    VP=$!
    for i in $(seq 240); do curl -sf http://127.0.0.1:8000/v1/models > /dev/null && break; sleep 5; done
    echo "=== r$r served $CUR $(date -u)"
    export GATEDRTL_LLM_BASE_URL=http://127.0.0.1:8000/v1 GATEDRTL_LLM_API_KEY=local
    SPLITS=""; [ "$r" -lt "$ROUNDS" ] && SPLITS="train"
    [ "$EVAL_ROUNDS" = all ] || [[ " $EVAL_ROUNDS " == *" $r "* ]] && SPLITS="$SPLITS eval"
    for S in $SPLITS; do
        N=$NEVAL; [ "$S" = train ] && N=$NTRAIN
        python experiments/problem_sampling.py gen --problems "$PROBLEMS" --split "$S" --model policy \
            --label "ei_s${SEED}_r$r" --thinking --n "$N" --max-tokens "$MAXTOK" --concurrency 256 \
            --seed-tag "s$SEED:r$r" --out "$R/r${r}_$S" > "build/gen_ei_s${SEED}_r${r}_$S.log" 2>&1
        echo "=== r$r $S gen exit $? $(date -u)"
    done
    kill $VP; wait $VP 2> /dev/null
    # train samples are scored first (the next round's data needs them); eval samples are scored while it trains
    for S in $SPLITS; do
        BG=""; [ "$S" = eval ] && [ "$r" -lt "$ROUNDS" ] && BG=1
        ( flock build/score_ei.lock python experiments/problem_sampling.py score --problems "$PROBLEMS" --out "$R/r${r}_$S" --jobs "$JOBS" \
              > "build/score_ei_s${SEED}_r${r}_$S.log" 2>&1
          echo "=== r$r $S score exit $? $(date -u) $(tail -1 "build/score_ei_s${SEED}_r${r}_$S.log")" ) &
        [ -n "$BG" ] || wait $!
    done
    [ "$r" -lt "$ROUNDS" ] || break
    sft $((r + 1)) || { echo "=== no merged model, stopping"; break; }
    [ "$r" -gt 0 ] && rm -rf "$R/sft_r$r/merged"   # keep the adapters; one merged copy on disk at a time
    CUR=$R/sft_r$((r + 1))/merged
done
kill $SMI
wait
echo "=== pod exp5 ei done $(date -u)"

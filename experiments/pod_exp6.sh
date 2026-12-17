#!/bin/bash
# Exp 6: distillation from a verified teacher, on one GPU pod (inside gatedrtl-rl, repo at
# /workspace/gatedrtl). The student (Qwen3-14B, LoRA) is fine-tuned on DATA: DeepSeek-reasoner designs for the train
# problems that passed the formal gate (answer text only: a short rationale and the code; built by experiments/ei_data.py
# --cap 4 --max-repipe 2 from results/raw/exp5b0/deepseek64k.jsonl). Thinking is off for training and sampling.
#   1. base, thinking off: NEVAL samples of every eval problem per seed tag s1..s3        -> runs/x6/base_s$S/eval
#   2. per seed S: SFT on DATA (seed S), serve, NEVAL samples of every eval problem (tag sS) -> runs/x6/student_s$S/eval
# Every sample is scored on the pod (formal gate, synthesis), the same score() as Exp 5.
#   DATA=runs/x6/data_ds.jsonl JOBS=30 bash experiments/pod_exp6.sh > build/pod_exp6.log 2>&1
set -u
cd /workspace/gatedrtl
export GATEDRTL_CACHE=/workspace/gatedrtl/build/cache HF_HOME=/workspace/hf PYTHONPATH=/workspace/gatedrtl
export VLLM_USE_FLASHINFER_SAMPLER=0
MODEL=${MODEL:-Qwen/Qwen3-14B}
export PROBLEMS=${PROBLEMS:-problems/v2/visible.jsonl}
DATA=${DATA:?set DATA (the distillation set)}
SEEDS=${SEEDS:-1 2 3}
NEVAL=${NEVAL:-16}
MAXTOK=${MAXTOK:-4096}
EPOCHS=${EPOCHS:-3}
JOBS=${JOBS:?set JOBS explicitly: nproc reports the host CPUs}
X=runs/x6
mkdir -p build "$X"
nvidia-smi --query-gpu=timestamp,memory.used,utilization.gpu --format=csv -l 30 > build/gpu_x6.csv &
SMI=$!
echo "=== x6 start $(date -u) model=$MODEL data=$DATA($(wc -l < "$DATA") rows, md5 $(md5sum "$DATA" | cut -c1-32)) seeds=$SEEDS neval=$NEVAL maxtok=$MAXTOK epochs=$EPOCHS jobs=$JOBS"
serve() {   # serve <model> <seed>
    /opt/rl/bin/vllm serve "$1" --served-model-name policy --max-model-len $((MAXTOK + 4096)) \
        --gpu-memory-utilization 0.90 --seed "$2" > "build/vllm_x6_$(basename "$(dirname "$1")")_$2.log" 2>&1 &
    VP=$!
    for i in $(seq 240); do
        curl -sf http://127.0.0.1:8000/v1/models > /dev/null && { echo "=== served $1 seed $2 $(date -u)"; return 0; }
        kill -0 $VP 2> /dev/null || break
        sleep 5
    done
    echo "=== SERVE FAILED $1 seed $2 $(date -u)"; kill $VP 2> /dev/null; wait $VP 2> /dev/null; return 1
}
stop() {   # stop the server and wait until the GPU memory is free (SFT follows immediately)
    kill $VP 2> /dev/null; wait $VP 2> /dev/null
    for i in $(seq 24); do
        [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -lt 2048 ] && return 0
        sleep 5
    done
    echo "=== GPU memory still in use after stop $(date -u)"; pkill -f 'vllm' ; sleep 10
}
sample() {   # sample <arm> <seed>: eval problems, thinking off, seed tag s<seed>
    mkdir -p "$X/$1_s$2"
    GATEDRTL_LLM_BASE_URL=http://127.0.0.1:8000/v1 GATEDRTL_LLM_API_KEY=local \
        python experiments/problem_sampling.py gen --problems "$PROBLEMS" --split eval --model policy \
        --label "x6_$1_s$2" --no-thinking --n "$NEVAL" --max-tokens "$MAXTOK" --concurrency 256 \
        --seed-tag "s$2" --out "$X/$1_s$2/eval" > "build/gen_x6_$1_s$2.log" 2>&1
    echo "=== $1 s$2 gen exit $? $(date -u)"
}
score_bg() {   # score_bg <arm> <seed>: scored while the GPU moves on
    ( flock build/score_x6.lock python experiments/problem_sampling.py score --problems "$PROBLEMS" \
          --out "$X/$1_s$2/eval" --jobs "$JOBS" > "build/score_x6_$1_s$2.log" 2>&1
      echo "=== $1 s$2 score exit $? $(date -u) $(tail -1 "build/score_x6_$1_s$2.log")" ) &
}
# 1. base, thinking off (one server; the seed tag varies the samples; the three draws run concurrently).
#    The EDA cache is warmed with the start designs while the server loads.
serve "$MODEL" 0 &
SERVE_BG=$!
python - <<'EOF' > build/warm_x6.log 2>&1   # start designs into the EDA cache once, before parallel scoring
import os
from experiments.problem_sampling import load_problems, score
for p in load_problems(os.environ.get("PROBLEMS", "problems/v2/visible.jsonl"), "all"):
    print(p["problem_id"], score({"problem": p, "answer": "```systemverilog\n" + p["start_rtl"] + "\n```"})["status"])
EOF
wait $SERVE_BG || { echo "=== base server failed, stopping"; exit 1; }
VP=$(pgrep -f "vllm serve $MODEL" | head -1)   # started in the background subshell: stop() waits on GPU memory
PIDS=""
for S in $SEEDS; do sample base "$S" & PIDS="$PIDS $!"; done
wait $PIDS
stop
for S in $SEEDS; do score_bg base "$S"; done
# 2. students
for S in $SEEDS; do
    D=$X/student_s$S
    mkdir -p "$D"
    /opt/rl/bin/python -m gatedrtl.rl.train_sft --model "$MODEL" --data "$DATA" --seed "$S" --epochs "$EPOCHS" \
        --max-len 8192 --out "$D/sft" > "build/sft_x6_s$S.log" 2>&1
    echo "=== student s$S sft exit $? $(date -u) $(tr -d '\n ' < "$D/sft/summary.json" 2> /dev/null)"
    [ -d "$D/sft/merged" ] || { echo "=== no merged model for s$S, skipping"; continue; }
    serve "$D/sft/merged" "$S" || { rm -rf "$D/sft/merged"; continue; }
    sample student "$S"
    stop
    rm -rf "$D/sft/merged"   # keep the adapter
    score_bg student "$S"
done
kill $SMI
wait
echo "=== pod exp6 done $(date -u)"

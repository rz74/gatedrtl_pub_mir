#!/bin/bash
# Exp 5 Stage B0 on one GPU pod (inside gatedrtl-rl, repo at /workspace/gatedrtl): the model ladder,
# sampling only. Each model is served by vLLM in bf16 and sampled N times per train problem with thinking on
# (experiments/problem_sampling.py); its samples are scored on the pod's CPUs while the next model generates.
#   MODELS="Qwen/Qwen3-8B Qwen/Qwen3-14B" JOBS=12 bash experiments/pod_exp5b0.sh > build/pod_exp5b0.log 2>&1
set -u
cd /workspace/gatedrtl
mkdir -p build results/raw/exp5b0
export GATEDRTL_CACHE=/workspace/gatedrtl/build/cache HF_HOME=/workspace/hf PYTHONPATH=/workspace/gatedrtl
export VLLM_USE_FLASHINFER_SAMPLER=0
MODELS=${MODELS:-"Qwen/Qwen3-8B Qwen/Qwen3-14B Qwen/Qwen3-30B-A3B Qwen/Qwen3-32B"}
N=${N:-8}
MAXTOK=${MAXTOK:-16384}
JOBS=${JOBS:?set JOBS explicitly: nproc reports the host CPUs}
nvidia-smi --query-gpu=timestamp,memory.used,utilization.gpu --format=csv -l 30 > build/gpu_exp5b0.csv &
SMI=$!
echo "=== exp5b0 start $(date -u) models=[$MODELS] n=$N maxtok=$MAXTOK jobs=$JOBS"
# weights for every model up front, one at a time, while the first model is served
( for M in $MODELS; do /opt/rl/bin/python -c "import sys; from huggingface_hub import snapshot_download as d; d(sys.argv[1])" \
      "$M" > /dev/null 2>&1; echo "=== downloaded $M exit $? $(date -u)"; done ) \
    > build/dl_exp5b0.log 2>&1 &
# references and start designs warm the EDA cache once, before parallel scoring races on a work dir
python - <<'EOF' > build/warm_exp5b0.log 2>&1 &
import json
from experiments.problem_sampling import load_problems, score
for p in load_problems("problems/v1/visible.jsonl", "train"):
    print(p["problem_id"], score({"problem": p, "answer": "```systemverilog\n" + p["start_rtl"] + "\n```"})["status"])
EOF
WARM=$!
SCORERS=()
for M in $MODELS; do
    L=$(basename "$M")
    until grep -q "downloaded $M " build/dl_exp5b0.log; do sleep 10; done
    /opt/rl/bin/vllm serve "$M" --max-model-len $((MAXTOK + 4096)) --gpu-memory-utilization 0.90 --seed 0 \
        > "build/vllm_$L.log" 2>&1 &
    VP=$!
    for i in $(seq 180); do curl -sf http://127.0.0.1:8000/v1/models > /dev/null && break; sleep 5; done
    echo "=== $L served $(date -u)"
    GATEDRTL_LLM_BASE_URL=http://127.0.0.1:8000/v1 GATEDRTL_LLM_API_KEY=local \
        python experiments/problem_sampling.py gen --model "$M" --label "$L" --thinking --n "$N" \
        --max-tokens "$MAXTOK" --concurrency 256 --out "results/raw/exp5b0/$L" > "build/gen_$L.log" 2>&1
    echo "=== $L gen exit $? $(date -u)"
    kill $VP; wait $VP 2> /dev/null
    wait $WARM 2> /dev/null
    # one scorer at a time (flock): each uses all JOBS workers
    flock build/score.lock python experiments/problem_sampling.py score --out "results/raw/exp5b0/$L" \
        --jobs "$JOBS" > "build/score_$L.log" 2>&1 &
    SCORERS+=($!)
done
for P in "${SCORERS[@]}"; do wait "$P"; done
kill $SMI
echo "=== pod exp5b0 done $(date -u)"

#!/bin/bash
# Exp 1 LLM arm with a self-hosted model on a GPU pod (inside gatedrtl-rl, repo at /workspace/gatedrtl).
# Same runner, grid and settings as the API arm (experiments/run_llm_baseline.sh); seeds run in parallel.
#   MODEL=Qwen/Qwen3-4B bash experiments/pod_llm_search.sh > build/pod_llm_search.log 2>&1
set -u
cd /workspace/gatedrtl
mkdir -p build
export GATEDRTL_CACHE=/workspace/gatedrtl/build/cache HF_HOME=/workspace/hf PYTHONPATH=/workspace/gatedrtl
export VLLM_USE_FLASHINFER_SAMPLER=0
export GATEDRTL_LLM_BASE_URL=http://127.0.0.1:8000/v1 GATEDRTL_LLM_API_KEY=local
export GATEDRTL_LLM_EXTRA_BODY='{"chat_template_kwargs": {"enable_thinking": false}}'
export MODEL=${MODEL:-Qwen/Qwen3-4B} MAXTOK=${MAXTOK:-4096} CAP=${CAP:-10000000} JOBS=${JOBS:-3}
export TASKS=${TASKS:-"lzc arbiter sort4"} GATES=${GATES:-"sim_weak formal"}
export OUT=${OUT:-results/raw/exp1_llm_$(echo "$MODEL" | tr '/A-Z.-' '_a-z__')_t4096}

/opt/rl/bin/vllm serve "$MODEL" --max-model-len 8192 --gpu-memory-utilization 0.85 --seed 0 > build/vllm_search.log 2>&1 &
VP=$!
for i in $(seq 120); do curl -sf http://127.0.0.1:8000/v1/models > /dev/null && break; sleep 5; done
curl -s http://127.0.0.1:8000/v1/models | head -c 200; echo

PIDS=()
for s in ${SEEDS:-0 1 2 3}; do
    SEEDS=$s bash experiments/run_llm_baseline.sh > "build/llm_search_s$s.log" 2>&1 &
    PIDS+=($!)
done
wait "${PIDS[@]}"
kill $VP
grep -h "gen 6\|tokens used\|Traceback" build/llm_search_s*.log
echo "=== pod llm search done"

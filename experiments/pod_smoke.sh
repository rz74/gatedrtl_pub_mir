#!/bin/bash
# First GPU pod session (run inside the gatedrtl-rl image, repo at /workspace/gatedrtl):
#   1. model selection: vLLM serves each candidate model in turn; sample_baseline.py scores n samples per task
#   2. one GRPO memory check: 2 steps of the full colocated loop with the chosen group size and lengths
# Everything is logged under results/raw/select/ and build/grpo_smoke*/; nvidia-smi is sampled to build/gpu_mem.csv.
#   bash experiments/pod_smoke.sh 2>&1 | tee build/pod_smoke.log
set -u
cd /workspace/gatedrtl
mkdir -p build results/raw/select
export GATEDRTL_CACHE=/workspace/gatedrtl/build/cache HF_HOME=/workspace/hf PYTHONPATH=/workspace/gatedrtl
export GATEDRTL_LLM_BASE_URL=http://127.0.0.1:8000/v1 GATEDRTL_LLM_API_KEY=local
# FlashInfer's sampler JIT-compiles with nvcc, which the image does not ship: use vLLM's PyTorch sampler
export VLLM_USE_FLASHINFER_SAMPLER=0
export GATEDRTL_LLM_EXTRA_BODY='{"chat_template_kwargs": {"enable_thinking": false}}'
N=${N:-20}
JOBS=${JOBS:-6}   # EDA workers: ~2 GB RAM each; leave room for vLLM and sleep-mode offload
MODELS=${MODELS:-"Qwen/Qwen3-4B Qwen/Qwen2.5-Coder-7B-Instruct"}
nvidia-smi --query-gpu=timestamp,memory.used,memory.total,utilization.gpu --format=csv -l 5 > build/gpu_mem.csv &
SMI=$!
nproc; free -g | head -2; nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv

for M in $MODELS; do
    tag=$(echo "$M" | tr '/A-Z' '_a-z')
    echo "=== $M: start vLLM $(date)"
    /opt/rl/bin/vllm serve "$M" --max-model-len 8192 --gpu-memory-utilization 0.85 --seed 0 \
        > "build/vllm_$tag.log" 2>&1 &
    VP=$!
    for i in $(seq 120); do curl -sf http://127.0.0.1:8000/v1/models > /dev/null && break; sleep 5; done
    curl -s http://127.0.0.1:8000/v1/models | head -c 300; echo
    GATEDRTL_LLM_MODEL="$M" python experiments/sample_baseline.py --model "$M" --n "$N" --jobs "$JOBS" \
        --out "results/raw/select/$tag.jsonl"
    kill $VP; wait $VP 2>/dev/null
    echo "=== $M: done $(date)"
done

echo "=== GRPO memory check $(date)"
python -m gatedrtl.rl.reward_server --host 127.0.0.1 --port 8765 --jobs "$JOBS" --log build/grpo_smoke/scores.jsonl \
    > build/grpo_smoke_rs.log 2>&1 &
RS=$!
sleep 5
GRPO_MODEL=${GRPO_MODEL:-Qwen/Qwen3-4B}
/opt/rl/bin/python -m gatedrtl.rl.train_grpo --model "$GRPO_MODEL" --tasks popcount,lzc,sort4 --gate formal \
    --max-steps 2 --num-generations 8 --batch-size 2 --grad-accum 4 --grad-ckpt --max-completion-length 2048 \
    --vllm --vllm-mem 0.45 \
    --out build/grpo_smoke 2>&1 | tail -20
cat build/grpo_smoke/memory.json 2>/dev/null
kill $RS $SMI
echo "=== done $(date)"

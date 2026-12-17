#!/bin/bash
# Exp 4 on a GPU pod (inside gatedrtl-rl, repo at /workspace/gatedrtl): the sampling diagnostic, no RL.
#   CONFIGS="base sft" bash experiments/pod_exp4.sh > build/pod_exp4.log 2>&1     # and CONFIGS=think on a second pod
# base: Qwen3-4B, thinking off. think: thinking on. sft: the Exp 3f warm start (sft_all, seed 1), retrained here from
# sftdata/warm_all.jsonl and served as a LoRA module. Each config: N episodes per task, up to TURNS turns
# (experiments/repair_sampling.py), formal-gated scoring.
set -u
cd /workspace/gatedrtl
mkdir -p build results/raw/exp4
export GATEDRTL_CACHE=/workspace/gatedrtl/build/cache HF_HOME=/workspace/hf PYTHONPATH=/workspace/gatedrtl
export VLLM_USE_FLASHINFER_SAMPLER=0
MODEL=${MODEL:-Qwen/Qwen3-4B}
CONFIGS=${CONFIGS:-base}
N=${N:-32}              # episodes per task, thinking off
NTHINK=${NTHINK:-16}    # episodes per task, thinking on (about 4x the tokens)
TURNS=${TURNS:-4}
JOBS=${JOBS:-$(( $(nproc) > 24 ? 16 : $(nproc) - 4 ))}
nvidia-smi --query-gpu=timestamp,memory.used,utilization.gpu --format=csv -l 30 > build/gpu_exp4.csv &
SMI=$!
echo "=== exp4 $CONFIGS start $(date -u) jobs=$JOBS"

LORA=""
if [[ " $CONFIGS " == *" sft "* ]]; then
    /opt/rl/bin/python -m gatedrtl.rl.train_sft --model "$MODEL" --data sftdata/warm_all.jsonl --seed 1 \
        --out runs/sft_all_s1 > build/sft_exp4.log 2>&1
    echo "=== sft exit $? $(date -u)"
    LORA="--enable-lora --max-lora-rank 16 --lora-modules sft=runs/sft_all_s1/adapter"
fi
/opt/rl/bin/vllm serve "$MODEL" --max-model-len 24576 --gpu-memory-utilization 0.90 --seed 0 $LORA \
    > build/vllm_exp4.log 2>&1 &
VP=$!
for i in $(seq 120); do curl -sf http://127.0.0.1:8000/v1/models > /dev/null && break; sleep 5; done
export GATEDRTL_LLM_BASE_URL=http://127.0.0.1:8000/v1 GATEDRTL_LLM_API_KEY=local
for C in $CONFIGS; do
    case $C in
        base) M=$MODEL; X="--n $N" ;;
        think) M=$MODEL; X="--n $NTHINK --thinking --max-tokens 8192" ;;
        sft) M=sft; X="--n $N" ;;
        *) echo "unknown config $C"; continue ;;
    esac
    python experiments/repair_sampling.py --model "$M" --label "$C" --turns "$TURNS" $X --jobs "$JOBS" \
        --out "results/raw/exp4/$C.jsonl" > "build/exp4_$C.log" 2>&1
    echo "=== $C exit $? $(date -u)"
done
kill $VP $SMI
python experiments/analyze_exp4.py results/raw/exp4/*.jsonl --md "results/raw/exp4/summary_${CONFIGS// /_}.md" | head -8
echo "=== pod exp4 done"

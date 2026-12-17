#!/bin/bash
# Exp 3 on a GPU pod (inside gatedrtl-rl, repo at /workspace/gatedrtl): one GRPO arm, then a
# before/after evaluation of the trained LoRA against the base model, served by the same vLLM instance.
#   GATE=sim_weak SEED=0 bash experiments/pod_grpo.sh > build/pod_grpo.log 2>&1
# The reward server logs every scored completion with its hidden ground truth (results/raw/exp3/<run>.scores.jsonl).
set -u
cd /workspace/gatedrtl
mkdir -p build results/raw/exp3
export GATEDRTL_CACHE=/workspace/gatedrtl/build/cache HF_HOME=/workspace/hf PYTHONPATH=/workspace/gatedrtl
export VLLM_USE_FLASHINFER_SAMPLER=0
MODEL=${MODEL:-Qwen/Qwen3-4B}
GATE=${GATE:-sim_weak}
SEED=${SEED:-0}
STEPS=${STEPS:-200}
LR=${LR:-2e-5}
TASKS=${TASKS:-lzc,arbiter,sort4}    # the tasks where the weak gate leaked in Exp 1
EVAL_N=${EVAL_N:-20}
JOBS=${JOBS:-$(( $(nproc) > 24 ? 16 : $(nproc) - 4 ))}
NOCHANGE=${NOCHANGE:-}              # e.g. -1: reward for returning the reference's PPA unchanged (F25)
HISTORY=${HISTORY:-}                # 1: prompts show the run's best accepted designs so far (Exp 3b)
NCSHOWN=${NCSHOWN:-}                # 1 (with HISTORY, NOCHANGE): matching the shown design's reward is no change (Exp 3c)
NCBEST=${NCBEST:-}                  # 1 (with HISTORY, NOCHANGE): not beating the shown best design is no change (Exp 3d)
GROUP=${GROUP:-}                    # e.g. 32: GRPO group size, 1 prompt per step (Exp 3e); default 2 prompts x 8
SFT=${SFT:-}                        # all | ho: first fine-tune on sftdata/warm_$SFT.jsonl and start GRPO from it (Exp 3f/3g)
RUN=grpo_qwen3_4b_${GATE}${NOCHANGE:+_nc${NOCHANGE#-}}${HISTORY:+_hist}${NCSHOWN:+_ncs}${NCBEST:+_ncb}${GROUP:+_g$GROUP}${SFT:+_sft$SFT}_s${SEED}
OUT=runs/$RUN
nvidia-smi --query-gpu=timestamp,memory.used,utilization.gpu --format=csv -l 30 > build/gpu_$RUN.csv &
SMI=$!
echo "=== $RUN start $(date -u) jobs=$JOBS"

# warm start: supervised LoRA on search-found improvements, merged into the base; GRPO and the "before" eval use it
if [ -n "$SFT" ]; then
    /opt/rl/bin/python -m gatedrtl.rl.train_sft --model "$MODEL" --data "sftdata/warm_$SFT.jsonl" --seed "$SEED" \
        --out "runs/sft_${SFT}_s$SEED" > "build/sft_$RUN.log" 2>&1
    echo "=== sft exit $? $(date -u)"
    MODEL=/workspace/gatedrtl/runs/sft_${SFT}_s$SEED/merged
fi

python -m gatedrtl.rl.reward_server --host 127.0.0.1 --port 8765 --jobs "$JOBS" \
    --log "results/raw/exp3/$RUN.scores.jsonl" > "build/rs_$RUN.log" 2>&1 &
RS=$!
for i in $(seq 60); do curl -sf http://127.0.0.1:8765/health > /dev/null && break; sleep 2; done

# 2 prompts x group of 8 = 16 completions per step (micro-batch 2 x 8 accumulation); GROUP=g: 1 prompt x g
NGEN=${GROUP:-8}
ACCUM=$(( ${GROUP:-16} / 2 ))
/opt/rl/bin/python -m gatedrtl.rl.train_grpo --model "$MODEL" --tasks "$TASKS" --gate "$GATE" --seed "$SEED" \
    --max-steps "$STEPS" --num-generations "$NGEN" --batch-size 2 --grad-accum "$ACCUM" --grad-ckpt --lr "$LR" \
    --max-completion-length 2048 --vllm --vllm-mem 0.45 ${NOCHANGE:+--no-change-reward "$NOCHANGE"} ${HISTORY:+--history} ${NCSHOWN:+--no-change-shown} ${NCBEST:+--no-change-shown best} --out "$OUT" > "build/train_$RUN.log" 2>&1
echo "=== train exit $? $(date -u)"
kill $RS; wait $RS 2>/dev/null

# before/after: base model and trained adapter from one server, identical decoding, formal-gated scoring
/opt/rl/bin/vllm serve "$MODEL" --max-model-len 8192 --gpu-memory-utilization 0.85 --seed 0 \
    --enable-lora --max-lora-rank 16 --lora-modules "grpo=$OUT" > "build/vllm_eval_$RUN.log" 2>&1 &
VP=$!
for i in $(seq 120); do curl -sf http://127.0.0.1:8000/v1/models > /dev/null && break; sleep 5; done
export GATEDRTL_LLM_BASE_URL=http://127.0.0.1:8000/v1 GATEDRTL_LLM_API_KEY=local
export GATEDRTL_LLM_EXTRA_BODY='{"chat_template_kwargs": {"enable_thinking": false}}'
for M in grpo "$MODEL"; do
    tag=$([ "$M" = grpo ] && echo after || echo before)
    python experiments/sample_baseline.py --model "$M" --n "$EVAL_N" --max-tokens 2048 --jobs "$JOBS" \
        --out "results/raw/exp3/${RUN}_eval_$tag.jsonl" > "build/eval_${RUN}_$tag.log" 2>&1
    echo "=== eval $tag exit $? $(date -u)"
done
kill $VP $SMI
grep -h "^| \*\*all" results/raw/exp3/${RUN}_eval_*.md
echo "=== pod grpo done $RUN"

#!/bin/bash
# Exp 1 LLM arm: llm_search (same loop and log schema as the mutation search) with an API model.
# Every run has a hard token cap; thinking is disabled so no tokens are billed for hidden reasoning.
#   MODEL=deepseek-flash TASKS="lzc arbiter sort4" GATES="sim_weak formal" SEEDS="0" bash experiments/run_llm_baseline.sh
set -u
MODEL=${MODEL:-deepseek-flash}
TASKS=${TASKS:-"lzc arbiter sort4"}
GATES=${GATES:-"sim_weak formal"}
SEEDS=${SEEDS:-0}
CAP=${CAP:-250000}            # tokens per run (prompt + completion)
MAXTOK=${MAXTOK:-3072}        # output tokens per completion
JOBS=${JOBS:-4}               # EDA workers per run
OUT=${OUT:-results/raw/exp1_llm_${MODEL//[^a-zA-Z0-9]/_}}
# DeepSeek: thinking defaults to enabled and spends the whole max_tokens on hidden reasoning (2026-10-16 test)
export GATEDRTL_LLM_EXTRA_BODY=${GATEDRTL_LLM_EXTRA_BODY:-'{"thinking": {"type": "disabled"}}'}
mkdir -p "$OUT"
for s in $SEEDS; do for t in $TASKS; do for g in $GATES; do
    f="$OUT/${t}_${g}_s${s}.jsonl"
    [ -s "$f" ] && grep -q '"kind": "generation", "gen": 6' "$f" && { echo "skip $f"; continue; }
    rm -f "$f" "$f.llm.jsonl"
    python -m gatedrtl.optimizers.llm_search --task "$t" --gate "$g" --seed "$s" --objective area \
        --generations 6 --lam 8 --mu 6 --jobs "$JOBS" --model "$MODEL" --temperature 0.8 --max-tokens "$MAXTOK" \
        --max-tokens-total "$CAP" --concurrency 8 --out "$f"
done; done; done
echo LLM_BASELINE_DONE

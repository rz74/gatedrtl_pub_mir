# LLM baseline and RL harness (built 2026-10-15, before any GPU or API spend)

## Components

| Piece | File | Runs where | Status |
|---|---|---|---|
| OpenAI-compatible chat client with token budget; offline `MockLLM` | `gatedrtl/llm/client.py` | anywhere | tested offline; no real API call made yet |
| Prompt (spec, rules, current design, gate feedback) and RTL extraction | `gatedrtl/llm/prompt.py` (`PROMPT_VERSION = v1`) | anywhere | unit-tested |
| LLM-proposer search (same (mu+lambda) loop and log schema as the mutation search) | `gatedrtl/optimizers/llm_search.py` | EDA container | end-to-end with `--model mock` |
| Reward service (HTTP, parallel, dedups identical completions, logs hidden ground truth) | `gatedrtl/rl/reward_server.py` | EDA container | tested; trainer receives reward only |
| GRPO trainer (TRL, LoRA, optional vLLM) | `gatedrtl/rl/train_grpo.py`, `requirements-rl.txt` | GPU env | CPU dry run passed (below) |
| Warm-start dataset export (correct -> strictly better correct pairs only) | `experiments/export_sft.py` | EDA container | 29 lineage pairs / 1,823 cross-lineage pairs |
| Uncached evaluation throughput | `experiments/bench_eval.py` -> `results/bench_eval.md` | EDA container | measured on the evaluation host |

The LLM baseline reuses the Exp 1 harness unchanged except for the proposer, so `make_report.py`, the false-pass
classifier and every Exp 1 table apply to LLM runs directly (write them to `results/raw/exp1_llm/`).

## Running the LLM baseline once a key exists

```
cp .env.example .env    # on the box; set BASE_URL, KEY, MODEL (gitignored)
docker compose -f docker/compose.yaml run --rm flow python -m gatedrtl.optimizers.llm_search \
    --task lzc --gate sim_published --seed 0 --generations 6 --lam 8 --model <model id> \
    --max-tokens-total 500000 --out results/raw/exp1_llm/lzc_sim_published_s0.jsonl
```

Budget per run ≈ generations × lam × (prompt ≈ 1.5–3k + completion ≤ 4k tokens): 6 × 8 completions ≈ 0.2–0.35 M
tokens. The 5 gates × 8 tasks × 4 seeds grid of Exp 1 is ≈ 160 runs ≈ 30–55 M tokens; a first pass on 3 tasks
× 2 gates (weak, formal) × 2 seeds is ≈ 2–4 M tokens. Prices: check the provider at the time of the run.

`.env` must not be committed (it is in `.gitignore`); the API key is never logged. Each completion is logged with
model id, prompt version, temperature, per-sample seed and token usage to `<out>.llm.jsonl`.

## Running GRPO on a GPU machine

```
# EDA side (any Linux box with Docker; this or another machine)
docker compose -f docker/compose.yaml run --rm -T -p 8765:8765 flow \
    python -m gatedrtl.rl.reward_server --jobs 16 --log results/raw/exp3/<run>.scores.jsonl
# GPU side
pip install -r requirements-rl.txt      # torch for the machine's CUDA
PYTHONPATH=. python -m gatedrtl.rl.train_grpo --model <hf model id> --tasks popcount,lzc,mul \
    --gate sim_weak --reward-url http://<eda host>:8765 --out runs/<run> --seed 0
```

## One-container GPU image (for rented pods)

GPU pods are containers and cannot run Docker, so `docker/Dockerfile.rl` extends the EDA image with a separate
GPU Python env: `/opt/venv` (EDA side, unchanged) and `/opt/rl` (vLLM 0.31.0, torch 2.13.0+cu130, TRL 1.16.0,
peft 0.21.2, transformers 5.17.0; full freeze in `/opt/gatedrtl/rl_freeze.txt`). The start script authorizes the
pod's `$PUBLIC_KEY` and runs sshd. Image size 23.2 GB. Verified on the evaluation host (2026-10-16, no GPU): all 43 tests pass
inside it, and a one-container GRPO step (reward server + trainer, SmolLM2-135M, sort4, formal gate) ran with a
non-zero gradient. torch is a CUDA 13.0 build: create pods with `minCudaVersion 13.0`.

Model plan: base model chosen by measured valid-design rate between Qwen3-4B and Qwen2.5-Coder-7B-Instruct
(served by vLLM on the pod; `llm_search --model` pointed at it via `GATEDRTL_LLM_BASE_URL`), baseline and trained
LoRA served by the same vLLM instance with identical decoding (thinking off). A large open-weights model through
its provider API (DeepSeek) is an optional strong-optimizer reference arm.

## Measurements

**Evaluation throughput** (`results/bench_eval.md`, the evaluation host, 4 workers, 96 uncached lint-clean search children):
median 8–13 s per design for all tiers (lint ≈ 0.3 s, sim ≈ 3–6 s for all four TB tiers, formal ≈ 0.6–1 s,
synth ≈ 4–6 s), **≈ 350 designs/hour per worker**, 1,372/hour on 4 workers. Caveat: ccache was warm for the
testbench side of Verilator builds; truly novel designs still recompile the design.

Implication for Exp 3: a GRPO step of 64 completions costs ≈ 640 worker-seconds of scoring, i.e. ≈ 40 s on 16
cores or ≈ 160 s on the evaluation host's 4. Completions that fail lint cost ≈ 0.3 s, so early training (mostly broken
outputs) is cheaper. 200 steps × 64 completions ≈ 2.3 h of scoring on 16 cores — the CPU side should have
≥ 16 cores, or the reward server should run on a separate machine while the GPU generates.

**CPU dry run of GRPO** (SmolLM2-135M-Instruct, LoRA r=16, 2 steps × 2 completions, 256 tokens, popcount, formal
gate): the full loop ran (generation → HTTP reward → EDA tiers → GRPO update, exit 0, ≈ 78 s/step on CPU). Every
completion was unusable (reward −3, `frac_reward_zero_std = 1`), so the gradient was zero. This is the expected
failure of a too-small cold-start policy and the main design risk for Exp 3: **a group with no reward variance
gives no learning signal.** Mitigations, in order: (1) pick the base model by its baseline valid-design rate
(measure with `llm_search` once the API key exists, using the same model family); (2) warm-start with
`export_sft.py` data; (3) 2048+ completion tokens (256 truncated every completion in the dry run).

## Open items

- Pick the model family for both the API baseline and the RL policy (same family makes "before vs after RL" clean).
- Warm-start data is lzc/mul/popcount/rotl-heavy and small (≈ 390 distinct correct designs); held-out tasks must
  be excluded with `--holdout` if Exp 3 claims generalization.
- Reward server: identical completions in *different* concurrent batches can still race on one work directory
  (the trainer sends one batch at a time, so this does not arise in `train_grpo.py`).

## First GPU session (2026-10-16, Runpod RTX 3090 24 GB, community, $0.22/h, ~53 min, ~$0.20)

GPU worker (16 vCPU, CUDA 13.0 host, image `gatedrtl-rl:latest`), terminated after the
run. Raw data: `results/raw/pod_smoke_20261016/` on the evaluation host (not in git). Three setup bugs were found and fixed on
the pod: vLLM's FlashInfer sampler needs nvcc (`VLLM_USE_FLASHINFER_SAMPLER=0`), parallel first-time reference
evaluation raced (references now warmed serially), and TRL loaded the policy in fp32 (now bf16).

**Model selection** (`experiments/sample_baseline.py`; 20 samples x 10 tasks, temperature 0.8, thinking off,
prompt v1, formal-gated scoring):

| model | extracted | compiles | correct | correct & better than reference |
|---|---|---|---|---|
| Qwen/Qwen3-4B | 1.00 | 0.51 | **0.20** | 0 / 200 |
| Qwen/Qwen2.5-Coder-7B-Instruct | 0.99 | 0.53 | 0.10 | 1 / 200 (skid) |

Of Qwen3-4B's 39 correct designs, 18 score exactly 0 (same area as the reference) and the rest are worse; neither
model improves on the reference one-shot. Failures: Qwen3-4B 91 lint, 63 gate, 7 policy; Coder-7B 79 lint, 86
gate, 16 policy. Decision: **Qwen3-4B** as the RL base model (twice the correct rate, cheaper to train). Expect
GRPO's early signal to be correctness (-3/-2/0 within a group) with rare improvements; warm start and the
feedback loop are the levers if training stalls.

**GRPO memory check** (Qwen3-4B, LoRA r=16, colocated vLLM at 0.45 with sleep mode, groups of 8, micro-batch 2 x 4,
gradient checkpointing, 2048-token completions): 2 steps in 106 s; peak 19.2 GB allocated / 20.5 GB reserved of
23.6 GB (nvidia-smi peak 18.6 GB). The 16 rollouts scored -4 x1, -3 x3, -2 x10, -0.01, 0.0 (2 correct): groups
have reward variance, so the gradient is non-zero (loss -0.14, then 0.05). A "CUDA Error: invalid argument" line
from vLLM's sleep-mode allocator did not stop training. **Qwen3-4B GRPO fits on a 24 GB card.**

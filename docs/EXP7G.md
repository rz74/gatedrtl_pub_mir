# Exp 7g — does proof reward improve a supervised 13-bit detector?

Preregistered before study training or evaluation. [Exp 7f](../results/exp7f.md)
found that the diverse supervised adapters earned 91 proofs in 384 attempts on
13-bit specifications. In 43 of 48 groups, eight attempts included both reward
values. Those patterns guided the choice of difficulty and are excluded here.
This experiment asks whether a proof signal improves a model that already knows
a detector template. It cannot establish learning directly from the base model.

## Design

Use Qwen3-1.7B revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`. Start from
all three final diverse adapters from Exp 7f, seeds 2, 3 and 4. The runner pins
the configuration and tensor file hashes and verifies every loaded tensor before
continuation. Use the same seed for continuation as for the starting fit. Preserve
all source weights. Use a fresh optimizer in each trainable arm.

| Arm | Additional information per specification | Updates per seed |
|---|---|---:|
| Frozen SFT | None | 0 |
| Continued SFT | One verified shift-register and fill-counter solution | 48 |
| Proof-reward GRPO | Eight on-policy completions with binary proof rewards | 48 |

The two active arms see the same 96 fresh 13-bit specifications once each, paired
in the same shuffled order within a seed. Use two specifications per optimizer
update. Both continue the same all-linear rank-16 LoRA weights, alpha 32, with a
bfloat16 base, gradient checkpointing, AdamW, zero weight decay, gradient norm
limit 1, initial learning rate 0.00002 and linear decay with zero warmup. Report
the final adapters only. No early stopping for performance, seed replacement,
intermediate selection, new task hints, larger model or extra configurations.

Continued SFT uses answer-only cross-entropy including end of turn, microbatch
one and accumulation two. GRPO uses the pinned TRL trainer with loss type
`grpo`, group-normalized rewards, one iteration, KL coefficient zero, native
Transformers generation, microbatch two and accumulation eight. Each seed
generates 768 training responses, 2,304 in total. The policy receives the
original behavioral prompt with thinking disabled. Only an unbounded PROVEN
verdict earns one. All other valid outcomes earn zero. Tool errors invalidate
training. Supply no reference code, diagnostics, counterexamples or repair turns
to the GRPO policy. Report any all-zero training run even if the adapter is unchanged.

The comparison matches prompt order, prompt count, optimizer steps and evaluation
opportunities. SFT receives solutions and GRPO uses more sampled tokens and
verification work. Differences estimate the effect of the two complete procedures.
They cannot establish superiority at equal training compute.

## Evaluation

Use the original every-edge detector prompt with no length hint, thinking off,
temperature 1, top-p 1, no top-k and a 768-token answer limit during sampling.
Evaluate all nine final adapters in one vLLM engine with a 2,048-token context,
rotating the arm order across blocks of 32. Use eight matched sampling seeds per
prompt across all nine adapters. Assert adapter identity on every draw. Count
duplicates, rejections, missing code and cutoffs. No replacement attempts.

| Split | Lengths | Fresh patterns | Attempts per method across three seeds |
|---|---|---:|---:|
| Primary | 13 | 48 | 1,152 |
| Transfer | 12 and 14 | 16 each | 768 |
| Retention | 10 and 11 | 8 each | 384 |

All 192 assigned patterns are distinct up to complement and reversal, including
against earlier assignments. Within each split and length, balance first bit and
presence of a proper self-overlap. Keep original test sets sealed. The fingerprint
is `5f52d72cf2f6b0ad4638a4f09e5277f2c594f77c42b69348a2597b70675d9c75`.
The supervised demonstration file SHA-256 is
`d22c9cf47e3fdb8d25f5c922b90d7d6816c5d4b431f471280fa1bceac52df77e`.

## Decision rule

Apply the following two one-sided tests in a fixed sequence to the 13-bit split.

1. Does GRPO improve over the same frozen starting adapters?
2. Only if the first test passes, does GRPO also improve over continued SFT?

For each comparison average paired proof-rate differences equally over patterns,
seeds and draws. Under exchangeability flip each pattern's total difference
independently, keeping all 24 responses per method together within a pattern.
Use the exact upper tail including ties. Require p below .05, an absolute gain
of at least five percentage points and no negative seed difference. If any
compared adapter exceeds 2% timeout plus unknown on the primary split, mark
that comparison inconclusive. An untested second contrast is descriptive.
Failure to establish superiority cannot establish equivalence. Inference
conditions on these three starting adapters and their continuations.

Report all three paired differences and per-seed counts, mixed and solved groups,
statuses, tokens, cutoffs and matches to the demonstrated template. Report
transfer by length and any losses in familiar-length performance. These are
descriptive. Do not combine them with the primary result. Replay every training
score and evaluation verdict on CPU, requiring the same rewards, initial statuses
and extracted hashes. For evaluation retain the [existing rule](EXP7B_CHECKS.md)
for a known conversion failure. Cross-check all distinct evaluation successes
with Icarus on all n+1-bit streams after reset. Stop on unresolved errors or
disagreement. An incomplete study receives no confirmatory interpretation.

## Reproduction

Use the pinned flow and RL images. Set `SOURCE` to the Exp 7f root containing
`diverse_{2,3,4}/train/adapter` and use an unused output directory. Only the
adapter tensor and config files from the starting study are needed. Each fit and
evaluation runs in its own process. Replay the archived outputs locally.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
D=results/raw/exp7g
python -m experiments.exp7g audit --jobs 3
for seed in 2 3 4
do
  for method in sft grpo
  do
    /opt/rl/bin/python -m experiments.exp7g train "$D" --source "$SOURCE" --arm "${method}_${seed}" --jobs 6
  done
done
/opt/rl/bin/python -m experiments.exp7g sample "$D/draws.jsonl" --source "$SOURCE" --jobs 6
python -m experiments.exp7g replay "$D" --jobs 3
python -m experiments.exp7g verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7g analyze "$D/verified"
python -m experiments.exp7g crosscheck "$D/verified" --jobs 3
```

## Infrastructure amendment after the first attempt

The first attempt stopped before update 19 of the first GRPO continuation and
before any evaluation. ABC returned FAIL, but the witness converter lost the
miter output signal `actual[0]`. The trainer logged the affected batch and
stopped before using it. The generated detector had a final assignment that
held its output even during reset. This is a different error from the variable
bit selection conversion failure discussed in Exp 7b.

For this exact conversion signature only, retain the original error and require
two clean failures on the same elaborated design. Rerun ABC PDR with witness
conversion disabled and run SMTBMC with Yices in prove mode. Require a base-case
failure with a single trace containing an initial reset and an explicit binary
mismatch after initialization. The only possible recovery is FAIL with reward
zero. Missing evidence or any other training error still stops the run.
The unbounded success path is unchanged.

CPU replay of all 304 archived responses preserved every source hash and reward.
Only one initial status changed, from ERROR to a confirmed FAIL. Keep that
attempt separate. For a replacement, rerun all six fits from the same original
three adapters with the frozen prompts, seeds, order, update counts and decision
rules. Do not reuse any partial fit or combine attempts. Report the interruption
alongside any later result.

# Exp 7e — can supervised examples teach an overlapping detector?

Frozen before Qwen training or sampling on 2026-12-22. The original calibration and
three prompt studies ([7b](../results/exp7b.md), [7c](../results/exp7c.md), [7d](../results/exp7d.md))
produced zero proofs in 5,376 attempts. Those samples had different prompts and
length distributions. They motivate this pilot and are excluded from its comparison.

**Question.** Does one fixed supervised adapter improve the chance that a completion
implements a new specification from the trained length range? This tests whether a
model can apply a demonstrated design template. A positive result alone cannot establish
general FSM reasoning, independent discovery, optimization ability or the effect of RL.

## Training

Use Qwen3-1.7B revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`. The original Exp 7
`plain_long` training cell contains 96 every-edge detectors, 32 of length 10 and 64
of length 11. Use the original behavioral prompt and bare module header, without a
skeleton or extra hint. Each target is one complete SystemVerilog module in a code
fence. All targets use the same shift-register and fill-count construction. Each has
an independent prefix-automaton reference. Audit every exported answer with the actual
extractor and unbounded checker before training.

Training JSONL SHA-256 is
`75ba28779ce3ba6e6eccf4e090f1cd9c211c1a01697a0796969371db885ebd1d`.
Use answer-only cross-entropy including end of turn, with thinking off. Use seed 1,
bfloat16, gradient checkpointing, all-linear LoRA rank 16, alpha 32, AdamW with no
weight decay, learning rate 0.0001, one warmup step and linear decay. Clip gradient
norm at 1. Microbatch one, accumulate eight, three shuffled epochs, 36 updates.
Require all 96 examples, finite per-step losses and a finite, active final adapter.
Use the final adapter only. No tuning on evaluation, intermediate checkpoint selection,
additional demonstrations, reasoning traces or reinforcement learning.

## Evaluation

Use the same base model with and without the adapter. Both arms receive exactly the
same original behavioral prompts, grouped into alternating blocks of 32. Use eight
matched request seeds per pattern. Temperature 1, top-p 1, no top-k, thinking off,
2,048 context and 768 completion tokens. There are 704 attempts per arm. Count every
completion, including duplicates, cutoffs and invalid outputs.

| Group | Patterns | Draws per arm | Purpose |
|---|---:|---:|---|
| Fresh, 10–11 bits | 48 | 384 | Primary generalization comparison |
| Shorter, 6–7 bits | 16 | 128 | Fewer history bits and a smaller counter |
| Longer, 12–13 bits | 16 | 128 | More history bits at the trained counter width |
| Seen, 10–11 bits | 8 | 64 | Recall check only |

The fresh groups exclude all previously assigned complement and reversal orbits,
including all original training, calibration, test, extrapolation and transfer tasks
where applicable. Balance within each group by length, first bit and proper self-overlap.
The seen prompts are four fixed examples per trained length chosen by hash order and
never pooled with the other groups. Evaluation manifest SHA-256 is
`9179d959c8defa62b137997e7c13e19b44c22fec5d83a2053d732785b0d0fffb`.
The original held-out evaluations remain sealed. The length probes test changes in
size, including how faithfully the model adapts widths and literals. Shorter patterns
can still be hard when their widths were absent from training.

## Decision

Only the unbounded reset-aware proof earns credit. On the 48 primary patterns compare
SFT minus base proof rates over all draws. Flip the sign of each pattern's total paired
difference independently under exchangeability. Use the exact one-sided upper tail
including ties. Support requires at least five percentage points of improvement and
p below .05. Report inconclusive if either primary arm exceeds 2% timeout plus unknown.
The test is conditional on one fitted adapter. It cannot estimate variation over
training seeds. The other three comparisons are descriptive.

Require a complete schedule and CPU replay with the same initial statuses, rewards
and extracted hashes. Retain the [two-counterexample rule](EXP7B_CHECKS.md) for the known
conversion error. Confirm long counterexamples with the full prefix check introduced
in Exp 7c. Stop on any other unresolved error. No replacement draws after inspection.
Verify proven designs on the directed and random vectors and the preceding-bit controls.

Report status counts, proof rate conditional on reaching a verdict, token usage, cutoffs,
mixed and solved groups and distinct proven sources. Break down results by length and
leading bit. Among proofs, count exact training source hashes and answers matching the
canonical solution for their own task after removing whitespace. A new source hash can
still be a template instantiation.

## Interpretation

- If the seen prompts fail too, inspect loss, adapter activation and output format before
  drawing a capacity conclusion. One unsuccessful schedule cannot rule out learning.
- If seen performance is high but fresh performance is poor, investigate literal copying
  and pattern diversity before increasing difficulty.
- If fresh results are strong but length transfer collapses, train on a wider range of
  lengths before claiming length generalization.
- For further calibration look for 15–60% proofs and at least half the groups with both
  rewards. High success with little reward variation motivates harder specifications.
  A supervised starting point changes the RL hypothesis. No result here triggers training
  with a proof-only reward.

## Reproduction

Run the audit and tests in the flow image. Load the pinned model snapshot in the RL
image per the Exp 7 preflight. Use a new output directory. Run training and inference
as separate processes, then replay on CPU.

```bash
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
pytest -q tests/test_exp7e.py
python -m experiments.exp7e_audit --jobs 3
D=results/raw/exp7e
mkdir -p "$D"
/opt/rl/bin/python -m experiments.exp7e train "$D/train"
/opt/rl/bin/python -m experiments.exp7e sample "$D/draws.jsonl" --jobs 6
python -m experiments.exp7e verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7e analyze "$D/verified"
```

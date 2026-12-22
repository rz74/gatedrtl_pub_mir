# Exp 7f — does varying detector lengths improve transfer?

Frozen before training and sampling. [Exp 7e](EXP7E.md) produced 250 proofs in 384
fresh draws at trained lengths and zero in 128 longer draws. That study used one
training seed. Here we repeat the original training with three new seeds, then
compare each fit with an equally sized curriculum that includes shorter and longer
examples. The pilot contributes no observations to this comparison.

## Six fits

Start each fit independently from Qwen3-1.7B revision
`70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`. Use seeds 2, 3 and 4 in both
curricula with the [7e training recipe](EXP7E.md). Use original behavioral prompts,
no extra hints, answer-only loss, all-linear LoRA rank 16 and alpha 32, bfloat16,
AdamW at 0.0001, no weight decay, one warmup step and linear decay. Train three
epochs with microbatch one and accumulation eight. Require 96 verified examples,
36 updates, finite losses and distinct, active final adapters. No checkpoint selection.

| Curriculum | 7 bits | 10 bits | 11 bits | 13 bits | Supervised tokens per epoch |
|---|---:|---:|---:|---:|---:|
| Narrow | 0 | 32 | 64 | 0 | 14,208 |
| Diverse | 24 | 16 | 32 | 24 | 14,112 |

Keep half of each original length by deterministic hash order at the same row
indices. Replace the remaining rows with new patterns, balanced by leading bit,
with 18 overlapping and six non-overlapping patterns per added length. There are
only six unused non-overlapping seven-bit orbits. Matching examples and updates
leaves a 0.68% difference in answer tokens. This measures the combined curriculum
change. It cannot isolate the effect of any single length or of reduced exposure
to familiar lengths.

Training JSONL SHA-256 values

- Narrow `75ba28779ce3ba6e6eccf4e090f1cd9c211c1a01697a0796969371db885ebd1d`
- Diverse `8e28b678f5ad94c3f8082672283a3ecb002b3df4c1084e194d7bd7e7b7780994`

## Matched evaluation

All 96 evaluation patterns exclude complement and reversal orbits from both
curricula and all earlier assignments. Keep the original test and transfer sets
sealed. Balance each length by leading bit and presence of proper self-overlap.

| Purpose | Bits | Patterns | Draws per model |
|---|---|---:|---:|
| Primary, skipped length | 12 | 32 | 256 |
| Replication at familiar lengths | 10 and 11 | 16 each | 256 |
| Direct exposure in diverse training only | 13 | 16 | 128 |
| Extrapolation for both curricula | 14 | 16 | 128 |

Evaluation fingerprint
`286923f8b81cfce253c70788eeb4311e5f059189c63e3658eec919826254005e`.
Use a single shared base arm and six adapters. Each gets the same eight sampling
seeds per prompt, with a rotating arm order in blocks of 32. Check the adapter name
and ID on every response. Use thinking off, temperature 1, top-p 1, no top-k,
context 2,048 and at most 768 generated tokens. Count all 5,376 draws, including
invalid and duplicate answers. Only an unbounded PROVEN verdict earns one point.
Require complete replay and matching hashes, rewards and initial verdicts. Apply
the [existing recovery rule](EXP7B_CHECKS.md) for the known conversion failure.
Stop on any other error or simulation disagreement. Cross-check each distinct
successful design per task on every input stream of length n+1 after reset.

## Decision and interpretation

On 12-bit prompts, average diverse minus narrow proof rates equally across the
three fitted seed pairs. For the one-sided exact sign-flip test, sum all paired
differences within each pattern and flip each of the 32 pattern totals independently
under exchangeability. Include ties in the upper tail. Support requires an average
gain of at least five percentage points, p below .05 and no negative seed difference.
Call the result inconclusive if any fitted arm exceeds 2% unknown plus timeout on
this split. The inference is conditional on six fitted adapters. Report every seed
and avoid treating draws or adapters as independent pattern replicates.

Report narrow minus base on familiar lengths and per-length proof rates, mixed
groups and template matches. Also report changes at 13 and 14 bits. These are
descriptive. A gain confined to 13 bits would suggest direct exposure helps.
A gain at 12 alone would leave extrapolation open. Neither establishes broader
FSM reasoning. Assess any loss at 10 and 11 before recommending a curriculum.
Any subsequent reinforcement learning requires a separate protocol.

## Reproduction

Use the pinned flow and RL environments as in [7e](EXP7E.md), with the same
model snapshot. Use a new directory for every execution.

```bash
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
pytest -q tests/test_exp7*.py tests/test_fsm.py tests/test_replay_exp7.py
python -m experiments.exp7f audit --jobs 3
D=results/raw/exp7f
for arm in narrow_2 diverse_2 narrow_3 diverse_3 narrow_4 diverse_4
do
  /opt/rl/bin/python -m experiments.exp7f train "$D" --arm "$arm" || exit 1
done
/opt/rl/bin/python -m experiments.exp7f sample "$D/draws.jsonl" --jobs 6
python -m experiments.exp7f verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7f analyze "$D/verified"
python -m experiments.exp7f crosscheck "$D/verified" --jobs 3
```

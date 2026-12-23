# Exp 7q — can three stall rules teach the fourth?

[Exp 7p](../results/exp7p.md) found that our paired supervised adapters
could change the hit assignment on request. They proved none of 2,304
requests to discard history. We now demonstrate discarding history and
retaining the hit separately, withholding the combination. This tests
composition within one shift-register task family with fixed wording.
It cannot establish general language understanding or transfer to new
state machine families.

## Training

Start with the three paired Qwen3-1.7B adapters from [Exp 7o](EXP7O.md)
for seeds 2, 3 and 4. Check weights and configurations against
[the Exp 7p hashes](../experiments/exp7p.py). Preserve the ports,
four prompt variants, reset and sampling semantics from
[Exp 7p](EXP7P.md). Only the invalid-cycle sentence varies for a given
target. Reset always takes priority.

| On a non-reset invalid edge | Clear hit | Retain hit |
|---|---|---|
| Hold history | Train | Train |
| Discard history | Train | **Withhold** |

* **Frozen** leaves each starting adapter unchanged.
* **Repeat** shows each target three times with hold/clear.
* **Three** shows each target once with each of the three training rules.

Use the same 48 training words as Exp 7o, 16 each at lengths 10, 11
and 13. Each answer uses a shift register and a fill counter. The stall
branch clears both registers when discarding history. Output retention
uses a self-assignment. All three branches use the same block syntax.
The withheld rule is excluded from both training files and from model
selection. Its reference and positive control are for verification only.
The combination was evaluated previously on other targets and
pretraining exposure is unknown.

Use the [Exp 7o supervised settings](EXP7O.md) with one seeded shuffle
of 144 slots per continuation, 72 updates, fresh optimizer state, rank
16 LoRA, initial learning rate 0.00002, accumulation two and answer-only
loss. The target occupies the same slots before shuffling in both fits.
Repeat has 23,856 supervised tokens and Three has 24,240. Use all six
final adapters without selection. Validate hashes, data, losses,
step counts and changed tensors. No reinforcement learning.

| Frozen artifact | SHA-256 |
|---|---|
| Manifest | `caa5724ac253980a050245f8d67797d4311871629d3f5cf4bfeaef5d62dbd863` |
| Repeat file | `9bb5562d4401f68d7f05a40449e56699241142e1a0a594d91870a5c37fc570bc` |
| Three file | `5e794ab752571bd862553889215f0f23e5da167c569cffc1a6071c3175dbff08` |

## Evaluation

Preserve the sealed splits. Draw 24 fresh targets each at 12 and 14 bits,
six per leading-bit and self-overlap combination. Exclude prior assignments
through Exp 7p under reversal and complement. Both lengths were evaluated
previously and excluded from all supervised stages.

Match the same eight sampling seeds per target across all four rules
and nine adapters. Rotate the adapter and rule order in blocks as in
Exp 7p. Generate whole modules without prefills, feedback or repairs.
Use the Exp 7p sampling settings, including the 768-token limit. Retain
all 13,824 responses, including duplicates, cutoffs and missing code.

Use the [same proof gate and independent checks](EXP7P.md#scoring-and-behavior-identification).
Only an unbounded proof for the requested rule earns credit. Replay
every verdict, identify other behaviors with separate proofs and
independently simulate all distinct successful sources per task.
Stop on disagreement, missing data, inconclusive alternative proofs
or unresolved errors. As in Exp 7p, allow diagnosis of an empty-detail
tool error only on matching CPU replay and independent Verilator
confirmation that a loop condition is always true. Preserve ERROR,
zero reward, the source hash and unclassified behavior. Count errors,
unknowns and timeouts together for the uncertainty limit.

## Criteria fixed before fitting

Require all the following at **each** length for the joint objective.

1. On discard/keep, Three must beat each of Frozen and Repeat by at
   least five percentage points with no declining seed. Require exact
   one-sided p below .025 for each comparison, correcting for two
   claims. Under exchangeability flip pattern totals, keeping the
   24 paired draws per pattern together and including ties in the tail.
2. On discard/clear and separately discard/keep require at least 50%
   proofs from Three and at least half the targets solved once or
   more per fit seed in eight attempts.
3. On each hold-history rule require at least 80% proofs from Three
   with a loss relative to Frozen of at most five percentage points
   overall and ten per seed. These operational thresholds allow for
   the observed 81.6% familiar-rule score at 12 bits in Exp 7p.
4. Require at least 288/576 matched sets with **all four** requested
   rules proven for Three. A set fixes the target, adapter and sampling
   seed. This checks that retaining other behaviors accompanies success
   on the withheld instruction.

If any relevant seed exceeds 2% unresolved attempts for a rule and
length, treat the overall decision as inconclusive. Include Three and
Frozen for every rule and Repeat for the withheld rule. Report
individual outcomes, proven behaviors, solved and mixed groups,
training checks, verdicts and token counts. Inference is conditional
on these three fits. Matched generation seeds do not make individual
responses independent.

## Reproduction

Use the pinned environments, with `$SOURCE/paired_{2,3,4}/adapter`
from Exp 7o. Use a fresh directory for `$D`.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
python -m experiments.exp7q audit --jobs 3
mkdir "$D"
for arm in repeat_2 three_2 repeat_3 three_3 repeat_4 three_4
do
  /opt/rl/bin/python -m experiments.exp7q train "$D" --arm "$arm" --source "$SOURCE"
done
/opt/rl/bin/python -m experiments.exp7q sample "$D/pilot.jsonl" --source "$SOURCE" --jobs 6
python -m experiments.exp7q verify "$D/pilot.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7q crosscheck "$D/verified" --jobs 3
python -m experiments.exp7q analyze "$D"
```

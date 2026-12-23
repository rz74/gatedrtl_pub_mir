# Exp 7o — can paired supervision teach gated sampling while retaining every-edge behavior?

[Exp 7n](../results/exp7n.md) found 22 proofs across 3,456 gated draws.
The supervised continuations handled every-edge tasks well but rarely
adapted to valid. Here we change the supervised examples and keep the
architecture and evaluation format fixed. No reinforcement learning.

## Three arms per seed

Use the three [Exp 7l](EXP7L.md) literal-trained SFT adapters on the
same Qwen3-1.7B base, seeds 2, 3 and 4. Verify their weight and
configuration hashes against the supervised entries in [the frozen
checkpoint list](../experiments/exp7m.py). Choose these strong starting
points to make loss of the original behavior measurable.

* **Frozen** uses the original adapter unchanged.
* **Repeat** continues supervised training with two copies of the
  every-edge solution for each of 48 patterns.
* **Paired** replaces the second example for each pattern with the
  same target under valid gating. The history and fill counter must
  hold during a stall, the output must clear and reset must take priority.

Use a fixed subset of the Exp 7l training words. Choose 16 each at
10, 11 and 13 bits, with six overlapping and two non-overlapping per
leading bit at each length. Within each stratum take the smallest hashes
of the study tag and original task key. Use the English length format
from Exp 7n throughout. Give answers in the verified shift-register
style. Each paired solution adds a port and an invalid-edge branch.
The repeat control matches training word identities and frequencies,
number of examples, optimizer steps, prompt format and training seeds.
The longer gated prompt and answer entail more tokens. This tests the
effect of including gated examples in a paired curriculum. It cannot
establish whether pairing helps over other mixed curricula.

Fit each continuation independently from its own frozen start. Use the
Exp 7l supervised settings with one seeded shuffle of 96 slots, identical
between methods for each seed. Pairs need not be adjacent after shuffling.
Use one epoch, 48 updates, answer-only loss, microbatch one, accumulation
two, rank 16 LoRA, bfloat16 base, gradient checkpointing, fresh AdamW,
zero weight decay, norm limit one and linear decay from 0.00002 without
warmup. Use all six final fits without selection. Verify full prompt
coverage, finite losses, update counts, adapter changes and hashes.

Study manifest `83718751f554c669ebfe682bc901854e8b44c2441a26168886381211047a93a2`.

| Training data | SHA-256 |
|---|---|
| Repeat | `6383a6778f3ac93ad9949797a3e44c3ca57280722711feacbb538c355349d962` |
| Paired | `6d8fd15974fc47eb1b0b4b572243b8caa06fa86d816141f539f4060cd886eb63` |

## Transfer and retention

Keep all original holdouts sealed. Take 24 fresh 12-bit and 24 fresh
14-bit patterns, six per first-bit and overlap combination, excluding
all earlier assigned orbits through Exp 7n under reversal and complement.
Neither length appeared in the supervised stages. Earlier evaluations
used these lengths. Pretraining exposure is unknown.

Use the [Exp 7n prompts, sampling, formal gate and independent simulation](EXP7N.md).
Each target is tested under both rules using all nine adapters in one
engine. Match the eight sampling seeds per target across all arms and
rules, rotating block order. Generate full answers without prefills or
repairs. Keep all draws, including invalid responses and cutoffs at 768
new tokens. Only unbounded proof earns one point. Replay all 6,912
responses on CPU, independently check every distinct proof and stop on
disagreement, unresolved errors or incomplete data.

## Decisions fixed before fitting

1. **Adaptation.** Compare paired against frozen and separately against
   repeat on gated tasks. Each claim requires a gain of at least five
   percentage points, no declining seed and exact one-sided p below
   .025 at **each** length. Flip paired pattern totals under exchangeability,
   keeping all 24 observations per pattern together. Include ties in
   the upper tail. The threshold accounts for two claims.
2. **Gated reliability.** Use the Exp 7n operational criterion. Require
   at least 50% proof rate per length and at least half the patterns
   solved in eight draws for each seed at each length.
3. **Retention.** At each length require at least 90% every-edge proofs
   for paired SFT, with a loss relative to frozen of at most five
   percentage points overall and ten points for any seed. Report
   paired against repeat descriptively. These thresholds describe
   observed performance and do not establish statistical equivalence.

Report the joint objective as met only when both adaptation contrasts,
paired reliability and both retention checks pass. Report each outcome
separately. A relevant seed with over 2% unknowns plus timeouts at a
tested length makes that decision inconclusive. Inference is conditional
on the three fitted starts. Report statuses, cutoffs, tokens, mixed and
solved groups, joint outcomes, training checks and directed probes.

## Reproduction

Use pinned environments and the three original adapters at
`$SOURCE/sft_{2,3,4}/adapter`. Use a fresh run directory.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
python -m experiments.exp7o audit --jobs 3
mkdir "$D"
for arm in repeat_2 paired_2 repeat_3 paired_3 repeat_4 paired_4
do
  /opt/rl/bin/python -m experiments.exp7o train "$D" --arm "$arm" --source "$SOURCE"
done
/opt/rl/bin/python -m experiments.exp7o sample "$D/draws.jsonl" --source "$SOURCE" --jobs 6
python -m experiments.exp7o verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7o crosscheck "$D/verified" --jobs 3
python -m experiments.exp7o analyze "$D"
```

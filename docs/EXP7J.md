# Exp 7j — how much of the detector prefix is needed?

[Exp 7i](../results/exp7i.md) found a large improvement from supplying the
module interface and first history declaration. The prefix also supplied
formatting and a variable name. This inference-only follow-up asks what
adding a packed range does when the header is already present.

## Fixed design

Use the [Exp 7i adapters and sampling protocol](EXP7I.md) unchanged.
Freeze all nine weight and configuration pairs. Use 24 new 12-bit and
24 new 14-bit patterns, six per combination of leading bit and proper
self-overlap at each length. Exclude all earlier assignments through
Exp 7i and their reversal and complement orbits. These lengths were absent
from both fine-tuning stages, though previously evaluated.

Manifest `224859de9bf76f3b6480a89ae2491d685d912062431d5d5af6203f11b3865984`.

All conditions give the original behavioral prompt. Start each assistant
response with the opening sv fence, a newline, the specified module header
and another newline. Vary where the supplied answer stops.

| Condition | Additional assistant text after the header newline | Supplied tokens including fence and header |
|---|---|---:|
| Header | None | 17 |
| Range | Two spaces then `logic [11:0]` or `logic [13:0]`, ending at the closing bracket | 25 |
| Declaration | The range condition followed by one space, `history;` and a newline | 27 |

The range condition gives the data type and required packed range of the
demonstrated implementation. It leaves the variable name and subsequent
logic to the model. The declaration condition repeats the Exp 7i prefix
on fresh tasks. The comparison of range to header includes the effect of
supplying the type and syntax. It cannot establish a pure effect of just
the numeric value. None of these conditions measures design from scratch.

## Analysis fixed before sampling

Use 10,368 paired draws as in Exp 7i, including eight samples per pattern
and adapter in every condition. Use identical sampling seeds across all
27 adapter and condition combinations for each pattern and draw. The
768-token limit applies to newly generated tokens. Count the prefix as
input and reattach it once before extraction. Score all responses including
cutoffs and duplicates. Use the original proof-only reward and recovery
rules. Require CPU replay and independent Icarus agreement before reporting.

Apply the Exp 7i decision rule to three GRPO contrasts on the new draws only.

1. Range over header tests the added value of the type and packed range.
2. Declaration over header tests the full declaration given common formatting.
3. Declaration over range tests the extra value of naming and closing it.

Require each contrast to gain at least five percentage points at **each**
length with no declining seed. At each length compute the exact one-sided
sign-flip tail including ties under exchangeability, grouping three seeds
and eight draws into one total per pattern. Require p below .05/3 at each
length. Mark a contrast inconclusive if any compared adapter exceeds 2%
unknowns plus timeouts at either length. No pooled rescue or equivalence
claim. Report supervised comparisons descriptively.

Report proof rates by seed and length, solved and mixed groups, statuses,
cutoffs, tokens, declaration matches and proofs by leading bit. Check
literal copying and demonstrated template use with the same source
diagnostics as Exp 7i. These descriptive checks never affect rewards.
Keep all original test splits sealed.

## Reproduction

Use the same staged adapters, pinned images, model snapshot and environment
as Exp 7i with a new output directory.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
python -m experiments.exp7j audit --jobs 3
mkdir "$D"
/opt/rl/bin/python -m experiments.exp7j sample "$D/draws.jsonl" --adapters "$ADAPTERS" --jobs 6
python -m experiments.exp7j verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7j crosscheck "$D/verified" --jobs 3
python -m experiments.exp7j analyze "$D/verified"
python -m experiments.exp7i_diagnostics "$D/verified" --study exp7j
```

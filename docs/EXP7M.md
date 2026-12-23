# Exp 7m — does the transfer gain survive a change of notation?

[Exp 7l](../results/exp7l.md) found large gains with a sized binary
literal. Removing the size and the literal syntax together eliminated
the gain. Here we keep the size available in every prompt and test
two changes to its presentation. No additional training.

## Conditions

All arms generate the full answer. Change only the description of the
target in the original behavioral specification. For example, the three
forms of one 12-bit target are

| Condition | Text after “end in” |
|---|---|
| Lowercase, training format | `12'b001010011011` |
| Uppercase | `12'B001010011011` |
| English | `the 12-bit pattern 001010011011` |

The first two forms differ by one character and have equal input token
counts. The third supplies the length adjacent to the digits, adding
three tokens compared with the literal and removing the ready-to-copy
literal syntax. All forms specify the same pattern, reset, overlaps and
output timing. Use no answer prefix or repair.

## Data and model

Use the same three original Exp 7f diverse starts and the six new
Exp 7l continuations, all frozen by weight and configuration hashes.
Exclude the archived plain-trained continuations. Use 24 fresh patterns
each at 12 and 14 bits, with six per combination of leading bit and
self-overlap, excluding every prior assignment through Exp 7l up to
reversal and complement. Keep the original holdouts sealed. No
fine-tuning stage saw these lengths. Earlier evaluations tested the
lengths and pretraining exposure is unknown.

Manifest `36621b653f60d9e5c67524e8758e5aba64d420c25f9bd2b660a73716f2974e11`.

Use the [Exp 7i sampling and verification settings](EXP7I.md) with
10,368 draws. Pair the same eight sampling seeds across all three
conditions and nine adapters, rotating order in blocks of 32. Each
condition occupies each position twice per adapter and length.
Generate up to 768 new tokens. Retain all cutoffs, duplicates, missing
code and rejections. Only an unbounded proof earns credit. Apply the
predeclared witness recovery, replay all responses on CPU and check
all distinct proofs independently on every n+1-bit stream after reset.
Stop on disagreement, unresolved tool errors or incomplete data.

## Decisions fixed before inference

Test four claims. For each of **uppercase** and **English**, compare
literal-trained GRPO with frozen SFT, and separately compare literal-trained
SFT with frozen SFT. Use the identical input form on both sides of each
comparison. For each claim require at least five percentage points of
gain, no declining seed and exact one-sided p below .05/4 at **each**
length. Flip each pattern total independently under exchangeability,
keeping its three seeds and eight draws together. Include ties in the
upper tail. Mark a comparison inconclusive if any compared adapter exceeds
2% unknowns plus timeouts at either length. The Bonferroni threshold
covers the four claims. Inference is conditional on these fitted starts.

These are tests of improvement over the frozen model within a notation.
They cannot establish equivalence between notations. Report lowercase
results as a descriptive replication, and changes from lowercase to the
other two inputs descriptively. Also report seeds, leading-bit groups,
mixed and solved groups, statuses, token use, cutoffs, declaration sizes
and literal copying. The source audit recognizes either binary base letter.
It has no role in determining reward.

## Reproduction

Use the Exp 7f starting directory for `STARTS` and the completed Exp 7l
run for `FITS`. Use new staging and run directories with the pinned images.

```bash
set -eu
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
python -m experiments.exp7m audit --jobs 3
python -m experiments.exp7m stage "$ADAPTERS" --starts "$STARTS" --fits "$FITS"
mkdir "$D"
/opt/rl/bin/python -m experiments.exp7m sample "$D/draws.jsonl" --adapters "$ADAPTERS" --jobs 6
python -m experiments.exp7m verify "$D/draws.jsonl" --dest "$D/verified" --jobs 3
python -m experiments.exp7m crosscheck "$D/verified" --jobs 3
python -m experiments.exp7m analyze "$D/verified"
python -m experiments.exp7i_diagnostics "$D/verified" --study exp7m
```

# Exp 7i — supplying the history declaration improved detector completion at both unseen lengths

**Starting the answer through the history declaration raised the GRPO
adapters' proof rate from 9.7% to 87.3% at 12 bits and from 12.0% to
91.7% at 14 bits.** The numeric length hint alone had opposite effects
at the two lengths. Both supervised baselines also improved substantially
with the declaration. All weights stayed fixed.

[Preregistered design](../docs/EXP7I.md) · [Aggregate results](exp7i.json) ·
[Exploratory source counts](exp7i_diagnostics.json) · [Previous study](exp7h.md)

## What the model received

Every condition specified the same overlapping detector, clock, reset and
output timing. **Plain** gave the original behavioral prompt. **Length**
appended one sentence giving the number of bits. **Prefix** kept the
original user prompt and supplied the beginning of the assistant's answer,
including the opening code fence. For a 12-bit request the supplied RTL was

```sv
module detector(input logic clk, rst, din, output logic hit);
  logic [11:0] history;
```

The 14-bit version used `[13:0]`. The model still had to generate the
remaining state, reset, transitions, match timing, pattern comparison
and module ending. The formal checker graded the complete implementation.

## Proofs on fresh specifications

| Bits | Adapter | Plain | Length | Prefix |
|---|---|---:|---:|---:|
| 12 | Frozen SFT | 45/576 (7.8%) | 20/576 (3.5%) | 456/576 (79.2%) |
| 12 | Continued SFT | 26/576 (4.5%) | 11/576 (1.9%) | 518/576 (89.9%) |
| 12 | GRPO | 56/576 (9.7%) | 32/576 (5.6%) | 503/576 (87.3%) |
| 14 | Frozen SFT | 79/576 (13.7%) | 211/576 (36.6%) | 485/576 (84.2%) |
| 14 | Continued SFT | 45/576 (7.8%) | 240/576 (41.7%) | 549/576 (95.3%) |
| 14 | GRPO | 69/576 (12.0%) | 269/576 (46.7%) | 528/576 (91.7%) |

These are per-draw proof rates for Qwen3-1.7B with the nine adapters from
Exp 7h. Each cell used 24 fresh patterns, three training seeds and eight
draws per pattern and seed. Patterns were balanced by leading bit and
self-overlap, excluding earlier assignments, reversals and complements.
Both lengths were absent from the supervised and reinforcement learning
stages. Pretraining exposure is unknown.

## Preregistered GRPO comparisons

| Contrast | Bits | Gain in percentage points | Patterns improved / tied / worse | Exact one-sided p |
|---|---:|---:|---:|---:|
| Length minus plain | 12 | −4.17 | 7 / 4 / 13 | 0.96149 |
| Length minus plain | 14 | +34.72 | 15 / 2 / 7 | 0.000389 |
| Prefix minus plain | 12 | +77.60 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Prefix minus plain | 14 | +79.69 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Prefix minus length | 12 | +81.77 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Prefix minus length | 14 | +44.97 | 19 / 3 / 2 | 8.11 × 10⁻⁶ |

**Prefix beat each alternative under the joint decision rule.** Length
did not establish superiority over plain because it missed the 12-bit
criterion. We required a gain of at least five points, no declining seed
and p below .05/3 at each length. The exact sign-flip test under
exchangeability keeps all 24 observations for one pattern together.
The 48 pattern comparisons of prefix against plain were all positive.

Inference is conditional on these three fitted GRPO adapters. Comparisons
for the supervised adapters are descriptive. Continued SFT had the highest
prefix rate at both lengths. This study provides no evidence that GRPO
is necessary for successful completion with this scaffold.

## Seeds and coverage

Each cell lists proofs for seeds 2, 3 and 4 out of 192 each, followed by
**mixed / solved** group counts out of 72. Each group contains eight
draws for one pattern and seed. A mixed group has both rewards. A solved
group has at least one proof.

| Bits | Adapter | Plain | Length | Prefix |
|---|---|---|---|---|
| 12 | Frozen SFT | 16, 14, 15 · 34/34 | 3, 11, 6 · 15/15 | 150, 156, 150 · 50/66 |
| 12 | Continued SFT | 11, 8, 7 · 25/25 | 4, 4, 3 · 10/10 | 172, 173, 173 · 12/67 |
| 12 | GRPO | 33, 10, 13 · 30/30 | 9, 15, 8 · 22/22 | 173, 165, 165 · 30/69 |
| 14 | Frozen SFT | 32, 23, 24 · 50/50 | 66, 76, 69 · 41/42 | 162, 164, 159 · 48/72 |
| 14 | Continued SFT | 9, 24, 12 · 33/33 | 57, 97, 86 · 35/44 | 182, 183, 184 · 22/72 |
| 14 | GRPO | 28, 22, 19 · 41/41 | 90, 89, 90 · 39/46 | 174, 177, 177 · 35/72 |

## What the length hint changed

The preregistered declaration check counts extracted sources beginning with
the demonstrated module header and requested history width after whitespace
removal. Each cell gives the number of matching declarations out of 576 draws.

| Bits | Adapter | Plain | Length | Prefix |
|---|---|---:|---:|---:|
| 12 | Frozen SFT | 55 | 70 | 576 |
| 12 | Continued SFT | 30 | 67 | 576 |
| 12 | GRPO | 63 | 82 | 575 |
| 14 | Frozen SFT | 91 | 439 | 576 |
| 14 | Continued SFT | 47 | 376 | 576 |
| 14 | GRPO | 77 | 448 | 576 |

For 12-bit GRPO draws the numeric hint increased the frequency of the
demonstrated declaration, yet proofs among those matches fell from 56/63
to 24/82. For 14-bit draws the hint produced 448 matching declarations,
249 of which proved correct. Every extracted prefix response retained
the supplied declaration. One cutoff yielded no extracted code. The
aggregate also reports other widths, unmatched sources and their proofs.

### Exploratory check of the leading bit and literal digits

After seeing the results, we split by the first requested bit and inspected
the written digits of the binary literal. The table shows 14-bit GRPO
responses. Each leading-bit group contains 12 patterns and 288 draws.

| Condition | Proofs, starts with 0 | Proofs, starts with 1 | Exact digits, starts with 0 | Exact digits, starts with 1 |
|---|---:|---:|---:|---:|
| Plain | 31 | 38 | 276 | 274 |
| Length | 31 | 238 | 10 | 280 |
| Prefix | 268 | 260 | 286 | 286 |

The 200 additional 14-bit GRPO proofs with the numeric hint all came
from the net gain on patterns starting with 1. On patterns starting
with 0, 102 hinted responses flipped only the first digit, 75 prepended
a 1 and 29 dropped the first digit. Frozen and continued SFT also had
large gaps in hinted 14-bit proofs, respectively 17 versus 194 and
28 versus 212. The same hint at 12 bits produced an 11-bit history
in 384/576 GRPO draws.

The literal check requires exactly one matching decimal-sized binary
literal with uninterrupted 0/1 digits after stripping comments. It compares
the written digits independently of the declared size. SystemVerilog sizing
can pad or truncate a literal, so a digit difference alone cannot determine
correctness. The first-bit analysis is descriptive and uses a small number
of distinct patterns. It does not identify why the hint had this effect.

The successful completions were close to the supervised construction.
Of 1,031 GRPO prefix proofs across both lengths, 573 matched the full
demonstrated source after whitespace removal. Allowing only the fill-counter
declaration width to vary increased this to 981. These source checks had
no effect on proof credit.

## Interpretation and next experiment

The intervention establishes that these adapters can often complete a
familiar detector construction at previously untrained lengths. The prefix
supplies the answer format, interface, variable name and a width choice.
This experiment cannot isolate which part caused the improvement or
establish autonomous generalization to other FSM families.

A useful next control is to supply the opening fence and module header alone,
then compare against the same header plus the history declaration on fresh
patterns. Keep the adapters fixed and preregister leading-bit strata. That
would measure the added value of the declaration after accounting for the
shared formatting and interface.

## Verification and reproduction

| Condition | Proofs | Counterexamples | Rejected | No code | Cutoffs | Input tokens | Generated tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plain | 320 | 2,104 | 1,023 | 9 | 9 | 722,304 | 531,538 |
| Length | 783 | 1,031 | 1,633 | 9 | 9 | 756,864 | 534,612 |
| Prefix | 3,039 | 336 | 80 | 1 | 1 | 815,616 | 428,561 |

All conditions had a 768-token generation limit. The hint added 10 input
tokens and the prefill added 27. All 19 cutoffs stayed in the denominator.

All 10,368 draws replayed identically on CPU. Two 12-bit responses from
GRPO seed 4, one plain and one with the declaration, needed the existing
witness recovery. ABC and Yices confirmed failure with a false hit after
reset and each received zero credit. No timeouts, unknowns or unresolved
errors remained. Icarus independently checked 454 distinct successful
specification and source pairs over every binary stream of length n+1
after reset. All 10,403,840 streams and 163,479,552 clock edges agreed.

Follow the [protocol commands](../docs/EXP7I.md) to regenerate the primary
aggregate. For the separate exploratory counts run
`python -m experiments.exp7i_diagnostics "$D/verified"` after replay.

# Exp 7j — supplying the packed range accounted for most of the detector completion gain

**With the module header already supplied, adding the register type and
packed range raised GRPO proof rates from 6.3% to 87.0% at 12 bits and
from 13.4% to 91.5% at 14 bits.** Finishing the declaration with the
variable name and semicolon added zero and three proofs respectively
out of 576 per length. Both supervised baselines also benefited.

[Preregistration](../docs/EXP7J.md) · [Aggregate](exp7j.json) ·
[Source diagnostics](exp7j_diagnostics.json) · [Previous study](exp7i.md)

## What changed

We kept the same behavioral specification and varied where the supplied
answer stopped. Each started with the opening sv fence, the required
module header and a newline. For example, on a 12-bit request the three
conditions were

| Condition | Text added after the header | Model must generate |
|---|---|---|
| Header | Nothing | All declarations and logic |
| Range | `  logic [11:0]` | Variable name, rest of the declaration and all remaining RTL |
| Declaration | `  logic [11:0] history;` and a newline | Remaining declarations and logic |

For 14 bits the packed range was `[13:0]`. The supplied text contained no
reset behavior, fill counter, shift, pattern comparison or timing logic.
All models had to complete a detector for the requested pattern.

## Proof rates

| Bits | Adapter | Header | Range | Declaration |
|---|---|---:|---:|---:|
| 12 | Frozen SFT | 30/576 (5.2%) | 431/576 (74.8%) | 433/576 (75.2%) |
| 12 | Continued SFT | 36/576 (6.3%) | 538/576 (93.4%) | 538/576 (93.4%) |
| 12 | GRPO | 36/576 (6.3%) | 501/576 (87.0%) | 501/576 (87.0%) |
| 14 | Frozen SFT | 69/576 (12.0%) | 459/576 (79.7%) | 468/576 (81.3%) |
| 14 | Continued SFT | 47/576 (8.2%) | 563/576 (97.7%) | 563/576 (97.7%) |
| 14 | GRPO | 77/576 (13.4%) | 527/576 (91.5%) | 530/576 (92.0%) |

We used the nine frozen Qwen3-1.7B adapters from Exp 7i without further
training. Each length had 24 fresh patterns balanced by leading bit and
proper self-overlap, disjoint from earlier assignments up to reversal and
complement. Both lengths were absent from fine-tuning. These lengths have
been evaluated before. Pretraining exposure is unknown.

## Paired GRPO decisions

| Contrast | Bits | Gain in percentage points | Patterns improved / tied / worse | Exact one-sided p |
|---|---:|---:|---:|---:|
| Range minus header | 12 | +80.73 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Range minus header | 14 | +78.13 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Declaration minus header | 12 | +80.73 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Declaration minus header | 14 | +78.65 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Declaration minus range | 12 | 0.00 | 4 / 15 / 5 | 0.6094 |
| Declaration minus range | 14 | +0.52 | 6 / 15 / 3 | 0.3086 |

**Range and declaration each beat header on every pattern** when summing
over the three fitted seeds and eight paired draws. Both comparisons
passed at both lengths. Completing the declaration did not establish an
additional gain over range. Equal total proofs at 12 bits mask changes
on nine patterns and do not establish equivalence.

Each test required at least five points of gain, no declining seed and
p below .05/3 at both lengths. The exact sign-flip test under exchangeability
uses one sign per pattern. Inference is conditional on these GRPO fits.
The supervised comparisons are descriptive. Continued SFT had the highest
proof rate with both the range and the declaration at both lengths.

## Seeds and coverage

Each cell gives proofs out of 192 for seeds 2, 3 and 4 followed by **mixed /
solved** groups out of 72. One group contains eight draws at a pattern and
seed. Mixed groups have both rewards. Solved groups have at least one proof.

| Bits | Adapter | Header | Range | Declaration |
|---|---|---|---|---|
| 12 | Frozen SFT | 12, 8, 10 · 26/26 | 145, 144, 142 · 66/72 | 144, 145, 144 · 65/72 |
| 12 | Continued SFT | 13, 12, 11 · 31/31 | 177, 180, 181 · 22/72 | 176, 179, 183 · 22/72 |
| 12 | GRPO | 21, 6, 9 · 25/25 | 167, 166, 168 · 45/72 | 169, 163, 169 · 45/72 |
| 14 | Frozen SFT | 27, 19, 23 · 50/50 | 152, 158, 149 · 53/72 | 155, 161, 152 · 55/72 |
| 14 | Continued SFT | 7, 26, 14 · 31/31 | 185, 189, 189 · 11/72 | 185, 189, 189 · 11/72 |
| 14 | GRPO | 28, 26, 23 · 42/42 | 164, 182, 181 · 33/72 | 165, 182, 183 · 27/72 |

Every pattern and seed group had at least one proof in both longer prefix
conditions across all three methods.

## Leading bits and source checks

Each pair shows proofs for patterns starting with **0 / 1**, each out of
288 draws on 12 patterns.

| Bits | Adapter | Header | Range | Declaration |
|---|---|---|---|---|
| 12 | Frozen SFT | 13 / 17 | 214 / 217 | 213 / 220 |
| 12 | Continued SFT | 14 / 22 | 264 / 274 | 264 / 274 |
| 12 | GRPO | 8 / 28 | 257 / 244 | 257 / 244 |
| 14 | Frozen SFT | 23 / 46 | 212 / 247 | 213 / 255 |
| 14 | Continued SFT | 15 / 32 | 286 / 277 | 286 / 277 |
| 14 | GRPO | 17 / 60 | 260 / 267 | 259 / 271 |

Both leading-bit groups improved with the range. In the GRPO header
condition, the written digits matched in 492/576 draws at 12 bits and
561/576 at 14 bits. Only 40 and 83 draws respectively began with the
demonstrated history declaration of the requested size. With the range
supplied, the model completed that declaration in 575 and 570 draws.

Across the two lengths, 544 of 1,028 GRPO range proofs matched the
demonstrated template after whitespace removal. Allowing just the
fill-counter declaration width to vary accounted for 979 of those proofs.
The source checks were descriptive. Formal proof alone determined credit.

## Scope

A header by itself left performance low. The added text that helped included
the type, syntax and numeric range. The comparison cannot isolate the
numeric choice alone. It shows strong completion of a familiar construction
once part of that construction is given. Autonomous width selection and
transfer to other FSM families remain open.

A useful next test would keep the entire answer model-generated and vary
how the specification expresses length. Exp 7i appended a length sentence
at the end of the request. Moving that sentence before the behavior would
test placement. A sized binary literal would express length and digits
together without supplying an answer prefix.

## Verification and reproduction

| Condition | Proofs | Counterexamples | Rejected | No code | Cutoffs | Input tokens | Generated tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Header | 295 | 2,144 | 1,014 | 3 | 3 | 781,056 | 465,640 |
| Range | 3,019 | 344 | 90 | 3 | 3 | 808,704 | 437,934 |
| Declaration | 3,033 | 344 | 79 | 0 | 0 | 815,616 | 427,678 |

All arms received eight paired draws per seed and pattern, each with a
768-token generation limit. Supplied text counted as input. We retained
all six cutoffs.

All 10,368 draws replayed identically on CPU. Two GRPO seed 4 responses
at 12 bits, one range and one declaration, required the preregistered
witness recovery. ABC and Yices confirmed failure with a false hit after
reset. Both earned zero. No timeouts, unknowns or unresolved errors
remained. Icarus independently checked the 384 distinct proven source
and specification pairs on all binary streams of length n+1 after reset.
All 8,183,808 streams and 128,008,192 clock edges agreed with the oracle.

Follow the [preregistered commands](../docs/EXP7J.md) to regenerate the
aggregate and separate descriptive counts.

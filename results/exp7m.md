# Exp 7m — detector learning transferred to a length written in English

**With the length next to the digits in ordinary English, proof-reward
GRPO reached 94.8% correct at both 12 and 14 bits.** Frozen supervised
starts reached 61.5% and 61.1%. Continued supervised fine-tuning (SFT)
reached 97.7% and 98.6%. Both continuations also improved on the frozen
starts with uppercase binary notation. All four preregistered comparisons
passed.

The model can use a numeric length stated in prose even though its continuation
training used sized binary literals. [Exp 7l](exp7l.md) found that the
same adapters rarely succeeded when given bare digits without a length.
Taken together, the results suggest that the explicit size matters more
than the availability of a ready-made SystemVerilog constant. Other
ways of expressing the length remain untested with these adapters.

[Protocol](../docs/EXP7M.md) · [Aggregate](exp7m.json) ·
[Source diagnostics](exp7m_diagnostics.json) · [Study overview](exp7_overview.md)

## Same detector, three descriptions

We held the clock, synchronous reset, overlaps, interface and output
cycle fixed. The text describing the target changed. For example, we
used `12'b001010011011`, `12'B001010011011` or `the 12-bit pattern 001010011011`.
The English variant adds three tokens. The model generated the entire
module without a supplied answer prefix.

We froze the three Qwen3-1.7B [supervised starts](exp7f.md) and their
six [literal-trained continuations](exp7l.md). The supervised starts
had seen lengths 7, 10, 11 and 13. The continuations had seen 10, 11
and 13. Earlier evaluations tested 12 and 14. Pretraining exposure is
unknown. We used 24 fresh patterns per length, balanced by first bit and
self-overlap, excluding earlier assignments up to reversal and complement.
Each cell contains 576 draws with the same eight sampling seeds paired
across adapters and prompts.

| Target format | Bits | Frozen SFT | Continued SFT | Proof-reward GRPO |
|---|---:|---:|---:|---:|
| Lowercase | 12 | 132 (22.9%) | 568 (98.6%) | 553 (96.0%) |
| Lowercase | 14 | 192 (33.3%) | 564 (97.9%) | 548 (95.1%) |
| Uppercase | 12 | 86 (14.9%) | 534 (92.7%) | 529 (91.8%) |
| Uppercase | 14 | 223 (38.7%) | 536 (93.1%) | 544 (94.4%) |
| English | 12 | 354 (61.5%) | 563 (97.7%) | 546 (94.8%) |
| English | 14 | 352 (61.1%) | 568 (98.6%) | 546 (94.8%) |

The English specification also helped the frozen model. Relative to
lowercase, it gained 222 proofs at 12 bits and 160 at 14 bits. GRPO
lost seven and two proofs respectively. Changing only the base letter
from lowercase to uppercase reduced GRPO by 24 and four proofs. These format
comparisons are descriptive. We did not test equivalence between formats
or superiority of one training method over the other.

## Preregistered tests against frozen SFT

| Input | Continuation | Bits | Gain in percentage points | Patterns better / tied / worse | One-sided p |
|---|---|---:|---:|---:|---:|
| Uppercase | GRPO | 12 | +76.91 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Uppercase | GRPO | 14 | +55.73 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Uppercase | SFT | 12 | +77.78 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Uppercase | SFT | 14 | +54.34 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| English | GRPO | 12 | +33.33 | 22 / 1 / 1 | 2.38 × 10⁻⁷ |
| English | GRPO | 14 | +33.68 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| English | SFT | 12 | +36.28 | 23 / 0 / 1 | 1.19 × 10⁻⁷ |
| English | SFT | 14 | +37.50 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |

Each claim required a gain of at least five points, no declining seed
and p below .0125 at **each** length. We used the exact one-sided
sign-flip tail under exchangeability of paired pattern totals. Each
pattern's 24 observations stayed together. The inference is conditional
on the three starts and their fitted continuations.

## Replication and coverage

Cells give proof counts for seeds 2, 3 and 4 out of 192 each, then
**mixed / solved** groups out of 72. Each group has eight draws for
one pattern and seed. Mixed groups contain both outcomes. Solved groups
have at least one proof.

| Bits | Adapter | Lowercase | Uppercase | English |
|---|---|---|---|---|
| 12 | Frozen | 28, 58, 46 · 53/53 | 28, 29, 29 · 48/48 | 115, 122, 117 · 68/72 |
| 12 | SFT | 190, 191, 187 · 6/72 | 174, 186, 174 · 18/71 | 186, 186, 191 · 11/72 |
| 12 | GRPO | 181, 187, 185 · 19/72 | 176, 183, 170 · 27/71 | 182, 183, 181 · 23/72 |
| 14 | Frozen | 38, 97, 57 · 65/65 | 63, 87, 73 · 67/67 | 104, 129, 119 · 70/72 |
| 14 | SFT | 187, 189, 188 · 9/72 | 164, 186, 186 · 26/72 | 190, 187, 191 · 8/72 |
| 14 | GRPO | 177, 186, 185 · 25/72 | 179, 182, 183 · 28/72 | 178, 183, 185 · 25/72 |

## Source audit

Each pair gives counts for 12 / 14 bits out of 576 per length. The
first two columns split proofs by leading bit, with 288 draws per bit.
Width counts recognize the demonstrated history declaration. Digit counts
require a single recognized binary literal with exactly the target digits,
allowing either case of the base letter. Alternative expressions can prove
correct, so neither source check determines credit.

| Input | Adapter | Starts with 0 | Starts with 1 | Matching width | Exact digits |
|---|---|---:|---:|---:|---:|
| Lowercase | Frozen | 90 / 104 | 42 / 88 | 187 / 297 | 530 / 557 |
| Lowercase | SFT | 288 / 284 | 280 / 280 | 576 / 576 | 570 / 574 |
| Lowercase | GRPO | 281 / 277 | 272 / 271 | 571 / 571 | 566 / 570 |
| Uppercase | Frozen | 49 / 110 | 37 / 113 | 122 / 298 | 452 / 559 |
| Uppercase | SFT | 270 / 266 | 264 / 270 | 541 / 544 | 516 / 565 |
| Uppercase | GRPO | 265 / 273 | 264 / 271 | 562 / 561 | 492 / 563 |
| English | Frozen | 185 / 184 | 169 / 168 | 483 / 522 | 534 / 554 |
| English | SFT | 282 / 284 | 281 / 284 | 558 / 568 | 575 / 575 |
| English | GRPO | 276 / 271 | 270 / 275 | 569 / 565 | 572 / 565 |

On English inputs, 1,041 of 1,092 GRPO proofs matched the demonstrated
solution allowing only whitespace and the fill-counter declaration width
to vary. The same check covered 1,104 of 1,131 SFT proofs. The strongest
supported interpretation is transfer of a familiar construction across
several input formats. Generalization to a new transition rule or a
different FSM family remains open.

## Verification

| Input | Proofs | Counterexamples | Rejected | No code | Cutoffs | Input tokens | Generated tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Lowercase | 2,557 | 822 | 68 | 9 | 9 | 732,672 | 528,781 |
| Uppercase | 2,452 | 846 | 156 | 2 | 2 | 732,672 | 523,303 |
| English | 2,929 | 423 | 100 | 4 | 4 | 743,040 | 529,327 |

Every draw had a 768-token generation limit. All cutoffs and duplicate
answers counted. Only an unbounded proof earned credit.

Two failed draws illustrate why proof matters. A five-bit counter
wrapped, causing a missed match on the 33rd sample after reset. The
saved trace ended before that miss. The solver sometimes chose different
early inputs on replay, interrupting the diagnostic check. Both failures
were reproduced with every saved signal intact and independently confirmed
by simulation. For future replays, if only early data bits differ after
a repeated formal failure, a separate bounded search now fixes the saved
inputs and requires the same failure type by the new trace's bound.
This post hoc diagnostic cannot change a verdict or a reward.

All 10,368 responses replayed on CPU with matching extracted hashes,
verdicts and rewards. There were no unknowns, timeouts, formal tool
recoveries or unresolved errors. Icarus independently verified 150
distinct successful design and specification pairs at 12 bits and 172
at 14 bits on every binary stream of length n+1 following reset. All
6,864,896 streams and 107,380,736 edges agreed with the oracle.

The [reproduction commands](../docs/EXP7M.md#reproduction) regenerate
the aggregate and the separate source audit.

# Exp 7u — reversing the clauses changed which action survived

**On withheld combinations, reversal alone produced 44.4% correct
circuits and paraphrasing alone produced 56.6%.** The gap appeared at
both lengths and in all three seeds. It was concentrated in hold/clear.
When the model had to hold history and clear the output, reversal
produced just 14 proofs in 1,152 attempts. Of those 1,152 answers,
1,081 provably cleared both history and output.

[Protocol](../docs/EXP7U.md) · [Aggregate](exp7u.json) ·
[Runner](../experiments/exp7u.py) · [Previous study](exp7t.md)

## Which change hurt accuracy?

We used the same 15 [Exp 7t](exp7t.md) adapters without training.
Each seed had one fit omitting each of the four invalid-edge rules
and one control trained on all four. All formats had appeared during
training. Only the sentence specifying invalid-edge behavior varied
within a matched request. Original and Both come from Exp 7t. We
generated Reversed and Paraphrase together on the same 48 targets
with the same sampling seeds. Here is the hold/clear example.

* **Original** — On non-reset edges with valid=0, hold history, ignore din and set hit=0.
* **Reversed** — On non-reset edges with valid=0, set hit=0, ignore din and hold history.
* **Paraphrase** — On non-reset edges with valid=0, preserve all earlier samples, ignore din and drive hit low.
* **Both** — On non-reset edges with valid=0, drive hit low, ignore din and preserve all earlier samples.

The first action in the rule name refers to history and the second to
the hit output. Each row below uses the three adapters that never saw
that combination during task-specific training. Every cell counts
unbounded proofs out of 1,152 attempts. Each format totals 4,608.

| Omitted rule | Original | Reversed | Paraphrase | Both |
|---|---:|---:|---:|---:|
| Hold/clear | 741 | 14 | 722 | 58 |
| Hold/keep | 897 | 943 | 739 | 662 |
| Discard/clear | 1,072 | 1,080 | 1,044 | 563 |
| Discard/keep | 34 | 8 | 103 | 1 |
| **Total** | **2,744** | **2,045** | **2,608** | **1,284** |

Relative to Original, reversing the clauses reduced proof rate by
15.17 percentage points. Paraphrasing alone reduced it by 2.95
points. The direction varied by rule. As an exploratory check,
excluding hold/clear reverses the pooled ordering. Reversed then
leads Paraphrase by 145 proofs in 3,456 attempts (4.2 points).
The registered comparison includes all four rules.

## What went wrong when the output came first?

Among incorrect answers, we identified other implemented rules by
separate unbounded proofs. Hit only means the output action was right
and the history action was wrong. History only means the reverse.
Unclassified includes rejected or missing submissions and designs
without a proof for any of the four behaviors.

| Format | Correct | Hit only | History only | Neither | Unclassified |
|---|---:|---:|---:|---:|---:|
| Original | 2,744 | 537 | 750 | 265 | 312 |
| Reversed | 2,045 | 2,138 | 166 | 0 | 259 |
| Paraphrase | 2,608 | 665 | 720 | 239 | 376 |
| Both | 1,284 | 2,902 | 24 | 2 | 396 |

Discard/keep illustrates the switch. In Reversed, 933 circuits kept
the hit but also kept history, and 163 discarded history but cleared
the hit. In Paraphrase those counts were 11 and 713. The model
often implemented the first action with its only demonstrated partner.
This pattern describes outputs. It does not identify an internal
attention mechanism.

## Preregistered tests on the two new formats

Each comparison uses 2,304 matched omitted-rule pairs per length.
The proof endpoint counts correct responses. The error endpoint
subtracts the history-only rate from the hit-only rate, using all
requests as the denominator. Both comparisons report Reversed minus
Paraphrase in percentage points. The three seed deltas pool the four
omissions within each seed.

| Bits | Endpoint | Change | Seed 2 | Seed 3 | Seed 4 | Two-sided p |
|---|---|---:|---:|---:|---:|---:|
| 12 | Proof | -13.93 | -15.10 | -14.97 | -11.72 | 1.19e-07 |
| 14 | Proof | -10.50 | -12.37 | -13.67 | -5.47 | 2.38e-07 |
| 12 | Hit only minus history only | +43.23 | +50.26 | +44.40 | +35.03 | 1.19e-07 |
| 14 | Hit only minus history only | +44.75 | +51.30 | +47.53 | +35.42 | 1.19e-07 |

Both tests met all criteria at both lengths. The exact sign-flip tests
grouped the 96 paired observations for each of the 24 words at a length.
We required p below .025, an absolute change of at least five points
and no opposing seed. The inference assumes exchangeability of paired
word totals and is conditional on these fits. Exp 7t informed the
hypotheses. These words had been evaluated previously.

## All-four control

These three adapters saw all four combinations. The denominators are
the same as in the omission table.

| Requested rule | Original | Reversed | Paraphrase | Both |
|---|---:|---:|---:|---:|
| Hold/clear | 938 | 419 | 933 | 790 |
| Hold/keep | 997 | 994 | 941 | 966 |
| Discard/clear | 1,074 | 1,088 | 1,071 | 902 |
| Discard/keep | 1,004 | 1,090 | 1,027 | 370 |
| **Total** | **4,013** | **3,591** | **3,972** | **3,028** |

Control accuracy fell 9.16 points under reversal alone and 0.89 under
paraphrasing alone relative to Original. Discard/keep reached 94.6%
under reversal alone, 89.1% with paraphrasing alone and just 32.1%
with both changes. Across all four formats, the same matched request
was correct every time in 2,291/4,608 control cases and 1,047/4,608
omission cases.

## Four-format estimates

The order effect averages reversal across both vocabularies. The
vocabulary effect averages paraphrasing across both orders. The
interaction measures how much paraphrasing changes the effect of
reversal. All entries are descriptive percentage-point changes.

| Fits | Endpoint | Order | Vocabulary | Interaction |
|---|---|---:|---:|---:|
| Omission | Proof | -21.95 | -9.73 | -13.56 |
| Omission | Hit only minus history only | +55.53 | +11.55 | +16.23 |
| Control | Proof | -14.82 | -6.55 | -11.33 |
| Control | Hit only minus history only | +16.76 | +5.91 | +11.00 |

The order and vocabulary estimates each balance both runs. Their
difference equals the new Reversed minus Paraphrase contrast. The
interaction can reflect between-run changes because the two diagonal
pairs of formats were sampled separately.

## Reproducibility and verification

We repeated four previously evaluated words in the two prior formats.
Of 3,840 responses, 3,697 matched exact text, 3,764 matched verifier
status, 3,776 matched binary reward and 3,765 matched the behavior
label. On Original, 14 failures became successes and 16 successes
became failures. On Both the counts were 15 and 19. The net shifts
were small on this subset. Identical sampling seeds did not guarantee
identical answers. Repeats contributed to no effect estimate.

All 49,920 new responses, including repeats, matched CPU replay.
There were 38,427 proofs, 9,819 counterexamples, 1,616 rejections,
58 missing answers and no timeouts, unknowns or errors. All 58
length cutoffs remained in the denominator. Of 8,426 attempts to
prove alternative behaviors, 8,380 succeeded. Inference consumed
12,342,720 prompt tokens and 8,661,942 generated tokens.

### Compiler caveat

Icarus and Slang each rejected the same two of 817 distinct successful
sources for referring to a register before its declaration. One was
the known Exp 7t source. The original simulation command stopped on
the second. A [supplemental audit](../experiments/exp7u_audit.py)
reproduced both diagnostics and simulated those two unchanged sources
in Verilator. Icarus checked the remaining 815. Across all 817 designs,
16,375,808 streams and 287,834,112 clock edges matched the oracle.
To repeat the supplemental audit, run
`python -m experiments.exp7u_audit "$D/verified" --jobs 3`.

Both sources were produced for taught hold/keep requests in fits
omitting hold/clear. We retained the formal verdicts. Requiring strict
compiler acceptance would reduce the proof count by two to 38,425.
Neither response enters the primary comparisons or four-format table.

## Next test

The fixed middle clause, “ignore din”, puts the first action at the
start and the second at the end. Rotating all three clauses with
vocabulary fixed would let us test whether the failures track absolute
position or the relative order of the two actions. Hold/clear and
discard/keep offer especially informative cases in the omission and
all-four fits.

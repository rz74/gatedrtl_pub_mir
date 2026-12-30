# Exp 7v — the position of “ignore din” changed which circuits worked

**The same discard/keep request produced 300 proofs in 576 attempts
when “ignore din” came first and just 3 when it came second.**
The two state actions kept their relative order. The difference
appeared at both lengths and in all three fits that had never seen
this combination. For the all-four controls the counts were 517 and
548, respectively.

Here are those two instructions with everything else held fixed.

* **300/576** — On non-reset edges with valid=0, ignore din, keep hit unchanged and discard all history.
* **3/576** — On non-reset edges with valid=0, keep hit unchanged, ignore din and discard all history.

That placement also reduced accuracy on a different rule. With
hold/keep withheld, placing “ignore din” first gave 270 proofs and
placing it second gave 469. A single order did not serve every rule.

[Protocol](../docs/EXP7V.md) · [Aggregate](exp7v.json) ·
[Runner](../experiments/exp7v.py) · [Previous study](exp7u.md)

## All six permutations

We rotated the history action, hit action and “ignore din” within
one sentence. For each rule and target the vocabulary, token count,
ports, clock, reset, sampling seeds and required circuit stayed fixed.
Only orders with “ignore din” in the middle appeared during stall
training. We used the original vocabulary and sampled every order
anew, including the two previously evaluated orders.

Each row gives proof counts out of 576 per rule. The left action in
each column heading applies to history and the right action to the hit
output. The last column pools the four rules, 2,304 requests per row.
The omission fits received demonstrations for the other three rules.

| Clause order | Hold/clear | Hold/keep | Discard/clear | Discard/keep | Omission accuracy |
|---|---:|---:|---:|---:|---:|
| Ignore → history → hit | 333 | 468 | 512 | 21 | 57.9% |
| Ignore → hit → history | 39 | 270 | 551 | 300 | 50.3% |
| History → ignore → hit | 366 | 450 | 542 | 18 | 59.7% |
| Hit → ignore → history | 6 | 469 | 549 | 3 | 44.6% |
| History → hit → ignore | 448 | 476 | 526 | 48 | 65.0% |
| Hit → history → ignore | 24 | 320 | 532 | 116 | 43.1% |

For the all-four control, the three corresponding fits received
demonstrations of every combination.

| Clause order | Hold/clear | Hold/keep | Discard/clear | Discard/keep | Control accuracy |
|---|---:|---:|---:|---:|---:|
| Ignore → history → hit | 502 | 497 | 525 | 483 | 87.1% |
| Ignore → hit → history | 382 | 424 | 554 | 517 | 81.5% |
| History → ignore → hit | 484 | 494 | 537 | 507 | 87.8% |
| Hit → ignore → history | 198 | 496 | 551 | 548 | 77.8% |
| History → hit → ignore | 497 | 513 | 529 | 368 | 82.8% |
| Hit → history → ignore | 229 | 451 | 547 | 501 | 75.0% |

The same word, rule, fit and sampling seed yielded proofs in **all
six orders** for 722 of 2,304 omission sets (31.3%) and 1,435 of
2,304 control sets (62.3%). These are descriptive comparisons on
previously evaluated targets.

## What the wrong circuits did

We separately proved which other behavior each incorrect circuit
implemented when possible. Hit only means it got the hit action
right but the history action wrong. History only means the reverse.
Unclassified includes rejected and missing answers. Each row below
covers all 2,304 requests for withheld rules, including failures.

| Clause order | Correct | Hit only | History only | Neither | Unclassified |
|---|---:|---:|---:|---:|---:|
| Ignore → history → hit | 1,334 | 431 | 209 | 184 | 146 |
| Ignore → hit → history | 1,160 | 851 | 35 | 0 | 258 |
| History → ignore → hit | 1,376 | 285 | 397 | 115 | 131 |
| Hit → ignore → history | 1,027 | 1,083 | 86 | 0 | 108 |
| History → hit → ignore | 1,498 | 551 | 108 | 5 | 142 |
| Hit → history → ignore | 992 | 909 | 81 | 0 | 322 |

For each row, subtract the history-only rate from the hit-only rate.
Then compare the hit-before-history and history-before-hit rows with
“ignore din” fixed. This measures the change in which action survives
when a circuit implements just one action correctly. The denominator
includes all attempts. Total error rates and unclassified answers
can also affect the measurement.

| Position of “ignore din” | Omission shift (pp) | Control shift (pp) |
|---|---:|---:|
| First | +25.78 | +3.95 |
| Middle | +48.13 | +11.72 |
| Last | +16.71 | +5.86 |

On average, placing the hit action earlier shifted errors toward
correct output behavior paired with incorrect history. The shift
was largest when the actions occupied opposite ends of the sentence.
The effect varied by rule. For example, with hit first and history
last, 553 of 576 withheld hold/clear requests produced a circuit
that cleared both history and hit.

## Preregistered tests on omitted combinations

We tested the average shift and two differences in shifts. Middle
minus first moves the earlier action from second to first while
the later action stays last. Middle minus last moves the later
action from second to last while the earlier action stays first.
All changes are in percentage points of the signed error measure.

| Contrast | Bits | Change | Seed 2 | Seed 3 | Seed 4 | Two-sided p |
|---|---|---:|---:|---:|---:|---:|
| Average shift | 12 | +28.65 | +29.17 | +25.00 | +31.77 | 1.19e-07 |
| Average shift | 14 | +31.77 | +31.16 | +27.00 | +37.15 | 1.19e-07 |
| Middle minus first | 12 | +23.09 | +29.69 | +34.64 | +4.95 | 2.38e-07 |
| Middle minus first | 14 | +21.61 | +27.34 | +35.16 | +2.34 | 6.79e-06 |
| Middle minus last | 12 | +30.30 | +33.59 | +35.68 | +21.61 | 1.19e-07 |
| Middle minus last | 14 | +32.55 | +35.42 | +36.20 | +26.04 | 2.38e-07 |

All three contrasts met the criteria at both lengths. We required a
pooled magnitude of five points or more, consistent direction, no
opposing seed and p below .05/3. Exact two-sided sign flips used the
24 paired word totals per length, with 48 matched sets per word.
Inference assumes word-level exchangeability and is conditional on
the fitted adapters. The tests concern the pooled signed errors.
Individual rule rates, control results and accuracy differences are
descriptive.

### How much did discard/keep matter?

An exploratory sensitivity check removed discard/keep from the
pooled shifts. Across the remaining three rules, the hit-before-history
shift was +21.70 points with “ignore din” first, +21.06 in the middle
and +31.25 last. The middle placement lost its lead. The positive
average order effect persisted, but the ranking of placements depended
on which rules were included. All registered tests above retain the
four rules.

## Limits and checks

The results show sensitivity to both relative order and placement.
Moving “ignore din” also changes which clauses are adjacent and which
one follows “and”. The middle placement was familiar from training.
These factors prevent an attribution to attention, first position or
last position alone.

We reused all 15 [Exp 7t](exp7t.md) Qwen3-1.7B adapters without
training. Each of 48 earlier targets received four matched draws per
rule, order and applicable fit. All 27,648 responses matched local
replay. We recorded 18,721 proofs, 8,107 counterexamples, 798
rejections and 22 missing answers. All 22 length cutoffs counted.
No verifier error, unknown or timeout occurred. Separate proofs
succeeded in 6,949 of 7,144 alternative checks on counterexamples.
Evaluation consumed 6,801,408 prompt and 4,792,011 generated tokens.
The aggregate includes mixed and solved groups, per-seed effects and
all behavior labels.

Icarus and Slang accepted all 724 distinct successful sources.
Icarus simulation agreed with the independent oracle for all 724
task and source pairs over 14,778,368 streams and 260,046,848 clock
edges. No compiler exception was needed.

## Next test

Compare two supervised curricula with identical starting weights,
demonstrated rules, vocabulary, training words and update counts.
Keep “ignore din” in the middle for one curriculum and balance all
six permutations in the other. On fresh targets, measure correctness
across all six orders and check retention on the original order.
Keep the withheld combination out of both omission curricula.

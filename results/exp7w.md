# Exp 7w — balancing clause order helped most when every rule was taught

**When a behavior combination was withheld, balancing the six
instruction orders added just 11 successes in 2,304 matched sets.**
When all four combinations were taught, it added 117. We required
correctness in every order. Neither comparison met the preregistered
five-point gain at both lengths. The all-four control gained 4.69
points at 12 bits and 5.47 at 14.

One instruction illustrates the remaining problem. Both sentences
ask for a circuit that keeps its history and clears the output.
Among Balanced fits that never saw that combination, the results
were as follows.

* **539/576** — On non-reset edges with valid=0, hold history, ignore din and set hit=0.
* **1/576** — On non-reset edges with valid=0, set hit=0, ignore din and hold history.

For the second sentence, 549 responses provably cleared hit **and
discarded history**. The model often produced a working detector for
a different rule. The Balanced control that saw all four combinations
earned 440/576 on this same sentence.

[Protocol](../docs/EXP7W.md) · [Aggregate](exp7w.json) ·
[Runner](../experiments/exp7w.py) · [Earlier order study](exp7v.md)

## What changed during training?

We trained 15 matched pairs of Qwen3-1.7B adapters. In each pair,
both fits saw the same 192 training examples with the same answers,
starting weights and update schedule. Each example preserved which
action came first. Middle placed “ignore din” between those actions
every time. Balanced put it first, middle or last in equal shares.
This gave each of six orders 32 examples, with one order per word.
Both curricula used the same vocabulary.

The four omission fits per seed each left out a different combination
of history action (hold or discard) and hit action (clear or keep).
We requested only that missing combination from each. A fifth fit
saw all four rules and received all four requests. Three starting
seeds, two curricula and five rule allocations gave 30 fits in all.
Training used 10, 11 and 13 bits. Evaluation used 48 fresh words.

## Did the circuits work across all six orders?

One set consists of six responses for one word, requested rule, fit
seed and draw, with the sampling seed matched across orders and
curricula. Every response must pass an unbounded equivalence proof.
Each row has 1,152 paired sets on 24 words. Changes are Balanced
minus Middle in percentage points. Exact one-sided tests flip the
paired word totals, keeping the 48 sets for a word together.

| Group | Bits | Middle | Balanced | Change (pp) | Seeds 2 / 3 / 4 (pp) | Words up / down | p |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Omitted | 12 | 490 (42.5%) | 496 (43.1%) | +0.52 | +9.38 / -9.38 / +1.56 | 8 / 10 | 0.356087 |
| Omitted | 14 | 509 (44.2%) | 514 (44.6%) | +0.43 | +6.77 / -7.81 / +2.34 | 9 / 10 | 0.343987 |
| Control | 12 | 921 (79.9%) | 975 (84.6%) | +4.69 | +5.21 / +6.51 / +2.34 | 18 / 2 | 0.000084 |
| Control | 14 | 935 (81.2%) | 998 (86.6%) | +5.47 | +3.91 / +9.11 / +3.39 | 19 / 3 | 0.000056 |

For omission fits, 61 sets gained all-six success and 55 lost it at
12 bits. At 14 bits the counts were 49 and 44. Seed 3 declined at
both lengths. Controls gained 80 and lost 26 at 12 bits, then gained
90 and lost 27 at 14. Every control seed improved. The 12-bit gain
of 54 sets fell four short of the 58 needed for five points. Both
control p-values cleared .025. The effect size condition still applies.
These are separate tests within each group, conditional on these
fits and exchangeability of the paired word totals. We did not test
the difference between the two gains.

## Did the original wording survive?

We checked the original history-first sentence with “ignore din”
in the middle. Both groups passed the descriptive retention check
at both lengths. The largest overall loss was 0.95 points and the
largest seed loss was 1.56 points, within the five and ten point
limits. This safeguard covers just one order.

| Group | Bits | Middle | Balanced | Change (pp) | Seeds 2 / 3 / 4 (pp) |
| --- | --- | --- | --- | --- | --- |
| Omitted | 12 | 806 (70.0%) | 816 (70.8%) | +0.87 | +1.82 / +0.52 / +0.26 |
| Omitted | 14 | 839 (72.8%) | 866 (75.2%) | +2.34 | +4.43 / +2.86 / -0.26 |
| Control | 12 | 1,098 (95.3%) | 1,087 (94.4%) | -0.95 | -1.56 / +0.26 / -1.56 |
| Control | 14 | 1,113 (96.6%) | 1,110 (96.4%) | -0.26 | -1.04 / +0.78 / -0.52 |

## Which rules changed?

These exploratory counts pool lengths. Each cell is out of 576
matched sets requiring all six proofs. M means Middle and B means
Balanced.

| Rule | Omitted M | Omitted B | Control M | Control B |
| --- | --- | --- | --- | --- |
| Hold/clear | 79 | 1 | 457 | 433 |
| Hold/keep | 444 | 475 | 505 | 520 |
| Discard/clear | 476 | 531 | 518 | 549 |
| Discard/keep | 0 | 3 | 376 | 471 |

The omission average hides opposite changes. Hold/keep and
discard/clear gained 86 sets combined, while hold/clear lost 78.
For the hit-first sentence above, Middle had 97 correct answers,
all from seed 3. Balanced had one, also from seed 3. The other two
seeds were already at zero on this sentence. For discard/keep,
Balanced succeeded in all orders on just three sets when withheld
and 471 when taught. That rule accounted for 95 of the control's
117 net gains.

## Where did individual responses fail?

H is the history command, T the hit command and I “ignore din”.
Each cell counts proofs out of 2,304 responses. The two sentences
at the top correspond to HIT and TIH. The [prompt table](../docs/EXP7V.md#design)
shows all six orders.

| Order | Omitted M | Omitted B | Control M | Control B |
| --- | --- | --- | --- | --- |
| IHT | 1,586 | 1,645 | 2,171 | 2,199 |
| ITH | 1,667 | 1,432 | 2,129 | 2,174 |
| HIT | 1,645 | 1,682 | 2,211 | 2,197 |
| TIH | 1,200 | 1,134 | 2,162 | 2,092 |
| HTI | 1,619 | 1,660 | 2,043 | 2,119 |
| THI | 1,244 | 1,133 | 2,041 | 2,134 |

In omission fits, Balanced increased the number of proofs in each
history-first order and decreased it in each hit-first order. Across
individual responses, it lost 275 proofs even as it gained 11 sets
correct in all six orders. The control gained proofs in all four
orders with I first or last and lost proofs in both middle orders.

Each row below covers 13,824 responses. The three partial or opposite
behavior columns require an independent proof of the alternative
rule. Unclassified includes every remaining response. The final two
columns count groups of four draws for the same prompt and fit,
out of 3,456 groups per row. Mixed means at least one proof and one
failure to earn a proof. Solved means at least one proof.

| Group | Training | Proven | Only history | Only hit | Neither | Unclassified | Mixed | Solved |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Omitted | Middle | 8,961 | 1,628 | 1,753 | 334 | 1,148 | 887 | 2,596 |
| Omitted | Balanced | 8,686 | 2,000 | 2,091 | 126 | 921 | 857 | 2,564 |
| Control | Middle | 12,757 | 16 | 276 | 19 | 756 | 854 | 3,453 |
| Control | Balanced | 12,915 | 15 | 220 | 11 | 663 | 759 | 3,453 |

## Verification and scope

All 384 positive controls passed. Every fit completed 96 updates
and changed 392 adapter tensors. Each matched training pair had
equal supervised token counts. All 55,296 responses matched CPU
replay byte for byte. There were 43,319 proofs, 10,437 counterexamples,
1,530 rejections, nine missing answers and one tool error. All nine
length cutoffs counted. Alternative checks proved 8,489 of 8,567
candidate behaviors. Sampling used 13,602,816 prompt tokens and
9,540,735 generated tokens.

One generated circuit used a one-bit loop index with a bound of 14.
Verilator confirmed the infinite loop. The replay kept the original
error unclassified with zero credit. This was one of 96 responses
in its cell, below the 2% limit. No timeout or unknown occurred.
Icarus and Slang accepted all 963 distinct successful sources.
Icarus simulation agreed with the independent oracle for all 963
task and source pairs over 20,152,320 streams and 355,139,584 clock
edges. No compiler exception was needed.

The earlier order study used different training prompts, fits and
targets. Only the paired comparison here isolates the change in
training order allocation at this budget. Balancing also changes
exposure to adjacent commands. These results say little about new
vocabulary or specifications outside this detector family.

## Next test

Measure how many demonstrations of the two fragile combinations
are needed. For each one, replace repeated examples with 0, 6, 12
or 48 demonstrations of that combination, balanced across orders.
Hold the total at 192 and rotate which words get the demonstrations.
Check all orders on fresh words and measure retention of the other
three rules. This would estimate sample efficiency once the rule is
shown. Keep zero-example composition as a separate outcome.

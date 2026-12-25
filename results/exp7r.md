# Exp 7r — reversing two clauses nearly erased transfer

**The three-rule models proved 742/1,152 withheld requests (64.4%) with
the original wording and 42/1,152 (3.6%) with the actions in reverse
order.** Reversing the clauses changed neither the token count nor the
required circuit. The combination of paraphrasing and reversal produced
zero proofs on the withheld rule. All three preregistered loss tests
passed at both lengths. The models missed the robustness criteria.

[Protocol and exact prompts](../docs/EXP7R.md) · [Aggregate](exp7r.json) ·
[Runner](../experiments/exp7r.py) · [Previous study](exp7q.md)

## Same actions, different order

Exp 7q trained on three of four combinations of history and hit behavior.
On the withheld combination, an invalid edge must discard prior samples
while retaining the previous hit. These are the two versions with the
original vocabulary.

* **Original** — On non-reset edges with valid=0, discard all history,
  ignore din and keep hit unchanged.
* **Reversed** — On non-reset edges with valid=0, keep hit unchanged,
  ignore din and discard all history.

We also substituted “forget all earlier samples” and “retain the
previous value of hit”, in both orders. We kept the ports, reset
priority, valid-edge behavior, reference circuit and sampling seeds
fixed. No adapter received additional training. Each cell below contains
1,152 attempts across the three Exp 7q fits and 48 fresh targets.
All four means four proven responses for the same pattern, fit and
draw seed.

| Instruction | Hold/clear | Hold/keep | Discard/clear | Withheld discard/keep | All four |
|---|---:|---:|---:|---:|---:|
| Original | 1,092 | 1,118 | 1,103 | 742 | 663 |
| Reversed | 609 | 1,085 | 926 | 42 | 13 |
| Paraphrase | 434 | 999 | 1,104 | 509 | 194 |
| Both | 784 | 753 | 395 | 0 | 0 |

Original cleared the absolute thresholds at both lengths. Each change
failed the all-four criterion and lost more than ten points on the
withheld rule. The effect also extended to supervised combinations.
For example, paraphrasing alone cut hold/clear from 1,092 to 434 proofs
but left discard/clear almost unchanged.

## Matched comparisons

Each length had 24 targets balanced by leading bit and self-overlap.
Each target contributed eight draws per fit. We excluded earlier
assignments up to reversal and complement. Neither length was used in
fine-tuning. Both appeared in earlier evaluations. Pretraining exposure
is unknown.

| Bits | Instruction | Withheld /576 | All four /576 | Withheld loss in points | Worse / tied / better targets | One-sided p |
|---|---|---:|---:|---:|---:|---:|
| 12 | Original | 386 | 350 | — | — | — |
| 12 | Reversed | 32 | 11 | 61.46 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| 12 | Paraphrase | 256 | 100 | 22.57 | 23 / 0 / 1 | 5.36 × 10⁻⁷ |
| 12 | Both | 0 | 0 | 67.01 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| 14 | Original | 356 | 313 | — | — | — |
| 14 | Reversed | 10 | 2 | 60.07 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| 14 | Paraphrase | 253 | 94 | 17.88 | 20 / 1 / 3 | 1.14 × 10⁻⁵ |
| 14 | Both | 0 | 0 | 61.81 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |

Each loss claim required at least five points and exact p below .05/3
at each length. Under exchangeability we flipped pattern totals,
keeping all 24 observations for a target together. These comparisons
are conditional on the three fitted adapters.

In matched draws, reversal lost 703 original successes and gained
three new ones. Paraphrasing lost 446 and gained 213. Reversal reduced
accuracy by 44.44 and 43.92 points within the paraphrase at 12 and
14 bits. Within the reversed order, paraphrasing cost 5.56 and 1.74
points. The corresponding interactions were +17.01 and +16.15 points.
Interpret these descriptive differences with care since combined
accuracy reached zero.

## Which circuits replaced the correct ones?

For counterexamples, a directed trace nominated an alternative behavior
and a second unbounded proof was required to establish it. Only the
requested rule earned credit. The table covers discard/keep requests.
Unclassified includes missing and rejected submissions and circuits
without an established match in the primary analysis.

| Instruction | Hold/clear | Hold/keep | Discard/clear | Discard/keep | Unclassified |
|---|---:|---:|---:|---:|---:|
| Original | 2 | 0 | 373 | 742 | 35 |
| Reversed | 0 | 1,054 | 4 | 42 | 52 |
| Paraphrase | 3 | 0 | 571 | 509 | 69 |
| Both | 66 | 824 | 0 | 0 | 262 |

With history first, most errors discarded history but cleared the
hit. With the output first, the common error was to retain both.
This pattern is consistent with sensitivity to the first action.
It cannot identify a mechanism inside the model.

| Fit seed | Original | Reversed | Paraphrase | Both |
|---|---:|---:|---:|---:|
| 2 | 271 | 5 | 86 | 0 |
| 3 | 338 | 34 | 169 | 0 |
| 4 | 133 | 3 | 254 | 0 |

Each cell has 384 attempts. Paraphrasing improved seed 4 by 121 proofs
and reduced the other fits by 185 and 169. The variants use one
paraphrase family and add up to five tokens. This limits conclusions
about other wording changes.

## Separate development screen

On four fresh 13-bit development words the taught rules produced
27, 23 and 27 mixed groups out of 48 per fit. All exceeded the
preregistered minimum of 12. A mixed group has both proof and
non-proof rewards among eight draws. This small screen supports a
training pilot. It cannot predict whether reward optimization will
improve the withheld behavior. Keep all development and evaluation
words out of training. Compare proof reward and verified examples
on the same three taught rules under varied phrasings.

## Verification and one exceptional draw

Across evaluation and development, CPU replay matched all 19,968
original statuses and rewards. There were 12,681 proofs, 6,363
counterexamples, 883 rejections, 40 missing submissions and one
tool error. All 28 cutoffs were retained. We used 4,937,088 prompt and
3,436,952 generated tokens. Of 5,362 alternative proof attempts on
counterexamples, 5,336 succeeded. No unknowns or timeouts occurred.

The registered replay stopped on a variable-select conversion error
in a 12-bit discard/keep request under Both. Two engines reproduced
a false hit. The directed trace matched hold/clear, a case the earlier
diagnosis did not resolve. A post hoc unbounded proof with the variable
selection mapped earlier confirmed hold/clear. We kept the original
ERROR, zero reward and unclassified label in the tables. The extra
proof affects no count. This was 1/192 attempts in that fit and cell,
below the uncertainty threshold.

Independent Icarus simulation agreed with the stream oracle on all
943 distinct successful task and source pairs, including development.
This covered 18,939,904 streams and 332,578,816 clock edges.

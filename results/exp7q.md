# Exp 7q — training on three stall rules transferred to the fourth

**The three-rule models proved 721/1,152 responses (62.6%) for the
combination withheld from supervision.** The frozen and repetition
controls each proved 0/1,152. The three-rule models met the
[preregistered criteria](../docs/EXP7Q.md) at both lengths, including
getting all four instructions right in over half the matched sets.

The result is narrow. The model combined two actions in a familiar RTL
template under fixed wording. Accuracy varied from 28.9% to 87.2%
across training seeds.

[Aggregate](exp7q.json) · [Exploratory counts](exp7q_diagnostics.json) ·
[Runner](../experiments/exp7q.py) · [Previous study](exp7p.md)

## What was withheld?

All detectors have identical ports. On an invalid edge the detector
ignores the data bit. Two instructions specify what happens to the
pattern history and the registered hit. Reset always clears both.

| History on a stall | Hit on a stall | In three-rule training | Frozen proofs | Repeat proofs | Three-rule proofs |
|---|---|---|---:|---:|---:|
| Hold | Clear | Yes | 1,019 | 1,095 | 1,084 |
| Hold | Keep | Yes | 1,041 | 516 | 1,082 |
| Discard | Clear | Yes | 0 | 0 | 1,104 |
| Discard | Keep | **No** | 0 | 0 | **721** |

Each cell has 1,152 attempts. Discard/keep requires two decisions on
the same clock edge. A stall after a match must leave the hit high,
and a stall partway through a pattern must prevent its completion.
We checked behavior by unbounded reset-aware sequential equivalence.

We started from the three paired Qwen3-1.7B adapters in [Exp 7o](exp7o.md).
For each seed, Frozen left the adapter unchanged. Repeat showed three
copies of hold/clear per word. Three showed each training rule once
per word. Both continuations used the same 48 familiar training words
at 10, 11 and 13 bits, the same shuffle of word slots and 72 updates.
Three had 24,240 supervised tokens per fit, 1.6% more than Repeat's
23,856. All six fits used 144 examples and changed 392 tensors each.
We evaluated all final adapters without selection or reinforcement
learning.

## Did the models distinguish all four requests?

We evaluated 24 fresh targets per length, balanced by leading bit and
self-overlap and excluding earlier targets up to reversal and complement.
Neither length appeared in fine-tuning. The model had been evaluated
on these rules at both lengths in Exp 7p on different words. Pretraining
exposure is unknown. Each matched set fixes the target, fit and one
of eight sampling seeds. Each response generates the complete module.

| Bits | Hold/clear | Hold/keep | Discard/clear | Withheld discard/keep | All three seen | All four |
|---|---:|---:|---:|---:|---:|---:|
| 12 | 547 | 542 | 545 | 378 (65.6%) | 490 | 332 (57.6%) |
| 14 | 537 | 540 | 559 | 343 (59.5%) | 490 | 305 (53.0%) |

Each count is out of 576 for Three. The all-four threshold was 288
per length. The 14-bit result cleared it by 17 sets. Neither control
passed all four even once. No adapter produced a proven discard/keep
behavior under any of the other three prompts.

* **Improvement.** All 24 targets improved against each control at
  both lengths. With zero control successes the gains were 65.625
  and 59.55 percentage points. Every fit seed improved. Each exact
  one-sided sign-flip tail was 1/2²⁴, below .025. We kept all 24
  paired draws per target together under exchangeability. The two
  controls give identical contrasts here. These tests are conditional
  on these fits.
* **Coverage.** Both discard rules exceeded 50% accuracy at each
  length. Every fit solved at least 23 of 24 targets for each discard
  rule in eight draws, exceeding the minimum of 12.
* **Retention.** Both hold rules exceeded 80% at each length. Three
  improved on Frozen in every seed at each length for both hold rules.
  Repeat improved familiar hold/clear overall but lost substantial
  hold/keep accuracy.

## Why does performance vary across fits?

| Fit seed | Withheld 12-bit proofs | Withheld 14-bit proofs | Pooled rate | Proven discard/clear instead | Other misses |
|---|---:|---:|---:|---:|---:|
| 2 | 153 | 122 | 71.6% | 77 | 32 |
| 3 | 173 | 162 | 87.2% | 33 | 16 |
| 4 | 52 | 59 | 28.9% | 251 | 22 |

Each fit had 192 withheld requests at each length. Of 431 misses,
**361 (83.8%)** were formally equivalent to discarding history and
clearing the hit. Two held history and cleared the hit. The remaining
68 had no proven match among the four rules. These alternative proofs
earned no reward. Seed 4 solved 23 targets per length at least once,
yet reverted to discard/clear on 251 of its 384 requests.

A [post hoc source comparison](../experiments/exp7q_diagnostics.py)
instantiated the training template with both actions combined. It
ignored whitespace and changed the width and target. Of 721 withheld
proofs, 287 explicitly assigned `hit <= hit` while clearing the
history and fill count. Another 430 exactly matched the same template
with the self-assignment omitted. A clocked register retains its
value in that branch. Only four successful sources differed beyond
these two forms. Template composition explains nearly all successes.

## Verification

CPU replay matched all 13,824 statuses and rewards. The runs used
3,400,704 prompt tokens and 2,325,977 generated tokens. All seven
cutoffs were retained. We recorded 7,662 proofs, 5,781 counterexamples,
362 rejections, 16 missing submissions and three errors. There were
no timeouts or unknowns. A second proof established alternative
behavior for 5,189 of 5,190 candidates identified by simulation.

Two error cases had nonterminating loops confirmed by Verilator. The
original analysis stopped on a third error in a frozen discard/clear
response. A variable bit selection prevented conversion to the formal
engine's input format. We added a post hoc check using the
[Exp 7b recovery procedure](../experiments/exp7b_recover.py).
Bounded checking and a separate unbounded engine run with the variable
selection mapped earlier both found a missed detection. Directed
simulation ruled out all four behaviors. All three errors retain their
original status and zero reward. None occurred on the withheld rule.
At most 1/192 responses in any rule, length and fit was unresolved,
below the 2% limit.

Icarus independently agreed on all 639 distinct successful task and
source pairs. The check covered 13,246,464 sample streams and
233,308,160 clock edges. Formal proofs cover arbitrary stall schedules.

## What to test next

On discarded history with hit retained, 119/144 groups of eight
attempts contained both successes and failures after three-rule
training. Neither control produced a mixed group for that rule.
These are evaluation targets. Using their rewards for training would
compromise the held-out comparison.

First test fresh targets with the same four behaviors under paraphrased
instructions and reversed clause order. Keep all three fits. A model
that depends on the exact wording may lose accuracy even when the
required circuit stays the same. Measure reward coverage on separate
development prompts before deciding whether to train with GRPO.

To regenerate the exploratory counts after [replay](../docs/EXP7Q.md#reproduction),
run `python -m experiments.exp7q_diagnostics "$D/verified"`.

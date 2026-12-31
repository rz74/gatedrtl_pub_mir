# What did a formal reward teach the detector model?

**A proof reward helped a small, supervised model apply a familiar RTL
construction to new patterns and lengths when the input gave the target
as a sized binary literal.** Continued supervised training did at least
as well numerically. We have no evidence here that proof reward alone
can teach this skill from the base model.

The task is to raise a registered output when the bit sampled on this
edge completes an overlapping sequence, with synchronous reset. An early
match after reset, a missed overlapping match or a pulse one clock late
is a failure. We count a response as correct only if a sequential formal
check proves equivalence for all input sequences after reset. Rates use
all draws, including invalid answers and duplicates.

## How we arrived at the learning experiment

| Question | Observation | Evidence |
|---|---|---|
| Could the base model get started? | Qwen3-1.7B earned zero proofs in 768 calibration draws. Every sample group had zero reward variation. | Initial calibration |
| Could a partial solution help? | A skeleton made more answers checkable. It produced no proofs, even with a timing reminder or explicit state and a fill counter. | [Skeleton](exp7b.md), [timing](exp7c.md), [state](exp7d.md) |
| Was the construction learnable from examples? | Supervised fine-tuning (SFT) on 96 solutions reached 65.1% on fresh 10–11-bit patterns. Three independent repeats averaged 72.0%. Transfer to other lengths remained uneven. | [Pilot](exp7e.md), [replication](exp7f.md) |
| Could correctness feedback improve the supervised model? | On the trained 13-bit length, proof-reward GRPO raised the rate from 21.2% to 93.6%. Performance fell on neighboring lengths. Mixing lengths still missed the transfer target. | [Single length](exp7g.md), [mixed lengths](exp7h.md) |
| Where was generation breaking down? | Supplying the packed register range after the header raised GRPO from 6.3% to 87.0% at 12 bits and from 13.4% to 91.5% at 14. Length hints in the question gave inconsistent results. | [Declaration](exp7i.md), [range](exp7j.md), [input format](exp7k.md) |

These studies used separate evaluation patterns. Each report defines
its own paired comparisons. The progression across studies is descriptive.

## Can the model generate the entire answer at a new length?

[Exp 7l](exp7l.md) used three SFT starts trained on 7, 10, 11 and 13 bits.
Each start was frozen or continued on 10, 11 and 13 bits. In GRPO the
only feedback during continuation was a binary proof reward. In continued
SFT each prompt came with a verified demonstration. Both used the same
prompts and number of updates. GRPO sampled eight solutions per prompt,
so the compute requirements differ.

Training and evaluation prompts gave the target as a sized binary
literal. A 12-bit evaluation example is `12'b001010011011`.
The model supplied every line of RTL. We measured 576 responses per cell
on 24 fresh patterns, three starts and eight draws.

| Input and evaluation length | Frozen SFT | Continued SFT | Proof-reward GRPO |
|---|---:|---:|---:|
| Sized literal, 12 | 33.0% | 96.9% | 95.1% |
| Sized literal, 14 | 32.8% | 97.0% | 94.3% |
| Bare digits, 12 | 9.4% | 2.3% | 2.4% |
| Bare digits, 14 | 13.0% | 1.0% | 3.1% |

Both continuations improved on every pattern with literal input. GRPO
did not meet the criterion for superiority to SFT. The bare-digit check
used the very same weights and targets. Removing the explicit width and
literal syntax together erased the gain.

## Does the model need a literal to copy?

[Exp 7m](exp7m.md) kept the length and digits together on 48 fresh
patterns. It reused all nine adapters without additional training.
With `the 12-bit pattern 001010011011` in place of a literal, the model
had to produce the syntax itself. GRPO reached 94.8% at both 12 and 14
bits. Even the frozen model reached 61.5% and 61.1% with this wording.
Both continuation methods beat their own frozen controls at both lengths
in English and with an uppercase binary base letter.

The evidence supports a specific skill. The model reused a detector
construction when given a usable length. Among 1,092 proven GRPO
responses to English inputs, 1,041 matched the supervised construction
after allowing for whitespace and fill-counter width.
Inferring length from bare digits remains difficult.

## Can the model change which edges count?

[Exp 7n](exp7n.md) paired every-edge detection with a valid input
that requires holding history and clearing the output during a stall.
The target length stayed explicit. With the same fitted GRPO adapters
and sampling seeds, 1,089 of 1,152 every-edge attempts proved correct,
compared with just 12 of 1,152 gated attempts. The supervised adapters
also struggled with the changed rule.

Across all nine adapters, 1,399 gated responses were formally equivalent
to ignoring valid entirely. Another 457 implemented the gated update but
held the previous hit through stalls. This exploratory diagnosis accounts
for 59.5% of gated counterexamples.

## Can verified examples teach both rules?

[Exp 7o](exp7o.md) continued from the three Exp 7l supervised adapters.
Each fit used 48 familiar training words. Giving one every-edge and one
valid-gated solution per word taught the models to handle gated requests
at untrained lengths. Repeating the every-edge solution twice produced
almost no gated proofs.

| Training | Gated proofs | Every-edge proofs |
|---|---:|---:|
| Frozen | 11/1,152 | 1,117/1,152 |
| Repeat | 1/1,152 | 1,152/1,152 |
| Paired | 1,076/1,152 | 1,116/1,152 |

The paired models met the retention criteria against frozen SFT at
both lengths. The added port identifies the required construction.
Of 1,076 gated proofs, 1,035 matched the demonstrated construction
exactly after resizing and substituting the target, ignoring whitespace.

## Does the instruction work when the ports stay the same?

[Exp 7p](exp7p.md) changed just the sentence describing a stall. The
paired models proved 1,000/1,152 familiar hold/clear requests. Changing
the instruction to keep the hit while preserving history elicited the
new behavior in 1,050/1,152 attempts, up from zero under the familiar
prompt. The change passed at both lengths and on every target.

The paired models proved **0/2,304** requests to discard history. In
2,076 misses, a second formal proof showed they followed the requested
output rule while holding history. The frozen starts occasionally
discarded history correctly (224/2,304).

## Can the model combine actions learned separately?

[Exp 7q](exp7q.md) taught hold/clear, hold/keep and discard/clear with
the same interface. We withheld discard/keep. The three-rule models
proved **721/1,152** withheld responses. The frozen and repetition
controls each proved zero. All four requests were correct for 332/576
matched sets at 12 bits and 305/576 at 14 bits. Both lengths passed
the preregistered criteria.

The result depends on the fit. Across three seeds, withheld accuracy
ranged from 28.9% to 87.2%. Of 721 successful answers, 717 used the
expected combined template with an explicit or implicit output hold.

## Does the order of the two actions matter?

[Exp 7r](exp7r.md) changed only the invalid-edge sentence, keeping
each rule and its circuit fixed. On new targets the original wording
reached 742/1,152 proofs for discard/keep. Reversing the action order
cut this to 42, and 1,054 answers provably retained both the history
and the hit. A paraphrase alone reached 509. With the paraphrase and
reversal together, zero attempts proved correct. All three changes
reduced withheld accuracy at both lengths. On separate development
targets the three taught rules provided enough mixed reward groups
to test continuation under varied wording.

## Does training on varied wording restore the withheld combination?

[Exp 7s](exp7s.md) gave the same three starts 48 more updates with
supervised answers or proof-only GRPO. When the paraphrased output
clause came first, all three taught behaviors were correct together
in 104/1,152 matched sets before training, 378 after SFT and 364
after GRPO. SFT improved all seeds at both lengths. One GRPO fit
accounted for 363 of its 364 successes.

All methods scored zero on the withheld rule in that format. After
either continuation, 1,132/1,152 answers provably kept history despite
instructions to discard it. With the original phrasing, withheld
accuracy fell from 62.2% frozen to 34.7% after SFT and 7.6% after GRPO.
This limits what we can infer about flexible rule use from high proof
rates on the taught behaviors.

## Does the error move when a different combination is withheld?

[Exp 7t](exp7t.md) started before stall training, omitted each
combination in turn and included an all-four control. With the original
wording, withholding discard/clear still gave 93.1% proofs on that
rule. Withholding discard/keep gave just 3.0% on its requests.
Full supervision reached 93.2% and 87.2% respectively.

With the paraphrased output action first, the control outperformed
omission for all four rules. In 2,902 of 4,608 withheld requests the
wrong circuit provably implemented the right output action with the
wrong history action. Only 24 made the converse error. The control
also had difficulty with that wording, proving all four requests in
10.5% of matched sets compared with 57.0% on the original wording.

## Which part of the instruction change mattered?

[Exp 7u](exp7u.md) completed the four formats on the same 15 adapters
and 48 targets. With a rule withheld, reversing the clauses alone
produced 2,045/4,608 proofs and paraphrasing alone produced 2,608.
The pooled gap depended on hold/clear, with 14 versus 722 proofs.
The other three rules together favored reversal by 145 proofs.

Under reversal the output came first. In 2,138 requests the circuit
got only that action right, versus 166 getting only history right.
Under the paraphrase alone those counts were 665 and 720. The two
registered contrasts passed at both lengths. The full-coverage
control also varied by wording. For discard/keep it reached 94.6%
under reversal and 89.1% under paraphrasing, yet only 32.1% when
the two changes occurred together.

## Does the position of “ignore din” matter?

[Exp 7v](exp7v.md) rotated all three clauses with the same vocabulary.
With discard/keep withheld, moving “ignore din” from the middle to the
start raised proofs from 3 to 300 in 576 attempts while the hit action
still preceded the history action. For hold/keep that same move reduced
proofs from 469 to 270. Only 31.3% of matched omission sets and 62.3%
of control sets proved correct in all six orders.

Putting hit before history shifted errors toward getting only hit
right. The shift was largest with “ignore din” in the middle. Removing
discard/keep in an exploratory check changed which position had the
largest shift. Placement also changes adjacency and the use of “and”.
The results do not identify a universal preferred position.

## Can training on all six orders help?

[Exp 7w](exp7w.md) varied the placement of “ignore din” during
supervised training. Each paired fit saw the same words, answers
and relative order of the history and hit actions. With a rule
withheld, balancing the six orders raised the number of sets correct
in every order from 999 to 1,010 out of 2,304. Hold/clear fell from
79 to one out of 576, largely offsetting gains on other rules.

With all four rules taught, the count rose from 1,856 to 1,973.
All three seeds improved at both lengths. The gains of 4.69 and
5.47 points missed the requirement of five at each length.
Both groups retained performance on the original wording within
the prespecified margins. Generalization to a missing rule remains
uneven even when its individual commands occur in every position.

These experiments measured correctness. The earlier RTL optimization
results still stand.

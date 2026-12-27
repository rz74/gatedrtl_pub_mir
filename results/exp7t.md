# Exp 7t — which missing rule can the model infer?

**Supervising all four rules improved proof rates in seven of eight
preregistered comparisons.** With the original wording, the model
correctly discarded history and cleared the hit in 93.1% of attempts
even when that combination was omitted. Changing just the requested
output to retain hit gave 3.0% when that combination was omitted.
The all-four control reached 87.2% on the latter request.

With the output clause first and paraphrased, holding history while
clearing the hit also became difficult. Across the four omissions, the
dominant error in this format was to satisfy the requested output
action while applying the wrong history action.

[Protocol](../docs/EXP7T.md) · [Aggregate](exp7t.json) ·
[Runner](../experiments/exp7t.py) · [Prior study](exp7s.md)

## How much did showing the missing rule help?

Each row compares two sets of three fits on the same requests. **Omit**
excludes that row's combination from supervision. **All** demonstrates
all four combinations for every training word. Each cell is the number
of unbounded proofs in 1,152 attempts across both lengths. In the
notation below, the first action applies to history and the second to
the hit output on a non-reset invalid edge.

| Requested rule | Original omit | Original all | Changed omit | Changed all |
|---|---:|---:|---:|---:|
| Hold/clear | 741 (64.3%) | 938 (81.4%) | 58 (5.0%) | 790 (68.6%) |
| Hold/keep | 897 (77.9%) | 997 (86.5%) | 662 (57.5%) | 966 (83.9%) |
| Discard/clear | 1,072 (93.1%) | 1,074 (93.2%) | 563 (48.9%) | 902 (78.3%) |
| Discard/keep | 34 (3.0%) | 1,004 (87.2%) | 1 (0.1%) | 370 (32.1%) |

Changed combines the paraphrase and reversed clause order from
[Exp 7r](exp7r.md). The two formats specify the same circuit.
Even with full coverage, discard/keep fell from 87.2% to 32.1%.
All-four training helped substantially while leaving a large sensitivity
to phrasing. The small Original discard/clear difference does not
establish equivalence between the curricula.

The lone Changed discard/keep proof in the omission fits came from
seed 3 on a 14-bit word. On a stall it cleared only the fill counter
and retained the hit. The old bits stayed in the shift register, but
the circuit required 14 fresh samples before another match could count.
All four requests in that matched set passed.

## What did the wrong circuits actually do?

We separately proved which other rule a failed response implemented.
History only means the circuit satisfied the requested history action
and got the output action wrong. Hit only means the reverse. Each row
covers all 1,152 requests for the rule missing from that fit. Unclassified
includes responses without a proof of any of the four behaviors.

| Format | Omitted | Both right | History only | Hit only | Neither | Unclassified |
|---|---|---:|---:|---:|---:|---:|
| Original | Hold/clear | 741 | 8 | 309 | 0 | 94 |
| Original | Hold/keep | 897 | 4 | 145 | 0 | 106 |
| Original | Discard/clear | 1,072 | 0 | 26 | 0 | 54 |
| Original | Discard/keep | 34 | 738 | 57 | 265 | 58 |
| Changed | Hold/clear | 58 | 0 | 1,038 | 0 | 56 |
| Changed | Hold/keep | 662 | 24 | 250 | 1 | 215 |
| Changed | Discard/clear | 563 | 0 | 543 | 0 | 46 |
| Changed | Discard/keep | 1 | 0 | 1,071 | 1 | 79 |

On Changed, **2,902 of 4,608** requests yielded a proof of the right
hit action paired with the wrong history action. Only 24 had the
opposite error. The history error moved with the omission. For
example, when hold/clear was missing, 1,038 circuits implemented
discard/clear. When discard/clear was missing, 543 implemented
hold/clear. Both are the only demonstrated partner for the requested
clear action in their respective curricula.

Discard/keep had a different dominant error on Original. There, 738
responses discarded history but cleared the output too. These results
are consistent with sensitivity to which action comes first. Vocabulary
also changed, and the model's internal strategy is unknown.

## Matched sets and individual fits

Each matched set uses one target, fit and sampling seed. Seen requires
three proofs, one for each demonstrated rule in the omission fit.
Four requires a proof for every request. Each column has 1,152 sets.
The control demonstrates every rule, so it has no three-rule subset
designated for Seen.

| Omitted | Original seen | Original four | Changed seen | Changed four |
|---|---:|---:|---:|---:|
| Hold/clear | 834 | 557 | 476 | 19 |
| Hold/keep | 644 | 494 | 292 | 139 |
| Discard/clear | 704 | 667 | 216 | 95 |
| Discard/keep | 929 | 30 | 559 | 1 |
| None | — | 657 | — | 121 |

The control proved all four in 57.0% of Original sets and 10.5% of
Changed sets. It did not lead every joint comparison. The primary
tests concern the omitted request alone.

## Registered tests

All minus omit, in percentage points. Each comparison uses 576 matched
draws per length. The exact one-sided tests flip paired totals for 24
words. A claim requires at least five points of improvement, no declining
seed and p below .05/8 at **both** lengths. Seed deltas give changes
in proof counts out of 192 per seed in order 2, 3, 4. Inference is
conditional on these fits and assumes exchangeability under the null.

| Format | Rule | 12-bit pp | Seed deltas | p | 14-bit pp | Seed deltas | p | Supported |
|---|---|---:|---|---:|---:|---|---:|---|
| Original | Hold/clear | +18.40 | +41 / +13 / +52 | 1.19e-07 | +15.80 | +36 / +9 / +46 | 4.77e-07 | Yes |
| Original | Hold/keep | +8.51 | +9 / +18 / +22 | 8.58e-06 | +8.85 | +13 / +18 / +20 | 3.81e-06 | Yes |
| Original | Discard/clear | -0.17 | +2 / -1 / -2 | 0.734 | +0.52 | +4 / +0 / -1 | 0.227 | No |
| Original | Discard/keep | +83.68 | +171 / +141 / +170 | 5.96e-08 | +84.72 | +168 / +154 / +166 | 5.96e-08 | Yes |
| Changed | Hold/clear | +62.50 | +140 / +129 / +91 | 5.96e-08 | +64.58 | +149 / +134 / +89 | 5.96e-08 | Yes |
| Changed | Hold/keep | +28.47 | +27 / +44 / +93 | 5.96e-08 | +24.31 | +17 / +42 / +81 | 5.96e-08 | Yes |
| Changed | Discard/clear | +28.12 | +44 / +40 / +78 | 5.96e-08 | +30.73 | +54 / +52 / +71 | 1.79e-07 | Yes |
| Changed | Discard/keep | +26.22 | +43 / +44 / +64 | 1.19e-07 | +37.85 | +54 / +69 / +95 | 1.19e-07 | Yes |

## Scope and verification

We started from the three [Exp 7l](exp7l.md) supervised Qwen3-1.7B
adapters, before the first valid-gating lessons. Each start produced
five independent continuations with the same 48 training words, four
phrasings, 192 examples and 96 updates. In each omission fit we replaced
one slot per word with a balanced repeat of a remaining rule. The
comparison estimates the benefit of spending those slots on the fourth
combination. The other rules get more exposure under omission. Absolute
rates are not direct replications of Exp 7q or 7s, which used different
starting points and curricula.

All 15 fits changed 392 adapter tensors each. The [protocol](../docs/EXP7T.md)
gives training token counts. Evaluation used 48 fresh targets, 24 each
at 12 and 14 bits, with eight matched draws per request. We recorded
11,393,280 prompt tokens and 7,946,742 generated tokens. Replay matched
all 46,080 draws, including 33,321 proofs, 11,235 counterexamples, 1,484
rejections and 40 missing answers. All 40 length cutoffs counted.
There were no errors, unknowns or timeouts. Separate alternative
proofs succeeded in 9,867 of 9,906 attempts on counterexamples. The
[aggregate](exp7t.json) includes individual statuses, proof behaviors,
solved and mixed groups, and training summaries.

### Compiler caveat and supplemental simulation

The registered Icarus simulation stopped on one of 650 distinct
proven task and source pairs. That design assigned to a register
before declaring it. Slang also rejected it. Separate compilation
of all 650 designs with both tools found only this rejection. The
formal flow accepted the source, illustrating a portability limit
of proof-only scoring.

A [post hoc audit](../experiments/exp7t_audit.py) required both
diagnostics for this exact source hash and ran the unchanged design
and testbench in Verilator. It matched all 131,072 expected bits
over 8,192 streams. Icarus checked the other 649 designs. Together
the simulations matched the oracle over 13,312,000 streams and
234,291,200 clock edges. Run the supplement with
`python -m experiments.exp7t_audit "$D/verified" --jobs 3`.
The original command still reports the Icarus failure.

The response occurred once, on a taught hold/keep request under
Original in the fit omitting discard/clear. We retained its formal
proof in the aggregate. Requiring strict compiler acceptance would
reduce the proof count by one to 33,320. The matched set already
failed hold/clear, so all joint counts and all eight primary
comparisons are unchanged.

## Next question

Does the output action dominate because it comes first or because
of the phrasing? Test the two remaining formats on these same fits,
reversal alone and paraphrase alone. Compare the two kinds of
single-action errors on matched requests before further training.

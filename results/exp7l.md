# Exp 7l — proof reward improved transfer to unseen lengths when the input specified the size

**With a sized binary literal, GRPO raised the proof rate from 33.0% to
95.1% on new 12-bit detectors and from 32.8% to 94.3% at 14 bits.**
Continued supervised fine-tuning reached 96.9% and 97.0%. Both methods
beat their frozen starts at both lengths. GRPO did not establish
superiority to continued SFT.

The gain depended on the input. When given the same target digits
without their size, the new GRPO adapters proved only 2.4% and 3.1% of
responses. Both were below the frozen starts.

[Preregistered design](../docs/EXP7L.md) · [Aggregate](exp7l.json) ·
[Exploratory diagnostics](exp7l_diagnostics.json) · [Input pilot](exp7k.md)

## What the model learned to do

We gave the target in the specification as a SystemVerilog literal such
as `12'b001010011011`. This tells the model the length and gives it a
constant it can copy directly into the comparison. The model generated the
entire module, including all state, reset, transition, overlap and output
logic. No code was prefilled.

Training continued from three [Exp 7f](exp7f.md) Qwen3-1.7B supervised
adapters on the same 96 patterns as [Exp 7h](exp7h.md). Only the displayed
target changed in the prompt. Supervised RTL answers stayed identical.
During continuation GRPO received one point only for unbounded formal
proof and saw no demonstrations, diagnostics or repair suggestions.
The supervised comparison received one verified answer per prompt.

Both continuations used 48 updates in the same prompt order within each
seed. GRPO sampled eight responses per training prompt. The training
compute and supervision differed. The starts had already seen detector
solutions at 7, 10, 11 and 13 bits. Neither stage trained at 12 or 14 bits.
Earlier studies evaluated these lengths. Pretraining exposure is unknown.

## Primary evaluation with sized literals

Each cell contains 576 draws over 24 fresh patterns, three fitted starts
and eight draws per seed. The evaluation excludes earlier assignments,
reversals and complements. It balances leading bit and proper self-overlap.

| Training | 12-bit interpolation | 14-bit extrapolation |
|---|---:|---:|
| Frozen SFT | 190/576 (33.0%) | 189/576 (32.8%) |
| Literal SFT | 558/576 (96.9%) | 559/576 (97.0%) |
| Literal GRPO | 548/576 (95.1%) | 543/576 (94.3%) |
| Earlier plain SFT | 190/576 (33.0%) | 238/576 (41.3%) |
| Earlier plain GRPO | 253/576 (43.9%) | 105/576 (18.2%) |

Both new methods solved every pattern in every training seed at least once.
The last two rows use the archived plain-trained Exp 7h adapters, evaluated
again in the same engine on the new specifications. Their training took
place in a different run. They provide descriptive context only.

### Predeclared tests

| Contrast | Bits | Gain in percentage points | Patterns improved / tied / worse | Exact one-sided p |
|---|---:|---:|---:|---:|
| Literal GRPO minus frozen | 12 | +62.15 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Literal GRPO minus frozen | 14 | +61.46 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Literal SFT minus frozen | 12 | +63.89 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Literal SFT minus frozen | 14 | +64.24 | 24 / 0 / 0 | 5.96 × 10⁻⁸ |
| Literal GRPO minus literal SFT | 12 | −1.74 | 2 / 9 / 13 | 0.90378 |
| Literal GRPO minus literal SFT | 14 | −2.78 | 2 / 10 / 12 | 0.99744 |

A contrast required a gain of at least five points, no declining seed and
p below .05/3 at **each** length. We used the exact one-sided sign-flip
tail under exchangeability, keeping all 24 paired observations per pattern
together. The inference is conditional on the three starts and their
continuations. Neither equivalence nor superiority in the reverse direction
follows from the third comparison.

## Removing the size

The same engine, patterns and sampling seeds were used for the plain prompt.
The only difference in the request was replacing the literal with its digits.
All comparisons below are descriptive.

| Training | 12-bit plain | 14-bit plain |
|---|---:|---:|
| Frozen SFT | 54/576 (9.4%) | 75/576 (13.0%) |
| Literal SFT | 13/576 (2.3%) | 6/576 (1.0%) |
| Literal GRPO | 14/576 (2.4%) | 18/576 (3.1%) |
| Earlier plain SFT | 26/576 (4.5%) | 54/576 (9.4%) |
| Earlier plain GRPO | 63/576 (10.9%) | 92/576 (16.0%) |

The two new continuations were effective when a literal was available.
They did not acquire reliable autonomous length inference. This check
removes both the explicit count and the literal syntax. It cannot tell
which element the new models relied on.

## Coverage and replication

Each cell contains proofs for seeds 2, 3 and 4 out of 192 each, followed by
**mixed / solved** groups out of 72. Each group comprises eight draws on one
pattern and training seed. A mixed group contains both rewards. A solved
group has at least one proof.

| Bits | Training | Literal input | Plain input |
|---|---|---|---|
| 12 | Frozen SFT | 47, 79, 64 · 58/58 | 16, 20, 18 · 36/36 |
| 12 | Literal SFT | 186, 187, 185 · 12/72 | 2, 3, 8 · 11/11 |
| 12 | Literal GRPO | 183, 184, 181 · 24/72 | 4, 4, 6 · 12/12 |
| 12 | Earlier plain SFT | 51, 61, 78 · 55/57 | 8, 8, 10 · 23/23 |
| 12 | Earlier plain GRPO | 69, 137, 47 · 49/57 | 27, 15, 21 · 37/37 |
| 14 | Frozen SFT | 40, 96, 53 · 60/61 | 25, 26, 24 · 50/50 |
| 14 | Literal SFT | 186, 186, 187 · 14/72 | 0, 1, 5 · 6/6 |
| 14 | Literal GRPO | 180, 182, 181 · 24/72 | 4, 8, 6 · 14/14 |
| 14 | Earlier plain SFT | 80, 66, 92 · 62/62 | 14, 26, 14 · 38/38 |
| 14 | Earlier plain GRPO | 17, 32, 56 · 37/37 | 39, 26, 27 · 43/43 |

With sized literals, GRPO proved 273/288 and 275/288 draws for 12-bit
patterns starting with 0 and 1 respectively. At 14 bits it proved 269/288
and 274/288. The result covers both leading-bit groups. The aggregate
contains every method's first-bit counts, history declaration matches
and status breakdowns by seed.

## Scope of the learning result

The demonstrated history declaration appeared in 571/576 and 568/576
literal GRPO draws at 12 and 14 bits. With plain inputs these counts fell
to 17 and 18. An exploratory template audit found that 815 of the 1,091
literal GRPO proofs matched the entire demonstrated solution after
whitespace removal. Allowing only the fill-counter declaration width to
vary accounted for 1,062 of those proofs. The same checks accounted for
1,108 and 1,109 of the 1,117 literal SFT proofs.

This is evidence that a correctness reward can improve the use of a
previously demonstrated detector construction on new patterns at untrained
lengths. It does not establish general FSM design ability, learning from a
base model alone or an advantage over verified demonstrations. A next
test should preserve the explicit length while changing the literal's
spelling or expressing the count in ordinary language.

## Training and verification

| GRPO seed | 10-bit proofs / 256 | 11-bit proofs / 256 | 13-bit proofs / 256 | Mixed groups / 96 |
|---|---:|---:|---:|---:|
| 2 | 210 | 196 | 227 | 49 |
| 3 | 227 | 224 | 235 | 42 |
| 4 | 224 | 202 | 233 | 48 |

All 2,304 GRPO training rewards replayed on CPU with matching verdicts
and extracted hashes. No training witness recovery was required.

| Evaluation | Proofs | Counterexamples | Rejected | No code | Cutoffs | Input tokens | Generated tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sized literal | 3,373 | 2,226 | 149 | 12 | 10 | 1,221,120 | 879,585 |
| Plain | 415 | 3,322 | 2,019 | 4 | 3 | 1,203,840 | 874,719 |

All draws had the same 768-token generation limit. We kept all 13 cutoffs.
All 11,520 evaluation responses replayed identically on CPU. No witness
recoveries, unknowns, timeouts or unresolved errors occurred. Icarus
independently checked the 354 distinct successful source and specification
pairs on every binary stream of length n+1 following reset. All 7,127,040
streams and 111,050,752 clock edges agreed with the oracle.

Follow the [protocol](../docs/EXP7L.md) through replay and simulation.
Regenerate the separate exploratory counts with
`python -m experiments.exp7i_diagnostics "$D/verified" --study exp7l`.

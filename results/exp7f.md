# Exp 7f — supervised detector learning replicated, length transfer was uneven

**All three narrow fits beat the base model on fresh 10–11-bit patterns.** They
averaged 72.0% formally proven responses. Replacing half the examples with shorter
and longer patterns lowered that rate to 62.0%. At the skipped length of 12 bits
the diverse fits gained 4.69 percentage points, below the prespecified five-point
minimum. They reached 18.2% at 14 bits, beyond either training range.

[Protocol](../docs/EXP7F.md) · [Aggregate results](exp7f.json) · [Earlier pilot](exp7e.md)

## Matched comparison

We trained six independent Qwen3-1.7B adapters from the same base. For each of
seeds 2, 3 and 4, narrow training used the original 96 examples at 10 and 11 bits.
Diverse training retained 48 in the same positions and added 24 each at 7 and
13 bits. Both used 36 updates. The diverse curriculum contained 0.68% fewer
supervised tokens. The intervention changes both the lengths and the number of
examples per length. There is no separate estimate of either effect.

The 96 fresh evaluation patterns exclude prior assignments, reversals and
complements. Every arm received eight matched requests per pattern. Only unbounded
proof earned credit. The shared base earned **0/768**. The earlier pilot is excluded
from all counts. The original held-out sets remain sealed.

| Pattern length | Narrow proofs | Diverse proofs | Narrow mixed groups | Diverse mixed groups |
|---|---:|---:|---:|---:|
| 10 | 242/384 (63.0%) | 206/384 (53.6%) | 40/48 | 43/48 |
| 11 | 311/384 (81.0%) | 270/384 (70.3%) | 34/48 | 39/48 |
| **12, primary** | **0/768** | **36/768 (4.69%)** | **0/96** | **29/96** |
| 13 | 0/384 | 91/384 (23.7%) | 0/48 | 43/48 |
| 14 | 0/384 | 70/384 (18.2%) | 0/48 | 30/48 |

A mixed group contains at least one proof and one zero reward for a particular
pattern and training seed. Three fits each saw the same 16 patterns per length,
except at 12 bits where each saw 32. The 96 primary groups cover 32 unique patterns.

| Curriculum and seed | 10 bits /128 | 11 bits /128 | 12 bits /256 | 13 bits /128 | 14 bits /128 |
|---|---:|---:|---:|---:|---:|
| Narrow 2 | 86 | 103 | 0 | 0 | 0 |
| Diverse 2 | 64 | 94 | 12 | 33 | 27 |
| Narrow 3 | 84 | 91 | 0 | 0 | 0 |
| Diverse 3 | 73 | 95 | 12 | 31 | 22 |
| Narrow 4 | 72 | 117 | 0 | 0 | 0 |
| Diverse 4 | 69 | 81 | 12 | 27 | 21 |

## Primary decision

**The result missed the prespecified effect threshold.** All three pairs gained
12/256 at 12 bits. Across fits, diverse training improved on 12 distinct patterns
and tied on the other 20. Seven patterns were solved at least once by all three
diverse fits. Under the prespecified exchangeability assumption, flipping each
pattern's total across all seeds and draws gives a one-sided exact p of 2⁻¹²
(0.000244). The direction is consistent, but the observed 4.6875-point gain falls
short of five points. These inferences condition on the six fitted adapters.

On familiar lengths the narrow fits earned 553/768 versus 476/768 for diverse,
a decrease of 10.03 points. This held in each seed pair. The pilot's 65.1% and
the current 72.0% came from different patterns and seeds. Their difference cannot
be attributed to a training change.

## What transferred?

At 13 bits the diverse fits had direct training exposure. At 14 bits neither
curriculum had examples. Diverse training produced some correct implementations
there in every seed. These secondary probes use different words at each length.
The higher success at 14 than at 12 warns against assuming difficulty increases
monotonically with length. It does not establish a general advantage for extrapolation.

An exploratory source check found that in 417/768 diverse 12-bit attempts, the
response exactly matched a detector template for a different width with the
requested digits substituted, ignoring whitespace. Of those, 258 used an 11-bit
template and 99 used a 13-bit template. The narrow fits made the same kind of
error in 421/768 attempts. Copying digits often succeeded while matching the
register width, fill threshold and comparison to the pattern length remained hard.

The 14-bit result is sensitive to the first bit. Diverse training earned 57/192
proofs on leading-one patterns and 13/192 on leading-zero patterns. This exploratory
split contains only eight distinct patterns on each side. Future samples should
retain the first-bit balance.

## Verification and limitations

All 5,376 completions replayed with identical initial verdicts, rewards and extracted
hashes. There were 1,226 proofs, 2,265 counterexamples, 1,664 rejected candidates and
221 responses without code. There were no errors, unknowns or timeouts. We retained
all 219 token-limit cutoffs. The total was 1,118,208 prompt tokens and 1,022,266
completion tokens.

We separately simulated all 109 distinct successful specification and source pairs
in Icarus. Every stream of length n+1 following reset agreed with the independent
oracle, covering 1,140,736 streams and 17,125,376 clock edges. The formal checker
alone determined the reward. Of the 1,226 successful responses, 1,137 matched the
demonstrated template for the requested pattern after removing whitespace. The
study shows that a small model can repeatedly apply this construction. General FSM
reasoning and learning from a proof reward remain open questions.

## Suggested follow-up

Keep the model and use fresh 13-bit prompts for a supervised-start comparison.
After diverse training, proof rates ranged from 21.1% to 25.8% across seeds, with
43/48 mixed groups. Each seed clears the descriptive 15–60% difficulty and half-mixed
targets. Reserve fresh 12- and 14-bit probes to measure whether improvements extend
beyond the trained length. Keep familiar lengths to monitor regression.

Compare continued supervised learning and proof-reward GRPO from the same diverse
adapters against a frozen control. Fix a new protocol with equal numbers of
evaluation draws before training. Include a diagnostic that gives the pattern length
explicitly to separate counting errors from inconsistent RTL widths. No reinforcement
learning was run in this study.

## Reproduction

Follow the [frozen procedure](../docs/EXP7F.md), keeping each training directory
and the final `verified` directory under the same root. Run
`python -m experiments.exp7f_diagnostics "$D"` to regenerate the aggregate. The
`exploratory` section covers template errors, leading bits and solved-pattern
overlap across seeds. These analyses were added after sampling began.

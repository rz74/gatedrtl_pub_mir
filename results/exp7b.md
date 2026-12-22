# Exp 7b — a valid module skeleton helped more answers reach the solver

**Zero proofs in both arms.** The skeleton increased the share of answers with a decisive
formal verdict from 16.8% to 59.1%. Every decisive verdict was a counterexample. In an
exploratory simulation, seven skeleton answers pulsed at the right time for the target
word. All seven also pulsed when only its last bit changed.

## Paired result

The [frozen study](../docs/EXP7B.md) paired eight draws per prompt across 48 fresh patterns
and two sampling protocols. Both arms used Qwen3-1.7B and returned complete modules. The
control included the module header. The skeleton additionally supplied a clocked process,
reset priority and output clearing. It left state declarations, state reset, transitions and
match detection to the model. Each pair used the same generation seed and token limit.

| Outcome | Header | Skeleton |
|---|---:|---:|
| Attempts | 768 | 768 |
| No code | 133 | 16 |
| Rejected before formal comparison | 506 | 298 |
| Decisive verdict | 129 (16.8%) | 454 (59.1%) |
| Proven | 0 | 0 |
| Proven given decisive | 0/129 | 0/454 |
| Specifications reaching a verdict at least once | 67/96 | 92/96 |
| Completion cutoffs | 135 | 16 |
| Prompt tokens | 167,424 | 248,448 |
| Completion tokens | 280,908 | 219,310 |

The primary proof-rate difference was **0 percentage points**. All 48 pattern-level
differences were zero, giving an exact one-sided sign-flip p-value of 1. The prespecified
claim of improved correctness received no support. The tie gives little information about
differences in rare success probabilities. Neither arm produced any within-prompt reward
variation for proof-only training.

The secondary difference in decisive verdicts was **+42.3 percentage points**. Of the 768
pairs, 374 reached a verdict only with the skeleton, 49 only with the header, 80 with both
and 265 with neither. Rejections include policy, lint, elaboration and structural checks.
The added prompt length and control-flow hints are part of the intervention. This comparison
cannot isolate their individual effects.

| Prompt | Sampling | Bits | No code | Rejected | Failed proof | Cutoffs | Prompt tokens | Completion tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Header | Every edge | 8–9 | 43 | 135 | 14 | 43 | 39,264 | 75,083 |
| Skeleton | Every edge | 8–9 | 3 | 63 | 126 | 3 | 57,696 | 52,724 |
| Header | Every edge | 10–11 | 39 | 135 | 18 | 40 | 39,648 | 74,105 |
| Skeleton | Every edge | 10–11 | 1 | 86 | 105 | 1 | 58,080 | 49,891 |
| Header | Valid edges | 8–9 | 25 | 114 | 53 | 26 | 44,064 | 65,350 |
| Skeleton | Valid edges | 8–9 | 6 | 62 | 124 | 6 | 66,144 | 58,322 |
| Header | Valid edges | 10–11 | 26 | 122 | 44 | 26 | 44,448 | 66,370 |
| Skeleton | Valid edges | 10–11 | 6 | 87 | 99 | 6 | 66,528 | 58,373 |

Each row has 192 draws and 24 groups. All rows had zero proofs, zero conditional success,
zero unique successful sources, zero solved or mixed groups, and zero remaining errors,
timeouts or unknown verdicts. Cutoffs can overlap any outcome.

## What did the transitions do?

[Exploratory checks](../docs/EXP7B_CHECKS.md) simulated all 583 designs with formal verdicts.
The populations differed by arm. The probes describe behavior within each selected set.

| Diagnostic | Header | Skeleton |
|---|---:|---:|
| Correct reset, no early hit, pulse on the exact word | 0/129 | 7/454 |
| Also reject every single-bit change | 0/129 | 0/454 |
| Output stayed at binary zero throughout the finite probe suite | 77/129 | 244/454 |
| First mismatch in saved witness was a missed pulse | 78/129 | 347/454 |
| First mismatch was a spurious pulse | 51/129 | 107/454 |

The seven positive traces came from seven specifications. As a **post hoc** check, we
enumerated every word of the requested length, starting each with reset, with no pauses.
We counted words producing a single pulse on the last edge with no earlier pulse.
A correct detector accepts exactly one.

- Three accepted every word (512/512, 1,024/1,024 and 2,048/2,048).
- One accepted 256/512.
- Three accepted 2/512 each. These nine-bit designs compared the previous eight samples
  with the target prefix. They ignored the bit arriving on the decision edge.

All seven accepted the target with its last bit flipped. For example, an eight-bit register
containing the prefix of a nine-bit word is insufficient if the comparison omits the new bit.
This is a concrete reason to test the distinction between stored history and current input.
The small selected subset cannot establish how widespread this particular mistake is.

## Validation and limits

Independent simulation of all 96 references agreed with a Python string oracle on 18,852
edges, including 553 high outputs. The 96 independent shift-register controls passed every
probe. A CPU replay reproduced all original source hashes and statuses, including **two
conversion errors** in the skeleton arm. The initial analysis stopped. Each affected
design yielded a post-reset mismatch both in the unchanged bounded flow and in an ABC PDR
rerun with earlier variable-select mapping. The [recovery procedure](../docs/EXP7B_CHECKS.md)
was added during sampling. Neither response changed or earned reward. Excluding those two
from the decisive count would still leave 452 versus 129 and zero proofs. No draws were
regenerated.

These are calibration results. There was no training, model scaling or held-out evaluation.
A useful next comparison would keep the skeleton and explicitly distinguish pre-edge history
from the arriving bit in the prompt. Use new patterns and retain the last-bit flip as a
diagnostic. Supplying the comparison expression itself would give away the central operation.

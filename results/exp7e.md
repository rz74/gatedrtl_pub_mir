# Exp 7e — supervised examples taught a detector template at familiar lengths

**Qwen3-1.7B went from 0/384 to 250/384 proven designs (65.1%) on fresh 10–11-bit
patterns.** The adapter solved 45 of 48 specifications at least once in eight tries.
At 12–13 bits it earned zero proofs in 128 attempts. The evidence supports applying a
demonstrated template to new patterns of familiar lengths. Transfer across lengths was weak.

The [study protocol](../docs/EXP7E.md) fixed one training seed, the primary patterns,
matched inference and the decision rule before the run. This is a supervised pilot.
No reinforcement learning was performed. The original test, extrapolation and transfer
sets remain sealed.

## What the model learned

The 96 demonstrations all used a shift register and a count of samples received since
reset. The model had to return full SystemVerilog from a behavioral prompt and a module
header. Neither arm received a skeleton, reference implementation, examples at inference
time or feedback. Both used the same eight request seeds per specification, with a limit
of 768 completion tokens per attempt.

| Evaluation | Patterns | Base proofs | Supervised proofs | Patterns solved at least once | Mixed groups |
|---|---:|---:|---:|---:|---:|
| **Fresh, 10–11 bits** | **48** | **0/384** | **250/384 (65.1%)** | **45/48** | **37/48** |
| Shorter, 6–7 bits | 16 | 0/128 | 28/128 (21.9%) | 6/16 | 5/16 |
| Longer, 12–13 bits | 16 | 0/128 | 0/128 (0%) | 0/16 | 0/16 |
| Seen during training | 8 | 0/64 | 47/64 (73.4%) | 8/8 | 6/8 |

The last two columns describe the adapter. A mixed group contains at least one proof
and at least one zero reward. All base groups had constant zero reward. The 65.1% rate
counts individual completions. The 45/48 figure allows eight chances per specification.

**Primary result.** The paired difference was +65.1 percentage points. The adapter
improved on 45 patterns and tied on three. Under the prespecified exchangeability
assumption, the exact one-sided sign-flip probability is 2⁻⁴⁵ (approximately
2.84 × 10⁻¹⁴). This clears the five-point and .05 thresholds. The inference is
conditional on this fitted adapter. A single seed provides no estimate of variation
between training runs. The other groups are descriptive only.

**Template reuse.** The primary patterns share no reversal or complement group with
a training pattern. None of the 250 successful fresh responses had an exact training
source hash. However, 237/250 (94.8%) matched the demonstrated implementation instantiated
for the new specification after whitespace removal. There were 59 distinct successful
source hashes. The result is narrow evidence of parameter substitution. It does not
demonstrate discovery of a new detection algorithm or general FSM design ability.

## Difficulty and transfer

| Fresh length | Adapter proofs | Patterns solved | Mixed groups |
|---|---:|---:|---:|
| 6 | 23/64 (35.9%) | 4/8 | 3/8 |
| 7 | 5/64 (7.8%) | 2/8 | 2/8 |
| 10 | 112/192 (58.3%) | 21/24 | 16/24 |
| 11 | 138/192 (71.9%) | 24/24 | 21/24 |
| 12 | 0/64 (0.0%) | 0/8 | 0/8 |
| 13 | 0/64 (0.0%) | 0/8 | 0/8 |

In the primary group the adapter earned 108/192 proofs on leading-zero patterns and
142/192 on leading-one patterns. This rules out a gain confined to the leading-one
shortcut documented in the [state study](exp7d.md). The 96 demonstrations contained
twice as many eleven-bit as ten-bit examples. Length, training frequency and the
required numeric constants can all affect the outcome.

An exploratory [source comparison](../experiments/exp7e_diagnostics.py) found that
59/128 longer attempts reproduced the demonstration with the correct target digits
but kept a ten- or eleven-bit template. Those 59 included 34 counterexamples and 25
rejections. A further 60 longer attempts had different digits in their single recognized
binary equality. The classifier counts source forms and cannot establish the cause of
every failure. It never repairs a design or awards credit.

Shorter words were also outside the training distribution. Some valid implementations
used unconventional literal widths. For example, a five-bit history can supply the five
previous bits of a six-bit comparison when the incoming bit and expression width are
handled correctly. The proof and independent simulation determine correctness.

## Verification and training checks

| Group | Model | No code | Rejected | Counterexample | Proven | Cutoffs | Completion tokens |
|---|---|---:|---:|---:|---:|---:|---:|
| Fresh | Base | 90 | 254 | 40 | 0 | 90 | 140,014 |
| Fresh | SFT | 3 | 26 | 105 | 250 | 3 | 59,087 |
| Shorter | Base | 34 | 84 | 10 | 0 | 34 | 54,143 |
| Shorter | SFT | 0 | 8 | 92 | 28 | 0 | 18,146 |
| Longer | Base | 30 | 88 | 10 | 0 | 30 | 48,431 |
| Longer | SFT | 0 | 33 | 95 | 0 | 0 | 19,342 |
| Seen | Base | 18 | 43 | 3 | 0 | 18 | 25,988 |
| Seen | SFT | 1 | 2 | 14 | 47 | 1 | 10,034 |

Both arms used 145,120 prompt tokens. Actual completion totals were 268,576 for the
base and 106,609 for the adapter. Cutoffs overlap other outcomes. On the primary
patterns, proofs conditional on a decisive verdict were 0/40 for the base and 250/355
(70.4%) for the adapter. [Aggregate data](exp7e.json) include all subgroup counts.

All 96 demonstrations and 80 fresh positive controls proved against independent
prefix automata. A Python history oracle matched the references across 33,921 edges.
The three epochs used all examples with 36 optimizer updates. Mean training losses
were 0.9241, 0.0445 and 0.0051. The adapter passed finite-weight and activity checks.
Each generation was checked against its expected adapter identity.

CPU replay matched all 1,408 statuses, rewards and source hashes without recovery,
timeouts or unknowns. Every proof passed directed, random and previous-bit checks.
As an additional finite cross-check, Icarus compiled the policy-checked SystemVerilog
directly for all 81 distinct successful specification/source pairs. For each N-bit
detector we tried all streams of N+1 bits after reset and checked every output against
a string oracle. All 220,800 streams and 2,791,168 edges agreed.

## Next experiment

Keep the model fixed. For a transfer study, compare the current narrow training mix
with an equally sized set spanning more lengths. Keep some interior lengths and a
longer range unseen, and report results across multiple training seeds.

For a future RL comparison, fresh ten-bit prompts after supervised initialization
are the clearest calibration candidate. Their 58.3% proof rate and 16/24 mixed groups
meet the pilot's descriptive targets. Confirm this on new calibration prompts and
compare against continued supervised training with a fixed evaluation protocol.
This would be a new hypothesis about improvement after supervision. The original
question of learning directly from proof-only reward remains open.

## Reproduction

Follow the [frozen commands](../docs/EXP7E.md). On the verified run, execute
`python -m experiments.exp7e_diagnostics "$D/verified"` for the exploratory field and
`python -m experiments.exp7e_crosscheck "$D/verified" --jobs 3` for the extra simulator audit.
The aggregate also includes epoch means from `experiments.exp7e.training_check`.

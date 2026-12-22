# Exp 7d — supplying state and a fill counter reduced formal verification rates

Qwen3-1.7B earned **zero proofs in 768 attempts per arm**. Supplying an N-bit
history register, its reset and a working fill counter reduced the fraction of responses
that reached a decisive formal verdict from 55.1% to 25.4%. None of the 195 state-arm
designs that reached simulation recognized the exact target with the required timing.

## What changed

The [frozen protocol](../docs/EXP7D.md) reused the original module skeleton as the control.
The state arm specified storage for exactly the requested number of bits, with the newest
bit at position zero. It supplied a counter that resets to zero and counts accepted
samples up to the pattern length. The model still had to write the history update,
recognize the pattern and decide when enough bits had arrived. Both arms returned full
RTL. There was no automatic completion or repair.

The 48 fresh patterns were balanced by length (10 or 11), first bit and self-overlap.
Each was tested on every-edge and valid-qualified sampling, with eight matched draws per
specification. The two arms shared model revision, seeds and completion limits. The
scaffold changed several things at once, including prompt length. Earlier studies used
different patterns and are excluded from this comparison.

## Paired outcomes

| Outcome | Skeleton | State and counter |
|---|---:|---:|
| Attempts | 768 | 768 |
| No code | 28 | 19 |
| Rejected before formal comparison | 317 | 554 |
| Decisive verdict | 423 (55.1%) | 195 (25.4%) |
| Proven | 0 | 0 |
| Proven given decisive | 0/423 | 0/195 |
| Specifications with a decisive verdict | 92/96 | 82/96 |
| Cutoffs | 28 | 19 |
| Prompt tokens | 249,216 | 296,448 |
| Completion tokens | 219,217 | 260,065 |

The primary difference in proof rates was zero percentage points. The exact one-sided
sign-flip p-value was 1 because all 48 pattern-level differences tied. The result gives
no support for improved correctness and little information about very rare successes.
There was no reward variation within any group for proof-only training.

The descriptive difference in decisive verdicts was −29.7 percentage points. Among
768 paired draws, 109 reached a verdict in both arms, 314 only in the control, 86 only
with supplied state and 259 in neither. Every decisive verdict was a counterexample.

## Behavior of the designs reaching formal verification

| Required behavior | Skeleton | State and counter |
|---|---:|---:|
| Pulse on time for the target with no earlier pulses | 3 | 0 |
| Also stay low when the last bit changes | 1 | 0 |
| Also reject every other single-bit change | 1 | 0 |
| Also pass all four history checks | 0 | 0 |
| Pass the full directed and random probe suite | 0 | 0 |

The one control design passing the one-bit checks missed the target after a preceding
one, as seen in [Exp 7c](exp7c.md). No state-arm design qualified for the four history
checks. Among the simulated designs, 235/423 control and 162/195 state designs stayed
at binary zero throughout the finite suite. Different subsets reached the solver in each
arm. These probes cannot characterize the rejected designs.

## Why were so many responses rejected?

After seeing the outcomes, we reran lint on the rejected answers that passed source
policy and reviewed the saved elaboration diagnostics. The [diagnostic script](../experiments/exp7d_rejections.py)
assigns one category per rejection, using the first lint error when present. A response
can contain additional mistakes.

| Selected rejection category | Skeleton | State and counter |
|---|---:|---:|
| Too many digits for the literal width | 191 | 238 |
| Syntax error | 11 | 113 |
| Yosys nesting or initialization error | 10 | 124 |
| Nonconstant expression | 1 | 24 |
| All remaining categories | 104 | 55 |
| **Total** | **317** | **554** |

In the state arm, 109 of 113 syntax errors pointed to a line beginning with a declaration,
compared with 5 of 11 in the control. Of the literal-width errors, 127 state answers used
the target digits with a nonbinary base and 64 used a binary width shorter than the word.
The corresponding control counts were 31 and 148. The declaration and initialization
diagnostics suggest checking where the model inserts local variables when the supplied
counter has already introduced an executable statement. This follow-up was exploratory.
It does not identify the cause of the difference between prompts.

## Results by setting

| Sampling | Bits | Arm | No code | Rejected | Counterexample | Cutoffs | Prompt tokens | Completion tokens |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Every edge | 10 | Skeleton | 7 | 71 | 114 | 7 | 57,984 | 50,701 |
| Every edge | 10 | State | 1 | 126 | 65 | 1 | 69,696 | 57,022 |
| Every edge | 11 | Skeleton | 9 | 82 | 101 | 9 | 58,176 | 52,772 |
| Every edge | 11 | State | 7 | 141 | 44 | 7 | 70,080 | 63,755 |
| Valid edges | 10 | Skeleton | 2 | 90 | 100 | 2 | 66,432 | 56,762 |
| Valid edges | 10 | State | 5 | 140 | 47 | 5 | 78,144 | 68,018 |
| Valid edges | 11 | Skeleton | 10 | 74 | 108 | 10 | 66,624 | 58,982 |
| Valid edges | 11 | State | 6 | 147 | 39 | 6 | 78,528 | 71,270 |

Each row contains 192 draws across 24 groups. All had zero proofs, zero conditional
success, zero distinct proven sources, zero mixed or solved groups and no remaining
timeouts, unknowns or errors. Cutoffs overlap other outcomes. No proofs occurred for
either leading bit or either overlap class. Full counts appear in the
[aggregate results](exp7d.json).

## Controls and verification

Independent simulation matched the Python oracle on 18,596 reference edges, including
424 hits. The 96 uncompleted state scaffolds all failed formal verification. Correct
manual completions proved on all 96. Removing the guard against incomplete history
proved on exactly the 48 specifications beginning with one. Reset zeros cannot supply
that first bit. This shortcut did not yield any proofs in the sampled answers.

Local replay matched all 1,536 original statuses, rewards and extracted source hashes.
Four state answers had variable-select conversion errors. Both checks in the
[recovery rule](../docs/EXP7B_CHECKS.md) produced concrete mismatches for each.
One additional failure required reading beyond the stored trace prefix, with the
same verdict. No answers were replaced. There was no training or held-out evaluation.

For reproduction follow the [protocol](../docs/EXP7D.md). The aggregate file adds
`exploratory_rejections` to the verified analysis. Generate that field using
`python -m experiments.exp7d_rejections "$D/verified/draws.jsonl" --jobs 3`.

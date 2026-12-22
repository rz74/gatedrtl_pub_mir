# Exp 7c — an explicit timing reminder yielded no proofs

Qwen3-1.7B produced **zero proven detectors in 768 attempts per arm**. Adding a reminder
about the incoming bit and nonblocking assignments to the same module skeleton gave no
evidence of improved correctness. Two timing-arm answers and one control answer recognized
the target while rejecting every one-bit change. **All three missed the target when a
single one preceded it.**

## Paired comparison

The [protocol](../docs/EXP7C.md) fixed the prompts, proof rule and analysis before inference.
Both arms returned complete RTL. The timing arm added one paragraph explaining that stored
state represents earlier samples and the current input belongs to the decision on this edge.
The intervention also adds prompt tokens. Its components cannot be separated here.

We used 48 new patterns, two sampling protocols and eight paired seeds per specification.
Excluding all previous reversal and complement groups left only five eight-bit and eleven
nine-bit patterns. The other 32 were split evenly between lengths ten and eleven. The
length mix differs from [Exp 7b](exp7b.md). Only comparisons within this study are paired.

| Outcome | Skeleton | Skeleton + timing |
|---|---:|---:|
| Draws | 768 | 768 |
| No code | 23 | 10 |
| Rejected before formal comparison | 278 | 299 |
| Decisive formal verdict | 467 (60.8%) | 459 (59.8%) |
| Proven | 0 | 0 |
| Proven given a decisive verdict | 0/467 | 0/459 |
| Specifications with a decisive verdict | 95/96 | 94/96 |
| Completion cutoffs | 23 | 10 |
| Prompt tokens | 248,752 | 292,528 |
| Completion tokens | 224,389 | 187,587 |

The primary proof-rate difference was zero percentage points. All 48 pattern-level
differences tied, so the exact one-sided sign-flip p-value was 1. This gives little
information about differences in very rare success rates. Neither prompt produced any
within-group reward variation for proof-only training.

The difference in decisive formal verdicts was −1.04 percentage points. Both arms reached
a verdict in 301 pairs, only the skeleton in 166, only the timing arm in 158 and neither
in 143. Every decisive verdict had a counterexample.

## Did the designs use the incoming bit?

The [preregistered probes](../docs/EXP7C.md) used Icarus on elaborated logic and a Python
history oracle. Counts are over all 768 attempts per arm. Only the 467 and 459 designs with
decisive verdicts were simulated. Each row includes all requirements above it.

| Required behavior | Skeleton | Skeleton + timing |
|---|---:|---:|
| Quiet through reset and every proper prefix, then pulse on the target | 23 | 20 |
| Also stay low when only the final bit is flipped | 1 | 2 |
| Also reject all other one-bit changes | 1 | 2 |
| Also match overlap, reset, pause and random vectors | 0 | 0 |

The three successes on the final-bit diagnostic came from distinct specifications, all
using every-edge sampling. One additional success in the timing arm is too little to infer
a reliable effect. The diagnostic cannot substitute for a proof.

### Why the three closest designs failed

In an exploratory check, we reset before each word and enumerated all words of the requested
length. Each of the three produced a clean final pulse for only the intended word. We then
prepended a single bit, leaving the target suffix untouched. All three detected the target
after a zero. All three missed it after a one.

| Arm | Target length | Register width | Pulse after leading 0 | Pulse after leading 1 |
|---|---:|---:|---|---|
| Skeleton | 11 | 16 | Yes | No |
| Timing | 10 | 16 | Yes | No |
| Timing | 10 | 32 | Yes | No |

Each design compared the entire register with a zero-extended pattern. A previous one
remained in the high bits and prevented a match. The 32-bit design also accepted the last
nine bits of its ten-bit target immediately after reset. The reset zeros supplied the
missing leading zero. These cases illustrate two separate requirements. Ignore samples
older than the pattern, and wait for enough real samples after reset. This diagnosis
describes three selected designs. Its prevalence across all answers is unknown.

## Results by setting

| Sampling | Bits | Arm | Draws | No code | Rejected | Counterexample | Cutoffs | Prompt tokens | Completion tokens |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Every edge | 8–9 | Skeleton | 128 | 1 | 37 | 90 | 1 | 38,488 | 33,901 |
| Every edge | 8–9 | Timing | 128 | 0 | 35 | 93 | 0 | 45,784 | 25,172 |
| Every edge | 10–11 | Skeleton | 256 | 8 | 109 | 139 | 8 | 77,440 | 68,121 |
| Every edge | 10–11 | Timing | 256 | 3 | 111 | 142 | 3 | 92,032 | 52,913 |
| Valid edges | 8–9 | Skeleton | 128 | 2 | 28 | 98 | 2 | 44,120 | 39,061 |
| Valid edges | 8–9 | Timing | 128 | 0 | 38 | 90 | 0 | 51,416 | 34,666 |
| Valid edges | 10–11 | Skeleton | 256 | 12 | 104 | 140 | 12 | 88,704 | 83,306 |
| Valid edges | 10–11 | Timing | 256 | 7 | 115 | 134 | 7 | 103,296 | 74,836 |

Every setting had zero proofs, zero conditional success, zero distinct proven sources,
zero mixed or solved groups and zero unresolved formal outcomes after recovery. Cutoffs
overlap the other categories. The [aggregate data](exp7c.json) include the cell probes.
The diagnostic field `unknown` counts simulated traces with unknown logic values,
separate from formal UNKNOWN verdicts.

## Validation and reproduction

All 96 reference implementations matched the oracle on 19,183 edges. All 96 independent
correct implementations proved. All 96 planted prefix-only faults missed the final-bit
distinction and produced counterexamples.

CPU replay matched every original verdict, reward and extracted source hash. One variable
bit selection per arm caused an AIG conversion error. Each had both counterexamples required
by the [recovery rule](../docs/EXP7B_CHECKS.md). A separate trace reader limit hid one late
mismatch. Repeating the same proof with an extended trace reader matched the saved prefix
and showed the mismatch at trace index 68. The diagnostic resumed with the same verdict
and reward. No answer was regenerated or repaired.

Follow the [reproduction steps](../docs/EXP7C.md) and then run
`python -m experiments.exp7c_report "$D/verified" --enumerate-words` to regenerate the
aggregate data. The extra word enumeration and leading-bit tests are exploratory.
No training, model scaling or held-out evaluation took place.

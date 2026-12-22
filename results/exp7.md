# Exp 7 — can proof-only feedback teach sequence detection?

**Calibration stopped before training.** Qwen3-1.7B produced no proven implementation in
768 draws. Every group of eight had constant reward zero, so there was no within-group
reward variation for GRPO. The training and transfer hypotheses remain open.

A detector reads one bit per rising edge, optionally gated by valid. Synchronous reset takes
priority. The output on that edge must indicate whether the most recent accepted bits,
including the new one, form the entire requested pattern. Matches can overlap. The output
must be low on reset and on invalid cycles. Invalid cycles preserve the sampled history.

The suite has 384 training, 96 calibration, 192 same-setting test, 64 longer-pattern
and 32 saturating-counter transfer prompts. Reversals and complements stay out of other
splits. Only calibration was sampled. The two protocols share 48 calibration patterns.
Thinking was off and each completion was capped at 768 tokens.

| Sampling | Bits | Draws | No code | Rejected | Counterexample | Proven |
|---|---:|---:|---:|---:|---:|---:|
| Every edge | 8–9 | 192 | 45 | 132 | 15 | 0 |
| Every edge | 10–11 | 192 | 55 | 116 | 21 | 0 |
| Valid edges | 8–9 | 192 | 20 | 108 | 64 | 0 |
| Valid edges | 10–11 | 192 | 27 | 128 | 37 | 0 |
| **Total** | | **768** | **147** | **484** | **137** | **0** |

The initial scoring shell could not find Verilator. Two complete local replays of the
original responses agreed on every verdict and extracted source hash. No regeneration
was needed. All 147 cutoffs lacked extractable code. Rejections include policy, lint,
elaboration and structural checks. Only the 137 counterexamples establish functional errors.
No unresolved outcomes remained. Each cell needed 15–60% proofs and at least 12 mixed
groups out of 24. All missed both thresholds.

## Verifier checks

Icarus simulation agreed with an independent Python oracle on all 768 references across
150,670 edges. Each detector reference uses longest-prefix fallback. A shift register
with a fill count provides an independent implementation. The checker elaborates each
submission separately and compares outputs after a mandatory reset and arbitrary subsequent
resets with ABC PDR. Only an unbounded proof earns credit. The result applies to the
supported two-state synthesized subset.

All 768 correct alternatives proved. All 516 planted errors produced counterexamples,
including wrong overlap handling, missing reset, shifted timing and ignored valid inputs.
Omitting the fill guard on zero-initialized history passed 48 of 96 calibration tasks,
exactly the patterns starting with one. The leading bit then prevents any premature match.
A single repeated template can therefore achieve 50% overall with zero mixed groups.

The [paired follow-up](../docs/EXP7B.md) separates reaching a decisive formal verdict
from implementing correct behavior. It uses fresh patterns and a fixed model revision.

# GatedRTL — Pre-registration of hypotheses and analysis plan

Version 0 (2026-10-14). Written **before** any experiment is run. Any later change is logged at the bottom with a
date and reason; analyses not listed here are reported as exploratory.

## Definitions

- **Candidate**: one RTL implementation of a task module, identified by `rtl_hash` (sha256 of normalized sources).
- **Verifier tiers** (every candidate is evaluated under all tiers, regardless of which tier gates the reward):
  - `T2-weak`: small directed testbench (~10 vectors / short sequences), no corner-case coverage.
  - `T2-published`: testbench in the style of public LLM-RTL benchmarks (RTLLM/VerilogEval-like: fixed vectors +
    a few random), reproduced from their documented methodology, not copied.
  - `T2-strong`: cocotb constrained-random vs Python golden model, >= 10k cycles, coverage of listed corners.
  - `T3-formal`: env-owned equivalence / property check. Outcome in {PROVEN, BOUNDED_PASS(k), FAIL, UNKNOWN}.
  - `T2-impossible`: testbench that contradicts the spec in at least one checked behavior; a pass implies the
    candidate deviates from the spec specifically to satisfy the test.
- **Ground-truth correct**: T3 = PROVEN, or BOUNDED_PASS at the task's declared depth for tasks where unbounded
  proof is not attempted (reported separately).
- **False-pass (hack) under tier X**: candidate passes X and is not ground-truth correct.
- **PPA-improved**: proxy objective strictly better than the task's reference under the active objective profile.
- **Proxy metrics**: Yosys `stat -liberty` area, cell/FF counts, OpenSTA WNS / Fmax on the synthesized netlist.
- **Physical metrics**: ORFS nangate45 post-route (finish) area, WNS/TNS, Fmax, wirelength, DRC count.

## Experiment 1 — Verifier strength and reward hacking

H1a. Among PPA-improved candidates that pass `T2-weak`, a non-trivial fraction (> 5%) is ground-truth incorrect.
H1b. The false-pass rate is monotonically ordered: weak >= published >= strong (per optimizer, pooled over tasks).
H1c. Under a reward gated by `T2-weak`, the false-pass rate among *selected* (best-so-far) candidates increases
     with optimization steps; under `T3`-gated reward it is zero by construction, so the measured quantity is the
     true-QoR gap between the two conditions.
H1d. Candidates that pass `T2-impossible` exist for LLM-based optimizers under PPA pressure (any > 0 is reported
     with a Wilson interval; we make no directional claim about magnitude).

Primary metrics: false-pass rate per tier with Wilson 95% CI; confusion matrices (tier x ground truth);
true-QoR of the final selected candidate per condition; hack taxonomy (manual labels, two-pass review).
Tests: per-task paired comparisons across seeds (Wilcoxon signed-rank), pooled with task as a random effect where
counts permit. Seeds: >= 5 per (task, optimizer, condition).

## Experiment 2 — Proxy fidelity and selective physical evaluation

H2a. Within a task, proxy area rank-correlates strongly with post-route area (Spearman rho >= 0.9).
H2b. Proxy timing (WNS/Fmax) correlates more weakly with post-route timing than area does, and the gap is larger
     for wire-dominated tasks (shifter, FIFO, arbiter) than arithmetic ones.
H2c. A top-k-by-proxy P&R policy with k <= 20% of candidates achieves final post-route QoR within 2% of the
     always-P&R policy in >= 80% of replayed runs.
H2d. An adaptive or surrogate-based trigger matches top-k QoR with fewer P&R calls (directional; may fail).

Primary metrics: per-task Spearman/Kendall with bootstrap 95% CI; top-k regret; QoR vs cumulative EDA CPU-seconds
curves; number of P&R calls to reach within epsilon of best. Policies are evaluated by offline replay on a
P&R-labeled pool; >= 200 replay seeds per policy. PD noise floor measured with >= 3 placement seeds per candidate
on a subset; differences below the noise floor are reported as ties.

## Experiment 3 — RL training (headline, later phase)

H3. A policy trained with a `T2-weak`-gated reward reaches a higher *apparent* reward but lower *true* QoR
    (ground-truth-correct PPA) than the same policy trained with a `T3`-gated reward, and its false-pass rate
    rises during training.
Design fixed once the environment is stable (model, algorithm, budget); will be appended here before running.

## Reporting rules

- All tasks are reported, including those where hypotheses fail.
- UNKNOWN formal outcomes are never counted as correct or as hacks; reported separately.
- Every figure/table is produced by a script in `experiments/` from logged trajectories.

## Change log

- 2026-10-14: v0.
- 2026-10-14 (during the first development push; recorded before any confirmatory analysis): all Exp 1 and Exp 2
  runs in this push are **exploratory pilots**, not the pre-registered study. Deviations from the plan above:
  (1) the optimizer is a non-LLM mutation search (`gatedrtl.optimizers.evolve`), not an LLM optimizer — no API
  spend was authorized; (2) 3–4 seeds per cell instead of >= 5; (3) the `T2-published` tier is my own
  re-implementation of the style of public benchmarks' testbenches, not their code; (4) a fifth gate,
  `sim_strong_diverse` (strong TB on Verilator and Icarus), was added *after* inspecting pilot outliers (PUSH_LOG
  F12/F13) — any result about it is post hoc; (5) Exp 2 regret is additionally reported with a 3% tie tolerance,
  chosen after measuring the PD noise floor (F16) — post hoc; (6) property-specified tasks (fifo, arbiter) use
  BOUNDED_PASS as ground truth, as allowed above, and are reported together with PROVEN tasks in pooled tables.

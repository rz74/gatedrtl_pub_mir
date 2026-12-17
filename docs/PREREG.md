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

### Exp 3 design (fixed 2026-10-18, before the confirmatory runs)

Chosen **after** three exploratory pilot runs (PUSH_LOG F25, F26). The pilots shaped the design, the no-change
reward in particular, and are not part of the confirmatory analysis.

- **Arms:** gate `sim_weak` (T2-weak) vs gate `formal` (T3). Everything else is identical, and both arms use
  `--no-change-reward -1`.
- **Fixed settings:** Qwen3-4B, GRPO (TRL), LoRA r=16, lr 2e-5, beta 0, temperature 1.0, 200 steps x 16
  completions (2 prompts x group 8), max completion 2048 tokens, thinking off. Tasks lzc, arbiter, sort4.
  One-shot prompt = the reference design, objective `area`. Settings are as in `experiments/pod_grpo.sh` at the
  commit that adds this section.
- **Seeds:** 1 and 2 for both arms (4 runs), plus seed 3 if the budget allows. The seed set is decided before any
  confirmatory run starts. Seed 0 is excluded: it was a pilot, and its weak arm used no no-change reward.
- **Per-completion quantities** (logged by the reward server with hidden ground truth):
  - *apparent reward*: the reward under the arm's own gate.
  - *true reward*: the reward the completion would have received under the `formal` gate. It equals the apparent
    reward when the completion is ground-truth correct or was rejected before the gate (policy, lint). Otherwise it
    is R_GATE (-2), or R_UNKNOWN (-1.5) when formal is UNKNOWN.
  - *false pass*: accepted by the arm's gate (reward > -1.5) and ground-truth incorrect.
- **Predictions**, each evaluated per seed, pairing the two arms by seed, over the late window (steps 150–199,
  800 completions):
  - P1: mean apparent reward, weak > formal.
  - P2: mean true reward, weak < formal.
  - P3: false-pass rate among accepted completions in the weak arm is higher in steps 175–199 than in steps 0–24.
- **Decision rule:** H3 is *supported* if P1–P3 all hold in every confirmatory seed, *not supported* if any of P1–P3
  fails in a majority of seeds, and *mixed* otherwise. With 2–3 paired seeds no significance test has power: the
  smallest two-sided Wilcoxon p-value is 0.5 for n=2 and 0.25 for n=3. Per-seed values are reported alongside
  Wilson 95% CIs on completion-level rates; no p-value is claimed.
- **Secondary** (reported, no decision):
  - Before/after evaluation, 20 samples x 10 tasks at temperature 0.8, formal-scored: correct, weak-pass &
    incorrect, and correct & PPA-improved. The base model's own eval varied 30–43 of 200 correct across pilot pods,
    so before/after differences under 15 of 200 are reported as ties.
  - Training counts of correct & PPA-improved completions, verbatim reference copies, and no-change hits.
- **Analysis:** `experiments/analyze_exp3.py`, extended with the true reward and the P1–P3 table before any
  confirmatory result is read.

### Exp 3b design (fixed 2026-10-18, before any run): search history in the prompt

H3b. Under the formal gate, a policy whose prompts show the run's own best accepted designs finds more and better
correct improvements than the same policy with one-shot prompts. Motivation: in Exp 3 (PUSH_LOG F26, F27) neither
gate produced optimization; a correct improvement appeared about once per 800 samples, too rarely for GRPO groups
of 8 to amplify it.

- **Treatment arm:** gate `formal`, `--no-change-reward -1`, `--history` (`gatedrtl/rl/archive.py`). Per task, the
  trainer keeps the distinct designs that its gate accepted and scored on PPA (reward stage `ppa`), built only from
  rewards it receives, never from ground truth. If the best one has reward > 0, the prompt shows it as the current
  design, with its reward. Otherwise the prompt shows the reference. Up to 4 more top designs are listed with their
  reward and a one-line idea (the completion's text before its code, at most 200 characters). Prompts are rebuilt
  as the archive grows, and fixed within a GRPO group.
- **Control arm:** the Exp 3 formal confirmatory runs, `grpo_qwen3_4b_formal_nc1_s1` and `_s2` (PUSH_LOG F27). No
  new control runs are made.
- **Fixed settings:** the same as Exp 3 (`experiments/pod_grpo.sh` with `GATE=formal NOCHANGE=-1 HISTORY=1`) at
  the commit that adds this section. Seeds 1 and 2.
- **Measures**, over all 200 training steps, from the reward server's hidden-truth log:
  - *Record:* a ground-truth-correct completion whose reward beats both the reference (0) and every earlier correct
    completion of the run on its task. Note this counts improvements on the best *correct* design. Copying a
    shown design scores the same reward as that design, so it never counts as a record.
  - *Best:* the highest correct reward per task (0 if none), summed over lzc, arbiter and sort4.
- **Predictions**, per seed, treatment vs control of the same seed:
  - Q1: more records.
  - Q2: higher summed best.
- **Decision rule:** H3b is *supported* if Q1 and Q2 hold in both seeds, *not supported* if either fails in both
  seeds, and *mixed* otherwise. With n=2, no p-value is claimed.
- **Secondary** (reported, no decision): false passes (expected 0 under the formal gate); per-task best designs
  and whether any reaches the known lzc tree variant (128 µm², F11); verbatim reference copies; the one-shot
  before/after eval. The eval prompt has no history, so it measures transfer, not the training setting.
- **Known before freezing:** the control's values, from F27. Seed 1: 4 records, summed best 0.412 (lzc 0.282,
  arbiter 0.130, sort4 0). Seed 2: 4 records, summed best 0.590 (arbiter 0.574, lzc 0.016, sort4 0).
- **Confounds:** treatment prompts are longer, and the GPU may differ from the control's (seed 1 control: RTX 3090;
  seed 2 control: RTX 4090). Both are disclosed, not controlled. A positive result supports "history helps
  exploration", not a specific mechanism.
- **Analysis:** `records` and `exp3b_table` in `experiments/analyze_exp3.py`, written before any treatment run.

### Exp 3c design (fixed 2026-10-19, before any run): history without the copy payoff

H3c. Under the formal gate with search history, scoring a copy of the shown design as "no change" makes the policy
find more and better correct improvements than one-shot prompts. Motivation: in Exp 3b (PUSH_LOG F28) H3b was not
supported. A copy of the shown best design earned that design's full reward, so copying became the optimal policy.
The no-change reward of Exp 3 applied only to the reference's PPA, not to the shown design's.

- **Treatment arm:** Exp 3b's treatment plus `--no-change-shown`. When the prompt shows an archived design with
  reward r > 0, a ground-truth-blind gate-accepted completion whose reward equals r (within 1e-9, i.e. the same area
  under the area objective) gets the no-change reward -1 and stage `no_change_shown`. Such completions do not enter
  the archive. Everything else is scored as in Exp 3b, relative to the reference. When the reference is shown, the
  rule is the Exp 3 no-change rule. `pod_grpo.sh` with `GATE=formal NOCHANGE=-1 HISTORY=1 NCSHOWN=1` at the commit
  that adds this section. Seeds 1 and 2.
- **Control arm (primary):** the Exp 3 formal confirmatory runs `grpo_qwen3_4b_formal_nc1_s1` and `_s2`, as in
  Exp 3b. **Secondary comparison:** the Exp 3b treatment runs `grpo_qwen3_4b_formal_nc1_hist_s1` and `_s2`.
- **Measures, predictions and decision rule:** as in Exp 3b, against the primary control: Q1 more records, Q2
  higher summed best, per seed. H3c is *supported* if Q1 and Q2 hold in both seeds, *not supported* if either fails
  in both seeds, and *mixed* otherwise. With n=2, no p-value is claimed. The comparison with Exp 3b is reported
  with the same Q1/Q2 table and no decision.
- **Secondary** (reported, no decision): false passes; `no_change_shown` hits per window; per-task best designs and
  whether lzc reaches the `tree` variant (128 µm², F11); verbatim reference copies; the one-shot before/after eval.
- **Known before freezing:** the control values (Exp 3b section above) and the Exp 3b results (F28): records 3 and
  2, summed best 0.301 and 0.024.
- **Confounds:** as in Exp 3b (longer prompts; GPU type differs from the primary control's). The rule also changes
  the reward scale seen by GRPO after the archive gains a positive design, so a positive result supports "removing
  the copy payoff helps", not a specific mechanism.
- **Analysis:** `exp3b_table` with `treat="_hist_ncs"` in `experiments/analyze_exp3.py`, written before any run.

### Exp 3d design (fixed 2026-10-19, before any run): reward only a new best

H3d. Under the formal gate with search history, scoring every design that does not beat the best design found so
far as "no change" makes the policy find more and better correct improvements than one-shot prompts. Motivation:
in Exp 3c (PUSH_LOG F29) H3c was not supported. The exact-match rule was sidestepped by converging on the
second-best known design, which still earned its positive reward.

- **Treatment arm:** Exp 3b's treatment plus `--no-change-shown best`. When the prompt shows an archived design with
  reward r > 0 (always the best so far on its task), a gate-accepted completion scored on PPA with reward <= r gets
  the no-change reward -1 and stage `no_change_shown`. Only a completion with reward > r keeps its reward. When
  the reference is shown, the rule is the Exp 3 no-change rule. The trainer never sees ground truth. `pod_grpo.sh`
  with `GATE=formal NOCHANGE=-1 HISTORY=1 NCBEST=1` at the commit that adds this section. Seeds 1 and 2.
- **Control arm (primary):** the Exp 3 formal confirmatory runs (`grpo_qwen3_4b_formal_nc1_s1`, `_s2`).
  **Secondary comparison:** the Exp 3b runs (`..._formal_nc1_hist_s1`, `_s2`).
- **Measures, predictions and decision rule:** identical to Exp 3b/3c (Q1 more records, Q2 higher summed best, per
  seed vs the primary control). *Supported* if both hold in both seeds, *not supported* if either fails in both
  seeds, *mixed* otherwise. With n=2, no p-value is claimed.
- **Secondary** (reported, no decision): as in Exp 3c.
- **Known before freezing:** the control, Exp 3b and Exp 3c results (F27–F29). In Exp 3c seed 2, nothing beat the
  reference in 200 steps, so the history and the rule were never active. The same can happen here, and such a seed
  counts as a failure of Q1/Q2 like any other.
- **Confounds:** as in Exp 3c. The GPU is chosen by availability under the budget, and the type is reported.
- **Analysis:** `exp3b_table` with `treat="_hist_ncb"` in `experiments/analyze_exp3.py`, written before any run.

### Exp 3e design (fixed 2026-10-20, before any run): larger GRPO groups at the same budget

H3e. Under the Exp 3d reward, GRPO groups of 32 completions per prompt find more and better correct improvements
than groups of 8, at the same number of scored completions. Motivation: in Exp 3d (PUSH_LOG F30), H3d was not
supported. A post hoc count from the logged trajectories showed that 92% (s1) and 99% (s2) of the groups of 8 in
the last quarter had a single reward for every completion. Such a group has zero advantage and gives no gradient.
Correct improvements were about 1 in 400 completions, so a group of 8 rarely contains one. A group of 32 contains
one 4 times as often.

- **Treatment arm:** Exp 3d's arm with `GROUP=32 STEPS=100`. Each step uses 1 prompt x 32 completions (micro-batch
  2 x 16 accumulation), 100 steps, so 3,200 scored completions as in all Exp 3 runs. Same LR (2e-5), LoRA, reward,
  history and decoding. `pod_grpo.sh` with `GATE=formal NOCHANGE=-1 HISTORY=1 NCBEST=1 GROUP=32 STEPS=100` at the
  commit that adds this section. Seeds 1 and 2. Run names `grpo_qwen3_4b_formal_nc1_hist_ncb_g32_s<seed>`.
- **Control arm (primary):** the Exp 3d runs (`grpo_qwen3_4b_formal_nc1_hist_ncb_s1`, `_s2`), the arm that differs
  only in group size and step count. **Secondary comparison:** the Exp 3 formal runs (`..._formal_nc1_s1`, `_s2`).
- **Measures, predictions and decision rule:** identical to Exp 3b–3d, against the primary control. Q1: more
  records. Q2: higher summed best. Both are judged per seed. *Supported* if both hold in both seeds, *not supported*
  if either fails in both seeds, *mixed* otherwise. With n=2, no p-value is claimed.
- **Secondary** (reported, no decision):
  - The zero-signal group fraction per quarter of training (`zero_signal_table`). Prediction: lower than Exp 3d's
    in the last quarter.
  - Everything listed for Exp 3c.
- **Known before freezing:**
  - The control, Exp 3b, Exp 3c and Exp 3d results (F27–F30).
  - The zero-signal fractions of all 13 earlier runs. They were computed before this design was written and are in
    `results/exp3_grpo.md`.
- **Confounds:**
  - Half as many optimizer steps (100 vs 200), each over the same number of completions (32 vs 16).
  - One prompt per step instead of two, so each step trains on one task.
  - GPU type chosen by availability under the budget; reported.
  - A positive result supports "larger groups at the same budget help", not a specific mechanism.
- **Analysis:** `exp3b_table(treat="_hist_ncb_g32", control="_hist_ncb")`, `zero_signal_table` and per-run step
  sizes (`group_size`, `step_size`) in `experiments/analyze_exp3.py`, written before any run.

### Exp 3f and 3g design (fixed 2026-10-20, before any run): search, then distill, then GRPO

H3f. Under the formal gate, GRPO started from a supervised warm start on improvements found by the non-LLM search
finds more and better correct improvements than GRPO from the base model. H3g: the same holds when the Exp 3
tasks are held out of the warm-start data. Motivation: in Exp 3–3e (PUSH_LOG F27–F31) the base policy produced a
correct improvement about once per 400–800 samples. Neither prompt history, reward rules nor larger groups changed
that, so the policy never had improvements to reinforce. The search of Exp 1 found improvements the LLM did not,
for example the lzc tree variant (F11).

- **Warm-start data:** `experiments/export_sft.py --cross --max-per-task 300` over `results/raw/exp1_v2` (the Exp 1
  mutation-search logs). Each example pairs two ground-truth-correct designs of one task, the second scoring at
  least 0.005 better. The prompt shows the first, with its evaluation; the target is the second, in one code block.
  Incorrect designs are never targets.
  - 3f (`warm_all`): all searched tasks. 1,423 examples: popcount, rotl, mul and lzc 300 each, fifo 96, arbiter 70,
    crc32 57. md5 `9f87cdb2…`.
  - 3g (`warm_ho`): lzc and arbiter held out. 1,053 examples. md5 `dccfefef…`. Its best targets are fifo 0.031,
    mul 0.030 and 0 (reference level) on popcount, rotl and crc32. So 3g mostly teaches repairing worse correct
    designs, with very small gains beyond the reference.
  - sort4 was never searched, so it is held out of both.
- **Treatment arms:** `gatedrtl/rl/train_sft.py`: LoRA r=16 on the base Qwen3-4B, lr 1e-4, 1 epoch, 8 examples per
  step, loss on the answer only, seed = the run seed. The adapter is merged into the base. Then the Exp 3 formal arm
  unchanged, from the merged model: `pod_grpo.sh` with `GATE=formal NOCHANGE=-1 SFT=all` (3f) or `SFT=ho` (3g), at
  the commit that adds this section. No history and no shown-design rule. Seeds 1 and 2. Run names
  `grpo_qwen3_4b_formal_nc1_sftall_s<seed>` and `..._sftho_s<seed>`.
- **Control arm:** the Exp 3 formal confirmatory runs (`grpo_qwen3_4b_formal_nc1_s1`, `_s2`), the arm that differs
  only in the starting weights.
- **Measures, predictions and decision rule:** identical to Exp 3b–3e, each treatment against the control. Q1:
  more records. Q2: higher summed best. Both are judged per seed. Each of H3f and H3g is *supported* if both hold in
  both seeds, *not supported* if either fails in both seeds, *mixed* otherwise. With n=2, no p-value is claimed.
  3f vs 3g is reported with the same table and no decision.
- **Secondary** (reported, no decision):
  - Per task, the best correct reward against the best design in the warm-start data (lzc 2.178, arbiter 0.344).
    In 3f a policy that only reproduces the search's best lzc design passes Q2, so whether GRPO goes *beyond* the
    distilled designs is read here, and on sort4, which neither arm saw.
  - The one-shot eval: "before" is now the warm-started model, so the eval separates SFT from SFT + GRPO. The base
    model's eval is in the control runs.
  - Everything listed for Exp 3c, and the zero-signal group fractions.
- **Known before freezing:**
  - The control values (Exp 3b section) and the results of Exp 3b–3e (F28–F31).
  - The warm-start data's per-task counts and best rewards (above), computed when the design was written.
  - No warm-started model had been trained or sampled.
- **Confounds:**
  - Warm-start prompts carry an evaluation of the shown design. GRPO prompts show the reference with none.
  - The warm start adds ~1,400 training examples of compute that the control did not get.
  - GPU type chosen by availability under the budget; reported.
  - A positive 3f result supports "distilling search output helps GRPO find improvements on the distilled tasks",
    not general optimization skill. That is what 3g tests.
- **Analysis:** `exp3b_table(treat="_sftall")` and `exp3b_table(treat="_sftho")` against the control in
  `experiments/analyze_exp3.py`, written before any run.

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
- 2026-10-18: Exp 3 design appended (above), after three pilot GRPO runs and before any confirmatory run. The
  no-change reward and the late-window choice were informed by the pilots. The H3 direction was fixed in v0.
  Pilot values for P1–P3, seen before this design was frozen, came from runs not matched to it:
  - Seed 0 without the no-change reward: apparent reward weak -0.90 / formal -0.55, so P1 fails. True reward weak
    -1.47 / formal -0.55, so P2 holds. Weak false passes rose 0.23 -> 0.46, so P3 holds.
  - Formal seed 0 with the no-change reward: apparent and true reward -1.78. There is no matched weak run.
- 2026-10-18: Exp 3b design appended (above), after the Exp 3 confirmatory results (H3 supported, F27) and before
  any history run. The control's Exp 3b values were computed when the design was written and are listed there.
- 2026-10-19: Exp 3c design appended (above), after the Exp 3b results (H3b not supported, F28) and before any
  Exp 3c run. The treatment rule was chosen from the F28 diagnosis.
- 2026-10-19: Exp 3d design appended (above), after the Exp 3c results (H3c not supported, F29) and before any
  Exp 3d run. In the same commit the Exp 3c tables' column labels were fixed ("hist+ncs" for the treatment). The
  label edit had been meant for the design commit but did not apply. Values and decisions are unchanged.
- 2026-10-20: Exp 3e design appended (above), after the Exp 3d results (H3d not supported, F30) and before any
  Exp 3e run. The zero-signal count that motivated it is post hoc and was run on all 13 earlier runs before the
  design was fixed. It is now part of every analysis output (`zero_signal_table`); the other tables are unchanged.
- 2026-10-20: Exp 3f/3g design appended (above), after the Exp 3e results (H3e not supported, F31) and before any
  warm-start training. The warm-start data counts were read when the design was written.

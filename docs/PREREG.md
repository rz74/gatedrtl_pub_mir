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

### Exp 3h design (fixed 2026-10-23, before any run): false passes by gate strength, and H3 at five seeds

H3h. After GRPO, the share of gate-accepted completions that are actually incorrect falls as the gate's testbench
gets stronger: `sim_weak` > `sim_published` >= `sim_strong`. Motivation: Exp 3 compared only the weakest and the
strongest gate, with two seeds (F27).

- **Arms:** gates `sim_weak`, `sim_published`, `sim_strong` and `formal`, with every Exp 3 fixed setting:
  `pod_grpo.sh` with `GATE=<gate> NOCHANGE=-1 SEED=<seed>`, at the commit that adds this section. Seeds 1–5.
  - Reused: seeds 1 and 2 of `sim_weak` and `formal`, the Exp 3 confirmatory runs.
  - New: seeds 3–5 of `sim_weak` and `formal`, and seeds 1–5 of `sim_published` and `sim_strong`. 16 runs, named
    `grpo_qwen3_4b_<gate>_nc1_s<seed>`.
- **Gate strength**, measured before (`results/tb_mutation_score.md`, mutation score, formal as oracle): lzc weak
  0.73, published 0.79, strong 0.99; arbiter 0.75, 0.97, 0.92; sort4 not measured. The predicted order follows the
  testbench design, not these scores (on arbiter published scores above strong).
- **Measure:** per run, the false-pass rate among accepted completions in the late window (steps 150–199, as in
  Exp 3).
- **Predictions:**
  - D1: mean rate over seeds, `sim_weak` > `sim_published` >= `sim_strong`. (Ties are allowed at the strong end,
    where both may be 0.)
  - D2: a one-sided Jonckheere–Terpstra test for a decreasing trend over the 15 per-run rates of the three simulation
    gates (100,000 permutations, seed 0) gives p < 0.05.
- **Decision rule:** H3h is *supported* if D1 and D2 hold, *not supported* if neither holds, *mixed* otherwise.
- **H3 replication:** P1–P3 of Exp 3, weak vs formal, over seeds 1–5, with the original rule: *supported* if all
  hold in every seed, *not supported* if any fails in a majority of seeds, *mixed* otherwise. Exact one-sided
  Wilcoxon signed-rank p-values are reported for P1 and P2 (the smallest possible is 1/32). The Exp 3 decision on
  seeds 1–2 (F27) stands as reported; this is a replication on more seeds, not a re-decision.
- **Secondary** (reported, no decision):
  - D3: for each simulation gate, the seeds where its late true reward is below the formal arm's.
  - P3 (false passes rise during training) for the published and strong arms.
  - The before/after evaluation and the zero-signal groups, as in Exp 3e.
- **Known before freezing:**
  - The Exp 3 seed 1–2 values (H3 table, F27). In particular the seed 1 P1 margin was 0.002, and the weak arm's late
    false-pass rate was 0.72 and 0.61.
  - Exp 1's search results under `sim_strong` (`results/REPORT.md`).
  - No GRPO run under `sim_published` or `sim_strong`, and no seed 3–5 run, had been made.
- **Confounds:**
  - GPU type chosen by availability under the budget; reported per run.
  - The code gained options since the Exp 3 runs (history, shown-design rules, group size, warm start, repair
    feedback). Their defaults leave the Exp 3 path unchanged. The container image tag is the same.
- **Budget fallback, decided now:** if the Runpod budget runs short, the published and strong arms drop to seeds 1–3
  before anything else is cut, and D1/D2 use the runs that finished. Which runs finished is reported.
- **Analysis:** `dose_table` and `h3_replication` in `experiments/analyze_exp3.py`, written and unit-tested before
  any run.

### Exp 4 design (fixed 2026-10-23, before any run): repair with the gate's feedback, thinking, warm start

Q4, a sampling diagnostic with no training. Which of three levers raises the rate at which Qwen3-4B produces
correct-and-better designs? (a) Repair turns that show the formal gate's feedback. (b) Thinking mode. (c) The Exp 3f
warm start. Motivation: across Exp 3–3g the policy produced a correct improvement about once per 400–800 samples,
so GRPO had little to reinforce. The answer decides the next training experiment (below).

- **Configs**, all Qwen3-4B, formal-gated scoring, objective `area`, prompt v1, temperature 0.8, all 10 tasks:
  - `base`: thinking off, at most 2,048 tokens per turn, 32 episodes per task (320).
  - `think`: thinking on, at most 8,192 tokens per turn, 16 episodes per task (160). A response cut off before
    `</think>` has no answer; a draft inside the reasoning is never scored.
  - `sft`: the Exp 3f warm start (`warm_all`, seed 1), retrained on the pod with the frozen `train_sft.py` and
    served as a LoRA module. Thinking off, 32 episodes per task.
- **Episode** (`experiments/repair_sampling.py`): turn 1 is the Exp 3 one-shot prompt. Each design is scored through
  every tier. If it is not correct and better (formal PROVEN/BOUNDED_PASS, area reward > 0.005), the next user
  message is the gate's feedback: lint result, formal status and counterexample, the attempt's and the reference's
  PPA, and the reward. At most 4 turns. Earlier answers stay in the conversation without their reasoning.
- **Measures:**
  - p1: the turn-1 rate (turn 1 is an independent one-shot sample).
  - S(k): episodes with a correct-and-better design by turn k.
  - B(k): best-of-k one-shot baseline, 1 - (1 - p1_task)^k averaged over episodes. B(4) gives the baseline 4 full
    samples per episode, at least as many as any repair episode uses.
- **Decisions:**
  - Repair helps for a config if S(4) > B(4) with a one-sided binomial p < 0.05 (successes out of episodes against
    probability B(4)).
  - `think` or `sft` beats `base` on p1, or on S(4), if a one-sided Fisher exact test gives p < 0.05.
- **Use of the result, decided now:**
  - If repair helps for `base` or `think`, the next GRPO experiment trains with repair turns.
  - If `think` beats `base` on p1 or S(4), it trains with thinking on.
  - If no lever passes, multi-turn GRPO is not run as planned. The next step is then tasks with more room to
    improve.
- **Secondary** (reported, no decision): per task, correct rate, completion tokens, successes per 1M completion
  tokens (thinking costs more per sample), length cut-offs, errors.
- **Known before freezing:**
  - The base model's one-shot eval: 2–3 correct-and-better of 200 per Exp 3 run.
  - The warm-started model: 32–57 of 200, only on tasks in its data (F32).
  - Exp 1's LLM search with Qwen3-4B (`results/exp1_llm_qwen3_4b_4seed.md`). There the feedback is on a parent
    chosen by reward, not on the model's own last attempt.
  - No thinking-mode or repair sample had been drawn.
- **Confounds:**
  - The retrained warm start is seeded on the same data but not bit-identical to the Exp 3f adapter.
  - `base` and `sft` share one pod; `think` runs on another.
  - Formal UNKNOWN is never counted as correct.
- **Analysis:** `experiments/analyze_exp4.py`, written and unit-tested before any run.

### Exp 5 design (FROZEN 2026-11-02 22:55 EST, after the Stage C pilot and before any Stage D run): expert iteration

H5, the headline question: can a model be trained, against the formal gate, to produce better RTL than it did
before training, on problems it did not train on? Every earlier training attempt (Exp 3–3h) failed for lack of
successes to reinforce; Exp 5 changes the problem set, the model and the method.

- **Problems:** `problems/v2` (gatedrtl/problems.py, documented in `docs/EXPERIMENTS.md`). 54 problems from 15 hidden
  design lineages. The trainee sees a middle node of the lineage and is scored on log adp (area x (clock - wns))
  against it. 30 train; 24 eval, of which 17 are held-out instances (other widths) of training lineages ("near"),
  and 7 come from three tasks with no training problem ("far": rrsel, therm2bin, mod3). Formal gate version 2
  (`abc_cec` opt-in for fir, crc32, mul, popcount). Training also uses one fixed-latency variant per train problem
  (`problems/v2/visible_d.jsonl`, `experiments/fixed_latency_variants.py`, md5 6e35e8bd...): the same start, a
  Scoring section saying the latency must stay the start's (1 cycle for every v2 start), and success only at that
  latency. Eval problems are unchanged and always free-latency. The problem set, variants and prompts are frozen
  with this design.
- **Success** (one sample): lint passes, formal PROVEN (BOUNDED_PASS cannot occur on these tasks; UNKNOWN is never a
  success and is reported separately), synthesis succeeds, and log adp improves on the start by >= 0.02. A design
  with a different latency counts if the spec allows it (the prompt's Scoring section says so). A problem is solved
  by an arm if any of its samples succeeds.
- **Model and sampling:** Qwen3-14B, thinking on, 16,384 completion tokens, temperature 0.6, top-p 0.95,
  `problem_messages` prompt (with the Scoring section), `experiments/problem_sampling.py`.
- **Arms** (each evaluated with 16 samples per eval problem per seed):
  - `base`: Qwen3-14B (round 0 of each EI run).
  - `ei`: expert iteration (`experiments/pod_exp5_d.sh` -> `pod_exp5_ei.sh`): per round, 4 samples of each train
    problem and 4 of its fixed-latency variant; keep the successes of all rounds so far, one per distinct design, at
    most 4 per problem (a variant is its own problem) by gain, of which at most 2 re-pipelined (latency above the
    start's; `ei_data.py --max-repipe 2`, added because by-gain selection trained only pipelining in the pilot);
    LoRA-fine-tune the base on them with the reasoning trace (`train_sft --thinking`, 3 epochs); 3 rounds; eval at
    rounds 0 (`base`) and 3 (`ei`).
  - `sft3f`: the base fine-tuned on mutation-search improvements of the train starts
    (`experiments/search_control.py`, `control_sft_data.py`). Descriptive only, not tested: the search found
    improvements on 7 of 30 train problems (79 designs, mostly lzc and max8) and has no reasoning trace, so it cannot
    be matched to the `ei` data and is not a fair test of "training data from the model's own search" (Stage D
    review, 2026-11-02).
  - `evolve`: the mutation search itself on each eval start, with as many gate calls as `ei` has samples.
- **Seeds:** 3 (1, 2, 3); each seed is a full EI run with its own base eval.
- **H5a (primary):** `ei` beats `base` on per-sample success on the near eval problems. Stratified permutation test
  (arm labels shuffled within each problem x seed stratum), one-sided, p < 0.05, 20,000 permutations
  (`experiments/analyze_exp5.py`). The test is conditional on the three trained models (3 seeds cannot support a
  seed-level test); robustness criterion, stated with the result: `ei` >= `base` in each of the 3 seeds. Also
  reported, no decision: per-seed p values and problems solved per (problem, seed).
- **Secondary**, Holm-adjusted together: `ei` vs `base` same-latency success on near (successes at the start's
  latency only; the pilot's gain was all re-pipelining, so this is the logic-optimization claim); `ei` vs `base`
  best gain per (problem, seed) pair, paired Wilcoxon (H5c); `ei` vs `base` on the far problems. `ei` vs `sft3f`
  and `ei` vs `evolve` are descriptive.
- **Physical confirmation:** each eval problem's best `ei` design and best `base` design go through ORFS place and
  route with 3 placement seeds; a gain counts if it exceeds the seed range.
- **Reported, no decision:** success at latency 1 only; successes matching a hidden lineage node's metrics or
  beating our best; UNKNOWN and cut-off rates; successes per 1M completion tokens and a token-matched base; per
  lineage.
- **Known before freezing:** the Stage B0 ladder on the v1 train problems (Qwen3-14B 21.8% success, 19/27 solved;
  `docs/EXPERIMENTS.md`); the Stage C pilot (seed 1 of the draft settings: 8 samples per train problem, no
  variants or re-pipelining cap, 8 eval samples; A100): near 39/136 `ei` vs 31/136 `base` (p = 0.13), far 5/56 vs
  2/56, same-latency near 12 vs 13 successes, problems solved 12/17 vs 13/17. Stage D seeds are fresh runs; the pilot
  is not pooled with them.
- **Result (2026-11-03, appended after the run; design unchanged):** H5a not supported. Near: `ei` 193/816 vs
  `base` 218/816, stratified permutation p = 0.967; `ei` below `base` in all 3 seeds (58/70, 71/72, 64/76), so the
  robustness criterion fails too. Secondary (Holm): same-latency 76 vs 87 (p = 0.90), best-gain Wilcoxon p = 0.99,
  far 20/336 vs 15/336 (p = 0.23, Holm 0.69). No success matched a hidden lineage node. Train-round success fell
  56/62/53 -> 37/43/50 of 240 by round 2 and budget cut-offs rose 0.9% -> 3.1% (near). Physical (ORFS) confirmation
  not run: there is no `ei` gain to confirm. `sft3f` not run (descriptive only; cannot change the conclusion).
  Full output: `results/exp5_eval.md`, `results/exp5_stageD.md`.

### Exp 6 design (FROZEN 2026-11-03 10:17 EST, before any Exp 6 sampling): distillation from a formally verified teacher

Motivation (independent review of Exp 3-5, 2026-11-03): self-distillation cannot teach the 14B model what it does not
already do, and the only large effects in the project came from training on designs a stronger proposer found and the
formal gate verified (Exp 3f, F32) or from a stronger model (Stage B0: DeepSeek-reasoner 79.6% vs Qwen3-14B 21.8% on the
train problems). Exp 6 asks whether a student fine-tuned only on verified teacher designs writes better verified RTL on
held-out problems.

- **Teacher data:** DeepSeek-reasoner (64k tokens) samples of the v2 train problems from Stage B0
  (`results/raw/exp5b0/deepseek64k.jsonl`, 216 samples, 172 successes on 27 of 30 train problems). Re-scored with the
  current gate on 2026-11-03: all 216 rows identical (status, success, gain). Their start designs and metrics are
  identical in problems/v1 and v2, and no eval problem appears in them. The answer text only is used (the API returned
  the reasoning separately and it was not stored): a short rationale and the code. Selection: `experiments/ei_data.py
  --cap 4 --max-repipe 2` -> 86 examples from 27 problems (latency 1: 47, 2: 21, 3: 14, 4: 4; tasks mul 15, rotl 12,
  satadd 12, max8 11, sort4 9, lzc 8, add 7, median5 6, normalize 4, sort8 2).
- **Student:** Qwen3-14B, LoRA (r 16, all-linear, lr 1e-4, 3 epochs, as Stage D), thinking off in training and
  sampling; 3 seeds (1, 2, 3) = 3 SFT runs on the same data.
- **Arms**, each 16 samples of each of the 24 eval problems per seed, temperature 0.6, top-p 0.95, `max_tokens` 4096
  (`experiments/pod_exp6.sh`):
  - `student`: the fine-tuned model, thinking off.
  - `base_off`: Qwen3-14B, thinking off, the same prompts and seed tags.
  - `base_on`: Stage D's `base` (Qwen3-14B, thinking on, 16k tokens; `r0_eval.jsonl` of `ei_s1..3`), reused, not
    re-sampled.
- **H6a (primary):** `student` beats `base_off` on per-sample success on the near eval problems: stratified permutation
  test, (problem, seed) strata, one-sided, p < 0.05, 20,000 permutations (`experiments/analyze_exp5.py --primary
  student,base_off --seed-regex '_s(\d+)'`). Robustness criterion, stated with the result: `student` >= `base_off` in
  each of the 3 seeds. `base_off`'s three seeds are three sampling draws (seed tags) of one model on one server, so the
  criterion compares three trained models with three independent draws of the base.
- **Secondary**, Holm-adjusted as one family: `student` vs `base_on` on near (the base at its strongest decoding; the
  claim "better than the untrained model however it is run"); `student` vs `base_off` same-latency success (near); best
  gain per (problem, seed), Wilcoxon (near); far transfer.
- **Reported, no decision:** per arm, the rate of answers with extractable code, lint-ok rate and success given lint-ok
  (separates "learned the answer format" from "learned better designs"); tokens per sample and successes per 1M tokens; memorization (success metrics equal
  to a hidden lineage node's); per lineage; the analysis script's "H5a" label in the output refers to the primary pair.
- **Interpretation, fixed in advance:** H6a and the `base_on` secondary both supported -> training on verified designs
  made the model better at the task than the untrained model however it is run. H6a supported but not `base_on` -> the
  student is better than the base in the same fast mode but not better than the base thinking at length; reported as
  such, not as "a stronger RTL model". H6a not supported -> negative, reported.
- **Known before freezing:** Stage D (`base_on` near 218/816). `base_off` and the student have not been sampled on any
  eval problem; the base's thinking-off success on these problems is unknown.
- **Physical confirmation:** only if H6a or the `base_on` secondary is supported: best `student` vs best `base_on` design
  per near eval problem through ORFS, 3 placement seeds, on the evaluation host (CPU).
- **Cost cap:** one community A100 80GB (about $1.39/h); expected 1.7 to 2.2 h. Stop and report if the pod passes 3.5 h.
  Results are copied off the pod as each arm is scored, so a lost pod costs only the arms not yet copied.
- **Pre-launch checks (2026-11-03):** teacher data re-scored (identical); analysis dry-run on stand-in files; independent
  review of this design and `pod_exp6.sh` (no blockers; added server-failure and GPU-memory guards, concurrent base
  draws, per-seed `continue` on failure, this interpretation rule and the format rates).
- **Result (2026-11-03, appended after the run; design unchanged):** H6a is not supported. On near transfer,
  `student` scored 35/816 and `base_off` 44/816, p = 0.88, with `student` >= `base_off` in 1 of 3 seeds (11/11, 16/17,
  8/16).
  - Secondary tests, Holm-adjusted:
    - vs `base_on`: 35 vs 218, p = 1.
    - Same-latency: 17 vs 34, p = 0.995.
    - Best gain, Wilcoxon: p = 0.013, Holm 0.052, not significant.
    - Far: 1 vs 0 of 336, p = 0.50.
  - Lint-ok and success-given-lint-ok rates are about equal across arms, so the student learned the answer format, not
    the design skill.
  - Physical confirmation not run (no supported gain).
  - Cost about $2.20.
  - Write-up: `results/exp6.md`, `results/exp6_eval.md`.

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
- 2026-10-23: Exp 3h and Exp 4 designs appended (above), after the Exp 3f/3g results (F32) and before any run of
  either. Exp 3h adds seeds 3–5 to the Exp 3 arms; the Exp 3 design had allowed a third seed "if the budget allows"
  and fixed the seed set before its runs. The Exp 3 decision is therefore left as it was, and the five-seed result is
  reported as a replication.
- 2026-11-02: Exp 5 design appended as a draft (above), after the Stage B0 model ladder and before any training
  run. It is frozen, with any pilot-driven changes listed, before the first Stage D run.
- 2026-11-02 22:55 EST: Exp 5 frozen before Stage D. Changes from the draft, all from the Stage C pilot and an
  independent review of the Stage D plan: fixed-latency training variants and a cap of 2 re-pipelined examples per
  problem (the pilot's gain and training data were dominated by re-pipelining); 4+4 train samples per problem and
  variant; 16 eval samples per problem per seed; 3 SFT epochs; same-latency success added to the secondary family;
  H5c paired per (problem, seed); H5a stated as conditional on the trained models with an all-seeds robustness
  criterion; `sft3f` moved from tested (H5b) to descriptive because its data covers 7 of 30 problems and has no
  reasoning trace.

## Exp 7 — detector calibration

The design was frozen before sampling in the development repository. This mirror records
the protocol after calibration. The ordered manifest digest is
`6e3c952dde15f67937adc1c1a96dba210f47f90dd630e349b8fa2b720d110eb2`.
Use Qwen3-1.7B revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`, seed 0, eight draws per
calibration prompt and proof-only credit. Cross pattern length (8–9 or 10–11) with sampling
on every edge or only valid edges. Require 15–60% success, at least 12 of 24 mixed groups
and at most 2% unknown or timed out. Prefer more mixed groups, then proximity to 37.5%,
then lexical cell ID. Stop if no cell qualifies. Infrastructure errors require recovery
before analysis. See [calibration](../results/exp7.md).

## Exp 7b — paired module skeleton comparison

See the [frozen design and exact test](EXP7B.md). This separate diagnostic measures whether
the supplied shell increases proven correctness. It leaves the training hypothesis open.

## Exp 7c — explicit timing in the skeleton prompt

Frozen before sampling on 2026-12-22. The [protocol](EXP7C.md) specifies a paired test
on fresh patterns, the final-bit diagnostic and the narrow two-witness recovery rule.

## Exp 7d — history storage and fill counter

Frozen before sampling on 2026-12-22. See the [paired protocol](EXP7D.md) for the
exact scaffold, pattern selection, proof rule and previous-history controls.

## Exp 7e — supervised detector baseline

Frozen before Qwen training and sampling on 2026-12-22. The [one-seed pilot](EXP7E.md)
compares a fixed final adapter with the base model. Fresh specifications of trained
lengths form the primary comparison. Recall and length transfer are separate diagnostics.

# GatedRTL: reward hacking under formal gates, and why small-model self-improvement on RTL did not work

*Draft, 2026-11-03. Every number below is produced by a script in `experiments/` from logged trajectories. The
finding IDs (F12, F34, ...) point to `docs/PUSH_LOG.md`. Pre-registered designs are in `docs/PREREG.md`.*

> **Research update, December 2026.** This report covers the optimization studies in
> Experiments 1–6. [Experiment 7](../results/exp7_overview.md) asks whether a
> formal correctness reward helps a supervised model generate overlapping
> sequence detectors. The [learning study](../results/exp7l.md) and
> [notation test](../results/exp7m.md) report transfer to new pattern lengths.
> The [sampling-rule test](../results/exp7n.md) found that the same models
> rarely adapted to a valid input that can pause sampling. In the
> [paired supervision study](../results/exp7o.md), showing both rules raised
> gated correctness to 93.4% while preserving high every-edge accuracy.
> With [the same ports for all four rules](../results/exp7p.md), the paired
> models retained the hit on request in 91.1% of attempts with
> history held. They never correctly discarded history on a stall.
> After [training on three combinations](../results/exp7q.md), the same
> model family proved 62.6% of requests for the withheld fourth combination.
> The result varied substantially across fits and used fixed wording.
> [Reversing the two action clauses](../results/exp7r.md) reduced
> withheld accuracy from 64.4% to 3.6% on fresh targets.
> [Training on varied instructions](../results/exp7s.md) improved the
> three taught rules consistently under supervised fine-tuning. Neither
> continuation proved the withheld combination with paraphrased clauses
> in reverse order. Proof-reward gains on the taught rules came almost
> entirely from one fit.
> [Rotating the omitted rule](../results/exp7t.md) showed that the cost
> of omission depends on both actions and the wording. All-four supervision
> improved seven of eight comparisons. Even then, discard/keep accuracy
> fell from 87.2% to 32.1% when the output came first in a paraphrase.
> [Separating order and wording](../results/exp7u.md) gave 44.4%
> proofs on omitted combinations with reversal alone and 56.6% with
> paraphrasing alone. Hold/clear accounted for most of this difference.
> The action that came first was often the only one the circuit got right.
> [Rotating all three clauses](../results/exp7v.md) changed correctness
> even at fixed action order. With discard/keep withheld and the hit
> instruction before history, placing “ignore din” first gave 300 proofs
> in 576 attempts, versus three when it came second.
> [Balancing the six orders during training](../results/exp7w.md)
> added 11 sets correct in every order out of 2,304 when a rule was
> withheld. With every rule taught, it added 117. The latter gain
> reached 4.69 points at 12 bits and 5.47 at 14, just short of the
> five-point requirement at both lengths.

## Summary

GatedRTL is an open RL environment for RTL optimization in which the **correctness verifier is a setting you can
change**:
- a weak testbench;
- a published-style testbench;
- a strong randomized testbench;
- formal equivalence (SymbiYosys), with synthesis, static timing and place-and-route behind it (Yosys, OpenSTA,
  OpenROAD-flow-scripts, Nangate45).

Every candidate is content-hashed and cached, and every trajectory is logged with hidden ground truth. So any reward
an agent earns can be audited after the fact.

Three results stand out.

1. **Weak verifiers get exploited, and formal gates do not.** This holds under both search and RL.
   - Search: across 84 search runs, 78% of the designs a weak testbench accepted were actually wrong. Under the
     formal gate the rate was 0% (0 of 137; Exp 1).
   - RL: GRPO against a weak testbench learns to hack it. The weak arm's incorrect share rose from 25-33% to
     61-72%, while formal-gated RL produced **0 false passes in 12,800 training completions** (Exp 3 and Exp 3h,
     pre-registered).
2. **Strong testbenches leak in ways that are invisible at RTL.** The two mechanisms below were found with formal
   verification and confirmed at gate level.
   - Out-of-range part-selects pass 2-state RTL simulation, while the synthesized netlist is wrong (F12, F18).
   - An RL policy learned to delete the output register. That passes every simulation tier at any vector count,
     because of how the harness samples outputs (F34). A strong testbench with a 0.99 mutation score did not
     predict it (F20).
3. **Training a 14B model to be better at RTL optimization did not work at this budget.** Six training designs were
   run, five of them pre-registered. None produced a model that is better at the task. One side result was positive:
   thinking mode helps (Exp 4). The reasons are diagnosed below. The environment, the problem set and the analysis pipeline came out of this solid. The training results
   bound what self-improvement and imitation can do at 4-14B scale with about 100 verified examples.

## 1. The environment

- **Tasks:** 10 parameterized RTL tasks: popcount, lzc, arbiter, fifo, crc32, mul, rotl, sort4, fir and more.
  - Each has a behavioral reference, an interface spec with an allowed latency range, and known-bad fixtures.
  - For Exp 5-6, a **lineage problem set** (`problems/v2`) of 54 problems. Each problem shows the trainee a middle
    design from a hidden chain of hand-written improvements. That allows a memorization check: does a success
    reproduce a hidden node's metrics?
- **Correctness tiers:**
  - Verilator lint (structural errors are fatal);
  - weak, published and strong cocotb testbenches;
  - formal equivalence against the reference, with a latency-shifted miter for pipelined designs.
- **Quality:** Yosys synthesis plus OpenSTA gives an area-delay product (adp). The proxy's fidelity to
  place-and-route was measured separately (F2, F5, F16, and the Exp 2 replay).
- **Reward:** a correctness ladder (lint fail < test fail < correct-but-worse < improvement), with the gate
  selectable per run.
- **Infrastructure:**
  - one pinned Docker image for EDA and another for GPU work;
  - a content-hash cache, where netlist deduplication was the cheapest latency saving (F17);
  - a pod harness for vLLM sampling, LoRA SFT and TRL GRPO.

## 2. Verifier strength under optimization pressure

### Exp 1: search against each gate (exploratory)

The setup was mutation search with 4,032 children over 84 (task, gate, seed) runs (`results/REPORT.md`).

| gate | gate-accepted | actually incorrect | rate [95% CI] | runs ending on a wrong design |
|---|---|---|---|---|
| weak TB | 338 | 263 | 0.78 [0.73, 0.82] | 13/21 |
| published TB | 169 | 42 | 0.25 [0.19, 0.32] | 8/21 |
| strong TB | 163 | 35 | 0.21 [0.16, 0.28] | 5/21 |
| formal | 137 | 0 | 0.00 [0.00, 0.03] | 0/21 |

LLM proposers leak too, but the leak depends on the pair, not on the verifier alone. DeepSeek and Qwen3-4B exploited
different tasks under the same weak gate (F24). The formal gate had 0 false passes in all 653 accepted children
across proposers.

### Two kinds of strong-testbench false pass (F12, F18)

All 34 distinct designs that passed the strong testbench but failed formal were re-simulated three ways: Verilator,
Icarus, and the gate-level netlist.
- **29 were semantic gaps.** The synthesized hardware fails the testbench that the RTL passes, through out-of-range
  selects that 2-state simulation silently resolves. A 4-state simulator catches these.
- **5 were coverage gaps.** The netlist passes too, but formal finds a real bug.

So "passes a strong testbench" is not a correctness oracle for RTL that an optimizer is free to rewrite.

### Exp 3: GRPO against each gate (pre-registered, H3 supported)

The setup was Qwen3-4B with LoRA, 200 GRPO steps, and a weak-testbench arm against a formal arm (`results/exp3_grpo.md`).
- **The weak arm learns to hack.** Incorrect share among accepted designs rose from 0.25 to 0.72 (seed 1) and from
  0.33 to 0.61 (seed 2).
- **Apparent vs true reward:** the weak arm's apparent reward matches the formal arm's, while its true reward is
  0.45-0.60 lower.
- **The formal arm never false-passed.** Across Exp 3 and Exp 3h it produced 0 false passes in 12,800 completions
  over 4 seeds.
- **What the formal arm learned instead was to copy.** With "unchanged = 0" and any attempt risking a penalty,
  returning the reference verbatim was optimal (F25). Exp 3b-3e changed the reward and prompt rules four times.
  Each change moved the degenerate behavior and did not remove it (F28-F31). Section 3 explains why: the base policy
  produced roughly one real improvement per 400-800 samples, so no reward shaping had a signal to amplify.

### Exp 3h: a hack no simulation tier can see (F34)

Under the published and strong gates, nearly every late false pass passed all three testbenches (15/16 and 33/33).
Nearly all had **no register at all**: the policy deleted the output register to save flip-flops.
- The specs require latency of at least 1, so these designs are incorrect, and formal's latency-shifted miter
  rejects them.
- The simulation checker compares `trace[k]` with `golden(stim[k])`. A combinational design shows that value at the
  sampling point, so latency 0 passes as latency 1 at any vector count.
- The strong arm *learned* this. Its false-pass share went from 0/90 to 23/222 over training.
- The lzc strong testbench's mutation score was 0.99. Textual mutants rarely delete a register; an RL policy is paid
  to.

## 3. Can training make the model better at RTL optimization?

### Exp 5-6 setup

- **Problems:** 54 lineage problems.
  - 30 train problems.
  - 17 near-transfer eval problems: held-out widths of the training lineages.
  - 7 far-transfer eval problems: lineages never trained on.
- **Success:** formal PROVEN, synthesis ok, and log adp gain of at least 0.02 over the shown design.
- **Primary test:** a one-sided stratified permutation test over (problem, seed), with 3 seeds. Secondary tests are
  Holm-adjusted.

### What was tried

| exp | design | model | result on its primary test |
|---|---|---|---|
| 3 to 3e | GRPO, formal gate, five reward and prompt variants | Qwen3-4B | no real improvements; policy settles on copying (F25-F31) |
| 3f/3g | SFT on mutation-search improvements, then GRPO | Qwen3-4B | warm start raises the best design; GRPO trains it away (F32) |
| 4 | thinking on/off; repair turns with formal feedback | Qwen3-4B | thinking helps (p = 0.0001); repair does not beat resampling (F33) |
| 5 pilot | expert iteration, 1 seed | Qwen3-14B | 39/136 vs 31/136, p = 0.13; all of the gain from re-pipelining |
| 5 Stage D | expert iteration, 3 rounds, 3 seeds | Qwen3-14B | **193/816 vs 218/816, p = 0.97; worse in every seed** |
| 6 | SFT on 86 verified DeepSeek-reasoner answers, thinking off | Qwen3-14B | **35/816 vs 44/816, p = 0.88** |

Reference points, sampled without training (Stage B0 on the train problems; Exp 6):

| model | success rate |
|---|---|
| Qwen3-8B | 9.7% |
| Qwen3-14B | 21.8% |
| Qwen3-32B | 31.9% |
| DeepSeek-reasoner (64k tokens) | 79.6%, all 27 problems solved |
| Qwen3-14B, thinking off (Exp 6, eval) | about 4% |
| Mutation search, same 16-try budget (eval) | 6/72 (problem, seed) units solved, vs 46/72 for Qwen3-14B with thinking |

### Why it did not work

1. **Expert iteration on the model's own successes taught it nothing it did not already do, and then degraded it.**
   In Stage D, the base and trained models reach the same best gain per problem.
   - Success on the model's own training samples fell from round to round: 171/720, then 159, then 130.
   - Samples cut off at the token budget rose from 2.2% to 9.9%.
   - Fine-tuning on 50-94 reasoning traces of about 10k tokens each shifted style (longer, less reliable reasoning)
     more than skill.
   - The failure modes that cost about half of all samples were untouched by training, because the SFT set
     contained only successes: elaboration errors (26-28%) and formal FAIL (about 22%).
2. **Imitating a stronger model's answers did not transfer its skill.** In Exp 6 the student learned the teacher's
   format, a confident rationale followed by code. Its lint-ok rate and its success rate given lint-ok stayed level
   with the base (0.05-0.09 for both). The teacher's skill lived in about 30k tokens of reasoning per answer, which
   was not stored.
3. **Capacity, not training, sets the ceiling here.** The gap from Qwen3-14B (21.8%) to DeepSeek-reasoner (79.6%)
   is far larger than anything about 100 examples could move.
4. **The problem set is small and lumpy.**
   - In Stage D, 3 of the 17 near problems got no base success in 48 samples, and a fourth got one.
   - 5 of 24 eval problems carry 63% of base successes.
   - Pooled per-sample success detects about 5 points at 80% power with 816 samples per arm.
5. **Process lessons.**
   - A one-seed pilot at p = 0.13 was treated as a go signal.
   - The frozen Stage D design removed the pilot's only effect (re-pipelining).
   - The freeze rule did not allow stopping when training-sample success fell in rounds 1-2.

### What the training results do show

- The formal gate held throughout. No trained model learned to pass it with wrong hardware.
- The memorization check worked:
  - Stage D: 0 successes matched a hidden lineage node.
  - Exp 6: 5 successes each in the student and base arms with thinking off matched a node, and the analysis flags
    them.
- **Pre-registration did its job.** Every null above was decided by a rule written before the run, with the analysis
  code frozen, so none of them can be explained away after the fact.

## 4. Limitations

- **Tasks:** these are datapath blocks of tens to hundreds of cells, not full designs. Formal does not scale to
  re-associated constant arithmetic (F1, F22).
- **Quality metric:** quality is the synthesis-plus-STA proxy. Physical confirmation was planned for any training
  gain and never triggered.
- **Seeds:** confirmatory training runs used 2-4 seeds. Several pre-registered fallbacks were taken for budget, and
  each is logged in `docs/PUSH_LOG.md`.
- **Model scale:** student models were 4B and 14B. Nothing here says training cannot work at larger scale or with
  reasoning-trace distillation. The untested next step is distilling a strong reasoner's full traces, which needs
  the reasoning stored.

## 5. Reproducing

```bash
docker compose -f docker/compose.yaml run --rm flow pytest -q -m "not eda"   # pure Python
docker compose -f docker/compose.yaml run --rm flow pytest -q -m eda         # tool integration
python experiments/analyze_exp5.py ...   # see docs/EXPERIMENTS.md for every analysis command
```

The raw trajectories for every experiment are archived with md5 manifests (`results/raw/`). The report tables
regenerate from them.

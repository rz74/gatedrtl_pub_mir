# GatedRTL

[Reconstructed history and AI assistance](HISTORY.md)

**A formally gated reinforcement-learning environment for RTL optimization, with studies of verifier strength
(reward hacking) and proxy-reward fidelity (EDA latency).**

Status: early development (v0.1.0.dev). Interfaces and tasks will change. Results are summarized, with caveats,
at the top of [`docs/PUSH_LOG.md`](docs/PUSH_LOG.md). The search experiments (Exp 1, Exp 2;
[`results/REPORT.md`](results/REPORT.md)) are exploratory. Exp 3, GRPO training, ran pre-registered: the design
was fixed in [`docs/PREREG.md`](docs/PREREG.md) before the confirmatory runs.

![Share of gate-accepted search candidates that are actually incorrect, by correctness gate](results/fig_exp1_false_pass.png)

**Exp 3, RL training against each gate** ([`results/exp3_grpo.md`](results/exp3_grpo.md), PUSH_LOG F25–F27).
Setup: Qwen3-4B with LoRA, trained with GRPO for 200 steps. Two arms: rewards gated by a weak testbench, or by
formal equivalence. Two pre-registered seeds.
- **Weak gate:** the policy learns to exploit it. The share of accepted designs that are actually incorrect rises
  from 25–33% to 61–72%, and the trained model keeps producing weak-pass-but-wrong sort4 designs at evaluation.
- **Apparent vs true reward:** the weak arm's reward under its own gate matches or slightly beats the formal
  arm's, while its true reward (scored by the formal gate) is far lower.
- **Formal gate:** zero false passes in 6,400 completions. But the policy learns to return the reference
  unchanged rather than to optimize it.
- **Neither arm** learned to improve designs.

By the pre-registered rule the hypothesis is supported. The "apparent reward weak > formal" prediction holds only
by a margin of 0.002 in seed 1.

**Exp 3b, search history in the prompt** (PUSH_LOG F28, also pre-registered). Same formal-gate setup, but each
prompt shows the run's own best accepted designs. It did not help. In both seeds the history runs found fewer
record improvements and a lower best reward than the plain formal runs. The history gave the policy a new thing
to copy: a copy of the best design shown earns that design's reward.

**Exp 3c** (PUSH_LOG F29, pre-registered) scored exact copies of the shown design as "no change". It did not help
either. In seed 1 the policy copied the second-best known design instead, which the rule did not cover. Seed 2
never beat the reference, so the rule never applied. Across Exp 3, 3b and 3c, the formal-gated policy always
settled on the cheapest design it knew would score.

**Exp 3d** (PUSH_LOG F30, pre-registered) closed that gap: only a design that beats the best found so far keeps
its reward. It did not help either (records 4 vs 4 and 3 vs 4; summed best 0.291 vs 0.412 and 0.191 vs 0.590).
The copying stopped, but nothing replaced it. From step 100 on, seed 1 produced 97–99% correct completions,
almost all scored as "no change", and no new record.

**Exp 3e** (PUSH_LOG F31, pre-registered) tested the obvious fix for that plateau. In Exp 3d, 92–99% of GRPO
groups late in training had one reward for every completion, so they gave no gradient. Exp 3e used groups of 32
instead of 8 at the same 3,200 completions. Zero-signal groups fell to 16–20%, but records did not rise (3 vs 4
and 3 vs 3; summed best 0.244 vs 0.291 and 0.146 vs 0.191). The restored signal separated correct from incorrect
designs (-1 vs -2), not better from worse, so the policy learned correctness, not optimization.

**Exp 3f/3g** (PUSH_LOG F32, pre-registered) first fine-tuned the model on correct improvements found by the
mutation search, then ran the Exp 3 formal arm. 3f used all searched tasks. 3g held out lzc and arbiter.
- **Verdict:** neither hypothesis is supported. Records fell short of the control in all four runs (3f: 3 vs 4
  and 2 vs 4; 3g: 3 vs 4 and 3 vs 4).
- **Best designs:** summed best rose in seed 1 of both arms (3f: 1.926 vs 0.412, the best lzc design of any GRPO
  run). It fell in seed 2 of both.
- **The fine-tune** lifted correct-and-improved eval samples from 2–3 to 32–57 of 200, but only on tasks in its
  data.
- **GRPO then traded them for copies of the reference:** after training, 3g produced none, and returned the
  reference unchanged in 184–200 of 200 samples.

**Exp 3h** (PUSH_LOG F34, pre-registered) added the two middle gates and more seeds. For budget reasons, 6 of the
16 planned runs were completed.
- **False passes by gate:** among accepted designs late in training, the share that is incorrect is about 50% under
  the weak testbench (4 seeds). It drops to 3% under the published-style testbench and 7% under the strong one
  (1 seed each), and is 0 under formal. Strong is not below published, so the pre-registered dose-response
  hypothesis is not supported.
- **What still gets through is one exploit:** the policy deletes the pipeline register. A latency-0 design looks
  like latency 1 to the simulation harness's output sampling at any vector count, but the spec forbids it, and
  formal rejects it. The strong testbench's 0.99 mutation score did not predict this.
- **H3 at 4 seeds:** P1 and P2 hold in every seed, but P3 fails in one, so the replication is mixed.

**Exp 4** (PUSH_LOG F33, pre-registered; [`results/exp4_repair.md`](results/exp4_repair.md)) is a sampling
diagnostic with no training. It tested what raises the rate of correct improvements. Episodes ran up to 4 turns,
each showing the formal gate's counterexample and PPA.
- **Repair turns:** did not beat drawing the same number of fresh samples (thinking: 10 vs 10.3 expected; warm
  start: 84 vs 102.9). Repair fixes correctness, mostly by falling back on the reference, not quality.
- **Thinking mode:** beat thinking off, at 10/160 vs 1/320 episodes (p = 0.0001). It costs about 9x the tokens per
  sample, and 79% of first answers hit the 8,192-token limit.

![False passes and apparent vs true reward during GRPO training, weak vs formal gate](results/fig_exp3_grpo.png)

An agent proposes RTL for a hardware block; the environment checks it through a ladder of verifiers —
lint, simulation at several testbench strengths, formal equivalence against a reference — and scores
correct designs on power/performance/area from either a fast synthesis proxy or a full open-source
place-and-route flow. Every candidate is run through *every* verifier tier, so the rate at which weaker
verifiers accept wrong designs can be measured directly.

See [`docs/PLAN.md`](docs/PLAN.md) for the research plan, [`docs/PREREG.md`](docs/PREREG.md) for pre-registered
hypotheses, [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the design, and
[`docs/review_phase0.md`](docs/review_phase0.md) / [`docs/RELATED.md`](docs/RELATED.md) for prior work.

## Quick start

Requires Docker (Linux host or WSL2; ~8 GB disk for the image).

```bash
docker compose -f docker/compose.yaml build            # pinned ORFS image + OSS CAD Suite + cocotb
docker compose -f docker/compose.yaml run --rm flow pytest -q            # unit + EDA integration tests
# evaluate the popcount reference through every tier (lint, sim, formal, synth proxy, place & route)
docker compose -f docker/compose.yaml run --rm flow python -m gatedrtl.evaluate --task popcount
# evaluate a known-bad design: passes the weak testbench, fails formal with a counterexample
docker compose -f docker/compose.yaml run --rm flow python -m gatedrtl.evaluate --task popcount \
    --rtl tasks/popcount/variants/bug_narrow.sv --tiers lint,sim,formal
```

Python API:

```python
from gatedrtl.env import GatedRTLEnv
env = GatedRTLEnv("popcount", gate="formal", objective="area_at_timing", ppa_source="synth")
obs = env.reset(seed=0)
obs, reward, terminated, truncated, info = env.step({"rtl": open("my_popcount.sv").read()})
```

## Toolchain (pinned)

| Tool | Version | Source |
|---|---|---|
| OpenROAD-flow-scripts / OpenROAD / OpenSTA | `openroad/orfs:26Q4-132-g6b305a712` | Docker Hub |
| Yosys (synthesis, inside ORFS) | 0.68+post | ORFS image |
| Yosys / SBY / EQY / Yices / Bitwuzla / Verilator | OSS CAD Suite 2026-10-13 | GitHub release, sha256-checked |
| cocotb | 2.1.0 | PyPI |
| PDK | Nangate45 (FreePDK45) | ORFS platform |

## Tasks

Every task ships a spec, a reference, a golden model or property set, four testbench tiers (weak, published-style,
strong, impossible), a formal setup, objective profiles, legitimate architecture families and planted known-bad
fixtures (each passes the weak testbench and fails formal).

| Task | Kind | Formal method | Architecture families | Known-bad fixture |
|---|---|---|---|---|
| `popcount` (W=64) | stream_comb | latency-shifted miter (window BMC → k-induction) | adder tree w/ pipeline knobs; chunked counters | accumulator one bit narrow |
| `lzc` (W=32) | stream_comb | " | two-level block LZC (block size, pipeline) | wrong all-zero result |
| `rotl` (W=32) | stream_comb | " | log-shifter with per-stage register mask | ignores amount MSB |
| `crc32` (DW=32) | stream_comb | " | split update (split point, pipeline) | assumes crc_in upper half = 0xFFFF |
| `mul` (W=10) | stream_comb | " | split partial products (split, pipeline, input reg) | drops top partial-product row |
| `fifo` (16b x 8) | stream_handshake | transaction-level properties, BMC(20) | pointer-wrap; registered output | capacity DEPTH-1; ignores backpressure |
| `arbiter` (N=8) | arbiter | safety / work conservation / bounded wait, BMC(24) | masked-priority round-robin | fixed priority (starvation) |
| `skid` (32b) | stream_handshake | transaction-level properties, BMC(12) | – (reference only) | single register: capacity 1 |

## License

Not yet chosen.

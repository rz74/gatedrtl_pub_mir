# GatedRTL

[Reconstructed history and AI assistance](HISTORY.md)

**How does the choice of verifier change what an RTL optimization model learns?**

Experiments 1–6 study optimization. [Experiment 7](results/exp7_overview.md)
studies learning to generate overlapping sequence detectors. See the
[optimization report](docs/WRITEUP.md) and [reproduction commands](docs/EXPERIMENTS.md).

## Results in brief

1. **Formal gating prevented observed false passes in these runs.** Under mutation search, 78% of candidates accepted by a weak testbench were incorrect. Formal equivalence accepted 137 candidates with zero observed errors. Under GRPO, the false-pass share rose in three of four weak-gate replication seeds. The formal arm recorded zero false passes across 12,800 completions. The full replication verdict was mixed.
2. **Strong testbenches leak in ways invisible at RTL.** Out-of-range part-selects pass 2-state RTL simulation but
   not the synthesized netlist (F12, F18). An RL policy learned to delete the output register, which passes every
   simulation tier because of how outputs are sampled (F34); a 0.99 mutation score did not predict it.
3. **Training a 4-14B model to be better at RTL optimization did not work at this budget.** Six training designs
   (GRPO with five reward variants, SFT warm start, expert iteration, distillation from a stronger model), five of
   them pre-registered; none beat its baseline. Thinking mode does help (Exp 4). Diagnosis in `docs/WRITEUP.md`, §3.

4. **A detector skeleton helped more designs reach the solver.** The share reaching a
   verdict rose from 16.8% to 59.1%. Both prompts produced zero proofs in 768 draws each.
   [Experiment 7b](results/exp7b.md) examines the timing errors.
   [An explicit timing reminder](results/exp7c.md) also yielded no proofs. Three designs passed
   every one-bit change of the target but missed a match after a leading one.
   [Supplying history storage and a fill counter](results/exp7d.md) reduced the share of designs
   that reached a formal verdict from 55.1% to 25.4%.

5. **Supervised detector training transferred to new patterns at familiar lengths.**
   After 96 demonstrations, Qwen3-1.7B proved 250/384 fresh attempts at 10–11 bits, up from
   0/384. It proved 0/128 at 12–13 bits. Most successes reused the demonstrated template.
   [Experiment 7e](results/exp7e.md) reports the one-seed pilot and its limits.

6. **Proof reward improved detector generation at new lengths after supervised training.**
   With a sized binary literal, the proof rate rose from roughly 33% to 94–95% at
   12 and 14 bits. Continued supervised training reached about 97%.
   [Experiment 7l](results/exp7l.md) compares the two methods.
   [Experiment 7m](results/exp7m.md) shows that the gain survived a change to
   explicit length in English. Bare digits remained difficult.

![Share of gate-accepted search candidates that are actually incorrect, by correctness gate](results/fig_exp1_false_pass.png)

![False passes and apparent vs true reward during GRPO training, weak vs formal gate](results/fig_exp3_grpo.png)

Per-experiment write-ups: [`results/REPORT.md`](results/REPORT.md) (Exp 1-2, exploratory),
[`results/exp3_grpo.md`](results/exp3_grpo.md), [`results/exp4_repair.md`](results/exp4_repair.md),
[`results/exp5_stageD.md`](results/exp5_stageD.md), [`results/exp6.md`](results/exp6.md). Pre-registered designs:
[`docs/PREREG.md`](docs/PREREG.md). Findings index: [`docs/PUSH_LOG.md`](docs/PUSH_LOG.md).
Commands for every experiment: [`docs/EXPERIMENTS.md`](docs/EXPERIMENTS.md).

## What it is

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

Exp 5-6 use a separate **lineage problem set** (`problems/v2`, built by `gatedrtl/problems.py` from
the design chains with per-node provenance in `tasks/*/lineage/`, 19 tasks): 54 problems, each showing
the trainee a middle design from a hidden chain of hand-written improvements. See `docs/EXPERIMENTS.md`.

## License and citation

Copyright 2026 GatedRTL contributors.

| Material | License |
| --- | --- |
| Software, scripts, tests, RTL, testbenches and build configuration | [Apache License 2.0](LICENSE) |
| Original documentation, research reports, figures, experimental results and dataset collections | [Creative Commons Attribution 4.0 International](LICENSE-CC-BY-4.0.txt) |

Each license applies to the indicated material. Code and RTL remain under Apache 2.0 when embedded in documentation or datasets. Third-party materials retain their own terms. These licenses cover only rights the contributors hold. External models, toolchains and dependencies are governed by their respective licenses.

For attribution, credit [rz74](https://github.com/rz74) and [GatedRTL](https://github.com/rz74/gatedrtl_pub_mir), link to the applicable license and indicate any changes. For research use, see [CITATION.cff](CITATION.cff) and include the commit you evaluated.

### Training data provenance

The 86 examples in [the Experiment 6 dataset](data/exp6_distill.jsonl) include AI-generated responses from DeepSeek Reasoner selected through the [Experiment 6 pipeline](docs/EXPERIMENTS.md). The responses are provided for research reference and may contain errors or omissions. Verification covers the tested specifications only. The dataset license covers the contributors' rights in the selection, arrangement and original material. It does not grant rights to third-party content or model weights.

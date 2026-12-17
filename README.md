# GatedRTL

[Reconstructed history and AI assistance](HISTORY.md)

**A formally gated reinforcement-learning environment for RTL optimization, with studies of verifier strength
(reward hacking) and proxy-reward fidelity (EDA latency).**

Status: early development (v0.1.0.dev). Interfaces and tasks will change. No experimental results are claimed yet.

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

| Task | Kind | Status |
|---|---|---|
| `popcount` (W=64) | stream_comb | reference, golden, 4 TB tiers, formal, synth, PD, variant families |
| `lzc` (W=32) | stream_comb | in progress |
| `rotl` (W=32) | stream_comb | in progress |
| `crc32` (DW=32) | stream_comb | in progress |

## License

Not yet chosen.

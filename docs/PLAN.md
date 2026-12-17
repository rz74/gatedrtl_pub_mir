# GatedRTL — Project Plan (v0, 2026-10-12)

Working title: **GatedRTL: A Formally Gated Reinforcement-Learning Environment for RTL Optimization, with a Study of
Verifier Strength and Proxy-Reward Fidelity**

See `docs/review_phase0.md` for the prior-work review that motivated this plan.

## Positioning (what we claim / do not claim)

Not claimed as novel (prior work: ChipSeek-R1, PPA-RTL, SymRTLO, VeriThoughts, Dr. RTL, RTLRewriter, RTL-OPT):
gated correctness-then-PPA rewards; Yosys/OpenROAD PPA rewards; formal-equivalence checking of LLM RTL rewrites.

Claimed contributions (to be supported by data, not assumed):
1. **Open RL environment** where the verifier is an experimental knob (weak TB / strong TB / formal / impossible TB),
   with deterministic content-hash caching, per-tier latency accounting and full trajectory logs.
2. **Reward hacking under RL and search pressure:** rate of sim-passing, PPA-"improved", formally-wrong candidates as
   a function of verifier strength, optimizer, and training step. Headline RL experiment: train the same policy with a
   weak-TB reward vs. a formally-gated reward and track hacking incidence and true QoR over training.
3. **Proxy fidelity and selective P&R:** within-task Yosys/OpenSTA vs OpenROAD correlation on optimizer-generated
   variants; offline-replay comparison of P&R scheduling policies (always / never / top-k / adaptive / surrogate).

## Constraints

- The EDA flow runs in Docker. Training requires GPU compute.
- Never report a number that a script in the repo cannot regenerate.

## V1 benchmark suite (10)

popcount, priority encoder/LZC, barrel shifter, parallel CRC-32, pipelined 16x16 multiplier, FIR, dot-product/MAC
tile, sync FIFO, AXI-S skid buffer, round-robin arbiter. Deferred: async FIFO, packet parser, DMA, matmul, attention.

Each task: `spec.md, ref/, golden.py, tb_weak/, tb_strong/, tb_impossible/, tb_published_style/, formal/, synth.ys,
orfs/config.mk, constraints.sdc, objectives.yaml (incl. allowed latency), allowed_transforms.yaml, baseline_metrics.json`.

## Formal strategy

- Comb / fixed latency: EQY; fallback SBY miter + `abc pdr`.
- Latency-changing: env-owned latency-shifted miter (allowed latency set by the task objective, not by the agent);
  valid/ready blocks: transaction-level anyconst-token properties.
- Properties written as clocked immediate assertions (open Yosys has no concurrent SVA).
- Outcomes: PROVEN | BOUNDED_PASS(k) | FAIL(cex) | UNKNOWN. UNKNOWN is never rewarded and is logged separately.
- Agent RTL linted to reject `assume`, `$anyseq`, `initial` tricks, `ifdef FORMAL`, port changes.
- Every reference must pass its own formal tier in CI.

## Phases

| Phase | Content | Exit criterion | Status (2026-10-14) |
|---|---|---|---|
| 0 | Read key papers, `docs/PREREG.md` (hypotheses/metrics/seeds), `docs/RELATED.md` | Pre-registration committed | done (papers to be re-read before citing) |
| 1 | Pinned container; popcount through sim -> formal -> synth+STA -> ORFS -> JSON; cache; CI | `make smoke` passes in CI | done; GitHub Actions CI green since 2026-10-14 (unit + EDA-in-Docker jobs, all 10 references formally checked) |
| 2 | 10 tasks with references, golden models, TB tiers, formal setups | All refs PROVEN, MCY scores for TBs | 10/10 tasks (+ fir, sort4 on 2026-10-15; fir formal proves only the reference, F22; dot-product replaced by sort4); skid, fir, sort4 not yet in Exp 1 |
| 3 | Env API (`reset/step`), reward profiles, structured feedback, trajectory logs | Random/evolutionary optimizers run end-to-end | done (evolutionary mutation search) |
| 4 | LLM optimizer loop (3 feedback conditions x models x seeds) | Candidate pool collected | harness built and tested offline (`llm_search --model mock`, docs/RL_HARNESS.md); waiting for an API key |
| 5 | PD labeling of formally correct pool; proxy fidelity; replay of P&R policies | Exp 2 figures | pilot done (82 netlists; proxy sufficient on these sizes — needs larger designs) |
| 6 | Reward-hacking analysis (confusion matrices, impossible-TB, hack taxonomy) | Exp 1 figures | pilot done with mutation search (tables, taxonomy: semantic vs coverage gaps); figures TODO |
| 7 | RL: GRPO (or justified alternative) with weak-TB vs formal-gated reward | Training curves + hacking over steps | done 2026-10-18: Qwen3-4B GRPO, 3 pilot runs (F25, F26) + 4 pre-registered confirmatory runs (F27); H3 supported, P1 marginal. Exp 3b (prompt history, F28) and Exp 3c (no reward for copying the shown design, F29), Exp 3d (reward only a new best, F30) Exp 3e (groups of 32, F31) and Exp 3f/3g (SFT warm start on search output, F32): not supported. Exp 4 (sampling diagnostic, F33): thinking mode helps, repair turns with gate feedback do not beat resampling. Exp 3h (gate-strength dose response, F34, 6 of 16 runs): H3h not supported, H3 replication mixed; middle gates leak through a register-removal hack the sim harness cannot see |
| 9 | Exp 5: train a model that optimizes RTL better. Problem set from design lineages (our first design -> our best, hidden), trainee shown a middle node; expert iteration, then GRPO; held-out instances | Pre-registered H5a-c | started 2026-10-29: `gatedrtl/problems.py`, lineages for lzc and sort4 (local YoWASP pre-check: all nodes equivalent to the reference); pinned-flow build pending (the evaluation host offline) |
| 8 | Ablations, seeds, stats, Docker/CI polish, README, preprint | Tagged release + preprint draft | partial (docs, reproduction guide) |

### Suggested next steps (from the push)

1. ~~Run CI on GitHub~~ done 2026-10-14; the Exp 3 analysis is unit-tested in CI since 2026-10-18.
2. Larger / wire-dominated tasks for Exp 2 (the proxy was sufficient on every current task, F-results in PUSH_LOG).
   Ready to launch (2026-10-15): `sweep --pd-orfs CORE_UTILIZATION=70 --pd-seeds 1,2,3` vs the default 40 % on
   designs big enough to escape the 40 µm minimum core (synth reference area: sort4 W=32 2643 µm², lzc W=64 2382,
   rotl W=64 1128, sort4 W=16 1078, fir ≈ 1400–2100; popcount W=128 627 is still min-core). Tiny designs always
   get the minimum core, so a utilization override cannot tighten them.
3. MCY mutation scores for every testbench tier, to replace "weak/strong" labels with measured strength (F14).
4. LLM optimizer baseline (small budget) — the pre-registered Exp 1 design.
5. Remaining V1 tasks: FIR / dot-product (`stream_window` kind); add skid to Exp 1.
6. RL experiment design (Exp 3): model size and GPU budget decision.

## Phase 1 detail (≈7 working days)

1. Container: `docker/Dockerfile` FROM pinned `openroad/orfs:<tag>` + pinned OSS CAD Suite tarball + cocotb; write
   `tool_versions.json`; `docker compose run flow <cmd>`.
2. `tasks/popcount64/`: ref RTL, `golden.py`, strong + weak cocotb TBs on Verilator; choose SV frontend
   (`read_verilog -sv` vs sv-elab, sv2v fallback); SBY smoke test with a clocked immediate assertion.
3. `t3_formal.py`: EQY equivalence vs ref; known-wrong candidate must FAIL with structured CEX.
4. `t4_synth.py`: Yosys + Nangate45 liberty + `stat -liberty`; OpenSTA `report_checks`/WNS -> `synth{}`.
5. `t5_pd.py`: ORFS nangate45 to `finish`; parse metrics JSON -> `pd{}`; 3 seeds for noise floor.
6. `cache.py` (sha256 of RTL + tool versions + config), `runlog.py` (JSONL), minimal `env.py`; random parameter
   sweep of ~20 popcount variants; first proxy-vs-PD scatter.
7. GitHub Actions CI (T0–T3 on popcount; PD nightly/manual), README quick start, tag `v0.1.0`.

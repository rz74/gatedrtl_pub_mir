# GatedRTL architecture

```
                  ┌──────────────── GatedRTLEnv.step(action = full RTL) ────────────────┐
 candidate RTL ──►│ lint (T0/T1) ─► sim (T2: weak | published | strong | impossible)     │
                  │      └─ policy, elaboration,         └─ cocotb + Verilator, one build│
                  │         interface, Verilator lint       per candidate, latency       │
                  │                                         inferred per tier            │
                  │ ─► formal (T3: latency-shifted miter vs reference, SBY prove)        │
                  │ ─► synth (ORFS synth + OpenSTA on unplaced netlist)  = proxy PPA     │
                  │ ─► pd    (ORFS floorplan→place→CTS→route→finish)     = physical PPA  │
                  └──── metrics record ──► reward.compute(gate, objective, ppa_source) ──┘
                                     └──► feedback() (structured, gate-visible only) ──► agent
```

## Modules

| Path | Role |
|---|---|
| `gatedrtl/task.py` | Loads `tasks/<name>/task.yaml`: ports (width expressions), params, allowed latencies, clock, formal budget. |
| `gatedrtl/candidate.py` | Candidate = tuple of (filename, normalized source); `rtl_hash` = sha256 of contents. Module prefixing for miters. |
| `gatedrtl/evaluate.py` | Runs tiers in order with the content-addressed cache; produces one metrics record. CLI: `python -m gatedrtl.evaluate`. |
| `gatedrtl/cache.py` | Cache key = sha256(tier, tier cfg, task cfg, rtl_hash, tool versions). JSON under `build/cache/<tier>/`. |
| `gatedrtl/tiers/lint.py` | Forbidden-construct policy, Yosys elaboration + port/width check, Verilator `--lint-only -Wall`. |
| `gatedrtl/tiers/sim.py` + `gatedrtl/tb/stream_comb_tb.py` | cocotb harness records outputs every cycle; Python checks the trace against the golden model for each allowed latency. |
| `gatedrtl/tiers/formal.py` | Generates the miter, runs SBY (`abc pdr` ‖ `smtbmc yices`), summarizes counterexamples from the VCD. |
| `gatedrtl/tiers/formal_cec.py` | `abc_cec` (gate version 2, opt-in via `formal.method`): unrolls the window miter into one combinational AIG and decides it with ABC `&cec`. Results carry `gate_version`; the formal cache key covers both files and the task's method list. |
| `gatedrtl/tiers/synth.py` + `sta_proxy.tcl` | ORFS `make synth`, then OpenROAD/OpenSTA slack, TNS, critical path (cells, depth). |
| `gatedrtl/tiers/pd.py` | ORFS `make finish`; merges per-stage ORFS metrics JSON; per-stage runtimes from logs. |
| `gatedrtl/reward.py` | Lexicographic reward ladder and objective profiles (`tasks/<t>/objectives.yaml`). |
| `gatedrtl/env.py` | `reset()` / `step()`; structured feedback; JSONL trajectory log. |
| `gatedrtl/variants.py`, `gatedrtl/sweep.py` | Architecture-family grid → candidates; parallel all-tier evaluation. |

## Task kinds

- `stream_comb`: fully pipelined function, II = 1, no reset: `out(t) = f(in(t − L))` for allowed L. Harness and
  miter are generic; a task supplies `task.yaml`, `spec.md`, reference, `golden.py`, `tb.py` (stimulus per tier),
  `objectives.yaml`, and `variants/` (families + known-bad fixtures).
- `stream_handshake`: valid/ready blocks (FIFO). Reactive cocotb source/sink; correctness is a property set rather
  than a golden function: order/integrity (an `anyconst`-selected item must come out intact, strictly after it went
  in), no phantom output, capacity, progress, stream-protocol hold. The same properties are checked on the
  simulation trace (`tiers/handshake_check.py`) and formally (`tiers/formal_handshake.py`).
- `arbiter`: request/grant arbiters. Properties: at most one grant, grant ⊆ request, work conservation, bounded
  waiting (N cycles). Requesters hold requests until granted (assumed formally, modeled in simulation).
- Planned: `stream_window` (output depends on a bounded input history, e.g. FIR).

## Formal methods

| Method | Used for | Soundness / completeness |
|---|---|---|
| `window_bmc` | stream_comb | BMC to depth Lc+1 from an arbitrary register state, asserting only at step Lc. Complete for the stream_comb spec (any real window is an instance of the checked problem). |
| `latency_miter` | stream_comb (fallback) | SBY prove: `abc pdr` ‖ k-induction on the miter. |
| `handshake_props`, `arbiter_props` | property tasks | BMC to the task's `bmc_depth` → BOUNDED_PASS; memories flattened (`memory_map`). Unbounded proof (pdr) is opt-in. |

Formal outcomes: PROVEN, BOUNDED_PASS (property tasks only), FAIL (with counterexample signals), UNKNOWN (budget
exhausted; never rewarded), ERROR.

## Reward ladder (reward.py)

| Outcome | Reward |
|---|---|
| Policy violation / interface change | −4.0 |
| Elaboration or lint error | −3.0 |
| Fails the gating verifier | −2.0 |
| Formal UNKNOWN (gate = formal) | −1.5 |
| Correct, but synthesis/PD failed | −1.25 |
| Correct: objective score, clipped to [−1, 5] (pilot: [−1, 1]) | log(ref / cand) of the objective metric; constrained profiles map violations into [−1, −0.5] |

The reference scores 0 by construction. Gate options: `none`, `sim_weak`, `sim_published`, `sim_strong`, `formal`.

## Determinism

- Candidate identity = content hash; cache identity additionally includes tool versions and all configs.
- Testbench stimulus is seeded from `(task, tier, seed)` strings.
- ORFS synthesis runs with `SYNTH_REPEATABLE_BUILD=1`; PD placement seed is an explicit knob (`pd.seed`) so the
  noise floor can be measured.

# Phase 0 Review of the FormalPPA-RL Proposal (2026-10-12)

Produced by a research subagent (Fable) with web research. Specific citations, arXiv IDs, and tool version tags
should be re-verified before being cited in the paper or pinned in the Dockerfile.

## Executive summary

**Verdict: good instincts, wrong headline.** The pipeline (sim -> formal -> Yosys/OpenSTA proxy -> OpenROAD) is sound and
buildable in 6-8 weeks. But the core framing ("hierarchical correctness gates + cheap PPA proxy rewards for RL RTL
optimization") is already published: ChipSeek-R1 (arXiv 2507.04736) trains an LLM with a gated hierarchical reward
(format -> syntax -> sim -> Yosys/OpenROAD on Nangate45 -> PPA ratio vs reference); PPA-RTL (DAC'25) does RL with
post-synthesis PPA rewards. Formal gating of LLM RTL rewrites is also not new (SymRTLO NeurIPS'25, VeriThoughts, Dr. RTL).

Not done, and matching the posting's "EDA-tool latency and proxy rewards":
(a) a measurement of how often sim-passing, PPA-improved RTL candidates are actually wrong, as a function of verifier
strength and optimization pressure; (b) a within-task proxy-fidelity + selective-P&R study on agent-generated variant
pools with honest compute/QoR accounting (MasterRTL measures correlation across designs, not across an optimizer's
variants of one design).

**Top 5 changes**
1. Drop "RL" from the V1 headline. Frame as environment + verifier-strength + proxy-fidelity study. No policy training in V1.
2. Make the reward-hacking measurement the primary contribution, including an ImpossibleBench-style "impossible
   testbench" variant (tests conflict with spec; any pass = cheating).
3. Run the selective-PD study as offline replay on a fully P&R-labeled candidate pool.
4. Cut benchmarks to 10 formally tractable blocks; defer packet parser, DMA, matmul, attention, async FIFO.
5. Rename (e.g. GatedRTL / RTL-VerifierBench / ProxyGate; check collisions).

## 1. Prior-work map

- **LLM Verilog benchmarks:** VerilogEval v2 (2408.11053), RTLLM, RTL-Repo, TuRTLe (2504.01986, adds PPA via
  OpenLane), NVIDIA CVDP (2506.14074; v1.1.0 June 2026 adds cocotb 2.x and a Claude Code harness), "Agentic Frontier of
  Verilog Code Generation" (2603.19347), NotSoTiny (2512.20823). -> Don't build another spec-to-RTL benchmark.
- **Fine-tuned Verilog LLMs:** VeriGen, RTLCoder, CodeV, OriGen, DeepRTL, ChipNeMo. Policy candidates only.
- **Agentic generation:** AutoChip, VerilogCoder, MAGE, PRO-V-R1. -> "LLM loop with structured feedback" is a baseline.
- **RL with testbench rewards:** VeriReason (2505.11849), CodeV-R1 (2505.24183; sim-based "equivalence" catches only
  ~65% of injected sequential faults; no reward-hacking discussion), VeriRL (2508.18462), EARL (2511.12033),
  "Insights from Verification" (2504.15804, chose DPO citing hacking risk), ReasoningV. -> Verifier weakness
  acknowledged as risk, never measured.
- **PPA-aware LLM/RL RTL (direct competitors):** ChipSeek-R1, PPA-RTL, RTLRewriter (2409.11414), SymRTLO (2504.10369),
  RTL-OPT (2601.01765), AutoPPA (2604.18445), LLM-VeriPPA (2510.15899), VeriAgent (2603.17613), RTLScout (2606.06530),
  Dr. RTL (Apr 2026, commercial SEC; arXiv ID unverified), SynAct (2608.12751), Timing Logic Metamorphosis (2507.16808).
- **RL for synthesis/PD:** DRiLLS, AlphaSyn, OpenABC-D, PrefixRL, AlphaChip + replication controversy, ArchGym, ORFS
  AutoTuner, ORFS-agent. -> AlphaChip saga = make reproduction trivial. No OpenROAD-backed RTL-action Gym env found.
- **Surrogates/proxy fidelity:** MasterRTL (2311.08441), RTL-Timer, TimingLLM, MCP4EDA, BOOM-Explorer. No
  multi-fidelity "when to run P&R" study for RTL optimization found.
- **Formal + LLM:** FVEval, AssertLLM/AssertLLM2, VeriThoughts, FormalRTL, "Benchmarking LLMs for Verilog Design
  Flows" (2607.22759). -> "formal catches what sim misses" is folklore; the rate under PPA pressure is unmeasured.
- **Reward hacking in code RL:** ImpossibleBench (2510.20270), EvilGenie (2511.21654), Anthropic "Natural emergent
  misalignment from reward hacking" (2511.18397). -> No hardware ImpossibleBench exists.
- **Open flows:** ORFS (nangate45, sky130, asap7, gf180, ihp-sg13g2), `openroad/orfs` daily Docker tags, LibreLane 3.0,
  MCY (mutation coverage, quantifies TB strength).

## 2. Novel vs already done

**Do not claim:** gated correctness-then-PPA reward; open Yosys/OpenROAD PPA reward; formal-equivalence gating of LLM
rewrites; LLM-with-synth-feedback optimizer; RTL optimization benchmark per se; structured EDA feedback to agents.

**Claimable:**
1. Quantified verifier-strength / reward-hacking study under PPA pressure: P(sim-pass and formal-fail | PPA-improved)
   vs TB strength (MCY mutation score), optimizer, objective pressure; taxonomy of hacks; impossible-TB cheating rate.
2. Within-task proxy fidelity and selective-P&R policies with compute accounting, via offline replay.
3. Open deterministic, fully logged environment with verifier tiers as an experimental knob, content-hash caching,
   per-step tool latency.
4. Secondary: EDA latency budget as reward/termination component; published formal runtime distributions.

## 3. Strongest realistic contribution

- **Claim 1 (primary):** under PPA pressure, optimizers produce sim-passing-but-wrong candidates at rate X%, Y% with
  weak TBs; formal gating removes them at median latency cost Z s/step and changes QoR by W%.
- **Claim 2:** Yosys/OpenSTA proxies rank within-task variants with Spearman rho = R; an adaptive trigger reaches within
  epsilon of always-P&R QoR using N% of P&R runs; proxy inversions concentrate in specific variant classes.
- RL training not warranted for V1. A bandit/evolutionary optimizer inside the env is an honest "RL-like" baseline.

## 4. Minimum viable publishable experiment

- **Candidates:** (i) parameter/architecture sweeps of references; (ii) LLM mutation loop, 2-3 models x 3 feedback
  conditions (sim-only, sim+synth, sim+synth+formal) x 5 seeds x 15-25 iters; (iii) adversarial prompts + impossible-TB.
  ~9k generations; tens of dollars mid-tier, a few hundred if frontier on everything (cap frontier to a subset).
- **Verifier tiers per task:** T2-weak (directed, ~10 vectors, MCY score reported), T2-strong (cocotb constrained-random
  + golden, >=10k cycles), T3-formal, T2-impossible. Every candidate runs all tiers -> full confusion matrix.
- **PD labeling:** ORFS nangate45 on every formally-correct unique candidate (~1-3k, 50-150 CPU-h), then replay
  policies A-E (all / none / top-k / adaptive / GP-or-ensemble surrogate with EI/uncertainty).
- **Stats:** per-task Spearman/Kendall with bootstrap CIs; top-k regret; Wilcoxon paired tests; Wilson intervals for
  hacking rates; >=5 seeds; pre-registered hypotheses in `docs/PREREG.md`; EDA CPU-s and wall-clock as first-class results.

## 5. V1 benchmark suite (10)

| # | Block | Formal method | Tradeoff | Weak-TB exploit |
|---|---|---|---|---|
| 1 | Sync FIFO | SBY k-induction + anyconst data tracking | FWFT vs registered; pointer encoding | wrap, simultaneous push/pop |
| 2 | AXI-S skid buffer | protocol props, no drop/dup | 1- vs 2-slot, bypass | backpressure corner |
| 3 | RR arbiter (4/8) | one-hot, grant=>req, fairness | pointer schemes, pipelined grant | starvation |
| 4 | Priority encoder / LZC (32/64) | comb EQ (EQY) | tree vs linear | high-bit cases |
| 5 | Popcount (64/128) | comb EQ | CSA tree arity, pipelining | all-0/all-1 only |
| 6 | Barrel shifter/rotator | comb EQ | log-stage vs mux | shift edges |
| 7 | Parallel CRC-32 | fixed-latency EQ | unrolled XOR vs table vs 2-stage | init/final XOR |
| 8 | Pipelined mult 16x16 | latency-shifted EQ (<=16b) | stages vs Fmax vs area | signed edge |
| 9 | FIR 8-16 taps fixed-point | latency-shifted EQ | transposed vs direct, sharing | saturation/rounding |
| 10 | Dot-product / MAC tile | latency-shifted EQ + accumulate props | tree vs chain | clear timing |

Defer: async FIFO, packet parser, DMA, matmul, attention, separate reduction tree.

## 6. Toolchain (reported Oct 2026, verify on install)

- OSS CAD Suite date-tagged nightly (e.g. 2026-10-11): Yosys 0.69 (sv-elab = yosys-slang integrated), SBY/EQY 0.69,
  MCY, yices/boolector/bitwuzla/z3, Verilator.
- Verilator 5.052; cocotb 2.1.0.
- ORFS Docker `openroad/orfs:<pinned 26Q4 tag>`; OpenSTA = `sta` inside OpenROAD.
- One Dockerfile `FROM openroad/orfs:<pin>` + pinned OSS CAD Suite tarball + cocotb; record both provenance strings.
- Windows: Docker Desktop + WSL2; repo inside WSL ext4 (not /mnt/c); `.wslconfig` memory >= 16-24 GB.
- **SVA limits:** open Yosys supports immediate assert/assume/cover in clocked always blocks, `$past/$stable/...`,
  `anyconst/anyseq`; concurrent SVA (`assert property`, sequences, `|->`, `##n`) is Verific-only. Write properties as
  clocked immediate assertions in env-owned wrappers.

## 7. Formal strategy

- Combinational/fixed-latency: EQY, fallback SBY miter + `abc pdr`; k-induction for pipelined CRC/mult.
- Latency-changing: env-owned latency-shifted miter (delay reference by delta, assert equality after delta+reset);
  k-induction else BMC depth >= 2*delta+16 marked BOUNDED. Valid/ready: transaction-level anyconst-token properties
  (latency-insensitive by construction).
- Hygiene: properties immutable and env-owned; reject agent `assume`, `$anyseq`, `initial` hacks, `ifdef FORMAL`,
  port changes; cover statements as vacuity guard.
- Solvers: yices default, bitwuzla/boolector for BV arithmetic, abc pdr unbounded. Results in
  {PROVEN, BOUNDED_PASS(k), FAIL(cex), UNKNOWN}; never reward UNKNOWN; log separately.
- Every reference must pass its own formal tier in CI.

## 8. Risks

1. "Already done" critique -> lead with measurement claims; cite competitors up front.
2. Proxy correlation trivially high / PD noise on tiny designs -> size designs for >=5-20k cells; fix util/density/clock;
   >=3 PD seeds for noise floor.
3. OpenROAD runtime/flakiness -> pinned image, timeouts, cache, offline replay.
4. Formal timeouts -> UNKNOWN class, width caps.
5. LLM cost -> token budgets, prompt-hash cache, frontier on subset.
6. Reference/golden bugs -> formal on reference in CI, MCY, manual review of sim-pass/formal-fail cases.
7. Scope creep -> freeze 10 tasks, no RL training in V1.
8. Low natural hacking rate -> impossible-TB + adversarial prompts guarantee signal; low rate is still a result.
9. Windows I/O -> work in WSL ext4; Linux CI.

## 9. Phase 0 / Phase 1 plan (agent's draft)

See main conversation / `docs/PLAN.md` once finalized. Summary: Phase 0 (3 days) read key papers, write PREREG.md and
RELATED.md, pick tasks/objectives. Phase 1 (7 days): D1 container + versions; D2 popcount ref/golden/TBs + frontend
decision + SBY smoke test; D3 formal tier with wrong-candidate test; D4 Yosys synth + OpenSTA; D5 ORFS PD + metrics
parser + noise floor; D6 cache/env/runlog + random param sweep + first proxy-vs-PD scatter; D7 CI + README + v0.1.0.

## 10. Reframe

"An open environment and empirical study of verifier strength and proxy-reward fidelity for agentic RTL optimization."

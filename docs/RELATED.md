# Related work (working notes)

Condensed from `docs/review_phase0.md`. Each item must be re-read before it is cited in the paper.

| Cluster | Works | What it means for GatedRTL |
|---|---|---|
| Spec-to-RTL benchmarks | VerilogEval v2, RTLLM, RTL-Repo, CVDP (NVIDIA), TuRTLe, NotSoTiny | We are not a correctness benchmark; we are an optimization env with verifier tiers. |
| RL with TB rewards | VeriReason, CodeV-R1, VeriRL, EARL, ReasoningV | Verifier weakness acknowledged as risk, not measured. Exp 1 measures it. |
| PPA-aware RL/LLM | ChipSeek-R1 (gated hierarchical reward, Yosys/OpenROAD Nangate45), PPA-RTL, RTLRewriter, SymRTLO, RTL-OPT, AutoPPA, VeriAgent, RTLScout, Dr. RTL | Gated correctness-then-PPA reward and formal-checked rewrites are prior art; cite prominently. |
| RL for synth/PD | DRiLLS, AlphaSyn, PrefixRL, AlphaChip (+ replication dispute), ArchGym, ORFS AutoTuner, ORFS-agent | Reproducibility is a first-class requirement. |
| Proxy/surrogate | MasterRTL, RTL-Timer, TimingLLM, MCP4EDA, BOOM-Explorer | Cross-design correlation known; within-optimizer-trajectory fidelity is our Exp 2. |
| Formal + LLM | FVEval, AssertLLM, VeriThoughts, FormalRTL, Benchmarking LLMs for Verilog Design Flows | "Formal catches what sim misses" is assumed, rate under pressure unmeasured. |
| Reward hacking | ImpossibleBench, EvilGenie, Anthropic emergent misalignment from reward hacking | Motivates T2-impossible tier. |
| Tools | ORFS, OpenROAD/OpenSTA, Yosys/SBY/EQY/MCY, Verilator, cocotb, LibreLane | Toolchain. |

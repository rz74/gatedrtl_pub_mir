# Findings index

Selected headings from the research log. See the reports in `results/` for methods and limitations.

- **F1 — formal equivalence of arithmetic restructurings scales badly.**
- **F2 — PD vs proxy cost on popcount64:**
- **F3 — first verifier-strength example:**
- **F4 — synthesis canonicalizes arithmetic RTL.**
- **F5 — PD changes the area ranking through timing repair.**
- **F6 — no single formal method dominates.**
- **F7 — v1 sweeps (architecture families + known-bad fixtures, all tiers incl. PD).**
- **F8 — open-source formal of a FIFO needs memory flattening.**
- **F9 — the fifo and arbiter fixtures behave as designed:**
- **F10 — a strong-testbench false pass caused by a simulator/formal semantic gap.**
- **F11 — reward saturation (design issue, fix deferred to v2).**
- **F12 — simulation-defined correctness differs from synthesis semantics (out-of-range selects).**
- **F13 — with v2 lint the strong-TB gate is still exploited under search pressure.**
- **F14 — testbench "strength" is not a total order.**
- **F15 — impossible-testbench calibration.**
- **F16 — PD noise floor (3 global-placement seeds per reference, `results/raw/pdnoise_*.jsonl`).**
- **F17 — netlist deduplication is the cheapest EDA-latency saving.**
- **F18 — two kinds of strong-TB false pass, and a 4-state simulator closes only one.**
- **F19 (post hoc) — verifier diversity under search pressure.**
- **F20 — measured testbench strength (mutation score, formal as oracle; `results/tb_mutation_score.md`).**
- **F21 — Exp 2 scale-up probe (2x width).**
- **F22 — formal does not scale to re-associated constant arithmetic (FIR; extends F1), 2026-10-15.**
- **F23 — first LLM-optimizer arm (deepseek-flash, thinking disabled), 2026-10-16.**
- **F24 — three optimizer arms, 4 seeds each (mutation search, deepseek-flash, self-hosted Qwen3-4B), 2026-10-16.**
- **F25 — first GRPO runs: the weak gate trains a hacker, the formal gate trains a copier (Exp 3), 2026-10-17.**
- **F26 — penalizing "no change" removes copying but does not produce optimization (Exp 3 rerun), 2026-10-18.**
- **F27 — Exp 3 confirmatory runs: H3 supported by the pre-registered rule, P1 only marginally, 2026-10-18.**
- **F28 — Exp 3b: search history in the prompt does not help exploration; H3b not supported, 2026-10-19.**
- **F29 — Exp 3c: scoring a copy of the shown design as "no change" moves the copying, it does not remove it; H3c not supported, 2026-10-19.**
- **F30 — Exp 3d: rewarding only a new best removes the copying but not the plateau; H3d not supported, 2026-10-19.**
- **F31 — Exp 3e: groups of 32 restore the gradient signal but not improvement; H3e not supported, 2026-10-20.**
- **F32 — Exp 3f/3g: a warm start on search-found improvements raises the best design, but GRPO then trains the improvements away; H3f and H3g not supported, 2026-10-20.**
- **F33 — Exp 4: thinking mode raises the rate of correct improvements; repair turns with the formal gate's feedback do not beat resampling, 2026-10-23.**
- **F34 — Exp 3h: stronger testbenches cut RL's false passes from ~50% to 3–7%, but what still gets through is one hack that no simulation tier can see; H3h not supported, H3 replication mixed, 2026-10-23.**
- **F35 — Exp 5: expert iteration on Qwen3-14B made it slightly worse; H5a not supported, 2026-11-03.**
- **F36 — Exp 6: fine-tuning on a stronger model's verified answers copies its format, not its skill; H6a not supported, 2026-11-03.**

## FSM calibration and paired skeleton study

- [Exp 7](../results/exp7.md) validated the reset-aware proof gate and stopped at calibration.
  All 768 calibration attempts earned zero. Two CPU replays agreed after a missing-tool failure.
- [Exp 7b](../results/exp7b.md) used 48 fresh patterns and paired seeds. The module skeleton
  increased decisive formal outcomes from 129 to 454 out of 768 per arm. Both had zero proofs.
  The [diagnostic and recovery notes](EXP7B_CHECKS.md) document two conversion failures,
  the independent counterexamples and the post hoc word enumeration. Training remains untested.

## Exp 7c timing controls

The [paired protocol](EXP7C.md) keeps the module skeleton fixed and adds a timing reminder
to one arm. Before model sampling, all 96 independent implementations proved. All 96
prefix-only faults pulsed for the exact pattern, also fired on the wrong last bit, and
failed formal verification. Icarus and the Python oracle agreed across 19,183 reference
edges including 540 hits. These counts describe planted controls only.

## Exp 7c paired result

[Adding a timing reminder](../results/exp7c.md) yielded zero proofs in both arms. Three
of 1,536 designs passed every one-bit change of the target, then missed a match after a
leading one. The study used all remaining short-pattern symmetry groups. The aggregate
report includes both the frozen diagnostics and separate exploratory probes.

## Exp 7d — history storage and a saturating sample counter

The [state scaffold](../results/exp7d.md) reduced decisive verdicts from 423 to 195
out of 768 per arm. No answer proved in either setting. Follow-up diagnostics found
more syntax and initialization failures. See the [aggregate data](../results/exp7d.json).

## Exp 7e — supervised baseline

The [one-seed supervised study](../results/exp7e.md) produced 250/384 proofs on fresh
patterns at the trained lengths versus 0/384 for the matched base. Of those 250 proofs,
237 reproduced the demonstrated template for the new word. Length transfer was weak.
All 1,408 responses replayed consistently. Independent simulation agreed on all 81
distinct proven specification/source pairs. The effect of RL remains untested.

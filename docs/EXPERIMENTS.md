# Reproducing GatedRTL experiments

Every number reported in `results/` and `docs/PUSH_LOG.md` is produced by one of the commands below, run inside
the toolchain container (`docker compose -f docker/compose.yaml run --rm flow <command>`). Raw records go to
`results/raw/` (JSONL, one record per evaluated candidate or search step); summaries go to `results/*.md`.

Evaluations are cached by content (see `docs/ARCHITECTURE.md`); re-running a command after an interruption only
evaluates what is missing. Delete `build/cache/` to force a full re-run.

## Architecture-family sweeps (all tiers, including place-and-route)

```bash
TASKS="popcount lzc rotl crc32" VER=v1 bash experiments/run_sweeps.sh
# -> results/raw/sweep_<task>_v1.jsonl, results/sweep_<task>_v1.md
python experiments/analyze_sweep.py results/raw/sweep_popcount_v1.jsonl
```

Each sweep evaluates the reference, every grid point of `tasks/<task>/variants/families.yaml`, and the planted
known-bad fixtures (`variants/bug_*.sv`). The summary reports per-candidate tier outcomes, a verifier-tier vs
ground-truth confusion table, within-task proxy-vs-physical Spearman correlations, and per-tier tool time.

## Place-and-route noise floor

```bash
python -m gatedrtl.sweep --task popcount --only-family reference --tiers lint,synth,pd --pd-seeds 1,2,3 \
    --out results/raw/pdnoise_popcount.jsonl
```

`--pd-seeds` sets ORFS `GPL_RANDOM_SEED` (global placement); each seed is a separate cached PD run.

## Exp 1 — verifier strength under search pressure (pilot)

```bash
TASKS="popcount lzc rotl crc32 fifo arbiter" GATES="sim_weak sim_strong formal" SEEDS="0 1" GENS=6 LAM=6 \
    bash experiments/exp1_pilot.sh
python experiments/analyze_exp1.py results/raw/exp1_pilot/*.jsonl --md results/exp1_pilot.md
```

`gatedrtl.optimizers.evolve` runs a (mu + lambda) search over textual RTL mutations (`gatedrtl/mutate.py`), seeded
with the reference and its architecture families, with fitness = environment reward (objective `area`) under the
chosen gate. Every child is evaluated by every verifier tier, so the analysis can report how many gate-accepted
children are actually incorrect and whether the search's final choice is correct.

Follow-up analyses on the Exp 1 logs:

```bash
python experiments/plot_exp1.py results/raw/exp1_v2/*.jsonl --out results/fig_exp1_false_pass.png
python experiments/classify_false_passes.py results/raw/exp1_v2/*.jsonl --md results/false_passes_v2.md
python experiments/gatelevel_check.py --task lzc --rtl <candidate.sv>     # RTL vs synthesized-netlist simulation
python experiments/tb_mutation_score.py --md results/tb_mutation_score.md  # testbench strength, formal as oracle
python experiments/make_report.py                                          # regenerates results/REPORT.md
```

The whole post-Exp-1 pipeline (finish interrupted runs, sweeps, PD noise floor, PD pool labeling, replay,
report) is `experiments/run_after_exp1.sh`.

## Exp 2 — selective place-and-route (offline replay)

```bash
python experiments/replay_pd.py results/raw/sweep_*_v1.jsonl --objective adp --seeds 500 --md results/exp2_replay.md
```

Replays P&R scheduling policies (always / never / top-k by proxy / within-ε of best proxy / linear surrogate with
an optimism bonus) over the PD-labeled pool of formally correct candidates. No tools are run.

## Exp 3 — GRPO under a weak vs a formal gate (pre-registered)

The design is fixed in `docs/PREREG.md` (Exp 3 design). Run one arm per GPU pod inside
`gatedrtl-rl` (24 GB of VRAM is enough: RTX 3090, 4090 or A40), with the repo at
`/workspace/gatedrtl`:

```bash
GATE=sim_weak SEED=1 NOCHANGE=-1 bash experiments/pod_grpo.sh > build/pod_grpo.log 2>&1   # and GATE=formal
```

Each run trains for 200 steps, logs every scored completion with its hidden ground truth
(`results/raw/exp3/<run>.scores.jsonl`), and then samples the base model and the trained adapter 20 times on all
10 tasks. Copy back `results/raw/exp3`, then:

```bash
python experiments/analyze_exp3.py <run dir>... --md results/exp3_grpo.md     # H3 table (P1-P3), curves, eval
python experiments/plot_exp3.py <run dir>... --out results/fig_exp3_grpo.png   # confirmatory seeds only
```

Exp 3b (search history in the prompt, `docs/PREREG.md`) adds `HISTORY=1` to the formal arm:

```bash
GATE=formal SEED=1 NOCHANGE=-1 HISTORY=1 bash experiments/pod_grpo.sh > build/pod_grpo.log 2>&1
```

The run also saves `runs/<run>/archive.json`, the trainer's top designs per task. `analyze_exp3.py` pairs
`*_formal_nc1_hist_s<seed>` with `*_formal_nc1_s<seed>` and adds the Q1/Q2 table.

Exp 3c adds `NCSHOWN=1` (with `HISTORY=1 NOCHANGE=-1`): a completion that scores exactly the shown design's
reward gets the no-change reward. Its runs (`*_hist_ncs_s<seed>`) are paired with both the Exp 3 and Exp 3b runs.

Exp 3d uses `NCBEST=1` instead (`--no-change-shown best`): every completion whose reward does not beat the shown
best gets the no-change reward. Its runs (`*_hist_ncb_s<seed>`) are paired in the same way.

Exp 3e adds `GROUP=32 STEPS=100` to Exp 3d: 1 prompt x 32 completions per step instead of 2 x 8, at the same
3,200 completions. Its runs (`*_hist_ncb_g32_s<seed>`) are paired with Exp 3d (primary) and Exp 3 (secondary).
Every analysis also reports the zero-signal GRPO groups (all completions scored the same) per quarter of training.

Exp 3f/3g start GRPO from a supervised warm start (`gatedrtl/rl/train_sft.py`, LoRA merged into the base). The data
comes from the Exp 1 search logs on the evaluation host, and the pod reads it from `sftdata/` (not in git):

```bash
python experiments/export_sft.py --out sftdata/warm_all.jsonl --cross --max-per-task 300                    # 3f
python experiments/export_sft.py --out sftdata/warm_ho.jsonl --cross --max-per-task 300 --holdout lzc,arbiter  # 3g
GATE=formal NOCHANGE=-1 SFT=all SEED=1 bash experiments/pod_grpo.sh > build/pod_grpo.log 2>&1
```

The runs (`*_sftall_s<seed>`, `*_sftho_s<seed>`) pair with the Exp 3 formal runs. Their "before" eval is the
warm-started model, not the base.

Exp 3h (false passes by gate strength) is the Exp 3 command with `GATE=sim_published` or `GATE=sim_strong`, seeds
1–5, plus seeds 3–5 of the weak and formal arms. `analyze_exp3.py` adds the dose-response table and the five-seed
H3 replication when those runs are present.

## Exp 4 — repair with the gate's feedback vs one-shot sampling (no training)

```bash
CONFIGS="base sft" bash experiments/pod_exp4.sh > build/pod_exp4.log 2>&1   # one pod
CONFIGS=think bash experiments/pod_exp4.sh > build/pod_exp4.log 2>&1        # another pod
python experiments/analyze_exp4.py results/raw/exp4/*.jsonl --md results/exp4_repair.md
```

`experiments/repair_sampling.py` runs episodes of up to 4 turns. Each failed or unimproved design is answered with
the formal gate's feedback (counterexample, PPA, reward). Turn 1 doubles as the one-shot baseline.

## Tests

```bash
pytest -q -m "not eda"   # pure Python (task loading, hashing, policy lint, reward ladder, trace checkers)
pytest -q -m eda         # tool integration: every planted fixture fools the weak TB but not formal; env.step
```

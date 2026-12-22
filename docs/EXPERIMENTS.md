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

## Exp 5 problem set — design lineages (trainee sees a middle design)

```bash
python -m gatedrtl.problems check                          # lineage schema and files (no EDA)
python -m gatedrtl.problems build --out problems/v1 --jobs 4   # inside the EDA container
```

A lineage, `tasks/<task>/lineage/<name>/lineage.yaml`, records how we made a design and how we improved it. It is
a chain of nodes from our first design to the best one we wrote, and each node gives its RTL file, author, date,
the change and why. `build` evaluates every node at every instance (task parameters, train or eval split) through
lint, sim, formal and synth. It keeps an instance only if every node is formally correct and every step improves
the lineage's objective. The start is the interior node closest to half of the chain's total progress. Outputs:

- `visible.jsonl`: what the trainee may see. Fields: the problem id, task, parameters, clock, objective, gate,
  split, the start design and its own PPA. `problem_messages` builds the prompt from it, and `problem_reward`
  scores a candidate against the start design.
- `hidden.jsonl`: the whole chain, with notes, metrics, progress and headroom. Only analysis code reads it.
- `measured.jsonl`: raw metrics records; `summary.json` lists rejected instances and the reason for each.

### problems/v1 (built 2026-10-31, pinned flow on the evaluation host)

42 problems (27 train, 15 eval) from 10 lineages; 10 further instances rejected (`summary.json` gives each reason).
Problem ids are `<task>_<instance>_<hash of the lineage id>`, so they do not name the lineage. Headroom is the
log adp ratio from the start node to our best design.

| Lineage | Chain | Problems: train / eval | Start | Headroom |
|---|---|---|---|---|
| lzc_tree | scan > blk16 > blk8 > blk4 > log tree | W16, W32 / W64, W128 | blk8 (W64+: blk16) | 2.01-3.11 |
| normalize_stagewise | shift loop > scan+shift > tree+barrel > stagewise > lookahead | W32 / W64 | scan+shift | 2.74-3.41 |
| median5_selection | bubble sort > sort4+insert > 7-comparator selection > rank | W4, W12, W16 / W24 | selection | 0.65-1.14 |
| rotl_barrel | bit loop > per-bit index > log stages | W8, W16, W32 / W64, W128 | per-bit index | 0.47-0.84 |
| sort8_network | bubble > odd-even transposition > bitonic > Batcher | W2 / W2 at 0.7 ns | odd-even transp. | 0.71-0.73 |
| sort4_network | bubble > 5-comparator > rank sort | W6, W8, W10, W12 / W16, W24 | 5-comparator | 0.26-0.74 |
| max8_tree | chain > halves > all-pairs halves > tournament | W4, W8, W16, W24 / W32, W64 | halves | 0.15-0.48 |
| satadd_prefix | compare clamp > sign overflow > Kogge-Stone > Sklansky | W8, W12, W16 / W32, W64 | sign overflow (W32: KS) | 0.19-0.44 |
| mul_csa | shift-add > adder tree > Wallace | W4, W5, W6, W7 / W8 | adder tree | 0.20-0.42 |
| add_prefix | ripple > 4-bit CLA > `+` > Sklansky | W16, W32 / W64 | CLA | 0.15-0.25 |

Chains were first written in a best-guess order, then reordered or trimmed from the measured adp (each lineage.yaml
says what changed). Dropped after measurement, kept as `lineage.dropped.yaml` with the reason: gray2bin, prienc
and popcount (synthesis already maps the naive design to about the best circuit; no headroom), fir and crc32
(the formal gate times out, UNKNOWN, on re-associated arithmetic), bin2bcd (only two designs in order). mul
W>=10, sort8 W>=3 and normalize W128 are out for the same formal reason. A problem whose better designs the gate
cannot prove is unusable, because the trainee could never be rewarded for them. sort8 at W=2 is a small problem;
its two instances differ only in the clock.

### problems/v2 (built 2026-11-02, gate version 2)

54 problems (30 train, 24 eval) from 15 lineages. Changes from v1:
- The formal gate has a new opt-in method, `abc_cec` (`gatedrtl/tiers/formal_cec.py`; fir, crc32, mul and popcount
  use it). Records carry `gate_version: 2`. It brings back fir (W10 train, W12 eval) and crc32 (DW32 train, DW64
  eval), and adds mul W10 (train) and W12 (eval). Both chains were trimmed from the measured adp (each
  `lineage.yaml` header says how).
- Far-transfer eval: three tasks whose every instance is `split: eval` and whose block kind is not in training,
  rrsel (round-robin select; N16, N32), therm2bin (thermometer to binary with an error flag; N31, N63, N127) and
  mod3 (W48, W64).
- sort8's eval instance is dropped: its start design was identical to the training instance's.
- Problem prompts carry a `## Scoring` section (`problems.scoring_text`): how adp is computed, the start design's
  numbers, and that any latency the spec allows is accepted and not scored.

## Exp 5 Stage B0 — model ladder (sampling only)

```bash
MODELS="Qwen/Qwen3-8B Qwen/Qwen3-14B Qwen/Qwen3-30B-A3B Qwen/Qwen3-32B" JOBS=14 \
    bash experiments/pod_exp5b0.sh > build/pod_exp5b0.log 2>&1       # one H200 pod
python experiments/problem_sampling.py gen --model deepseek-reasoner --n 8 --max-tokens 65536 \
    --out results/raw/exp5b0/deepseek64k                               # API ceiling
python experiments/problem_sampling.py score --out results/raw/exp5b0/deepseek64k
```

A sample is a success if formal is PROVEN, synthesis succeeds and log adp improves on the start design by at least
0.02.

## Exp 5 analysis

```bash
python experiments/analyze_exp5.py --arm base='runs/ei_s*/r0_eval.jsonl' --arm ei='runs/ei_s*/r3_eval.jsonl' \
    --arm sft3f='runs/sft3f_s*/eval.jsonl' --primary ei,base --secondary ei,sft3f \
    --md results/exp5_eval.md --json results/exp5_eval.json     # --split train|eval|all, --seed-regex 'ei_s(\d+)'
```

Per arm and group (train / near transfer / far transfer / lineage): success, same-latency success, PROVEN, UNKNOWN,
cut-off, tokens. H5a: one-sided permutation test of the pooled success count with labels shuffled within each
(problem, seed) stratum (exact null reported as a check), per seed, and an exact sign test on problems solved.
Secondary tests (other pairs, best-gain Wilcoxon, far transfer) are Holm-adjusted as one family; memorization
(success PPA equals a hidden lineage node's, gain above headroom) and a token-matched view are descriptive.

## Exp 5 Stage D — expert iteration, 3 seeds (pre-registered; `results/exp5_stageD.md`)

One community A100 80GB pod per seed, inside `gatedrtl-rl` (see "Running on a GPU pod" below):

```bash
SEEDS=1 JOBS=30 bash experiments/pod_exp5_d.sh > build/pod_exp5_d.log 2>&1     # SEEDS=2, SEEDS=3 on the other pods
```

`pod_exp5_d.sh` runs `pod_exp5_ei.sh` with the frozen settings (problems `problems/v2/visible_d.jsonl`, 3 rounds,
4 train / 16 eval samples per problem, cap 4, at most 2 re-pipelined examples per problem, 3 epochs, eval at rounds
0 and 3). Raw runs: the evaluation host `results/raw/exp5_stageD/s{1,2,3}.tgz` (each holds `runs/ei_s<seed>/`). Analysis, after
extracting the three archives into `$SD/s1`, `$SD/s2`, `$SD/s3`:

```bash
python experiments/analyze_exp5.py --arm "base=$SD/s*/runs/ei_s*/r0_eval.jsonl" --arm "ei=$SD/s*/runs/ei_s*/r3_eval.jsonl" \
    --primary ei,base --problems problems/v2/visible.jsonl --hidden problems/v2/hidden.jsonl --split eval \
    --n-perm 20000 --md results/exp5_eval.md --json results/exp5_eval.json
```

## Exp 5 evolve arm — mutation search on the eval starts (descriptive)

CPU only, on the evaluation host:

```bash
for s in 1 2 3; do
  docker compose -f docker/compose.yaml run --rm -e PYTHONPATH=/work flow python experiments/search_control.py \
      --split eval --evals 16 --seed $s --jobs 3 --out results/raw/exp5_evolve/s$s
done
```

16 evaluated children per (problem, seed), the same budget as 16 LLM samples. `<out>/improvements.jsonl` lists the
verified improvements (same `score()` as the LLM arms). Summary in `results/exp6.md`.

## Exp 6 — distillation from a formally verified teacher (pre-registered; `results/exp6.md`)

Training data (already built: `data/exp6_distill.jsonl`, 86 rows, md5 `2af850e24c610a5f55c0ecaef198260b`):

```bash
python experiments/ei_data.py results/raw/exp5b0/deepseek64k.jsonl --cap 4 --max-repipe 2 --out data/exp6_distill.jsonl
```

One community A100 80GB pod (32 vCPU; about 1.5 h, about $2.20):

```bash
mkdir -p runs/x6 && cp data/exp6_distill.jsonl runs/x6/data_ds.jsonl
DATA=runs/x6/data_ds.jsonl JOBS=30 bash experiments/pod_exp6.sh > build/pod_exp6.log 2>&1
```

Raw runs: the evaluation host `results/raw/exp6/exp6_runs.tgz` (holds `runs/x6/{base,student}_s{1,2,3}/`). The `base_on` arm is
Stage D's round-0 eval. Analysis, with `$F` the extracted `runs/x6` and `$SD` as above:

```bash
python experiments/analyze_exp5.py --arm "student=$F/student_s*/eval.jsonl" --arm "base_off=$F/base_s*/eval.jsonl" \
    --arm "base_on=$SD/s*/runs/ei_s*/r0_eval.jsonl" --primary student,base_off --secondary student,base_on \
    --seed-regex '_s(\d+)' --n-perm 20000 --md results/exp6_eval.md --json results/exp6_eval.json
```

## Running on a GPU pod

The pod scripts assume the repo at `/workspace/gatedrtl` inside `gatedrtl-rl:latest` (CUDA 13.0 host:
create pods with `minCudaVersion 13.0`; `docs/RL_HARNESS.md`). The steps used for Exp 5-6 (the helper scripts that
automated them lived in a scratch folder and are not in the repo):

1. Create the pod (Runpod, community A100 80GB for 14B work), with the image above, enough container disk for the model
   weights and merged checkpoints, and your SSH key. Wait for the container to report running, then check `nvidia-smi` over SSH.
2. Copy the repo in without `runs/`, `build/` and `results/raw/`: e.g. `tar czf - --exclude=runs --exclude=build
   --exclude=results/raw gatedrtl | ssh <pod> 'tar xzf - -C /workspace'`. Runpod's `ssh.runpod.io` proxy has no
   scp; pipe a tar (base64-encoded if the proxy mangles binary) through `ssh` instead.
3. Start the script in `tmux` on the pod, with `JOBS` set explicitly: `nproc` reports the host's CPUs, not the
   pod's.
4. Pull results back the same way (a tar of `runs/...`), check its md5 on both ends, and archive it under
   `results/raw/` on the evaluation host before deleting the pod.

## Tests

```bash
pytest -q -m "not eda"   # pure Python (task loading, hashing, policy lint, reward ladder, trace checkers)
pytest -q -m eda         # tool integration: every planted fixture fools the weak TB but not formal; env.step
```

## Exp 7 and 7b

From the repository root inside the flow image, run the CPU checks with a fresh audit path.

```bash
export PYTHONPATH=$PWD
pytest -q tests/test_exp7.py tests/test_exp7b.py tests/test_fsm.py tests/test_replay_exp7.py
python -m experiments.fsm_oracle
python -m experiments.fsm_audit results/raw/exp7_cpu/repeat.jsonl --jobs 2
python -m experiments.fsm_audit results/raw/exp7_cpu/repeat.jsonl --report
python -m experiments.fsm_shortcuts
```

For inference, use the RL image and the fixed model revision. Check tool discovery in the
sampling shell. Keep the original responses for a replay if scoring fails.

```bash
export PYTHONPATH=$PWD VLLM_USE_FLASHINFER_SAMPLER=0
export PATH=/opt/venv/bin:/opt/oss-cad-suite/bin:$PATH
PY=/opt/rl/bin/python
"$PY" -c 'from gatedrtl.rl.fsm import MODEL, REVISION; from huggingface_hub import snapshot_download; snapshot_download(MODEL, revision=REVISION)'
"$PY" -c 'from gatedrtl.fsm import Detector; from gatedrtl.rl.fsm import score; t=Detector("101"); assert score(t,t.example())["status"]=="PROVEN"'
mkdir -p results/raw/exp7_pilot
"$PY" -m experiments.exp7 sample results/raw/exp7_pilot/draws.jsonl --jobs 6
"$PY" -m experiments.exp7 pilot results/raw/exp7_pilot/draws.jsonl
```

The [paired study](EXP7B.md) uses the same tools and model snapshot with a separate
manifest and sampler. Neither calibration reads held-out model responses.

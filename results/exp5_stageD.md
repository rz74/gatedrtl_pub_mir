# Exp 5 Stage D — expert iteration on Qwen3-14B: negative result

Pre-registered in `docs/PREREG.md` (Exp 5 design, frozen 2026-11-02 22:55 EST). Run 2026-11-03 on three community
A100 80GB pods (one per seed), about $37. Full analysis: `results/exp5_eval.md` (`results/exp5_eval.json`), produced
by `experiments/analyze_exp5.py` from the per-seed `r0_eval.jsonl` (`base`) and `r3_eval.jsonl` (`ei`). Raw runs:
the evaluation host `results/raw/exp5_stageD/s{1,2,3}.tgz`.

## Result

**H5a is not supported: three rounds of expert iteration made Qwen3-14B slightly worse at the task.**

| near transfer (17 problems x 16 samples per seed) | base | ei |
|---|---|---|
| success, seed 1 / 2 / 3 | 70 / 72 / 76 | 58 / 71 / 64 |
| success, pooled | 218/816 (26.7%) | 193/816 (23.7%) |
| same-latency success | 87 | 76 |
| (problem, seed) units solved | 38/51 | 34/51 |
| formal PROVEN | 46.3% | 42.9% |
| cut at the token budget | 0.9% | 3.1% |

- H5a (one-sided stratified permutation, 20,000 permutations): p = 0.967. Robustness criterion (`ei` >= `base` in
  every seed) fails in all three seeds.
- Secondary, Holm-adjusted: same-latency p = 0.90; best gain per (problem, seed), Wilcoxon p = 0.99; far transfer
  20/336 vs 15/336, p = 0.23 (Holm 0.69). Far is the only direction favouring `ei`, in all 3 seeds, and is not
  significant.
- No success in either arm reproduces a hidden lineage node's metrics (no memorization signal).

## What happened during training

| seed | r0 train success | r1 | r2 | SFT examples r1 / r2 / r3 |
|---|---|---|---|---|
| 1 | 56/240 | 54/240 | 37/240 | 51 / 84 / 92 |
| 2 | 62/240 | 54/240 | 43/240 | 56 / 79 / 91 |
| 3 | 53/240 | 51/240 | 50/240 | 48 / 76 / 94 |

Each round's model was worse than the last at producing the data the next round trains on, so expert
iteration was not improving the policy it was distilling. Its outputs also ran out of token budget more often. The
likely reading is that LoRA SFT on about 50 to 90 full reasoning traces shifts style (longer, less reliable
reasoning) more than it teaches design skill. That reading is a hypothesis, not tested here.

## Not run

- Physical (ORFS) confirmation: there is no `ei` gain to confirm.
- `sft3f`: descriptive only and cannot change the conclusion. The GPU cost was not spent.
- `evolve` (mutation search on the eval starts, 16 evaluations per (problem, seed)): CPU run on the evaluation host: 6 of 72
  (problem, seed) units solved vs base 46/72; see `results/exp6.md`.

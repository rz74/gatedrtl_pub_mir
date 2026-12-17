# Exp 6: distillation from a formally verified teacher. Negative result

This experiment was pre-registered in `docs/PREREG.md` (Exp 6 design, frozen 2026-11-03 10:17 EST). It ran on 2026-11-03 on one
community A100 80GB pod (15:43-17:17 UTC, about $2.20). The full analysis is in `results/exp6_eval.md` and
`results/exp6_eval.json`, produced by `experiments/analyze_exp5.py --primary student,base_off --secondary
student,base_on --seed-regex '_s(\d+)'`. Raw runs are on the evaluation host at `results/raw/exp6/exp6_runs.tgz`.

## Result

**H6a is not supported. Fine-tuning Qwen3-14B on 86 verified DeepSeek-reasoner answers (rationale and code, no
reasoning trace) did not make it better at the task.**

| near transfer (17 problems x 16 samples x 3 seeds) | base_off | student | base_on (thinking, Stage D) |
|---|---|---|---|
| success, seed 1 / 2 / 3 | 11 / 17 / 16 | 11 / 16 / 8 | 70 / 72 / 76 |
| success, pooled | 44/816 (5.4%) | 35/816 (4.3%) | 218/816 (26.7%) |
| same-latency success | 34 | 17 | 87 |
| formal PROVEN | 21.8% | 15.9% | 46.3% |
| cut at the token budget | 0.9% | 4.9% | 0.9% |
| mean completion tokens | 780 | 882 | 9611 |

- **H6a** (one-sided stratified permutation, 20,000 permutations): p = 0.88. `student` >= `base_off` in 1 of 3 seeds.
- **Secondary tests**, Holm-adjusted:
  - `student` vs `base_on`: p = 1.
  - Same-latency: p = 0.995.
  - Far transfer: 1/336 vs 0/336, p = 0.50.
  - Best gain per (problem, seed), Wilcoxon: mean 0.33 vs 0.17, p = 0.013, Holm 0.052. This is not significant after
    correction. The student's few successes are larger, and many are re-pipelined: 12 of its 35 near successes have
    latency 3 or 4, against 1 of base_off's 44.
- **Format vs skill** (all eval problems, per seed):
  - Code was extracted from 355-367 student answers and 380-383 base answers out of 384.
  - The lint-ok rate is about the same: student 179-197, base 183-199.
  - Success given lint-ok is about the same or lower: student 0.046-0.089, base 0.059-0.093.
  - The student learned the teacher's answer style (a confident rationale, then code) but not its design skill.
- **Memorization:** 5 student and 5 base_off near successes match a hidden lineage node's metrics. Thinking off, both
  arms sometimes reproduce a known design. This is reported, not tested.

## Reading

The teacher's answers were the end of about 30k tokens of reasoning, and that reasoning was not stored. An 86-example
answer-only SFT teaches the student what a good answer looks like, not how to find one. With thinking off, the base
model is far weaker (5.4%) than with thinking on (26.7%), and imitation did not close any of that gap.

## Evolve arm (descriptive, Exp 5 pre-registration)

This is the mutation search (`experiments/search_control.py --split eval --evals 16`) with 16 evaluated children per
(problem, seed), the same budget as 16 LLM samples. It ran on the evaluation host CPU (`results/raw/exp5_evolve/s{1,2,3}`).

| arm | (problem, seed) units solved, all 24 eval problems x 3 seeds |
|---|---|
| evolve | 6/72 (10 verified improvements) |
| base_off | 23/72 |
| base_on | 46/72 |

At equal budget, the LLM proposer is far stronger than the mutation search on these starts.

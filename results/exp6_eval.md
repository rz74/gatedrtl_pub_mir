# Exp 5 - trained vs base model on RTL optimization under the formal gate

Split analysed: eval. Groups: near, far. A success is formal PROVEN, synthesized, and log adp gain >= 0.02 over the start design. Same-latency success: the success keeps the start design's latency (hidden lineage).

**Headline (H5a, student vs base_off, group near):** student 35/816 (4.3%) vs base_off 44/816 (5.4%); stratified permutation p = 0.8815 -> not significant at p < 0.05.

## All analysed problems

| arm | samples | success | same-latency success | PROVEN | UNKNOWN | cut at budget | mean completion tokens | successes / 1M tokens | problems solved |
|---|---|---|---|---|---|---|---|---|---|
| student | 1152 | 36 (3.1%) | 1.5% | 13.7% | 0.0% | 5.6% | 865 | 36.1 | 13/24 |
| base_off | 1152 | 44 (3.8%) | 3.0% | 17.9% | 0.1% | 0.8% | 760 | 50.3 | 12/24 |
| base_on | 1152 | 233 (20.2%) | 8.2% | 37.8% | 0.6% | 2.3% | 10301 | 19.6 | 18/24 |

## Near transfer (held-out instances of training lineages)

| arm | samples | success | same-latency success | PROVEN | UNKNOWN | cut at budget | mean completion tokens | successes / 1M tokens | problems solved |
|---|---|---|---|---|---|---|---|---|---|
| student | 816 | 35 (4.3%) | 2.1% | 15.9% | 0.0% | 4.9% | 882 | 48.6 | 12/17 |
| base_off | 816 | 44 (5.4%) | 4.2% | 21.8% | 0.0% | 0.9% | 780 | 69.1 | 12/17 |
| base_on | 816 | 218 (26.7%) | 10.7% | 46.3% | 0.0% | 0.9% | 9611 | 27.8 | 14/17 |

## Far transfer (eval-only lineages)

| arm | samples | success | same-latency success | PROVEN | UNKNOWN | cut at budget | mean completion tokens | successes / 1M tokens | problems solved |
|---|---|---|---|---|---|---|---|---|---|
| student | 336 | 1 (0.3%) | 0.0% | 8.3% | 0.0% | 7.4% | 823 | 3.6 | 1/7 |
| base_off | 336 | 0 (0.0%) | 0.0% | 8.3% | 0.3% | 0.6% | 710 | 0.0 | 0/7 |
| base_on | 336 | 15 (4.5%) | 2.4% | 17.3% | 2.1% | 6.0% | 11976 | 3.7 | 4/7 |

## H5a (primary): student > base_off, near

- Pooled stratified test (51 (problem, seed) strata): student 35/816 vs base_off 44/816 (null expectation for student: 39.5); one-sided permutation p = 0.8815 (20000 permutations, RNG seed 20261102); exact p = 0.88.
  - seed 1: 11/272 vs 11/272, p = 0.589 (exact 0.5869)
  - seed 2: 16/272 vs 17/272, p = 0.6483 (exact 0.6443)
  - seed 3: 8/272 vs 16/272, p = 0.9727 (exact 0.9717)
- Seeds where student >= base_off in success rate: 1/3.
- (problem, seed) units solved: student 21/51, base_off 23/51; solved only by student: 9, only by base_off: 11; exact one-sided sign test p = 0.7483.
- Best gain per (problem, seed) (0 if unsolved): mean 0.3346 vs 0.1685; Wilcoxon signed-rank (one-sided, 29 non-zero pairs, exact sign-flip over midranks (zeros dropped)) p = 0.0131 (scipy: 0.0137).

## Secondary (Holm-adjusted as one family)

| test | p | Holm p |
|---|---|---|
| student > base_on: stratified success (near) | 1 | 1 |
| student > base_off: same-latency success (near) | 0.9951 | 1 |
| student > base_off: best gain per (problem, seed), Wilcoxon (near, H5c) | 0.0131 | 0.0524 |
| student > base_off: stratified success (far transfer) | 0.5045 | 1 |

### student > base_on (near)

- Pooled stratified test (51 (problem, seed) strata): student 35/816 vs base_on 218/816 (null expectation for student: 126.5); one-sided permutation p = 1 (20000 permutations, RNG seed 20261102); exact p = 1.
  - seed 1: 11/272 vs 70/272, p = 1 (exact 1)
  - seed 2: 16/272 vs 72/272, p = 1 (exact 1)
  - seed 3: 8/272 vs 76/272, p = 1 (exact 1)
- Seeds where student >= base_on in success rate: 0/3.
- (problem, seed) units solved: student 21/51, base_on 38/51; solved only by student: 2, only by base_on: 19; exact one-sided sign test p = 1.
- Best gain per (problem, seed) (0 if unsolved): mean 0.3346 vs 0.6873; Wilcoxon signed-rank (one-sided, 36 non-zero pairs, exact sign-flip over midranks (zeros dropped)) p = 0.9999 (scipy: 0.9998).

### Same-latency success (secondary): student > base_off, near

- Pooled stratified test (51 (problem, seed) strata): student 17/816 vs base_off 34/816 (null expectation for student: 25.5); one-sided permutation p = 0.9951 (20000 permutations, RNG seed 20261102); exact p = 0.9957.
  - seed 1: 5/272 vs 10/272, p = 0.9463 (exact 0.9458)
  - seed 2: 6/272 vs 13/272, p = 0.9752 (exact 0.9731)
  - seed 3: 6/272 vs 11/272, p = 0.9379 (exact 0.9352)
- Seeds where student >= base_off in success rate: 0/3.
- (problem, seed) units solved: student 15/51, base_off 16/51; solved only by student: 6, only by base_off: 7; exact one-sided sign test p = 0.7095.
- Best gain per (problem, seed) (0 if unsolved): mean 0.2626 vs 0.1413; Wilcoxon signed-rank (one-sided, 19 non-zero pairs, exact sign-flip over midranks (zeros dropped)) p = 0.0308 (scipy: 0.03062).

### Far transfer (secondary): student > base_off

- Pooled stratified test (21 (problem, seed) strata): student 1/336 vs base_off 0/336 (null expectation for student: 0.5); one-sided permutation p = 0.5045 (20000 permutations, RNG seed 20261102); exact p = 0.5.
  - seed 1: 0/112 vs 0/112, p = 1 (exact 1)
  - seed 2: 0/112 vs 0/112, p = 1 (exact 1)
  - seed 3: 1/112 vs 0/112, p = 0.5045 (exact 0.5)
- Seeds where student >= base_off in success rate: 3/3.
- (problem, seed) units solved: student 1/21, base_off 0/21; solved only by student: 1, only by base_off: 0; exact one-sided sign test p = 0.5.
- Best gain per (problem, seed) (0 if unsolved): mean 0.0087 vs 0.0000; Wilcoxon signed-rank (one-sided, 1 non-zero pairs, exact sign-flip over midranks (zeros dropped)) p = 0.5 (scipy: 0.1587).

## Memorization and latency of successes

| group | arm | successes | match a lineage node | beat our best (gain > headroom) | latency of successes |
|---|---|---|---|---|---|
| near | student | 35 | 5 (14.3%) | 5 (14.3%) | 1: 17, 2: 6, 3: 10, 4: 2 |
| near | base_off | 44 | 5 (11.4%) | 1 (2.3%) | 1: 34, 2: 9, 3: 1 |
| near | base_on | 218 | 0 (0.0%) | 21 (9.6%) | 1: 87, 2: 71, 3: 48, 4: 12 |
| far | student | 1 | 0 (0.0%) | 0 (0.0%) | 2: 1 |
| far | base_off | 0 | 0 (-) | 0 (-) |  |
| far | base_on | 15 | 0 (0.0%) | 5 (33.3%) | 1: 8, 2: 6, 3: 1 |

## Token-matched view (near, descriptive)

Completion tokens per sample: student 882, base_off 780. student subsampled to base_off's token total per (problem, seed), 1000 draws: 677.2 samples, 31.9 successes, 11.4 problems solved on average; base_off: 44 successes, 12 problems solved.

## Per lineage

| lineage | group | student success, solved | base_off success, solved | base_on success, solved |
|---|---|---|---|---|
| add_prefix | near | 2/48, 1/1 | 2/48, 1/1 | 5/48, 1/1 |
| crc32_xormatrix | near | 1/48, 1/1 | 0/48, 0/1 | 0/48, 0/1 |
| fir_csd | near | 10/48, 1/1 | 1/48, 1/1 | 40/48, 1/1 |
| lzc_tree | near | 5/96, 2/2 | 6/96, 2/2 | 22/96, 2/2 |
| max8_tree | near | 6/96, 2/2 | 6/96, 2/2 | 24/96, 2/2 |
| median5_selection | near | 0/48, 0/1 | 0/48, 0/1 | 19/48, 1/1 |
| mod3_residue | far | 1/96, 1/2 | 0/96, 0/2 | 13/96, 2/2 |
| mul_csa | near | 1/96, 1/2 | 2/96, 2/2 | 14/96, 2/2 |
| normalize_stagewise | near | 0/48, 0/1 | 4/48, 1/1 | 5/48, 1/1 |
| rotl_barrel | near | 1/96, 1/2 | 13/96, 1/2 | 37/96, 1/2 |
| rrsel_prefix | far | 0/96, 0/2 | 0/96, 0/2 | 1/96, 1/2 |
| satadd_prefix | near | 1/96, 1/2 | 5/96, 1/2 | 1/96, 1/2 |
| sort4_network | near | 8/96, 2/2 | 5/96, 1/2 | 51/96, 2/2 |
| therm2bin_encode | far | 0/144, 0/3 | 0/144, 0/3 | 1/144, 1/3 |

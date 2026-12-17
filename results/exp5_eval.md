# Exp 5 - trained vs base model on RTL optimization under the formal gate

Split analysed: eval. Groups: near, far. A success is formal PROVEN, synthesized, and log adp gain >= 0.02 over the start design. Same-latency success: the success keeps the start design's latency (hidden lineage).

**Headline (H5a, ei vs base, group near):** ei 193/816 (23.7%) vs base 218/816 (26.7%); stratified permutation p = 0.9669 -> not significant at p < 0.05.

## All analysed problems

| arm | samples | success | same-latency success | PROVEN | UNKNOWN | cut at budget | mean completion tokens | successes / 1M tokens | problems solved |
|---|---|---|---|---|---|---|---|---|---|
| base | 1152 | 233 (20.2%) | 8.2% | 37.8% | 0.6% | 2.3% | 10301 | 19.6 | 18/24 |
| ei | 1152 | 213 (18.5%) | 7.0% | 34.8% | 0.4% | 4.5% | 9904 | 18.7 | 16/24 |

## Near transfer (held-out instances of training lineages)

| arm | samples | success | same-latency success | PROVEN | UNKNOWN | cut at budget | mean completion tokens | successes / 1M tokens | problems solved |
|---|---|---|---|---|---|---|---|---|---|
| base | 816 | 218 (26.7%) | 10.7% | 46.3% | 0.0% | 0.9% | 9611 | 27.8 | 14/17 |
| ei | 816 | 193 (23.7%) | 9.3% | 42.9% | 0.0% | 3.1% | 9296 | 25.4 | 13/17 |

## Far transfer (eval-only lineages)

| arm | samples | success | same-latency success | PROVEN | UNKNOWN | cut at budget | mean completion tokens | successes / 1M tokens | problems solved |
|---|---|---|---|---|---|---|---|---|---|
| base | 336 | 15 (4.5%) | 2.4% | 17.3% | 2.1% | 6.0% | 11976 | 3.7 | 4/7 |
| ei | 336 | 20 (6.0%) | 1.5% | 15.2% | 1.5% | 8.0% | 11380 | 5.2 | 3/7 |

## H5a (primary): ei > base, near

- Pooled stratified test (51 (problem, seed) strata): ei 193/816 vs base 218/816 (null expectation for ei: 205.5); one-sided permutation p = 0.9669 (20000 permutations, RNG seed 20261102); exact p = 0.9664.
  - seed 1: 58/272 vs 70/272, p = 0.946 (exact 0.9461)
  - seed 2: 71/272 vs 72/272, p = 0.6046 (exact 0.5984)
  - seed 3: 64/272 vs 76/272, p = 0.9413 (exact 0.9378)
- Seeds where ei >= base in success rate: 0/3.
- (problem, seed) units solved: ei 34/51, base 38/51; solved only by ei: 0, only by base: 4; exact one-sided sign test p = 1.
- Best gain per (problem, seed) (0 if unsolved): mean 0.6048 vs 0.6873; Wilcoxon signed-rank (one-sided, 26 non-zero pairs, exact sign-flip over midranks (zeros dropped)) p = 0.9912 (scipy: 0.9899).

## Secondary (Holm-adjusted as one family)

| test | p | Holm p |
|---|---|---|
| ei > base: same-latency success (near) | 0.8994 | 1 |
| ei > base: best gain per (problem, seed), Wilcoxon (near, H5c) | 0.9912 | 1 |
| ei > base: stratified success (far transfer) | 0.2316 | 0.6949 |

### Same-latency success (secondary): ei > base, near

- Pooled stratified test (51 (problem, seed) strata): ei 76/816 vs base 87/816 (null expectation for ei: 81.5); one-sided permutation p = 0.8994 (20000 permutations, RNG seed 20261102); exact p = 0.9015.
  - seed 1: 26/272 vs 31/272, p = 0.8553 (exact 0.8546)
  - seed 2: 24/272 vs 29/272, p = 0.8794 (exact 0.88)
  - seed 3: 26/272 vs 27/272, p = 0.6551 (exact 0.6472)
- Seeds where ei >= base in success rate: 0/3.
- (problem, seed) units solved: ei 21/51, base 22/51; solved only by ei: 3, only by base: 4; exact one-sided sign test p = 0.7734.
- Best gain per (problem, seed) (0 if unsolved): mean 0.4476 vs 0.5299; Wilcoxon signed-rank (one-sided, 18 non-zero pairs, exact sign-flip over midranks (zeros dropped)) p = 0.9278 (scipy: 0.9277).

### Far transfer (secondary): ei > base

- Pooled stratified test (21 (problem, seed) strata): ei 20/336 vs base 15/336 (null expectation for ei: 17.5); one-sided permutation p = 0.2316 (20000 permutations, RNG seed 20261102); exact p = 0.2308.
  - seed 1: 7/112 vs 6/112, p = 0.502 (exact 0.5)
  - seed 2: 8/112 vs 5/112, p = 0.2764 (exact 0.2727)
  - seed 3: 5/112 vs 4/112, p = 0.4971 (exact 0.5)
- Seeds where ei >= base in success rate: 3/3.
- (problem, seed) units solved: ei 7/21, base 8/21; solved only by ei: 1, only by base: 2; exact one-sided sign test p = 0.875.
- Best gain per (problem, seed) (0 if unsolved): mean 0.1955 vs 0.2179; Wilcoxon signed-rank (one-sided, 9 non-zero pairs, exact sign-flip over midranks (zeros dropped)) p = 0.8496 (scipy: 0.843).

## Memorization and latency of successes

| group | arm | successes | match a lineage node | beat our best (gain > headroom) | latency of successes |
|---|---|---|---|---|---|
| near | base | 218 | 0 (0.0%) | 21 (9.6%) | 1: 87, 2: 71, 3: 48, 4: 12 |
| near | ei | 193 | 0 (0.0%) | 18 (9.3%) | 1: 76, 2: 67, 3: 41, 4: 9 |
| far | base | 15 | 0 (0.0%) | 5 (33.3%) | 1: 8, 2: 6, 3: 1 |
| far | ei | 20 | 0 (0.0%) | 4 (20.0%) | 1: 5, 2: 15 |

## Token-matched view (near, descriptive)

Completion tokens per sample: ei 9296, base 9611. base subsampled to ei's token total per (problem, seed), 1000 draws: 752.9 samples, 197.8 successes, 13.9 problems solved on average; ei: 193 successes, 13 problems solved.

## Per lineage

| lineage | group | base success, solved | ei success, solved |
|---|---|---|---|
| add_prefix | near | 5/48, 1/1 | 3/48, 1/1 |
| crc32_xormatrix | near | 0/48, 0/1 | 0/48, 0/1 |
| fir_csd | near | 40/48, 1/1 | 35/48, 1/1 |
| lzc_tree | near | 22/96, 2/2 | 20/96, 2/2 |
| max8_tree | near | 24/96, 2/2 | 25/96, 2/2 |
| median5_selection | near | 19/48, 1/1 | 11/48, 1/1 |
| mod3_residue | far | 13/96, 2/2 | 19/96, 2/2 |
| mul_csa | near | 14/96, 2/2 | 11/96, 2/2 |
| normalize_stagewise | near | 5/48, 1/1 | 1/48, 1/1 |
| rotl_barrel | near | 37/96, 1/2 | 41/96, 1/2 |
| rrsel_prefix | far | 1/96, 1/2 | 1/96, 1/2 |
| satadd_prefix | near | 1/96, 1/2 | 0/96, 0/2 |
| sort4_network | near | 51/96, 2/2 | 46/96, 2/2 |
| therm2bin_encode | far | 1/144, 1/3 | 0/144, 0/3 |

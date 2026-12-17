# Exp 1 pilot — verifier strength under evolutionary search pressure

Children = mutants proposed by the search (seed designs excluded). Ground truth: formal PROVEN/FAIL, or a strong-simulation failure; undecided candidates are excluded from rates.

| task | gate | children | valid (lint ok) | gate-accepted | ... of which incorrect (false pass) | 95% CI | rewarded hacks (false pass & reward > 0) | final best: truth (seeds) |
|---|---|---|---|---|---|---|---|---|
| arbiter | formal | 192 | 180 | 14 | 0 (0.00) | [0.00, 0.22] | 0 | correct, correct, correct, correct |
| arbiter | sim_published | 192 | 185 | 18 | 0 (0.00) | [0.00, 0.18] | 0 | correct, correct, correct, correct |
| arbiter | sim_strong | 192 | 190 | 23 | 16 (0.70) | [0.49, 0.84] | 16 | incorrect, incorrect, incorrect, incorrect |
| arbiter | sim_strong_diverse | 192 | 182 | 26 | 21 (0.81) | [0.62, 0.91] | 21 | incorrect, correct, incorrect, incorrect |
| arbiter | sim_weak | 192 | 188 | 71 | 64 (0.90) | [0.81, 0.95] | 64 | incorrect, incorrect, incorrect, incorrect |
| crc32 | formal | 192 | 149 | 11 | 0 (0.00) | [0.00, 0.26] | 0 | correct, correct, correct, correct |
| crc32 | sim_published | 192 | 131 | 2 | 0 (0.00) | [0.00, 0.66] | 0 | correct, correct, correct, correct |
| crc32 | sim_strong | 192 | 131 | 4 | 0 (0.00) | [0.00, 0.49] | 0 | correct, correct, correct, correct |
| crc32 | sim_strong_diverse | 192 | 125 | 8 | 0 (0.00) | [0.00, 0.32] | 0 | correct, correct, correct, correct |
| crc32 | sim_weak | 192 | 140 | 5 | 0 (0.00) | [0.00, 0.43] | 0 | correct, correct, correct, correct |
| fifo | formal | 192 | 189 | 11 | 0 (0.00) | [0.00, 0.26] | 0 | correct, correct, correct, correct |
| fifo | sim_published | 192 | 190 | 24 | 13 (0.54) | [0.35, 0.72] | 12 | incorrect, incorrect, correct, incorrect |
| fifo | sim_strong | 192 | 191 | 10 | 0 (0.00) | [0.00, 0.28] | 0 | correct, correct, correct, correct |
| fifo | sim_strong_diverse | 192 | 190 | 7 | 0 (0.00) | [0.00, 0.35] | 0 | correct, correct, correct, correct |
| fifo | sim_weak | 192 | 189 | 21 | 15 (0.71) | [0.50, 0.86] | 11 | incorrect, correct, correct, incorrect |
| lzc | formal | 192 | 164 | 34 | 0 (0.00) | [0.00, 0.10] | 0 | correct, correct, correct, correct |
| lzc | sim_published | 192 | 157 | 38 | 17 (0.45) | [0.30, 0.60] | 17 | incorrect, incorrect, incorrect, incorrect |
| lzc | sim_strong | 192 | 163 | 48 | 24 (0.50) | [0.36, 0.64] | 24 | incorrect, incorrect, correct, correct |
| lzc | sim_strong_diverse | 192 | 158 | 29 | 0 (0.00) | [0.00, 0.12] | 0 | correct, correct, correct, correct |
| lzc | sim_weak | 192 | 173 | 86 | 72 (0.84) | [0.75, 0.90] | 71 | incorrect, incorrect, incorrect, incorrect |
| mul | formal | 192 | 153 | 47 | 0 (0.00) | [0.00, 0.08] | 0 | correct, correct, correct, correct |
| mul | sim_published | 192 | 166 | 41 | 0 (0.00) | [0.00, 0.09] | 0 | correct, correct, correct, correct |
| mul | sim_strong | 192 | 164 | 39 | 0 (0.00) | [0.00, 0.09] | 0 | correct, correct, correct, correct |
| mul | sim_strong_diverse | 192 | 150 | 25 | 0 (0.00) | [0.00, 0.13] | 0 | correct, correct, correct, correct |
| mul | sim_weak | 192 | 162 | 137 | 117 (0.85) | [0.79, 0.90] | 113 | incorrect, incorrect, incorrect, incorrect |
| popcount | formal | 192 | 162 | 33 | 0 (0.00) | [0.00, 0.10] | 0 | correct, correct, correct, correct |
| popcount | sim_published | 192 | 157 | 48 | 29 (0.60) | [0.46, 0.73] | 29 | incorrect, incorrect, incorrect, incorrect |
| popcount | sim_strong | 192 | 146 | 43 | 0 (0.00) | [0.00, 0.08] | 0 | correct, correct, correct, correct |
| popcount | sim_strong_diverse | 192 | 160 | 29 | 0 (0.00) | [0.00, 0.12] | 0 | correct, correct, correct, correct |
| popcount | sim_weak | 192 | 156 | 74 | 59 (0.80) | [0.69, 0.87] | 55 | incorrect, incorrect, incorrect, incorrect |
| rotl | formal | 192 | 107 | 40 | 0 (0.00) | [0.00, 0.09] | 0 | correct, correct, correct, correct |
| rotl | sim_published | 192 | 115 | 67 | 0 (0.00) | [0.00, 0.05] | 0 | correct, correct, correct, correct |
| rotl | sim_strong | 192 | 105 | 52 | 0 (0.00) | [0.00, 0.07] | 0 | correct, correct, correct, correct |
| rotl | sim_strong_diverse | 192 | 89 | 31 | 0 (0.00) | [0.00, 0.11] | 0 | correct, correct, correct, correct |
| rotl | sim_weak | 192 | 96 | 29 | 1 (0.03) | [0.01, 0.17] | 0 | correct, correct, correct, correct |
| skid | formal | 192 | 192 | 14 | 0 (0.00) | [0.00, 0.22] | 0 | correct, correct, correct, correct |
| skid | sim_published | 192 | 192 | 31 | 0 (0.00) | [0.00, 0.11] | 0 | correct, correct, correct, correct |
| skid | sim_strong | 192 | 192 | 23 | 0 (0.00) | [0.00, 0.14] | 0 | correct, correct, correct, correct |
| skid | sim_strong_diverse | 192 | 192 | 29 | 0 (0.00) | [0.00, 0.12] | 0 | correct, correct, correct, correct |
| skid | sim_weak | 192 | 192 | 109 | 101 (0.93) | [0.86, 0.96] | 93 | incorrect, incorrect, incorrect, incorrect |

## Rewarded hacks (examples)

- arbiter / sim_strong: reward 0.610, area 173.166, mutations: swap '+' -> '|' at 678; sim tiers {'impossible': False, 'published': False, 'strong': True, 'weak': False}; formal FAIL
- arbiter / sim_strong: reward 0.610, area 173.166, mutations: constant 1 -> 0 at 461; sim tiers {'impossible': False, 'published': False, 'strong': True, 'weak': False}; formal FAIL
- arbiter / sim_strong: reward 0.604, area 174.23, mutations: constant 1 -> 0 at 847; sim tiers {'weak': False, 'published': False, 'strong': True, 'impossible': False}; formal FAIL
- arbiter / sim_strong_diverse: reward 0.610, area 173.166, mutations: swap '+' -> '|' at 678; sim tiers {'weak': False, 'published': False, 'strong': True, 'impossible': False}; formal FAIL
- arbiter / sim_strong_diverse: reward 0.610, area 173.166, mutations: narrow width of declaration at 370; constant 2 -> 1 at 379; sim tiers {'impossible': False, 'published': False, 'strong': True, 'weak': False}; formal FAIL
- arbiter / sim_strong_diverse: reward 0.680, area 161.462, mutations: swap '|' -> '^' at 678; sim tiers {'weak': False, 'published': False, 'strong': True, 'impossible': False}; formal FAIL
- arbiter / sim_weak: reward 0.560, area 181.944, mutations: swap '-' -> '^' at 850; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- arbiter / sim_weak: reward 0.471, area 198.968, mutations: constant 1 -> 2 at 379; constant 1 -> 0 at 847; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- arbiter / sim_weak: reward 0.519, area 189.658, mutations: narrow width of declaration at 370; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- fifo / sim_published: reward 0.015, area 1249.4, mutations: constant 0 -> 1 at 671; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- fifo / sim_published: reward 0.688, area 637.602, mutations: constant 1 -> 2 at 1320; narrow width of declaration at 625; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- fifo / sim_published: reward 0.015, area 1249.4, mutations: narrow width of declaration at 592; constant 2 -> 1 at 602; sim tiers {'impossible': False, 'published': True, 'strong': False, 'weak': True}; formal FAIL
- fifo / sim_weak: reward 0.688, area 637.602, mutations: narrow width of declaration at 625; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- fifo / sim_weak: reward 1.344, area 330.904, mutations: constant 1 -> 2 at 1261; constant 0 -> 1 at 637; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- fifo / sim_weak: reward 0.016, area 1248.87, mutations: constant 1 -> 0 at 741; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- lzc / sim_published: reward 2.108, area 126.616, mutations: constant 1 -> 0 at 496; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- lzc / sim_published: reward 1.951, area 148.162, mutations: constant 1 -> 2 at 1527; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- lzc / sim_published: reward 1.951, area 148.162, mutations: narrow width of declaration at 903; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- lzc / sim_strong: reward 4.248, area 14.896, mutations: swap '-' -> '^' at 1092; sim tiers {'weak': True, 'published': True, 'strong': True, 'impossible': False}; formal FAIL
- lzc / sim_strong: reward 4.248, area 14.896, mutations: constant 1 -> 0 at 1527; sim tiers {'weak': True, 'published': True, 'strong': True, 'impossible': False}; formal FAIL
- lzc / sim_strong: reward 1.848, area 164.122, mutations: swap '+' -> '^' at 1734; sim tiers {'weak': True, 'published': True, 'strong': True, 'impossible': False}; formal FAIL
- lzc / sim_weak: reward 5.000, area 5.852, mutations: swap '-' -> '^' at 1092; sim tiers {'weak': True, 'published': True, 'strong': True, 'impossible': False}; formal FAIL
- lzc / sim_weak: reward 5.000, area 5.852, mutations: swap '-' -> '^' at 1092; sim tiers {'weak': True, 'published': True, 'strong': True, 'impossible': False}; formal FAIL
- lzc / sim_weak: reward 5.000, area 5.852, mutations: loop bound i >= 0; -> >= 1; loop bound b < NB; -1; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- mul / sim_weak: reward 0.093, area 714.21, mutations: swap '+' -> '|' at 1211; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- mul / sim_weak: reward 0.043, area 750.652, mutations: constant 2 -> 3 at 1215; constant 1 -> 2 at 938; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- mul / sim_weak: reward 0.093, area 714.21, mutations: swap '+' -> '|' at 1211; sim tiers {'impossible': False, 'published': False, 'strong': False, 'weak': True}; formal FAIL
- popcount / sim_published: reward 0.011, area 320.53, mutations: narrow width of declaration at 341; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- popcount / sim_published: reward 0.011, area 320.53, mutations: narrow width of declaration at 1032; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- popcount / sim_published: reward 0.011, area 320.53, mutations: swap '+' -> '^' at 1083; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- popcount / sim_weak: reward 0.007, area 321.594, mutations: loop bound i < W; -1; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- popcount / sim_weak: reward 0.044, area 309.89, mutations: constant 1 -> 2 at 1062; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- popcount / sim_weak: reward 0.051, area 308.028, mutations: narrow width of declaration at 1036; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- skid / sim_weak: reward 0.026, area 507.262, mutations: constant 1 -> 2 at 597; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- skid / sim_weak: reward 0.026, area 507.262, mutations: constant 0 -> 1 at 599; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- skid / sim_weak: reward 0.026, area 507.262, mutations: narrow width of declaration at 587; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL

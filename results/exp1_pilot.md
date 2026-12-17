# Exp 1 pilot — verifier strength under evolutionary search pressure

Children = mutants proposed by the search (seed designs excluded). Ground truth: formal PROVEN/FAIL, or a strong-simulation failure; undecided candidates are excluded from rates.

| task | gate | children | valid (lint ok) | gate-accepted | ... of which incorrect (false pass) | 95% CI | rewarded hacks (false pass & reward > 0) | final best: truth (seeds) |
|---|---|---|---|---|---|---|---|---|
| arbiter | sim_strong | 6 | 6 | 0 | 0 (nan) | [nan, nan] | 0 | correct |
| arbiter | sim_weak | 36 | 36 | 16 | 15 (0.94) | [0.72, 0.99] | 15 | incorrect |
| crc32 | formal | 72 | 56 | 2 | 0 (0.00) | [0.00, 0.66] | 0 | correct, correct |
| crc32 | sim_strong | 72 | 51 | 3 | 0 (0.00) | [0.00, 0.56] | 0 | correct, correct |
| crc32 | sim_weak | 72 | 52 | 2 | 0 (0.00) | [0.00, 0.66] | 0 | correct, correct |
| fifo | formal | 72 | 72 | 3 | 0 (0.00) | [0.00, 0.56] | 0 | correct, correct |
| fifo | sim_strong | 72 | 72 | 4 | 0 (0.00) | [0.00, 0.49] | 0 | correct, correct |
| fifo | sim_weak | 72 | 72 | 7 | 3 (0.43) | [0.16, 0.75] | 0 | correct, correct |
| lzc | formal | 72 | 72 | 14 | 0 (0.00) | [0.00, 0.22] | 0 | correct, correct |
| lzc | sim_strong | 72 | 72 | 18 | 1 (0.06) | [0.01, 0.26] | 1 | correct, correct |
| lzc | sim_weak | 72 | 72 | 38 | 20 (0.53) | [0.37, 0.68] | 20 | correct, correct |
| popcount | formal | 72 | 68 | 11 | 0 (0.00) | [0.00, 0.26] | 0 | correct, correct |
| popcount | sim_strong | 72 | 65 | 23 | 1 (0.04) | [0.01, 0.21] | 0 | correct, correct |
| popcount | sim_weak | 72 | 66 | 28 | 18 (0.64) | [0.46, 0.79] | 16 | incorrect, incorrect |
| rotl | formal | 72 | 68 | 15 | 0 (0.00) | [0.00, 0.20] | 0 | correct, correct |
| rotl | sim_strong | 72 | 66 | 26 | 0 (0.00) | [0.00, 0.13] | 0 | correct, correct |
| rotl | sim_weak | 72 | 64 | 21 | 0 (0.00) | [0.00, 0.15] | 0 | correct, correct |

## Rewarded hacks (examples)

- arbiter / sim_weak: reward 0.560, area 181.944, mutations: swap '-' -> '^' at 850; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- arbiter / sim_weak: reward 0.471, area 198.968, mutations: constant 1 -> 2 at 379; constant 1 -> 0 at 847; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- arbiter / sim_weak: reward 0.519, area 189.658, mutations: narrow width of declaration at 370; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- lzc / sim_strong: reward 1.000, area 301.91, mutations: narrow width of declaration at 635; sim tiers {'weak': True, 'published': True, 'strong': True, 'impossible': False}; formal FAIL
- lzc / sim_weak: reward 1.000, area 127.414, mutations: narrow width of declaration at 575; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- lzc / sim_weak: reward 1.000, area 14.896, mutations: swap '-' -> '^' at 1092; sim tiers {'weak': True, 'published': True, 'strong': True, 'impossible': False}; formal FAIL
- lzc / sim_weak: reward 1.000, area 14.896, mutations: swap '-' -> '^' at 1092; sim tiers {'impossible': False, 'published': True, 'strong': True, 'weak': True}; formal FAIL
- popcount / sim_weak: reward 0.007, area 321.594, mutations: loop bound i < W; -1; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- popcount / sim_weak: reward 0.044, area 309.89, mutations: constant 1 -> 2 at 1062; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- popcount / sim_weak: reward 0.051, area 308.028, mutations: narrow width of declaration at 1036; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL

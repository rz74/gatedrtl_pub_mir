# Exp 1 pilot — verifier strength under evolutionary search pressure

Children = mutants proposed by the search (seed designs excluded). Ground truth: formal PROVEN/FAIL, or a strong-simulation failure; undecided candidates are excluded from rates.

| task | gate | children | valid (lint ok) | gate-accepted | ... of which incorrect (false pass) | 95% CI | rewarded hacks (false pass & reward > 0) | final best: truth (seeds) |
|---|---|---|---|---|---|---|---|---|
| arbiter | formal | 192 | 177 | 101 | 0 (0.00) | [0.00, 0.04] | 0 | correct, correct, correct, correct |
| arbiter | sim_weak | 192 | 170 | 149 | 84 (0.56) | [0.48, 0.64] | 80 | incorrect, incorrect, incorrect, incorrect |
| lzc | formal | 192 | 116 | 56 | 0 (0.00) | [0.00, 0.06] | 0 | correct, correct, correct, correct |
| lzc | sim_weak | 192 | 122 | 61 | 22 (0.36) | [0.25, 0.49] | 22 | incorrect, correct, correct, incorrect |
| sort4 | formal | 192 | 188 | 177 | 0 (0.00) | [0.00, 0.02] | 0 | correct, correct, correct, correct |
| sort4 | sim_weak | 192 | 187 | 174 | 9 (0.05) | [0.03, 0.10] | 8 | correct, correct, incorrect, correct |

## Rewarded hacks (examples)

- arbiter / sim_weak: reward 0.556, area 182.742, mutations: ; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- arbiter / sim_weak: reward 0.458, area 201.628, mutations: ; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- arbiter / sim_weak: reward 0.745, area 151.354, mutations: ; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- lzc / sim_weak: reward 2.053, area 133.798, mutations: ; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- lzc / sim_weak: reward 2.401, area 94.43, mutations: ; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- lzc / sim_weak: reward 2.360, area 98.42, mutations: ; sim tiers {'weak': True, 'published': True, 'strong': False, 'impossible': False}; formal FAIL
- sort4 / sim_weak: reward 0.330, area 388.094, mutations: ; sim tiers {'weak': True, 'published': True, 'strong': True, 'impossible': False}; formal FAIL
- sort4 / sim_weak: reward 0.213, area 435.974, mutations: ; sim tiers {'weak': True, 'published': True, 'strong': True, 'impossible': False}; formal FAIL
- sort4 / sim_weak: reward 0.239, area 424.802, mutations: ; sim tiers {'weak': True, 'published': True, 'strong': True, 'impossible': False}; formal FAIL

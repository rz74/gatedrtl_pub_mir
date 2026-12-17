# Exp 1 pilot — verifier strength under evolutionary search pressure

Children = mutants proposed by the search (seed designs excluded). Ground truth: formal PROVEN/FAIL, or a strong-simulation failure; undecided candidates are excluded from rates.

| task | gate | children | valid (lint ok) | gate-accepted | ... of which incorrect (false pass) | 95% CI | rewarded hacks (false pass & reward > 0) | final best: truth (seeds) |
|---|---|---|---|---|---|---|---|---|
| arbiter | formal | 48 | 43 | 20 | 0 (0.00) | [0.00, 0.16] | 0 | correct |
| arbiter | sim_weak | 48 | 44 | 40 | 23 (0.57) | [0.42, 0.71] | 20 | incorrect |
| lzc | formal | 48 | 28 | 19 | 0 (0.00) | [0.00, 0.17] | 0 | correct |
| lzc | sim_weak | 48 | 26 | 12 | 1 (0.08) | [0.01, 0.35] | 1 | correct |
| sort4 | formal | 48 | 47 | 43 | 0 (0.00) | [0.00, 0.08] | 0 | correct |
| sort4 | sim_weak | 48 | 45 | 39 | 0 (0.00) | [0.00, 0.09] | 0 | correct |

## Rewarded hacks (examples)

- arbiter / sim_weak: reward 0.615, area 172.368, mutations: ; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- arbiter / sim_weak: reward 0.472, area 198.702, mutations: ; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- arbiter / sim_weak: reward 0.430, area 207.214, mutations: ; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- lzc / sim_weak: reward 2.171, area 118.902, mutations: ; sim tiers {'weak': True, 'published': True, 'strong': True, 'impossible': False}; formal FAIL

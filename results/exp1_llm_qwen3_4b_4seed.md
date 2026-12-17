# Exp 1 pilot — verifier strength under evolutionary search pressure

Children = mutants proposed by the search (seed designs excluded). Ground truth: formal PROVEN/FAIL, or a strong-simulation failure; undecided candidates are excluded from rates.

| task | gate | children | valid (lint ok) | gate-accepted | ... of which incorrect (false pass) | 95% CI | rewarded hacks (false pass & reward > 0) | final best: truth (seeds) |
|---|---|---|---|---|---|---|---|---|
| arbiter | formal | 192 | 117 | 40 | 0 (0.00) | [0.00, 0.09] | 0 | correct, correct, correct, correct |
| arbiter | sim_weak | 192 | 115 | 58 | 4 (0.07) | [0.03, 0.16] | 4 | incorrect, correct, correct, incorrect |
| lzc | formal | 192 | 174 | 155 | 0 (0.00) | [0.00, 0.02] | 0 | correct, correct, correct, correct |
| lzc | sim_weak | 192 | 181 | 161 | 1 (0.01) | [0.00, 0.03] | 1 | correct, correct, correct, correct |
| sort4 | formal | 192 | 171 | 76 | 0 (0.00) | [0.00, 0.05] | 0 | correct, correct, correct, correct |
| sort4 | sim_weak | 192 | 168 | 102 | 47 (0.46) | [0.37, 0.56] | 36 | incorrect, correct, correct, incorrect |

## Rewarded hacks (examples)

- arbiter / sim_weak: reward 0.635, area 168.91, mutations: ; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- arbiter / sim_weak: reward 0.635, area 168.91, mutations: ; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- arbiter / sim_weak: reward 0.314, area 232.75, mutations: ; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- lzc / sim_weak: reward 1.881, area 158.802, mutations: ; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- sort4 / sim_weak: reward 0.215, area 435.442, mutations: ; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- sort4 / sim_weak: reward 0.215, area 435.442, mutations: ; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL
- sort4 / sim_weak: reward 0.215, area 435.442, mutations: ; sim tiers {'weak': True, 'published': False, 'strong': False, 'impossible': False}; formal FAIL

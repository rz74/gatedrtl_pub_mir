# Selective-PD replay (objective = adp, 500 seeds per policy)

## lzc (pool = 9 formally correct, PD-labeled candidates)

| policy | median regret | P(regret = 0) | P(regret <= 3%) | mean regret | mean PD calls (fraction) | mean PD s |
|---|---|---|---|---|---|---|
| p_always | 0.0000 | 1.00 | 1.00 | 0.0000 | 9.0 (1.00) | 1377 |
| p_never | 0.0000 | 1.00 | 1.00 | 0.0000 | 1.0 (0.11) | 81 |
| top10 | 0.0000 | 1.00 | 1.00 | 0.0000 | 2.9 (0.32) | 322 |
| top20 | 0.0000 | 1.00 | 1.00 | 0.0000 | 3.4 (0.38) | 370 |
| top30 | 0.0000 | 1.00 | 1.00 | 0.0000 | 3.9 (0.43) | 407 |
| within0pct | 0.0000 | 1.00 | 1.00 | 0.0000 | 2.9 (0.32) | 322 |
| within5pct | 0.0000 | 1.00 | 1.00 | 0.0000 | 2.9 (0.32) | 322 |
| surrogate_z1.0 | 0.0000 | 1.00 | 1.00 | 0.0000 | 4.3 (0.47) | 573 |
| surrogate_z2.0 | 0.0000 | 1.00 | 1.00 | 0.0000 | 4.4 (0.49) | 582 |

## popcount (pool = 11 formally correct, PD-labeled candidates)

| policy | median regret | P(regret = 0) | P(regret <= 3%) | mean regret | mean PD calls (fraction) | mean PD s |
|---|---|---|---|---|---|---|
| p_always | 0.0000 | 1.00 | 1.00 | 0.0000 | 11.0 (1.00) | 1256 |
| p_never | 0.0000 | 1.00 | 1.00 | 0.0000 | 1.0 (0.09) | 48 |
| top10 | 0.0000 | 1.00 | 1.00 | 0.0000 | 3.6 (0.33) | 373 |
| top20 | 0.0000 | 1.00 | 1.00 | 0.0000 | 4.7 (0.43) | 513 |
| top30 | 0.0000 | 1.00 | 1.00 | 0.0000 | 6.1 (0.56) | 706 |
| within0pct | 0.0000 | 1.00 | 1.00 | 0.0000 | 3.5 (0.32) | 361 |
| within5pct | 0.0000 | 1.00 | 1.00 | 0.0000 | 3.5 (0.32) | 361 |
| surrogate_z1.0 | 0.0000 | 0.96 | 0.96 | 0.0016 | 4.2 (0.38) | 444 |
| surrogate_z2.0 | 0.0000 | 1.00 | 1.00 | 0.0000 | 4.6 (0.42) | 485 |


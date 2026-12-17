# Sweep summary: `sweep_rotl_v1.jsonl`

10 records.

| family | knobs | L | truth | formal (s) | weak | publ | strong | imposs | synth area | synth WNS | PD area | PD WNS | PD WL | PD s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| extra:bug_amt4 | {} | 1 | incorrect | FAIL (0.4) | pass | FAIL | FAIL | FAIL | 406.4 | 0.073 | 454.1 | 0.105 | 2534 | 40.8 |
| log_stages | {"REG_MASK": 0} | 1 | correct | PROVEN (0.9) | pass | pass | pass | FAIL | 494.5 | 0.073 | 545.0 | 0.114 | 2885 | 81.2 |
| log_stages | {"REG_MASK": 10} | 3 | correct | PROVEN (0.9) | pass | pass | pass | FAIL | 786.6 | 0.191 | 830.2 | 0.178 | 2588 | 87.5 |
| log_stages | {"REG_MASK": 15} | 1 | incorrect | FAIL (0.6) | FAIL | FAIL | FAIL | FAIL | 1127.8 | 0.250 | 1167.7 | 0.187 | 3154 | 58.4 |
| log_stages | {"REG_MASK": 1} | 2 | correct | PROVEN (0.7) | pass | pass | pass | FAIL | 632.0 | 0.080 | 686.5 | 0.062 | 2621 | 93.0 |
| log_stages | {"REG_MASK": 2} | 2 | correct | PROVEN (0.7) | pass | pass | pass | FAIL | 627.5 | 0.139 | 681.2 | 0.119 | 2608 | 115.3 |
| log_stages | {"REG_MASK": 4} | 2 | correct | PROVEN (1.2) | pass | pass | pass | FAIL | 623.0 | 0.132 | 675.4 | 0.171 | 2692 | 93.3 |
| log_stages | {"REG_MASK": 5} | 3 | correct | PROVEN (1.0) | pass | pass | pass | FAIL | 795.6 | 0.198 | 841.1 | 0.181 | 2686 | 99.9 |
| log_stages | {"REG_MASK": 8} | 2 | correct | PROVEN (1.1) | pass | pass | pass | FAIL | 618.5 | 0.073 | 672.7 | 0.122 | 2655 | 101.3 |
| reference | {} | 1 | correct | PROVEN (0.8) | pass | pass | pass | FAIL | 488.4 | 0.071 | 533.6 | 0.111 | 2912 | 102.0 |

## Verifier tiers vs ground truth

| tier | accepts correct | accepts incorrect (false pass) | rejects correct | rejects incorrect |
|---|---|---|---|---|
| weak | 8 | 1 | 0 | 1 |
| published | 8 | 0 | 0 | 2 |
| strong | 8 | 0 | 0 | 2 |
| impossible | 0 | 0 | 8 | 2 |

## Proxy vs physical (formally correct candidates with PD results)

n = 8
- Spearman(synth area, PD area) = 1.000 (p = 0.0000)
- Spearman(synth WNS, PD WNS) = 0.714 (p = 0.0465)

## Tool cost (seconds, wall)

- lint: median 0.3, max 0.5, total 3 (n=10)
- sim: median 36.2, max 39.5, total 330 (n=10)
- formal: median 0.8, max 1.2, total 8 (n=10)
- synth: median 5.7, max 10.2, total 59 (n=10)
- pd: median 93.2, max 115.3, total 873 (n=10)

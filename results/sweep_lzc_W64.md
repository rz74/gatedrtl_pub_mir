# Sweep summary: `sweep_lzc_W64.jsonl`

9 records.

| family | knobs | L | truth | formal (s) | weak | publ | strong | imposs | synth area | synth WNS | PD area | PD WNS | PD WL | PD s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reference | {} | 1 | correct | PROVEN (1.1) | pass | pass | pass | FAIL | 2381.8 | -8.633 | 3418.6 | -7.768 | 16345 | 349.6 |
| tree | {"BLK": 16, "PIPE": 0} | 1 | correct | PROVEN (1.0) | pass | pass | pass | FAIL | 890.8 | -1.603 | 1318.6 | -1.379 | 4884 | 203.3 |
| tree | {"BLK": 16, "PIPE": 1} | 2 | correct | PROVEN (1.1) | pass | pass | pass | FAIL | 1115.1 | -1.741 | 1641.0 | -1.479 | 5686 | 177.5 |
| tree | {"BLK": 2, "PIPE": 0} | 1 | correct | PROVEN (1.2) | pass | pass | pass | FAIL | 265.2 | 0.006 | 339.1 | 0.043 | 2499 | 81.3 |
| tree | {"BLK": 2, "PIPE": 1} | 2 | correct | PROVEN (1.3) | pass | pass | pass | FAIL | 624.3 | 0.074 | 678.3 | 0.064 | 2744 | 99.7 |
| tree | {"BLK": 4, "PIPE": 0} | 1 | correct | PROVEN (1.1) | pass | pass | pass | FAIL | 271.1 | 0.152 | 331.7 | 0.165 | 2100 | 81.4 |
| tree | {"BLK": 4, "PIPE": 1} | 2 | correct | PROVEN (1.2) | pass | pass | pass | FAIL | 490.2 | 0.133 | 537.6 | 0.122 | 2410 | 75.1 |
| tree | {"BLK": 8, "PIPE": 0} | 1 | correct | PROVEN (1.1) | pass | pass | pass | FAIL | 633.9 | -0.635 | 902.5 | -0.438 | 3632 | 157.1 |
| tree | {"BLK": 8, "PIPE": 1} | 2 | correct | PROVEN (1.3) | pass | pass | pass | FAIL | 842.4 | -0.473 | 1209.2 | -0.309 | 3689 | 152.5 |

## Verifier tiers vs ground truth

| tier | accepts correct | accepts incorrect (false pass) | rejects correct | rejects incorrect |
|---|---|---|---|---|
| weak | 9 | 0 | 0 | 0 |
| published | 9 | 0 | 0 | 0 |
| strong | 9 | 0 | 0 | 0 |
| impossible | 0 | 0 | 9 | 0 |

## Proxy vs physical (formally correct candidates with PD results)

n = 9
- Spearman(synth area, PD area) = 0.983 (p = 0.0000)
- Spearman(synth WNS, PD WNS) = 1.000 (p = 0.0000)

## Tool cost (seconds, wall)

- lint: median 0.3, max 0.4, total 3 (n=9)
- sim: median 6.7, max 7.6, total 61 (n=9)
- formal: median 1.1, max 1.3, total 10 (n=9)
- synth: median 12.3, max 86.3, total 202 (n=9)
- pd: median 152.5, max 349.6, total 1377 (n=9)

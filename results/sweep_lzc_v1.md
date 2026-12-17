# Sweep summary: `sweep_lzc_v1.jsonl`

10 records.

| family | knobs | L | truth | formal (s) | weak | publ | strong | imposs | synth area | synth WNS | PD area | PD WNS | PD WL | PD s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| extra:bug_zero | {} | 1 | incorrect | FAIL (0.8) | pass | pass | FAIL | FAIL | 931.8 | -3.544 | 1378.4 | -3.084 | 6047 | 189.6 |
| reference | {} | 1 | correct | PROVEN (0.8) | pass | pass | pass | FAIL | 1042.2 | -3.954 | 1477.4 | -3.489 | 6987 | 333.5 |
| tree | {"BLK": 16, "PIPE": 0} | 1 | correct | PROVEN (1.3) | pass | pass | pass | FAIL | 536.8 | -1.520 | 804.9 | -1.251 | 3194 | 212.2 |
| tree | {"BLK": 16, "PIPE": 1} | 2 | correct | PROVEN (2.2) | pass | pass | pass | FAIL | 578.8 | -1.659 | 869.6 | -1.382 | 3225 | 172.3 |
| tree | {"BLK": 2, "PIPE": 0} | 1 | correct | PROVEN (0.9) | pass | pass | pass | FAIL | 142.0 | 0.134 | 174.0 | 0.145 | 1184 | 90.9 |
| tree | {"BLK": 2, "PIPE": 1} | 2 | correct | PROVEN (0.9) | pass | pass | pass | FAIL | 324.3 | 0.225 | 349.3 | 0.218 | 1543 | 92.1 |
| tree | {"BLK": 4, "PIPE": 0} | 1 | correct | PROVEN (0.8) | pass | pass | pass | FAIL | 127.9 | 0.205 | 160.4 | 0.221 | 1176 | 84.8 |
| tree | {"BLK": 4, "PIPE": 1} | 2 | correct | PROVEN (1.5) | pass | pass | pass | FAIL | 264.9 | 0.292 | 296.1 | 0.290 | 1287 | 80.0 |
| tree | {"BLK": 8, "PIPE": 0} | 1 | correct | PROVEN (1.5) | pass | pass | pass | FAIL | 337.3 | -0.404 | 498.0 | -0.266 | 2176 | 180.1 |
| tree | {"BLK": 8, "PIPE": 1} | 2 | correct | PROVEN (1.3) | pass | pass | pass | FAIL | 441.8 | -0.551 | 627.0 | -0.376 | 2144 | 168.1 |

## Verifier tiers vs ground truth

| tier | accepts correct | accepts incorrect (false pass) | rejects correct | rejects incorrect |
|---|---|---|---|---|
| weak | 9 | 1 | 0 | 0 |
| published | 9 | 1 | 0 | 0 |
| strong | 9 | 0 | 0 | 1 |
| impossible | 0 | 0 | 9 | 1 |

## Proxy vs physical (formally correct candidates with PD results)

n = 9
- Spearman(synth area, PD area) = 1.000 (p = 0.0000)
- Spearman(synth WNS, PD WNS) = 0.983 (p = 0.0000)

## Tool cost (seconds, wall)

- lint: median 0.4, max 0.8, total 4 (n=10)
- sim: median 33.5, max 37.0, total 304 (n=10)
- formal: median 1.1, max 2.2, total 12 (n=10)
- synth: median 11.8, max 44.6, total 177 (n=10)
- pd: median 170.2, max 333.5, total 1604 (n=10)

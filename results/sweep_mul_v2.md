# Sweep summary: `sweep_mul_v2.jsonl`

14 records.

| family | knobs | L | truth | formal (s) | weak | publ | strong | imposs | synth area | synth WNS | PD area | PD WNS | PD WL | PD s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| extra:bug_trunc | {} | 1 | incorrect | FAIL (0.5) | pass | FAIL | FAIL | FAIL | 652.2 | -0.227 | 807.8 | -0.116 | 2692 | 83.0 |
| reference | {} | 1 | correct | PROVEN (0.5) | pass | pass | pass | FAIL | 783.6 | -0.333 | 995.1 | -0.237 | 3433 | 143.9 |
| split | {"IN_REG": 0, "PIPE": 0, "S": 3} | 1 | undecided | UNKNOWN (303.0) | pass | pass | pass | FAIL | 807.8 | -0.559 | 1029.7 | -0.387 | 3486 | 171.6 |
| split | {"IN_REG": 0, "PIPE": 0, "S": 5} | 1 | correct | PROVEN (10.0) | pass | pass | pass | FAIL | 760.8 | -0.612 | 973.8 | -0.455 | 3252 | 174.7 |
| split | {"IN_REG": 0, "PIPE": 0, "S": 7} | 1 | correct | PROVEN (0.7) | pass | pass | pass | FAIL | 773.3 | -0.364 | 1030.7 | -0.218 | 3596 | 147.7 |
| split | {"IN_REG": 0, "PIPE": 1, "S": 3} | 2 | undecided | UNKNOWN (302.4) | pass | pass | pass | FAIL | 961.6 | -0.231 | 1197.5 | -0.077 | 4012 | 153.5 |
| split | {"IN_REG": 0, "PIPE": 1, "S": 5} | 2 | correct | PROVEN (10.2) | pass | pass | pass | FAIL | 1014.3 | -0.127 | 1249.7 | -0.010 | 4137 | 150.3 |
| split | {"IN_REG": 0, "PIPE": 1, "S": 7} | 2 | correct | PROVEN (1.4) | pass | pass | pass | FAIL | 960.3 | -0.207 | 1185.6 | -0.088 | 3815 | 143.3 |
| split | {"IN_REG": 1, "PIPE": 0, "S": 3} | 2 | undecided | UNKNOWN (301.9) | pass | pass | pass | FAIL | 868.0 | -0.509 | 1023.8 | -0.387 | 3591 | 121.7 |
| split | {"IN_REG": 1, "PIPE": 0, "S": 5} | 2 | correct | PROVEN (22.3) | pass | pass | pass | FAIL | 846.9 | -0.522 | 1008.4 | -0.420 | 3355 | 107.3 |
| split | {"IN_REG": 1, "PIPE": 0, "S": 7} | 2 | correct | PROVEN (2.3) | pass | pass | pass | FAIL | 876.2 | -0.284 | 1077.8 | -0.198 | 3620 | 136.7 |
| split | {"IN_REG": 1, "PIPE": 1, "S": 3} | 3 | undecided | UNKNOWN (302.9) | pass | pass | pass | FAIL | 1052.0 | -0.158 | 1196.7 | -0.100 | 4186 | 135.1 |
| split | {"IN_REG": 1, "PIPE": 1, "S": 5} | 3 | correct | PROVEN (22.0) | pass | pass | pass | FAIL | 1060.0 | -0.018 | 1094.6 | 0.016 | 4090 | 98.3 |
| split | {"IN_REG": 1, "PIPE": 1, "S": 7} | 3 | correct | PROVEN (2.0) | pass | pass | pass | FAIL | 1056.0 | -0.134 | 1160.0 | -0.091 | 3948 | 82.4 |

## Verifier tiers vs ground truth

| tier | accepts correct | accepts incorrect (false pass) | rejects correct | rejects incorrect |
|---|---|---|---|---|
| weak | 9 | 1 | 0 | 0 |
| published | 9 | 0 | 0 | 1 |
| strong | 9 | 0 | 0 | 1 |
| impossible | 0 | 0 | 9 | 1 |

## Proxy vs physical (formally correct candidates with PD results)

n = 9
- Spearman(synth area, PD area) = 0.800 (p = 0.0096)
- Spearman(synth WNS, PD WNS) = 0.967 (p = 0.0000)

## Tool cost (seconds, wall)

- lint: median 0.3, max 0.7, total 4 (n=14)
- sim: median 10.1, max 22.6, total 178 (n=14)
- formal: median 10.1, max 303.0, total 1282 (n=14)
- synth: median 8.4, max 17.9, total 125 (n=14)
- pd: median 140.0, max 174.7, total 1849 (n=14)

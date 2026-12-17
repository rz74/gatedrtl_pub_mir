# Sweep summary: `sweep_crc32_v2.jsonl`

8 records.

| family | knobs | L | truth | formal (s) | weak | publ | strong | imposs | synth area | synth WNS | PD area | PD WNS | PD WL | PD s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| extra:bug_init | {} | 1 | incorrect | FAIL (0.9) | pass | FAIL | FAIL | FAIL | 631.8 | -0.268 | 1012.7 | -0.159 | 3549 | 91.7 |
| reference | {} | 1 | correct | PROVEN (3.8) | pass | pass | pass | FAIL | 624.0 | -0.307 | 958.7 | -0.197 | 3621 | 109.1 |
| split | {"PIPE": 0, "SPLIT": 16} | 1 | correct | PROVEN (0.8) | pass | pass | pass | FAIL | 624.0 | -0.307 | 958.7 | -0.197 | 3625 | 108.3 |
| split | {"PIPE": 0, "SPLIT": 24} | 1 | correct | PROVEN (0.9) | pass | pass | pass | FAIL | 624.0 | -0.307 | 958.7 | -0.197 | 3625 | 107.9 |
| split | {"PIPE": 0, "SPLIT": 8} | 1 | correct | PROVEN (0.8) | pass | pass | pass | FAIL | 624.0 | -0.307 | 958.7 | -0.197 | 3625 | 108.0 |
| split | {"PIPE": 1, "SPLIT": 16} | 2 | correct | PROVEN (0.8) | pass | pass | pass | FAIL | 868.5 | -0.065 | 1061.3 | -0.011 | 3597 | 69.1 |
| split | {"PIPE": 1, "SPLIT": 24} | 2 | correct | PROVEN (0.7) | pass | pass | pass | FAIL | 820.9 | -0.097 | 1025.7 | 0.004 | 3473 | 65.3 |
| split | {"PIPE": 1, "SPLIT": 8} | 2 | correct | PROVEN (0.8) | pass | pass | pass | FAIL | 890.8 | -0.106 | 1142.7 | -0.070 | 4030 | 79.5 |

## Verifier tiers vs ground truth

| tier | accepts correct | accepts incorrect (false pass) | rejects correct | rejects incorrect |
|---|---|---|---|---|
| weak | 7 | 1 | 0 | 0 |
| published | 7 | 0 | 0 | 1 |
| strong | 7 | 0 | 0 | 1 |
| impossible | 0 | 0 | 7 | 1 |

## Proxy vs physical (formally correct candidates with PD results)

n = 7
- Spearman(synth area, PD area) = 1.000 (p = 0.0000)
- Spearman(synth WNS, PD WNS) = 0.900 (p = 0.0058)

## Tool cost (seconds, wall)

- lint: median 0.2, max 0.2, total 2 (n=8)
- sim: median 6.8, max 7.6, total 53 (n=8)
- formal: median 0.8, max 3.8, total 9 (n=8)
- synth: median 5.7, max 12.7, total 50 (n=8)
- pd: median 99.8, max 109.1, total 739 (n=8)

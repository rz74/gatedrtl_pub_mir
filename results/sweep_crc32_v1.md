# Sweep summary: `sweep_crc32_v1.jsonl`

8 records.

| family | knobs | L | truth | formal (s) | weak | publ | strong | imposs | synth area | synth WNS | PD area | PD WNS | PD WL | PD s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| extra:bug_init | {} | 1 | incorrect | FAIL (1.0) | pass | FAIL | FAIL | FAIL | 631.8 | -0.268 | 1012.7 | -0.159 | 3549 | 90.6 |
| reference | {} | 1 | correct | PROVEN (3.1) | pass | pass | pass | FAIL | 624.0 | -0.307 | 958.7 | -0.197 | 3621 | 84.3 |
| split | {"PIPE": 0, "SPLIT": 16} | – | invalid | None (–) | – | – | – | – | – | – | – | – | – | – |
| split | {"PIPE": 0, "SPLIT": 24} | – | invalid | None (–) | – | – | – | – | – | – | – | – | – | – |
| split | {"PIPE": 0, "SPLIT": 8} | – | invalid | None (–) | – | – | – | – | – | – | – | – | – | – |
| split | {"PIPE": 1, "SPLIT": 16} | – | invalid | None (–) | – | – | – | – | – | – | – | – | – | – |
| split | {"PIPE": 1, "SPLIT": 24} | – | invalid | None (–) | – | – | – | – | – | – | – | – | – | – |
| split | {"PIPE": 1, "SPLIT": 8} | – | invalid | None (–) | – | – | – | – | – | – | – | – | – | – |

## Verifier tiers vs ground truth

| tier | accepts correct | accepts incorrect (false pass) | rejects correct | rejects incorrect |
|---|---|---|---|---|
| weak | 1 | 1 | 0 | 0 |
| published | 1 | 0 | 0 | 1 |
| strong | 1 | 0 | 0 | 1 |
| impossible | 0 | 0 | 1 | 1 |

## Proxy vs physical (formally correct candidates with PD results)

n = 1

## Tool cost (seconds, wall)

- lint: median 0.0, max 0.2, total 1 (n=8)
- sim: median 22.4, max 23.3, total 45 (n=2)
- formal: median 2.1, max 3.1, total 4 (n=2)
- synth: median 5.4, max 5.7, total 11 (n=2)
- pd: median 87.5, max 90.6, total 175 (n=2)

# Sweep summary: `sweep_popcount_v1.jsonl`

16 records.

| family | knobs | L | truth | formal (s) | weak | publ | strong | imposs | synth area | synth WNS | PD area | PD WNS | PD WL | PD s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| chunk_lut | {"CHUNK": 16, "PIPE": 0} | 1 | correct | PROVEN (37.2) | pass | pass | pass | FAIL | 329.3 | -0.299 | 425.6 | -0.248 | 1583 | 144.1 |
| chunk_lut | {"CHUNK": 16, "PIPE": 1} | 2 | correct | PROVEN (64.4) | pass | pass | pass | FAIL | 457.5 | 0.152 | 519.0 | 0.186 | 1746 | 81.3 |
| chunk_lut | {"CHUNK": 2, "PIPE": 0} | 1 | correct | PROVEN (9.3) | pass | pass | pass | FAIL | 324.0 | -0.325 | 428.5 | -0.272 | 1553 | 145.9 |
| chunk_lut | {"CHUNK": 2, "PIPE": 1} | 2 | correct | PROVEN (15.0) | pass | pass | pass | FAIL | 720.3 | -0.107 | 801.7 | -0.098 | 1994 | 119.7 |
| chunk_lut | {"CHUNK": 4, "PIPE": 0} | 1 | correct | PROVEN (19.8) | pass | pass | pass | FAIL | 329.3 | -0.302 | 438.6 | -0.257 | 1599 | 127.0 |
| chunk_lut | {"CHUNK": 4, "PIPE": 1} | 2 | correct | PROVEN (12.9) | pass | pass | pass | FAIL | 636.5 | 0.019 | 707.3 | 0.022 | 2082 | 111.8 |
| chunk_lut | {"CHUNK": 8, "PIPE": 0} | 1 | correct | PROVEN (19.8) | pass | pass | pass | FAIL | 329.3 | -0.299 | 425.6 | -0.248 | 1583 | 201.9 |
| chunk_lut | {"CHUNK": 8, "PIPE": 1} | 2 | correct | PROVEN (23.3) | pass | pass | pass | FAIL | 535.5 | 0.269 | 601.7 | 0.259 | 1856 | 104.8 |
| extra:bug_narrow | {} | 1 | incorrect | FAIL (3.1) | pass | pass | FAIL | FAIL | 320.5 | -0.322 | 414.2 | -0.260 | 1584 | 73.1 |
| reference | {} | 1 | correct | PROVEN (1.1) | pass | pass | pass | FAIL | 324.0 | -0.329 | 435.4 | -0.278 | 1556 | 154.5 |
| tree_pipe | {"REG_EVERY": 0} | 1 | correct | PROVEN (44.6) | pass | pass | pass | FAIL | 324.0 | -0.329 | 428.5 | -0.275 | 1568 | 218.8 |
| tree_pipe | {"REG_EVERY": 1} | 3 | incorrect | FAIL (2.3) | FAIL | FAIL | FAIL | FAIL | 1360.9 | 0.657 | 1448.9 | 0.588 | 3038 | 168.5 |
| tree_pipe | {"REG_EVERY": 2} | 3 | correct | PROVEN (239.9) | pass | pass | pass | FAIL | 803.1 | 0.437 | 876.7 | 0.427 | 2136 | 257.4 |
| tree_pipe | {"REG_EVERY": 3} | 2 | undecided | UNKNOWN (302.2) | pass | pass | pass | FAIL | 583.1 | 0.234 | 648.5 | 0.222 | 1970 | 107.2 |
| tree_pipe | {"REG_EVERY": 4} | 2 | undecided | UNKNOWN (302.1) | pass | pass | pass | FAIL | 489.2 | 0.161 | 546.6 | 0.200 | 1809 | 81.1 |
| tree_pipe | {"REG_EVERY": 5} | 2 | correct | PROVEN (174.3) | pass | pass | pass | FAIL | 401.7 | -0.099 | 504.3 | -0.049 | 1654 | 160.1 |

## Verifier tiers vs ground truth

| tier | accepts correct | accepts incorrect (false pass) | rejects correct | rejects incorrect |
|---|---|---|---|---|
| weak | 12 | 1 | 0 | 1 |
| published | 12 | 1 | 0 | 1 |
| strong | 12 | 0 | 0 | 2 |
| impossible | 0 | 0 | 12 | 2 |

## Proxy vs physical (formally correct candidates with PD results)

n = 12
- Spearman(synth area, PD area) = 0.861 (p = 0.0003)
- Spearman(synth WNS, PD WNS) = 0.998 (p = 0.0000)

## Tool cost (seconds, wall)

- lint: median 0.5, max 1.6, total 9 (n=16)
- sim: median 28.2, max 36.9, total 450 (n=16)
- formal: median 21.6, max 302.2, total 1271 (n=16)
- synth: median 8.7, max 11.9, total 134 (n=16)
- pd: median 135.5, max 257.4, total 2257 (n=16)

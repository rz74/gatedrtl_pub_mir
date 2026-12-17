# Sweep summary: `sweep_popcount_W128.jsonl`

15 records.

| family | knobs | L | truth | formal (s) | weak | publ | strong | imposs | synth area | synth WNS | PD area | PD WNS | PD WL | PD s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| chunk_lut | {"CHUNK": 16, "PIPE": 0} | 1 | correct | PROVEN (27.0) | pass | pass | pass | FAIL | 627.2 | -0.560 | 776.7 | -0.507 | 2856 | 80.2 |
| chunk_lut | {"CHUNK": 16, "PIPE": 1} | 2 | correct | PROVEN (30.4) | pass | pass | pass | FAIL | 899.9 | 0.152 | 1017.5 | 0.194 | 2818 | 48.0 |
| chunk_lut | {"CHUNK": 2, "PIPE": 0} | 1 | correct | PROVEN (6.6) | pass | pass | pass | FAIL | 627.2 | -0.560 | 792.9 | -0.506 | 2882 | 149.7 |
| chunk_lut | {"CHUNK": 2, "PIPE": 1} | 2 | correct | PROVEN (10.8) | pass | pass | pass | FAIL | 1419.6 | -0.358 | 1573.1 | -0.330 | 4530 | 130.7 |
| chunk_lut | {"CHUNK": 4, "PIPE": 0} | 1 | correct | PROVEN (3.2) | pass | pass | pass | FAIL | 627.2 | -0.560 | 778.3 | -0.511 | 2820 | 114.5 |
| chunk_lut | {"CHUNK": 4, "PIPE": 1} | 2 | correct | PROVEN (3.5) | pass | pass | pass | FAIL | 1286.6 | -0.241 | 1440.7 | -0.213 | 3965 | 88.5 |
| chunk_lut | {"CHUNK": 8, "PIPE": 0} | 1 | correct | PROVEN (8.0) | pass | pass | pass | FAIL | 627.2 | -0.560 | 786.3 | -0.508 | 2821 | 104.0 |
| chunk_lut | {"CHUNK": 8, "PIPE": 1} | 2 | correct | PROVEN (6.2) | pass | pass | pass | FAIL | 1087.1 | -0.016 | 1214.6 | 0.014 | 3443 | 70.2 |
| reference | {} | 1 | correct | PROVEN (0.9) | pass | pass | pass | FAIL | 627.2 | -0.560 | 765.0 | -0.510 | 2794 | 233.4 |
| tree_pipe | {"REG_EVERY": 0} | 1 | undecided | UNKNOWN (302.8) | pass | pass | pass | FAIL | 627.2 | -0.560 | 767.7 | -0.510 | 2814 | 159.3 |
| tree_pipe | {"REG_EVERY": 1} | 4 | incorrect | FAIL (2.2) | FAIL | FAIL | FAIL | FAIL | 2818.3 | 0.635 | 3028.9 | 0.560 | 7253 | 294.4 |
| tree_pipe | {"REG_EVERY": 2} | 4 | undecided | UNKNOWN (302.7) | pass | pass | pass | FAIL | 1690.4 | 0.441 | 1826.4 | 0.429 | 4879 | 142.9 |
| tree_pipe | {"REG_EVERY": 3} | 3 | undecided | UNKNOWN (301.6) | pass | pass | pass | FAIL | 1249.1 | 0.291 | 1370.4 | 0.272 | 3849 | 90.1 |
| tree_pipe | {"REG_EVERY": 4} | 2 | correct | PROVEN (29.4) | pass | pass | pass | FAIL | 956.0 | 0.161 | 1068.8 | 0.204 | 2937 | 114.7 |
| tree_pipe | {"REG_EVERY": 5} | 2 | correct | PROVEN (136.8) | pass | pass | pass | FAIL | 824.1 | -0.094 | 1050.2 | -0.042 | 2772 | 122.4 |

## Verifier tiers vs ground truth

| tier | accepts correct | accepts incorrect (false pass) | rejects correct | rejects incorrect |
|---|---|---|---|---|
| weak | 11 | 0 | 0 | 1 |
| published | 11 | 0 | 0 | 1 |
| strong | 11 | 0 | 0 | 1 |
| impossible | 0 | 0 | 11 | 1 |

## Proxy vs physical (formally correct candidates with PD results)

n = 11
- Spearman(synth area, PD area) = 0.944 (p = 0.0000)
- Spearman(synth WNS, PD WNS) = 0.953 (p = 0.0000)

## Tool cost (seconds, wall)

- lint: median 0.5, max 2.8, total 12 (n=15)
- sim: median 11.6, max 30.5, total 183 (n=15)
- formal: median 10.8, max 302.8, total 1172 (n=15)
- synth: median 5.4, max 12.6, total 94 (n=15)
- pd: median 114.7, max 294.4, total 1943 (n=15)

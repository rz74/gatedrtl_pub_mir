# Sweep summary: `sweep_fifo_v2.jsonl`

5 records.

| family | knobs | L | truth | formal (s) | weak | publ | strong | imposs | synth area | synth WNS | PD area | PD WNS | PD WL | PD s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| extra:bug_cap | {} | – | incorrect | FAIL (1.0) | pass | pass | FAIL | FAIL | 1227.9 | 0.106 | 1229.2 | 0.011 | 4909 | 105.7 |
| extra:bug_noready | {} | – | incorrect | FAIL (0.8) | pass | FAIL | FAIL | FAIL | 1216.7 | 0.106 | 1249.4 | 0.011 | 4949 | 68.6 |
| outreg | {} | – | correct | BOUNDED_PASS (87.9) | pass | pass | pass | FAIL | 1340.6 | 0.157 | 1332.7 | 0.045 | 5400 | 104.9 |
| ptrwrap | {} | – | correct | BOUNDED_PASS (17.5) | pass | pass | pass | FAIL | 1235.6 | 0.106 | 1240.1 | 0.014 | 4960 | 98.3 |
| reference | {} | – | correct | BOUNDED_PASS (151.7) | pass | pass | pass | FAIL | 1268.8 | 0.084 | 1315.6 | -0.003 | 4992 | 143.3 |

## Verifier tiers vs ground truth

| tier | accepts correct | accepts incorrect (false pass) | rejects correct | rejects incorrect |
|---|---|---|---|---|
| weak | 3 | 2 | 0 | 0 |
| published | 3 | 1 | 0 | 1 |
| strong | 3 | 0 | 0 | 2 |
| impossible | 0 | 0 | 3 | 2 |

## Proxy vs physical (formally correct candidates with PD results)

n = 3
- Spearman(synth area, PD area) = 1.000 (p = 0.0000)
- Spearman(synth WNS, PD WNS) = 1.000 (p = 0.0000)

## Tool cost (seconds, wall)

- lint: median 0.2, max 0.2, total 1 (n=5)
- sim: median 4.8, max 5.3, total 24 (n=5)
- formal: median 17.5, max 151.7, total 259 (n=5)
- synth: median 3.7, max 5.3, total 19 (n=5)
- pd: median 104.9, max 143.3, total 521 (n=5)

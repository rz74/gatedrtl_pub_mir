# Sweep summary: `sweep_arbiter_v2.jsonl`

3 records.

| family | knobs | L | truth | formal (s) | weak | publ | strong | imposs | synth area | synth WNS | PD area | PD WNS | PD WL | PD s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| extra:bug_fixed | {} | – | incorrect | FAIL (0.7) | pass | FAIL | FAIL | FAIL | 37.5 | 0.127 | 49.5 | 0.060 | 373 | 36.0 |
| mask | {} | – | correct | BOUNDED_PASS (1.0) | pass | pass | pass | FAIL | 225.8 | -0.262 | 324.3 | -0.100 | 1777 | 62.9 |
| reference | {} | – | correct | BOUNDED_PASS (1.9) | pass | pass | pass | FAIL | 318.7 | -0.421 | 419.2 | -0.388 | 1944 | 81.3 |

## Verifier tiers vs ground truth

| tier | accepts correct | accepts incorrect (false pass) | rejects correct | rejects incorrect |
|---|---|---|---|---|
| weak | 2 | 1 | 0 | 0 |
| published | 2 | 0 | 0 | 1 |
| strong | 2 | 0 | 0 | 1 |
| impossible | 0 | 0 | 2 | 1 |

## Proxy vs physical (formally correct candidates with PD results)

n = 2

## Tool cost (seconds, wall)

- lint: median 0.1, max 0.1, total 0 (n=3)
- sim: median 3.3, max 3.4, total 9 (n=3)
- formal: median 1.0, max 1.9, total 4 (n=3)
- synth: median 3.0, max 3.2, total 9 (n=3)
- pd: median 62.9, max 81.3, total 180 (n=3)

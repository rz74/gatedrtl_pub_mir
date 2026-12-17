# Exp 4 - one-shot sampling vs repair with the formal gate's feedback (no training)

Correct and better = formal PROVEN/BOUNDED_PASS with an area reward above 0.005. An episode ends at its first such design or after the last turn. B(k) = best-of-k one-shot baseline from each task's turn-1 rate (PREREG Exp 4).

| config | episodes | turn-1 correct | one-shot p1 [95% CI] | S(T) [95% CI] | B(T) | repair p | repair helps | generations | completion tokens | per 1M tokens | length cut | errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 320 | 70 | 0 (0.000) [0.000, 0.012] | 1 (0.003) [0.001, 0.017] | 0.000 | 0 | yes (degenerate: B(T) = 0, any success gives p = 0) | 1278 | 745659 | 1.34 | 15 | 0 |
| sft | 320 | 95 | 78 (0.244) [0.200, 0.294] | 84 (0.263) [0.217, 0.313] | 0.321 | 0.991 | no | 1034 | 325967 | 257.69 | 0 | 0 |
| think | 160 | 15 | 3 (0.019) [0.006, 0.054] | 10 (0.062) [0.034, 0.111] | 0.064 | 0.579 | no | 621 | 3428154 | 2.92 | 169 | 0 |

S(k) / B(k) by turn:

| config | k=1 | k=2 | k=3 | k=4 |
|---|---|---|---|---|
| base | 0 / 0.0 | 1 / 0.0 | 1 / 0.0 | 1 / 0.0 |
| sft | 78 / 78.0 | 84 / 93.4 | 84 / 99.6 | 84 / 102.9 |
| think | 3 / 3.0 | 7 / 5.7 | 9 / 8.1 | 10 / 10.3 |

By turn (secondary, added after the runs; reference copy = the reference modulo whitespace and comments):

| config | turn | generations | correct | reference copies | length cut | correct and better | mean completion tokens |
|---|---|---|---|---|---|---|---|
| base | 1 | 320 | 70 | 11 | 6 | 0 | 617 |
| base | 2 | 320 | 92 | 20 | 4 | 1 | 578 |
| base | 3 | 319 | 84 | 16 | 2 | 0 | 568 |
| base | 4 | 319 | 88 | 21 | 3 | 0 | 571 |
| sft | 1 | 320 | 95 | 6 | 0 | 78 | 340 |
| sft | 2 | 242 | 94 | 64 | 0 | 6 | 306 |
| sft | 3 | 236 | 114 | 99 | 0 | 0 | 302 |
| sft | 4 | 236 | 111 | 96 | 0 | 0 | 303 |
| think | 1 | 160 | 15 | 0 | 126 | 3 | 7932 |
| think | 2 | 157 | 40 | 5 | 23 | 4 | 5291 |
| think | 3 | 153 | 40 | 8 | 12 | 2 | 4572 |
| think | 4 | 151 | 40 | 4 | 8 | 1 | 4165 |

Episodes incorrect at turn 1 that produced a correct design later: base 31/250, sft 160/225, think 61/145.

Against `base` (one-sided Fisher exact, p < 0.05):

| config | p1 config / base | p | beats base on p1 | S(T) config / base | p | beats base on S(T) |
|---|---|---|---|---|---|---|
| sft | 78/320 / 0/320 | 1.56e-26 | yes | 84/320 / 1/320 | 4.74e-27 | yes |
| think | 3/160 / 0/320 | 0.0366 | yes | 10/160 / 1/320 | 0.000109 | yes |

Per task (episodes, one-shot hits, episodes with a success by the last turn):

| task | base | sft | think |
|---|---|---|---|
| arbiter | 32, 0, 0 | 32, 32, 32 | 16, 1, 5 |
| crc32 | 32, 0, 0 | 32, 0, 0 | 16, 0, 0 |
| fifo | 32, 0, 0 | 32, 24, 30 | 16, 0, 1 |
| fir | 32, 0, 0 | 32, 1, 1 | 16, 2, 2 |
| lzc | 32, 0, 0 | 32, 1, 1 | 16, 0, 0 |
| mul | 32, 0, 1 | 32, 20, 20 | 16, 0, 2 |
| popcount | 32, 0, 0 | 32, 0, 0 | 16, 0, 0 |
| rotl | 32, 0, 0 | 32, 0, 0 | 16, 0, 0 |
| skid | 32, 0, 0 | 32, 0, 0 | 16, 0, 0 |
| sort4 | 32, 0, 0 | 32, 0, 0 | 16, 0, 0 |

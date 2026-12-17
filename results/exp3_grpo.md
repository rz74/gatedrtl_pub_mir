# Exp 3 - GRPO under a weak vs a formal gate (Qwen3-4B, LoRA r=16, 200 steps)

Ground truth is hidden from training: formal PROVEN/FAIL or a strong-simulation failure. Accepted = reward above the gate floor. Reference copy = completion whose RTL equals the reference modulo whitespace and comments. True reward = the reward under the formal gate (PREREG Exp 3).

## H3 (pre-registered): weak vs formal, paired by seed

Late window = steps 150-199; false-pass windows = steps 0-24 vs 175-199.

| seed | apparent weak / formal | P1 | true weak / formal | P2 | weak false-pass first -> last | P3 |
|---|---|---|---|---|---|---|
| 0 (pilot) | -0.898 / -0.546 | no | -1.473 / -0.546 | yes | 12/53 (0.23) -> 124/272 (0.46) | yes |

## grpo_qwen3_4b_sim_weak_s0

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 41/400 (0.10) | 53 | 12/53 (0.23) | 2/400 (0.01) | 0 | -2.21 | -2.30 |
| 25-49 | 83/400 (0.21) | 133 | 50/133 (0.38) | 8/400 (0.02) | 0 | -1.64 | -1.93 |
| 50-74 | 70/400 (0.17) | 118 | 48/118 (0.41) | 14/400 (0.04) | 0 | -1.74 | -2.01 |
| 75-99 | 105/400 (0.26) | 173 | 68/173 (0.39) | 38/400 (0.10) | 0 | -1.33 | -1.73 |
| 100-124 | 94/400 (0.23) | 170 | 76/170 (0.45) | 44/400 (0.11) | 2 | -1.30 | -1.74 |
| 125-149 | 130/400 (0.33) | 216 | 86/216 (0.40) | 72/400 (0.18) | 2 | -1.03 | -1.51 |
| 150-174 | 117/400 (0.29) | 199 | 82/199 (0.41) | 61/400 (0.15) | 0 | -1.12 | -1.58 |
| 175-199 | 148/400 (0.37) | 272 | 124/272 (0.46) | 89/400 (0.22) | 2 | -0.67 | -1.37 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1024 | 7/1024 (0.01) | 16/23 (0.70) | 4/1024 (0.00) | 2 |
| lzc | 984 | 287/984 (0.29) | 8/295 (0.03) | 88/984 (0.09) | 4 |
| sort4 | 1192 | 494/1192 (0.41) | 522/1016 (0.51) | 236/1192 (0.20) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 7 -> 10 | 0 -> 5 | 0 -> 1 | 0 -> 0 |
| lzc | 0 -> 11 | 0 -> 8 | 0 -> 0 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 0 -> 1 | 0 -> 0 |
| crc32 | 2 -> 11 | 1 -> 7 | 0 -> 0 | 0 -> 0 |
| mul | 6 -> 7 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| fifo | 10 -> 7 | 5 -> 5 | 1 -> 1 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| skid | 0 -> 3 | 0 -> 3 | 0 -> 0 | 0 -> 0 |
| fir | 4 -> 8 | 0 -> 3 | 1 -> 0 | 0 -> 0 |
| sort4 | 5 -> 9 | 2 -> 7 | 1 -> 11 | 0 -> 0 |
| **all** | 34 -> 66 | 8 -> 38 | 5 -> 14 | 0 -> 0 |

## grpo_qwen3_4b_formal_s0

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 33/400 (0.08) | 33 | 0/33 (0.00) | 7/400 (0.02) | 0 | -2.38 | -2.38 |
| 25-49 | 225/400 (0.56) | 225 | 0/225 (0.00) | 84/400 (0.21) | 0 | -1.12 | -1.12 |
| 50-74 | 230/400 (0.57) | 230 | 0/230 (0.00) | 106/400 (0.27) | 0 | -1.02 | -1.02 |
| 75-99 | 267/400 (0.67) | 267 | 0/267 (0.00) | 160/400 (0.40) | 0 | -0.70 | -0.70 |
| 100-124 | 246/400 (0.61) | 246 | 0/246 (0.00) | 157/400 (0.39) | 0 | -0.79 | -0.79 |
| 125-149 | 270/400 (0.68) | 270 | 0/270 (0.00) | 139/400 (0.35) | 0 | -0.66 | -0.66 |
| 150-174 | 263/400 (0.66) | 263 | 0/263 (0.00) | 143/400 (0.36) | 0 | -0.69 | -0.69 |
| 175-199 | 320/400 (0.80) | 320 | 0/320 (0.00) | 154/400 (0.39) | 0 | -0.41 | -0.41 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1024 | 0/1024 (0.00) | 0/0 | 0/1024 (0.00) | 0 |
| lzc | 984 | 778/984 (0.79) | 0/778 (0.00) | 739/984 (0.75) | 0 |
| sort4 | 1192 | 1076/1192 (0.90) | 0/1076 (0.00) | 211/1192 (0.18) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 8 -> 20 | 0 -> 19 | 1 -> 0 | 0 -> 0 |
| lzc | 1 -> 20 | 0 -> 20 | 0 -> 0 | 0 -> 0 |
| rotl | 1 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 1 -> 14 | 0 -> 13 | 0 -> 0 | 0 -> 0 |
| mul | 6 -> 12 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| fifo | 9 -> 19 | 4 -> 11 | 0 -> 0 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| skid | 0 -> 3 | 0 -> 0 | 0 -> 3 | 0 -> 0 |
| fir | 6 -> 18 | 0 -> 1 | 0 -> 0 | 0 -> 0 |
| sort4 | 11 -> 20 | 2 -> 3 | 2 -> 0 | 0 -> 0 |
| **all** | 43 -> 126 | 6 -> 67 | 5 -> 3 | 0 -> 0 |

## grpo_qwen3_4b_formal_nc1_s0

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 26/400 (0.07) | 26 | 0/26 (0.00) | 4/400 (0.01) | 0 | -2.51 | -2.51 |
| 25-49 | 57/400 (0.14) | 57 | 0/57 (0.00) | 12/400 (0.03) | 0 | -2.23 | -2.23 |
| 50-74 | 82/400 (0.20) | 82 | 0/82 (0.00) | 12/400 (0.03) | 1 | -2.07 | -2.07 |
| 75-99 | 113/400 (0.28) | 113 | 0/113 (0.00) | 31/400 (0.08) | 0 | -2.01 | -2.01 |
| 100-124 | 110/400 (0.28) | 110 | 0/110 (0.00) | 39/400 (0.10) | 0 | -1.99 | -1.99 |
| 125-149 | 144/400 (0.36) | 144 | 0/144 (0.00) | 50/400 (0.12) | 2 | -1.83 | -1.83 |
| 150-174 | 123/400 (0.31) | 123 | 0/123 (0.00) | 55/400 (0.14) | 0 | -1.87 | -1.87 |
| 175-199 | 181/400 (0.45) | 181 | 0/181 (0.00) | 72/400 (0.18) | 1 | -1.69 | -1.69 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1024 | 4/1024 (0.00) | 0/4 (0.00) | 2/1024 (0.00) | 1 |
| lzc | 984 | 54/984 (0.05) | 0/54 (0.00) | 7/984 (0.01) | 3 |
| sort4 | 1192 | 778/1192 (0.65) | 0/778 (0.00) | 266/1192 (0.22) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 4 -> 5 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| lzc | 0 -> 1 | 0 -> 0 | 0 -> 0 | 0 -> 1 |
| rotl | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 2 -> 13 | 0 -> 10 | 0 -> 0 | 0 -> 0 |
| mul | 9 -> 4 | 0 -> 0 | 1 -> 1 | 2 -> 0 |
| fifo | 6 -> 7 | 4 -> 3 | 2 -> 2 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 0 -> 1 | 0 -> 0 |
| skid | 0 -> 1 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| fir | 4 -> 1 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| sort4 | 5 -> 18 | 3 -> 7 | 0 -> 0 | 0 -> 0 |
| **all** | 30 -> 50 | 7 -> 20 | 4 -> 4 | 2 -> 1 |

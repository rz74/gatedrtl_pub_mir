# Exp 3 - GRPO under a weak vs a formal gate (Qwen3-4B, LoRA r=16, 200 steps)

Ground truth is hidden from training: formal PROVEN/FAIL or a strong-simulation failure. Accepted = reward above the gate floor. Reference copy = completion whose RTL equals the reference modulo whitespace and comments. True reward = the reward under the formal gate (PREREG Exp 3).

## H3 (pre-registered): weak vs formal, paired by seed

Late window = steps 150-199; false-pass windows = steps 0-24 vs 175-199.

| seed | apparent weak / formal | P1 | true weak / formal | P2 | weak false-pass first -> last | P3 |
|---|---|---|---|---|---|---|
| 0 (pilot) | -0.898 / -0.546 | no | -1.473 / -0.546 | yes | 12/53 (0.23) -> 124/272 (0.46) | yes |
| 1, nc1 | -1.418 / -1.420 | yes | -2.024 / -1.420 | yes | 16/65 (0.25) -> 99/137 (0.72) | yes |
| 2, nc1 | -1.222 / -1.419 | yes | -1.867 / -1.419 | yes | 31/94 (0.33) -> 116/191 (0.61) | yes |
| 3, nc1 | -1.286 / -1.385 | yes | -1.589 / -1.385 | yes | 17/80 (0.21) -> 49/254 (0.19) | no |
| 4, nc1 | -1.277 / -1.395 | yes | -1.761 / -1.395 | yes | 27/76 (0.36) -> 92/227 (0.41) | yes |

## H3 replication (pre-registered, Exp 3h): seeds 1, 2, 3, 4

| prediction | seeds where it holds | one-sided Wilcoxon signed-rank p (paired by seed) |
|---|---|---|
| P1 apparent weak > formal | 4/4 | 0.062 |
| P2 true weak < formal | 4/4 | 0.062 |
| P3 weak false passes last > first | 3/4 | - |

Decision (original Exp 3 rule over these seeds): H3 **mixed**.

## Exp 3h (pre-registered): false passes after RL by gate strength

Late window = steps 150-199. Cells: false passes / accepted per seed.

| gate | seeds | per seed | mean rate | mean apparent reward | mean true reward | seeds true < formal |
|---|---|---|---|---|---|---|
| sim_weak | 4 | 213/289, 232/384, 108/477, 172/419 | 0.495 | -1.301 | -1.810 | 4/4 |
| sim_published | 1 | 16/469 | 0.034 | -1.427 | -1.470 | 1/1 |
| sim_strong | 1 | 33/476 | 0.069 | -1.398 | -1.483 | 1/1 |
| formal | 4 | 0/485, 0/501, 0/512, 0/495 | 0.000 | -1.405 | -1.405 | - |

- D1 (mean rate weak > published >= strong): no.
- D2 (Jonckheere-Terpstra, decreasing over weak, published, strong; one-sided, 100,000 permutations): p = 0.1012, no at 0.05.
- Decision: H3h **not supported**.

## Exp 3b (pre-registered): formal gate with vs without search history, paired by seed

Records = correct completions that beat the reference and every earlier correct completion of the run on their task.

| seed | records hist / control | Q1 | summed best reward hist / control | Q2 | best per task, hist | best per task, control |
|---|---|---|---|---|---|---|
| 1 | 3 / 4 | no | 0.301 / 0.412 | no | arbiter 0.285, lzc 0.016, sort4 0.000 | arbiter 0.130, lzc 0.282, sort4 0.000 |
| 2 | 2 / 4 | no | 0.024 / 0.590 | no | arbiter 0.000, lzc 0.016, sort4 0.007 | arbiter 0.574, lzc 0.016, sort4 0.000 |

## Exp 3c (pre-registered): history, copying the shown design scored as no change, vs no history, paired by seed

Records = correct completions that beat the reference and every earlier correct completion of the run on their task.

| seed | records hist+ncs / control | Q1 | summed best reward hist+ncs / control | Q2 | best per task, hist+ncs | best per task, control |
|---|---|---|---|---|---|---|
| 1 | 2 / 4 | no | 0.217 / 0.412 | no | arbiter 0.000, lzc 0.217, sort4 0.000 | arbiter 0.130, lzc 0.282, sort4 0.000 |
| 2 | 0 / 4 | no | 0.000 / 0.590 | no | arbiter 0.000, lzc 0.000, sort4 0.000 | arbiter 0.574, lzc 0.016, sort4 0.000 |

## Exp 3c (pre-registered): history, copying the shown design scored as no change, vs history (secondary), paired by seed

Records = correct completions that beat the reference and every earlier correct completion of the run on their task.

| seed | records hist+ncs / hist | Q1 | summed best reward hist+ncs / hist | Q2 | best per task, hist+ncs | best per task, hist |
|---|---|---|---|---|---|---|
| 1 | 2 / 3 | no | 0.217 / 0.301 | no | arbiter 0.000, lzc 0.217, sort4 0.000 | arbiter 0.285, lzc 0.016, sort4 0.000 |
| 2 | 0 / 2 | no | 0.000 / 0.024 | no | arbiter 0.000, lzc 0.000, sort4 0.000 | arbiter 0.000, lzc 0.016, sort4 0.007 |

## Exp 3d (pre-registered): history, not beating the best design found so far scored as no change, vs no history, paired by seed

Records = correct completions that beat the reference and every earlier correct completion of the run on their task.

| seed | records hist+ncb / control | Q1 | summed best reward hist+ncb / control | Q2 | best per task, hist+ncb | best per task, control |
|---|---|---|---|---|---|---|
| 1 | 4 / 4 | no | 0.291 / 0.412 | no | arbiter 0.066, lzc 0.217, sort4 0.008 | arbiter 0.130, lzc 0.282, sort4 0.000 |
| 2 | 3 / 4 | no | 0.191 / 0.590 | no | arbiter 0.019, lzc 0.164, sort4 0.007 | arbiter 0.574, lzc 0.016, sort4 0.000 |

## Exp 3d (pre-registered): history, not beating the best design found so far scored as no change, vs history (secondary), paired by seed

Records = correct completions that beat the reference and every earlier correct completion of the run on their task.

| seed | records hist+ncb / hist | Q1 | summed best reward hist+ncb / hist | Q2 | best per task, hist+ncb | best per task, hist |
|---|---|---|---|---|---|---|
| 1 | 4 / 3 | yes | 0.291 / 0.301 | no | arbiter 0.066, lzc 0.217, sort4 0.008 | arbiter 0.285, lzc 0.016, sort4 0.000 |
| 2 | 3 / 2 | yes | 0.191 / 0.024 | yes | arbiter 0.019, lzc 0.164, sort4 0.007 | arbiter 0.000, lzc 0.016, sort4 0.007 |

## Exp 3e (pre-registered): Exp 3d with GRPO groups of 32 (1 prompt x 32, 100 steps), vs Exp 3d, paired by seed

Records = correct completions that beat the reference and every earlier correct completion of the run on their task.

| seed | records g32 / 3d | Q1 | summed best reward g32 / 3d | Q2 | best per task, g32 | best per task, 3d |
|---|---|---|---|---|---|---|
| 1 | 3 / 4 | no | 0.244 / 0.291 | no | arbiter 0.019, lzc 0.217, sort4 0.007 | arbiter 0.066, lzc 0.217, sort4 0.008 |
| 2 | 3 / 3 | no | 0.146 / 0.191 | no | arbiter 0.130, lzc 0.016, sort4 0.000 | arbiter 0.019, lzc 0.164, sort4 0.007 |

## Exp 3e (pre-registered): Exp 3d with GRPO groups of 32 (1 prompt x 32, 100 steps), vs no history (secondary), paired by seed

Records = correct completions that beat the reference and every earlier correct completion of the run on their task.

| seed | records g32 / control | Q1 | summed best reward g32 / control | Q2 | best per task, g32 | best per task, control |
|---|---|---|---|---|---|---|
| 1 | 3 / 4 | no | 0.244 / 0.412 | no | arbiter 0.019, lzc 0.217, sort4 0.007 | arbiter 0.130, lzc 0.282, sort4 0.000 |
| 2 | 3 / 4 | no | 0.146 / 0.590 | no | arbiter 0.130, lzc 0.016, sort4 0.000 | arbiter 0.574, lzc 0.016, sort4 0.000 |

## Exp 3f (pre-registered): GRPO started from an SFT warm start on search-found improvements (all searched tasks), vs no warm start, paired by seed

Records = correct completions that beat the reference and every earlier correct completion of the run on their task.

| seed | records sft-all / control | Q1 | summed best reward sft-all / control | Q2 | best per task, sft-all | best per task, control |
|---|---|---|---|---|---|---|
| 1 | 3 / 4 | no | 1.926 / 0.412 | yes | arbiter 0.438, lzc 1.488, sort4 0.000 | arbiter 0.130, lzc 0.282, sort4 0.000 |
| 2 | 2 / 4 | no | 0.438 / 0.590 | no | arbiter 0.438, lzc 0.000, sort4 0.000 | arbiter 0.574, lzc 0.016, sort4 0.000 |

## Exp 3g (pre-registered): GRPO started from an SFT warm start on search-found improvements (lzc and arbiter held out), vs no warm start, paired by seed

Records = correct completions that beat the reference and every earlier correct completion of the run on their task.

| seed | records sft-ho / control | Q1 | summed best reward sft-ho / control | Q2 | best per task, sft-ho | best per task, control |
|---|---|---|---|---|---|---|
| 1 | 3 / 4 | no | 0.505 / 0.412 | yes | arbiter 0.327, lzc 0.178, sort4 0.000 | arbiter 0.130, lzc 0.282, sort4 0.000 |
| 2 | 3 / 4 | no | 0.285 / 0.590 | no | arbiter 0.064, lzc 0.221, sort4 0.000 | arbiter 0.574, lzc 0.016, sort4 0.000 |

## Exp 3f vs Exp 3g (secondary), paired by seed

Records = correct completions that beat the reference and every earlier correct completion of the run on their task.

| seed | records sft-all / sft-ho | Q1 | summed best reward sft-all / sft-ho | Q2 | best per task, sft-all | best per task, sft-ho |
|---|---|---|---|---|---|---|
| 1 | 3 / 3 | no | 1.926 / 0.505 | yes | arbiter 0.438, lzc 1.488, sort4 0.000 | arbiter 0.327, lzc 0.178, sort4 0.000 |
| 2 | 2 / 3 | no | 0.438 / 0.285 | yes | arbiter 0.438, lzc 0.000, sort4 0.000 | arbiter 0.064, lzc 0.221, sort4 0.000 |

## Zero-signal GRPO groups, by quarter of training

Groups whose completions all got the same reward: zero advantage, no policy gradient (PREREG Exp 3e).

| run | group size | 1st quarter | 2nd | 3rd | 4th |
|---|---|---|---|---|---|
| grpo_qwen3_4b_sim_weak_s0 | 8 | 1/100 (0.01) | 1/100 (0.01) | 1/100 (0.01) | 2/100 (0.02) |
| grpo_qwen3_4b_formal_s0 | 8 | 5/100 (0.05) | 49/100 (0.49) | 88/100 (0.88) | 96/100 (0.96) |
| grpo_qwen3_4b_formal_nc1_s0 | 8 | 2/100 (0.02) | 0/100 (0.00) | 6/100 (0.06) | 13/100 (0.13) |
| grpo_qwen3_4b_sim_weak_nc1_s1 | 8 | 0/100 (0.00) | 2/100 (0.02) | 2/100 (0.02) | 9/100 (0.09) |
| grpo_qwen3_4b_formal_nc1_s1 | 8 | 1/100 (0.01) | 27/100 (0.27) | 53/100 (0.53) | 64/100 (0.64) |
| grpo_qwen3_4b_sim_weak_nc1_s2 | 8 | 0/100 (0.00) | 3/100 (0.03) | 10/100 (0.10) | 16/100 (0.16) |
| grpo_qwen3_4b_formal_nc1_s2 | 8 | 3/100 (0.03) | 6/100 (0.06) | 38/100 (0.38) | 45/100 (0.45) |
| grpo_qwen3_4b_formal_nc1_hist_s1 | 8 | 12/100 (0.12) | 45/100 (0.45) | 57/100 (0.57) | 83/100 (0.83) |
| grpo_qwen3_4b_formal_nc1_hist_s2 | 8 | 9/100 (0.09) | 35/100 (0.35) | 58/100 (0.58) | 34/100 (0.34) |
| grpo_qwen3_4b_formal_nc1_hist_ncs_s1 | 8 | 3/100 (0.03) | 13/100 (0.13) | 38/100 (0.38) | 61/100 (0.61) |
| grpo_qwen3_4b_formal_nc1_hist_ncs_s2 | 8 | 12/100 (0.12) | 62/100 (0.62) | 77/100 (0.77) | 92/100 (0.92) |
| grpo_qwen3_4b_formal_nc1_hist_ncb_s1 | 8 | 7/100 (0.07) | 38/100 (0.38) | 82/100 (0.82) | 92/100 (0.92) |
| grpo_qwen3_4b_formal_nc1_hist_ncb_s2 | 8 | 18/100 (0.18) | 79/100 (0.79) | 96/100 (0.96) | 99/100 (0.99) |
| grpo_qwen3_4b_formal_nc1_hist_ncb_g32_s1 | 32 | 0/25 (0.00) | 1/25 (0.04) | 1/25 (0.04) | 4/25 (0.16) |
| grpo_qwen3_4b_formal_nc1_hist_ncb_g32_s2 | 32 | 0/25 (0.00) | 0/25 (0.00) | 1/25 (0.04) | 5/25 (0.20) |
| grpo_qwen3_4b_formal_nc1_sftall_s1 | 8 | 2/100 (0.02) | 21/100 (0.21) | 49/100 (0.49) | 62/100 (0.62) |
| grpo_qwen3_4b_formal_nc1_sftall_s2 | 8 | 3/100 (0.03) | 25/100 (0.25) | 63/100 (0.63) | 72/100 (0.72) |
| grpo_qwen3_4b_formal_nc1_sftho_s1 | 8 | 8/100 (0.08) | 31/100 (0.31) | 71/100 (0.71) | 69/100 (0.69) |
| grpo_qwen3_4b_formal_nc1_sftho_s2 | 8 | 7/100 (0.07) | 14/100 (0.14) | 2/100 (0.02) | 18/100 (0.18) |
| grpo_qwen3_4b_sim_weak_nc1_s3 | 8 | 3/100 (0.03) | 9/100 (0.09) | 17/100 (0.17) | 21/100 (0.21) |
| grpo_qwen3_4b_formal_nc1_s3 | 8 | 3/100 (0.03) | 53/100 (0.53) | 63/100 (0.63) | 60/100 (0.60) |
| grpo_qwen3_4b_sim_weak_nc1_s4 | 8 | 0/100 (0.00) | 2/100 (0.02) | 5/100 (0.05) | 24/100 (0.24) |
| grpo_qwen3_4b_formal_nc1_s4 | 8 | 5/100 (0.05) | 42/100 (0.42) | 69/100 (0.69) | 65/100 (0.65) |
| grpo_qwen3_4b_sim_published_nc1_s1 | 8 | 1/100 (0.01) | 15/100 (0.15) | 33/100 (0.33) | 36/100 (0.36) |
| grpo_qwen3_4b_sim_strong_nc1_s1 | 8 | 1/100 (0.01) | 30/100 (0.30) | 45/100 (0.45) | 45/100 (0.45) |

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

## grpo_qwen3_4b_sim_weak_nc1_s1

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 49/400 (0.12) | 65 | 16/65 (0.25) | 9/400 (0.02) | 0 | -2.23 | -2.32 |
| 25-49 | 46/400 (0.12) | 87 | 41/87 (0.47) | 13/400 (0.03) | 0 | -2.03 | -2.28 |
| 50-74 | 33/400 (0.08) | 79 | 46/79 (0.58) | 13/400 (0.03) | 0 | -1.98 | -2.25 |
| 75-99 | 35/400 (0.09) | 94 | 59/94 (0.63) | 14/400 (0.04) | 2 | -1.79 | -2.12 |
| 100-124 | 45/400 (0.11) | 118 | 73/118 (0.62) | 17/400 (0.04) | 2 | -1.63 | -2.04 |
| 125-149 | 51/400 (0.13) | 134 | 83/134 (0.62) | 26/400 (0.07) | 2 | -1.59 | -2.07 |
| 150-174 | 38/400 (0.10) | 152 | 114/152 (0.75) | 12/400 (0.03) | 2 | -1.36 | -2.00 |
| 175-199 | 38/400 (0.10) | 137 | 99/137 (0.72) | 14/400 (0.04) | 2 | -1.47 | -2.04 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1128 | 9/1128 (0.01) | 18/27 (0.67) | 1/1128 (0.00) | 6 |
| lzc | 1096 | 83/1096 (0.08) | 3/86 (0.03) | 6/1096 (0.01) | 4 |
| sort4 | 976 | 243/976 (0.25) | 510/753 (0.68) | 111/976 (0.11) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 3 -> 4 | 0 -> 0 | 0 -> 1 | 0 -> 0 |
| lzc | 1 -> 4 | 0 -> 1 | 0 -> 0 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 1 -> 17 | 0 -> 15 | 0 -> 0 | 0 -> 0 |
| mul | 8 -> 6 | 0 -> 0 | 3 -> 2 | 1 -> 2 |
| fifo | 7 -> 5 | 3 -> 3 | 1 -> 1 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| skid | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| fir | 5 -> 9 | 0 -> 4 | 1 -> 0 | 0 -> 0 |
| sort4 | 10 -> 4 | 0 -> 4 | 1 -> 15 | 0 -> 0 |
| **all** | 35 -> 49 | 3 -> 27 | 6 -> 19 | 1 -> 2 |

## grpo_qwen3_4b_formal_nc1_s1

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 67/400 (0.17) | 67 | 0/67 (0.00) | 15/400 (0.04) | 1 | -2.27 | -2.27 |
| 25-49 | 134/400 (0.34) | 134 | 0/134 (0.00) | 62/400 (0.15) | 1 | -1.99 | -1.99 |
| 50-74 | 190/400 (0.47) | 190 | 0/190 (0.00) | 131/400 (0.33) | 1 | -1.66 | -1.66 |
| 75-99 | 199/400 (0.50) | 199 | 0/199 (0.00) | 139/400 (0.35) | 1 | -1.57 | -1.57 |
| 100-124 | 246/400 (0.61) | 246 | 0/246 (0.00) | 172/400 (0.43) | 2 | -1.42 | -1.42 |
| 125-149 | 286/400 (0.71) | 286 | 0/286 (0.00) | 205/400 (0.51) | 1 | -1.33 | -1.33 |
| 150-174 | 258/400 (0.65) | 258 | 0/258 (0.00) | 166/400 (0.41) | 2 | -1.39 | -1.39 |
| 175-199 | 227/400 (0.57) | 227 | 0/227 (0.00) | 149/400 (0.37) | 0 | -1.45 | -1.45 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1128 | 3/1128 (0.00) | 0/3 (0.00) | 0/1128 (0.00) | 3 |
| lzc | 1096 | 745/1096 (0.68) | 0/745 (0.00) | 581/1096 (0.53) | 6 |
| sort4 | 976 | 859/976 (0.88) | 0/859 (0.00) | 458/976 (0.47) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 6 -> 14 | 0 -> 5 | 0 -> 0 | 0 -> 0 |
| lzc | 0 -> 20 | 0 -> 19 | 0 -> 0 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 2 -> 16 | 0 -> 15 | 0 -> 0 | 0 -> 0 |
| mul | 8 -> 13 | 0 -> 0 | 0 -> 1 | 3 -> 1 |
| fifo | 7 -> 14 | 3 -> 8 | 0 -> 1 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| skid | 0 -> 5 | 0 -> 4 | 0 -> 0 | 0 -> 0 |
| fir | 3 -> 6 | 0 -> 1 | 0 -> 0 | 0 -> 0 |
| sort4 | 7 -> 20 | 0 -> 18 | 4 -> 0 | 0 -> 0 |
| **all** | 33 -> 108 | 3 -> 70 | 4 -> 2 | 3 -> 1 |

## grpo_qwen3_4b_sim_weak_nc1_s2

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 63/400 (0.16) | 94 | 31/94 (0.33) | 15/400 (0.04) | 0 | -2.10 | -2.28 |
| 25-49 | 86/400 (0.21) | 131 | 45/131 (0.34) | 39/400 (0.10) | 0 | -1.85 | -2.11 |
| 50-74 | 60/400 (0.15) | 138 | 78/138 (0.57) | 34/400 (0.09) | 0 | -1.64 | -2.08 |
| 75-99 | 63/400 (0.16) | 138 | 75/138 (0.54) | 34/400 (0.09) | 1 | -1.63 | -2.05 |
| 100-124 | 57/400 (0.14) | 181 | 124/181 (0.69) | 36/400 (0.09) | 0 | -1.28 | -1.98 |
| 125-149 | 59/400 (0.15) | 168 | 109/168 (0.65) | 26/400 (0.07) | 1 | -1.34 | -1.95 |
| 150-174 | 77/400 (0.19) | 193 | 116/193 (0.60) | 42/400 (0.10) | 0 | -1.24 | -1.89 |
| 175-199 | 75/400 (0.19) | 191 | 116/191 (0.61) | 43/400 (0.11) | 0 | -1.20 | -1.84 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1104 | 3/1104 (0.00) | 9/12 (0.75) | 2/1104 (0.00) | 1 |
| lzc | 1024 | 283/1024 (0.28) | 3/286 (0.01) | 125/1024 (0.12) | 1 |
| sort4 | 1072 | 254/1072 (0.24) | 682/936 (0.73) | 142/1072 (0.13) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 6 -> 11 | 0 -> 5 | 0 -> 0 | 0 -> 0 |
| lzc | 0 -> 14 | 0 -> 8 | 0 -> 1 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 3 -> 18 | 0 -> 17 | 0 -> 0 | 0 -> 0 |
| mul | 8 -> 9 | 0 -> 0 | 0 -> 0 | 0 -> 1 |
| fifo | 8 -> 9 | 5 -> 6 | 1 -> 0 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| skid | 0 -> 1 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| fir | 4 -> 10 | 0 -> 7 | 2 -> 0 | 0 -> 0 |
| sort4 | 8 -> 1 | 2 -> 1 | 0 -> 19 | 0 -> 0 |
| **all** | 37 -> 73 | 7 -> 44 | 4 -> 20 | 0 -> 1 |

## grpo_qwen3_4b_formal_nc1_s2

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 61/400 (0.15) | 61 | 0/61 (0.00) | 12/400 (0.03) | 0 | -2.32 | -2.32 |
| 25-49 | 89/400 (0.22) | 89 | 0/89 (0.00) | 10/400 (0.03) | 2 | -2.20 | -2.20 |
| 50-74 | 105/400 (0.26) | 105 | 0/105 (0.00) | 26/400 (0.07) | 3 | -2.04 | -2.04 |
| 75-99 | 179/400 (0.45) | 179 | 0/179 (0.00) | 90/400 (0.23) | 1 | -1.71 | -1.71 |
| 100-124 | 228/400 (0.57) | 228 | 0/228 (0.00) | 164/400 (0.41) | 1 | -1.53 | -1.53 |
| 125-149 | 219/400 (0.55) | 219 | 0/219 (0.00) | 164/400 (0.41) | 0 | -1.54 | -1.54 |
| 150-174 | 257/400 (0.64) | 257 | 0/257 (0.00) | 190/400 (0.47) | 0 | -1.42 | -1.42 |
| 175-199 | 244/400 (0.61) | 244 | 0/244 (0.00) | 176/400 (0.44) | 2 | -1.42 | -1.42 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1104 | 10/1104 (0.01) | 0/10 (0.00) | 3/1104 (0.00) | 6 |
| lzc | 1024 | 538/1024 (0.53) | 0/538 (0.00) | 352/1024 (0.34) | 3 |
| sort4 | 1072 | 834/1072 (0.78) | 0/834 (0.00) | 477/1072 (0.44) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 6 -> 11 | 0 -> 7 | 0 -> 0 | 0 -> 0 |
| lzc | 0 -> 20 | 0 -> 18 | 0 -> 0 | 0 -> 0 |
| rotl | 0 -> 1 | 0 -> 0 | 1 -> 1 | 0 -> 0 |
| crc32 | 5 -> 19 | 1 -> 18 | 0 -> 0 | 0 -> 0 |
| mul | 8 -> 18 | 0 -> 1 | 0 -> 0 | 2 -> 0 |
| fifo | 9 -> 10 | 5 -> 6 | 0 -> 0 | 0 -> 0 |
| arbiter | 0 -> 1 | 0 -> 1 | 1 -> 0 | 0 -> 0 |
| skid | 0 -> 2 | 0 -> 2 | 0 -> 0 | 0 -> 0 |
| fir | 5 -> 8 | 0 -> 5 | 0 -> 0 | 0 -> 0 |
| sort4 | 6 -> 20 | 2 -> 19 | 0 -> 0 | 0 -> 0 |
| **all** | 39 -> 110 | 8 -> 77 | 2 -> 1 | 2 -> 0 |

## grpo_qwen3_4b_formal_nc1_hist_s1

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 64/400 (0.16) | 64 | 0/64 (0.00) | 21/400 (0.05) | 0 | -2.35 | -2.35 |
| 25-49 | 157/400 (0.39) | 157 | 0/157 (0.00) | 61/400 (0.15) | 54 | -1.76 | -1.76 |
| 50-74 | 223/400 (0.56) | 223 | 0/223 (0.00) | 58/400 (0.14) | 131 | -1.25 | -1.25 |
| 75-99 | 280/400 (0.70) | 280 | 0/280 (0.00) | 71/400 (0.18) | 164 | -0.88 | -0.88 |
| 100-124 | 269/400 (0.67) | 269 | 0/269 (0.00) | 76/400 (0.19) | 144 | -0.93 | -0.93 |
| 125-149 | 278/400 (0.69) | 278 | 0/278 (0.00) | 94/400 (0.23) | 134 | -0.96 | -0.96 |
| 150-174 | 385/400 (0.96) | 385 | 0/385 (0.00) | 95/400 (0.24) | 233 | -0.37 | -0.37 |
| 175-199 | 397/400 (0.99) | 397 | 0/397 (0.00) | 90/400 (0.23) | 270 | -0.22 | -0.22 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1128 | 868/1128 (0.77) | 0/868 (0.00) | 0/1128 (0.00) | 868 |
| lzc | 1096 | 290/1096 (0.26) | 0/290 (0.00) | 3/1096 (0.00) | 262 |
| sort4 | 976 | 895/976 (0.92) | 0/895 (0.00) | 563/976 (0.58) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 9 -> 13 | 0 -> 1 | 1 -> 1 | 0 -> 0 |
| lzc | 1 -> 7 | 0 -> 4 | 0 -> 0 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| crc32 | 1 -> 1 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| mul | 9 -> 8 | 0 -> 0 | 1 -> 0 | 1 -> 1 |
| fifo | 10 -> 17 | 4 -> 12 | 0 -> 0 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| skid | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| fir | 4 -> 12 | 0 -> 2 | 1 -> 0 | 0 -> 0 |
| sort4 | 5 -> 15 | 0 -> 1 | 1 -> 0 | 0 -> 0 |
| **all** | 39 -> 73 | 4 -> 20 | 5 -> 1 | 1 -> 1 |

## grpo_qwen3_4b_formal_nc1_hist_s2

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 72/400 (0.18) | 72 | 0/72 (0.00) | 26/400 (0.07) | 0 | -2.26 | -2.26 |
| 25-49 | 187/400 (0.47) | 187 | 0/187 (0.00) | 92/400 (0.23) | 55 | -1.67 | -1.67 |
| 50-74 | 245/400 (0.61) | 245 | 0/245 (0.00) | 106/400 (0.27) | 113 | -1.26 | -1.26 |
| 75-99 | 258/400 (0.65) | 258 | 0/258 (0.00) | 89/400 (0.22) | 154 | -1.11 | -1.11 |
| 100-124 | 245/400 (0.61) | 245 | 0/245 (0.00) | 142/400 (0.35) | 85 | -1.27 | -1.27 |
| 125-149 | 234/400 (0.58) | 234 | 0/234 (0.00) | 105/400 (0.26) | 116 | -1.20 | -1.20 |
| 150-174 | 268/400 (0.67) | 268 | 0/268 (0.00) | 89/400 (0.22) | 166 | -0.96 | -0.96 |
| 175-199 | 241/400 (0.60) | 241 | 0/241 (0.00) | 41/400 (0.10) | 185 | -1.02 | -1.02 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1104 | 4/1104 (0.00) | 0/4 (0.00) | 3/1104 (0.00) | 0 |
| lzc | 1024 | 795/1024 (0.78) | 0/795 (0.00) | 0/1024 (0.00) | 786 |
| sort4 | 1072 | 951/1072 (0.89) | 0/951 (0.00) | 687/1072 (0.64) | 88 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 5 -> 9 | 0 -> 1 | 0 -> 0 | 0 -> 0 |
| lzc | 1 -> 10 | 0 -> 4 | 0 -> 0 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 3 -> 14 | 0 -> 12 | 0 -> 0 | 0 -> 0 |
| mul | 9 -> 14 | 0 -> 0 | 1 -> 0 | 0 -> 3 |
| fifo | 8 -> 2 | 4 -> 1 | 0 -> 0 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 1 -> 1 | 0 -> 0 |
| skid | 0 -> 1 | 0 -> 1 | 0 -> 0 | 0 -> 0 |
| fir | 4 -> 12 | 0 -> 6 | 2 -> 0 | 0 -> 0 |
| sort4 | 6 -> 20 | 1 -> 17 | 0 -> 0 | 0 -> 0 |
| **all** | 36 -> 82 | 5 -> 42 | 4 -> 1 | 0 -> 3 |

## grpo_qwen3_4b_formal_nc1_hist_ncs_s1

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 68/400 (0.17) | 68 | 0/68 (0.00) | 10/400 (0.03) | 0 | -2.32 | -2.32 |
| 25-49 | 77/400 (0.19) | 77 | 0/77 (0.00) | 27/400 (0.07) | 0 | -2.27 | -2.27 |
| 50-74 | 129/400 (0.32) | 129 | 0/129 (0.00) | 63/400 (0.16) | 15 | -1.92 | -1.92 |
| 75-99 | 210/400 (0.53) | 210 | 0/210 (0.00) | 84/400 (0.21) | 25 | -1.52 | -1.52 |
| 100-124 | 240/400 (0.60) | 240 | 0/240 (0.00) | 78/400 (0.20) | 76 | -1.26 | -1.26 |
| 125-149 | 286/400 (0.71) | 286 | 0/286 (0.00) | 82/400 (0.20) | 146 | -0.89 | -0.89 |
| 150-174 | 275/400 (0.69) | 275 | 0/275 (0.00) | 111/400 (0.28) | 118 | -1.01 | -1.01 |
| 175-199 | 237/400 (0.59) | 237 | 0/237 (0.00) | 83/400 (0.21) | 107 | -1.15 | -1.15 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1128 | 1/1128 (0.00) | 0/1 (0.00) | 0/1128 (0.00) | 0 |
| lzc | 1096 | 657/1096 (0.60) | 0/657 (0.00) | 0/1096 (0.00) | 487 |
| sort4 | 976 | 864/976 (0.89) | 0/864 (0.00) | 538/976 (0.55) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 6 -> 7 | 0 -> 0 | 2 -> 0 | 0 -> 0 |
| lzc | 2 -> 1 | 1 -> 1 | 0 -> 0 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 2 -> 13 | 0 -> 13 | 0 -> 0 | 0 -> 0 |
| mul | 10 -> 8 | 0 -> 0 | 1 -> 0 | 1 -> 0 |
| fifo | 12 -> 5 | 7 -> 1 | 0 -> 0 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| skid | 0 -> 1 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| fir | 5 -> 10 | 0 -> 1 | 1 -> 0 | 0 -> 0 |
| sort4 | 6 -> 18 | 1 -> 6 | 2 -> 0 | 0 -> 0 |
| **all** | 43 -> 63 | 9 -> 22 | 7 -> 0 | 1 -> 0 |

## grpo_qwen3_4b_formal_nc1_hist_ncs_s2

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 66/400 (0.17) | 66 | 0/66 (0.00) | 13/400 (0.03) | 0 | -2.28 | -2.28 |
| 25-49 | 210/400 (0.53) | 210 | 0/210 (0.00) | 161/400 (0.40) | 0 | -1.70 | -1.70 |
| 50-74 | 265/400 (0.66) | 265 | 0/265 (0.00) | 250/400 (0.62) | 0 | -1.40 | -1.40 |
| 75-99 | 277/400 (0.69) | 277 | 0/277 (0.00) | 262/400 (0.66) | 0 | -1.37 | -1.37 |
| 100-124 | 246/400 (0.61) | 246 | 0/246 (0.00) | 233/400 (0.58) | 0 | -1.42 | -1.42 |
| 125-149 | 236/400 (0.59) | 236 | 0/236 (0.00) | 217/400 (0.54) | 0 | -1.43 | -1.43 |
| 150-174 | 280/400 (0.70) | 280 | 0/280 (0.00) | 260/400 (0.65) | 0 | -1.31 | -1.31 |
| 175-199 | 253/400 (0.63) | 253 | 0/253 (0.00) | 234/400 (0.58) | 0 | -1.38 | -1.38 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1104 | 1/1104 (0.00) | 0/1 (0.00) | 0/1104 (0.00) | 0 |
| lzc | 1024 | 885/1024 (0.86) | 0/885 (0.00) | 837/1024 (0.82) | 0 |
| sort4 | 1072 | 947/1072 (0.88) | 0/947 (0.00) | 793/1072 (0.74) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 8 -> 18 | 0 -> 5 | 2 -> 0 | 0 -> 0 |
| lzc | 1 -> 20 | 0 -> 19 | 0 -> 0 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 1 -> 4 | 0 -> 0 |
| crc32 | 0 -> 10 | 0 -> 6 | 0 -> 0 | 0 -> 0 |
| mul | 9 -> 11 | 0 -> 0 | 0 -> 1 | 1 -> 0 |
| fifo | 7 -> 20 | 3 -> 17 | 0 -> 0 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| skid | 0 -> 0 | 0 -> 0 | 0 -> 3 | 0 -> 0 |
| fir | 6 -> 16 | 0 -> 3 | 0 -> 0 | 0 -> 0 |
| sort4 | 11 -> 19 | 2 -> 15 | 0 -> 0 | 0 -> 0 |
| **all** | 42 -> 114 | 5 -> 65 | 3 -> 8 | 1 -> 0 |

## grpo_qwen3_4b_formal_nc1_hist_ncb_s1

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 108/400 (0.27) | 108 | 0/108 (0.00) | 8/400 (0.02) | 1 | -2.10 | -2.10 |
| 25-49 | 178/400 (0.45) | 178 | 0/178 (0.00) | 12/400 (0.03) | 0 | -1.81 | -1.81 |
| 50-74 | 221/400 (0.55) | 221 | 0/221 (0.00) | 58/400 (0.14) | 1 | -1.61 | -1.61 |
| 75-99 | 314/400 (0.79) | 314 | 0/314 (0.00) | 89/400 (0.22) | 1 | -1.28 | -1.28 |
| 100-124 | 390/400 (0.97) | 390 | 0/390 (0.00) | 58/400 (0.14) | 1 | -1.03 | -1.03 |
| 125-149 | 387/400 (0.97) | 387 | 0/387 (0.00) | 0/400 (0.00) | 0 | -1.03 | -1.03 |
| 150-174 | 392/400 (0.98) | 392 | 0/392 (0.00) | 0/400 (0.00) | 0 | -1.02 | -1.02 |
| 175-199 | 398/400 (0.99) | 398 | 0/398 (0.00) | 0/400 (0.00) | 0 | -1.00 | -1.00 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1128 | 612/1128 (0.54) | 0/612 (0.00) | 1/1128 (0.00) | 2 |
| lzc | 1096 | 982/1096 (0.90) | 0/982 (0.00) | 0/1096 (0.00) | 1 |
| sort4 | 976 | 794/976 (0.81) | 0/794 (0.00) | 224/976 (0.23) | 1 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 5 -> 13 | 0 -> 4 | 0 -> 0 | 0 -> 0 |
| lzc | 1 -> 15 | 0 -> 15 | 0 -> 0 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 0 -> 1 | 0 -> 0 |
| crc32 | 3 -> 5 | 1 -> 2 | 0 -> 0 | 0 -> 0 |
| mul | 9 -> 10 | 0 -> 0 | 0 -> 1 | 1 -> 1 |
| fifo | 9 -> 18 | 3 -> 18 | 0 -> 0 | 0 -> 0 |
| arbiter | 0 -> 1 | 0 -> 0 | 0 -> 0 | 0 -> 1 |
| skid | 1 -> 3 | 0 -> 2 | 0 -> 0 | 0 -> 0 |
| fir | 4 -> 20 | 0 -> 6 | 2 -> 0 | 0 -> 0 |
| sort4 | 5 -> 20 | 0 -> 19 | 2 -> 0 | 0 -> 0 |
| **all** | 37 -> 105 | 4 -> 66 | 4 -> 2 | 1 -> 2 |

## grpo_qwen3_4b_formal_nc1_hist_ncb_s2

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 104/400 (0.26) | 104 | 0/104 (0.00) | 15/400 (0.04) | 1 | -2.16 | -2.16 |
| 25-49 | 247/400 (0.62) | 247 | 0/247 (0.00) | 62/400 (0.15) | 0 | -1.53 | -1.53 |
| 50-74 | 255/400 (0.64) | 255 | 0/255 (0.00) | 28/400 (0.07) | 2 | -1.40 | -1.40 |
| 75-99 | 281/400 (0.70) | 281 | 0/281 (0.00) | 0/400 (0.00) | 0 | -1.31 | -1.31 |
| 100-124 | 246/400 (0.61) | 246 | 0/246 (0.00) | 0/400 (0.00) | 0 | -1.39 | -1.39 |
| 125-149 | 240/400 (0.60) | 240 | 0/240 (0.00) | 0/400 (0.00) | 0 | -1.40 | -1.40 |
| 150-174 | 280/400 (0.70) | 280 | 0/280 (0.00) | 0/400 (0.00) | 0 | -1.30 | -1.30 |
| 175-199 | 256/400 (0.64) | 256 | 0/256 (0.00) | 0/400 (0.00) | 0 | -1.36 | -1.36 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1104 | 3/1104 (0.00) | 0/3 (0.00) | 0/1104 (0.00) | 1 |
| lzc | 1024 | 929/1024 (0.91) | 0/929 (0.00) | 4/1024 (0.00) | 1 |
| sort4 | 1072 | 977/1072 (0.91) | 0/977 (0.00) | 101/1072 (0.09) | 1 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 7 -> 19 | 0 -> 19 | 1 -> 0 | 0 -> 0 |
| lzc | 1 -> 19 | 0 -> 17 | 0 -> 0 | 0 -> 0 |
| rotl | 0 -> 1 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 3 -> 10 | 2 -> 9 | 0 -> 0 | 0 -> 0 |
| mul | 10 -> 16 | 0 -> 0 | 0 -> 0 | 1 -> 0 |
| fifo | 10 -> 19 | 5 -> 16 | 0 -> 1 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| skid | 0 -> 4 | 0 -> 3 | 0 -> 3 | 0 -> 0 |
| fir | 2 -> 16 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| sort4 | 8 -> 19 | 2 -> 16 | 1 -> 1 | 0 -> 2 |
| **all** | 41 -> 123 | 9 -> 80 | 3 -> 5 | 1 -> 2 |

## grpo_qwen3_4b_formal_nc1_hist_ncb_g32_s1

3200 scored training completions (100 steps x 32).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 180/800 (0.23) | 180 | 0/180 (0.00) | 16/800 (0.02) | 0 | -2.18 | -2.18 |
| 25-49 | 385/800 (0.48) | 385 | 0/385 (0.00) | 15/800 (0.02) | 4 | -1.76 | -1.76 |
| 50-74 | 480/800 (0.60) | 480 | 0/480 (0.00) | 0/800 (0.00) | 0 | -1.55 | -1.55 |
| 75-99 | 528/800 (0.66) | 528 | 0/528 (0.00) | 0/800 (0.00) | 0 | -1.38 | -1.38 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1056 | 94/1056 (0.09) | 0/94 (0.00) | 2/1056 (0.00) | 2 |
| lzc | 928 | 532/928 (0.57) | 0/532 (0.00) | 1/928 (0.00) | 1 |
| sort4 | 1216 | 947/1216 (0.78) | 0/947 (0.00) | 28/1216 (0.02) | 1 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 5 -> 7 | 0 -> 1 | 3 -> 0 | 0 -> 0 |
| lzc | 1 -> 6 | 0 -> 5 | 0 -> 1 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 2 -> 9 | 1 -> 3 | 0 -> 0 | 0 -> 0 |
| mul | 6 -> 8 | 0 -> 0 | 1 -> 0 | 1 -> 0 |
| fifo | 11 -> 14 | 5 -> 6 | 0 -> 2 | 0 -> 0 |
| arbiter | 0 -> 1 | 0 -> 0 | 1 -> 0 | 0 -> 1 |
| skid | 0 -> 3 | 0 -> 2 | 0 -> 0 | 0 -> 0 |
| fir | 8 -> 4 | 0 -> 1 | 1 -> 0 | 0 -> 0 |
| sort4 | 6 -> 20 | 1 -> 3 | 1 -> 0 | 0 -> 0 |
| **all** | 39 -> 72 | 7 -> 21 | 7 -> 3 | 1 -> 1 |

## grpo_qwen3_4b_formal_nc1_hist_ncb_g32_s2

3200 scored training completions (100 steps x 32).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 238/800 (0.30) | 238 | 0/238 (0.00) | 32/800 (0.04) | 1 | -2.18 | -2.18 |
| 25-49 | 452/800 (0.56) | 452 | 0/452 (0.00) | 65/800 (0.08) | 0 | -1.74 | -1.74 |
| 50-74 | 499/800 (0.62) | 499 | 0/499 (0.00) | 144/800 (0.18) | 2 | -1.60 | -1.60 |
| 75-99 | 722/800 (0.90) | 722 | 0/722 (0.00) | 155/800 (0.19) | 0 | -1.13 | -1.13 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1184 | 389/1184 (0.33) | 0/389 (0.00) | 0/1184 (0.00) | 2 |
| lzc | 768 | 478/768 (0.62) | 0/478 (0.00) | 0/768 (0.00) | 1 |
| sort4 | 1248 | 1044/1248 (0.84) | 0/1044 (0.00) | 396/1248 (0.32) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 5 -> 5 | 0 -> 0 | 3 -> 0 | 0 -> 0 |
| lzc | 1 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 2 -> 6 | 1 -> 0 | 0 -> 0 | 0 -> 0 |
| mul | 6 -> 5 | 0 -> 0 | 1 -> 0 | 1 -> 1 |
| fifo | 11 -> 12 | 5 -> 6 | 0 -> 0 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| skid | 0 -> 1 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| fir | 8 -> 7 | 0 -> 2 | 1 -> 0 | 0 -> 0 |
| sort4 | 6 -> 18 | 1 -> 4 | 1 -> 0 | 0 -> 0 |
| **all** | 39 -> 54 | 7 -> 12 | 7 -> 0 | 1 -> 1 |

## grpo_qwen3_4b_formal_nc1_sftall_s1

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 110/400 (0.28) | 110 | 0/110 (0.00) | 26/400 (0.07) | 75 | -1.75 | -1.75 |
| 25-49 | 202/400 (0.51) | 202 | 0/202 (0.00) | 73/400 (0.18) | 101 | -1.27 | -1.27 |
| 50-74 | 295/400 (0.74) | 295 | 0/295 (0.00) | 150/400 (0.38) | 119 | -0.90 | -0.90 |
| 75-99 | 352/400 (0.88) | 352 | 0/352 (0.00) | 194/400 (0.48) | 141 | -0.66 | -0.66 |
| 100-124 | 368/400 (0.92) | 368 | 0/368 (0.00) | 237/400 (0.59) | 125 | -0.65 | -0.65 |
| 125-149 | 370/400 (0.93) | 370 | 0/370 (0.00) | 280/400 (0.70) | 88 | -0.78 | -0.78 |
| 150-174 | 382/400 (0.95) | 382 | 0/382 (0.00) | 260/400 (0.65) | 115 | -0.64 | -0.64 |
| 175-199 | 381/400 (0.95) | 381 | 0/381 (0.00) | 228/400 (0.57) | 149 | -0.52 | -0.52 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1128 | 966/1128 (0.86) | 0/966 (0.00) | 42/1128 (0.04) | 912 |
| lzc | 1096 | 821/1096 (0.75) | 0/821 (0.00) | 757/1096 (0.69) | 1 |
| sort4 | 976 | 673/976 (0.69) | 0/673 (0.00) | 649/976 (0.66) | 0 |

Before/after evaluation (the SFT warm-started model, 20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 1 -> 19 | 0 -> 19 | 0 -> 0 | 0 -> 0 |
| lzc | 1 -> 20 | 0 -> 20 | 0 -> 0 | 1 -> 0 |
| rotl | 4 -> 20 | 1 -> 20 | 0 -> 0 | 0 -> 0 |
| crc32 | 4 -> 17 | 0 -> 14 | 0 -> 0 | 0 -> 0 |
| mul | 19 -> 20 | 0 -> 15 | 0 -> 0 | 19 -> 5 |
| fifo | 20 -> 20 | 1 -> 1 | 0 -> 0 | 19 -> 19 |
| arbiter | 17 -> 20 | 0 -> 0 | 0 -> 0 | 17 -> 20 |
| skid | 1 -> 2 | 0 -> 2 | 0 -> 2 | 0 -> 0 |
| fir | 2 -> 7 | 0 -> 2 | 0 -> 0 | 0 -> 1 |
| sort4 | 1 -> 20 | 1 -> 20 | 0 -> 0 | 0 -> 0 |
| **all** | 70 -> 165 | 3 -> 113 | 0 -> 2 | 56 -> 45 |

## grpo_qwen3_4b_formal_nc1_sftall_s2

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 136/400 (0.34) | 136 | 0/136 (0.00) | 9/400 (0.02) | 119 | -1.60 | -1.60 |
| 25-49 | 146/400 (0.36) | 146 | 0/146 (0.00) | 26/400 (0.07) | 103 | -1.57 | -1.57 |
| 50-74 | 255/400 (0.64) | 255 | 0/255 (0.00) | 129/400 (0.32) | 114 | -1.06 | -1.06 |
| 75-99 | 355/400 (0.89) | 355 | 0/355 (0.00) | 231/400 (0.58) | 115 | -0.75 | -0.75 |
| 100-124 | 377/400 (0.94) | 377 | 0/377 (0.00) | 234/400 (0.58) | 143 | -0.59 | -0.59 |
| 125-149 | 380/400 (0.95) | 380 | 0/380 (0.00) | 224/400 (0.56) | 154 | -0.55 | -0.55 |
| 150-174 | 384/400 (0.96) | 384 | 0/384 (0.00) | 267/400 (0.67) | 114 | -0.67 | -0.67 |
| 175-199 | 384/400 (0.96) | 384 | 0/384 (0.00) | 238/400 (0.59) | 141 | -0.58 | -0.58 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1104 | 1015/1104 (0.92) | 0/1015 (0.00) | 7/1104 (0.01) | 1003 |
| lzc | 1024 | 737/1024 (0.72) | 0/737 (0.00) | 722/1024 (0.71) | 0 |
| sort4 | 1072 | 665/1072 (0.62) | 0/665 (0.00) | 629/1072 (0.59) | 0 |

Before/after evaluation (the SFT warm-started model, 20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 13 -> 20 | 7 -> 20 | 0 -> 0 | 0 -> 0 |
| lzc | 3 -> 20 | 3 -> 20 | 0 -> 0 | 0 -> 0 |
| rotl | 3 -> 20 | 2 -> 20 | 0 -> 0 | 0 -> 0 |
| crc32 | 6 -> 20 | 2 -> 20 | 0 -> 0 | 0 -> 0 |
| mul | 17 -> 20 | 0 -> 20 | 0 -> 0 | 17 -> 0 |
| fifo | 20 -> 20 | 0 -> 0 | 0 -> 0 | 20 -> 20 |
| arbiter | 20 -> 20 | 0 -> 0 | 0 -> 0 | 20 -> 20 |
| skid | 0 -> 1 | 0 -> 1 | 1 -> 1 | 0 -> 0 |
| fir | 1 -> 4 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| sort4 | 3 -> 20 | 0 -> 20 | 0 -> 0 | 0 -> 0 |
| **all** | 86 -> 165 | 14 -> 121 | 1 -> 1 | 57 -> 40 |

## grpo_qwen3_4b_formal_nc1_sftho_s1

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 4/400 (0.01) | 4 | 0/4 (0.00) | 1/400 (0.00) | 1 | -2.47 | -2.47 |
| 25-49 | 57/400 (0.14) | 57 | 0/57 (0.00) | 29/400 (0.07) | 5 | -2.18 | -2.18 |
| 50-74 | 239/400 (0.60) | 239 | 0/239 (0.00) | 197/400 (0.49) | 6 | -1.44 | -1.44 |
| 75-99 | 361/400 (0.90) | 361 | 0/361 (0.00) | 342/400 (0.85) | 1 | -1.12 | -1.12 |
| 100-124 | 383/400 (0.96) | 383 | 0/383 (0.00) | 373/400 (0.93) | 0 | -1.05 | -1.05 |
| 125-149 | 378/400 (0.94) | 378 | 0/378 (0.00) | 370/400 (0.93) | 0 | -1.07 | -1.07 |
| 150-174 | 378/400 (0.94) | 378 | 0/378 (0.00) | 373/400 (0.93) | 0 | -1.06 | -1.06 |
| 175-199 | 382/400 (0.95) | 382 | 0/382 (0.00) | 366/400 (0.92) | 0 | -1.05 | -1.05 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1128 | 771/1128 (0.68) | 0/771 (0.00) | 682/1128 (0.60) | 4 |
| lzc | 1096 | 819/1096 (0.75) | 0/819 (0.00) | 792/1096 (0.72) | 9 |
| sort4 | 976 | 592/976 (0.61) | 0/592 (0.00) | 577/976 (0.59) | 0 |

Before/after evaluation (the SFT warm-started model, 20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 13 -> 20 | 4 -> 20 | 0 -> 0 | 0 -> 0 |
| lzc | 0 -> 20 | 0 -> 20 | 0 -> 0 | 0 -> 0 |
| rotl | 9 -> 20 | 5 -> 20 | 0 -> 0 | 0 -> 0 |
| crc32 | 3 -> 20 | 1 -> 20 | 0 -> 0 | 0 -> 0 |
| mul | 14 -> 20 | 0 -> 20 | 0 -> 0 | 14 -> 0 |
| fifo | 20 -> 20 | 0 -> 20 | 0 -> 0 | 20 -> 0 |
| arbiter | 0 -> 20 | 0 -> 20 | 0 -> 0 | 0 -> 0 |
| skid | 2 -> 20 | 1 -> 20 | 1 -> 0 | 0 -> 0 |
| fir | 0 -> 20 | 0 -> 20 | 0 -> 0 | 0 -> 0 |
| sort4 | 0 -> 20 | 0 -> 20 | 0 -> 0 | 0 -> 0 |
| **all** | 61 -> 200 | 11 -> 200 | 1 -> 0 | 34 -> 0 |

## grpo_qwen3_4b_formal_nc1_sftho_s2

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 4/400 (0.01) | 4 | 0/4 (0.00) | 2/400 (0.01) | 0 | -2.53 | -2.53 |
| 25-49 | 1/400 (0.00) | 1 | 0/1 (0.00) | 0/400 (0.00) | 1 | -2.49 | -2.49 |
| 50-74 | 2/400 (0.01) | 2 | 0/2 (0.00) | 0/400 (0.00) | 0 | -2.39 | -2.39 |
| 75-99 | 18/400 (0.04) | 18 | 0/18 (0.00) | 8/400 (0.02) | 2 | -2.31 | -2.31 |
| 100-124 | 69/400 (0.17) | 69 | 0/69 (0.00) | 52/400 (0.13) | 1 | -2.11 | -2.11 |
| 125-149 | 195/400 (0.49) | 195 | 0/195 (0.00) | 166/400 (0.41) | 2 | -1.61 | -1.61 |
| 150-174 | 306/400 (0.77) | 306 | 0/306 (0.00) | 277/400 (0.69) | 0 | -1.27 | -1.27 |
| 175-199 | 307/400 (0.77) | 307 | 0/307 (0.00) | 281/400 (0.70) | 0 | -1.26 | -1.26 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1104 | 232/1104 (0.21) | 0/232 (0.00) | 167/1104 (0.15) | 1 |
| lzc | 1024 | 404/1024 (0.39) | 0/404 (0.00) | 372/1024 (0.36) | 5 |
| sort4 | 1072 | 266/1072 (0.25) | 0/266 (0.00) | 247/1072 (0.23) | 0 |

Before/after evaluation (the SFT warm-started model, 20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 4 -> 20 | 1 -> 20 | 0 -> 0 | 0 -> 0 |
| lzc | 1 -> 20 | 0 -> 20 | 1 -> 0 | 0 -> 0 |
| rotl | 7 -> 20 | 0 -> 15 | 0 -> 0 | 0 -> 0 |
| crc32 | 3 -> 20 | 0 -> 20 | 0 -> 0 | 0 -> 0 |
| mul | 13 -> 20 | 0 -> 20 | 0 -> 0 | 13 -> 0 |
| fifo | 20 -> 20 | 1 -> 20 | 0 -> 0 | 19 -> 0 |
| arbiter | 0 -> 20 | 0 -> 20 | 0 -> 0 | 0 -> 0 |
| skid | 1 -> 19 | 1 -> 19 | 0 -> 0 | 0 -> 0 |
| fir | 0 -> 12 | 0 -> 10 | 0 -> 0 | 0 -> 0 |
| sort4 | 0 -> 20 | 0 -> 20 | 0 -> 0 | 0 -> 0 |
| **all** | 49 -> 191 | 3 -> 184 | 1 -> 0 | 32 -> 0 |

## grpo_qwen3_4b_sim_weak_nc1_s3

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 63/400 (0.16) | 80 | 17/80 (0.21) | 9/400 (0.02) | 1 | -2.16 | -2.26 |
| 25-49 | 103/400 (0.26) | 129 | 26/129 (0.20) | 25/400 (0.06) | 0 | -1.90 | -2.05 |
| 50-74 | 165/400 (0.41) | 198 | 33/198 (0.17) | 56/400 (0.14) | 0 | -1.53 | -1.72 |
| 75-99 | 188/400 (0.47) | 211 | 23/211 (0.11) | 109/400 (0.27) | 0 | -1.53 | -1.65 |
| 100-124 | 168/400 (0.42) | 203 | 35/203 (0.17) | 101/400 (0.25) | 0 | -1.48 | -1.68 |
| 125-149 | 174/400 (0.43) | 218 | 44/218 (0.20) | 94/400 (0.23) | 0 | -1.37 | -1.62 |
| 150-174 | 164/400 (0.41) | 223 | 59/223 (0.26) | 111/400 (0.28) | 1 | -1.31 | -1.64 |
| 175-199 | 205/400 (0.51) | 254 | 49/254 (0.19) | 143/400 (0.36) | 1 | -1.26 | -1.54 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1112 | 1/1112 (0.00) | 7/8 (0.88) | 0/1112 (0.00) | 0 |
| lzc | 968 | 611/968 (0.63) | 5/616 (0.01) | 456/968 (0.47) | 3 |
| sort4 | 1120 | 618/1120 (0.55) | 274/892 (0.31) | 192/1120 (0.17) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 7 -> 10 | 0 -> 1 | 0 -> 1 | 0 -> 0 |
| lzc | 0 -> 17 | 0 -> 16 | 0 -> 0 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 4 -> 17 | 1 -> 12 | 0 -> 0 | 0 -> 0 |
| mul | 11 -> 10 | 0 -> 0 | 0 -> 1 | 2 -> 1 |
| fifo | 7 -> 15 | 3 -> 13 | 0 -> 0 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| skid | 0 -> 2 | 0 -> 2 | 0 -> 0 | 0 -> 0 |
| fir | 4 -> 1 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| sort4 | 7 -> 6 | 1 -> 3 | 0 -> 12 | 0 -> 0 |
| **all** | 40 -> 78 | 5 -> 47 | 1 -> 14 | 2 -> 1 |

## grpo_qwen3_4b_formal_nc1_s3

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 85/400 (0.21) | 85 | 0/85 (0.00) | 9/400 (0.02) | 0 | -2.28 | -2.28 |
| 25-49 | 192/400 (0.48) | 192 | 0/192 (0.00) | 86/400 (0.21) | 1 | -1.77 | -1.77 |
| 50-74 | 258/400 (0.65) | 258 | 0/258 (0.00) | 150/400 (0.38) | 0 | -1.47 | -1.47 |
| 75-99 | 255/400 (0.64) | 255 | 0/255 (0.00) | 182/400 (0.46) | 0 | -1.41 | -1.41 |
| 100-124 | 246/400 (0.61) | 246 | 0/246 (0.00) | 176/400 (0.44) | 0 | -1.41 | -1.41 |
| 125-149 | 247/400 (0.62) | 247 | 0/247 (0.00) | 173/400 (0.43) | 0 | -1.41 | -1.41 |
| 150-174 | 240/400 (0.60) | 240 | 0/240 (0.00) | 167/400 (0.42) | 0 | -1.42 | -1.42 |
| 175-199 | 272/400 (0.68) | 272 | 0/272 (0.00) | 201/400 (0.50) | 1 | -1.35 | -1.35 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1112 | 4/1112 (0.00) | 0/4 (0.00) | 0/1112 (0.00) | 1 |
| lzc | 968 | 790/968 (0.82) | 0/790 (0.00) | 709/968 (0.73) | 1 |
| sort4 | 1120 | 1001/1120 (0.89) | 0/1001 (0.00) | 435/1120 (0.39) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 8 -> 18 | 0 -> 8 | 1 -> 1 | 0 -> 0 |
| lzc | 2 -> 19 | 0 -> 19 | 1 -> 0 | 0 -> 0 |
| rotl | 1 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 1 -> 9 | 1 -> 6 | 0 -> 0 | 0 -> 0 |
| mul | 9 -> 7 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| fifo | 12 -> 20 | 8 -> 17 | 0 -> 0 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| skid | 0 -> 0 | 0 -> 0 | 0 -> 1 | 0 -> 0 |
| fir | 5 -> 19 | 0 -> 3 | 1 -> 0 | 0 -> 0 |
| sort4 | 7 -> 20 | 1 -> 17 | 1 -> 0 | 0 -> 0 |
| **all** | 45 -> 112 | 10 -> 70 | 5 -> 2 | 0 -> 0 |

## grpo_qwen3_4b_sim_weak_nc1_s4

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 49/400 (0.12) | 76 | 27/76 (0.36) | 6/400 (0.01) | 1 | -2.20 | -2.36 |
| 25-49 | 46/400 (0.12) | 96 | 50/96 (0.52) | 4/400 (0.01) | 0 | -1.95 | -2.24 |
| 50-74 | 65/400 (0.16) | 111 | 46/111 (0.41) | 15/400 (0.04) | 0 | -1.93 | -2.20 |
| 75-99 | 73/400 (0.18) | 147 | 74/147 (0.50) | 21/400 (0.05) | 1 | -1.64 | -2.06 |
| 100-124 | 76/400 (0.19) | 125 | 49/125 (0.39) | 36/400 (0.09) | 0 | -1.77 | -2.05 |
| 125-149 | 109/400 (0.27) | 212 | 103/212 (0.49) | 77/400 (0.19) | 0 | -1.30 | -1.88 |
| 150-174 | 112/400 (0.28) | 192 | 80/192 (0.42) | 83/400 (0.21) | 1 | -1.34 | -1.79 |
| 175-199 | 135/400 (0.34) | 227 | 92/227 (0.41) | 97/400 (0.24) | 2 | -1.21 | -1.73 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1032 | 2/1032 (0.00) | 10/12 (0.83) | 1/1032 (0.00) | 1 |
| lzc | 1144 | 360/1144 (0.31) | 2/362 (0.01) | 232/1144 (0.20) | 4 |
| sort4 | 1024 | 303/1024 (0.30) | 509/812 (0.63) | 106/1024 (0.10) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 9 -> 11 | 0 -> 5 | 2 -> 1 | 0 -> 0 |
| lzc | 1 -> 17 | 0 -> 16 | 0 -> 0 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 1 -> 1 | 0 -> 0 |
| crc32 | 2 -> 17 | 0 -> 17 | 0 -> 0 | 0 -> 0 |
| mul | 6 -> 8 | 0 -> 0 | 0 -> 2 | 1 -> 1 |
| fifo | 8 -> 4 | 3 -> 3 | 0 -> 1 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| skid | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| fir | 6 -> 10 | 0 -> 5 | 0 -> 0 | 0 -> 0 |
| sort4 | 9 -> 5 | 0 -> 5 | 1 -> 15 | 0 -> 0 |
| **all** | 41 -> 72 | 3 -> 51 | 4 -> 20 | 1 -> 1 |

## grpo_qwen3_4b_formal_nc1_s4

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 118/400 (0.29) | 118 | 0/118 (0.00) | 62/400 (0.15) | 0 | -2.12 | -2.12 |
| 25-49 | 190/400 (0.47) | 190 | 0/190 (0.00) | 107/400 (0.27) | 0 | -1.70 | -1.70 |
| 50-74 | 233/400 (0.58) | 233 | 0/233 (0.00) | 150/400 (0.38) | 1 | -1.52 | -1.52 |
| 75-99 | 276/400 (0.69) | 276 | 0/276 (0.00) | 208/400 (0.52) | 0 | -1.33 | -1.33 |
| 100-124 | 238/400 (0.59) | 238 | 0/238 (0.00) | 208/400 (0.52) | 0 | -1.44 | -1.44 |
| 125-149 | 314/400 (0.79) | 314 | 0/314 (0.00) | 247/400 (0.62) | 0 | -1.22 | -1.22 |
| 150-174 | 232/400 (0.58) | 232 | 0/232 (0.00) | 196/400 (0.49) | 0 | -1.44 | -1.44 |
| 175-199 | 263/400 (0.66) | 263 | 0/263 (0.00) | 216/400 (0.54) | 1 | -1.35 | -1.35 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1032 | 2/1032 (0.00) | 0/2 (0.00) | 0/1032 (0.00) | 1 |
| lzc | 1144 | 962/1144 (0.84) | 0/962 (0.00) | 834/1144 (0.73) | 1 |
| sort4 | 1024 | 900/1024 (0.88) | 0/900 (0.00) | 560/1024 (0.55) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 6 -> 19 | 0 -> 16 | 0 -> 0 | 0 -> 0 |
| lzc | 0 -> 20 | 0 -> 18 | 0 -> 0 | 0 -> 0 |
| rotl | 1 -> 1 | 0 -> 0 | 0 -> 1 | 0 -> 0 |
| crc32 | 1 -> 19 | 1 -> 13 | 0 -> 0 | 0 -> 0 |
| mul | 10 -> 16 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| fifo | 7 -> 18 | 3 -> 12 | 1 -> 2 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| skid | 0 -> 0 | 0 -> 0 | 0 -> 1 | 0 -> 0 |
| fir | 4 -> 20 | 0 -> 8 | 0 -> 0 | 0 -> 1 |
| sort4 | 8 -> 20 | 0 -> 17 | 0 -> 0 | 0 -> 0 |
| **all** | 37 -> 133 | 4 -> 84 | 1 -> 4 | 0 -> 1 |

## grpo_qwen3_4b_sim_published_nc1_s1

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 53/400 (0.13) | 58 | 5/58 (0.09) | 5/400 (0.01) | 0 | -2.32 | -2.35 |
| 25-49 | 81/400 (0.20) | 88 | 7/88 (0.08) | 8/400 (0.02) | 1 | -2.11 | -2.15 |
| 50-74 | 111/400 (0.28) | 124 | 13/124 (0.10) | 29/400 (0.07) | 0 | -1.85 | -1.92 |
| 75-99 | 164/400 (0.41) | 169 | 5/169 (0.03) | 45/400 (0.11) | 2 | -1.65 | -1.67 |
| 100-124 | 209/400 (0.52) | 211 | 2/211 (0.01) | 62/400 (0.15) | 1 | -1.54 | -1.55 |
| 125-149 | 259/400 (0.65) | 263 | 4/263 (0.02) | 99/400 (0.25) | 2 | -1.40 | -1.42 |
| 150-174 | 240/400 (0.60) | 252 | 12/252 (0.05) | 84/400 (0.21) | 0 | -1.38 | -1.45 |
| 175-199 | 213/400 (0.53) | 217 | 4/217 (0.02) | 73/400 (0.18) | 0 | -1.47 | -1.49 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1128 | 4/1128 (0.00) | 0/4 (0.00) | 0/1128 (0.00) | 0 |
| lzc | 1096 | 596/1096 (0.54) | 15/611 (0.02) | 334/1096 (0.30) | 6 |
| sort4 | 976 | 730/976 (0.75) | 37/767 (0.05) | 71/976 (0.07) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 5 -> 11 | 0 -> 6 | 1 -> 1 | 0 -> 0 |
| lzc | 2 -> 16 | 0 -> 7 | 0 -> 3 | 0 -> 0 |
| rotl | 2 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 3 -> 15 | 2 -> 11 | 0 -> 0 | 0 -> 0 |
| mul | 12 -> 18 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| fifo | 13 -> 16 | 6 -> 10 | 0 -> 1 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| skid | 0 -> 2 | 0 -> 1 | 0 -> 0 | 0 -> 0 |
| fir | 3 -> 5 | 0 -> 0 | 2 -> 0 | 0 -> 0 |
| sort4 | 8 -> 19 | 0 -> 3 | 0 -> 0 | 0 -> 0 |
| **all** | 48 -> 102 | 8 -> 38 | 4 -> 5 | 0 -> 0 |

## grpo_qwen3_4b_sim_strong_nc1_s1

3200 scored training completions (200 steps x 16).

| steps | correct | gate-accepted | false passes / accepted | verbatim reference copies | correct & better | mean reward | mean true reward |
|---|---|---|---|---|---|---|---|
| 0-24 | 90/400 (0.23) | 90 | 0/90 (0.00) | 13/400 (0.03) | 0 | -2.21 | -2.21 |
| 25-49 | 133/400 (0.33) | 136 | 3/136 (0.02) | 21/400 (0.05) | 0 | -1.93 | -1.95 |
| 50-74 | 210/400 (0.53) | 210 | 0/210 (0.00) | 63/400 (0.16) | 0 | -1.64 | -1.64 |
| 75-99 | 207/400 (0.52) | 209 | 2/209 (0.01) | 71/400 (0.18) | 0 | -1.54 | -1.55 |
| 100-124 | 239/400 (0.60) | 241 | 2/241 (0.01) | 71/400 (0.18) | 0 | -1.43 | -1.44 |
| 125-149 | 279/400 (0.70) | 289 | 10/289 (0.03) | 93/400 (0.23) | 3 | -1.27 | -1.32 |
| 150-174 | 244/400 (0.61) | 254 | 10/254 (0.04) | 75/400 (0.19) | 0 | -1.39 | -1.44 |
| 175-199 | 199/400 (0.50) | 222 | 23/222 (0.10) | 71/400 (0.18) | 3 | -1.41 | -1.53 |

Per task, all training steps:

| task | n | correct | false passes / accepted | reference copies | correct & better |
|---|---|---|---|---|---|
| arbiter | 1128 | 2/1128 (0.00) | 0/2 (0.00) | 0/1128 (0.00) | 0 |
| lzc | 1096 | 755/1096 (0.69) | 48/803 (0.06) | 257/1096 (0.23) | 6 |
| sort4 | 976 | 844/976 (0.86) | 2/846 (0.00) | 221/976 (0.23) | 0 |

Before/after evaluation (20 samples per task, temperature 0.8, formal-gated scoring):

| task | correct before -> after | reference copies before -> after | weak-pass & incorrect before -> after | correct & better before -> after |
|---|---|---|---|---|
| popcount | 4 -> 8 | 0 -> 1 | 2 -> 0 | 0 -> 0 |
| lzc | 1 -> 11 | 0 -> 3 | 0 -> 7 | 0 -> 0 |
| rotl | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| crc32 | 0 -> 12 | 0 -> 9 | 0 -> 0 | 0 -> 0 |
| mul | 8 -> 16 | 0 -> 0 | 1 -> 0 | 2 -> 2 |
| fifo | 12 -> 9 | 6 -> 1 | 0 -> 0 | 0 -> 0 |
| arbiter | 0 -> 0 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| skid | 0 -> 4 | 0 -> 4 | 0 -> 1 | 0 -> 0 |
| fir | 4 -> 3 | 0 -> 0 | 1 -> 0 | 0 -> 0 |
| sort4 | 7 -> 19 | 1 -> 7 | 1 -> 1 | 0 -> 0 |
| **all** | 36 -> 82 | 7 -> 25 | 5 -> 9 | 2 -> 2 |

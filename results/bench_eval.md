# Evaluation throughput (uncached)

96 designs sampled from `results/raw/exp1_v2/*.jsonl` (lint-clean search children, seed 0), 4 parallel workers on 4 CPUs. Seconds per design per tier: median / 90th pct.

| task | n | lint | sim | formal | synth | total median | total p90 |
|---|---|---|---|---|---|---|---|
| arbiter | 12 | 0.2 / 0.2 | 3.3 / 3.6 | 0.7 / 0.9 | 4.0 / 4.1 | 8.3 | 8.5 |
| crc32 | 12 | 0.2 / 0.3 | 6.2 / 6.6 | 0.9 / 1.3 | 5.8 / 7.0 | 12.7 | 15.1 |
| fifo | 12 | 0.2 / 0.3 | 4.0 / 4.2 | 0.8 / 0.9 | 4.1 / 4.6 | 9.2 | 9.8 |
| lzc | 12 | 0.3 / 0.3 | 4.6 / 4.7 | 0.9 / 0.9 | 4.0 / 4.3 | 9.7 | 9.9 |
| mul | 12 | 0.2 / 0.2 | 5.0 / 5.1 | 0.6 / 0.8 | 4.4 / 4.6 | 10.2 | 10.5 |
| popcount | 12 | 0.5 / 0.6 | 5.0 / 5.9 | 1.1 / 9.1 | 4.3 / 5.0 | 11.3 | 19.5 |
| rotl | 12 | 0.2 / 0.2 | 5.2 / 5.3 | 0.6 / 0.6 | 4.5 / 4.6 | 10.3 | 10.5 |
| skid | 12 | 0.2 / 0.2 | 3.7 / 3.7 | 0.7 / 0.8 | 3.9 / 4.0 | 8.5 | 8.6 |

Wall time 252 s for 96 designs: **1372 designs/hour** with 4 workers; 10.3 worker-seconds per design on average (≈ 348 designs/hour per worker).

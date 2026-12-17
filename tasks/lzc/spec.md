# lzc — leading-zero count

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_data` | in | `W` | Input word, sampled every rising edge. |
| `out_count` | out | `$clog2(W+1)` | Number of consecutive 0 bits starting at the MSB (`in_data[W-1]`) of the word sampled `L` cycles earlier. `W` when the word is zero. |

Parameter `W` (default 32). Module name, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset, no valid. For every cycle `t >= L`:
`out_count(t) = lzc(in_data(t - L))`. Allowed latencies: 1 to 3 (reference: 1). Outputs in the first `L` cycles
are unspecified.

## Forbidden

Changing the result for any input (including zero); interface changes; `initial`, `$random`, simulation- or
formal-only constructs.

# prienc — priority encoder (lowest set bit)

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_data` | in | `W` | Input word, sampled every rising edge. |
| `out_idx` | out | `$clog2(W)` | Index of the lowest set bit (the set bit closest to `in_data[0]`) of the word sampled `L` cycles earlier. `0` when the word is zero. |
| `out_valid` | out | 1 | `1` when that word is non-zero, else `0`. |

Parameter `W` (default 32). Module name, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset, no valid input. For every cycle `t >= L`:
`out_valid(t) = (in_data(t - L) != 0)` and `out_idx(t)` = index of the lowest set bit of `in_data(t - L)`
(`0` if none). Allowed latencies: 1 to 3 (reference: 1). Outputs in the first `L` cycles are unspecified.

## Forbidden

Changing the result for any input (including zero); interface changes; `initial`, `$random`, simulation- or
formal-only constructs.

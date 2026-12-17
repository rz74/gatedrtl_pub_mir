# max8 — maximum of 8 lanes

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_data` | in | `8*W` | Eight unsigned `W`-bit lanes; lane `i` is `in_data[i*W +: W]`. Sampled every rising edge. |
| `out_max` | out | `W` | The largest lane value of the word sampled `L` cycles earlier. |
| `out_idx` | out | 3 | Index of a lane holding that value; the lowest such index when several lanes tie. |

Parameter `W` (default 16). Module name, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset. For every cycle `t >= L`: `out_max(t) = max_i lane_i(t - L)`
and `out_idx(t) = min { i : lane_i(t - L) == out_max(t) }`. Allowed latencies: 1 to 3 (reference: 1). Outputs in
the first `L` cycles are unspecified.

## Forbidden

Changing the result for any input (including ties); interface changes; `initial`, `$random`, simulation- or
formal-only constructs.

# median5 — median of five lanes

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_data` | in | `5*W` | Five unsigned `W`-bit elements; element `i` is `in_data[W*i +: W]`. Sampled every rising edge. |
| `out_med` | out | `W` | The median of the five elements: the third smallest (duplicates counted). |

Parameter `W` (default 8). Module name, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset. For every cycle `t >= L`, `out_med(t)` is the median of the five
elements of `in_data(t-L)`, i.e. element 2 of their ascending sort. Allowed latencies 1 to 4 (reference 1).
Outputs in the first `L` cycles are unspecified.

## Forbidden

A wrong result for any input (including inputs with equal elements); interface changes; `initial`, `$random`,
simulation- or formal-only constructs.

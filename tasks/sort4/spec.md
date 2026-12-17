# sort4 — 4-element sorting network

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_data` | in | `4*W` | Four unsigned `W`-bit elements; element `i` is `in_data[W*i +: W]`. Sampled every rising edge. |
| `out_data` | out | `4*W` | The same four elements in ascending order: `out_data[W*0 +: W]` is the smallest. |

Parameter `W` (default 8). Module name, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset. For every cycle `t >= L`, `out_data(t)` is the ascending sort of
the four elements of `in_data(t-L)` (duplicates kept). Allowed latencies 1 to 4 (reference 1).

## Forbidden

Dropping, duplicating or altering elements for any input; interface changes; `initial`, `$random`,
sim/formal-only constructs.

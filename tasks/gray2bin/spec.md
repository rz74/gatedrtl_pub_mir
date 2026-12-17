# gray2bin — Gray code to binary

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_data` | in | `W` | Gray-coded word, sampled every rising edge. |
| `out_data` | out | `W` | Binary value of the word sampled `L` cycles earlier. |

Parameter `W` (default 32). Module name, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset, no valid. For every cycle `t >= L`:
`out_data(t) = b` where, for `g = in_data(t - L)`, `b[W-1] = g[W-1]` and `b[i] = b[i+1] ^ g[i]` for `i < W-1`
(each binary bit is the XOR of all Gray bits at and above it; the inverse of `g = b ^ (b >> 1)`).
Allowed latencies: 1 to 3 (reference: 1). Outputs in the first `L` cycles are unspecified.

## Forbidden

Changing the result for any input; interface changes; `initial`, `$random`, simulation- or formal-only constructs.

# rotl — barrel rotator (rotate left)

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_data` | in | `W` | Data word. |
| `amt` | in | `$clog2(W)` | Rotate amount, 0 to `W-1`. |
| `out_data` | out | `W` | `in_data` rotated left by `amt` (bit `i` moves to bit `(i + amt) mod W`), for the inputs sampled `L` cycles earlier. |

Parameter `W` (power of two, default 32). Module name, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset. For every cycle `t >= L`:
`out_data(t) = rotl(in_data(t-L), amt(t-L))`. Allowed latencies 1 to 3 (reference 1).

## Forbidden

Changing the result for any (data, amount) pair; interface changes; `initial`, `$random`, sim/formal-only constructs.

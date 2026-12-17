# mod3 — remainder modulo 3

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_x` | in | `W` | Unsigned operand, sampled every rising edge. |
| `out_r` | out | 2 | `in_x mod 3` of the operand sampled `L` cycles earlier (0, 1 or 2). |

Parameter `W` (default 32), at least 4. Module name, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset. For every cycle `t >= L`: `out_r(t) = in_x(t - L) mod 3`, with
`in_x` read as an unsigned integer; `out_r` is never 3. Allowed latencies: 1 to 3 (reference: 1). Outputs in the
first `L` cycles are unspecified.

## Forbidden

Changing the result for any operand; interface changes; `initial`, `$random`, simulation- or formal-only
constructs.

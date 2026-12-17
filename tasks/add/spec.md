# add — unsigned adder with carry-out

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_a`, `in_b` | in | `W` | Unsigned operands, sampled every rising edge. |
| `out_sum` | out | `W+1` | Full sum `in_a + in_b` (bit `W` is the carry-out) of the operands sampled `L` cycles earlier. |

Parameter `W` (default 32). Module name, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset, no valid. For every cycle `t >= L`:
`out_sum(t) = in_a(t - L) + in_b(t - L)` (exact, `W+1` bits). Allowed latencies: 1 to 3 (reference: 1). Outputs
in the first `L` cycles are unspecified.

## Forbidden

Changing the result for any operand pair (including the carry-out); interface changes; `initial`, `$random`,
simulation- or formal-only constructs.

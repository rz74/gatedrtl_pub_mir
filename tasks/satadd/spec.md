# satadd — signed saturating adder

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_a`, `in_b` | in | `W` | Signed (two's complement) operands, sampled every rising edge. |
| `out_sum` | out | `W` | Saturated sum (two's complement) of the operands sampled `L` cycles earlier. |

Parameter `W` (default 16). Module name, parameter and ports must not change (the ports are declared as plain
`logic [W-1:0]` vectors and carry two's complement values).

## Behavior

Fully pipelined, initiation interval 1, no reset, no valid. For every cycle `t >= L`:
`out_sum(t) = clamp(in_a(t - L) + in_b(t - L), -2^(W-1), 2^(W-1) - 1)`, where the sum is the exact (W+1-bit)
signed sum. Allowed latencies: 1 to 3 (reference: 1). Outputs in the first `L` cycles are unspecified.

## Forbidden

Changing the result for any operand pair (including positive and negative overflow); interface changes;
`initial`, `$random`, simulation- or formal-only constructs.

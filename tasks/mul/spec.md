# mul — pipelined unsigned multiplier

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `a`, `b` | in | `W` | Unsigned operands, sampled every rising edge. |
| `p` | out | `2*W` | Full product `a * b` of the operands sampled `L` cycles earlier. |

Parameter `W` (default 10). Module name, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset. For every cycle `t >= L`: `p(t) = a(t-L) * b(t-L)` (exact,
`2W` bits). Allowed latencies 1 to 4 (reference 1).

## Forbidden

Truncating or approximating the product for any operand pair; interface changes; `initial`, `$random`,
sim/formal-only constructs.

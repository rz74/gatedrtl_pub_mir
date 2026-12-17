# popcount — population count

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. All behavior is relative to rising edges. |
| `in_data` | in | `W` | Input word, sampled on every rising edge. |
| `out_count` | out | `$clog2(W+1)` | Number of 1 bits in `in_data` sampled `L` cycles earlier. |

Parameter `W` (default 64). The module name, parameter name, and port list must not change.

## Behavior

The design is fully pipelined: a new `in_data` is accepted every cycle (initiation interval 1). For every cycle
`t >= L`, `out_count(t) = popcount(in_data(t - L))`, where `L` is the design's latency in cycles. `L` may be any
value in the task's allowed set (1 to 4); the reference has `L = 1`. There is no reset and no valid signal; outputs
during the first `L` cycles are unspecified.

## Forbidden

- Changing the result for any input value (all `2^W` inputs are in scope).
- Changing the interface, adding ports, using `initial` blocks, `$random`, or simulation/formal-only constructs.

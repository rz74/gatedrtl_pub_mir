# therm2bin — thermometer-to-binary decoder with error flag

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_t` | in | `N` | Thermometer code, sampled every rising edge. |
| `out_cnt` | out | `clog2(N+1)` | Decoded count of the word sampled `L` cycles earlier, or 0 if that word was malformed. |
| `out_err` | out | 1 | 1 if that word was not a valid thermometer code. |

Parameter `N` (default 31), at least 3. Module name, parameter and ports must not change.

## Behavior

A valid thermometer code with count `c` (`0 <= c <= N`) has bits `0 .. c-1` set and all bits above clear, i.e.
`in_t == 2^c - 1`. Fully pipelined, initiation interval 1, no reset. For every cycle `t >= L`, with
`x = in_t(t - L)`: if `x == 2^c - 1` for some `c`, then `out_cnt(t) = c` and `out_err(t) = 0`; otherwise (some 0
bit lies below a 1 bit) `out_cnt(t) = 0` and `out_err(t) = 1`. Allowed latencies: 1 to 3 (reference: 1). Outputs
in the first `L` cycles are unspecified.

## Forbidden

Changing the result for any input word (including malformed ones); interface changes; `initial`, `$random`,
simulation- or formal-only constructs.

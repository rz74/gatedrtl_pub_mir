# normalize — floating-point-style normalization

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_data` | in | `W` | Input word, sampled every rising edge. |
| `out_data` | out | `W` | The word sampled `L` cycles earlier, shifted left (zeros fill from the LSB) until its MSB (`out_data[W-1]`) is 1. Zero stays zero. |
| `out_shift` | out | `$clog2(W+1)` | The shift amount used: the number of leading zero bits of the input word (counted from `in_data[W-1]`). `W` when the word is zero. |

Parameter `W` (default 32). Module name, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset, no valid. For every cycle `t >= L`, with `x = in_data(t - L)`
and `s` = number of leading zeros of `x` (`W` if `x == 0`):

- `out_shift(t) = s`
- `out_data(t) = (x << s) mod 2^W` (so `out_data(t) = 0` when `x == 0`)

Allowed latencies: 1 to 3 (reference: 1). Outputs in the first `L` cycles are unspecified.

## Forbidden

Changing the result for any input (including zero); interface changes; `initial`, `$random`, simulation- or
formal-only constructs.

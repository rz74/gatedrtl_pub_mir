# bin2bcd — binary to BCD conversion

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_data` | in | `W` | Unsigned binary input, sampled every rising edge. |
| `out_bcd` | out | `4*D` | The value of the input sampled `L` cycles earlier in packed BCD: decimal digit `j` (units = 0) in `out_bcd[4*j +: 4]`, each digit 0..9, leading digits 0. |

Parameter `W` (default 10). `D` is the number of decimal digits of the largest input `2^W - 1`, computed as
`D = (W * 30103) / 100000 + 1` with integer division (`floor(W * log10(2)) + 1`; exact for every `W` up to
well beyond 1000). Examples: W = 8 -> D = 3, W = 10 -> D = 4, W = 12 -> D = 4, W = 14 -> D = 5. The port is
declared `output logic [4*((W * 30103) / 100000 + 1)-1:0] out_bcd`. Module name, parameter and ports must not
change.

## Behavior

Fully pipelined, initiation interval 1, no reset, no valid. For every cycle `t >= L`, with `x = in_data(t - L)`:
`out_bcd(t)[4*j +: 4] = (x / 10^j) mod 10` for `j = 0 .. D-1`. Allowed latencies: 1 to 3 (reference: 1). Outputs
in the first `L` cycles are unspecified.

## Forbidden

Changing the result for any input; interface changes; `initial`, `$random`, simulation- or formal-only
constructs.

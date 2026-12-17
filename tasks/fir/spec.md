# fir — 8-tap symmetric FIR filter

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `x` | in | `W` | Input sample, signed two's complement, sampled every rising edge. |
| `y` | out | 16 | Filter output, signed two's complement. |

Parameter `W` (default 8). Module name, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset. With coefficients
`h = (-2, -5, 11, 60, 60, 11, -5, -2)` and latency `L`, for every cycle `t >= L + 7`:

    y(t) = h[0]*x(t-L) + h[1]*x(t-L-1) + ... + h[7]*x(t-L-7)

computed exactly (the result always fits in 16 signed bits for 8-bit inputs). Allowed latencies 1 to 4
(reference 1). Outputs before the 8-sample window is filled are unspecified. The output must depend only on the
last 8 samples, from any power-on state (no reset).

## Forbidden

Rounding, truncating or saturating any intermediate or final value; changing coefficients; interface changes;
`initial`, `$random`, sim/formal-only constructs.

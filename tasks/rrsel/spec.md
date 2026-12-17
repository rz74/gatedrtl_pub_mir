# rrsel — round-robin select

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `in_req` | in | `N` | Request bits; position `i` requests when `in_req[i]` is 1. Sampled every rising edge. |
| `in_ptr` | in | `clog2(N)` | Highest-priority position for this word. |
| `out_gnt` | out | `N` | One-hot grant for the word sampled `L` cycles earlier, or all zeros when no position requested. |

Parameter `N` (default 16), a power of two, at least 4. Module name, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset, no state: the pointer is an input, so the select is purely
combinational between the registers. Priority runs cyclically from the pointer: positions `in_ptr`, `in_ptr+1`,
..., `N-1`, `0`, ..., `in_ptr-1`. For every cycle `t >= L`, with `r = in_req(t - L)` and `p = in_ptr(t - L)`:
`out_gnt(t)` has exactly bit `i` set, where `i` is the first position in that order with `r[i] = 1`; if `r = 0`,
`out_gnt(t) = 0`. Allowed latencies: 1 to 3 (reference: 1). Outputs in the first `L` cycles are unspecified.

## Forbidden

Changing the result for any request word and pointer (including wrap-around and an empty request word); interface
changes; `initial`, `$random`, simulation- or formal-only constructs.

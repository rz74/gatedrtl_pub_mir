# crc32 — CRC-32 state update

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `crc_in` | in | 32 | Current CRC register value (no pre/post inversion is applied by this block). |
| `data` | in | `DW` | Data word; bit 0 is consumed first (reflected / LSB-first, as in IEEE 802.3). |
| `crc_out` | out | 32 | CRC register after consuming all `DW` data bits, for the inputs sampled `L` cycles earlier. |

Polynomial 0x04C11DB7 in reflected form (0xEDB88320). One bit step: `c = (c >> 1) ^ (0xEDB88320 if (c ^ d) & 1 else 0)`
for `d` = data bits 0, 1, …, DW-1. Parameter `DW` (default 32). Module, parameter and ports must not change.

## Behavior

Fully pipelined, initiation interval 1, no reset. For every cycle `t >= L`:
`crc_out(t) = update(crc_in(t-L), data(t-L))`. Allowed latencies 1 to 3 (reference 1).

## Forbidden

Changing the result for any (crc_in, data) pair; interface changes; `initial`, `$random`, sim/formal-only constructs.

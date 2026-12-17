# fifo — synchronous valid/ready FIFO

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `rst` | in | 1 | Synchronous active-high reset. After reset the FIFO is empty. |
| `in_valid`, `in_ready`, `in_data` | in, out, in | 1, 1, `DW` | Input stream. An item is accepted on a rising edge where `in_valid && in_ready`. |
| `out_valid`, `out_ready`, `out_data` | out, in, out | 1, 1, `DW` | Output stream. An item is delivered on a rising edge where `out_valid && out_ready`. |

Parameters `DW` (default 16) and `DEPTH` (default 8). Module, parameters and ports must not change.

## Behavior (all must hold for every input sequence, outside reset)

1. **Order and integrity.** The k-th delivered item equals the k-th accepted item, for every k. No item is
   delivered that was not accepted, and an item is not delivered in the same cycle it is accepted.
2. **Capacity.** `in_ready` is high in every cycle in which fewer than `DEPTH` items are stored.
3. **Progress.** When at least one item is stored, `out_valid` is high no later than 2 cycles after the oldest
   stored item became the oldest (it was accepted, or the previous item was delivered, whichever is later),
   and stays high until that item is delivered.
4. **Stream protocol.** While `out_valid && !out_ready`, `out_valid` and `out_data` hold their values in the next cycle.
5. `in_ready` may depend on `out_ready` (a simultaneous push and pop when full is allowed but not required).

## Forbidden

Interface changes; `initial`, `$random`, sim/formal-only constructs; behavior that depends on power-on state
after a reset.

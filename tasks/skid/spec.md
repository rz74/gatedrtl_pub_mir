# skid — skid buffer (registered valid/ready pipeline slice)

## Interface

Same stream ports as `fifo` (`clk`, synchronous active-high `rst`, `in_valid/in_ready/in_data`,
`out_valid/out_ready/out_data`), parameter `DW` (default 32).

## Behavior (outside reset)

1. **Order and integrity**, **no phantom output**, **stream protocol hold**: as in `fifo`.
2. **Capacity 2.** `in_ready` is high whenever fewer than 2 items are stored (so the slice sustains one transfer
   per cycle under intermittent backpressure).
3. **Latency 1.** The oldest stored item is presented on the output in the cycle after it becomes the oldest.
4. **Registered outputs** (design intent, not formally checked in this version): `in_ready`, `out_valid` and
   `out_data` should be driven by flip-flops, so the slice breaks combinational paths in both directions.

## Forbidden

Interface changes; `initial`, `$random`, sim/formal-only constructs.

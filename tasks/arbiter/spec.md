# arbiter — fair N-way arbiter

## Interface

| Port | Dir | Width | Description |
|---|---|---|---|
| `clk` | in | 1 | Clock. |
| `rst` | in | 1 | Synchronous active-high reset. |
| `req` | in | `N` | Request lines. A requester holds its request until it is granted. |
| `grant` | out | `N` | Grant lines for the current cycle (combinational in `req` and internal state). |

Parameter `N` (default 8). Module name, parameter and ports must not change.

## Behavior (outside reset)

1. **Safety.** At most one grant per cycle, and only to a requester that is requesting (`grant & ~req == 0`).
2. **Work conservation.** If any request is high, some grant is high in the same cycle.
3. **Bounded waiting.** A request held continuously (and not yet granted) is granted within `N` cycles
   (counting the cycle it was raised).

Any arbitration order that satisfies these properties is acceptable (round-robin, rotating priority, …).

## Forbidden

Interface changes; `initial`, `$random`, sim/formal-only constructs.

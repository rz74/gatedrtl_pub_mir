"""cocotb harness for ``arbiter`` tasks: reactive requesters that hold requests until granted.

Phases (GR_STIM): {cycles, p_raise, rst, persistent}. Requesters listed in ``persistent`` re-request immediately after
being granted (they always want service); others drop the request after a grant and re-raise with p_raise.
Trace written to GR_OUT: per cycle {rst, req, grant}, sampled after inputs settle, before the rising edge.
"""

import json
import os
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, ReadOnly, RisingEdge


@cocotb.test()
async def run_arbiter(dut):
    spec = json.loads(open(os.environ["GR_STIM"]).read())
    rng = random.Random(spec["seed"])
    n = spec["n"]
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    trace = []
    req = 0
    await FallingEdge(dut.clk)
    for ph in spec["phases"]:
        pers = set(ph.get("persistent", []))
        for _ in range(ph["cycles"]):
            rst = int(ph.get("rst", 0))
            for i in range(n):
                if not (req >> i) & 1 and (i in pers or rng.random() < ph["p_raise"]):
                    req |= 1 << i
            if rst:
                req = 0
            dut.rst.value = rst
            dut.req.value = req
            await ReadOnly()
            g = dut.grant.value
            g = int(g) if g.is_resolvable else str(g)
            trace.append({"rst": rst, "req": req, "grant": g})
            await RisingEdge(dut.clk)
            if isinstance(g, int) and not rst:
                req &= ~g      # granted requesters are served; persistent ones re-request next cycle
            await FallingEdge(dut.clk)
    with open(os.environ["GR_OUT"], "w") as f:
        json.dump(trace, f)

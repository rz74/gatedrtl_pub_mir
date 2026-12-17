"""cocotb harness for ``stream_comb`` tasks: drive one input vector per cycle, record outputs every cycle.

Checking is done afterwards in Python (gatedrtl.tiers.sim) so that latency can be inferred and the same
recorded trace can be scored against several expectations. Inputs/outputs are exchanged via JSON files named
by the GR_STIM / GR_OUT environment variables.
"""

import json
import os

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, ReadOnly, RisingEdge

FLUSH = 8  # extra cycles after the last vector so that deep pipelines drain


def _val(sig):
    v = sig.value
    return int(v) if v.is_resolvable else str(v)


@cocotb.test()
async def run_stream(dut):
    spec = json.loads(open(os.environ["GR_STIM"]).read())
    stim, in_ports, out_ports = spec["stim"], spec["inputs"], spec["outputs"]
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    trace = []
    await FallingEdge(dut.clk)
    for k in range(len(stim) + FLUSH):
        vec = stim[k] if k < len(stim) else stim[-1]
        for p in in_ports:
            getattr(dut, p).value = vec[p]
        await RisingEdge(dut.clk)
        await ReadOnly()
        trace.append({p: _val(getattr(dut, p)) for p in out_ports})
        await FallingEdge(dut.clk)
    with open(os.environ["GR_OUT"], "w") as f:
        json.dump(trace, f)

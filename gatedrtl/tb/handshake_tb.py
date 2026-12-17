"""cocotb harness for ``stream_handshake`` tasks: reactive valid/ready source and sink, full per-cycle trace.

The source holds ``in_valid``/``in_data`` until accepted (stream protocol). Source/sink behavior per phase comes
from the stimulus JSON (GR_STIM): list of phases {cycles, p_valid, p_ready, rst}. All signals are recorded once
per cycle after inputs settle and before the rising edge, so the Python checker sees exactly the values the
transfers are decided on. Trace written to GR_OUT.
"""

import json
import os
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, ReadOnly, RisingEdge


def _v(sig):
    v = sig.value
    return int(v) if v.is_resolvable else str(v)


@cocotb.test()
async def run_handshake(dut):
    spec = json.loads(open(os.environ["GR_STIM"]).read())
    rng = random.Random(spec["seed"])
    dw = spec["data_width"]
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    trace = []
    holding = None   # data currently presented and not yet accepted
    await FallingEdge(dut.clk)
    for ph in spec["phases"]:
        for _ in range(ph["cycles"]):
            rst = int(ph.get("rst", 0))
            if rst:
                holding = None
            if holding is None and not rst and rng.random() < ph["p_valid"]:
                holding = rng.getrandbits(dw) if ph.get("data", "random") == "random" else len(trace) % (1 << dw)
            dut.rst.value = rst
            dut.in_valid.value = int(holding is not None)
            dut.in_data.value = holding if holding is not None else rng.getrandbits(dw)
            dut.out_ready.value = int(rng.random() < ph["p_ready"])
            await ReadOnly()
            row = {p: _v(getattr(dut, p)) for p in
                   ("rst", "in_valid", "in_ready", "in_data", "out_valid", "out_ready", "out_data")}
            trace.append(row)
            await RisingEdge(dut.clk)
            if holding is not None and row["in_ready"] == 1 and not rst:
                holding = None
            await FallingEdge(dut.clk)
    with open(os.environ["GR_OUT"], "w") as f:
        json.dump(trace, f)

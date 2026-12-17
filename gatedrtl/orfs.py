"""Helpers to drive OpenROAD-flow-scripts (ORFS) for one candidate in an isolated WORK_HOME."""

from __future__ import annotations

import os
import re
from pathlib import Path

from .candidate import Candidate, _strip_comments
from .task import Task
from .util import RunResult, run

FLOW_HOME = Path(os.environ.get("FLOW_HOME", "/OpenROAD-flow-scripts/flow"))
PLATFORM = "nangate45"
DESIGN_NICK = "gr"


def sdc_text(task: Task) -> str:
    """One SDC shared by proxy STA and the physical flow (ORFS style: virtual IO clock, IO delay = pct * period)."""
    io_pct = float(task.raw.get("io_delay_pct", 0.2))
    clk = task.clock.name if task.clock else "clk"
    return "\n".join([
        f"current_design {task.top}",
        f"set clk_period {task.clock_period_ns}",
        f"set clk_io_pct {io_pct}",
        f"create_clock -name core_clock -period $clk_period [get_ports {clk}]",
        "create_clock -name vclk -period $clk_period",
        "set non_clock_inputs [all_inputs -no_clocks]",
        "set_input_delay [expr $clk_period * $clk_io_pct] -clock vclk $non_clock_inputs",
        "set_output_delay [expr $clk_period * $clk_io_pct] -clock vclk [all_outputs]",
        "",
    ])


_SIGNED_PORT = re.compile(r"\b(input|output|inout)\b[^;,()]*\bsigned\b")


def _unsigned_wrapper(task: Task) -> str:
    """Top module with the task's interface and plain (unsigned) ports around the renamed design. OpenROAD's Verilog
    reader rejects `signed` port declarations in the Yosys netlist; the wrapper is only wires, so area and timing
    are unchanged (signedness inside the design is preserved by the instance)."""
    params = ", ".join(f"parameter int {k} = {v}" for k, v in task.params.items())
    ports = ",\n".join(f"    {'input' if p.dir == 'in' else 'output'} logic [{p.width - 1}:0] {p.name}" for p in task.ports)
    pmap = ", ".join(f".{k}({k})" for k in task.params)
    conns = ", ".join(f".{p.name}({p.name})" for p in task.ports)
    return (f"module {task.top} #({params}) (\n{ports}\n);\n"
            f"    gr_core_{task.top} #({pmap}) u_core ({conns});\nendmodule\n")


def write_design(task: Task, cand: Candidate, workdir: Path, pd_cfg: dict) -> Path:
    if any(_SIGNED_PORT.search(_strip_comments(t)) for _, t in cand.sources):
        src = cand.write(workdir / "src", prefix_modules="gr_core_")
        (workdir / "src" / "gr_wrapper.sv").write_text(_unsigned_wrapper(task))
        src.append(workdir / "src" / "gr_wrapper.sv")
    else:
        src = cand.write(workdir / "src")
    (workdir / "constraint.sdc").write_text(sdc_text(task))
    params = " ".join(f"{k} {v}" for k, v in task.params.items())
    pd = {"CORE_UTILIZATION": 40, "PLACE_DENSITY_LB_ADDON": 0.2, "SYNTH_REPEATABLE_BUILD": 1,
          **task.raw.get("orfs", {}), **pd_cfg}
    if "CORE_AREA" in pd:  # explicit floorplan overrides utilization-driven sizing
        pd.pop("CORE_UTILIZATION", None)
    lines = [
        f"export DESIGN_NAME = {task.top}",
        f"export DESIGN_NICKNAME = {DESIGN_NICK}",
        f"export PLATFORM = {PLATFORM}",
        f"export VERILOG_FILES = {' '.join(str(s) for s in src)}",
        f"export SDC_FILE = {workdir / 'constraint.sdc'}",
        f"export VERILOG_TOP_PARAMS = {params}",
        *[f"export {k} = {v}" for k, v in pd.items() if not k.startswith("_")],
        "",
    ]
    cfg = workdir / "config.mk"
    cfg.write_text("\n".join(lines))
    return cfg


def make(workdir: Path, cfg: Path, target: str, timeout_s: float, threads: int = 1) -> RunResult:
    return run(["make", "-C", str(FLOW_HOME), f"DESIGN_CONFIG={cfg}", f"WORK_HOME={workdir}",
                f"NUM_CORES={threads}", target],
               cwd=workdir, timeout_s=timeout_s, log=workdir / f"make_{target}.log")


def dirs(workdir: Path) -> dict[str, Path]:
    sub = f"{PLATFORM}/{DESIGN_NICK}/base"
    return {k: workdir / k / sub for k in ("results", "logs", "reports", "objects")}

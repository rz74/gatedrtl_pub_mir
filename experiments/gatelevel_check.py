"""Gate-level re-simulation: simulate the *synthesized* ORFS netlist of a candidate with the same testbench tiers.

Used to check whether RTL simulation is a faithful model of the hardware synthesis produces (PUSH_LOG F12). The
netlist (Nangate45 cells) is turned into a simulatable model by importing the cell functions from the Liberty file
with Yosys (`read_liberty -ignore_miss_func`) and flattening.

    python experiments/gatelevel_check.py --task lzc --rtl some_candidate.sv [--tiers strong,weak]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gatedrtl import orfs  # noqa: E402
from gatedrtl.candidate import Candidate  # noqa: E402
from gatedrtl.task import REPO_ROOT, load_task  # noqa: E402
from gatedrtl.tiers import sim  # noqa: E402
from gatedrtl.tiers import synth as synth_tier  # noqa: E402
from gatedrtl.util import run  # noqa: E402


def gate_level_model(task, cand, work: Path) -> Path:
    # synthesize directly (no lint gate: the point is to examine designs lint may reject)
    synth_dir = work / "synth"
    res = synth_tier.evaluate(task, cand, synth_dir, {})
    if not res["ok"]:
        raise RuntimeError(f"synthesis failed: {res.get('errors')}")
    netlist = orfs.dirs(synth_dir)["results"] / "1_2_yosys.v"
    lib = orfs.FLOW_HOME / "platforms" / orfs.PLATFORM / "lib" / "NangateOpenCellLibrary_typical.lib"
    out = work / f"{task.top}_gl.v"
    script = work / "gl.ys"
    script.write_text("\n".join([f"read_liberty -ignore_miss_func {lib}", f"read_verilog {netlist}",
                                 f"hierarchy -top {task.top}", "flatten", "proc", "opt_clean",
                                 f"write_verilog -noattr {out}", ""]))
    r = run([os.environ.get("ORFS_YOSYS", "yosys"), "-q", "-s", str(script)], cwd=work, timeout_s=300)
    if not r.ok:
        raise RuntimeError(r.stdout[-2000:])
    # rename the netlist module and wrap it in a module with the task's parameters (ignored) and ports, so the
    # normal simulation tier can build it unchanged
    text = out.read_text().replace(f"module {task.top}(", f"module {task.top}_gl(", 1)
    params = ", ".join(f"parameter int {k} = {v}" for k, v in task.params.items())
    ports = ", ".join(f"{'input' if p.dir == 'in' else 'output'} logic [{p.width - 1}:0] {p.name}" for p in task.ports)
    conns = ", ".join(f".{p.name}({p.name})" for p in task.ports)
    wrapper = f"module {task.top} #({params}) ({ports});\n    {task.top}_gl u_gl ({conns});\nendmodule\n"
    out.write_text(text + "\n" + wrapper)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--rtl", required=True)
    ap.add_argument("--tiers", default="weak,published,strong")
    a = ap.parse_args()
    task = load_task(a.task)
    cand = Candidate.from_files(a.rtl)
    work = (REPO_ROOT / "build" / "gatelevel" / cand.short_hash).resolve()
    work.mkdir(parents=True, exist_ok=True)
    gl = gate_level_model(task, cand, work)
    tiers = a.tiers.split(",")
    rtl = sim.evaluate(task, cand, work / "sim_rtl", {"tiers": tiers})
    net = sim.evaluate(task, Candidate.from_files(gl), work / "sim_gl", {"tiers": tiers})
    summary = {}
    for k in tiers:
        summary[k] = {"rtl_pass": rtl["tiers"][k].get("pass"), "gate_level_pass": net["tiers"].get(k, {}).get("pass"),
                      "gate_level_first_failure": (net["tiers"].get(k, {}).get("failing") or [None])[0],
                      "gate_level_error": net.get("errors") or net["tiers"].get(k, {}).get("error")}
    print(json.dumps({"task": a.task, "rtl": a.rtl, "rtl_hash": cand.rtl_hash, "tiers": summary}, indent=1,
                     default=str))


if __name__ == "__main__":
    main()

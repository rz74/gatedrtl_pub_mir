"""Post hoc simulation of the single late declaration in Exp 7t. Never used for rewards."""
import argparse
from pathlib import Path

from experiments import exp7e_crosscheck as streams, exp7p, exp7t
from gatedrtl.candidate import Candidate
from gatedrtl.util import run

LATE = "2555e80f39117e481912b043c7e3ebaefd8f0e4e9fb3879749617e3da8bfbd29"


def simulate_late(wd):
    results = [
        (["iverilog", "-g2012", "-s", "tb", "-o", "sim", "dut.sv", "tb.sv"], "Check for declaration after use"),
        (["slang", "--top", "tb", "dut.sv", "tb.sv"], "identifier 'format' used before its declaration"),
    ]
    for cmd, expected in results:
        result = run(cmd, cwd=wd, timeout_s=10)
        if result.ok or result.timed_out or expected not in result.stdout:
            raise ValueError("late declaration diagnostic changed")
    build = run(["verilator", "--binary", "--timing", "--top-module", "tb", "-j", "2",
                 "-Wno-fatal", "dut.sv", "tb.sv"], cwd=wd, timeout_s=120)
    if not build.ok:
        raise ValueError("Verilator build failed")
    sim = run(["obj_dir/Vtb"], cwd=wd, timeout_s=20)
    trace, marker, _ = sim.stdout.partition("- S i m u l a t i o n   R e p o r t: Verilator")
    if not sim.ok or not marker:
        raise ValueError("Verilator execution failed")
    return trace


def check(job):
    task, rtl = job
    if Candidate.from_text(rtl).rtl_hash != LATE:
        return exp7p.crosscheck(job)
    if task.rule != "hold_keep" or len(task.pattern) != 12:
        raise ValueError("unexpected use of late declaration")
    result = streams.check(job, expected_stream=exp7p.expected_stream, simulate=simulate_late)
    print("Late declaration verified with Verilator", result, flush=True)
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()
    streams.audit(args.folder, args.jobs, schedule=exp7t.schedule, report=exp7t.report, checker=check)

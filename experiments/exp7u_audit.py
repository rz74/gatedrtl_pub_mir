"""Supplemental compiler and simulation checks for Exp 7u. No score changes."""
import argparse
import tempfile
from pathlib import Path

from experiments import exp7e_crosscheck as streams, exp7p, exp7t_audit, exp7u
from gatedrtl.candidate import Candidate
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.util import run

SECOND = "7e1e5abc4b5607ced270543adb8e71f395f4d6cdb72234dd7346d273407114a3"
LATE = {exp7t_audit.LATE, SECOND}


def check(job):
    task, rtl = job
    key = Candidate.from_text(rtl).rtl_hash
    if key not in LATE:
        return exp7p.crosscheck(job)
    if task.rule != "hold_keep" or task.pattern != "011011010000":
        raise ValueError("unexpected task for late declaration")
    counts = streams.check(job, expected_stream=exp7p.expected_stream, simulate=exp7t_audit.simulate_late)
    print("Verilator matched", key, counts, flush=True)
    return counts


def compile_all(path):
    """Check every unique successful source, requiring both known rejections to reproduce."""
    sources = {}
    for i, r in enumerate(exp7u.read(path/"draws.jsonl")):
        if r["reward"]:
            rtl = extract_rtl(strip_thinking(r["text"]))
            key = Candidate.from_text(rtl).rtl_hash
            code = streams._source(rtl)
            if not code or key != r["rtl_hash"]:
                raise ValueError("invalid source")
            sources[key] = code
            if key in LATE:
                print("Late declaration", i, r["arm"], r["condition"], r["rule"], flush=True)
    for cmd in (["iverilog", "-g2012", "-tnull", "-s"], ["slang", "--top"]):
        rejected = set()
        for key, code in sources.items():
            with tempfile.TemporaryDirectory() as tmp:
                wd = Path(tmp)
                (wd/"dut.sv").write_text(code)
                res = run([*cmd, "detector", "dut.sv"], cwd=wd, timeout_s=10)
                if res.timed_out:
                    raise ValueError("compiler timeout")
                if not res.ok:
                    rejected.add(key)
        if rejected != LATE:
            raise ValueError("compiler acceptance changed")
        print(cmd[0], len(sources), "distinct sources,", len(rejected), "rejections", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()
    compile_all(args.folder)
    streams.audit(args.folder, args.jobs, schedule=exp7u.schedule, report=exp7u.report, checker=check)

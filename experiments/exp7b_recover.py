"""Recover only reproducible shiftx conversion errors with dual concrete counterexamples."""
import argparse
import json
import tempfile
from pathlib import Path

from experiments.exp7 import read
from experiments.exp7b import analyze, schedule
from experiments.exp7b_checks import probe, summarize
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.tiers import formal_fsm as gate
from gatedrtl.util import run

ERROR = "aig: ERROR: Design contains 'x' or 'z' bits."


def recover(task, text):
    """Require both unchanged BMC and unbounded ABC PDR with earlier shift mapping to fail."""
    rtl = extract_rtl(strip_thinking(text))
    bmc = gate.evaluate(task, rtl, depth=24)
    if bmc["status"] != "FAIL" or not bmc.get("cex"):
        raise ValueError("no bounded witness")
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        status, detail = gate._check(task, rtl, wd, None, 10)
        if status != "ERROR" or ERROR not in detail or "$shiftx" not in (wd/"dut.il").read_text():
            raise ValueError("conversion error did not reproduce")
        # Map variable part selects before SBY handles undef bits. Do not tie them to constants.
        config = (wd/"fsm.sby").read_text()
        if config.count("opt -fast\n") != 1:
            raise ValueError("unexpected proof script")
        (wd/"retry.sby").write_text(config.replace("opt -fast\n", "opt -fast\ntechmap t:$shiftx\nopt -fast\n"))
        result = run(["sby", "-f", "retry.sby"], cwd=wd, timeout_s=20)
        if result.timed_out or result.returncode != 2 or "DONE (FAIL, rc=2)" not in result.stdout:
            raise ValueError("no unbounded engine witness")
        trace, = (wd/"retry").glob("engine_*/trace*.vcd")
        cex = {k.split(".")[-1]: v for k, v in gate.vcd.parse(trace).items() if k.count(".") == 1}
    for witness in (bmc["cex"], cex):
        if not any(s == 1 and (a, e) in ((0, 1), (1, 0)) for s, a, e in
                   zip(witness["started"], witness["actual"], witness["expected"], strict=True)):
            raise ValueError("no post-reset mismatch")
    return dict(status="FAIL", reward=0, rtl_hash=bmc["rtl_hash"], detail="abc pdr after shiftx mapping",
                cex=cex, bmc_cex=bmc["cex"])


def main(path, checks, dest):
    rows, reports = read(path), read(checks)
    for i, (row, report, (problem, meta)) in enumerate(zip(rows, reports, schedule(), strict=True)):
        if any(report[k] != row[k] for k in ("arm", "key", "draw", "status")):
            raise ValueError("replay mismatch")
        if row["status"] == "ERROR":
            if ERROR not in row["detail"] or any(row[k] != v for k, v in meta.items()):
                raise ValueError("unexpected error or draw")
            updated = recover(problem.task, row["text"])
            if row["rtl_hash"] != updated["rtl_hash"] or row["reward"] != 0:
                raise ValueError("changed source or reward")
            rows[i] = dict(row, **updated)
            reports[i] = probe(rows[i], problem)
            print("Recovered draw index", i)
    decision = analyze(rows)
    dest.mkdir(exist_ok=False)
    for name, records in (("draws", rows), ("checks", reports)):
        with (dest / f"{name}.jsonl").open("x") as f:
            for r in records:
                print(json.dumps(r), file=f)
    (dest / "decision.json").write_text(json.dumps(decision, indent=2))
    print(decision["paired"])
    summarize(reports)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for arg in ["path", "checks", "dest"]:
        ap.add_argument(arg, type=Path)
    args = ap.parse_args()
    main(args.path, args.checks, args.dest)

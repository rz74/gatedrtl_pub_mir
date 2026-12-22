"""Post hoc lint diagnostics for rejected Exp 7d responses. Never changes the formal score."""
import argparse
import json
import re
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.exp7d import ARMS, analyze, problems, read
from gatedrtl.candidate import Candidate
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.tiers.formal_fsm import _source
from gatedrtl.util import run


def classify(log, ok, detail):
    errors = [s for s in log.splitlines() if s.startswith("%Error")]
    if errors:
        first = errors[0]
        if "syntax error" in first:
            return "syntax"
        if ("isn't a constant" in first or "constant expression" in first
                or "Expecting expression to be constant" in first):
            return "nonconstant expression"
        if "Too many digits" in first:
            return "literal width"
        if "Can't find definition" in first:
            return "undefined name"
        if "BLKANDNBLK" in first:
            return "mixed assignments"
        return "other lint error"
    if not ok:
        raise ValueError("unexpected lint failure")
    warning = re.search(r"%Warning-(SELRANGE|MULTIDRIVEN|LATCH|CASEOVERLAP)", log)
    if warning:
        return warning[1]
    if "Invalid nesting of always blocks and/or initializations" in detail:
        return "Yosys nesting or initialization"
    if detail == "initial value":
        return "initial value"
    return "other elaboration or structure"


def subtypes(label, log, code, word):
    errors = [s for s in log.splitlines() if s.startswith("%Error")]
    if not errors:
        return None
    first = errors[0]
    if label == "syntax":
        line = re.search(r"dut[.]sv:(\d+):", first)
        if line and re.match(r"\s*(?:logic|wire|reg|integer|int|bit|localparam|parameter)\b",
                             code.splitlines()[int(line[1])-1]):
            return "syntax_on_declaration"
    if label == "literal width":
        literal = re.search(r"(\d+)'([bBdDhHoO])([01_]+)'", first)
        if literal and literal[3].replace("_", "") == word:
            if literal[2].lower() != "b":
                return "target_nonbinary_radix"
            if int(literal[1]) < len(word):
                return "target_too_narrow"
    return None


def inspect(job):
    row, word = job
    rtl = extract_rtl(strip_thinking(row["text"]))
    if row["status"] != "REJECTED" or Candidate.from_text(rtl).rtl_hash != row["rtl_hash"]:
        raise ValueError("wrong input or changed RTL")
    code = _source(rtl)
    if not code:
        return row["arm"], "source policy", False, False, None
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        (wd/"dut.sv").write_text(code)
        r = run(["verilator", "--lint-only", "--top-module", "detector", "-Wno-fatal", "dut.sv"],
                cwd=wd, timeout_s=10)
        if r.timed_out:
            raise ValueError("lint timeout")
    label = classify(r.stdout, r.ok, row["detail"])
    variable = any("isn't a constant" in line and "[a:b]" in line for line in r.stdout.splitlines()
                   if line.startswith("%Error"))
    uses_count = bool(re.search(r"\[([^\[\]]*\bfilled\b[^\[\]]*:[^\[\]]*|[^\[\]]*:[^\[\]]*\bfilled\b[^\[\]]*)\]", code))
    return row["arm"], label, variable, variable and uses_count, subtypes(label, r.stdout, code, word)


def report(rows, jobs):
    analyze(rows)
    words = {p.key: p.task.pattern for p in problems()}
    rejected = [(r, words[r["key"]]) for r in rows if r["status"] == "REJECTED"]
    groups = {arm: dict(first=Counter(), subset=Counter(), variable=0, variable_with_filled_range=0) for arm in ARMS}
    with ProcessPoolExecutor(jobs) as pool:
        for arm, label, any_variable, counted, subtype in pool.map(inspect, rejected):
            groups[arm]["first"][label] += 1
            if subtype:
                groups[arm]["subset"][subtype] += 1
            groups[arm]["variable"] += any_variable
            groups[arm]["variable_with_filled_range"] += counted
    return groups


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("path", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()
    print(json.dumps(report(read(args.path), args.jobs), indent=2, sort_keys=True))

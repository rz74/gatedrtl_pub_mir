"""Exploratory CPU checks for Exp 7b. These do not affect formal rewards or selection."""
import argparse
import json
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.exp7 import read
from experiments.exp7b import ARMS, DECIDED, analyze, schedule
from experiments.fsm_oracle import oracle, vectors
from experiments.replay_exp7 import replay_one
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.tiers import formal_fsm as gate
from gatedrtl.tiers.formal_fsm import _source, _structure
from gatedrtl.util import run


def simulate(problem, rtl, *, last_bit=False):
    """Sample the synthesized logic after each rising edge. Unknown values fail strict checks."""
    task = problem.task
    bits = task.pattern
    exact = [(1, 0, 1)] + [(0, int(b), 1) for b in bits]
    # Each one-bit neighbor must stay low for its entire trace, including reset.
    negatives = []
    for i in range(len(bits)):
        neighbor = exact.copy()
        neighbor[i+1] = (0, 1-int(bits[i]), 1)
        negatives.extend(neighbor)
    seq = exact + negatives + list(vectors(task, int(problem.key, 16)))
    expected = "".join(map(str, oracle(task, seq)))
    pins = ", ".join(f".{p}({p})" for p in task.inputs + ["hit"])
    tb = f"""module tb;
  reg clk=0, rst, din, valid;
  wire hit;
  detector dut({pins});
  initial begin
"""
    for reset, bit, valid in seq:
        tb += (f"rst={reset}; din={bit}; valid={valid}; #1 clk=1; #1 "
               '$write("%b", hit); clk=0; #1;\n')
    tb += "  end\nendmodule\n"
    actual = simulate_netlist(task, rtl, tb)
    if len(actual) != len(expected) or set(actual) - set("01xz"):
        raise ValueError("invalid trace")
    prefix = len(exact)
    near = prefix + len(negatives)
    stats = dict(exact=actual[:prefix] == expected[:prefix], neighbors=actual[:near] == expected[:near],
                all_vectors=actual == expected, any_high="1" in actual, unknown=bool(set(actual) - set("01")))

    if last_bit:
        # The last neighbor flips only the bit on the decision edge.
        stats["last_bit"] = stats["exact"] and actual[near-prefix:near] == expected[near-prefix:near]
    return stats


def simulate_netlist(task, rtl, tb):
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        code = _source(rtl)
        if not code:
            raise ValueError("unexpected policy failure")
        (wd / "dut.sv").write_text(code)
        (wd / "tb.sv").write_text(tb)
        script = ("read_verilog -sv -noautowire dut.sv; hierarchy -check -top detector; "
                  "proc -norom; check -assert; write_json dut.json; write_verilog -noattr net.v")
        for cmd in (["yosys", "-q", "-p", script], ["iverilog", "-g2012", "-s", "tb", "-o", "sim",
                                                   "net.v", "tb.sv"], ["vvp", "sim"]):
            result = run(cmd, cwd=wd, timeout_s=10)
            if not result.ok:
                raise RuntimeError(f"{cmd[0]} failed on {task.pattern}")
            if cmd[0] == "yosys" and _structure(json.loads((wd / "dut.json").read_text()), task.inputs):
                raise ValueError("unexpected structure failure")
    return result.stdout.strip()


def verify(job):
    row, (problem, _) = job
    fresh = replay_one(job)
    if (row["status"], row["reward"]) != (fresh["status"], fresh["reward"]):
        raise ValueError(f"verdict changed for {row['key']}, {row['arm']}, draw {row['draw']}")
    return probe(row, problem)


def first_mismatch(c):
    for i, (started, actual, expected) in enumerate(zip(c["started"], c["actual"], c["expected"], strict=True)):
        if started == 1 and (actual, expected) in ((0, 1), (1, 0)):
            return i, "miss" if expected else "false_hit"
    return None


def _replay_prefix(wd, task, archived, mismatch):
    """Find a failing suffix for the recorded input prefix. This check cannot award credit."""
    # SBY records two VCD steps per clock. Leave the suffix and every output free.
    constraints = ["  reg [5:0] step = 0;",
                   "  always @(posedge clk) if (step < 32) step <= step + 1;"]
    for pin in task.inputs:
        if pin == "clk":
            continue
        bits = archived[pin][:64:2]
        if len(bits) != 32 or any(type(b) is not int or b not in (0, 1) for b in bits):
            raise ValueError("invalid archived input")
        for i, bit in enumerate(bits):
            constraints.append(f"  always @* if (step == {i}) assume({pin} == 1'b{bit});")
    miter = gate.miter(task)
    assert miter.count("endmodule") == 1
    (wd/"prefix.sv").write_text(task.reference() + miter.replace("endmodule", "\n".join(constraints)+"\nendmodule"))
    config = (wd/"fsm.sby").read_text()
    if "mode prove\ndepth 20\n" not in config or "abc pdr\n" not in config:
        raise ValueError("unexpected proof configuration")
    depth = mismatch[0]//2 + 1
    config = config.replace("mode prove\ndepth 20\n", f"mode bmc\ndepth {depth}\n")
    (wd/"prefix.sby").write_text(config.replace("abc pdr", "smtbmc yices").replace("env.sv", "prefix.sv"))
    result = run(["sby", "-f", "prefix.sby"], cwd=wd, timeout_s=20)
    if result.timed_out or result.returncode != 2 or "DONE (FAIL, rc=2)" not in result.stdout:
        raise ValueError("no failing continuation for archived inputs")
    trace, = (wd/"prefix").glob("engine_*/trace*.vcd")
    full = {k.split(".")[-1]: v for k, v in gate.vcd.parse(trace, max_steps=4096).items()
            if k.count(".") == 1 and k != "miter.step"}
    # PDR need not find the shortest counterexample. Require the same kind
    # of failure by its bound, with every archived input and output intact.
    found = first_mismatch(full)
    if (not found or found[1] != mismatch[1] or not 64 <= found[0] <= mismatch[0]
            or any(full[k][:64] != v[:64] for k, v in archived.items())):
        raise ValueError("cannot confirm archived counterexample")
    return full


def extend_trace(row, problem):
    """Repeat the identical failed proof if the archived VCD prefix ended before the mismatch."""
    rtl = extract_rtl(strip_thinking(row["text"]))
    if len(row["cex"]["started"]) < 64 or gate.Candidate.from_text(rtl).rtl_hash != row["rtl_hash"]:
        raise ValueError("missing mismatch or changed RTL")
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        if gate._check(problem.task, rtl, wd, None, 10) != ("FAIL", "abc pdr"):
            raise ValueError("original failure did not repeat")
        trace, = (wd/"fsm").glob("engine_*/trace*.vcd")
        full = {k.split(".")[-1]: v for k, v in gate.vcd.parse(trace, max_steps=4096).items()
                if k.count(".") == 1}
        # The capped parser repeats the final step when it breaks at its limit.
        changed = {k for k, v in row["cex"].items() if full[k][:64] != v[:64]}
        mismatch = first_mismatch(full)
        if mismatch is None or changed - {"din"}:
            raise ValueError("cannot confirm archived counterexample")
        if changed:
            # ABC may choose different early data bits for the same late miss.
            return _replay_prefix(wd, problem.task, row["cex"], mismatch)
    return full


def probe(row, problem, *, last_bit=False):
    report = dict(arm=row["arm"], key=row["key"], draw=row["draw"], status=row["status"])
    if "condition" in row:
        report["condition"] = row["condition"]
    if row["status"] == "FAIL":
        c = row["cex"]
        mismatch = first_mismatch(c)
        if mismatch is None:
            report["extended_cex"] = extend_trace(row, problem)
            mismatch = first_mismatch(report["extended_cex"])
        report["witness"] = mismatch[1]
    if row["status"] in DECIDED:
        report.update(simulate(problem, extract_rtl(strip_thinking(row["text"])), last_bit=last_bit))
    return report


def run_checks(path, dest, workers):
    rows = read(path)
    if not any(r["status"] == "ERROR" for r in rows):
        analyze(rows)
    jobs = list(zip(rows, schedule(), strict=True))
    with dest.open("x") as out, ProcessPoolExecutor(workers) as pool:
        for result in pool.map(verify, jobs):
            print(json.dumps(result), file=out, flush=True)
    reports = read(dest)
    if any(r["status"] == "ERROR" for r in reports):
        raise ValueError("replay complete, recover infrastructure errors before analysis")
    summarize(reports)


def summarize(reports):
    for arm in ARMS:
        subset = [r for r in reports if r["arm"] == arm]
        print(arm, len(subset), "verified", Counter(r["status"] for r in subset))
        print(Counter(r["witness"] for r in subset if "witness" in r))
        print({k: sum(r.get(k, False) for r in subset)
               for k in ("exact", "neighbors", "all_vectors", "any_high", "unknown")})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("path", type=Path)
    ap.add_argument("dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()
    run_checks(args.path, args.dest, args.jobs)

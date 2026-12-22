"""Post hoc selectivity of implementations passing the exact-pattern trace."""
import argparse
from pathlib import Path

from experiments.exp7b import analyze, read, schedule
from experiments.exp7b_checks import simulate_netlist
from gatedrtl.candidate import Candidate
from gatedrtl.llm.prompt import extract_rtl, strip_thinking


def selectivity(task, rtl):
    width = len(task.pattern)
    if width > 11:
        raise ValueError("probe limited to short words")
    size = 1 << width
    pins = ", ".join(f".{p}({p})" for p in task.inputs + ["hit"])
    tb = f"""module tb;
  reg clk=0, rst, din, valid=1;
  wire hit;
  integer word_idx, i;
  detector dut({pins});
  initial begin
    for (word_idx=0; word_idx<{size}; word_idx=word_idx+1) begin
      rst=1; din=0; #1 clk=1; #1 $write("%b", hit); clk=0; #1;
      rst=0;
      for (i={width-1}; i>=0; i=i-1) begin
        din=word_idx[i]; #1 clk=1; #1 $write("%b", hit); clk=0; #1;
      end
    end
  end
endmodule
"""
    trace = simulate_netlist(task, rtl, tb)
    if len(trace) != size*(width+1) or set(trace) - set("01"):
        raise ValueError("unknown or missing output")
    pulses = {i for i in range(size) if trace[i*(width+1):(i+1)*(width+1)] == "0"*width + "1"}
    target = int(task.pattern, 2)
    if target not in pulses:
        raise ValueError("positive probe did not repeat")
    return dict(width=width, words=size, exact_pulses=len(pulses), flipped_last=(target ^ 1) in pulses)


def report(folder):
    rows = read(folder / "draws.jsonl")
    analyze(rows)
    checks = read(folder / "checks.jsonl")
    for i, (row, c, (problem, _)) in enumerate(zip(rows, checks, schedule(), strict=True)):
        if any(row[k] != c[k] for k in ("arm", "key", "draw", "status")):
            raise ValueError("probe misalignment")
        if c.get("exact"):
            rtl = extract_rtl(strip_thinking(row["text"]))
            if row["rtl_hash"] != Candidate.from_text(rtl).rtl_hash:
                raise ValueError("source changed")
            print(i, row["arm"], selectivity(problem.task, rtl))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    report(ap.parse_args().folder)

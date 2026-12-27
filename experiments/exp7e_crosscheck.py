"""Independent finite check of proven answers, compiling the policy-checked SV with Icarus."""
import argparse
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.exp7e import read, report, schedule
from gatedrtl.candidate import Candidate
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.tiers.formal_fsm import _source
from gatedrtl.util import run


def check(job, *, expected_stream=None, simulate=None):
    task, rtl = job
    code = _source(rtl)
    n = len(task.pattern)
    if n > 14 or not code:
        raise ValueError("invalid input")
    # For gated detectors insert one invalid edge at a varying position
    # before a sample and another after the last sample. Vary valid on reset.
    port = ", .valid(valid)" if task.enabled else ""
    gap = (f"if (i == word_idx % {n+1}) begin valid=0; din=~word_idx[i]; "
           '#1 clk=1; #1 $write("%b", hit); clk=0; #1; end') if task.enabled else ""
    stall = 'valid=0; din=0; #1 clk=1; #1 $write("%b", hit); clk=0; #1;' if task.enabled else ""
    tb = f"""module tb;
  reg clk=0, rst, din, valid;
  wire hit;
  integer word_idx, i;
  detector dut(.clk(clk), .rst(rst), .din(din){port}, .hit(hit));
  initial begin
    for (word_idx=0; word_idx<{2**(n+1)}; word_idx=word_idx+1) begin
      rst=1; valid=word_idx[0]; din=0; #1 clk=1; #1 $write("%b", hit); clk=0; #1;
      rst=0;
      for (i={n}; i>=0; i=i-1) begin
        {gap}
        valid=1; din=word_idx[i]; #1 clk=1; #1 $write("%b", hit); clk=0; #1;
      end
      {stall}
    end
  end
endmodule
"""
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        (wd/"dut.sv").write_text(code)
        (wd/"tb.sv").write_text(tb)
        if simulate is None:
            for command in (["iverilog", "-g2012", "-s", "tb", "-o", "sim", "dut.sv", "tb.sv"], ["vvp", "sim"]):
                r = run(command, cwd=wd, timeout_s=10)
                if not r.ok:
                    raise ValueError(f"simulation failed with {command[0]}")
            trace = r.stdout.strip()
        else:
            trace = simulate(wd)
    # The reset and all prefixes shorter than n are quiet. Check both possible matches.
    expected = []
    for value in range(2**(n+1)):
        word = format(value, f"0{n+1}b")
        if expected_stream is not None:
            expected.append(expected_stream(task, word, n - value % (n+1)))
            continue
        bits = "0"*n + str(int(word[:-1] == task.pattern)) + str(int(word[1:] == task.pattern))
        if task.enabled:
            pos = n + 1 - value % (n + 1)
            bits = bits[:pos] + "0" + bits[pos:] + "0"
        expected.append(bits)
    if trace != "".join(expected):
        raise ValueError("simulation disagrees with oracle")
    return len(expected), len(expected)*(n+2+2*task.enabled)


def audit(folder, jobs, *, schedule=schedule, report=report, checker=check):
    rows = read(folder/"draws.jsonl")
    report(rows, read(folder/"checks.jsonl"))
    unique = {}
    for r, (p, _) in zip(rows, schedule(), strict=True):
        if r["reward"]:
            rtl = extract_rtl(strip_thinking(r["text"]))
            if Candidate.from_text(rtl).rtl_hash != r["rtl_hash"]:
                raise ValueError("source changed")
            unique[p.key, r["rtl_hash"]] = p.task, rtl
    with ProcessPoolExecutor(jobs) as pool:
        outcomes = list(pool.map(checker, unique.values()))
    print("Distinct successes by length", Counter(len(t.pattern) for t, _ in unique.values()))
    print(len(unique), "designs,", sum(count for count, _ in outcomes), "streams,",
          sum(edges for _, edges in outcomes), "edges")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()
    audit(args.folder, args.jobs)

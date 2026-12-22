"""Unbounded, reset-reachable equivalence for Exp 7. A bounded pass is diagnostic only."""
from __future__ import annotations

import json
import re
import tempfile
import time
from pathlib import Path

from ..candidate import Candidate
from ..util import run, tail
from . import lint, vcd


def miter(task):
    ports = ", ".join(task.inputs)
    args = ", ".join(f".{k}({k if k != 'rst' else 'reset'})" for k in task.inputs)
    return f"""module miter(input {ports});
  reg started = 0;
  always @(posedge clk) started <= 1;
  wire reset = !started || rst;
  wire actual, expected;
  detector dut({args}, .hit(actual));
  gold ref_impl({args}, .hit(expected));
  always @* if (started) assert(actual == expected);
endmodule
"""


def _source(rtl):
    # Strip in lexical order and pass only the result to BOTH tools. No translate_off pragmas.
    code = re.sub(r"//[^\n]*|/\*.*?\*/", " ", rtl, flags=re.S)
    if re.search(r"'(?:[sS]?[bBoOdDhH][0-9a-fA-F_]*[xXzZ?]|[xXzZ])", code):
        return None
    if (len(rtl) > 16384 or not code.isascii() or lint.policy_check(Candidate.from_text(code))
            or re.search(r'[`"$#\\.\x00]|\(\s*\*(?!\s*\))|\b(?:specify|primitive|casex|casez|force|release)\b', code)
            or re.findall(r"\bmodule\s+(\w+)", code) != ["detector"]
            or len(re.findall(r"\bendmodule\b", code)) != 1):
        return None
    return code


def _structure(net, ports):
    # Inspect the isolated, elaborated design. SBY reads this exact RTLIL, never the submission.
    if list(net["modules"]) != ["detector"]:
        return "hierarchy"
    mod = net["modules"]["detector"]
    pins = mod["ports"]
    if set(pins) != set(ports + ["hit"]) or any(
        len(p["bits"]) != 1 or p["direction"] != ("output" if k == "hit" else "input")
        for k, p in pins.items()
    ):
        return "interface"
    if any("init" in wire["attributes"] for wire in mod["netnames"].values()):
        return "initial value"
    incoming = [pins[p]["bits"][0] for p in ports]
    if len(set(incoming)) != len(ports) or any(not isinstance(b, int) for b in incoming):
        return "driven input"
    clk = pins["clk"]["bits"][0]
    for c in mod["cells"].values():
        kind = c["type"]
        if kind == "$dff":
            if c["connections"]["CLK"] != [clk] or int(c["parameters"]["CLK_POLARITY"], 2) != 1:
                return "clock"
        elif not re.fullmatch(r"\$(?:[ap]?mux|bwmux|bmux|demux|not|pos|neg|and|or|xor|xnor|reduce_\w+|"
                              r"logic_\w+|shl|shr|sshl|sshr|shiftx?|lt|le|eq|ne|ge|gt|add|sub|mul|div|mod|"
                              r"concat|slice)", kind):
            return f"unsupported cell {kind}"
        if any(clk in bits for pin, bits in c["connections"].items() if pin != "CLK"):
            return "clock as data"
    return None


def _check(task, rtl, wd, depth, timeout):
    code = _source(rtl)
    if not code:
        return "REJECTED", "source policy"
    (wd / "dut.sv").write_text(code)
    r = run(["verilator", "--lint-only", "--top-module", "detector", "-Wno-fatal", "dut.sv"], cwd=wd,
            timeout_s=timeout)
    if r.timed_out:
        return "TIMEOUT", "lint"
    if not r.ok or re.search(r"%Warning-(SELRANGE|MULTIDRIVEN|LATCH|CASEOVERLAP)", r.stdout):
        return "REJECTED" if r.returncode > 0 or r.ok else "ERROR", tail(r.stdout, 5)
    # Keep case tables as logic. proc_rom would turn ordinary FSMs into unsupported memories.
    script = ("read_verilog -sv -noautowire dut.sv; hierarchy -check -top detector; proc -norom; "
              "check -assert; write_json dut.json; write_rtlil dut.il")
    r = run(["yosys", "-q", "-p", script], cwd=wd, timeout_s=timeout)
    if r.timed_out:
        return "TIMEOUT", "elaboration"
    if not r.ok:
        return "REJECTED" if r.returncode > 0 else "ERROR", tail(r.stdout, 5)
    err = _structure(json.loads((wd / "dut.json").read_text()), task.inputs)
    if err:
        return "REJECTED", err
    (wd / "env.sv").write_text(task.reference() + miter(task))
    mode, engine = ("prove", "abc pdr") if depth is None else ("bmc", "smtbmc yices")
    (wd / "fsm.sby").write_text(f"""[options]
mode {mode}
depth {depth or 20}
timeout {timeout}

[engines]
{engine}

[script]
read_rtlil dut.il
read_verilog -sv -formal env.sv
prep -top miter
memory_map
opt -fast
check -assert

[files]
dut.il
env.sv
""")
    r = run(["sby", "-f", "fsm.sby"], cwd=wd, timeout_s=timeout + 10)
    done = re.findall(r"DONE \((\w+), rc=(\d+)\)", r.stdout)
    if r.timed_out or (done and done[-1][0] == "TIMEOUT"):
        return "TIMEOUT", engine
    if len(done) != 1 or int(done[0][1]) != r.returncode:
        return "ERROR", tail(r.stdout, 8)
    status = done[0][0]
    if status == "PASS" and r.ok:
        return ("PROVEN" if mode == "prove" else "BOUNDED_PASS"), engine
    if status == "FAIL":
        return "FAIL", engine
    if status == "UNKNOWN":
        return "UNKNOWN", engine
    return "ERROR", tail(r.stdout, 8)


def _lost_output_witness(detail):
    """ABC found a failure but aiw2yw could not map the miter output (Exp 7g)."""
    return all(marker in detail for marker in (
        "Yosys witness signal mismatch for actual[0]: signal not found in design",
        "ERROR: engine_0: Could not determine aigsmt status.",
        "engine_0 (abc pdr) returned FAIL",
        "DONE (ERROR, rc=16)",
    ))


def _confirm_failure(wd, timeout):
    """Require a clean ABC failure and an independent Yices base-case witness. Never prove."""
    config = (wd/"fsm.sby").read_text()
    if config.count("mode prove\n") != 1 or config.count("abc pdr\n") != 1:
        return None
    retries = (
        ("abc_retry", config.replace("mode prove\n", "mode prove\naigsmt none\n"),
         "engine_0 (abc pdr) returned FAIL"),
        ("smt_retry", config.replace("abc pdr\n", "smtbmc yices\n"),
         "engine_0 (smtbmc yices) returned FAIL for basecase"),
    )
    for name, script, expected in retries:
        (wd/f"{name}.sby").write_text(script)
        result = run(["sby", "-f", f"{name}.sby"], cwd=wd, timeout_s=timeout+10)
        if (result.timed_out or result.returncode != 2 or expected not in result.stdout
                or re.findall(r"DONE \((\w+), rc=(\d+)\)", result.stdout) != [("FAIL", "2")]):
            return None
    traces = list((wd/"smt_retry").glob("engine_*/trace*.vcd"))
    if len(traces) != 1:
        return None
    cex = {k.split(".")[-1]: v for k, v in vcd.parse(traces[0]).items() if k.count(".") == 1}
    if not cex["reset"] or cex["reset"][0] != 1 or cex["started"][0] != 0:
        return None
    if any(s == 1 and (a, e) in ((0, 1), (1, 0)) for s, a, e in
           zip(cex["started"], cex["actual"], cex["expected"], strict=True)):
        return cex
    return None


def evaluate(task, rtl: str, *, depth: int | None = None, timeout: int = 10):
    """Fresh workspace per call. The sole success path is SBY prove PASS."""
    if (depth is not None and depth < 2) or timeout < 1:
        raise ValueError("invalid bound or timeout")
    start = time.monotonic()
    result = {"depth": depth, "rtl_hash": Candidate.from_text(rtl).rtl_hash}
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        try:
            status, detail = _check(task, rtl, wd, depth, timeout)
            if status == "ERROR" and depth is None and _lost_output_witness(detail):
                cex = _confirm_failure(wd, timeout)
                if cex is not None:
                    result.update(cex=cex, original_error=detail)
                    status, detail = "FAIL", "abc pdr and smtbmc yices after output witness error"
            elif status == "FAIL":
                trace = next(wd.glob("fsm/engine_*/trace*.vcd"), None)
                if trace:
                    result["cex"] = {k.split(".")[-1]: v for k, v in vcd.parse(trace).items() if k.count(".") == 1}
        except (OSError, ValueError, KeyError) as exc:
            status, detail = "ERROR", str(exc)
    return dict(result, status=status, detail=detail, reward=int(status == "PROVEN"),
                runtime_s=time.monotonic() - start)

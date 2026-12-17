"""T3: formal correctness via an env-owned latency-shifted miter, proved with SymbiYosys.

For ``stream_comb`` tasks the miter instantiates the reference (latency Lr) and the candidate (latency Lc, inferred
by simulation, must be in the task's allowed set), delays the reference outputs by Lc - Lr cycles, and asserts
equality once both pipelines are full. Registers start from arbitrary values (no reset in these tasks), so the
proof covers every reachable state, not only states reachable from a particular initialization.

Methods:
- ``window_bmc`` (default): SBY ``bmc`` to depth Lc+1 with every design register free at step 0, asserting only at
  step Lc. Complete for stream_comb specs: the spec requires out(t) = f(in(t-L)) for all t >= L *from any power-on
  state*, so any execution window [t-Lc, t] of a real run is an instance of the checked problem (its starting state
  is some state, and all states are allowed at step 0). A PASS is therefore a proof for all t; a FAIL is a genuine
  spec violation (possibly one that depends on power-on state, which the spec also forbids). For tasks with an
  input history H (out(t) = f(in(t-L-H..t-L)), e.g. FIR) the window is H cycles longer and the same argument holds.
- ``latency_miter``: SBY ``prove`` (abc pdr || k-induction) of the same miter at every step after filling.
- ``abc_cec`` (gate version 2, opt-in per task): the ``window_bmc`` problem unrolled into a combinational miter and
  decided by ABC ``&cec`` (SAT sweeping), which proves re-associated arithmetic that smtbmc cannot (PUSH_LOG F22).
  Same verdicts by construction; see formal_cec.py for the soundness argument.

Gate versions (recorded as ``gate_version`` in every stream_comb result): 1 = window_bmc / latency_miter only (all
records before 2026-11-02, findings F1-F34); 2 = adds abc_cec. Version 2 leaves the v1 methods unchanged, so tasks
that do not list abc_cec get v1 verdicts; the formal cache key covers this file and the task's method list.

Outcomes: PROVEN | FAIL | UNKNOWN | ERROR. UNKNOWN (timeout, solver gave up) is never rewarded.
"""

from __future__ import annotations

import re
import time
from pathlib import Path

from ..candidate import Candidate
from ..task import Task
from ..util import run, tail
from . import formal_cec, formal_handshake, vcd

GATE_VERSION = 2


def _miter_sv(task: Task, ref_top: str, cand_top: str, lat_ref: int, lat_cand: int, cec: bool = False) -> str:
    """Latency-shifted miter; ``cec``: export cand_<out> / ref_<out>_d as outputs instead of asserting equality."""
    params = ", ".join(f".{k}({v})" for k, v in task.params.items())
    ins = [p for p in task.data_inputs]
    outs = task.outputs
    delay = lat_cand - lat_ref
    lines = ["module gr_miter ("]
    lines.append("    input logic clk" + ("," if ins or cec else ""))
    decl = [f"input logic [{p.width-1}:0] {p.name}" for p in ins]
    if cec:
        decl += [f"output logic [{p.width-1}:0] {pre}_{p.name}{suf}" for p in outs for pre, suf in (("cand", ""), ("ref", "_d"))]
    lines += [f"    {d}" + ("," if i < len(decl) - 1 else "") for i, d in enumerate(decl)]
    lines.append(");")
    for p in outs:
        lines.append(f"    logic [{p.width-1}:0] ref_{p.name}" + ("" if cec else f", cand_{p.name}, ref_{p.name}_d") + ";")
    conn = lambda pre: ", ".join([".clk(clk)"] + [f".{p.name}({p.name})" for p in ins] +
                                 [f".{p.name}({pre}_{p.name})" for p in outs])
    lines.append(f"    {ref_top} #({params}) u_ref ({conn('ref')});")
    lines.append(f"    {cand_top} #({params}) u_cand ({conn('cand')});")
    for p in outs:
        if delay == 0:
            lines.append(f"    assign ref_{p.name}_d = ref_{p.name};")
        else:
            lines.append(f"    logic [{p.width-1}:0] ref_{p.name}_sr [0:{delay-1}];")
            lines.append("    always_ff @(posedge clk) begin")
            lines.append(f"        ref_{p.name}_sr[0] <= ref_{p.name};")
            for i in range(1, delay):
                lines.append(f"        ref_{p.name}_sr[{i}] <= ref_{p.name}_sr[{i-1}];")
            lines.append("    end")
            lines.append(f"    assign ref_{p.name}_d = ref_{p.name}_sr[{delay-1}];")
    if cec:
        return "\n".join(lines + ["endmodule"]) + "\n"
    # cycle counter: outputs are compared only after both pipelines have been filled from real inputs
    # (history tasks: also after the input window has been filled, so both designs' outputs depend on real inputs only)
    fill = lat_cand + task.history
    lines.append("    logic [7:0] cyc = 8'd0;")
    lines.append(f"    always_ff @(posedge clk) if (cyc < 8'd{fill}) cyc <= cyc + 8'd1;")
    lines.append("    always_comb begin")
    lines.append(f"        if (cyc >= 8'd{fill}) begin")
    for p in outs:
        lines.append(f"            eq_{p.name}: assert (cand_{p.name} == ref_{p.name}_d);")
    lines.append("        end")
    lines.append("    end")
    lines.append("endmodule")
    return "\n".join(lines) + "\n"


def _run_sby(workdir: Path, name: str, files: list[Path], top: str, mode: str, depth: int, engines: list[str],
             timeout: int) -> tuple[str, "object"]:
    rel = lambda p: p.relative_to(workdir).as_posix()
    sby = "\n".join([
        "[options]", f"mode {mode}", f"depth {depth}", f"timeout {timeout}", "",
        "[engines]", *engines, "",
        "[script]",
        *[f"read_verilog -sv -formal {rel(f).replace('/', '__')}" for f in files],
        f"prep -top {top}",
        # flatten memories into registers: smtbmc's array encoding made even a 4-entry FIFO time out at depth 16
        "memory_map", "opt -fast", "",
        "[files]", *[f"{rel(f).replace('/', '__')} {rel(f)}" for f in files], "",
    ])
    (workdir / f"{name}.sby").write_text(sby)
    r = run(["sby", "-f", f"{name}.sby"], cwd=workdir, timeout_s=timeout + 60, log=workdir / f"{name}.log")
    m = re.search(r"DONE \((\w+), rc=(\d+)\)", r.stdout)
    return (m.group(1) if m else ("TIMEOUT" if r.timed_out else "ERROR")), r


def evaluate(task: Task, cand: Candidate, workdir: Path, cfg: dict | None = None) -> dict:
    cfg = {"latency": task.latency_ref, **(cfg or {})}
    fcfg = {**task.formal, **cfg.get("formal", {})}
    if task.kind in ("stream_handshake", "arbiter"):
        return _evaluate_props(task, cand, workdir, fcfg)
    if task.kind != "stream_comb":
        raise NotImplementedError(f"formal for kind {task.kind}")
    methods = fcfg.get("method", "window_bmc")
    if isinstance(methods, list):
        # portfolio in sequence: stop at the first decisive result; budget split evenly, or by ``shares`` (v2)
        total = int(fcfg.get("timeout_s", 300))
        shares = fcfg.get("shares")
        tried, spent, spent_cpu = [], 0.0, 0.0
        for i, m in enumerate(methods):
            left = total - int(spent)
            share = left // (len(methods) - i) if not shares else int(left * shares[i] / sum(shares[i:]))
            sub = {**fcfg, "method": m, "timeout_s": max(10, share)}
            r = evaluate(task, cand, workdir / m, {**cfg, "formal": sub})
            spent += r["runtime_s"]
            spent_cpu += r["cpu_s"]
            tried.append({"method": m, "status": r["status"], "runtime_s": r["runtime_s"]})
            if r["status"] in ("PROVEN", "FAIL"):
                break
        r.update(runtime_s=spent, cpu_s=spent_cpu, portfolio=tried)
        return r
    method = methods
    timeout = int(fcfg.get("timeout_s", 300))
    lat_c = int(cfg["latency"])
    if method == "abc_cec":
        return _evaluate_cec(task, cand, workdir, fcfg, lat_c, timeout)
    if method == "window_bmc":
        # Complete for stream_comb: check only the step at which both pipelines have been filled, starting from an
        # arbitrary register state (see module docstring). One unrolled SAT problem, no induction.
        mode, depth = "bmc", lat_c + 1 + task.history
        engines = fcfg.get("engines", ["smtbmc yices"])
    elif method == "latency_miter":
        mode, depth = "prove", int(fcfg.get("depth", 8))
        engines = fcfg.get("engines", ["abc pdr", "smtbmc yices"])
    else:
        raise ValueError(f"unknown formal method {method}")
    res: dict = {"ok": False, "status": "", "latency": lat_c, "method": method, "engines": engines,
                 "runtime_s": 0.0, "cpu_s": 0.0, "gate_version": GATE_VERSION}
    if lat_c not in task.latency_allowed:
        res.update(status="FAIL", reason=f"latency {lat_c} not in allowed set {task.latency_allowed}")
        return res

    workdir.mkdir(parents=True, exist_ok=True)
    ref = Candidate.from_files(task.reference_path)
    ref_files = ref.write(workdir / "ref", prefix_modules="gr_ref_")
    cand_files = cand.write(workdir / "cand", prefix_modules="gr_cand_")
    (workdir / "miter.sv").write_text(_miter_sv(task, "gr_ref_" + task.top, "gr_cand_" + task.top,
                                                task.latency_ref, lat_c))
    status, r = _run_sby(workdir, "equiv", [*ref_files, *cand_files, workdir / "miter.sv"], "gr_miter", mode,
                         depth, engines, timeout)
    res["runtime_s"], res["cpu_s"] = r.wall_s, r.cpu_s
    res["sby_status"] = status
    res["engine"] = _winning_engine(r.stdout)
    if status == "PASS":
        # prove mode: pdr / k-induction are unbounded proofs. window_bmc: complete by the window argument.
        res.update(ok=True, status="PROVEN")
    elif status == "FAIL":
        res["status"] = "FAIL"
        res["cex"] = _cex_summary(workdir, task, "equiv")
    elif status in ("UNKNOWN", "TIMEOUT"):
        res["status"] = "UNKNOWN"
    else:
        res["status"] = "ERROR"
        res["errors"] = [l for l in r.stdout.splitlines() if "ERROR" in l][:10] or [tail(r.stdout, 15)]
    return res


def _evaluate_cec(task: Task, cand: Candidate, workdir: Path, fcfg: dict, lat_c: int, timeout: int) -> dict:
    """abc_cec: unrolled window miter (Lc + H + 1 frames, free initial state) decided by ABC; see formal_cec.py.

    Runs formal_cec.ATTEMPTS (or ``abc_attempts``) in order until one is decisive. A FAIL is re-run with window_bmc
    (same problem) for a counterexample trace; ABC's verdict stands either way.
    """
    attempts = [tuple(a) for a in fcfg.get("abc_attempts", formal_cec.ATTEMPTS)]
    res: dict = {"ok": False, "status": "UNKNOWN", "latency": lat_c, "method": "abc_cec",
                 "engines": [f"{o}: {s}" for o, s, _ in attempts], "runtime_s": 0.0, "cpu_s": 0.0,
                 "gate_version": GATE_VERSION}
    if lat_c not in task.latency_allowed:
        res.update(status="FAIL", reason=f"latency {lat_c} not in allowed set {task.latency_allowed}")
        return res
    workdir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    left = lambda: timeout - (time.monotonic() - t0)
    ref = Candidate.from_files(task.reference_path)
    files = [*ref.write(workdir / "ref", prefix_modules="gr_ref_"), *cand.write(workdir / "cand", prefix_modules="gr_cand_")]
    (workdir / "cec_top.sv").write_text(_miter_sv(task, "gr_ref_" + task.top, "gr_cand_" + task.top,
                                                  task.latency_ref, lat_c, cec=True))
    net, r = formal_cec.netlist_json(workdir, [*files, workdir / "cec_top.sv"], "gr_miter", timeout)
    res["cpu_s"] += r.cpu_s
    if net is None:
        res.update(status="UNKNOWN" if r.timed_out else "ERROR", runtime_s=time.monotonic() - t0,
                   errors=[l for l in r.stdout.splitlines() if "ERROR" in l][:10] or [tail(r.stdout, 15)])
        return res
    frames = lat_c + task.history + 1
    pairs = [(f"cand_{p.name}", f"ref_{p.name}_d") for p in task.outputs]
    res["attempts"], errors = [], []
    try:
        for i, (order, script, share) in enumerate(attempts):
            if left() < 1:
                break
            aig, res["aig"] = formal_cec.unroll(net, "gr_miter", frames, pairs, order=order)
            budget = left() if i == len(attempts) - 1 else max(1.0, left() * float(share))
            status, r = formal_cec.abc_check(workdir / f"abc{i}", aig, max(1, int(budget)), script)
            res["cpu_s"] += r.cpu_s
            res["attempts"].append({"order": order, "script": script, "status": status, "runtime_s": r.wall_s})
            if status == "ERROR":
                errors += formal_cec.summary(r)
            if status in ("PROVEN", "FAIL"):
                res.update(status=status, ok=status == "PROVEN", engine=f"{order}: {script}")
                break
    except formal_cec.Unsupported as e:
        res.update(reason=f"abc_cec unsupported: {e}")
    res["runtime_s"] = time.monotonic() - t0
    if res["status"] == "UNKNOWN" and errors and all(a["status"] == "ERROR" for a in res["attempts"]):
        res.update(status="ERROR", errors=errors[:10])
    if res["status"] == "FAIL":
        bmc = evaluate(task, cand, workdir / "cex", {"latency": lat_c, "formal": {
            **fcfg, "method": "window_bmc", "timeout_s": max(10, min(60, int(left())))}})
        res.update(cex=bmc.get("cex"), cex_bmc_status=bmc["status"], runtime_s=res["runtime_s"] + bmc["runtime_s"])
    return res


def _evaluate_props(task: Task, cand: Candidate, workdir: Path, fcfg: dict) -> dict:
    """Property check: try an unbounded proof (abc pdr); if undecided, bounded model check to bmc_depth.

    Outcomes: PROVEN (pdr), BOUNDED_PASS (no violation within bmc_depth steps), FAIL (cex), UNKNOWN, ERROR.
    """
    timeout = int(fcfg.get("timeout_s", 300))
    depth = int(fcfg.get("bmc_depth", 24))
    prove_engines = fcfg.get("prove_engines", [])   # unbounded attempt is opt-in: abc pdr never closed the FIFO
    res: dict = {"ok": False, "status": "", "method": f"{task.kind}_props", "runtime_s": 0.0, "cpu_s": 0.0}
    workdir.mkdir(parents=True, exist_ok=True)
    cand_files = cand.write(workdir / "cand", prefix_modules="gr_cand_")
    if task.kind == "arbiter":
        top, text = "gr_arb_check", formal_handshake.arbiter_wrapper_sv(task, "gr_cand_" + task.top)
    else:
        top, text = "gr_hs_check", formal_handshake.wrapper_sv(task, "gr_cand_" + task.top)
    (workdir / "check.sv").write_text(text)
    files = [*cand_files, workdir / "check.sv"]
    if not prove_engines:
        return _bmc_only(res, workdir, files, top, depth, fcfg, timeout, task)
    status, r = _run_sby(workdir, "prove", files, top, "prove", depth, prove_engines, timeout // 2)
    res["runtime_s"] += r.wall_s
    res["cpu_s"] += r.cpu_s
    res["prove_status"] = status
    if status == "PASS":
        res.update(ok=True, status="PROVEN", engine="abc pdr")
        return res
    if status == "ERROR":
        res.update(status="ERROR", errors=[l for l in r.stdout.splitlines() if "ERROR" in l][:10] or [tail(r.stdout, 15)])
        return res
    if status == "FAIL":
        res.update(status="FAIL", cex=_cex_summary(workdir, task, "prove"), failed=_failed_props(r.stdout))
        return res
    return _bmc_only(res, workdir, files, top, depth, fcfg, timeout - timeout // 2, task)


def _bmc_only(res, workdir, files, top, depth, fcfg, timeout, task):
    status, r = _run_sby(workdir, "bmc", files, top, "bmc", depth, fcfg.get("bmc_engines", ["smtbmc yices"]), timeout)
    res["runtime_s"] += r.wall_s
    res["cpu_s"] += r.cpu_s
    res["bmc_status"] = status
    if status == "PASS":
        res.update(ok=True, status="BOUNDED_PASS", depth=depth)
    elif status == "FAIL":
        res.update(status="FAIL", cex=_cex_summary(workdir, task, "bmc"), failed=_failed_props(r.stdout))
    elif status in ("UNKNOWN", "TIMEOUT"):
        res["status"] = "UNKNOWN"
    else:
        res.update(status="ERROR", errors=[l for l in r.stdout.splitlines() if "ERROR" in l][:10] or [tail(r.stdout, 15)])
    return res


def _failed_props(log: str) -> list[str]:
    return sorted(set(re.findall(r"Assert failed in \S+: \S+ \((\w+)\)", log) +
                      re.findall(r"Assert failed in \S+: (\S+)", log)))[:10]


def _winning_engine(log: str) -> str | None:
    m = re.search(r"summary: engine_(\d+) \(([^)]*)\) returned (pass|FAIL)", log)
    return m.group(2) if m else None


def _cex_summary(workdir: Path, task: Task, name: str) -> dict | None:
    traces = sorted(workdir.glob(f"{name}/engine_*/trace*.vcd"))
    if not traces:
        return None
    try:
        sigs = vcd.parse(traces[0])
    except Exception as e:  # noqa: BLE001
        return {"error": f"vcd parse failed: {e}"}
    want = [p.name for p in task.data_inputs] + [f"{pre}_{p.name}" for p in task.outputs for pre in ("cand", "ref")]
    out = {}
    for name in want:
        match = [k for k in sigs if k.split(".")[-1] == name and k.count(".") == 1]
        if match:
            out[name] = sigs[match[0]]
    return {"trace": traces[0].relative_to(workdir).as_posix(), "signals": out}

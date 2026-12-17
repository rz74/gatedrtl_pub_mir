"""T0/T1: source policy checks, elaboration and interface check (Yosys), lint (Verilator)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..candidate import Candidate, _strip_comments
from ..task import Task
from ..util import run, tail

# Constructs the agent may not use. They either alter formal/simulation semantics or hide behavior from a
# particular verifier tier (e.g. `ifdef FORMAL` / `ifdef SYNTHESIS` branches).
FORBIDDEN = {
    "initial_block": r"\binitial\b",
    "system_random": r"\$(random|urandom|urandom_range|anyseq|anyconst|allseq|allconst)\b",
    "formal_statement": r"\b(assume|assert|cover|restrict)\b",
    "preprocessor_conditional": r"`(ifdef|ifndef|elsif|else|endif|define|undef|include)\b",
    "simulation_task": r"\$(display|write|finish|stop|fatal|error|warning|info|readmem[hb]|fopen)\b",
    "delay_control": r"#\s*\d",           # parameter overrides are #( ... ), never # followed by a digit
    "dpi_or_bind": r"\b(import\s+\"DPI|bind)\b",
}


FATAL_VERILATOR_WARNINGS = ("SELRANGE", "MULTIDRIVEN")


def policy_check(cand: Candidate) -> list[dict]:
    violations = []
    for fname, text in cand.sources:
        code = _strip_comments(text)
        for rule, pat in FORBIDDEN.items():
            for m in re.finditer(pat, code):
                line = code.count("\n", 0, m.start()) + 1
                violations.append({"rule": rule, "file": fname, "line": line, "text": m.group(0)})
    return violations


def _yosys_ports(task: Task, srcs: list[Path], workdir: Path) -> tuple[dict | None, str, float, float]:
    chparams = " ".join(f"-chparam {k} {v}" for k, v in task.params.items())
    script = (
        f"read_verilog -sv {' '.join(str(s) for s in srcs)}\n"
        f"hierarchy -check -top {task.top} {chparams}\n"
        "proc\n"
        f"write_json {workdir / 'elab.json'}\n"
        "flatten\n"
        f"tee -q -o {workdir / 'check.txt'} check\n"
    )
    (workdir / "elab.ys").write_text(script)
    r = run(["yosys", "-q", "-s", "elab.ys"], cwd=workdir, timeout_s=120, log=workdir / "elab.log")
    if not r.ok:
        return None, r.stdout, r.wall_s, r.cpu_s
    data = json.loads((workdir / "elab.json").read_text())
    top = data["modules"].get(task.top)
    if top is None:  # parametrized modules are renamed $paramod...; pick the one marked top
        top = next(m for m in data["modules"].values() if m.get("attributes", {}).get("top"))
    ports = {n: {"dir": {"input": "in", "output": "out"}.get(p["direction"], p["direction"]),
                 "width": len(p["bits"])} for n, p in top["ports"].items()}
    return ports, r.stdout, r.wall_s, r.cpu_s


def evaluate(task: Task, cand: Candidate, workdir: Path, cfg: dict | None = None) -> dict:
    workdir.mkdir(parents=True, exist_ok=True)
    srcs = cand.write(workdir / "src")
    res: dict = {"ok": False, "status": "", "runtime_s": 0.0, "cpu_s": 0.0}

    viol = policy_check(cand)
    res["policy_violations"] = viol
    if viol:
        res["status"] = "POLICY_VIOLATION"
        return res

    ports, log, wall, cpu = _yosys_ports(task, srcs, workdir)
    res["runtime_s"] += wall
    res["cpu_s"] += cpu
    if ports is None:
        res["status"] = "ELAB_ERROR"
        res["errors"] = [l for l in log.splitlines() if "ERROR" in l][:10] or [tail(log, 10)]
        return res

    expected = {p.name: {"dir": p.dir, "width": p.width} for p in task.ports}
    if ports != expected:
        res["status"] = "INTERFACE_MISMATCH"
        res["errors"] = [f"expected ports {expected}, got {ports}"]
        return res

    # Structural hazards on which simulators and synthesis/formal disagree: multiply-driven nets and
    # combinational loops. Verilator resolves multiple drivers silently, so without this check a design can pass
    # every simulation tier while formal (Yosys semantics) fails it (PUSH_LOG F10).
    chk = workdir / "check.txt"
    text = chk.read_text(errors="replace") if chk.exists() else ""
    hazards = [l.strip() for l in text.splitlines()
               if "conflicting drivers" in l.lower() or "drivers conflicting" in l.lower()
               or "found logic loop" in l.lower()]
    if hazards:
        res["status"] = "STRUCTURAL_ERROR"
        res["errors"] = hazards[:10]
        return res

    gflags = [f"-G{k}={v}" for k, v in task.params.items()]
    r = run(["verilator", "--lint-only", "-Wall", "-Wno-DECLFILENAME", "-Wno-UNUSEDPARAM", "-Wno-fatal",
             "--top-module", task.top, *gflags, *[str(s) for s in srcs]],
            cwd=workdir, timeout_s=120, log=workdir / "lint.log")
    res["runtime_s"] += r.wall_s
    res["cpu_s"] += r.cpu_s
    warnings = [l for l in r.stdout.splitlines() if l.startswith("%Warning")]
    errors = [l for l in r.stdout.splitlines() if l.startswith("%Error")]
    res["warnings"] = warnings[:50]
    res["n_warnings"] = len(warnings)
    if r.returncode != 0 or errors:
        res["status"] = "LINT_ERROR"
        res["errors"] = errors[:10] or [tail(r.stdout, 10)]
        return res
    # Out-of-range selects / multiple drivers: constructs whose simulated behavior differs from the synthesized
    # hardware (PUSH_LOG F10, F12). Rejected even though Verilator only warns.
    fatal = [w for w in warnings if any(f"%Warning-{c}" in w for c in FATAL_VERILATOR_WARNINGS)]
    if fatal:
        res["status"] = "STRUCTURAL_ERROR"
        res["errors"] = fatal[:10]
        return res
    res["ok"] = True
    res["status"] = "OK"
    return res

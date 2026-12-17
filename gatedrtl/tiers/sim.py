"""T2: simulation tiers (weak / published / strong / impossible) with cocotb + Verilator.

One Verilator build per candidate; each testbench tier is a separate simulation run on that build. For
``stream_comb`` tasks the recorded output trace is checked here against the golden model for every allowed
latency L: out_trace[k] == golden(stim[k - L + 1]); tasks with ``history: H`` (e.g. FIR) compare against
golden(stim[k-L-H+1 .. k-L+1]). The candidate passes a tier if some allowed L matches all
checked cycles; the smallest matching L is reported.
"""

from __future__ import annotations

import importlib.util
import json
import random
import time
from pathlib import Path

from ..candidate import Candidate
from ..task import REPO_ROOT, Task, eval_width
from . import arbiter_check, handshake_check
from ..util import tail

TIERS = ("weak", "published", "strong", "impossible")


def _load_tb(task: Task):
    spec = importlib.util.spec_from_file_location(f"gatedrtl_tb_{task.name}", task.root / "tb.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def stimulus(task: Task, tier: str, seed: int) -> tuple[list[dict], dict[int, dict]]:
    tb = _load_tb(task)
    rng = random.Random(f"{task.name}:{tier}:{seed}")
    fn = getattr(tb, tier)
    out = fn(rng, **task.params)
    if tier == "impossible":
        return out
    return out, {}


def check_trace(task: Task, stim: list[dict], trace: list[dict], overrides: dict[int, dict]) -> dict:
    golden = task.golden()
    outs = [p.name for p in task.outputs]
    hist = task.history
    expected = []
    for k, vec in enumerate(stim):
        if k < hist:   # output depends on inputs before the first vector: unspecified, not checked
            expected.append(None)
            continue
        # history tasks: golden(window, **params), window = the last hist+1 input vectors, oldest first
        e = golden(stim[k - hist:k + 1], **task.params) if hist else golden(**{p: vec[p] for p in vec}, **task.params)
        e = e if isinstance(e, dict) else {outs[0]: e}
        e.update(overrides.get(k, {}))
        expected.append(e)
    per_latency = {}
    for L in task.latency_allowed:
        mism = []
        for k, e in enumerate(expected):
            if e is None:
                continue
            got = trace[k + L - 1]
            for p in outs:
                if got[p] != e[p]:
                    mism.append({"cycle": k, "port": p, "input": stim[k], "expected": e[p], "got": got[p]})
        per_latency[L] = mism
        if not mism:
            return {"pass": True, "latency": L, "n_vectors": len(stim), "failing": []}
    # report the latency with the fewest mismatches as the most informative diagnosis
    bestL = min(per_latency, key=lambda L: len(per_latency[L]))
    m = per_latency[bestL]
    return {"pass": False, "latency": None, "closest_latency": bestL, "n_vectors": len(stim),
            "n_mismatch": len(m), "failing": m[:5]}


def evaluate(task: Task, cand: Candidate, workdir: Path, cfg: dict | None = None) -> dict:
    from cocotb_tools.runner import get_runner  # imported lazily: only available inside the container

    cfg = {"seed": 0, "tiers": list(TIERS), **(cfg or {})}
    workdir.mkdir(parents=True, exist_ok=True)
    srcs = cand.write(workdir / "src")
    res: dict = {"ok": False, "status": "", "tiers": {}, "runtime_s": 0.0, "cpu_s": 0.0}
    # default: Verilator (2-state). "icarus" (4-state) is used to study simulator diversity (PUSH_LOG F13).
    simulator = cfg.get("simulator", "verilator")
    runner = get_runner(simulator)
    build_args = ["-Wno-fatal", "-Wno-lint", "-Wno-style"] if simulator == "verilator" else ["-g2012"]
    t0 = time.monotonic()
    try:
        runner.build(sources=srcs, hdl_toplevel=task.top, parameters=task.params, build_dir=workdir / "sim_build",
                     build_args=build_args, always=True, log_file=workdir / "build.log",
                     **({"timescale": ("1ns", "1ps")} if simulator == "icarus" else {}))
    except Exception as e:  # noqa: BLE001 - any build failure is a candidate failure
        res["status"] = "SIM_BUILD_ERROR"
        log = (workdir / "build.log").read_text(errors="replace") if (workdir / "build.log").exists() else str(e)
        res["errors"] = [tail(log, 15)]
        res["runtime_s"] = time.monotonic() - t0
        return res
    res["build_s"] = time.monotonic() - t0

    if task.kind not in ("stream_comb", "stream_handshake", "arbiter"):
        raise NotImplementedError(f"sim harness for kind {task.kind}")
    for tier in cfg["tiers"]:
        stim, overrides = stimulus(task, tier, cfg["seed"])
        stim_file, out_file = workdir / f"stim_{tier}.json", workdir / f"out_{tier}.json"
        if task.kind == "stream_comb":
            module = "gatedrtl.tb.stream_comb_tb"
            stim_file.write_text(json.dumps({"stim": stim, "inputs": [p.name for p in task.data_inputs],
                                             "outputs": [p.name for p in task.outputs]}))
        elif task.kind == "arbiter":
            module = "gatedrtl.tb.arbiter_tb"
            stim_file.write_text(json.dumps({"phases": stim, "seed": f"{task.name}:{tier}:{cfg['seed']}",
                                             "n": task.params["N"]}))
        else:
            module = "gatedrtl.tb.handshake_tb"
            data_w = next(p.width for p in task.ports if p.name == "in_data")
            stim_file.write_text(json.dumps({"phases": stim, "seed": f"{task.name}:{tier}:{cfg['seed']}",
                                             "data_width": data_w}))
        out_file.unlink(missing_ok=True)
        t1 = time.monotonic()
        try:
            runner.test(hdl_toplevel=task.top, test_module=module, build_dir=workdir / "sim_build",
                        test_dir=workdir, results_xml=str(workdir / f"results_{tier}.xml"), log_file=workdir / f"sim_{tier}.log",
                        extra_env={"GR_STIM": str(stim_file), "GR_OUT": str(out_file), "PYTHONPATH": str(REPO_ROOT)})
            run_err = None
        except Exception as e:  # noqa: BLE001 - a crashing simulation is a failing candidate, not an env error
            run_err = repr(e)
        dt = time.monotonic() - t1
        if not out_file.exists():
            logf = workdir / f"sim_{tier}.log"
            log = logf.read_text(errors="replace") if logf.exists() else ""
            res["tiers"][tier] = {"pass": False, "error": tail(log, 15) or run_err, "runtime_s": dt}
            continue
        trace = json.loads(out_file.read_text())
        if task.kind == "stream_comb":
            r = check_trace(task, stim, trace, overrides)
        elif task.kind == "arbiter":
            r = arbiter_check.check(trace, task.params["N"], eval_width(task.raw["arbiter"]["max_wait"], task.params),
                                    overrides)
        else:
            hs = task.raw["handshake"]
            r = handshake_check.check(trace, eval_width(hs["capacity"], task.params), int(hs["max_latency"]),
                                      overrides)
        r["runtime_s"] = dt
        res["tiers"][tier] = r
    res["runtime_s"] = time.monotonic() - t0
    res["ok"] = True
    res["status"] = "OK"
    return res

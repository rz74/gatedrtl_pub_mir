"""Physical tier: full ORFS nangate45 flow (floorplan -> place -> CTS -> route -> finish) for one candidate.

All per-stage ORFS metrics JSON files are merged into ``orfs_metrics``; a small set of normalized fields is
extracted into ``metrics``. Per-stage elapsed times come from the ORFS logs so EDA cost can be attributed by stage.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

from .. import orfs
from ..candidate import Candidate
from ..task import Task
from ..util import tail

MIN_CORE_SIDE_UM = 40.0   # below this the nangate45 default PDN cannot place its straps


def _first(d: dict, *keys):
    for k in keys:
        if k in d and d[k] not in (None, "N/A", "ERR"):
            return d[k]
    return None


def logic_area(om: dict) -> float | None:
    """Placed standard-cell area excluding tap cells (ORFS instance area already excludes fill cells).
    Includes timing-repair and clock buffers, which are real costs of closing timing."""
    std = om.get("finish__design__instance__area__stdcell")
    if std is None:
        return None
    return std - (om.get("finish__design__instance__area__class:tap_cell") or 0.0)


def merged_metrics(logs: Path) -> dict:
    out: dict = {}
    for f in sorted(logs.glob("*.json")):
        try:
            out.update(json.loads(f.read_text()))
        except json.JSONDecodeError:
            pass
    return out


def stage_times(logs: Path) -> dict[str, float]:
    t = {}
    for f in sorted(logs.glob("*.log")):
        m = re.search(r"Elapsed time: (?:(\d+):)?(\d+):([\d.]+)\[h:\]min:sec", f.read_text(errors="replace"))
        if m:
            h, mi, s = int(m.group(1) or 0), int(m.group(2)), float(m.group(3))
            t[f.stem] = h * 3600 + mi * 60 + s
    return t


def evaluate(task: Task, cand: Candidate, workdir: Path, cfg: dict | None = None) -> dict:
    cfg = cfg or {}
    workdir = workdir.resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    res: dict = {"ok": False, "status": "", "runtime_s": 0.0, "cpu_s": 0.0}
    pd_cfg = dict(cfg.get("orfs", {}))
    seed = cfg.get("seed")
    if seed is not None:  # global placement randomness knob, for noise-floor measurement
        pd_cfg["GPL_RANDOM_SEED"] = int(seed)
    conf = orfs.write_design(task, cand, workdir, pd_cfg)

    # synth first so the floorplan can be sized; ORFS will not redo it in the full run
    r = orfs.make(workdir, conf, "synth", timeout_s=900)
    res["runtime_s"] += r.wall_s
    res["cpu_s"] += r.cpu_s
    d = orfs.dirs(workdir)
    if not r.ok:
        res.update(status="SYNTH_ERROR", errors=[tail(r.stdout, 15)])
        return res
    area = json.loads((d["logs"] / "1_synth.json").read_text())["synth__design__instance__area"]
    util = float({**task.raw.get("orfs", {}), **pd_cfg}.get("CORE_UTILIZATION", 40))
    side = math.sqrt(area / (util / 100.0))
    res["floorplan_mode"] = "utilization"
    if side < MIN_CORE_SIDE_UM and "CORE_AREA" not in pd_cfg:
        # tiny design: fixed minimum core, recorded so the low utilization is visible in the analysis
        s, margin = MIN_CORE_SIDE_UM, 5.0
        pd_cfg.update(DIE_AREA=f"0 0 {s + 2*margin:.1f} {s + 2*margin:.1f}",
                      CORE_AREA=f"{margin} {margin} {s + margin:.1f} {s + margin:.1f}")
        conf = orfs.write_design(task, cand, workdir, pd_cfg)
        res["floorplan_mode"] = "min_core"
    r = orfs.make(workdir, conf, "finish", timeout_s=cfg.get("timeout_s", 3600), threads=cfg.get("threads", 1))
    res["runtime_s"] += r.wall_s
    res["cpu_s"] += r.cpu_s
    om = merged_metrics(d["logs"])
    res["stage_s"] = stage_times(d["logs"])
    if not r.ok:
        res.update(status="TIMEOUT" if r.timed_out else "PD_ERROR",
                   errors=[l for l in r.stdout.splitlines() if "ERROR" in l][:10] or [tail(r.stdout, 15)])
        res["orfs_metrics"] = om
        return res
    P = task.clock_period_ns
    ws = _first(om, "finish__timing__setup__ws", "detailedroute__timing__setup__ws")
    m = {
        "area_um2": logic_area(om),
        "instance_area_um2": _first(om, "finish__design__instance__area"),
        "repair_buffer_area_um2": om.get("finish__design__instance__area__class:timing_repair_buffer"),
        "clock_buffer_area_um2": om.get("finish__design__instance__area__class:clock_buffer"),
        "cells": _first(om, "finish__design__instance__count__stdcell", "finish__design__instance__count"),
        "core_area_um2": _first(om, "finish__design__core__area", "floorplan__design__core__area"),
        "util": _first(om, "finish__design__instance__utilization"),
        "wns_ns": ws,
        "tns_ns": _first(om, "finish__timing__setup__tns"),
        "hold_ws_ns": _first(om, "finish__timing__hold__ws"),
        "wirelength_um": _first(om, "detailedroute__route__wirelength", "globalroute__route__wirelength"),
        "drc_errors": _first(om, "detailedroute__route__drc_errors"),
        "power_w": _first(om, "finish__power__total"),
        "clock_period_ns": P,
    }
    if ws is not None and P - ws > 0:
        m["fmax_mhz"] = 1000.0 / (P - ws)
    res.update(ok=True, status="OK", metrics=m, orfs_metrics=om)
    return res

"""Proxy PPA tier: ORFS synthesis (same Yosys flow the physical tier uses) + OpenSTA on the unplaced netlist.

Using the ORFS synthesis step for the proxy means the proxy and the physical flow see the identical netlist, so
proxy-vs-physical differences measure exactly what floorplanning, placement, CTS and routing add.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from .. import orfs
from ..candidate import Candidate
from ..task import Task
from ..util import run, tail

STA_TCL = Path(__file__).with_name("sta_proxy.tcl")


def parse_slack(text: str) -> dict:
    block = text.split("GR_BEGIN_SLACK", 1)[-1].split("GR_END_SLACK", 1)[0]
    out = {}
    if m := re.search(r"worst slack max\s+(\S+)", block):
        out["wns_ns"] = float(m.group(1))
    if m := re.search(r"worst slack min\s+(\S+)", block):
        out["hold_ws_ns"] = float(m.group(1))
    if m := re.search(r"tns max\s+(\S+)", block):
        out["tns_ns"] = float(m.group(1))
    return out


def parse_critical_path(rpt: str) -> dict:
    first = rpt.split("Startpoint:", 2)
    if len(first) < 2:
        return {}
    path = "Startpoint:" + first[1]
    sp = re.search(r"Startpoint: (\S+)", path)
    ep = re.search(r"Endpoint: (\S+)", path)
    arr = re.search(r"(\S+)\s+data arrival time", path)
    cells = re.findall(r"\s\S+/\S+ \((\w+)\)\s*$", path.split("data arrival time")[0], flags=re.MULTILINE)
    return {
        "crit_startpoint": sp.group(1) if sp else None,
        "crit_endpoint": ep.group(1) if ep else None,
        "crit_arrival_ns": float(arr.group(1)) if arr else None,
        "crit_depth": max(0, len(cells) - 1),     # last entry is the capturing flop's D pin
        "crit_cells": cells[:-1][:40],
    }


def cell_breakdown(stat_txt: str) -> dict[str, int]:
    cells = {}
    for m in re.finditer(r"^\s+(\d+)\s+[\d.]+\s+\d+\s+[\d.]+\s+(\w+_X\d+)\s*$", stat_txt, flags=re.MULTILINE):
        cells[m.group(2)] = int(m.group(1))
    return cells


def sta(workdir: Path, results: Path) -> tuple[dict, float, float]:
    env = {"GR_RESULTS": str(results), "GR_WORK": str(workdir),
           "PLATFORM_DIR": str(orfs.FLOW_HOME / "platforms" / orfs.PLATFORM)}
    r = run([os.environ.get("OPENROAD_EXE", "openroad"), "-no_init", "-exit", str(STA_TCL)], cwd=workdir,
            timeout_s=300, env=env, log=workdir / "sta_proxy.log")
    m = parse_slack(r.stdout)
    rpt = workdir / "proxy_timing.rpt"
    if rpt.exists():
        m.update(parse_critical_path(rpt.read_text()))
    return m, r.wall_s, r.cpu_s


def evaluate(task: Task, cand: Candidate, workdir: Path, cfg: dict | None = None) -> dict:
    cfg = cfg or {}
    workdir = workdir.resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    res: dict = {"ok": False, "status": "", "runtime_s": 0.0, "cpu_s": 0.0}
    conf = orfs.write_design(task, cand, workdir, cfg.get("orfs", {}))
    r = orfs.make(workdir, conf, "synth", timeout_s=cfg.get("timeout_s", 900))
    res["runtime_s"], res["cpu_s"] = r.wall_s, r.cpu_s
    d = orfs.dirs(workdir)
    if not r.ok or not (d["results"] / "1_synth.odb").exists():
        res["status"] = "TIMEOUT" if r.timed_out else "SYNTH_ERROR"
        res["errors"] = [l for l in r.stdout.splitlines() if "ERROR" in l][:10] or [tail(r.stdout, 15)]
        return res
    mjson = json.loads((d["logs"] / "1_synth.json").read_text())
    netlist = d["results"] / "1_2_yosys.v"
    # identical netlists (synthesis often canonicalizes different RTL to the same gates) need no new PD run
    res["netlist_hash"] = hashlib.sha256(netlist.read_bytes()).hexdigest() if netlist.exists() else None
    stat_txt = (d["reports"] / "synth_stat.txt").read_text()
    cells = cell_breakdown(stat_txt)
    seq = re.search(r"used for sequential elements: ([\d.]+)", stat_txt)
    m = {
        "area_um2": mjson.get("synth__design__instance__area"),
        "cells": mjson.get("synth__design__instance__count"),
        "nets": mjson.get("synth__design__nets"),
        "seq_area_um2": float(seq.group(1)) if seq else None,
        "ffs": sum(n for c, n in cells.items() if c.startswith(("DFF", "SDFF"))),
        "cell_types": cells,
    }
    t, w2, c2 = sta(workdir, d["results"])
    m.update(t)
    res["runtime_s"] += w2
    res["cpu_s"] += c2
    if "wns_ns" not in m:
        res["status"] = "STA_ERROR"
        res["errors"] = [tail((workdir / "sta_proxy.log").read_text(), 15)]
        res["metrics"] = m
        return res
    P = task.clock_period_ns
    m["clock_period_ns"] = P
    # period-shift estimate: the clock period at which the worst path would have zero slack
    m["fmax_mhz"] = 1000.0 / (P - m["wns_ns"]) if P - m["wns_ns"] > 0 else None
    res.update(ok=True, status="OK", metrics=m)
    return res

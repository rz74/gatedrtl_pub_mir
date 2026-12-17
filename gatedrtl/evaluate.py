"""Run a candidate through the evaluation tiers with caching, producing one metrics record.

Tier order: lint (T0/T1) -> sim (T2, all testbench tiers) -> formal (T3) -> synth (proxy PPA) -> pd (physical).
Gating policy is NOT applied here: for experiments every candidate that elaborates is run through every requested
tier so that verifier tiers can be compared against ground truth. Reward shaping (gates) lives in reward.py.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from . import cache as cache_mod
from .candidate import Candidate
from .task import REPO_ROOT, Task

ALL_TIERS = ("lint", "sim", "formal", "synth", "pd")


def _tier_module(name: str):
    import importlib
    return importlib.import_module(f"gatedrtl.tiers.{name}")


_TIER_IRRELEVANT = {  # task.yaml sections that cannot affect a tier's result (kept out of its cache key)
    "lint": {"formal", "orfs", "objectives", "clock_period_ns", "latency", "handshake", "arbiter"},
    "sim": {"formal", "orfs", "objectives", "clock_period_ns"},
    "sim4": {"formal", "orfs", "objectives", "clock_period_ns"},
    "formal": {"orfs", "objectives", "clock_period_ns"},
    "synth": {"formal", "objectives", "latency", "handshake", "arbiter"},
    "pd": {"formal", "objectives", "latency", "handshake", "arbiter"},
}


# Source files whose content determines a tier's result: the tier's code, and task files it reads.
_PKG = Path(__file__).resolve().parent
_TIER_CODE = {
    "lint": ["tiers/lint.py", "candidate.py"],
    "sim": ["tiers/sim.py", "tiers/handshake_check.py", "tiers/arbiter_check.py", "tb/stream_comb_tb.py",
            "tb/handshake_tb.py", "tb/arbiter_tb.py"],
    "sim4": ["tiers/sim4.py", "tiers/sim.py", "tiers/handshake_check.py", "tiers/arbiter_check.py",
             "tb/stream_comb_tb.py", "tb/handshake_tb.py", "tb/arbiter_tb.py"],
    "formal": ["tiers/formal.py", "tiers/formal_cec.py", "tiers/formal_handshake.py", "candidate.py"],
    "synth": ["tiers/synth.py", "tiers/sta_proxy.tcl", "orfs.py"],
    "pd": ["tiers/pd.py", "orfs.py"],
}
_TIER_TASK_FILES = {"sim": ["tb.py", "golden.py"], "sim4": ["tb.py", "golden.py"], "formal": ["@reference"]}


def _file_digest(paths: list[Path]) -> str:
    import hashlib
    h = hashlib.sha256()
    for p in paths:
        h.update(p.name.encode() + b"\0" + (p.read_bytes() if p.exists() else b"<missing>") + b"\0")
    return h.hexdigest()


def _task_cfg(task: Task, tier: str) -> dict:
    skip = _TIER_IRRELEVANT.get(tier, set())
    cfg = {k: task.raw[k] for k in sorted(task.raw) if k not in skip}
    task_files = [task.reference_path if f == "@reference" else task.root / f for f in _TIER_TASK_FILES.get(tier, [])]
    cfg["_code"] = _file_digest([_PKG / f for f in _TIER_CODE.get(tier, [])] + task_files)
    return cfg


def evaluate(task: Task, cand: Candidate, tiers=ALL_TIERS, cfg: dict | None = None,
             cache: cache_mod.Cache | None = None, workroot: Path | None = None) -> dict:
    cfg = cfg or {}
    cache = cache or cache_mod.Cache()
    workroot = workroot or REPO_ROOT / "build" / "work"
    rec: dict = {
        "task": task.name, "rtl_hash": cand.rtl_hash, "parent_hash": cand.parent, "meta": cand.meta,
        "tool_versions": cache_mod.tool_versions(), "config": cfg, "tiers": {},
    }
    t0 = time.monotonic()
    for tier in tiers:
        tcfg = dict(cfg.get(tier, {}))
        # Formal needs the latency inferred by simulation; it is part of the formal cache key.
        if tier in ("formal",) and "latency" not in tcfg:
            tcfg["latency"] = infer_latency(task, rec["tiers"].get("sim"))
        key = cache_mod.cache_key(tier, tcfg, _task_cfg(task, tier), cand.rtl_hash)
        hit = cache.get(tier, key)
        if hit is None:
            # per-process directory: independent runs (parallel seeds) evaluating the same design at the same time
            # must not share tool outputs; the cache still deduplicates finished results by content
            workdir = workroot / task.name / cand.short_hash / f"{tier}-{key[:8]}-{os.getpid()}"
            r = _tier_module(tier).evaluate(task, cand, workdir, tcfg)
            r["cache_key"] = key
            r["cached"] = False
            cache.put(tier, key, r)
        else:
            r = hit
        rec["tiers"][tier] = r
        if tier == "lint" and not r["ok"]:
            break  # nothing downstream can run on a design that does not elaborate
    rec["wall_s"] = time.monotonic() - t0
    return rec


def infer_latency(task: Task, sim_rec: dict | None) -> int:
    """Latency used for formal checking: from the strongest simulation tier that passed, else the reference."""
    if task.kind != "stream_comb":
        return task.latency_ref  # handshake properties are latency-insensitive
    if sim_rec and sim_rec.get("ok"):
        for tier in ("strong", "published", "weak"):
            t = sim_rec["tiers"].get(tier, {})
            if t.get("pass"):
                return int(t["latency"])
        for tier in ("strong", "published", "weak"):
            t = sim_rec["tiers"].get(tier, {})
            if t.get("closest_latency"):
                return int(t["closest_latency"])
    return task.latency_ref


def main(argv=None):
    import argparse

    from .task import load_task

    ap = argparse.ArgumentParser(description="Evaluate one candidate RTL against a GatedRTL task.")
    ap.add_argument("--task", required=True)
    ap.add_argument("--rtl", nargs="+", help="candidate source files (default: task reference)")
    ap.add_argument("--tiers", default=",".join(ALL_TIERS))
    ap.add_argument("--param", action="append", default=[], help="override task parameter, e.g. W=256")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--out", help="write the metrics record to this JSON file")
    a = ap.parse_args(argv)
    task = load_task(a.task, {k: int(v) for k, v in (x.split("=") for x in a.param)})
    cand = Candidate.from_files(*(a.rtl or [task.reference_path]))
    rec = evaluate(task, cand, tiers=a.tiers.split(","), cache=cache_mod.Cache(enabled=not a.no_cache))
    text = json.dumps(rec, indent=1, default=str)
    if a.out:
        Path(a.out).write_text(text)
    print(text)


if __name__ == "__main__":
    main()

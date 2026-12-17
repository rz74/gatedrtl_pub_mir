"""Evaluate every variant of a task's architecture families through all tiers (parallel, cached).

    python -m gatedrtl.sweep --task popcount --tiers lint,sim,formal,synth,pd --jobs 4 --out results/raw/sweep_popcount.jsonl

Also accepts extra candidate files (e.g. known-bad fixtures) with --extra.
"""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from .candidate import Candidate
from .evaluate import ALL_TIERS, evaluate
from .task import load_task
from .variants import enumerate_variants


def _job(args):
    task_name, params, cand, tiers, cfg = args
    task = load_task(task_name, params)
    return evaluate(task, cand, tiers=tiers, cfg=cfg)


def default_jobs() -> int:
    """Parallelism bounded by CPUs and by memory (assume <= 2 GB per job, keep 2 GB headroom)."""
    try:
        with open("/sys/fs/cgroup/memory.max") as f:
            lim = f.read().strip()
        mem_gb = int(lim) / 2**30 if lim != "max" else os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30
    except (OSError, ValueError):
        mem_gb = 8
    return max(1, min(os.cpu_count() or 1, int((mem_gb - 2) // 2)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--param", action="append", default=[])
    ap.add_argument("--tiers", default=",".join(ALL_TIERS))
    ap.add_argument("--extra", nargs="*", default=[])
    ap.add_argument("--pd-seeds", default="", help="comma list of GPL seeds: re-run pd per seed (noise floor)")
    ap.add_argument("--pd-orfs", action="append", default=[],
                    help="ORFS variable override for the pd tier, e.g. CORE_UTILIZATION=70 (repeatable)")
    ap.add_argument("--only-family", default="", help="comma list: evaluate only these families (e.g. reference)")
    ap.add_argument("--jobs", type=int, default=0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    params = {k: int(v) for k, v in (x.split("=") for x in a.param)}
    task = load_task(a.task, params)
    cands = enumerate_variants(task)
    for f in a.extra:
        cands.append(Candidate.from_files(f, family="extra:" + Path(f).stem, knobs={}))
    if a.only_family:
        keep = set(a.only_family.split(","))
        cands = [c for c in cands if c.meta.get("family") in keep]
    tiers = a.tiers.split(",")
    seeds = [int(s) for s in a.pd_seeds.split(",") if s != ""] or [None]
    orfs_over = dict(x.split("=", 1) for x in a.pd_orfs)
    jobs = []
    for c in cands:
        for s in seeds:
            pd = {**({"seed": s} if s is not None else {}), **({"orfs": orfs_over} if orfs_over else {})}
            jobs.append((a.task, params, c, tiers, {"pd": pd} if pd else {}))
    n = a.jobs or default_jobs()
    print(f"[sweep] {len(cands)} candidates x {len(seeds)} pd seeds, {n} parallel jobs", flush=True)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=n) as pool, open(out, "a") as fo:
        futs = {pool.submit(_job, j): j for j in jobs}
        for i, fut in enumerate(as_completed(futs), 1):
            j = futs[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001 - record the infrastructure failure, keep sweeping
                rec = {"task": a.task, "rtl_hash": j[2].rtl_hash, "meta": j[2].meta, "error": repr(e)}
            rec["pd_seed"] = j[4].get("pd", {}).get("seed")
            rec["pd_orfs"] = j[4].get("pd", {}).get("orfs", {})
            fo.write(json.dumps(rec, default=str) + "\n")
            fo.flush()
            t = rec.get("tiers", {})
            print(f"[sweep] {i}/{len(jobs)} {rec['meta'].get('family')} {rec['meta'].get('knobs')} "
                  f"formal={t.get('formal', {}).get('status')} synth_area={t.get('synth', {}).get('metrics', {}).get('area_um2')} "
                  f"pd={t.get('pd', {}).get('status')} err={rec.get('error')}", flush=True)


if __name__ == "__main__":
    main()

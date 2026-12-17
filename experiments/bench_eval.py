"""Evaluation-throughput benchmark: how fast can the verifier stack score designs, uncached?

RL training spends most of its wall time waiting for rewards, so this number sizes the CPU side of an RL run.
Designs are sampled from logged Exp 1 search children (realistic candidates, correct and incorrect) and scored
with the cache disabled, timing every tier separately.

    python experiments/bench_eval.py --per-task 16 --jobs 4 --md results/bench_eval.md
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import random
import statistics as st
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gatedrtl.candidate import Candidate  # noqa: E402
from gatedrtl.evaluate import _tier_module, infer_latency  # noqa: E402
from gatedrtl.task import load_task  # noqa: E402

TIERS = ["lint", "sim", "formal", "synth"]


def sample(pattern: str, per_task: int, seed: int) -> list[tuple[str, dict]]:
    by_task = defaultdict(dict)
    for f in sorted(glob.glob(str(ROOT / pattern))):
        for line in open(f):
            r = json.loads(line)
            if r.get("kind") == "child" and r.get("lint") == "OK":
                by_task[r["task"]][r["rtl_hash"]] = r["rtl"]
    rng = random.Random(seed)
    out = []
    for t in sorted(by_task):
        hashes = sorted(by_task[t])
        out += [(t, by_task[t][h]) for h in rng.sample(hashes, min(per_task, len(hashes)))]
    return out


def bench_one(arg):
    task_name, sources, workroot = arg
    task = load_task(task_name)
    cand = Candidate(sources=tuple(sorted(sources.items())))
    times, tiers = {}, {}
    for tier in TIERS:
        cfg = {"latency": infer_latency(task, tiers.get("sim"))} if tier == "formal" else {}
        t0 = time.monotonic()
        r = _tier_module(tier).evaluate(task, cand, Path(workroot) / task_name / cand.short_hash / tier, cfg)
        times[tier] = time.monotonic() - t0
        tiers[tier] = r
        if tier == "lint" and not r["ok"]:
            break
    return {"task": task_name, "times": times, "formal": tiers.get("formal", {}).get("status")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pattern", default="results/raw/exp1_v2/*.jsonl")
    ap.add_argument("--per-task", type=int, default=16)
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--md")
    a = ap.parse_args()
    designs = sample(a.pattern, a.per_task, a.seed)
    workroot = ROOT / "build" / "bench"
    t0 = time.monotonic()
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        res = list(pool.map(bench_one, [(t, s, str(workroot)) for t, s in designs]))
    wall = time.monotonic() - t0

    def q(xs, p):
        xs = sorted(xs)
        return xs[min(len(xs) - 1, int(p * len(xs)))]

    lines = ["# Evaluation throughput (uncached)", "",
             f"{len(res)} designs sampled from `{a.pattern}` (lint-clean search children, seed {a.seed}), "
             f"{a.jobs} parallel workers on {os.cpu_count()} CPUs. Seconds per design per tier: median / 90th pct.",
             "", "| task | n | " + " | ".join(TIERS) + " | total median | total p90 |",
             "|---|---|" + "---|" * (len(TIERS) + 2)]
    by = defaultdict(list)
    for r in res:
        by[r["task"]].append(r)
    for t in sorted(by):
        rs = by[t]
        cells = []
        for tier in TIERS:
            xs = [r["times"][tier] for r in rs if tier in r["times"]]
            cells.append(f"{st.median(xs):.1f} / {q(xs, 0.9):.1f}" if xs else "–")
        tot = [sum(r["times"].values()) for r in rs]
        lines.append(f"| {t} | {len(rs)} | " + " | ".join(cells) + f" | {st.median(tot):.1f} | {q(tot, 0.9):.1f} |")
    cpu_s = sum(sum(r["times"].values()) for r in res)
    lines += ["", f"Wall time {wall:.0f} s for {len(res)} designs: **{len(res) / wall * 3600:.0f} designs/hour** "
              f"with {a.jobs} workers; {cpu_s / len(res):.1f} worker-seconds per design on average "
              f"(≈ {3600 * len(res) / cpu_s:.0f} designs/hour per worker)."]
    text = "\n".join(lines) + "\n"
    print(text)
    if a.md:
        Path(a.md).write_text(text)
    (ROOT / "build" / "bench_eval.json").write_text(json.dumps(res))


if __name__ == "__main__":
    main()

"""Recover Exp 7 calibration from original, unedited generations after a scoring outage."""
import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.exp7 import pilot, read, schedule
from gatedrtl.rl.fsm import score


def replay_one(job):
    row, (problem, meta) = job
    if any(row[k] != v for k, v in meta.items()):
        raise ValueError("draw metadata changed or out of order")
    original = {k: row[k] for k in ("text", "tokens", "finish")}
    fresh = dict(meta, **original, **score(problem.task, row["text"]))
    if row.get("rtl_hash") != fresh.get("rtl_hash"):
        raise ValueError("extracted RTL changed")
    return fresh


def replay(path, dest, workers):
    before = read(path)
    jobs = list(zip(before, schedule(None, "pilot", 0), strict=True))
    dest.mkdir(parents=True, exist_ok=False)
    after = dest / "replayed.jsonl"
    with after.open("x") as f, ProcessPoolExecutor(workers) as pool:
        for row in pool.map(replay_one, jobs):
            print(json.dumps(row), file=f, flush=True)
    rows = read(after)
    decision = pilot(rows)
    (dest / "replayed_decision.json").write_text(json.dumps(decision, indent=2))
    print("Original", Counter(r["status"] for r in before))
    print("Replay", Counter(r["status"] for r in rows))
    print("Selected", decision["selected"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    replay(args.path, args.dest, args.jobs)

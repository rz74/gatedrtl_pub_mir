"""Verify exported demonstrations and independently exercise every new reference."""
import argparse
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.exp7e import CELL, export, problems, read, training
from experiments.fsm_oracle import check
from gatedrtl.fsm import messages
from gatedrtl.rl.fsm import score


def audit(job):
    p, text = job
    with tempfile.TemporaryDirectory() as tmp:
        edges, highs = check(p, Path(tmp))
    if score(p.task, text)["status"] != "PROVEN":
        raise ValueError(f"failed positive control {p.key}")
    return edges, highs


def jobs():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "examples.jsonl"
        export(path)
        rows = read(path)
    for p, row in zip(training(CELL).values(), rows, strict=True):
        if row["messages"][:-1] != messages(p.task) or row["meta"]["key"] != p.key:
            raise ValueError("training example misalignment")
        yield p, row["messages"][-1]["content"]
    for p in problems():
        if p.split != "seen":
            yield p, p.task.example()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=3)
    with ProcessPoolExecutor(ap.parse_args().jobs) as pool:
        stats = list(pool.map(audit, jobs()))
    print(len(stats), "proven controls,", sum(n for n, _ in stats), "edges,", sum(h for _, h in stats), "hits")

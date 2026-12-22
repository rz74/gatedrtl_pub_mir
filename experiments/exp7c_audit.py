"""Check timing probes using known designs only, without any model responses."""
import argparse
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.exp7b_checks import simulate
from experiments.exp7c import problems
from experiments.fsm_oracle import check
from gatedrtl.tiers.formal_fsm import evaluate


def audit(problem):
    task = problem.task
    word = task.pattern
    n = len(word)
    good = task.example()
    # Keep the fill guard but compare only the previous n-1 samples.
    bad = good.replace(f"((history << 1) | din) == {n}'b{word}",
                       f"history[{n-2}:0] == {n-1}'b{word[:-1]}")
    with tempfile.TemporaryDirectory() as tmp:
        edges, highs = check(problem, Path(tmp))
    for rtl, desired in [(good, "PROVEN"), (bad, "FAIL")]:
        result = evaluate(task, rtl)
        if result["status"] != desired:
            raise ValueError(f"{problem.key} expected {desired} got {result['status']}")
        test = simulate(problem, rtl, last_bit=True)
        if not test["exact"] or any(test[k] != (desired == "PROVEN")
                                    for k in ("last_bit", "neighbors", "all_vectors")):
            raise ValueError(f"{problem.key} unexpected {test}")
    return edges, highs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=3)
    with ProcessPoolExecutor(ap.parse_args().jobs) as pool:
        stats = list(pool.map(audit, problems()))
    print(len(stats), "references,", sum(n for n, _ in stats), "edges,", sum(h for _, h in stats), "hits")
    print(len(stats), "correct alternatives proved,", len(stats), "prefix-only errors detected")

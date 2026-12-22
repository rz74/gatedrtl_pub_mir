"""Controls for the state scaffold. These completions stay out of model prompts."""
import argparse
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.exp7d import TODO, problems, scaffold
from experiments.fsm_oracle import check
from gatedrtl.tiers.formal_fsm import evaluate


def filled(task, guard=True):
    n = len(task.pattern)
    sample = f"{{history[{n-2}:0], din}}"
    condition = f"(filled >= {n-1}) && " if guard else ""
    update = (f"history <= {sample};\n"
              f"      hit <= {condition}({sample} == {n}'b{task.pattern});")
    return scaffold(task).replace(TODO, update)


def audit(problem):
    task = problem.task
    with tempfile.TemporaryDirectory() as tmp:
        edges, highs = check(problem, Path(tmp))
    shortcut = "PROVEN" if task.pattern[0] == "1" else "FAIL"
    for src, expected in [(scaffold(task), "FAIL"), (filled(task), "PROVEN"),
                          (filled(task, False), shortcut)]:
        result = evaluate(task, src)
        if result["status"] != expected:
            raise ValueError(f"{problem.key} expected {expected} got {result['status']}")
    return edges, highs, shortcut


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=3)
    with ProcessPoolExecutor(ap.parse_args().jobs) as pool:
        stats = list(pool.map(audit, problems()))
    print(len(stats), "references,", sum(n for n, _, _ in stats), "edges,", sum(h for _, h, _ in stats), "hits")
    print(len(stats), "blank failures and filled proofs. Unguarded comparison", Counter(x for _, _, x in stats))

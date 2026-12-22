"""Calibration only. Measure how often a simplified detector is actually correct."""
from collections import Counter

from gatedrtl.fsm import suite
from gatedrtl.tiers.formal_fsm import evaluate


def shortcut(task):
    n = len(task.pattern)
    # Zero-initialized history, no fill tracking. Always safe when the first required bit is 1.
    return task.example().replace(f"(filled >= {n-1})", "1'b1")


if __name__ == "__main__":
    counts = Counter()
    for p in suite():
        if p.split == "cal":
            first = p.task.pattern[0]
            r = evaluate(p.task, shortcut(p.task))
            counts[p.cell, first, r["status"]] += 1
            if r["status"] != ("PROVEN" if first == "1" else "FAIL"):
                raise SystemExit((p.key, r))
    for key, n in sorted(counts.items()):
        print(*key, n)

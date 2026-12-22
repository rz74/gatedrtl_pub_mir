"""CPU audit of the entire frozen generator. Never mix planted outcomes with a policy sample."""
import argparse
import json
import math
import statistics
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from gatedrtl.fsm import Detector, fingerprint, orbit, suite
from gatedrtl.tiers.formal_fsm import evaluate


def mutants(task):
    src = task.example()
    if isinstance(task, Detector):
        p = task.pattern
        yield "wrong_pattern", src.replace("'b" + p, "'b" + str(1-int(p[0])) + p[1:])
        yield "late", src.replace("((history << 1) | din) ==", "history ==")
        yield "missing_reset", src.replace("if (rst)", "if (1'b0)")
        if task.enabled:
            yield "ignore_valid", src.replace("else if (!valid) hit <= 0;", "")
        if p.startswith("0"):
            yield "zero_padding", src.replace(f"(filled >= {len(p)-1})", "1'b1")
        if any(p[:j] == p[-j:] for j in range(1, len(p))):
            # Restart the fill count on a match, suppressing subsequent overlapping hits.
            cond = next(line.split("hit <= ")[1] for line in src.splitlines() if "hit <= (filled" in line)
            yield "no_overlap", src.replace("hit <= " + cond, f"hit <= {cond}\n      if ({cond[:-1]}) filled <= 0;")
    else:
        yield "threshold", src.replace("count >=", "count >")
        yield "wrap", src.replace("din && count <", "din && count <=")


def jobs():
    for r in suite():
        yield r, "equivalent", r.task.example()
        if r.split in ("cal", "transfer"):
            for kind, src in mutants(r.task):
                yield r, kind, src


def check(job):
    r, kind, src = job
    return dict(key=r.key, cell=r.cell, split=r.split, kind=kind, **evaluate(r.task, src))


def summary(rows):
    expected = {(r.key, kind): "PROVEN" if kind == "equivalent" else "FAIL" for r, kind, _ in jobs()}
    assert len(rows) == len(expected) and {(r["key"], r["kind"]) for r in rows} == set(expected)
    bad = [r for r in rows if r["status"] != expected[r["key"], r["kind"]]]
    print("manifest", fingerprint(), "specs", len(suite()), "unexpected", len(bad))
    print("splits", dict(Counter(r.split for r in suite())))
    pats = {r.task.pattern for r in suite() if isinstance(r.task, Detector)}
    print("orbits", len(set(map(orbit, pats))), "lengths", sorted(Counter(map(len, pats)).items()),
          "self-overlapping", sum(any(p[:j] == p[-j:] for j in range(1, len(p))) for p in pats))
    print("reward histogram", dict(Counter(r["reward"] for r in rows)))
    for field in ("kind", "cell"):
        for key in sorted({r[field] for r in rows}):
            part = [r for r in rows if r[field] == key and (field == "kind" or r["kind"] == "equivalent")]
            times = sorted(r["runtime_s"] for r in part)
            print(key, dict(Counter(r["status"] for r in part)), "median/p95/max s",
                  *(round(x, 3) for x in (statistics.median(times), times[math.ceil(.95*len(times))-1], max(times))))
    if bad:
        raise SystemExit(f"check audit records: {bad[0]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", type=Path)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if not a.report:
        start = time.monotonic()
        a.path.parent.mkdir(exist_ok=True, parents=True)
        with a.path.open("x") as f, ProcessPoolExecutor(a.jobs) as pool:
            for i, row in enumerate(pool.map(check, jobs()), 1):
                print(json.dumps(row), file=f, flush=True)
                if i % 100 == 0:
                    print(i, round(time.monotonic()-start, 1), flush=True)
        print("elapsed s", round(time.monotonic()-start, 1))
    summary([json.loads(line) for line in a.path.read_text().splitlines()])


if __name__ == "__main__":
    main()

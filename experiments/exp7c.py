"""Paired detector skeletons with or without an explicit reminder about the current bit."""
import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

from experiments import exp7b
from experiments.exp7 import read
from experiments.exp7b_checks import probe
from experiments.exp7b_recover import ERROR, recover
from experiments.replay_exp7 import replay_one
from gatedrtl.fsm import Detector, Problem, digest, orbit, suite
from gatedrtl.rl.fsm import GROUP, MAX_TOKENS, REVISION

ARMS = ("skeleton", "timing")
QUOTAS = {8: 5, 9: 11, 10: 16, 11: 16}
REMINDER = ("On a sampling edge, the stored state still describes only earlier samples. "
            "The current din is the final bit of the candidate match. "
            "Decide hit for this edge using that incoming bit as well as the prior history. "
            "A nonblocking assignment does not change the state read on the same edge.")


def prompt(problem, arm):
    if arm not in ARMS:
        raise ValueError("unknown arm")
    msg = exp7b.prompt(problem, "skeleton")
    if arm == "timing":
        marker = "\nComplete this skeleton."
        original = msg[0]["content"]
        if original.count(marker) != 1:
            raise ValueError("missing prompt anchor")
        msg[0]["content"] = original.replace(marker, "\n" + REMINDER + marker)
    return msg


@lru_cache
def problems():
    seen = {orbit(p.task.pattern) for p in (*suite(), *exp7b.problems()) if isinstance(p.task, Detector)}
    result = []
    for n, quota in QUOTAS.items():
        words = [format(i, f"0{n}b") for i in range(2**n)]
        for word in sorted(words, key=lambda w: digest(["exp7c", w])):
            if orbit(word) in seen:
                continue
            seen.add(orbit(word))
            for enabled in (False, True):
                cell = ("valid" if enabled else "plain") + ("_short" if n <= 9 else "_long")
                result.append(Problem("timing", cell, Detector(word, enabled)))
            quota -= 1
            if quota == 0:
                break
        if quota:
            raise ValueError("not enough fresh patterns")
    return tuple(result)


@lru_cache
def fingerprint():
    return digest([[p.record(), *(prompt(p, arm) for arm in ARMS)] for p in problems()])


def schedule():
    for p in problems():
        for i in range(GROUP):
            seed = int(digest(["exp7c", p.key, i])[:8], 16) % 2**31
            for arm in (ARMS if i % 2 == 0 else ARMS[::-1]):
                yield p, dict(manifest=fingerprint(), arm=arm, key=p.key, cell=p.cell, revision=REVISION,
                              draw=i, seed=0, sample_seed=seed, temperature=1.0, cap=MAX_TOKENS)


def analyze(rows):
    return exp7b.analyze(rows, schedule=schedule, arms=ARMS)


def check_one(job):
    row, (problem, _) = job
    fresh = replay_one(job)
    if (row["status"], row["reward"]) != (fresh["status"], fresh["reward"]):
        raise ValueError(f"verdict changed for {row['key']}, {row['arm']}, draw {row['draw']}")
    if row["status"] == "ERROR":
        if ERROR not in row["detail"] or ERROR not in fresh["detail"]:
            raise ValueError("unexpected tool error")
        update = recover(problem.task, row["text"])
        if update["rtl_hash"] != row["rtl_hash"] or row["reward"] != 0:
            raise ValueError("recovery changed RTL or reward")
        row = dict(row, **update)
    return row, probe(row, problem, last_bit=True)


def diagnostics(rows, checks):
    counts = {arm: Counter() for arm in ARMS}
    for r, c in zip(rows, checks, strict=True):
        if any(r[k] != c[k] for k in ("arm", "key", "draw", "status")):
            raise ValueError("misaligned probe")
        if r["status"] in exp7b.DECIDED:
            metrics = counts[r["arm"]]
            for k in ("exact", "last_bit", "neighbors", "all_vectors", "any_high", "unknown"):
                metrics[k] += c[k]
            if r["status"] == "FAIL":
                metrics[c["witness"]] += 1
    return counts


def verify(path, dest, jobs):
    original = read(path)
    plan = list(zip(original, schedule(), strict=True))
    dest.mkdir(exist_ok=False)
    with (dest/"draws.jsonl").open("x") as f, (dest/"checks.jsonl").open("x") as g, ProcessPoolExecutor(jobs) as pool:
        for row, check in pool.map(check_one, plan):
            print(json.dumps(row), file=f, flush=True)
            print(json.dumps(check), file=g, flush=True)
    rows = read(dest/"draws.jsonl")
    result = analyze(rows)
    result["diagnostics"] = diagnostics(rows, read(dest/"checks.jsonl"))
    result["recovered"] = [i for i, r in enumerate(original) if r["status"] == "ERROR"]
    (dest/"report.json").write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["sample", "analyze", "verify"])
    ap.add_argument("path", type=Path)
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()
    if args.mode == "sample":
        exp7b.sample(args.path, args.jobs, schedule=schedule, prompt=prompt)
    elif args.mode == "verify":
        if not args.dest:
            ap.error("verify requires --dest")
        print(json.dumps(verify(args.path, args.dest, args.jobs), indent=2))
    else:
        print(json.dumps(analyze(read(args.path)), indent=2))

"""Exp 7d. Provide history storage and a saturating sample count, leaving matching to the model."""
import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

from experiments import exp7b, exp7c
from experiments.exp7 import read
from experiments.exp7c_report import PROBES, context_checks
from gatedrtl.fsm import Detector, Problem, digest, orbit, suite
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.rl.fsm import GROUP, MAX_TOKENS, REVISION

ARMS = ("skeleton", "state")
TODO = "// Update history and hit here."


def scaffold(t):
    n = len(t.pattern)
    w = n.bit_length()
    return (exp7b.shell(t)
            .replace("// Declare your state here.",
                     f"logic [{n-1}:0] history;  // Most recent samples, newest at bit 0.\n"
                     f"  logic [{w-1}:0] filled;  // Number of samples since reset, capped at {n}.")
            .replace("// Reset your state here.", "history <= '0;\n      filled <= '0;")
            .replace("// Update your state and hit here.",
                     f"if (filled < {w}'d{n}) filled <= filled + 1'b1;\n      {TODO}"))


def prompt(p, arm):
    msg = exp7b.prompt(p, "skeleton")
    if arm == "state":
        msg[0]["content"] = msg[0]["content"].replace(exp7b.shell(p.task), scaffold(p.task))
    elif arm != "skeleton":
        raise ValueError("unknown arm")
    return msg


def overlap(word):
    return any(word[:i] == word[-i:] for i in range(1, len(word)))


@lru_cache
def problems():
    used = {orbit(p.task.pattern) for p in (*suite(), *exp7b.problems(), *exp7c.problems())
            if isinstance(p.task, Detector)}
    items = []
    for n in (10, 11):
        strata = Counter()
        words = [format(i, f"0{n}b") for i in range(2**n)]
        for word in sorted(words, key=lambda w: digest(["exp7d", w])):
            group = word[0], overlap(word)
            if orbit(word) in used or strata[group] >= 6:
                continue
            used.add(orbit(word))
            strata[group] += 1
            for enabled in (False, True):
                cell = ("valid" if enabled else "plain") + f"_{n}"
                items.append(Problem("state", cell, Detector(word, enabled)))
        if sum(strata.values()) != 24:
            raise ValueError("insufficient fresh patterns")
    return tuple(items)


@lru_cache
def fingerprint():
    return digest([[p.record(), *(prompt(p, arm) for arm in ARMS)] for p in problems()])


def schedule():
    for p in problems():
        for i in range(GROUP):
            seed = int(digest(["exp7d", p.key, i])[:8], 16) % 2**31
            for arm in (ARMS if i % 2 == 0 else ARMS[::-1]):
                yield p, dict(manifest=fingerprint(), arm=arm, key=p.key, cell=p.cell, revision=REVISION,
                              draw=i, seed=0, sample_seed=seed, temperature=1.0, cap=MAX_TOKENS)


def analyze(rows):
    return exp7b.analyze(rows, schedule=schedule, arms=ARMS)


def check_one(job):
    row, c = exp7c.check_one(job)
    if c.get("neighbors"):
        problem = job[1][0]
        c["context"] = context_checks(problem.task, extract_rtl(strip_thinking(row["text"])))
    return row, c


def diagnostics(rows, checks):
    metrics = {a: Counter() for a in ARMS}
    for row, c in zip(rows, checks, strict=True):
        if any(row[k] != c[k] for k in ("arm", "key", "draw", "status")):
            raise ValueError("misaligned check")
        stats = metrics[row["arm"]]
        if c["status"] in exp7b.DECIDED:
            for key in (*PROBES, "any_high", "unknown"):
                stats[key] += c[key]
            if c["neighbors"]:
                for name, value in c["context"].items():
                    stats[name] += value
                stats["all_context"] += all(c["context"].values())
            if c["status"] == "FAIL":
                stats[c["witness"]] += 1
    return metrics


def report(rows, checks):
    result = analyze(rows)
    result["diagnostics"] = diagnostics(rows, checks)
    tasks = {p.key: p.task for p in problems()}
    for arm in ARMS:
        subset = [r for r in rows if r["arm"] == arm]
        for field, fn in [("leading_bit", lambda t: t.pattern[0]),
                          ("overlap", lambda t: "yes" if overlap(t.pattern) else "no")]:
            groups = sorted({fn(tasks[r["key"]]) for r in subset})
            result[arm][field] = {g: exp7b.summary([r for r in subset if fn(tasks[r["key"]]) == g])
                                  for g in groups}
    return result


def verify(path, dest, jobs):
    original = read(path)
    plan = list(zip(original, schedule(), strict=True))
    dest.mkdir(exist_ok=False)
    with (dest/"draws.jsonl").open("x") as f, (dest/"checks.jsonl").open("x") as g, ProcessPoolExecutor(jobs) as pool:
        for row, check in pool.map(check_one, plan):
            print(json.dumps(row), file=f, flush=True)
            print(json.dumps(check), file=g, flush=True)
    data = report(read(dest/"draws.jsonl"), read(dest/"checks.jsonl"))
    (dest/"report.json").write_text(json.dumps(data, indent=2))
    return data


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
        print(json.dumps(report(read(args.path/"draws.jsonl"), read(args.path/"checks.jsonl")), indent=2))

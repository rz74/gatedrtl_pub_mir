"""Matched every-edge and valid-gated detector requests with frozen adapters."""
import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

from experiments import exp7b, exp7e, exp7e_audit, exp7e_crosscheck, exp7f, exp7g, exp7h
from experiments import exp7i, exp7j, exp7k, exp7l, exp7m
from experiments.exp7b_checks import simulate_netlist
from experiments.exp7m import ARMS, CHECKPOINTS, GROUP, METHODS, SEEDS, read
from experiments.fsm_oracle import oracle
from gatedrtl.fsm import Detector, Problem, digest, orbit
from gatedrtl.llm.prompt import extract_rtl, strip_thinking

CONDITIONS = ("plain", "valid")
PROBES = ("continuous", "hold", "suppress", "reset_invalid", "resume")
PAIRS = (("frozen", "grpo"), ("frozen", "sft"))


@lru_cache
def patterns():
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(),
                  exp7i.problems(), exp7j.problems(), exp7k.problems(), *exp7l.tasks(), exp7m.problems()):
        used.update(orbit(p.task.pattern) for p in group)
    return tuple(Problem(split, f"plain_{n}", t) for split, n in exp7h.HELD.items()
                 for t in exp7f.fresh(n, 6, 6, used))


def variant(p, condition):
    if condition not in CONDITIONS:
        raise ValueError("bad condition")
    word = p.task.pattern
    return Problem(p.split, f"{condition}_{len(word)}", Detector(word, condition == "valid"))


@lru_cache
def problems():
    return tuple(variant(p, c) for p in patterns() for c in CONDITIONS)


def prompt_parts(p, meta):
    if p != variant(p, meta["condition"]):
        raise ValueError("prompt and scoring task differ")
    return exp7m.prompt_parts(p, dict(condition="english"))


def prompt_size(p, condition):
    return exp7m.prompt_size(p, "english") + {"plain": 0, "valid": 25}[condition]


# Rotate the two protocols together for each shared pattern and draw. Derive
# sampling seeds from the plain key, then bind the actual task before scoring.
DESIGN = exp7i.Design("exp7n", CONDITIONS, PAIRS, patterns,
                      lambda p, m: prompt_parts(variant(p, m["condition"]), m),
                      prompt_size, tuple(CHECKPOINTS.items()))


@lru_cache
def fingerprint():
    return digest([exp7i.fingerprint(DESIGN), [p.record() for p in problems()]])


def schedule():
    for base, meta in exp7i.schedule(DESIGN):
        p = variant(base, meta["condition"])
        yield p, dict(meta, key=p.key, cell=p.cell, manifest=fingerprint())


def transition_checks(task, rtl):
    """Directed synthesized-netlist checks. Only observations, never rewards."""
    word = task.pattern
    reset = [(1, 0, 1)]
    samples = [(0, int(b), 1) for b in word]
    stalls = [(0, 0, 0), (0, 1, 0)]
    vectors = {
        "continuous": reset + samples,
        "hold": [v for i in range(len(word)) for b in (0, 1)
                 for v in reset + samples[:i] + [(0, b, 0)] + samples[i:]],
        "suppress": reset + samples + stalls,
        "reset_invalid": reset + samples[:-1] + [(1, 1, 0)] + samples[-1:] + samples,
        "resume": reset + [v for s in samples + samples for v in [s, *stalls]],
    }
    tb = ["module tb; reg clk=0, rst, din, valid; wire hit; detector dut(.*); initial begin"]
    expected = {}
    for name, seq in vectors.items():
        expected[name] = "".join(map(str, oracle(task, seq)))
        for rst, bit, valid in seq:
            tb.append(f'rst={rst}; din={bit}; valid={valid}; #1 clk=1; #1 $write("%b",hit); clk=0; #1;')
    actual = simulate_netlist(task, rtl, "\n".join(tb + ["end endmodule"]))
    if len(actual) != sum(map(len, expected.values())) or set(actual) - set("01xz"):
        raise ValueError("incomplete probe")
    checks = {}
    for name, bits in expected.items():
        checks[name] = actual[:len(bits)] == bits
        actual = actual[len(bits):]
    return checks


def check_one(job):
    row, check = exp7m.check_one(job)
    p = job[1][0]
    if p.task.enabled and row["status"] in exp7b.DECIDED:
        check["transitions"] = transition_checks(p.task, extract_rtl(strip_thinking(row["text"])))
    return row, check


def report(rows, checks):
    return paired_report(rows, checks, schedule, DESIGN, ARMS, METHODS, PAIRS, fingerprint())


def paired_report(rows, checks, requests, design, arms, methods, pairs_to_test, manifest):
    cells = defaultdict(lambda: defaultdict(list))
    probes = defaultdict(Counter)
    paired = defaultdict(lambda: defaultdict(dict))
    for r, check, (p, meta) in zip(rows, checks, requests(), strict=True):
        label = exp7i.validate(r, check, p, meta, design)
        method, seed = arms[r["arm"]]
        cells[meta["condition"], p.split][method].append((r, label))
        paired[method, p.split][p.task.pattern, seed, r["draw"]][meta["condition"]] = r["reward"]
        if p.task.enabled and r["status"] in exp7b.DECIDED:
            t = check["transitions"]
            if set(t) != set(PROBES) or any(type(v) is not bool for v in t.values()):
                raise ValueError("missing transition check")
            if r["reward"] and not all(t.values()):
                raise ValueError("transition probe contradicts proof")
            counts = probes[method, p.split]
            counts.update(dict(decided=1, **t, all_directed=all(t.values())))
            if t["continuous"]:
                counts.update({"continuous_and_"+k: v for k, v in t.items() if k != "continuous"})
    by_input = {c: {} for c in CONDITIONS}
    for (c, split), group in cells.items():
        summaries = {m: exp7i.summarize(group[m]) for m in methods}
        contrasts = {f"{b}_minus_{a}": exp7i.contrast(group, summaries, a, b,
                     test=c == "valid", comparisons=len(pairs_to_test)) for a, b in pairs_to_test}
        if c == "valid":
            for m in methods:
                pairs = paired[m, split]
                if len(pairs) != 24*len(SEEDS)*GROUP:
                    raise ValueError("incomplete pairs")
                outcomes = Counter(("both" if d["valid"] else "plain_only") if d["plain"] else
                                   ("valid_only" if d["valid"] else "neither") for d in pairs.values())
                summaries[m].update(paired=outcomes, transitions=probes[m, split])
        by_input[c][split] = dict(methods=summaries, comparisons=contrasts)
    primary = {}
    for a, b in pairs_to_test:
        name = f"{b}_minus_{a}"
        decisions = {by_input["valid"][split]["comparisons"][name]["decision"] for split in exp7h.HELD}
        primary[name] = ("inconclusive" if "inconclusive" in decisions else
                         "supported" if decisions == {"supported"} else "not supported")
    reliable = {}
    for m in methods:
        stats = [by_input["valid"][s]["methods"][m] for s in exp7h.HELD]
        seeds = [v for t in stats for v in t["seeds"].values()]
        reliable[m] = ("inconclusive" if any(v["unresolved"] > .02 for v in seeds) else
                       "met" if min(t["overall"]["rate"] for t in stats) >= .5 and
                       min(v["solved"] for v in seeds) >= .5 else "missed")
    return dict(manifest=manifest, primary=primary, reliability=reliable, by_input=by_input)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["stage", "audit", "sample", "verify", "analyze", "crosscheck"])
    ap.add_argument("path", type=Path, nargs="?")
    for field in ("dest", "adapters", "starts", "fits"):
        ap.add_argument("--"+field, type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    if a.mode == "audit":
        with ProcessPoolExecutor(a.jobs) as pool:
            stats = list(pool.map(exp7e_audit.audit, [(p, p.task.example()) for p in problems()]))
        print(fingerprint(), len(stats), "proven controls,", sum(n for n, _ in stats), "edges,",
              sum(h for _, h in stats), "hits")
    elif not a.path:
        ap.error("path required")
    elif a.mode == "stage":
        exp7i.stage(a.path, a.starts, a.fits, CHECKPOINTS)
    elif a.mode == "sample":
        exp7e.sample_adapters(a.path, a.jobs, schedule(), exp7i.folders(a.adapters, CHECKPOINTS),
                             prompt_parts=prompt_parts)
    elif a.mode == "verify":
        print(exp7e.verify(a.path, a.dest, a.jobs, schedule=schedule, report=report, checker=check_one)["primary"])
    elif a.mode == "crosscheck":
        exp7e_crosscheck.audit(a.path, a.jobs, schedule=schedule, report=report)
    else:
        print(json.dumps(report(read(a.path/"draws.jsonl"), read(a.path/"checks.jsonl")), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

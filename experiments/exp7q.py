"""Supervise three invalid-edge rules and test the withheld discard/retain combination."""
import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial
from pathlib import Path

from experiments import exp7b_checks, exp7b_recover, exp7e, exp7e_crosscheck, exp7h, exp7i, exp7o, exp7p
from experiments.exp7p import GROUP, RULES, SEEDS, prompt_parts, prompt_size, read
from gatedrtl.fsm import digest
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.rl.fsm import MAX_TOKENS, REVISION

METHODS = ("frozen", "repeat", "three")
ARMS = {f"{m}_{s}": (m, s) for s in SEEDS for m in METHODS}
STARTS = {s: exp7p.CHECKPOINTS[f"paired_{s}"] for s in SEEDS}
SEEN = ("hold_clear", "hold_keep", "flush_clear")
HELD = "flush_keep"


@lru_cache
def training(method):
    rules = {"repeat": ("hold_clear",)*3, "three": SEEN}[method]
    return tuple(exp7p.variant(p, r) for p in exp7o.targets() for r in rules)


@lru_cache
def demos(method):
    lines = []
    for p in training(method):
        chat, _ = prompt_parts(p, dict(condition=p.task.rule))
        answer = dict(role="assistant", content=f"```sv\n{p.task.example()}```")
        lines.append(json.dumps(dict(messages=chat+[answer], meta=dict(task="rule_mix", key=p.key)), sort_keys=True))
    return "\n".join(lines)+"\n"


def patterns():
    return exp7p.patterns(extra=exp7p.patterns())


def problems():
    return tuple(exp7p.variant(p, r) for p in patterns() for r in RULES)


@lru_cache
def fingerprint():
    return digest(["exp7q", REVISION, STARTS, list(ARMS), GROUP, MAX_TOKENS,
                   {m: demos(m) for m in METHODS[1:]},
                   [(p.record(), prompt_parts(p, dict(condition=p.task.rule))) for p in problems()]])


PLAN = exp7o.FitPlan(STARTS, "paired", ARMS, METHODS[1:], 144, demos, fingerprint)
DESIGN = exp7i.Design("exp7q", RULES, (), problems, prompt_parts, prompt_size, tuple(STARTS.items()))
schedule = partial(exp7p.schedule, tag="exp7q", targets=patterns, adapters=ARMS, manifest=fingerprint)
validate_fit = partial(exp7o.validate_fit, plan=PLAN)


def check_one(job):
    row, check = exp7p.check_one(job)
    if row["status"] == "ERROR":
        rtl = extract_rtl(strip_thinking(row["text"]))
        # Post hoc follow-up to the Exp 7b conversion failure. Preserve ERROR and zero credit.
        if exp7b_recover.ERROR in row["detail"]:
            task = job[1][0].task
            retry = exp7b_recover.recover(task, row["text"])
            if (retry["status"] != "FAIL" or retry["rtl_hash"] != row["rtl_hash"]
                    or row["reward"] or exp7p.directed(task, rtl) is not None):
                raise ValueError("unresolved shiftx error")
            check["shiftx"] = retry
            return row, check
        code = exp7p.gate._source(rtl)
        if row["detail"] or not code or not exp7p.infinite_loop(code):
            raise ValueError("unresolved tool error")
        check["infinite_loop_hash"] = row["rtl_hash"]
    return row, check


def diagnosed(row, check):
    if check["behavior"] != "unclassified" or row["reward"]:
        return False
    if exp7b_recover.ERROR in row["detail"]:
        retry = check.get("shiftx", {})
        return (retry.get("status") == "FAIL" and retry.get("reward") == 0
                and retry.get("rtl_hash") == row["rtl_hash"]
                and all(exp7b_checks.first_mismatch(retry[k]) for k in ("cex", "bmc_cex")))
    return row["detail"] == "" and check.get("infinite_loop_hash") == row["rtl_hash"]


def summarize(part, pairs, rule):
    data = exp7i.summarize(part)
    data["behavior"] = Counter(d[rule] for d in pairs.values())
    # Count even diagnosed errors toward the decision's unresolved limit.
    for stats in [data["overall"], *data["seeds"].values()]:
        stats["unresolved"] = sum(stats["status"].get(k, 0) for k in ("TIMEOUT", "UNKNOWN", "ERROR"))/stats["n"]
    return data


def report(rows, checks):
    groups, outcomes = exp7p.group_results(rows, checks, schedule(), DESIGN, ARMS, diagnosed)
    results = {}
    for split in exp7h.HELD:
        joint = {}
        for m in METHODS:
            pairs = outcomes[m, split]
            if len(pairs) != 576 or any(set(d) != set(RULES) for d in pairs.values()):
                raise ValueError("incomplete pairing")
            success = Counter(sum(r == v for r, v in d.items()) for d in pairs.values())
            joint[m] = dict(correct_per_set=success, all_four=success[4],
                            all_seen=sum(all(d[r] == r for r in SEEN) for d in pairs.values()),
                            held_behavior={r: sum(d[r] == HELD for d in pairs.values()) for r in RULES})
        conditions = {}
        for rule in RULES:
            group = {m: groups[m, split][rule] for m in METHODS}
            stats = {m: summarize(group[m], outcomes[m, split], rule) for m in METHODS}
            gains = {m: exp7i.contrast(group, stats, m, "three", test=rule == HELD, comparisons=2)
                     for m in METHODS[:-1]}
            conditions[rule] = dict(methods=stats, three_minus=gains)
        unresolved = any(v["unresolved"] > .02 for r in RULES
                         for m in (METHODS if r == HELD else ("three", "frozen"))
                         for v in conditions[r]["methods"][m]["seeds"].values())
        retained = {}
        for r in SEEN[:2]:
            delta = conditions[r]["three_minus"]["frozen"]
            retained[r] = (conditions[r]["methods"]["three"]["overall"]["rate"] >= .8
                           and delta["proof_delta"] >= -.05 and min(delta["by_seed"].values()) >= -.10)
        coverage = {}
        for r in ("flush_clear", HELD):
            stats = conditions[r]["methods"]["three"]
            coverage[r] = stats["overall"]["rate"] >= .5 and min(v["solved"] for v in stats["seeds"].values()) >= .5
        passed = (all(v["decision"] == "supported" for v in conditions[HELD]["three_minus"].values())
                  and all(retained.values()) and all(coverage.values()) and joint["three"]["all_four"] >= 288)
        results[split] = dict(conditions=conditions, joint=joint, retained=retained, coverage=coverage,
                              decision="inconclusive" if unresolved else "met" if passed else "missed")
    decisions = {a["decision"] for a in results.values()}
    primary = "inconclusive" if "inconclusive" in decisions else "met" if decisions == {"met"} else "missed"
    return dict(manifest=fingerprint(), primary=primary, splits=results)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["audit", "train", "sample", "verify", "crosscheck", "analyze"])
    ap.add_argument("path", type=Path, nargs="?")
    ap.add_argument("--source", type=Path)
    ap.add_argument("--arm", choices=[a for a, (m, _) in ARMS.items() if m != "frozen"])
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    if a.mode == "audit":
        with ProcessPoolExecutor(a.jobs) as pool:
            stats = list(pool.map(exp7p.audit_one, (*training("three"), *problems())))
        print(fingerprint(), len(stats), "proven controls,", sum(x for x, _ in stats), "edges,",
              sum(y for _, y in stats), "hits")
    elif not a.path:
        ap.error("path required")
    elif a.mode == "train":
        if not a.arm or not a.source:
            ap.error("missing fit or source")
        exp7o.train(a.path, a.source, a.arm, plan=PLAN)
    elif a.mode == "sample":
        paths = exp7o.folders(a.path.parent, a.source, plan=PLAN)
        exp7e.sample_adapters(a.path, a.jobs, schedule(), paths, prompt_parts=prompt_parts)
    elif a.mode == "verify":
        print(exp7e.verify(a.path, a.dest, a.jobs, schedule=schedule, report=report, checker=check_one)["primary"])
    elif a.mode == "crosscheck":
        exp7e_crosscheck.audit(a.path, a.jobs, schedule=schedule, report=report, checker=exp7p.crosscheck)
    else:
        data = report(read(a.path/"verified/draws.jsonl"), read(a.path/"verified/checks.jsonl"))
        data["training"] = {arm: validate_fit(a.path/arm, m, s) for arm, (m, s) in ARMS.items() if m != "frozen"}
        print(json.dumps(data, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

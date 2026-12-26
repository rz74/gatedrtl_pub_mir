"""Rotate the omitted stall rule against a matched all-four supervised control."""
import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial
from itertools import islice
from pathlib import Path

from experiments import exp7b, exp7d, exp7e, exp7e_crosscheck, exp7h, exp7i, exp7o, exp7p, exp7q, exp7r, exp7s
from experiments.exp7o import GROUP, SEEDS, STARTS, read
from experiments.exp7s import RULES, STYLES, check_one, prompt_parts, prompt_size
from gatedrtl.fsm import digest
from gatedrtl.rl.fsm import MAX_TOKENS, REVISION

METHODS = (*RULES, "all")
ARMS = {f"{m}_{s}": (m, s) for s in SEEDS for m in METHODS}


@lru_cache
def slots():
    """One style per word. Balance the extra example across lengths within each style."""
    out = []
    for j, n in enumerate(exp7h.TRAIN):
        counts = Counter()
        for bit in "01":
            for overlap in (False, True):
                pool = [p for p in exp7o.targets() if len(p.task.pattern) == n and p.task.pattern[0] == bit
                        and exp7d.overlap(p.task.pattern) == overlap]
                if len(pool) != (6 if overlap else 2):
                    raise ValueError("training stratum changed")
                for i, word in enumerate(sorted(pool, key=lambda p: digest(["exp7t", p.key]))):
                    style = exp7r.STYLES[(i + 2*int(bit) + 2*int(overlap)) % 4]
                    out.append((word, style, (counts[style]+j) % 3))
                    counts[style] += 1
    return tuple(out)


@lru_cache
def training(method):
    if method not in METHODS:
        raise ValueError("unknown curriculum")
    taught = [r for r in RULES if r != method]
    return tuple((exp7p.variant(word, taught[extra] if r == method else r), style)
                 for word, style, extra in slots() for r in RULES)


@lru_cache
def demos(method):
    rows = []
    for p, style in training(method):
        chat, _ = prompt_parts(p, dict(condition=style))
        answer = dict(role="assistant", content=f"```sv\n{p.task.example()}```")
        rows.append(json.dumps(dict(messages=chat+[answer], meta=dict(task="rule_mix", key=p.key)), sort_keys=True))
    return "\n".join(rows)+"\n"


@lru_cache
def patterns():
    return exp7p.patterns(extra=exp7p.patterns()+exp7q.patterns()+exp7r.patterns()+exp7s.tasks()[1][::4])


def problems():
    return tuple(exp7p.variant(p, r) for p in patterns() for r in RULES)


@lru_cache
def fingerprint():
    return digest(["exp7t", REVISION, STARTS, list(ARMS), GROUP, MAX_TOKENS,
                   {m: demos(m) for m in METHODS},
                   [(p.record(), style, prompt_parts(p, dict(condition=style))) for p in problems() for style in STYLES]])


PLAN = exp7o.FitPlan(STARTS, "sft", ARMS, METHODS, 192, demos, fingerprint)
DESIGN = exp7i.Design("exp7t", STYLES, (), problems, prompt_parts, prompt_size, tuple(STARTS.items()))
validate_fit = partial(exp7o.validate_fit, plan=PLAN)


def schedule():
    plan = exp7p.schedule(tag="exp7t", targets=patterns, adapters=ARMS, manifest=fingerprint)
    for i, head in enumerate(plan):
        block = [head, *islice(plan, 15)]
        meta = head[1]
        parity = (i//(4*len(ARMS)) + meta["adapter_id"] + RULES.index(meta["condition"])) % 2
        for style in STYLES[::-1] if parity else STYLES:
            for p, m in block:
                yield p, dict(m, rule=p.task.rule, condition=style)


def errors(counts, rule):
    """Label which requested action is correct using independently proven behaviors."""
    state, hit = rule.split("_")
    result = Counter()
    for actual, n in counts.items():
        if actual == "unclassified":
            result[actual] += n
        else:
            a, b = actual.split("_")
            label = ("both" if b == hit else "history_only") if a == state else ("hit_only" if b == hit else "neither")
            result[label] += n
    return result


def summarize(part):
    groups, outcomes = exp7p.group_results(*part, DESIGN, ARMS, exp7q.diagnosed)
    result = {}
    for split in exp7h.HELD:
        pairs = {m: outcomes[m, split] for m in METHODS}
        arms = {}
        for m, g in pairs.items():
            if len(g) != 576 or any(set(d) != set(RULES) for d in g.values()):
                raise ValueError("incomplete rule sets")
            stats = {r: exp7q.summarize(groups[m, split][r], g, r) for r in RULES}
            arms[m] = dict(conditions=stats, four=sum(all(d[r] == r for r in RULES) for d in g.values()))
            if m != "all":
                arms[m].update(seen=sum(all(d[r] == r for r in RULES if r != m) for d in g.values()),
                               actions=errors(stats[m]["behavior"], m))
        comparisons = {}
        for r in RULES:
            uncertain = any(x["unresolved"] > .02 for m in (r, "all")
                            for x in arms[m]["conditions"][r]["seeds"].values())
            test = exp7s.compare(pairs, r, "all", lambda d: d[r] == r, False, uncertain)
            delta = Counter()
            for k, d in pairs[r].items():
                delta[k[0]] += int(pairs["all"][k][r] == r) - int(d[r] == r)
            p = exp7b.sign_flip(list(delta.values()))
            passed = test["change"] >= .05 and min(test["by_seed"].values()) >= 0 and p < .05/8
            comparisons[r] = dict(test, p_one_sided=p, decision="inconclusive" if uncertain else
                                  "supported" if passed else "not supported")
        result[split] = dict(methods=arms, all_minus_omit=comparisons)
    return result


def report(rows, checks):
    parts = {c: ([], [], []) for c in STYLES}
    for row, check, request in zip(rows, checks, schedule(), strict=True):
        for dst, value in zip(parts[request[1]["condition"]], (row, check, request), strict=True):
            dst.append(value)
    results = {c: summarize(part) for c, part in parts.items()}
    primary = {c: {} for c in STYLES}
    for c, splits in results.items():
        for r in RULES:
            decisions = {z["all_minus_omit"][r]["decision"] for z in splits.values()}
            primary[c][r] = ("inconclusive" if "inconclusive" in decisions else
                             "supported" if decisions == {"supported"} else "not supported")
    return dict(primary=primary, manifest=fingerprint(), results=results)


def analyze(root):
    fits = {arm: validate_fit(root/arm, m, seed) for arm, (m, seed) in ARMS.items()}
    data = report(read(root/"verified/draws.jsonl"), read(root/"verified/checks.jsonl"))
    return dict(data, training=fits)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["audit", "train", "sample", "verify", "analyze", "crosscheck"])
    ap.add_argument("path", type=Path, nargs="?")
    ap.add_argument("--source", type=Path)
    ap.add_argument("--arm", choices=list(ARMS))
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    if a.mode == "audit":
        with ProcessPoolExecutor(a.jobs) as pool:
            stats = list(pool.map(exp7p.audit_one, [p for p, _ in training("all")]+list(problems())))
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
        print(json.dumps(analyze(a.path), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

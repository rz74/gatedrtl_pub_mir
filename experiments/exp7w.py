"""Matched supervised comparison of middle-only and balanced clause placement."""
import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial
from pathlib import Path

from experiments import exp7b, exp7d, exp7e, exp7e_crosscheck, exp7h, exp7o, exp7p, exp7q, exp7r, exp7s, exp7t, exp7v
from experiments.exp7t import REVISION, MAX_TOKENS, RULES, SEEDS, STARTS, read
from experiments.exp7v import DRAWS, GROUPS, ORDERS, check_one, classify, prompt_parts, prompt_size
from gatedrtl.fsm import digest

CURRICULA = ("middle", "balanced")
METHODS = tuple(f"{c}_{m}" for m in exp7t.METHODS for c in CURRICULA)
ARMS = {f"{method}_{s}": (method, s) for s in SEEDS for method in METHODS}


@lru_cache
def assignments():
    """Assign each word an order, stratifying by length, leading bit, overlap and repeated rule."""
    orders = {}
    for j, n in enumerate(exp7h.TRAIN):
        for bit in (0, 1):
            for overlap in (False, True):
                pool = [(p, extra) for p, _, extra in exp7t.slots() if len(p.task.pattern) == n
                        and int(p.task.pattern[0]) == bit and exp7d.overlap(p.task.pattern) == overlap]
                if len(pool) != (6 if overlap else 2):
                    raise ValueError("training stratum changed")
                # Within each stratum use one word in each action direction per placement.
                for extra in sorted({k for _, k in pool}):
                    words = sorted((p for p, k in pool if k == extra), key=lambda p: digest(["exp7w", p.key]))
                    if overlap:
                        positions = [i for i in range(3) if (i == bit+1) == (len(words) == 2)]
                    else:
                        positions = [(j+bit) % 3]
                    choices = [ORDERS[2*i+d] for i in positions for d in (0, 1)]
                    for word, order in zip(words, choices, strict=True):
                        orders[word.task.pattern] = order
    return orders


@lru_cache
def training(method):
    if method not in METHODS:
        raise ValueError("unknown training arm")
    curriculum, omission = method.split("_", 1)
    out = []
    for p, _ in exp7t.training(omission):
        order = assignments()[p.task.pattern]
        if curriculum == "middle":
            order = "HIT" if order.index("H") < order.index("T") else "TIH"
        out.append((p, order))
    return tuple(out)


@lru_cache
def demos(method):
    rows = []
    for p, order in training(method):
        chat, _ = prompt_parts(p, dict(condition=order))
        answer = dict(role="assistant", content=f"```sv\n{p.task.example()}```")
        rows.append(json.dumps(dict(messages=chat+[answer], meta=dict(task="rule_mix", key=p.key)), sort_keys=True))
    return "\n".join(rows)+"\n"


@lru_cache
def patterns():
    # Exp 7u and 7v reused the Exp 7t words.
    prior = exp7p.patterns()+exp7q.patterns()+exp7r.patterns()+exp7s.tasks()[1][::4]+exp7t.patterns()
    return exp7p.patterns(extra=prior)


def problems():
    return tuple(exp7p.variant(p, r) for p in patterns() for r in RULES)


@lru_cache
def fingerprint():
    return digest(["exp7w", REVISION, STARTS, list(ARMS), DRAWS, MAX_TOKENS, ORDERS,
                   {m: demos(m) for m in METHODS},
                   [(p.record(), [prompt_parts(p, dict(condition=o)) for o in ORDERS]) for p in problems()]])


PLAN = exp7o.FitPlan(STARTS, "sft", ARMS, METHODS, 192, demos, fingerprint)
validate_fit = partial(exp7o.validate_fit, plan=PLAN)


def schedule():
    arms, bases = list(ARMS), list(exp7t.ARMS)
    for j in range(0, len(patterns()), 4):
        block = j//4
        for i in range(len(bases)):
            pair = (i+block) % len(bases)
            base = bases[pair]
            method, seed = exp7t.ARMS[base]
            offset = (block+pair) % len(RULES)
            for rule in RULES[offset:]+RULES[:offset]:
                if method not in (rule, "all"):
                    continue
                first = (block+pair+RULES.index(rule)) % len(ORDERS)
                for curriculum in CURRICULA[::-1] if first % 2 else CURRICULA:
                    arm = f"{curriculum}_{base}"
                    for order in ORDERS[first:]+ORDERS[:first]:
                        for target in patterns()[j:j+4]:
                            p = exp7p.variant(target, rule)
                            for draw in range(DRAWS):
                                yield p, dict(manifest=fingerprint(), key=p.key, split=p.split, cell=p.cell, arm=arm,
                                              adapter_id=arms.index(arm)+1, revision=REVISION, rule=rule, condition=order,
                                              seed=seed, draw=draw, temperature=1., cap=MAX_TOKENS,
                                              sample_seed=int(digest(["exp7w", target.key, draw])[:8], 16) % 2**31)


def compare(middle, balanced, uncertain):
    if middle.keys() != balanced.keys() or len(middle) != 1152:
        raise ValueError("incomplete paired evaluation")
    result = {}
    for name, event in (("all_six", lambda d: all(v == "correct" for v in d.values())),
                        ("original", lambda d: d["HIT"] == "correct")):
        words, seeds = Counter(), Counter()
        for k, before in middle.items():
            after = balanced[k]
            if set(before) != set(ORDERS) or set(after) != set(ORDERS):
                raise ValueError("missing order")
            diff = int(event(after))-int(event(before))
            words[k[0]] += diff
            seeds[k[1]] += diff
        if len(words) != 24 or set(seeds) != set(SEEDS):
            raise ValueError("incorrect evaluation strata")
        gain = sum(words.values())/1152
        by_seed = {s: v/384 for s, v in seeds.items()}
        stats = dict(change=gain, by_seed=by_seed, improved=sum(v > 0 for v in words.values()),
                     worsened=sum(v < 0 for v in words.values()))
        if name == "all_six":
            p = exp7b.sign_flip(list(words.values()))
            met = gain >= .05 and min(seeds.values()) >= 0 and p < .025
            stats["p_one_sided"] = p
        else:
            met = gain >= -.05 and min(by_seed.values()) >= -.10
        result[name] = dict(stats, decision="inconclusive" if uncertain else "met" if met else "missed")
    return result


def report(rows, checks):
    parts = {(c, o): ([], [], []) for c in CURRICULA for o in ORDERS}
    for row, check, request in zip(rows, checks, schedule(), strict=True):
        meta = request[1]
        curriculum = meta["arm"].split("_", 1)[0]
        for dest, value in zip(parts[curriculum, meta["condition"]], (row, check, request), strict=True):
            dest.append(value)
    cells, pairs = defaultdict(dict), defaultdict(lambda: defaultdict(dict))
    uncertainty = Counter()
    for (curriculum, order), part in parts.items():
        groups, outcomes = exp7p.group_results(*part, exp7v.DESIGN, ARMS, exp7q.diagnosed)
        for split in exp7h.HELD:
            for group in GROUPS:
                stats = {}
                for r in RULES:
                    method = curriculum+"_"+("all" if group == "control" else r)
                    records = outcomes[method, split]
                    if len(records) != 288 or len(groups[method, split][r]) != 288:
                        raise ValueError("incomplete cell")
                    s = exp7q.summarize(groups[method, split][r], records, r)
                    for (word, seed, draw), d in records.items():
                        pairs[split, group, curriculum][word, seed, r, draw][order] = classify(r, d[r])
                    stats[r] = s
                    uncertainty[split, group] += any(z["unresolved"] > .02 for z in s["seeds"].values())
                cells[split, group, curriculum][order] = stats
    results, primary = {}, {}
    for group in GROUPS:
        results[group] = {}
        for split in exp7h.HELD:
            tests = compare(*(pairs[split, group, c] for c in CURRICULA), uncertainty[split, group])
            arms = {}
            for curriculum in CURRICULA:
                g = pairs[split, group, curriculum]
                by_rule = {r: Counter(sum(x == "correct" for x in d.values()) for k, d in g.items() if k[2] == r)
                           for r in RULES}
                arms[curriculum] = dict(orders=cells[split, group, curriculum], correct_orders=by_rule)
            results[group][split] = dict(arms=arms, tests=tests)
        primary[group] = {}
        for name in ("all_six", "original"):
            flags = {z["tests"][name]["decision"] for z in results[group].values()}
            primary[group][name] = "inconclusive" if "inconclusive" in flags else "met" if flags == {"met"} else "missed"
    return dict(manifest=fingerprint(), primary=primary, results=results)


def analyze(root):
    fits = {arm: validate_fit(root/arm, m, seed) for arm, (m, seed) in ARMS.items()}
    return dict(report(read(root/"verified/draws.jsonl"), read(root/"verified/checks.jsonl")), training=fits)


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
            stats = list(pool.map(exp7p.audit_one, [p for p, _ in training("balanced_all")]+list(problems())))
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
        exp7e_crosscheck.audit(a.path, a.jobs, schedule=schedule, report=report, checker=exp7v.crosscheck)
    else:
        print(json.dumps(analyze(a.path), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

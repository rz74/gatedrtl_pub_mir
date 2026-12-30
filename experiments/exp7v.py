"""Rotate all three invalid-edge clauses on the frozen Exp 7t detector fits."""
import argparse
import json
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from experiments import exp7b, exp7e, exp7e_crosscheck, exp7h, exp7i, exp7p, exp7q, exp7r, exp7t, exp7t_audit
from experiments.exp7u import ARMS, CHECKPOINTS, RULES, SEEDS, check_one, classify, folders, read
from gatedrtl.fsm import digest

# H = history, T = hit, I = ignore din. Pairs preserve the position of I.
ORDERS = ("IHT", "ITH", "HIT", "TIH", "HTI", "THI")
DRAWS = 4
GROUPS = ("omitted", "control")


def sentence(rule, order):
    if rule not in RULES or order not in ORDERS:
        raise ValueError("unknown rule or clause order")
    clauses = dict(H="hold history" if rule.startswith("hold") else "discard all history",
                   T="set hit=0" if rule.endswith("clear") else "keep hit unchanged", I="ignore din")
    a, b, c = (clauses[k] for k in order)
    return f"On non-reset edges with valid=0, {a}, {b} and {c}."


def prompt_parts(p, meta):
    chat, prefix = exp7r.prompt_parts(p, dict(condition="original"))
    old = exp7r.sentence(p.task.rule, "original")
    chat[0]["content"] = chat[0]["content"].replace(old, sentence(p.task.rule, meta["condition"]))
    return chat, prefix


def prompt_size(p, order):
    if order not in ORDERS:
        raise ValueError("unknown order")
    return exp7p.prompt_size(p, p.task.rule)


@lru_cache
def fingerprint():
    return digest(["exp7v", exp7t.fingerprint(), CHECKPOINTS, list(ARMS), DRAWS, ORDERS,
                   [(p.key, o, prompt_parts(p, dict(condition=o))) for p in exp7t.problems() for o in ORDERS]])


DESIGN = exp7i.Design("exp7v", ORDERS, (), exp7t.problems, prompt_parts, prompt_size, tuple(CHECKPOINTS.items()))


def schedule():
    """Six four-word blocks per length. Each order occurs once in each slot per fit and rule."""
    arms = list(ARMS)
    for j in range(0, len(exp7t.patterns()), 4):
        block = j//4
        start = block % len(arms)
        for arm in arms[start:]+arms[:start]:
            method, seed = ARMS[arm]
            adapter_id = arms.index(arm)+1
            offset = (block+adapter_id) % len(RULES)
            for rule in RULES[offset:]+RULES[:offset]:
                if method not in (rule, "all"):
                    continue
                first = (block+adapter_id+RULES.index(rule)) % len(ORDERS)
                for order in ORDERS[first:]+ORDERS[:first]:
                    for base in exp7t.patterns()[j:j+4]:
                        p = exp7p.variant(base, rule)
                        for draw in range(DRAWS):
                            yield p, dict(manifest=fingerprint(), key=p.key, split=p.split, cell=p.cell, arm=arm,
                                          adapter_id=adapter_id, revision=exp7t.REVISION, rule=rule, condition=order,
                                          seed=seed, draw=draw, temperature=1., cap=exp7t.MAX_TOKENS,
                                          sample_seed=int(digest(["exp7t", base.key, draw])[:8], 16) % 2**31)


def contrasts(labels):
    """Positive differences favor hit-only over history-only when hit comes earlier."""
    score = {k: int(v == "hit_only")-int(v == "history_only") for k, v in labels.items()}
    first, middle, last = (score[b]-score[a] for a, b in zip(ORDERS[::2], ORDERS[1::2], strict=True))
    return dict(order=first+middle+last, move_first=middle-first, move_last=middle-last)


def summarize(pairs, uncertain):
    if len(pairs) != 1152 or any(set(x) != set(ORDERS) for x in pairs.values()):
        raise ValueError("missing matched orders")
    words, seeds = defaultdict(Counter), defaultdict(Counter)
    for (word, seed, rule, draw), labels in pairs.items():
        for k, v in contrasts(labels).items():
            words[k][word] += v
            seeds[k][seed] += v
    tests = {}
    for k, deltas in words.items():
        if len(deltas) != 24 or set(seeds[k]) != set(SEEDS):
            raise ValueError("missing words or seeds")
        divisor = 3 if k == "order" else 1
        effect = sum(deltas.values())/(divisor*len(pairs))
        sign = 1 if effect >= 0 else -1
        p = min(1., 2*exp7b.sign_flip([sign*x for x in deltas.values()]))
        supported = abs(effect) >= .05 and min(x*sign for x in seeds[k].values()) >= 0 and p < .05/3
        outcome = "positive" if sign == 1 else "negative"
        tests[k] = dict(change=effect, by_seed={s: v/(divisor*384) for s, v in seeds[k].items()},
                        p_two_sided=p, decision="inconclusive" if uncertain else outcome if supported else "not supported")
    return tests


def report(rows, checks):
    parts = {o: ([], [], []) for o in ORDERS}
    for row, check, request in zip(rows, checks, schedule(), strict=True):
        for dest, value in zip(parts[request[1]["condition"]], (row, check, request), strict=True):
            dest.append(value)
    cells, pairs = defaultdict(dict), defaultdict(lambda: defaultdict(dict))
    uncertain = Counter()
    for order, part in parts.items():
        groups, outcomes = exp7p.group_results(*part, DESIGN, ARMS, exp7q.diagnosed)
        for split in exp7h.HELD:
            for group in GROUPS:
                stats = {}
                for r in RULES:
                    method = "all" if group == "control" else r
                    records = outcomes[method, split]
                    if len(records) != 288 or len(groups[method, split][r]) != 288:
                        raise ValueError("incomplete rule or fit")
                    s = exp7q.summarize(groups[method, split][r], records, r)
                    labels = Counter()
                    for (word, seed, draw), d in records.items():
                        label = classify(r, d[r])
                        labels[label] += 1
                        pairs[split, group][word, seed, r, draw][order] = label
                    stats[r] = dict(s, actions=labels)
                    if group == "omitted":
                        uncertain[split] += any(z["unresolved"] > .02 for z in s["seeds"].values())
                cells[split, group][order] = stats
    results = {}
    for split in exp7h.HELD:
        arms = {}
        for g in GROUPS:
            matched = pairs[split, g]
            if len(matched) != 1152 or any(len(v) != 6 for v in matched.values()):
                raise ValueError("incomplete rotation")
            arms[g] = dict(orders=cells[split, g], correct_orders=Counter(
                sum(v == "correct" for v in x.values()) for x in matched.values()))
        results[split] = dict(groups=arms, tests=summarize(pairs[split, "omitted"], uncertain[split]))
    primary = {}
    for name in ("order", "move_first", "move_last"):
        flags = {z["tests"][name]["decision"] for z in results.values()}
        primary[name] = "inconclusive" if "inconclusive" in flags else flags.pop() if len(flags) == 1 else "not supported"
    return dict(manifest=fingerprint(), primary=primary, results=results)


def crosscheck(job):
    try:
        return exp7p.crosscheck(job)
    except ValueError as e:
        if str(e) != "simulation failed with iverilog":
            raise
    # Require both compiler diagnostics before trying the same source and oracle in Verilator.
    counts = exp7e_crosscheck.check(job, expected_stream=exp7p.expected_stream, simulate=exp7t_audit.simulate_late)
    print("Late declaration matched in Verilator", exp7p.Candidate.from_text(job[1]).rtl_hash, counts, flush=True)
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["sample", "verify", "analyze", "crosscheck"])
    ap.add_argument("path", type=Path)
    ap.add_argument("--adapters", type=Path)
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    if a.mode == "sample":
        exp7e.sample_adapters(a.path, a.jobs, schedule(), folders(a.adapters), prompt_parts=prompt_parts)
    elif a.mode == "verify":
        print(exp7e.verify(a.path, a.dest, a.jobs, schedule=schedule, report=report, checker=check_one)["primary"])
    elif a.mode == "crosscheck":
        exp7e_crosscheck.audit(a.path, a.jobs, schedule=schedule, report=report, checker=crosscheck)
    else:
        print(json.dumps(report(read(a.path/"draws.jsonl"), read(a.path/"checks.jsonl")), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()

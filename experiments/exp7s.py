"""Can proof-only continuation on three rules restore composition under changed instructions?"""
import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import lru_cache, partial
from itertools import islice
from pathlib import Path

from experiments import exp7b, exp7d, exp7e, exp7e_crosscheck, exp7g, exp7h, exp7i, exp7o, exp7p, exp7q, exp7r
from experiments.exp7g import ARMS, GROUP, METHODS, SEEDS, read
from experiments.exp7r import HELD, RULES, check_one, prompt_parts, prompt_size
from gatedrtl.fsm import Problem, digest

STYLES = ("original", "both")
PAIRS = (("frozen", "grpo"), ("frozen", "sft"), ("sft", "grpo"))
STARTS = {s: exp7r.CHECKPOINTS[f"three_{s}"] for s in SEEDS}


@dataclass(frozen=True)
class Instruction(exp7p.StallDetector):
    style: str = "original"

    def behavior(self):
        return super().behavior().replace(exp7r.sentence(self.rule, "original"), exp7r.sentence(self.rule, self.style))


@lru_cache
def tasks():
    train = []
    for n in (11, 13):
        for bit in "01":
            for overlap in (False, True):
                words = [p.task.pattern for p in exp7o.targets() if len(p.task.pattern) == n
                         and p.task.pattern[0] == bit and exp7d.overlap(p.task.pattern) == overlap]
                if len(words) != (6 if overlap else 2):
                    raise ValueError("training stratum changed")
                for i, word in enumerate(sorted(words, key=lambda w: digest(["exp7s", w]))):
                    style = exp7r.STYLES[(i + 2*int(bit) + int(overlap)*2) % 4]
                    for rule in exp7q.SEEN:
                        t = Instruction(word, rule=rule, style=style)
                        train.append(Problem("train", "stall_mix", t))
    test = exp7p.patterns(extra=exp7p.patterns()+exp7q.patterns()+exp7r.patterns())
    return tuple(train), tuple(exp7p.variant(p, r) for p in test for r in RULES)


FIT = exp7g.Design("exp7s", tasks, "stall_mix",
                   "dffc147ebd56cbd71e5c452cde73be4797abc647b9cf1dddc969122fb1830126", tuple(STARTS.items()), "three_{seed}/adapter")
DESIGN = exp7i.Design("exp7s", STYLES, PAIRS, lambda: tasks()[1], prompt_parts, prompt_size, tuple(STARTS.items()))
fit_manifest = partial(exp7g.fingerprint, FIT)
training_check = partial(exp7g.training_check, design=FIT)


@lru_cache
def fingerprint():
    return digest([FIT.tag, fit_manifest(), FIT.demo_sha, STYLES,
                   [prompt_parts(p, dict(condition=c)) for p in tasks()[1] for c in STYLES]])


def schedule():
    def words():
        return tasks()[1][::4]

    plan = exp7p.schedule(tag="exp7s", targets=words, adapters=ARMS, manifest=fingerprint)
    for i, first in enumerate(plan):
        block = [first, *islice(plan, 15)]
        meta = first[1]
        parity = (i//(4*len(ARMS)) + meta["adapter_id"] + RULES.index(meta["condition"])) % 2
        order = STYLES[::-1] if parity else STYLES
        for c in order:
            for p, meta in block:
                yield p, dict(meta, rule=p.task.rule, condition=c)


def validate_fit(folder, method, seed):
    stats = training_check(folder, method, seed)
    log = json.loads((folder/"fit.json").read_text())
    hashes = exp7o.hashes(folder/"adapter")
    if (log["manifest"] != fit_manifest() or log["initial"] != STARTS[seed][0]
            or (log["final"], log["config"]) != hashes
            or any(log[k] != v for k, v in json.loads(json.dumps(stats)).items())
            or (log["changed"] <= 0 and (method == "sft" or stats["mixed"] > 0))):
        raise ValueError("fit provenance mismatch")
    return dict(stats, changed=log["changed"])


def folders(root, source):
    out = {}
    for arm, (method, seed) in ARMS.items():
        if method == "frozen":
            out[arm] = exp7g.start(source, seed, FIT).parent
        else:
            validate_fit(root/arm, method, seed)
            out[arm] = root/arm
    return out


def compare(pairs, a, b, event, testing, uncertain):
    delta, seeds = Counter(), Counter()
    for k, original in pairs[a].items():
        diff = int(event(pairs[b][k])) - int(event(original))
        delta[k[0]] += diff
        seeds[k[1]] += diff
    gain = sum(delta.values())/576
    result = dict(change=gain, by_seed={s: v/192 for s, v in seeds.items()},
                  improved=sum(v > 0 for v in delta.values()), worsened=sum(v < 0 for v in delta.values()))
    if testing:
        tail = exp7b.sign_flip(list(delta.values()))
        passed = gain >= .05 and min(seeds.values()) >= 0 and tail < .05/6
        result.update(p_one_sided=tail, decision="inconclusive" if uncertain else
                      "supported" if passed else "not supported")
    return result


def report(rows, checks):
    parts = {c: ([], [], []) for c in STYLES}
    for row, check, request in zip(rows, checks, schedule(), strict=True):
        for dst, value in zip(parts[request[1]["condition"]], (row, check, request), strict=True):
            dst.append(value)
    events = {"held": lambda d: d[HELD] == HELD, "seen": lambda d: all(d[r] == r for r in exp7q.SEEN),
              "four": lambda d: all(d[r] == r for r in RULES)}
    results = {}
    for style, part in parts.items():
        groups, outcomes = exp7p.group_results(*part, DESIGN, ARMS, exp7q.diagnosed)
        results[style] = {}
        for split in exp7h.HELD:
            pairs = {m: outcomes[m, split] for m in METHODS}
            arms = {}
            for m, g in pairs.items():
                if len(g) != 576 or any(set(d) != set(RULES) for d in g.values()):
                    raise ValueError("incomplete rule sets")
                stats = {r: exp7q.summarize(groups[m, split][r], g, r) for r in RULES}
                arms[m] = dict(conditions=stats, **{k: sum(f(d) for d in g.values()) for k, f in events.items()})
            comparisons = {}
            for a, b in PAIRS:
                uncertain = any(seed["unresolved"] > .02 for m in (a, b) for r in RULES
                                for seed in arms[m]["conditions"][r]["seeds"].values())
                comparisons[f"{b}_minus_{a}"] = {k: compare(pairs, a, b, f, style == "both" and k != "four", uncertain)
                                                  for k, f in events.items()}
            results[style][split] = dict(methods=arms, comparisons=comparisons)
    primary = {}
    for a, b in PAIRS:
        key = f"{b}_minus_{a}"
        primary[key] = {}
        for metric in ("held", "seen"):
            decisions = {z["comparisons"][key][metric]["decision"] for z in results["both"].values()}
            primary[key][metric] = ("inconclusive" if "inconclusive" in decisions else
                                    "supported" if decisions == {"supported"} else "not supported")
    return dict(primary=primary, manifest=fingerprint(), results=results)


def analyze(root):
    data = report(read(root/"verified/draws.jsonl"), read(root/"verified/checks.jsonl"))
    fits = {}
    for arm, (m, seed) in ARMS.items():
        if m == "frozen":
            continue
        stats = validate_fit(root/arm, m, seed)
        if m == "grpo":
            scores = read(root/arm/"scores.jsonl")
            prompts = (p for p in exp7g.ordered(seed, FIT) for _ in range(GROUP))
            counts = Counter()
            for p, row in zip(prompts, scores, strict=True):
                counts[p.task.style] += row["reward"]
            stats.update(proofs_by_style=counts)
        fits[arm] = stats
    return dict(data, training=fits)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["audit", "train", "sample", "replay", "verify", "analyze", "crosscheck"])
    ap.add_argument("path", type=Path, nargs="?")
    ap.add_argument("--source", type=Path)
    ap.add_argument("--arm", choices=[a for a, (m, _) in ARMS.items() if m != "frozen"])
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    if a.mode == "audit":
        with ProcessPoolExecutor(a.jobs) as pool:
            stats = list(pool.map(exp7p.audit_one, (*tasks()[0], *tasks()[1])))
        print(fingerprint(), len(stats), "proven controls,", sum(x for x, _ in stats), "edges,",
              sum(y for _, y in stats), "hits")
    elif not a.path:
        ap.error("path required")
    elif a.mode == "train":
        if not a.arm or not a.source:
            ap.error("missing fit or source")
        exp7g.train(a.path, a.source, a.arm, a.jobs, FIT)
    elif a.mode == "sample":
        exp7e.sample_adapters(a.path, a.jobs, schedule(), folders(a.path.parent, a.source), prompt_parts=prompt_parts)
    elif a.mode == "replay":
        print(json.dumps(exp7g.replay_training(a.path, a.jobs, FIT), indent=2))
    elif a.mode == "verify":
        print(exp7e.verify(a.path, a.dest, a.jobs, schedule=schedule, report=report, checker=check_one)["primary"])
    elif a.mode == "crosscheck":
        exp7e_crosscheck.audit(a.path, a.jobs, schedule=schedule, report=report, checker=exp7p.crosscheck)
    else:
        print(json.dumps(analyze(a.path), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

"""Replicate supervised detector training and test transfer to a skipped length."""
import argparse
import hashlib
import json
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial
from pathlib import Path

from experiments import exp7b, exp7c, exp7d, exp7e, exp7e_audit, exp7e_crosscheck
from experiments.exp7 import read
from gatedrtl.fsm import Detector, Problem, digest, messages, orbit, suite
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.rl.fsm import GROUP, MAX_TOKENS, REVISION, export_sft, training

SEEDS = (2, 3, 4)
FITS = {f"{name}_{seed}": (name, seed) for seed in SEEDS for name in ("narrow", "diverse")}
ARMS = ("base", *FITS)
SPLITS = {"interpolation": {12: 32}, "replication": {10: 16, 11: 16},
          "exposure": {13: 16}, "extrapolation": {14: 16}}
DEMO_SHA = {"narrow": exp7e.DEMO_SHA, "diverse": "8e28b678f5ad94c3f8082672283a3ecb002b3df4c1084e194d7bd7e7b7780994"}
check_one = exp7e.check_one


@lru_cache
def previous():
    prior = (*suite(), *exp7b.problems(), *exp7c.problems(), *exp7d.problems(), *exp7e.problems())
    return frozenset(orbit(p.task.pattern) for p in prior if isinstance(p.task, Detector))


def fresh(n, positive, negative, used):
    """Quotas per first bit, with and without proper self-overlap."""
    groups = Counter()
    words = (format(i, f"0{n}b") for i in range(2**n))
    for word in sorted(words, key=lambda w: digest(["exp7f", w])):
        group = word[0], exp7d.overlap(word)
        if orbit(word) in used or groups[group] >= (positive if group[1] else negative):
            continue
        groups[group] += 1
        used.add(orbit(word))
        yield Detector(word)
    if sum(groups.values()) != 2*(positive+negative):
        raise ValueError("insufficient fresh patterns")


@lru_cache
def demos(name):
    original = training(exp7e.CELL)
    if name == "narrow":
        return original
    if name != "diverse":
        raise ValueError("unknown curriculum")
    # Reuse half of each familiar length at exactly the same row indices.
    keep = set()
    for n in (10, 11):
        keys = [p.key for p in original.values() if len(p.task.pattern) == n]
        keep.update(sorted(keys, key=lambda k: digest(["keep", k]))[:len(keys)//2])
    used = set(previous())
    new = [t for n in (7, 13) for t in fresh(n, 9, 3, used)]
    replacements = iter(sorted(new, key=lambda t: digest(["replace", t.pattern])))
    rows = [Problem("train", "plain_mix", p.task if k in keep else next(replacements))
            for k, p in original.items()]
    return {p.key: p for p in rows}


@lru_cache
def problems():
    used = set(previous()) | {orbit(p.task.pattern) for p in demos("diverse").values()}
    return tuple(Problem(split, f"plain_{n}", task)
                 for split, counts in SPLITS.items() for n, count in counts.items()
                 for task in fresh(n, count//4, count//4, used))


@lru_cache
def fingerprint():
    return digest([DEMO_SHA, REVISION, FITS, GROUP, MAX_TOKENS, [p.record() for p in problems()]])


def schedule():
    requests = [(p, i) for p in problems() for i in range(GROUP)]
    for j in range(0, len(requests), 32):
        shift = (j//32) % len(ARMS)
        for arm in ARMS[shift:]+ARMS[:shift]:
            for p, i in requests[j:j+32]:
                sampling = int(digest(["exp7f", p.key, i])[:8], 16) % 2**31
                yield p, dict(manifest=fingerprint(), key=p.key, split=p.split, cell=p.cell, arm=arm,
                              adapter_id=ARMS.index(arm), revision=REVISION, seed=0 if arm == "base" else FITS[arm][1],
                              draw=i, sample_seed=sampling, temperature=1.0, cap=MAX_TOKENS)


def export(path, name):
    rows = demos(name)
    manifest = digest([p.record() for p in rows.values()]) if name == "diverse" else None
    export_sft(rows, path, manifest=manifest)
    if hashlib.sha256(path.read_bytes()).hexdigest() != DEMO_SHA[name]:
        raise ValueError("training data drift")


def controls():
    for name in DEMO_SHA:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"demos.jsonl"
            export(path, name)
            for p, row in zip(demos(name).values(), read(path), strict=True):
                if row["messages"][:-1] != messages(p.task) or row["meta"]["key"] != p.key:
                    raise ValueError("training example misalignment")
                yield p, row["messages"][-1]["content"]
    for p in problems():
        yield p, p.task.example()


def training_check(folder, arm):
    name, seed = FITS[arm]
    cell = exp7e.CELL if name == "narrow" else "plain_mix"
    return exp7e.training_check(folder, seed=seed, cell=cell, demo_sha=DEMO_SHA[name])


def train(root, arm):
    name, seed = FITS[arm]
    folder = root/arm
    folder.mkdir(parents=True)
    exp7e.train(folder/"train", seed=seed, export_data=partial(export, name=name),
                validate=partial(training_check, arm=arm))


def sample(path, jobs):
    folders = {arm: path.parent/arm/"train" for arm in FITS}
    adapters = set()
    for arm, folder in folders.items():
        training_check(folder, arm)
        adapters.add(hashlib.sha256((folder/"adapter/adapter_model.safetensors").read_bytes()).digest())
    if len(adapters) != len(folders):
        raise ValueError("duplicate adapter")
    exp7e.sample_adapters(path, jobs, schedule(), folders)


def compare(rows, plan, left, right):
    subset = [r for r in rows if r["arm"] in (left, right)]
    return exp7b.analyze(subset, schedule=lambda: ((p, m) for p, m in plan if m["arm"] in (left, right)),
                         arms=(left, right))


def report(rows, checks):
    plan = list(schedule())
    for row, check, (_, meta) in zip(rows, checks, plan, strict=True):
        if any(row.get(k) != v for k, v in meta.items()):
            raise ValueError("unexpected draw or metadata")
        if any(row[k] != check[k] for k in ("key", "arm", "draw", "status")):
            raise ValueError("misaligned replay")
        if row["reward"] and not (check["all_vectors"] and check["context"] and all(check["context"].values())):
            raise ValueError("proof disagrees with simulation")
    result = {}
    targets = {p.key: exp7e.compact(p.task.example()) for p in problems()}
    for split in SPLITS:
        part = [r for r in rows if r["split"] == split]
        planned = [(p, m) for p, m in plan if p.split == split]
        stats, differences, replication = {}, {}, {}
        for seed in SEEDS:
            left, right = f"narrow_{seed}", f"diverse_{seed}"
            pair = compare(part, planned, left, right)
            baseline = compare(part, planned, "base", left)
            stats.update({left: pair[left], right: pair[right], "base": baseline["base"]})
            differences[seed] = pair["paired"]["proof_delta"]
            replication[seed] = baseline["paired"]["proof_delta"]
        for arm, group in stats.items():
            group["overall"]["same_template"] = sum(
                exp7e.compact(extract_rtl(strip_thinking(r["text"]))) == targets[r["key"]]
                for r in part if r["arm"] == arm and r["reward"])
        # The fitted seeds are fixed. Flip each pattern once across all fits and draws.
        totals = Counter()
        for r in part:
            if r["arm"] != "base":
                sign = 1 if FITS[r["arm"]][0] == "diverse" else -1
                totals[r["key"]] += sign*r["reward"]
        denom = len(totals)*len(SEEDS)*GROUP
        delta = sum(totals.values())/denom
        paired = dict(patterns=len(totals), proof_delta=delta, by_seed=differences)
        result[split] = dict(arms=stats, diverse_minus_narrow=paired, narrow_minus_base=replication)
        if split == "interpolation":
            p = exp7b.sign_flip(list(totals.values()))
            unresolved = any(stats[a]["overall"]["unresolved"] > .02 for a in FITS)
            support = p < .05 and delta >= .05 and min(differences.values()) >= 0
            result["primary"] = dict(paired, p_one_sided=p, decision="inconclusive" if unresolved else
                                     "supported" if support else "not supported")
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["audit", "train", "sample", "verify", "analyze", "crosscheck"])
    ap.add_argument("path", type=Path, nargs="?")
    ap.add_argument("--arm", choices=FITS)
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()
    if args.mode != "audit" and args.path is None:
        ap.error("missing path")
    if args.mode == "audit":
        with ProcessPoolExecutor(args.jobs) as pool:
            stats = list(pool.map(exp7e_audit.audit, controls()))
        print(len(stats), "proven controls,", sum(n for n, _ in stats), "edges,", sum(h for _, h in stats), "hits")
    elif args.mode == "train":
        if not args.arm:
            ap.error("train requires --arm")
        train(args.path, args.arm)
    elif args.mode == "sample":
        sample(args.path, args.jobs)
    elif args.mode == "verify":
        if not args.dest:
            ap.error("verify requires --dest")
        print(exp7e.verify(args.path, args.dest, args.jobs, schedule=schedule, report=report)["primary"])
    elif args.mode == "crosscheck":
        exp7e_crosscheck.audit(args.path, args.jobs, schedule=schedule, report=report)
    else:
        print(json.dumps(report(read(args.path/"draws.jsonl"), read(args.path/"checks.jsonl")), indent=2))

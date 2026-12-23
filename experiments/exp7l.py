"""Matched continuation on sized detector literals, with fresh literal and plain evaluations."""
import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial
from pathlib import Path

from experiments import exp7e, exp7e_audit, exp7e_crosscheck, exp7f, exp7g, exp7h, exp7i, exp7j, exp7k
from experiments.exp7h import GROUP, SEEDS, STARTS, check_one, read
from gatedrtl.fsm import Detector, Problem, digest, orbit
from gatedrtl.rl.fsm import MAX_TOKENS, REVISION

METHODS = ("frozen", "sft", "grpo", "plain_sft", "plain_grpo")
ARMS = {f"{m}_{s}": (m, s) for s in SEEDS for m in METHODS}
CONDITIONS = ("literal", "plain")
PAIRS = (("frozen", "grpo"), ("frozen", "sft"), ("sft", "grpo"))
DESCRIPTIVE = (("plain_sft", "sft"), ("plain_grpo", "grpo"))


class LiteralDetector(Detector):
    """Change only the displayed constant. The reference and example are inherited."""

    def behavior(self):
        return super().behavior().replace("end in " + self.pattern, f"end in {len(self.pattern)}'b{self.pattern}")


@lru_cache
def tasks():
    train = tuple(Problem(p.split, p.cell, LiteralDetector(p.task.pattern)) for p in exp7h.tasks()[0])
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(),
                  exp7i.problems(), exp7j.problems(), exp7k.problems()):
        used.update(orbit(p.task.pattern) for p in group)
    test = tuple(Problem(split, f"plain_{n}", t) for split, n in exp7h.HELD.items()
                 for t in exp7f.fresh(n, 6, 6, used))
    return train, test


DESIGN = exp7g.Design("exp7l", tasks, "plain_mix",
                      "60b3fdf521f20ec69476d8afa18c051e226da659c7937b4297bc343d6376b4b5")
training_check = partial(exp7g.training_check, design=DESIGN)
ordered = partial(exp7g.ordered, design=DESIGN)
fit_manifest = partial(exp7g.fingerprint, DESIGN)


@lru_cache
def fingerprint():
    return digest([DESIGN.tag, fit_manifest(), exp7i.CHECKPOINTS, list(ARMS), CONDITIONS,
                   [exp7k.prompt_parts(p, dict(condition=c)) for p in tasks()[1] for c in CONDITIONS]])


def schedule():
    arms = list(ARMS)
    draws = [(p, i) for p in tasks()[1] for i in range(GROUP)]
    for j in range(0, len(draws), 32):
        block = j//32
        shift = block % len(arms)
        for arm in arms[shift:]+arms[:shift]:
            order = CONDITIONS if (block + arms.index(arm)) % 2 == 0 else CONDITIONS[::-1]
            for condition in order:
                for p, i in draws[j:j+32]:
                    yield p, dict(manifest=fingerprint(), key=p.key, split=p.split, cell=p.cell,
                                  arm=arm, adapter_id=arms.index(arm)+1, revision=REVISION, condition=condition,
                                  seed=ARMS[arm][1], draw=i, temperature=1., cap=MAX_TOKENS,
                                  sample_seed=int(digest(["exp7l", p.key, i])[:8], 16) % 2**31)


def folders(root, source):
    result = {}
    for arm, (method, seed) in ARMS.items():
        if method == "frozen":
            result[arm] = exp7g.start(source, seed).parent
        elif method.startswith("plain_"):
            previous = arm.removeprefix("plain_")
            folder = source/previous
            if tuple(exp7g.sha(folder/"adapter"/f) for f in exp7i.FILES) != exp7i.CHECKPOINTS[previous]:
                raise ValueError("changed Exp 7h adapter")
            result[arm] = folder
        else:
            folder = root/arm
            training_check(folder, method, seed)
            log = json.loads((folder/"fit.json").read_text())
            if (log["manifest"] != fit_manifest() or log["initial"] != STARTS[seed][0]
                    or log["final"] != exp7g.sha(folder/"adapter/adapter_model.safetensors")
                    or log["config"] != exp7g.sha(folder/"adapter/adapter_config.json")):
                raise ValueError("fit provenance mismatch")
            result[arm] = folder
    return result


def report(rows, checks):
    groups = defaultdict(lambda: defaultdict(list))
    leading = defaultdict(lambda: defaultdict(list))
    for r, check, (p, meta) in zip(rows, checks, schedule(), strict=True):
        label = exp7i.validate(r, check, p, meta, exp7k.DESIGN)
        method, _ = ARMS[r["arm"]]
        key = (r["condition"], p.split)
        groups[key][method].append((r, label))
        leading[key][method, p.task.pattern[0]].append(r["reward"])
    by_input = {c: {} for c in CONDITIONS}
    for (condition, split), group in groups.items():
        summaries = {m: exp7i.summarize(group[m]) for m in METHODS}
        for m in METHODS:
            summaries[m]["proofs_by_first_bit"] = {b: sum(leading[condition, split][m, b]) for b in "01"}
        comparisons = {}
        for a, b in (*PAIRS, *DESCRIPTIVE):
            comparisons[f"{b}_minus_{a}"] = exp7i.contrast(
                group, summaries, a, b, test=condition == "literal" and (a, b) in PAIRS, comparisons=len(PAIRS))
        by_input[condition][split] = dict(methods=summaries, comparisons=comparisons)
    primary = {}
    for a, b in PAIRS:
        name = f"{b}_minus_{a}"
        decisions = {d["comparisons"][name]["decision"] for d in by_input["literal"].values()}
        primary[name] = ("inconclusive" if "inconclusive" in decisions else
                         "supported" if decisions == {"supported"} else "not supported")
    return dict(manifest=fingerprint(), primary=primary, by_input=by_input)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["audit", "train", "sample", "replay", "verify", "analyze", "crosscheck"])
    ap.add_argument("path", type=Path, nargs="?")
    ap.add_argument("--source", type=Path)
    ap.add_argument("--arm", choices=[a for a, (m, _) in ARMS.items() if m in ("grpo", "sft")])
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    if a.mode != "audit" and not a.path:
        ap.error("missing path")
    if a.mode in ("sample", "train") and not a.source:
        ap.error("missing source")
    if a.mode == "audit":
        with ProcessPoolExecutor(a.jobs) as pool:
            stats = list(pool.map(exp7e_audit.audit, exp7g.controls(DESIGN)))
        print(len(stats), "proven controls,", sum(n for n, _ in stats), "edges,", sum(h for _, h in stats), "hits")
    elif a.mode == "train":
        if not a.arm:
            ap.error("missing arm")
        exp7g.train(a.path, a.source, a.arm, a.jobs, DESIGN)
    elif a.mode == "sample":
        exp7e.sample_adapters(a.path, a.jobs, schedule(), folders(a.path.parent, a.source),
                              prompt_parts=exp7k.prompt_parts)
    elif a.mode == "replay":
        print(json.dumps(exp7g.replay_training(a.path, a.jobs, DESIGN), indent=2))
    elif a.mode == "verify":
        if not a.dest:
            ap.error("missing destination")
        print(exp7e.verify(a.path, a.dest, a.jobs, schedule=schedule, report=report)["primary"])
    elif a.mode == "crosscheck":
        exp7e_crosscheck.audit(a.path, a.jobs, schedule=schedule, report=report)
    else:
        data = report(read(a.path/"verified/draws.jsonl"), read(a.path/"verified/checks.jsonl"))
        data["training"] = {}
        for arm, (method, seed) in ARMS.items():
            if method in ("grpo", "sft"):
                stats = training_check(a.path/arm, method, seed)
                if method == "grpo":
                    scores = read(a.path/arm/"scores.jsonl")
                    stats["witness_recoveries"] = sum("original_error" in r for r in scores)
                    counts = Counter()
                    prompts = (p for p in ordered(seed) for _ in range(GROUP))
                    for p, row in zip(prompts, scores, strict=True):
                        counts[len(p.task.pattern)] += row["reward"]
                    stats["proofs_by_length"] = counts
                data["training"][arm] = stats
        print(json.dumps(data, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

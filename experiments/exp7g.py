"""Matched 13-bit continuation from three independently supervised detector adapters."""
import argparse
import hashlib
import json
import math
import random
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import lru_cache, partial
from typing import Callable
from pathlib import Path

from experiments import exp7b, exp7e, exp7e_audit, exp7e_crosscheck, exp7f
from experiments.exp7 import read
from gatedrtl.fsm import Problem, digest, messages, orbit
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.rl.fsm import GROUP, MAX_TOKENS, REVISION, export_sft, reward_callback, score, weights

SEEDS = exp7f.SEEDS
METHODS = ("frozen", "sft", "grpo")
ARMS = {f"{method}_{seed}": (method, seed) for seed in SEEDS for method in METHODS}
SPLITS = {"primary": {13: 48}, "transfer": {12: 16, 14: 16}, "retention": {10: 8, 11: 8}}
STARTS = {
    2: ("6d7b8a82fec626c20457b47a20b37ca86fb58ce6c6c2eac07ff7f9dc8b5b805a",
        "ef7947f567cd609dc0e0ad9ddc0bac764c3c9a32e12186be33bd0a542f5cd5a9"),
    3: ("1e4d16cfab1be40fc720fd5d31c7236910179b68c88d91ffd8199f733fece657",
        "d5862b5346e4726e20ebad616ad565bad83e70685d4a7b72d152ed15f900e70e"),
    4: ("2ed140848dd7d4867d93c9ba32d5d67df4556d0223c4b1d7504f3d0733325572",
        "23670f83a3357cb1afa37dbd0f59402a5a66ce5aa07e7eacdceaace0753bbb33"),
}
STEPS = 48
check_one = exp7e.check_one


@lru_cache
def tasks():
    used = set(exp7f.previous())
    used.update(orbit(p.task.pattern) for p in (*exp7f.demos("diverse").values(), *exp7f.problems()))
    train = tuple(Problem("train", "plain_13", t) for t in exp7f.fresh(13, 24, 24, used))
    test = tuple(Problem(split, f"plain_{n}", t) for split, counts in SPLITS.items()
                 for n, count in counts.items() for t in exp7f.fresh(n, count//4, count//4, used))
    return train, test


@dataclass(frozen=True)
class Design:
    tag: str
    tasks: Callable
    cell: str
    demo_sha: str
    checkpoints: tuple = ()
    source: str = "diverse_{seed}/train/adapter"

    @property
    def starts(self):
        return dict(self.checkpoints) if self.checkpoints else STARTS


ORIGINAL = Design("exp7g", tasks, "plain_13", "d22c9cf47e3fdb8d25f5c922b90d7d6816c5d4b431f471280fa1bceac52df77e")


def ordered(seed, design=ORIGINAL):
    rows = list(design.tasks()[0])
    random.Random(seed).shuffle(rows)
    return rows


@lru_cache
def fingerprint(design=ORIGINAL):
    return digest([REVISION, design.starts, list(ARMS), GROUP, MAX_TOKENS, STEPS,
                   [p.record() for group in design.tasks() for p in group]])


def schedule(design=ORIGINAL):
    arms = list(ARMS)
    draws = [(p, i) for p in design.tasks()[1] for i in range(GROUP)]
    for j in range(0, len(draws), 32):
        offset = j//32 % len(arms)
        for arm in arms[offset:]+arms[:offset]:
            for p, i in draws[j:j+32]:
                yield p, dict(manifest=fingerprint(design), key=p.key, split=p.split, cell=p.cell, arm=arm,
                              adapter_id=arms.index(arm)+1, revision=REVISION, seed=ARMS[arm][1], draw=i,
                              sample_seed=int(digest([design.tag, p.key, i])[:8], 16) % 2**31,
                              temperature=1.0, cap=MAX_TOKENS)


def export(path, design=ORIGINAL):
    export_sft({p.key: p for p in design.tasks()[0]}, path, manifest=fingerprint(design))


def controls(design=ORIGINAL):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"demos.jsonl"
        export(path, design)
        for p, r in zip(design.tasks()[0], read(path), strict=True):
            if r["messages"][:-1] != messages(p.task) or r["meta"]["key"] != p.key:
                raise ValueError("misaligned answer")
            yield p, r["messages"][-1]["content"]
    for p in design.tasks()[1]:
        yield p, p.task.example()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def start(source, seed, design=ORIGINAL):
    path = source/design.source.format(seed=seed)
    if (sha(path/"adapter_model.safetensors"), sha(path/"adapter_config.json")) != design.starts[seed]:
        raise ValueError("starting checkpoint mismatch")
    return path


def validate_scores(rows, seed, design=ORIGINAL):
    """Exactly two prompt groups per step, in the same order as supervised training."""
    order = ordered(seed, design)
    groups, status = [], Counter()
    if len(rows) != len(order)*GROUP:
        raise ValueError("incomplete rollouts")
    for j, p in enumerate(order):
        group = rows[j*GROUP:(j+1)*GROUP]
        for row in group:
            if (row["step"] != j//2 or row["key"] != p.key or not 0 <= row["tokens"] <= MAX_TOKENS
                    or row["reward"] != int(row["status"] == "PROVEN")
                    or row["status"] not in exp7b.DECIDED | {"REJECTED", "NO_CODE", "UNKNOWN", "TIMEOUT"}):
                raise ValueError("invalid training group")
            status[row["status"]] += 1
        groups.append(sum(r["reward"] for r in group))
    return dict(status=status, tokens=sum(r["tokens"] for r in rows), mixed=sum(0 < n < GROUP for n in groups),
                proofs_per_group=Counter(groups))


def training_check(folder, method, seed, design=ORIGINAL):
    args = json.loads((folder/"args.json").read_text())
    expected = dict(seed=seed, lr=2e-5, thinking=False, cpu=False, lora_r=16)
    if method == "sft":
        expected.update(epochs=1, max_len=2048, grad_accum=2, adapter_only=True, limit=0)
    else:
        expected.update(max_steps=STEPS, num_generations=GROUP, batch_size=2, grad_accum=8,
                        max_completion_length=MAX_TOKENS, beta=0., temperature=1., vllm=False, grad_ckpt=True)
    suffix = Path(design.source.format(seed=seed)).parts
    if (any(args.get(k) != v for k, v in expected.items()) or Path(args["model"]).name != REVISION
            or Path(args["initial_adapter"]).parts[-len(suffix):] != suffix):
        raise ValueError("wrong training configuration")
    if method == "grpo":
        return validate_scores(read(folder/"scores.jsonl"), seed, design)
    log = read(folder/"train_log.jsonl")
    summary = json.loads((folder/"summary.json").read_text())
    if (summary != dict(examples=96, used=96, steps=STEPS, tasks=[design.cell]) or len(log) != STEPS
            or any(r["step"] != i or r["epoch"] != 0 or not math.isfinite(r["loss"]) for i, r in enumerate(log))
            or sha(folder/"demos.jsonl") != design.demo_sha):
        raise ValueError("invalid supervised training run")
    return dict(mean_loss=sum(r["loss"] for r in log)/STEPS)


def train(root, source, arm, jobs, design=ORIGINAL):
    method, seed = ARMS[arm]
    if method == "frozen":
        raise ValueError("frozen adapters are read only")
    initial = start(source, seed, design)
    folder = root/arm
    folder.mkdir(parents=True)
    args = ["--model", weights(), "--initial-adapter", str(initial), "--seed", str(seed),
            "--lr", "2e-5", "--out", str(folder)]
    if method == "sft":
        from gatedrtl.rl import train_sft
        export(folder/"demos.jsonl", design)
        train_sft.main(args+["--data", str(folder/"demos.jsonl"), "--epochs", "1", "--grad-accum", "2",
                             "--max-len", "2048", "--adapter-only"])
    else:
        from datasets import Dataset
        from gatedrtl.rl import train_grpo
        items = {p.key: p for p in ordered(seed, design)}
        ds = Dataset.from_list([dict(problem_key=k, prompt=messages(p.task)) for k, p in items.items()])
        fn = reward_callback(items, folder/"scores.jsonl", jobs)
        train_grpo.main(args+["--tasks", design.cell, "--max-steps", str(STEPS), "--num-generations", str(GROUP),
                              "--batch-size", "2", "--grad-accum", "8", "--grad-ckpt",
                              "--max-completion-length", str(MAX_TOKENS)], training_data=(ds, fn))
    from safetensors.torch import load_file
    import torch
    dest = folder/"adapter"
    params = load_file(str(dest/"adapter_model.safetensors"))
    if not params or any(not torch.isfinite(v).all() for v in params.values()):
        raise ValueError("nonfinite adapter")
    before = load_file(str(initial/"adapter_model.safetensors"))
    if params.keys() != before.keys():
        raise ValueError("adapter architecture changed")
    stats = training_check(folder, method, seed, design)
    stats.update(manifest=fingerprint(design), initial=design.starts[seed][0],
                 final=sha(dest/"adapter_model.safetensors"),
                 config=sha(dest/"adapter_config.json"), changed=sum(not torch.equal(v, before[k])
                                                                    for k, v in params.items()))
    if stats["changed"] == 0 and (method == "sft" or stats["mixed"] > 0):
        raise ValueError("no update despite training signal")
    (folder/"fit.json").write_text(json.dumps(stats, indent=2))
    print(stats)


def sample(path, source, jobs, design=ORIGINAL):
    folders = {}
    for arm, (method, seed) in ARMS.items():
        if method == "frozen":
            folders[arm] = start(source, seed, design)
            continue
        folder = path.parent/arm
        training_check(folder, method, seed, design)
        dest = folder/"adapter"
        log = json.loads((folder/"fit.json").read_text())
        if (log["manifest"] != fingerprint(design) or log["initial"] != design.starts[seed][0]
                or log["final"] != sha(dest/"adapter_model.safetensors")
                or log["config"] != sha(dest/"adapter_config.json")):
            raise ValueError("fit provenance changed")
        folders[arm] = dest
    exp7e.sample_adapters(path, jobs, schedule(design), {a: d.parent for a, d in folders.items()})


def contrast(rows, control, treatment, *, test=False):
    totals, per_seed = Counter(), Counter()
    for r in rows:
        method, seed = ARMS[r["arm"]]
        if method in (control, treatment):
            change = r["reward"] * (1 if method == treatment else -1)
            totals[r["key"]] += change
            per_seed[seed] += change
    n = len(totals)*GROUP
    result = dict(patterns=len(totals), proof_delta=sum(totals.values())/(n*len(SEEDS)),
                  by_seed={s: per_seed[s]/n for s in SEEDS})
    if test:
        result["p_one_sided"] = exp7b.sign_flip(list(totals.values()))
    return result


def decision(rows, stats, control):
    result = contrast(rows, control, "grpo", test=True)
    p = result["p_one_sided"]
    unresolved = any(stats[a]["overall"]["unresolved"] > .02 for a, (m, _) in ARMS.items()
                     if m in (control, "grpo"))
    supported = result["proof_delta"] >= .05 and min(result["by_seed"].values()) >= 0 and p < .05
    return dict(result, decision="inconclusive" if unresolved else
                "supported" if supported else "not supported")


def report(rows, checks, design=ORIGINAL):
    plan = list(schedule(design))
    for row, check, (_, meta) in zip(rows, checks, plan, strict=True):
        if any(row.get(k) != v for k, v in meta.items()):
            raise ValueError("unexpected draw or metadata")
        if any(row[k] != check[k] for k in ("key", "arm", "draw", "status")):
            raise ValueError("misaligned replay")
        if row["reward"] and not (check["all_vectors"] and check["context"] and all(check["context"].values())):
            raise ValueError("simulation disagrees with proof")
    out = {}
    targets = {p.key: exp7e.compact(p.task.example()) for p in design.tasks()[1]}
    for split in dict.fromkeys(p.split for p in design.tasks()[1]):
        part = [r for r in rows if r["split"] == split]
        planned = [(p, m) for p, m in plan if p.split == split]
        stats = {}
        for seed in SEEDS:
            frozen = f"frozen_{seed}"
            for method in ("sft", "grpo"):
                arm = f"{method}_{seed}"
                pair = exp7f.compare(part, planned, frozen, arm)
                stats.update({a: pair[a] for a in (frozen, arm)})
        for arm, group in stats.items():
            group["overall"]["same_template"] = sum(
                exp7e.compact(extract_rtl(strip_thinking(r["text"]))) == targets[r["key"]]
                for r in part if r["arm"] == arm and r["reward"])
        out[split] = dict(arms=stats, sft_minus_frozen=contrast(part, "frozen", "sft"),
                          grpo_minus_frozen=contrast(part, "frozen", "grpo"),
                          grpo_minus_sft=contrast(part, "sft", "grpo"))
        if split == "primary":
            out["primary"]["first"] = first = decision(part, stats, "frozen")
            out["primary"]["second"] = (decision(part, stats, "sft") if first["decision"] == "supported"
                                          else dict(decision="not tested"))
    return out


def replay_score(job):
    row, p = job
    fresh = score(p.task, row["text"])
    if any(fresh.get(k) != row.get(k) for k in ("status", "reward", "rtl_hash")):
        raise ValueError("training verdict changed")


def replay_training(root, jobs, design=ORIGINAL):
    result = {}
    with ProcessPoolExecutor(jobs) as pool:
        for arm, (method, seed) in ARMS.items():
            if method == "frozen":
                continue
            result[arm] = training_check(root/arm, method, seed, design)
            if method == "grpo":
                rows = read(root/arm/"scores.jsonl")
                prompts = [p for p in ordered(seed, design) for _ in range(GROUP)]
                list(pool.map(replay_score, zip(rows, prompts, strict=True)))
    return result


def main(design=ORIGINAL, analyze=report):
    requests = partial(schedule, design)
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["audit", "train", "sample", "replay", "verify", "analyze", "crosscheck"])
    ap.add_argument("path", type=Path, nargs="?")
    ap.add_argument("--source", type=Path)
    ap.add_argument("--arm", choices=[a for a, (method, _) in ARMS.items() if method != "frozen"])
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()
    if args.mode != "audit" and args.path is None:
        ap.error("missing path")
    if args.mode in ("train", "sample") and args.source is None:
        ap.error("missing starting adapter directory")
    if args.mode == "audit":
        with ProcessPoolExecutor(args.jobs) as pool:
            stats = list(pool.map(exp7e_audit.audit, controls(design)))
        print(len(stats), "proven controls,", sum(n for n, _ in stats), "edges,", sum(h for _, h in stats), "hits")
    elif args.mode == "train":
        if not args.arm:
            ap.error("train requires --arm")
        train(args.path, args.source, args.arm, args.jobs, design)
    elif args.mode == "sample":
        sample(args.path, args.source, args.jobs, design)
    elif args.mode == "replay":
        print(json.dumps(replay_training(args.path, args.jobs, design), indent=2))
    elif args.mode == "verify":
        if not args.dest:
            ap.error("verify requires --dest")
        data = exp7e.verify(args.path, args.dest, args.jobs, schedule=requests, report=analyze)
        print(data["primary"]["first"], data["primary"]["second"])
    elif args.mode == "crosscheck":
        exp7e_crosscheck.audit(args.path, args.jobs, schedule=requests, report=analyze)
    else:
        print(json.dumps(analyze(read(args.path/"draws.jsonl"), read(args.path/"checks.jsonl")), indent=2))


if __name__ == "__main__":
    main()

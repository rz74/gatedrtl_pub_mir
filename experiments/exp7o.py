"""Paired supervision for valid-gated transfer and retention of every-edge detectors."""
import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

from experiments import exp7d, exp7e, exp7e_audit, exp7e_crosscheck, exp7f, exp7g, exp7h
from experiments import exp7i, exp7j, exp7k, exp7l, exp7m, exp7n
from experiments.exp7n import CONDITIONS, GROUP, SEEDS, check_one, prompt_parts, prompt_size, read
from gatedrtl.fsm import Problem, digest, orbit
from gatedrtl.rl.fsm import MAX_TOKENS, REVISION, weights

METHODS = ("frozen", "repeat", "paired")
ARMS = {f"{m}_{s}": (m, s) for s in SEEDS for m in METHODS}
PAIRS = (("frozen", "paired"), ("repeat", "paired"))
STARTS = {s: exp7m.CHECKPOINTS[f"sft_{s}"] for s in SEEDS}


@lru_cache
def targets():
    # A fixed subset of the earlier supervised training inputs. Both fits
    # revisit the same words twice in the same shuffled slots.
    words = []
    for n in exp7h.TRAIN:
        for bit in "01":
            for overlap, count in ((True, 6), (False, 2)):
                pool = [p for p in exp7h.tasks()[0] if len(p.task.pattern) == n and p.task.pattern[0] == bit
                        and exp7d.overlap(p.task.pattern) == overlap]
                words.extend(sorted(pool, key=lambda p: digest(["exp7o", p.key]))[:count])
    if len(words) != 48:
        raise ValueError("training quota")
    return tuple(words)


@lru_cache
def training(method):
    rules = {"repeat": ("plain", "plain"), "paired": CONDITIONS}[method]
    return tuple(exp7n.variant(p, c) for p in targets() for c in rules)


@lru_cache
def patterns():
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks(),
                  exp7i.problems(), exp7j.problems(), exp7k.problems(), *exp7l.tasks(),
                  exp7m.problems(), exp7n.patterns()):
        used.update(orbit(p.task.pattern) for p in group)
    return tuple(Problem(split, f"plain_{n}", t) for split, n in exp7h.HELD.items()
                 for t in exp7f.fresh(n, 6, 6, used))


def problems():
    return tuple(exp7n.variant(p, c) for p in patterns() for c in CONDITIONS)


def chat(p):
    return prompt_parts(p, dict(condition="valid" if p.task.enabled else "plain"))[0]


def example(p):
    return dict(messages=chat(p)+[dict(role="assistant", content=f"```sv\n{p.task.example()}```")],
                meta=dict(task="rule_mix", key=p.key))


@lru_cache
def demos(method):
    return "".join(json.dumps(example(p), sort_keys=True)+"\n" for p in training(method))


@lru_cache
def fingerprint():
    return digest(["exp7o", REVISION, STARTS, list(ARMS), GROUP, MAX_TOKENS,
                   {m: demos(m) for m in METHODS[1:]}, [(p.record(), chat(p)) for p in problems()]])


def schedule():
    arms = list(ARMS)
    draws = [(p, i) for p in patterns() for i in range(GROUP)]
    for j in range(0, len(draws), 32):
        block = j//32
        offset = block % len(arms)
        for arm in arms[offset:]+arms[:offset]:
            order = CONDITIONS if (block + arms.index(arm)) % 2 == 0 else CONDITIONS[::-1]
            for c in order:
                for base, i in draws[j:j+32]:
                    p = exp7n.variant(base, c)
                    yield p, dict(manifest=fingerprint(), key=p.key, split=p.split, cell=p.cell, arm=arm,
                                  adapter_id=arms.index(arm)+1, revision=REVISION, condition=c,
                                  seed=ARMS[arm][1], draw=i, temperature=1., cap=MAX_TOKENS,
                                  sample_seed=int(digest(["exp7o", base.key, i])[:8], 16) % 2**31)


def hashes(adapter):
    return tuple(exp7g.sha(adapter/name) for name in exp7i.FILES)


def start(source, seed):
    path = source/f"sft_{seed}"/"adapter"
    if hashes(path) != STARTS[seed]:
        raise ValueError("wrong supervised starting adapter")
    return path


def training_check(folder, method, seed):
    args = json.loads((folder/"args.json").read_text())
    expected = dict(seed=seed, lr=2e-5, thinking=False, cpu=False, lora_r=16, epochs=1, max_len=2048,
                    grad_accum=2, adapter_only=True, limit=0, loss_chunk=0)
    summary = json.loads((folder/"summary.json").read_text())
    log = read(folder/"train_log.jsonl")
    if (method not in METHODS[1:] or any(args.get(k) != v for k, v in expected.items())
            or Path(args["model"]).name != REVISION
            or Path(args["initial_adapter"]).parts[-2:] != (f"sft_{seed}", "adapter")
            or (folder/"demos.jsonl").read_text() != demos(method)
            or summary != dict(examples=96, used=96, steps=48, tasks=["rule_mix"])
            or len(log) != 48 or any(r["step"] != i or r["epoch"] != 0 or not math.isfinite(r["loss"])
                                    for i, r in enumerate(log))):
        raise ValueError("invalid supervised fit")
    return dict(mean_loss=sum(r["loss"] for r in log)/48)


def train(root, source, arm):
    import torch
    from safetensors.torch import load_file
    from gatedrtl.rl import train_sft

    method, seed = ARMS[arm]
    if method == "frozen":
        raise ValueError("cannot train frozen control")
    initial = start(source, seed)
    folder = root/arm
    folder.mkdir(parents=True)
    path = folder/"demos.jsonl"
    path.write_text(demos(method))
    train_sft.main(["--model", weights(), "--initial-adapter", str(initial), "--seed", str(seed),
                    "--lr", "2e-5", "--out", str(folder), "--data", str(path), "--epochs", "1",
                    "--grad-accum", "2", "--max-len", "2048", "--adapter-only"])
    before = load_file(str(initial/exp7i.FILES[0]))
    after = load_file(str(folder/"adapter"/exp7i.FILES[0]))
    if before.keys() != after.keys() or not all(torch.isfinite(v).all() for v in after.values()):
        raise ValueError("invalid adapter")
    changed = sum(not torch.equal(v, before[k]) for k, v in after.items())
    if not changed:
        raise ValueError("no update")
    stats = training_check(folder, method, seed)
    stats.update(manifest=fingerprint(), arm=arm, initial=STARTS[seed], final=hashes(folder/"adapter"),
                 changed=changed)
    (folder/"fit.json").write_text(json.dumps(stats, indent=2))
    print(stats)


def validate_fit(folder, method, seed):
    stats = training_check(folder, method, seed)
    log = json.loads((folder/"fit.json").read_text())
    if (log["manifest"] != fingerprint() or log["arm"] != f"{method}_{seed}"
            or tuple(log["initial"]) != STARTS[seed] or log["changed"] <= 0
            or log["mean_loss"] != stats["mean_loss"] or tuple(log["final"]) != hashes(folder/"adapter")
            or log["final"][0] == STARTS[seed][0]):
        raise ValueError("fit provenance mismatch")
    return dict(stats, changed=log["changed"])


def folders(root, source):
    paths = {}
    for arm, (m, seed) in ARMS.items():
        if m == "frozen":
            paths[arm] = start(source, seed).parent
        else:
            validate_fit(root/arm, m, seed)
            paths[arm] = root/arm
    return paths


def report(rows, checks):
    data = exp7n.paired_report(rows, checks, schedule, exp7n.DESIGN, ARMS, METHODS, PAIRS, fingerprint())
    retention = {}
    for split, d in data["by_input"]["plain"].items():
        delta = d["comparisons"]["paired_minus_frozen"]
        unresolved = any(v["unresolved"] > .02 for m in ("paired", "frozen")
                         for v in d["methods"][m]["seeds"].values())
        passed = (d["methods"]["paired"]["overall"]["rate"] >= .90 and
                  delta["proof_delta"] >= -.05 and min(delta["by_seed"].values()) >= -.10)
        retention[split] = "inconclusive" if unresolved else "met" if passed else "missed"
    data["retention"] = retention
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["audit", "train", "sample", "verify", "analyze", "crosscheck"])
    ap.add_argument("path", type=Path, nargs="?")
    ap.add_argument("--source", type=Path)
    ap.add_argument("--arm", choices=[a for a, (m, s) in ARMS.items() if m != "frozen"])
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    if a.mode == "audit":
        controls = [(p, example(p)["messages"][-1]["content"]) for p in (*training("paired"), *problems())]
        with ProcessPoolExecutor(a.jobs) as pool:
            stats = list(pool.map(exp7e_audit.audit, controls))
        print(fingerprint(), len(stats), "proven controls,", sum(n for n, _ in stats), "edges,",
              sum(h for _, h in stats), "hits")
    elif not a.path:
        ap.error("path required")
    elif a.mode == "train":
        if not a.arm or not a.source:
            ap.error("missing fit or source")
        train(a.path, a.source, a.arm)
    elif a.mode == "sample":
        exp7e.sample_adapters(a.path, a.jobs, schedule(), folders(a.path.parent, a.source), prompt_parts=prompt_parts)
    elif a.mode == "verify":
        print(exp7e.verify(a.path, a.dest, a.jobs, schedule=schedule, report=report, checker=check_one)["primary"])
    elif a.mode == "crosscheck":
        exp7e_crosscheck.audit(a.path, a.jobs, schedule=schedule, report=report)
    else:
        data = report(read(a.path/"verified/draws.jsonl"), read(a.path/"verified/checks.jsonl"))
        data["training"] = {arm: validate_fit(a.path/arm, m, s) for arm, (m, s) in ARMS.items() if m != "frozen"}
        print(json.dumps(data, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

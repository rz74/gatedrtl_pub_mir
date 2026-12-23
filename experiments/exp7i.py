"""Inference-only detector study with paired plain, length and prefilled prompts."""
import argparse
import json
import shutil
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import lru_cache, partial
from typing import Callable
from pathlib import Path

from experiments import exp7b, exp7e, exp7e_audit, exp7e_crosscheck, exp7f, exp7g, exp7h, exp7h_prefix
from experiments.exp7h import ARMS, GROUP, METHODS, SEEDS, check_one, read
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import Problem, digest, messages, orbit
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.rl.fsm import MAX_TOKENS, REVISION

CONDITIONS = ("plain", "length", "prefix")
PAIRS = (("plain", "length"), ("plain", "prefix"), ("length", "prefix"))
FILES = ("adapter_model.safetensors", "adapter_config.json")
CHECKPOINTS = {
    "frozen_2": exp7g.STARTS[2],
    "sft_2": ("bacff70b15a1b0bee9c2327d22e3d1b7c419bfa8b38feac329bacbd2732bf81e",
              "7a5cfb2c4aaf59573d011b38ceff482fe0b78e53894d92d089f0a1b488a39c60"),
    "grpo_2": ("07645b64d4fc091ecf40086970d8b7e982b84f2b01529505db427d42499205ea",
               "a45af4a8af77687732ca8143c638b65ad13ae7e87adb66c0754e396cefd835d1"),
    "frozen_3": exp7g.STARTS[3],
    "sft_3": ("f1159e683e12e7ec9acbf27d362c2202483700b531fd997a218888234d19670c",
              "dc4c66b523a2df16d7e40f30a7d3daae0ddf6444e60a532011be38be9cc08b4a"),
    "grpo_3": ("b49f912ecaf7b526093dd7ebc7a4764c348d6bfc5412d48052ad537f7e77759f",
               "8492e28ae6ac6373859bb3853f427fc33c8628953ada38131b8b0f74912ba329"),
    "frozen_4": exp7g.STARTS[4],
    "sft_4": ("8df88f277640af80b5207d5208e567e614210306133f5e7375daa41caa5b6d58",
              "72a8788ac19b2acc7c62a515a22c1ae0a3b211a3e68237be8fce3c19a062afa7"),
    "grpo_4": ("31c1c8c5af54f5fc9d8b1b411e5886e96f20c89c2e5f27a55ea357d023578ba4",
               "91e4d89a51dff8b08f6c526d6acb8868a9201b48c0b719de0a2ec4c298345fa0"),
}


def folders(root, checkpoints=CHECKPOINTS):
    """Accept only the nine frozen weight/config pairs, in the routing order used in Exp 7h."""
    paths = {arm: root/arm for arm in ARMS}
    for arm, folder in paths.items():
        if tuple(exp7g.sha(folder/"adapter"/f) for f in FILES) != checkpoints[arm]:
            raise ValueError(f"changed checkpoint {arm}")
    return paths


def stage(root, starts, fits, checkpoints=CHECKPOINTS):
    root.mkdir(exist_ok=False)
    for arm, (method, seed) in ARMS.items():
        source = exp7g.start(starts, seed) if method == "frozen" else fits/arm/"adapter"
        dest = root/arm/"adapter"
        dest.mkdir(parents=True)
        for name in FILES:
            shutil.copyfile(source/name, dest/name)
    folders(root, checkpoints)


@lru_cache
def problems():
    used = set(exp7f.previous())
    for group in (exp7f.demos("diverse").values(), exp7f.problems(), *exp7g.tasks(), *exp7h.tasks()):
        used.update(orbit(p.task.pattern) for p in group)
    return tuple(Problem(split, f"plain_{n}", t) for split, n in exp7h.HELD.items()
                 for t in exp7f.fresh(n, 6, 6, used))


def prompt_parts(p, meta):
    condition = meta["condition"]
    task = p.task
    chat = messages(task)
    n = len(task.pattern)
    prefix = ""
    if condition == "length":
        chat[0]["content"] += f"\nThe target pattern is {n} bits long."
    elif condition == "prefix":
        prefix = f"```sv\n{task.header}\n  logic [{n-1}:0] history;\n"
    elif condition != "plain":
        raise ValueError("unknown condition")
    return chat, prefix


def prompt_size(p, condition):
    # Pinned tokenizer with thinking off. A supplied assistant prefix counts as input.
    return {12: 208, 14: 210}[len(p.task.pattern)] + {"plain": 0, "length": 10, "prefix": 27}[condition]


@dataclass(frozen=True)
class Design:
    tag: str
    conditions: tuple
    pairs: tuple
    problems: Callable
    prompt_parts: Callable
    prompt_size: Callable
    checkpoints: tuple = tuple(CHECKPOINTS.items())


ORIGINAL = Design("exp7i", CONDITIONS, PAIRS, problems, prompt_parts, prompt_size)


@lru_cache
def fingerprint(design=ORIGINAL):
    return digest([design.tag, REVISION, dict(design.checkpoints), list(ARMS), GROUP, MAX_TOKENS,
                   [(p.record(), [design.prompt_parts(p, {"condition": c}) for c in design.conditions])
                    for p in design.problems()]])


def schedule(design=ORIGINAL):
    draws = [(p, i) for p in design.problems() for i in range(GROUP)]
    arms = list(ARMS)
    for j in range(0, len(draws), 32):
        block = j//32
        shift = block % len(arms)
        for arm in arms[shift:]+arms[:shift]:
            offset = (block + arms.index(arm)) % len(design.conditions)
            for condition in design.conditions[offset:]+design.conditions[:offset]:
                for p, i in draws[j:j+32]:
                    yield p, dict(manifest=fingerprint(design), key=p.key, split=p.split, cell=p.cell,
                                  arm=arm, adapter_id=arms.index(arm)+1, revision=REVISION, condition=condition,
                                  seed=ARMS[arm][1], draw=i, temperature=1., cap=MAX_TOKENS,
                                  sample_seed=int(digest([design.tag, p.key, i])[:8], 16) % 2**31)


def sample(path, root, jobs, design=ORIGINAL):
    paths = folders(root, dict(design.checkpoints))
    exp7e.sample_adapters(path, jobs, schedule(design), paths, prompt_parts=design.prompt_parts)


def audit(jobs, design=ORIGINAL):
    controls = []
    for p in design.problems():
        answer = f"```sv\n{p.task.example()}```"
        for c in design.conditions:
            _, prefix = design.prompt_parts(p, dict(condition=c))
            if not answer.startswith(prefix):
                raise ValueError("prefill diverges from the demonstrated declaration")
        controls.append((p, answer))
    with ProcessPoolExecutor(jobs) as pool:
        stats = list(pool.map(exp7e_audit.audit, controls))
    print(fingerprint(design), len(stats), "proven controls,", sum(n for n, _ in stats), "edges,",
          sum(h for _, h in stats), "hits")


def validate(r, check, p, meta, design=ORIGINAL, *, diagnose_error=None):
    if any(r.get(k) != v for k, v in meta.items()):
        raise ValueError("unexpected draw or metadata")
    if any(r[k] != check[k] for k in ("key", "arm", "condition", "draw", "status")):
        raise ValueError("misaligned replay")
    known = r["status"] in exp7b.DECIDED | {"REJECTED", "NO_CODE", "UNKNOWN", "TIMEOUT"}
    if r["status"] == "ERROR" and diagnose_error is not None:
        known = diagnose_error(r, check)
    if (not known
            or r["reward"] != int(r["status"] == "PROVEN") or r["finish"] not in {"length", "stop"}
            or not 0 <= r["tokens"] <= MAX_TOKENS or r["prompt_tokens"] != design.prompt_size(p, meta["condition"])):
        raise ValueError("invalid result or infrastructure failure")
    if r["reward"] and not (check["all_vectors"] and check["context"] and all(check["context"].values())):
        raise ValueError("simulation disagrees with proof")
    _, prefix = design.prompt_parts(p, meta)
    if not r["text"].startswith(prefix):
        raise ValueError("missing supplied declaration")
    if r["status"] == "NO_CODE":
        return "no_code"
    rtl = extract_rtl(strip_thinking(r["text"]))
    if not rtl or Candidate.from_text(rtl).rtl_hash != r["rtl_hash"]:
        raise ValueError("changed source")
    return exp7h_prefix.classify(p.task, rtl)


def summarize(part):
    rows = [r for r, _ in part]
    return dict(overall=exp7b.summary(rows),
                seeds={s: exp7b.summary([r for r in rows if r["seed"] == s]) for s in SEEDS},
                history_width=Counter(label for _, label in part),
                proven_history_width=Counter(label for r, label in part if r["reward"]),
                witness_recoveries=sum("original_error" in r for r in rows))


def contrast(group, summaries, control, treatment, *, test, comparisons):
    totals, seeds = Counter(), Counter()
    unresolved = False
    for c, sign in ((control, -1), (treatment, 1)):
        for r, _ in group[c]:
            totals[r["key"]] += sign * r["reward"]
            seeds[r["seed"]] += sign * r["reward"]
        unresolved |= any(s["unresolved"] > .02 for s in summaries[c]["seeds"].values())
    n = len(totals)*GROUP
    delta = sum(totals.values())/(n*len(SEEDS))
    result = dict(proof_delta=delta, by_seed={s: seeds[s]/n for s in SEEDS},
                  improved=sum(v > 0 for v in totals.values()), tied=sum(v == 0 for v in totals.values()),
                  worse=sum(v < 0 for v in totals.values()))
    if test:
        p = exp7b.sign_flip(list(totals.values()))
        passed = delta >= .05 and min(seeds.values()) >= 0 and p < .05/comparisons
        result.update(p_one_sided=p, decision="inconclusive" if unresolved else
                      "supported" if passed else "not supported")
    return result


def report(rows, checks, design=ORIGINAL):
    groups = defaultdict(lambda: defaultdict(list))
    for r, check, (p, meta) in zip(rows, checks, schedule(design), strict=True):
        label = validate(r, check, p, meta, design)
        method, _ = ARMS[r["arm"]]
        groups[method, p.split][r["condition"]].append((r, label))
    by_method = {method: {} for method in METHODS}
    for (method, split), group in groups.items():
        summaries = {c: summarize(group[c]) for c in design.conditions}
        by_method[method][split] = dict(
            conditions=summaries,
            comparisons={f"{b}_minus_{a}": contrast(group, summaries, a, b, test=method == "grpo",
                                                      comparisons=len(design.pairs))
                         for a, b in design.pairs})
    primary = {}
    for a, b in design.pairs:
        name = f"{b}_minus_{a}"
        decisions = {d["comparisons"][name]["decision"] for d in by_method["grpo"].values()}
        primary[name] = ("inconclusive" if "inconclusive" in decisions else
                         "supported" if decisions == {"supported"} else "not supported")
    return dict(manifest=fingerprint(design), primary=primary, by_method=by_method)


def main(design=ORIGINAL, *, analysis=report):
    requests = partial(schedule, design)
    analyze = partial(analysis, design=design)
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["stage", "audit", "sample", "verify", "analyze", "crosscheck"])
    ap.add_argument("path", type=Path, nargs="?")
    ap.add_argument("--starts", type=Path)
    ap.add_argument("--fits", type=Path)
    ap.add_argument("--adapters", type=Path)
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    if a.mode != "audit" and not a.path:
        ap.error("missing path")
    if a.mode == "stage":
        if not a.starts or not a.fits:
            ap.error("need --starts and --fits")
        stage(a.path, a.starts, a.fits, dict(design.checkpoints))
    elif a.mode == "audit":
        audit(a.jobs, design)
    elif a.mode == "sample":
        if not a.adapters:
            ap.error("need --adapters")
        sample(a.path, a.adapters, a.jobs, design)
    elif a.mode == "verify":
        if not a.dest:
            ap.error("need --dest")
        print(exp7e.verify(a.path, a.dest, a.jobs, schedule=requests, report=analyze)["primary"])
    elif a.mode == "crosscheck":
        exp7e_crosscheck.audit(a.path, a.jobs, schedule=requests, report=analyze)
    else:
        data = analyze(read(a.path/"draws.jsonl"), read(a.path/"checks.jsonl"))
        print(json.dumps(data, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

"""One-seed supervised detector pilot. Original Exp 7 test splits stay sealed."""
import argparse
import hashlib
import json
import math
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

from experiments import exp7b, exp7c, exp7d
from experiments.exp7 import read
from gatedrtl.candidate import Candidate
from gatedrtl.fsm import Detector, Problem, digest, messages, orbit, suite
from gatedrtl.llm.prompt import extract_rtl, strip_thinking
from gatedrtl.rl.fsm import GROUP, MAX_TOKENS, REVISION, export_sft, score, training, weights

CELL = "plain_long"
ARMS = ("base", "sft")
DEMO_SHA = "75ba28779ce3ba6e6eccf4e090f1cd9c211c1a01697a0796969371db885ebd1d"
SPLITS = ("fresh", "shorter", "longer", "seen")


@lru_cache
def problems():
    previous = (*suite(), *exp7b.problems(), *exp7c.problems(), *exp7d.problems())
    used = {orbit(p.task.pattern) for p in previous if isinstance(p.task, Detector)}
    result = []
    for split, lengths, quota in (("fresh", (10, 11), 6), ("shorter", (6, 7), 2), ("longer", (12, 13), 2)):
        for n in lengths:
            groups = Counter()
            words = (format(i, f"0{n}b") for i in range(2**n))
            for word in sorted(words, key=lambda w: digest(["exp7e", w])):
                group = word[0], exp7d.overlap(word)
                if orbit(word) in used or groups[group] >= quota:
                    continue
                used.add(orbit(word))
                groups[group] += 1
                result.append(Problem(split, f"plain_{n}", Detector(word)))
            if sum(groups.values()) != 4*quota:
                raise ValueError("insufficient fresh words")
    # Deliberately repeat eight training prompts as a separate memorization check.
    train = list(training(CELL).values())
    for n in (10, 11):
        matches = [p for p in train if len(p.task.pattern) == n]
        for p in sorted(matches, key=lambda p: digest(["exp7e-seen", p.key]))[:4]:
            result.append(Problem("seen", f"plain_{n}", p.task))
    return tuple(result)


@lru_cache
def fingerprint():
    return digest([DEMO_SHA, REVISION, [p.record() for p in problems()]])


def schedule():
    # Paired blocks of 32 requests. Both arms use the same prompt order and per-draw seed.
    requests = [(p, i) for p in problems() for i in range(GROUP)]
    for j in range(0, len(requests), 32):
        for arm in (ARMS if (j//32) % 2 == 0 else ARMS[::-1]):
            for p, i in requests[j:j+32]:
                seed = int(digest(["exp7e", p.key, i])[:8], 16) % 2**31
                yield p, dict(manifest=fingerprint(), key=p.key, split=p.split, cell=p.cell, arm=arm,
                              adapter_id=int(arm == "sft"),
                              revision=REVISION, seed=1, draw=i, sample_seed=seed, temperature=1.0, cap=MAX_TOKENS)


def export(path):
    export_sft(training(CELL), path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != DEMO_SHA:
        raise ValueError("training data drift")


def training_check(folder, *, seed=1, cell=CELL, demo_sha=DEMO_SHA):
    args = json.loads((folder/"args.json").read_text())
    expected = dict(seed=seed, epochs=3, lr=1e-4, grad_accum=8, lora_r=16, max_len=2048,
                    thinking=False, limit=0, cpu=False, adapter_only=True)
    if any(args.get(k) != v for k, v in expected.items()) or Path(args["model"]).name != REVISION:
        raise ValueError("wrong training configuration")
    summary = json.loads((folder/"summary.json").read_text())
    if summary != dict(examples=96, used=96, steps=36, tasks=[cell]):
        raise ValueError("wrong training coverage")
    log = read(folder/"train_log.jsonl")
    if len(log) != 36 or any(r["step"] != i or r["epoch"] != i//12 or not math.isfinite(r["loss"])
                             for i, r in enumerate(log)):
        raise ValueError("invalid training log")
    if hashlib.sha256((folder.parent/"demos.jsonl").read_bytes()).hexdigest() != demo_sha:
        raise ValueError("changed training rows")
    return [sum(r["loss"] for r in log[i:i+12])/12 for i in range(0, 36, 12)]


def train(folder, *, seed=1, export_data=export, validate=training_check):
    from gatedrtl.rl import train_sft
    from safetensors.torch import load_file
    import torch

    folder.mkdir(exist_ok=False)
    data = folder.parent/"demos.jsonl"
    export_data(data)
    train_sft.main(["--model", weights(), "--data", str(data), "--out", str(folder),
                    "--seed", str(seed), "--epochs", "3", "--lr", "1e-4", "--grad-accum", "8",
                    "--lora-r", "16", "--max-len", "2048", "--adapter-only"])
    print("Mean loss per epoch", validate(folder))
    tensors = load_file(str(folder/"adapter/adapter_model.safetensors"))
    if not all(torch.isfinite(v).all() for v in tensors.values()) or not any(
            "lora_B" in k and torch.count_nonzero(v) for k, v in tensors.items()):
        raise ValueError("invalid or inactive adapter")


def sample(path, jobs):
    folder = path.parent/"train"
    training_check(folder)
    sample_adapters(path, jobs, schedule(), {"sft": folder})


def sample_adapters(path, jobs, requests, folders, *, prompt_parts=None):
    """One engine, one active adapter per block. IDs follow folder insertion order."""
    from vllm import LLM, SamplingParams
    from vllm.lora.request import LoRARequest

    if path.exists():
        raise FileExistsError(path)
    plan = list(requests)
    model = LLM(model=weights(), dtype="bfloat16", max_model_len=2048, seed=0, enable_lora=True,
                max_lora_rank=16, max_cpu_loras=len(folders), generation_config="vllm")
    adapters = {a: LoRARequest(a, i, str((folder/"adapter").resolve()))
                for i, (a, folder) in enumerate(folders.items(), 1)}
    tok = model.get_tokenizer()

    def scored(pair):
        (p, meta), prefix, result = pair
        used = result.lora_request
        if (used.lora_int_id if used else 0) != meta["adapter_id"] or (used and used.lora_name != meta["arm"]):
            raise ValueError("adapter routing mismatch")
        out = result.outputs[0]
        text = prefix + out.text
        return dict(meta, tokens=len(out.token_ids), prompt_tokens=len(result.prompt_token_ids),
                    finish=out.finish_reason, text=text, **score(p.task, text))

    with path.open("x") as f, ThreadPoolExecutor(jobs) as pool:
        for j in range(0, len(plan), 32):
            batch = plan[j:j+32]
            arm = batch[0][1]["arm"]
            if any(m["arm"] != arm for p, m in batch):
                raise ValueError("mixed adapter block")
            parts = [prompt_parts(p, m) if prompt_parts else (messages(p.task), "") for p, m in batch]
            prompts = []
            for chat, prefix in parts:
                prompt = tok.apply_chat_template(chat, tokenize=False, add_generation_prompt=True,
                                                 enable_thinking=False)
                prompts.append(prompt + prefix if prefix else prompt)
            params = [SamplingParams(temperature=m["temperature"], top_p=1.0, top_k=-1,
                                     seed=m["sample_seed"], max_tokens=m["cap"]) for p, m in batch]
            outputs = model.generate(prompts, params, lora_request=None if arm == "base" else adapters[arm])
            for row in pool.map(scored, zip(batch, (prefix for _, prefix in parts), outputs, strict=True)):
                print(json.dumps(row), file=f, flush=True)


def check_one(job):
    return exp7d.check_one(job)


def compact(rtl):
    return re.sub(r"\s+", "", rtl)


def report(rows, checks):
    # Validate the entire schedule before selecting the primary subset.
    for row, check, (_, meta) in zip(rows, checks, schedule(), strict=True):
        if any(row.get(k) != v for k, v in meta.items()):
            raise ValueError("unexpected sample ordering or metadata")
        if any(row[k] != check[k] for k in ("key", "arm", "draw", "status")):
            raise ValueError("misaligned replay")
    train_hashes = {Candidate.from_text(p.task.example()).rtl_hash for p in training(CELL).values()}
    result = {}
    for split in SPLITS:
        subset = [(r, c) for r, c in zip(rows, checks) if r["split"] == split]
        plan = [(p, m) for p, m in schedule() if m["split"] == split]
        group = exp7b.analyze([r for r, c in subset], schedule=lambda: iter(plan), arms=ARMS)
        paired = group.pop("paired")
        if split == "fresh":
            paired["decision"] = ("inconclusive" if paired["decision"] == "inconclusive" else
                                  "supported" if paired["proof_delta"] >= .05 and paired["p_one_sided"] < .05
                                  else "not supported")
            result["primary"] = paired
        tasks = {p.key: p.task for p, m in plan}
        for arm in ARMS:
            part = [(r, c) for r, c in subset if r["arm"] == arm]
            stats = group[arm]["overall"]
            proofs = [r for r, c in part if r["reward"]]
            stats["seen_source"] = sum(r["rtl_hash"] in train_hashes for r in proofs)
            stats["same_template"] = sum(compact(extract_rtl(strip_thinking(r["text"]))) ==
                                         compact(tasks[r["key"]].example()) for r in proofs)
            stats["leading"] = {b: exp7b.summary([r for r, c in part if tasks[r["key"]].pattern[0] == b])
                                for b in "01" if any(w.pattern[0] == b for w in tasks.values())}
            stats["probes"] = {k: sum(bool(c.get(k)) for r, c in part)
                               for k in ("exact", "last_bit", "neighbors", "all_vectors")}
            for r, c in part:
                if r["reward"] and not (c["all_vectors"] and all(c["context"].values())):
                    raise ValueError("proof disagrees with simulation")
        result[split] = group
    return result


def verify(path, dest, jobs, *, schedule=schedule, report=report, checker=check_one):
    plan = list(zip(read(path), schedule(), strict=True))
    dest.mkdir(exist_ok=False)
    with (dest/"draws.jsonl").open("x") as f, (dest/"checks.jsonl").open("x") as g, ProcessPoolExecutor(jobs) as pool:
        for row, check in pool.map(checker, plan):
            print(json.dumps(row), file=f, flush=True)
            print(json.dumps(check), file=g, flush=True)
    data = report(read(dest/"draws.jsonl"), read(dest/"checks.jsonl"))
    (dest/"report.json").write_text(json.dumps(data, indent=2))
    return data


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["export", "train", "sample", "verify", "analyze"])
    ap.add_argument("path", type=Path)
    ap.add_argument("--dest", type=Path)
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()
    if args.mode == "sample":
        sample(args.path, args.jobs)
    elif args.mode == "train":
        train(args.path)
    elif args.mode == "export":
        export(args.path)
    elif args.mode == "verify":
        if not args.dest:
            ap.error("verify requires --dest")
        print(json.dumps(verify(args.path, args.dest, args.jobs), indent=2))
    else:
        print(json.dumps(report(read(args.path/"draws.jsonl"), read(args.path/"checks.jsonl")), indent=2))

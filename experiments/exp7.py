"""Frozen single-device Exp 7 sampling, pilot decision and paired analysis. No remote inference."""
import argparse
import json
import random
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

from gatedrtl.fsm import Detector, digest, fingerprint, messages, suite
from gatedrtl.rl.fsm import CELLS, GROUP, MAX_TOKENS, REVISION, score, training, weights

SEEDS = (1, 2, 3)
MANIFEST = "6e3c952dde15f67937adc1c1a96dba210f47f90dd630e349b8fa2b720d110eb2"


def specs(cell):
    if cell is None:
        return [r for r in suite() if r.split == "cal"]
    if cell not in CELLS:
        raise ValueError("invalid cell")
    protocol = cell.split("_")[0]
    return [r for r in suite() if (r.split == "test" and r.cell == cell)
            or r.cell == protocol + "_extra" or r.split == "transfer"]


def schedule(cell, arm, seed):
    if fingerprint() != MANIFEST:
        raise ValueError("benchmark drift")
    if cell is None:
        if arm != "pilot" or seed != 0:
            raise ValueError("calibration requires pilot seed 0")
    elif arm not in ("base", "grpo", "sft") or seed not in SEEDS:
        raise ValueError("invalid arm or seed")
    for p in specs(cell):
        for i in range(GROUP):
            yield p, dict(manifest=MANIFEST, revision=REVISION, arm=arm, seed=seed, key=p.key,
                          split=p.split, cell=p.cell, draw=i, cap=MAX_TOKENS, temperature=1.0,
                          sample_seed=int(digest([p.key, seed, i])[:8], 16) % (2**31))


def sample(cell, arm, seed, path, adapter, jobs):
    from vllm import LLM, SamplingParams
    from vllm.lora.request import LoRARequest

    plan = list(schedule(cell, arm, seed))
    if bool(adapter) != (arm in ("grpo", "sft")):
        raise ValueError("supply an adapter only for trained arms")
    if path.exists():
        raise FileExistsError(path)
    model = LLM(model=weights(), dtype="bfloat16", max_model_len=2048, seed=0,
                enable_lora=True, max_lora_rank=16, generation_config="vllm")
    lora = LoRARequest(arm, 1, str(adapter.resolve())) if adapter else None
    tok = model.get_tokenizer()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as f, ThreadPoolExecutor(jobs) as pool:
        for start in range(0, len(plan), 64):
            batch = plan[start:start+64]
            prompts = [tok.apply_chat_template(messages(p.task), tokenize=False, add_generation_prompt=True,
                                               enable_thinking=False) for p, _ in batch]
            params = [SamplingParams(temperature=m["temperature"], top_p=1.0, top_k=-1,
                                     seed=m["sample_seed"], max_tokens=MAX_TOKENS) for _, m in batch]
            outputs = model.generate(prompts, params, lora_request=lora)

            def scored(pair):
                (p, meta), result = pair
                out = result.outputs[0]
                return dict(meta, tokens=len(out.token_ids), finish=out.finish_reason, text=out.text,
                            **score(p.task, out.text))

            for row in pool.map(scored, zip(batch, outputs, strict=True)):
                print(json.dumps(row), file=f, flush=True)


def validate(rows, cell, arm, seed):
    expected = {(p.key, m["draw"]): m for p, m in schedule(cell, arm, seed)}
    for row in rows:
        meta = expected.pop((row["key"], row["draw"]), None)
        if not meta or any(row.get(k) != v for k, v in meta.items()):
            raise ValueError("unexpected, duplicate or mismatched draw")
        if row["status"] not in {"PROVEN", "FAIL", "REJECTED", "NO_CODE", "TIMEOUT", "UNKNOWN"}:
            raise ValueError("invalid status or infrastructure failure")
        if row["reward"] != int(row["status"] == "PROVEN") or not 0 <= row["tokens"] <= MAX_TOKENS:
            raise ValueError("inconsistent record")
        if row["finish"] not in {"stop", "length"}:
            raise ValueError("invalid finish reason")
    if expected:
        raise ValueError("incomplete sample")
    return rows


def describe(rows):
    counts = Counter(r["status"] for r in rows)
    groups = defaultdict(set)
    for r in rows:
        groups[r["key"], r["seed"]].add(r["reward"])
    total = len(rows)
    proven = counts["PROVEN"]
    tested = proven + counts["FAIL"]
    tokens = sum(r["tokens"] for r in rows)
    return dict(n=total, status=dict(counts), rate=proven/total,
                proven_given_decided=proven/tested if tested else None,
                mixed=sum(len(g) == 2 for g in groups.values()) / len(groups),
                solved=sum(1 in g for g in groups.values()) / len(groups),
                cutoffs=sum(r["finish"] == "length" for r in rows),
                unresolved=(counts["TIMEOUT"]+counts["UNKNOWN"])/total,
                distinct_proven=len({r["rtl_hash"] for r in rows if r["reward"]}),
                tokens=tokens, per_million_tokens=1e6*proven/tokens if tokens else None)


def training_report(folder, cell, seed):
    config = json.loads((folder / "study.json").read_text())
    args = json.loads((folder / "args.json").read_text())
    if config != dict(cell=cell, manifest=MANIFEST, mode="train") or args["seed"] != seed:
        raise ValueError("wrong training run")
    groups = defaultdict(list)
    rows = read(folder / "scores.jsonl")
    for r in rows:
        if r["reward"] != int(r["status"] == "PROVEN") or r["status"] == "ERROR":
            raise ValueError("invalid reward or tool error")
        groups[r["step"], r["key"]].append(r)
    if (Counter(step for step, _ in groups) != Counter({i: 2 for i in range(96)})
            or Counter(key for _, key in groups) != Counter({key: 2 for key in training(cell)})
            or any(len(g) != GROUP for g in groups.values())):
        raise ValueError("unexpected training coverage")
    windows = []
    for start in range(0, 96, 24):
        batch = [g for (step, _), g in groups.items() if start <= step < start + 24]
        window = [r for g in batch for r in g]
        windows.append(dict(start=start, status=dict(Counter(r["status"] for r in window)),
                            mixed=sum(len({r["reward"] for r in g}) == 2 for g in batch)/len(batch),
                            rate=mean(r["reward"] for r in window), tokens=sum(r["tokens"] for r in window)))
    return windows


def diagnostic(rows):
    tasks = {p.key: p.task for p in suite()}
    groups = defaultdict(list)
    for r in rows:
        t = tasks[r["key"]]
        if isinstance(t, Detector):
            p = t.pattern
            overlap = any(p[:i] == p[-i:] for i in range(1, len(p)))
            groups[f"first_{p[0]}"].append(r["reward"])
            groups[f"overlap_{overlap}"].append(r["reward"])
            groups[f"length_{len(p)}"].append(r["reward"])
            groups[f"seed_{r['seed']}"].append(r["reward"])
    return {k: {"n": len(v), "rate": mean(v)} for k, v in groups.items()}


def pilot(rows):
    validate(rows, None, "pilot", 0)
    stats = {c: describe([r for r in rows if r["cell"] == c]) for c in CELLS}
    eligible = [c for c, d in stats.items() if .15 <= d["rate"] <= .60 and d["mixed"] >= .5
                and d["unresolved"] <= .02]
    selected = min(eligible, key=lambda c: (-stats[c]["mixed"], abs(stats[c]["rate"]-.375), c), default=None)
    return dict(cells=stats, selected=selected, diagnostics={c: diagnostic([r for r in rows if r["cell"] == c])
                                                             for c in CELLS})


def paired(base, grpo, permutations=20000):
    # Swap the entire vector of draws and seeds together within each specification.
    by_spec = Counter()
    for sign, arm in [(-1, base), (1, grpo)]:
        for row in arm:
            by_spec[row["key"]] += sign * row["reward"]
    deltas = list(by_spec.values())
    observed = sum(deltas)
    rng = random.Random(702)
    ge = sum(sum(x if rng.getrandbits(1) else -x for x in deltas) >= observed for _ in range(permutations))
    per_seed = [mean(r["reward"] for r in grpo if r["seed"] == s)
                - mean(r["reward"] for r in base if r["seed"] == s) for s in SEEDS]
    p = (ge+1)/(permutations+1)
    unresolved = max(describe(rows)["unresolved"] for rows in (base, grpo))
    decision = ("inconclusive" if unresolved > .02 else "supported"
                if p < .05 and observed/len(base) >= .05 and min(per_seed) >= 0 else "not supported")
    return dict(n_specs=len(deltas), difference=observed/len(base), seed_differences=per_seed,
                p_one_sided=p, H7=decision)


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def analyze(folder, cell, sft=False):
    data = {}
    for arm in (["base", "grpo", "sft"] if sft else ["base", "grpo"]):
        data[arm] = [r for seed in SEEDS for r in validate(read(folder / f"{arm}_{seed}.jsonl"), cell, arm, seed)]
    report = {}
    for split in ("test", "extra", "transfer"):
        parts = {arm: [r for r in rows if r["split"] == split] for arm, rows in data.items()}
        report[split] = {arm: dict(describe(rows), diagnostics=diagnostic(rows)) for arm, rows in parts.items()}
        if split == "test":
            report[split]["primary"] = paired(parts["base"], parts["grpo"])
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["sample", "pilot", "analyze", "training"])
    ap.add_argument("path", type=Path)
    ap.add_argument("--cell", choices=CELLS)
    ap.add_argument("--arm", default="pilot")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--adapter", type=Path)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--sft", action="store_true")
    a = ap.parse_args()
    if a.mode == "sample":
        sample(a.cell, a.arm, a.seed, a.path, a.adapter, a.jobs)
    elif a.mode == "training":
        print(json.dumps(training_report(a.path, a.cell, a.seed), indent=2))
    elif a.mode == "pilot":
        print(json.dumps(pilot(read(a.path)), indent=2))
    else:
        if not a.cell:
            ap.error("analysis needs the selected --cell")
        print(json.dumps(analyze(a.path, a.cell, a.sft), indent=2))


if __name__ == "__main__":
    main()

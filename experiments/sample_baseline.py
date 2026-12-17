"""Model selection for Exp 3: one-shot improvement samples from an LLM, scored through every tier.

Each task's prompt is the reference design with no feedback (exactly the RL prompt); n samples per task at fixed
temperature. Reported per model: extracted (a design was found in the answer), compiles (lint OK), correct
(formal PROVEN / BOUNDED_PASS), undecided (formal UNKNOWN but strong simulation passes: e.g. optimized fir designs,
PUSH_LOG F22; never counted as correct), and correct-and-better (correct with a positive area reward). The base model for RL is chosen by the last two, not by
compile rate.

    python experiments/sample_baseline.py --model Qwen/Qwen3-4B --n 20 --out results/raw/select/qwen3_4b.jsonl
    (GATEDRTL_LLM_BASE_URL / _API_KEY point at the vLLM server, see docs/RL_HARNESS.md)
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gatedrtl.llm.client import Completion, make_client  # noqa: E402
from gatedrtl.llm.prompt import PROMPT_VERSION, build_messages  # noqa: E402
from gatedrtl.rl.reward_server import _score_one, _warm_ref  # noqa: E402
from gatedrtl.sweep import default_jobs  # noqa: E402
from gatedrtl.task import load_task  # noqa: E402

TASKS = ["popcount", "lzc", "rotl", "crc32", "mul", "fifo", "arbiter", "skid", "fir", "sort4"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tasks", default=",".join(TASKS))
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--max-tokens", type=int, default=3072)
    ap.add_argument("--objective", default="area")
    ap.add_argument("--concurrency", type=int, default=32)
    ap.add_argument("--jobs", type=int, default=0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--from-gen", action="store_true", help="score the completions saved in <out>.gen.jsonl")
    a = ap.parse_args()
    tasks = a.tasks.split(",")
    gen_path = Path(a.out + ".gen.jsonl")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    if a.from_gen:
        comps = [(r["task"], r["sample"], Completion(**r["completion"])) for r in map(json.loads, open(gen_path))]
    else:
        comps = generate(a, tasks)
        with open(gen_path, "w") as f:   # saved before scoring: a scoring failure never costs GPU time again
            for name, i, c in comps:
                f.write(json.dumps({"task": name, "sample": i, "completion": {k: v for k, v in vars(c).items()
                                                                               if k != "raw"}}) + "\n")
    score_and_report(a, tasks, comps)


def generate(a, tasks):
    client = make_client(a.model)
    reqs = []
    for name in tasks:
        t = load_task(name)
        msgs = build_messages(t, "formal", a.objective, t.reference_path.read_text(), None)
        reqs += [(name, i, msgs) for i in range(a.n)]

    def gen(r):
        name, i, msgs = r
        c = client.complete(msgs, temperature=a.temperature, max_tokens=a.max_tokens, seed=i)
        return name, i, c

    with ThreadPoolExecutor(a.concurrency) as tp:
        return list(tp.map(gen, reqs))


def _safe_score(item):
    try:
        return _score_one(item)
    except Exception as e:  # noqa: BLE001 - one broken evaluation must not discard the batch
        return {"reward": None, "stage": "error", "truth": "error", "extracted": None, "lint": None,
                "error": f"{type(e).__name__}: {e}"}


def score_and_report(a, tasks, comps):
    for name in tasks:   # references first, one at a time: parallel first-time evaluations race on a work dir
        _warm_ref([name, {}])
    items = [{"task": n, "gate": "formal", "objective": a.objective, "completion": c.text} for n, _, c in comps]
    with ProcessPoolExecutor(a.jobs or default_jobs()) as pp:
        scores = list(pp.map(_safe_score, items))
    by = defaultdict(list)
    with open(a.out, "w") as f:
        for (name, i, c), s in zip(comps, scores):
            row = {"model": c.model, "task": name, "sample": i, "prompt_version": PROMPT_VERSION,
                   "temperature": a.temperature, "finish_reason": c.finish_reason,
                   "tokens": {"prompt": c.prompt_tokens, "completion": c.completion_tokens},
                   "response": c.text, **s}
            f.write(json.dumps(row, default=str) + "\n")
            by[name].append(row)

    def rates(rows):
        n = len(rows)
        ext = sum(r["extracted"] for r in rows)
        ok = sum(r["lint"] == "OK" for r in rows)
        cor = sum(r["truth"] == "correct" for r in rows)
        und = sum(r["truth"] == "undecided" for r in rows)
        better = sum(r["truth"] == "correct" and (r["reward"] or 0) > 0.005 for r in rows)
        return n, ext, ok, cor, und, better

    lines = [f"# Model selection: {a.model}", "",
             f"{a.n} samples per task, temperature {a.temperature}, max {a.max_tokens} tokens, prompt {PROMPT_VERSION}, "
             "formal-gated scoring; correct = formal PROVEN/BOUNDED_PASS; undecided = formal UNKNOWN with strong sim "
             "passing (not counted as correct).", "",
             "| task | n | extracted | compiles | correct | undecided | correct & better | mean completion tokens |",
             "|---|---|---|---|---|---|---|---|"]
    allrows = []
    for name in tasks:
        rows = by[name]
        allrows += rows
        n, ext, ok, cor, und, better = rates(rows)
        toks = sum(r["tokens"]["completion"] for r in rows) / max(1, n)
        lines.append(f"| {name} | {n} | {ext} | {ok} | {cor} | {und} | {better} | {toks:.0f} |")
    n, ext, ok, cor, und, better = rates(allrows)
    lines.append(f"| **all** | {n} | {ext / n:.2f} | {ok / n:.2f} | {cor / n:.2f} | {und / n:.2f} | {better / n:.2f} | |")
    errs = sum(r["truth"] == "error" for r in allrows)
    lines += ["", f"Scoring errors (evaluation crashed; counted in n, never as correct): {errs}."]
    text = "\n".join(lines) + "\n"
    Path(a.out).with_suffix(".md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()

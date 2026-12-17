"""Exp 5 control data, step 2: the SFT set of the "Exp 3f-style" control, from the mutation search's verified
improvements of the train problems (experiments/search_control.py). Same row format as experiments/ei_data.py
(problem_messages(problem) + one assistant turn, plus meta), so ``train_sft --thinking`` consumes it unchanged.

The search has no reasoning, so the assistant turn is an empty think block, one neutral sentence and the design:

    <think>\\n\\n</think>\\n\\n{EXPLANATION}\\n\\n```systemverilog\\n...\\n```

With ``train_sft --thinking`` the prompt ends at ``<|im_start|>assistant\\n`` (Qwen3's template with
enable_thinking=True adds no think block) and the target is the completion as the model would emit it: EI targets
are raw vLLM completions that start with ``<think>\\n``. The empty block is exactly what Qwen3's template inserts
with enable_thinking=False, i.e. the model's own format for an answer without reasoning. ``--no-think-block``
drops it (for training without --thinking).

Selection as in ei_data.py: one row per distinct design (rtl hash) per problem, at most --cap per problem, largest
gain first (then the shorter design). ``--match-count EI_DATA`` subsamples to the same number of rows as that EI SFT
file: round-robin over problems by rank (every problem's best first), the last partial round chosen at random
(--seed), so the per-problem balance stays as even as the data allows.

    python experiments/control_sft_data.py results/raw/exp5_ctrl/s0/improvements*.jsonl \
        --match-count runs/ei_s1/data_r2.jsonl --out runs/ctrl_s1/data.jsonl
"""

from __future__ import annotations

import argparse
import collections
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gatedrtl.problems import MIN_STEP, problem_messages  # noqa: E402

EXPLANATION = ("This version restructures the logic to reduce the area-delay product while keeping the same "
               "behavior and interface.")
THINK_BLOCK = "<think>\n\n</think>\n\n"


def answer(rtl: str, think_block: bool = True) -> str:
    return (THINK_BLOCK if think_block else "") + f"{EXPLANATION}\n\n```systemverilog\n{rtl.rstrip()}\n```"


def select(imps: list[dict], probs: dict[str, dict], cap: int) -> dict[str, list[dict]]:
    """problem id -> its improvements, best first, one per rtl hash, at most cap. Train problems only."""
    by = collections.defaultdict(dict)
    for r in imps:
        p = probs.get(r["problem_id"])
        if not (p and p["split"] == "train" and r.get("rtl_hash") and (r.get("gain") or 0) >= MIN_STEP):
            continue
        old = by[r["problem_id"]].get(r["rtl_hash"])
        if old is None or (r["gain"], -len(r["rtl"])) > (old["gain"], -len(old["rtl"])):
            by[r["problem_id"]][r["rtl_hash"]] = r
    return {pid: sorted(d.values(), key=lambda r: (-r["gain"], len(r["rtl"]), r["rtl_hash"]))[:cap]
            for pid, d in sorted(by.items())}


def subsample(chosen: dict[str, list[dict]], n: int, seed: int) -> dict[str, list[dict]]:
    """At most n rows: whole rounds of rank 0, 1, ... across problems, the last partial round at random."""
    rng = random.Random(f"control_sft_data:{seed}")
    out = {pid: [] for pid in chosen}
    for k in range(max((len(v) for v in chosen.values()), default=0)):
        layer = [pid for pid in chosen if len(chosen[pid]) > k]
        left = n - sum(map(len, out.values()))
        if left <= 0:
            break
        if len(layer) > left:
            layer = sorted(rng.sample(layer, left))
        for pid in layer:
            out[pid].append(chosen[pid][k])
    return {pid: v for pid, v in out.items() if v}


def rows(chosen: dict[str, list[dict]], probs: dict[str, dict], think_block: bool = True) -> list[dict]:
    return [{"messages": problem_messages(probs[pid]) + [{"role": "assistant",
                                                          "content": answer(r["rtl"], think_block)}],
             "meta": {"task": probs[pid]["task"], "problem_id": pid, "rtl_hash": r["rtl_hash"], "gain": r["gain"],
                      "latency": r.get("latency"), "label": "search_control", "search_seed": r.get("seed"),
                      "gen": r.get("gen")}}
            for pid in sorted(chosen) for r in chosen[pid]]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("improvements", nargs="+", help="search_control improvements*.jsonl files")
    ap.add_argument("--problems", default="problems/v2/visible.jsonl")
    ap.add_argument("--cap", type=int, default=4, help="examples per problem")
    ap.add_argument("--match-count", default=None, help="an EI SFT data file: subsample to its row count")
    ap.add_argument("--seed", type=int, default=0, help="for the --match-count subsample")
    ap.add_argument("--no-think-block", action="store_true", help="omit the empty <think></think> prefix")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    probs = {p["problem_id"]: p for p in map(json.loads, open(a.problems, encoding="utf-8"))}
    imps = [json.loads(x) for f in a.improvements for x in open(f, encoding="utf-8") if x.strip()]
    chosen = select(imps, probs, a.cap)
    avail = sum(map(len, chosen.values()))
    if a.match_count:
        n = sum(1 for x in open(a.match_count, encoding="utf-8") if x.strip())
        if avail < n:
            print(f"[control_sft] WARNING: only {avail} examples available, fewer than the {n} in {a.match_count}",
                  flush=True)
        chosen = subsample(chosen, n, a.seed)
    out = rows(chosen, probs, not a.no_think_block)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(r) + "\n" for r in out)
    print(f"[control_sft] {len(imps)} improvements -> {avail} after dedupe/cap -> {len(out)} examples from "
          f"{len(chosen)} problems", flush=True)


if __name__ == "__main__":
    main()

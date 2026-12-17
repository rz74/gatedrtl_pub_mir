"""Export a supervised warm-start dataset for Exp 3 from logged search runs.

An example is a (parent -> child) step from any search lineage where both designs are ground-truth correct
(formal PROVEN / BOUNDED_PASS) and the child scores strictly better under the PPA objective. The prompt is exactly
what an LLM proposer sees (``gatedrtl.llm.prompt.build_messages`` with the formal gate and the parent's evaluation);
the target answer is the child design in one code block. Incorrect designs never appear as targets, so the dataset
cannot teach the loopholes that weak gates reward.

Tasks used for warm-start must be held out of any evaluation that claims generalization; ``--holdout`` drops them
(and the output records which tasks each example came from).

    python experiments/export_sft.py --out build/sft/warmstart.jsonl --holdout arbiter,skid
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gatedrtl.llm.prompt import PROMPT_VERSION, build_messages  # noqa: E402
from gatedrtl.task import load_task  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pattern", default="results/raw/exp1_v2/*.jsonl")
    ap.add_argument("--out", required=True)
    ap.add_argument("--holdout", default="", help="comma-separated tasks to exclude")
    ap.add_argument("--min-gain", type=float, default=0.005, help="minimum reward improvement child over parent")
    ap.add_argument("--max-per-task", type=int, default=2000)
    ap.add_argument("--cross", action="store_true", help="pair correct designs across lineages, not only "
                    "parent -> child (more examples; prompts then show designs the search never actually mutated)")
    a = ap.parse_args()
    holdout = {t for t in a.holdout.split(",") if t}

    designs = {}   # (task, rtl_hash) -> row of a correct design with a PPA score
    edges = []
    for f in sorted(glob.glob(str(ROOT / a.pattern))):
        for line in open(f):
            r = json.loads(line)
            if r.get("kind") not in ("seed", "child") or r["task"] in holdout:
                continue
            if r.get("truth") == "correct" and r["reward"].get("stage") == "ppa":
                designs.setdefault((r["task"], r["rtl_hash"]), r)
                if r.get("parent_hash"):
                    edges.append((r["task"], r["parent_hash"], r["rtl_hash"]))
    if a.cross:
        # pair across lineages: every correct design with every strictly better one of the same task, sampled
        import random
        rng = random.Random(0)
        by_task = {}
        for (task, h), r in designs.items():
            by_task.setdefault(task, []).append((r["reward"]["total"], h))
        edges = []
        for task, xs in sorted(by_task.items()):
            pairs = [(task, ph, ch) for pr, ph in xs for cr, ch in xs if cr - pr >= a.min_gain]
            edges += rng.sample(pairs, min(len(pairs), a.max_per_task))
    seen, per_task, n_skipped = set(), Counter(), Counter()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    tasks = {}
    with open(a.out, "w") as out:
        for task, ph, ch in edges:
            p, c = designs.get((task, ph)), designs.get((task, ch))
            if p is None or c is None or (task, ph, ch) in seen:
                continue
            seen.add((task, ph, ch))
            gain = c["reward"]["total"] - p["reward"]["total"]
            if gain < a.min_gain:
                n_skipped["no gain"] += 1
                continue
            if per_task[task] >= a.max_per_task:
                n_skipped["task cap"] += 1
                continue
            t = tasks.setdefault(task, load_task(task))
            psrc = next(iter(p["rtl"].values()))
            csrc = next(iter(c["rtl"].values()))
            fb = {"formal": {"status": p["formal"]}, "ppa": {k: v for k, v in (p.get("synth") or {}).items()
                                                            if k in ("area_um2", "cells", "wns_ns")},
                  "reward": round(p["reward"]["total"], 4)}
            msgs = build_messages(t, "formal", p.get("objective", "area"), psrc, fb)
            msgs.append({"role": "assistant", "content": f"```systemverilog\n{csrc.rstrip()}\n```"})
            out.write(json.dumps({"messages": msgs, "meta": {
                "task": task, "parent_hash": ph, "child_hash": ch, "gain": gain, "parent_reward": p["reward"]["total"],
                "child_reward": c["reward"]["total"], "prompt_version": PROMPT_VERSION}}) + "\n")
            per_task[task] += 1
    print(f"wrote {sum(per_task.values())} examples to {a.out}: {dict(per_task)}; skipped {dict(n_skipped)}; "
          f"held out {sorted(holdout)}")


if __name__ == "__main__":
    main()

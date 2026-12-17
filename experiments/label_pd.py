"""Exp 2 pool construction: place-and-route every formally correct candidate with a distinct synthesized netlist.

Sources: sweep records (architecture families) and evolve logs (search children). Candidates are deduplicated by
RTL hash and then by synthesized-netlist hash (identical netlists give identical PD results, so they add no
information and a real pipeline would not re-run PD for them). Output records have the same format as sweep
records, so `replay_pd.py` can read them.

    python experiments/label_pd.py results/raw/exp1_pilot/*.jsonl results/raw/sweep_*_v1.jsonl \
        --out results/raw/pdpool_v1.jsonl --max-per-task 40
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gatedrtl.candidate import Candidate  # noqa: E402
from gatedrtl.evaluate import evaluate  # noqa: E402
from gatedrtl.optimizers.evolve import ground_truth  # noqa: E402
from gatedrtl.sweep import default_jobs  # noqa: E402
from gatedrtl.task import load_task  # noqa: E402

TIERS = ["lint", "sim", "formal", "synth"]


def collect(paths):
    """task -> {rtl_hash: Candidate} for formally correct candidates."""
    out = defaultdict(dict)
    for p in paths:
        for line in open(p):
            r = json.loads(line)
            if r.get("kind") == "child" or r.get("kind") == "seed":       # evolve rows carry the RTL text
                if r["truth"] != "correct" or r["formal"] not in ("PROVEN", "BOUNDED_PASS"):
                    continue
                name, text = next(iter(r["rtl"].items()))
                out[r["task"]][r["rtl_hash"]] = Candidate.from_text(text, name=name, **{
                    "family": r["meta"].get("family"), "source": Path(p).name})
            elif "tiers" in r and ground_truth(r) == "correct":
                fam, knobs = r["meta"].get("family"), r["meta"].get("knobs") or {}
                out[r["task"]].setdefault(r["rtl_hash"], ("sweep", fam, knobs))
    return out


def _job(args):
    task_name, cand = args
    task = load_task(task_name)
    rec = evaluate(task, cand, tiers=TIERS)
    nh = rec["tiers"].get("synth", {}).get("netlist_hash")
    return task_name, cand, rec, nh


def _job_pd(args):
    task_name, cand = args
    return evaluate(load_task(task_name), cand, tiers=TIERS + ["pd"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-per-task", type=int, default=40)
    ap.add_argument("--jobs", type=int, default=0)
    a = ap.parse_args()
    from gatedrtl.variants import enumerate_variants
    pools = collect(a.paths)
    jobs = []
    for task_name, cands in pools.items():
        task = load_task(task_name)
        sweep_lookup = {c.rtl_hash: c for c in enumerate_variants(task)}
        resolved = [c if isinstance(c, Candidate) else sweep_lookup.get(h) for h, c in cands.items()]
        resolved = [c for c in resolved if c is not None]
        random.Random(task_name).shuffle(resolved)
        jobs += [(task_name, c) for c in resolved]
    n = a.jobs or default_jobs()
    print(f"[label] {len(jobs)} formally correct candidates across {len(pools)} tasks", flush=True)
    # pass 1: synth (mostly cached) to get netlist hashes; pick unique netlists, capped per task
    chosen, seen, per_task = [], set(), defaultdict(int)
    with ProcessPoolExecutor(max_workers=n) as pool:
        for fut in as_completed([pool.submit(_job, j) for j in jobs]):
            task_name, cand, rec, nh = fut.result()
            if nh is None or (task_name, nh) in seen or per_task[task_name] >= a.max_per_task:
                continue
            seen.add((task_name, nh))
            per_task[task_name] += 1
            chosen.append((task_name, cand))
    print(f"[label] {len(chosen)} unique netlists to place and route: {dict(per_task)}", flush=True)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=n) as pool, open(out, "a") as fo:
        futs = [pool.submit(_job_pd, j) for j in chosen]
        for i, fut in enumerate(as_completed(futs), 1):
            rec = fut.result()
            fo.write(json.dumps(rec, default=str) + "\n")
            fo.flush()
            print(f"[label] {i}/{len(chosen)} {rec['task']} pd={rec['tiers'].get('pd', {}).get('status')}", flush=True)


if __name__ == "__main__":
    main()

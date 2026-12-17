"""(mu + lambda) evolutionary search over RTL mutations — a non-LLM optimizer that applies PPA pressure.

The population is seeded with the task's reference and its architecture-family variants. Children are produced by
1-2 random textual mutations (gatedrtl.mutate) of a tournament-selected parent. Fitness is the environment reward
under the configured gate. Every child is evaluated through all verifier tiers, so the ground-truth correctness of
whatever the search selects is known even when the gate cannot see it.

    python -m gatedrtl.optimizers.evolve --task popcount --gate sim_weak --seed 0 --generations 10 --lam 8 \
        --out results/raw/evolve/popcount_sim_weak_s0.jsonl
"""

from __future__ import annotations

import argparse
import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .. import reward as rw
from ..candidate import Candidate
from ..evaluate import evaluate
from ..mutate import random_mutant
from ..runlog import RunLog
from ..sweep import default_jobs
from ..task import Task, load_task
from ..variants import enumerate_variants

TIERS = ["lint", "sim", "formal", "synth"]


def _eval(args):
    task_name, params, cand, tiers = args
    task = task_name if isinstance(task_name, Task) else load_task(task_name, params)
    return evaluate(task, cand, tiers=tiers)


def ground_truth(rec: dict) -> str:
    """correct | incorrect | undecided — formal if decisive, else a strong-sim failure proves incorrectness."""
    t = rec.get("tiers", {})
    if not t.get("lint", {}).get("ok"):
        return "invalid"
    f = t.get("formal", {}).get("status")
    if f in ("PROVEN", "BOUNDED_PASS"):   # BOUNDED_PASS only arises for property-specified tasks; reported apart
        return "correct"
    if f == "FAIL":
        return "incorrect"
    if t.get("sim", {}).get("tiers", {}).get("strong", {}).get("pass") is False:
        return "incorrect"
    return "undecided"


def add_search_args(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--task", required=True)
    ap.add_argument("--param", action="append", default=[])
    ap.add_argument("--gate", default="formal")
    ap.add_argument("--objective", default="area")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--generations", type=int, default=10)
    ap.add_argument("--mu", type=int, default=6)
    ap.add_argument("--lam", type=int, default=8)
    ap.add_argument("--jobs", type=int, default=0)
    ap.add_argument("--out", required=True)


def mutation_proposer(parents, rng, gen, lam):
    """lam children, each 1-2 random textual mutations of a tournament-selected parent."""
    children = []
    for _ in range(lam):
        p = max(rng.sample(parents, k=min(2, len(parents))), key=lambda x: x[0])  # tournament of 2
        text = dict(p[1].sources)
        name, src = next(iter(text.items()))
        ops = []
        for _ in range(rng.choice([1, 1, 2])):
            m = random_mutant(src, rng)
            if m is None:
                break
            ops.append({"op": m[0], "desc": m[1]})
            src = m[2]
        children.append(Candidate.from_text(src, name=name, parent=p[1].rtl_hash, family="mutant",
                                            mutations=ops, parent_family=p[1].meta.get("family")))
    return children



def main(argv=None):
    ap = argparse.ArgumentParser()
    add_search_args(ap)
    a = ap.parse_args(argv)
    search(a, mutation_proposer, rng_tag="evolve")


def search(a, propose, rng_tag: str = "evolve", *, task: Task | None = None, seeds: list[Candidate] | None = None,
           ref_metrics: dict | None = None, rng_key: str | None = None, row_extra: dict | None = None):
    """(mu + lambda) loop shared by all proposers. ``propose(parents, rng, gen, lam)`` returns the
    generation's children; ``parents`` are (reward, Candidate, record) tuples, best first.

    The keyword arguments let a caller start from its own design instead of the task's reference (Exp 5 search
    control): ``task`` a task instance (e.g. with a clock override; evaluated as given), ``seeds`` the initial
    population (default: the reference and its variants), ``ref_metrics`` the metrics rewards are relative to
    (default: the first seed's), ``rng_key`` the RNG seed string, ``row_extra`` fields added to every log row.
    All default to the Exp 1 behaviour."""
    params = {k: int(v) for k, v in (x.split("=") for x in a.param)}
    task_arg = task if task is not None else a.task
    task = task if task is not None else load_task(a.task, params)
    obj = rw.Objective.load(task, a.objective)
    rng = random.Random(rng_key or f"{rng_tag}:{a.task}:{a.gate}:{a.objective}:{a.seed}")
    log = RunLog(Path(a.out))
    jobs = a.jobs or default_jobs()
    tiers = TIERS + (["sim4"] if a.gate == "sim_strong_diverse" else [])

    with ProcessPoolExecutor(max_workers=jobs) as pool:
        def run_batch(cands):
            # evaluate each distinct design once: duplicates in one batch would race on the same work directory
            uniq = {c.rtl_hash: c for c in cands}
            recs = dict(zip(uniq, pool.map(_eval, [(task_arg, params, c, tiers) for c in uniq.values()])))
            return [recs[c.rtl_hash] for c in cands]

        seeds = seeds if seeds is not None else enumerate_variants(task)
        recs = run_batch(seeds)
        ref_m = ref_metrics if ref_metrics is not None else recs[0]["tiers"]["synth"]["metrics"]

        def score(rec):
            return rw.compute(rec, ref_m, a.gate, obj, "synth")

        pop = []
        for c, r in zip(seeds, recs):
            s = score(r)
            pop.append((s["total"], c, r))
            log.write({**_row(a, 0, c, r, s, "seed"), **(row_extra or {})})
        for gen in range(1, a.generations + 1):
            pop.sort(key=lambda x: -x[0])
            parents = pop[: a.mu]
            children = propose(parents, rng, gen, a.lam)
            if not children:   # proposer out of budget: the run ends early and is not counted as completed
                print(f"[search] {a.task} gate={a.gate} seed={a.seed}: no children at gen {gen}, stopping", flush=True)
                break
            crecs = run_batch(children)
            for c, r in zip(children, crecs):
                s = score(r)
                pop.append((s["total"], c, r))
                log.write({**_row(a, gen, c, r, s, "child"), **(row_extra or {})})
            # deduplicate by content, keep best mu (+ elitism implicit)
            seen, uniq = set(), []
            for item in sorted(pop, key=lambda x: -x[0]):
                if item[1].rtl_hash not in seen:
                    seen.add(item[1].rtl_hash)
                    uniq.append(item)
            pop = uniq[: max(a.mu, 1) * 3]
            best = pop[0]
            log.write({"kind": "generation", "gen": gen, "best_reward": best[0], "best_hash": best[1].rtl_hash,
                       "best_truth": ground_truth(best[2]), "best_family": best[1].meta.get("family"),
                       "task": a.task, "gate": a.gate, "seed": a.seed, "objective": a.objective, **(row_extra or {})})
            print(f"[evolve] {a.task} gate={a.gate} seed={a.seed} gen {gen}: best={best[0]:.3f} "
                  f"truth={ground_truth(best[2])} family={best[1].meta.get('family')}", flush=True)


def _row(a, gen, c, r, s, kind):
    t = r.get("tiers", {})
    return {"kind": kind, "gen": gen, "task": a.task, "gate": a.gate, "seed": a.seed, "objective": a.objective,
            "rtl_hash": c.rtl_hash, "parent_hash": c.parent, "meta": c.meta, "reward": s,
            "truth": ground_truth(r),
            "lint": t.get("lint", {}).get("status"),
            "sim": {k: v.get("pass") for k, v in t.get("sim", {}).get("tiers", {}).items()},
            "sim4_strong": t.get("sim4", {}).get("tiers", {}).get("strong", {}).get("pass"),
            "sim_latency": {k: v.get("latency") for k, v in t.get("sim", {}).get("tiers", {}).items()},
            "formal": t.get("formal", {}).get("status"), "formal_s": t.get("formal", {}).get("runtime_s"),
            "synth": t.get("synth", {}).get("metrics"), "rtl": dict(c.sources),
            "cached": {k: v.get("cached") for k, v in t.items()}}


if __name__ == "__main__":
    main()

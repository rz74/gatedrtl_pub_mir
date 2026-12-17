"""Exp 5 control data, step 1: the Exp 1 mutation search (gatedrtl.optimizers.evolve) run from each TRAIN problem's
start design, so an "Exp 3f-style" model can be fine-tuned on the search's verified improvements instead of its own
samples (experiments/control_sft_data.py builds the SFT set). Eval problems are searched only with --split eval, for
the descriptive Exp 5 `evolve` arm (the search itself on each eval start, never used as training data).

Per problem: the instance task (params and clock of the problem), the start design as the only seed (not the task's
reference or variants: those may be the hidden lineage's better designs), objective and gate of the problem (adp,
formal), rewards relative to the problem's start metrics, a fixed budget of evaluated children, seeded per problem.
Every evaluated candidate is logged (<out>/<problem_id>.jsonl, evolve's row format plus ``problem_id``). An
improvement is a candidate that passes ``experiments/problem_sampling.score`` (formal PROVEN, synth ok, log adp gain
>= MIN_STEP over start_metrics); score() re-runs on cached tier results, so the definition is exactly B0/EI's.

    python experiments/search_control.py --evals 400 --seed 0 --jobs 3 --out results/raw/exp5_ctrl/s0
    # -> <out>/<problem_id>.jsonl (every candidate), <out>/improvements.jsonl (verified improvements)

Long runs can be split across processes with --shard i/n (each writes its own improvements_<i>of<n>.jsonl).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from experiments.problem_sampling import load_problems, problem_task  # noqa: E402
from gatedrtl import reward as rw  # noqa: E402
from gatedrtl.problems import MIN_STEP  # noqa: E402


def search_args(p: dict, evals: int, lam: int, mu: int, seed: int, jobs: int, out: Path) -> argparse.Namespace:
    """The evolve CLI namespace for one problem; the budget is ``evals`` children (generations x lam)."""
    return argparse.Namespace(task=p["task"], param=[f"{k}={v}" for k, v in sorted(p["params"].items())],
                              gate=p["gate"], objective=p["objective"], seed=seed,
                              generations=max(1, math.ceil(evals / lam)), mu=mu, lam=lam, jobs=jobs, out=str(out))


def rng_key(p: dict, seed: int) -> str:
    return f"search_control:{p['problem_id']}:{p['gate']}:{p['objective']}:{seed}"


def gain_vs_start(metrics: dict | None, start_metrics: dict) -> float | None:
    """log(start adp / candidate adp), as problem_sampling.score computes it; None without a valid adp."""
    if not metrics:
        return None
    m, s = rw.derived(metrics), rw.derived(start_metrics)
    if (m.get("adp") or 0) > 0 and (s.get("adp") or 0) > 0:
        return math.log(s["adp"] / m["adp"])
    return None


def candidate_success(row: dict, p: dict) -> tuple[bool, float | None]:
    """Pre-check of the success definition on a logged evolve row (formal PROVEN, gain >= MIN_STEP)."""
    g = gain_vs_start(row.get("synth"), p["start_metrics"])
    return row.get("formal") == "PROVEN" and g is not None and g >= MIN_STEP, g


def answer_for(rtl: str) -> str:
    return f"```systemverilog\n{rtl.rstrip()}\n```\n"


def collect(p: dict, rows: list[dict], confirm=None) -> list[dict]:
    """Verified improvements among one problem's logged candidates, one per rtl hash. ``confirm(item) -> dict`` is
    problem_sampling.score (re-evaluates from the tier cache); None skips confirmation (tests)."""
    out, seen = [], set()
    for r in rows:
        if r.get("kind") not in ("seed", "child") or r["rtl_hash"] in seen:
            continue
        ok, g = candidate_success(r, p)
        if not ok:
            continue
        seen.add(r["rtl_hash"])
        rtl = next(iter(r["rtl"].values()))
        s = confirm({"problem": p, "answer": answer_for(rtl)}) if confirm else {"success": True, "gain": g}
        if not s.get("success"):
            print(f"[ctrl] {p['problem_id']} {r['rtl_hash'][:10]}: pre-check passed but score() did not: "
                  f"{s.get('status')} gain={s.get('gain')}", flush=True)
            continue
        out.append({"problem_id": p["problem_id"], "task": p["task"], "split": p["split"], "rtl_hash": r["rtl_hash"],
                    "gain": s["gain"], "latency": s.get("latency"), "gen": r["gen"],
                    "mutations": (r.get("meta") or {}).get("mutations"), "seed": r["seed"], "rtl": rtl})
    return out


def read_rows(path: Path) -> list[dict]:
    return [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()] if path.exists() else []


def run_problem(p: dict, a) -> dict:
    from experiments.problem_sampling import score
    from gatedrtl.candidate import Candidate
    from gatedrtl.optimizers.evolve import mutation_proposer, search
    from gatedrtl.runlog import RunLog

    path = Path(a.out) / f"{p['problem_id']}.jsonl"
    rows = read_rows(path)
    done = next((r for r in rows if r.get("kind") == "done"), None)
    if done and done.get("evals") == a.evals and done.get("seed") == a.seed:
        print(f"[ctrl] {p['problem_id']}: already done, skipping search", flush=True)
    else:
        path.unlink(missing_ok=True)   # RunLog appends: a partial log is redone from scratch
        task = problem_task(p)
        start = Candidate.from_text(p["start_rtl"], name=task.reference_path.name, family="start")
        t0 = time.monotonic()
        search(search_args(p, a.evals, a.lam, a.mu, a.seed, a.jobs, path), mutation_proposer, task=task,
               seeds=[start], ref_metrics=p["start_metrics"], rng_key=rng_key(p, a.seed),
               row_extra={"problem_id": p["problem_id"]})
        rows = read_rows(path)
        n_child = sum(r.get("kind") == "child" for r in rows)
        done = {"kind": "done", "problem_id": p["problem_id"], "evals": a.evals, "seed": a.seed, "children": n_child,
                "distinct": len({r["rtl_hash"] for r in rows if r.get("kind") == "child"}),
                "wall_s": round(time.monotonic() - t0, 1), "jobs": a.jobs}
        RunLog(path).write(done)
    imps = collect(p, rows, confirm=score)
    print(f"[ctrl] {p['problem_id']}: {done['children']} children ({done['distinct']} distinct) in {done['wall_s']} s, "
          f"{len(imps)} verified improvements, best gain "
          f"{max((i['gain'] for i in imps), default=float('nan')):.3f}", flush=True)
    return {"done": done, "improvements": imps}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--problems", default="problems/v2/visible.jsonl")
    ap.add_argument("--problem", action="append", default=[], help="only these problem ids (default: all of --split)")
    ap.add_argument("--evals", type=int, default=400, help="children evaluated per problem (rounded up to lam)")
    ap.add_argument("--lam", type=int, default=8)
    ap.add_argument("--mu", type=int, default=6)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--shard", default="0/1", help="i/n: this process searches every n-th problem from i")
    ap.add_argument("--split", choices=("train", "eval"), default="train",
                    help="train: control SFT data; eval: the descriptive evolve arm (never training data)")
    ap.add_argument("--out", required=True, help="output directory")
    a = ap.parse_args(argv)
    probs = load_problems(a.problems, a.split)
    assert all(p["split"] == a.split for p in probs)
    if a.problem:
        probs = [p for p in probs if p["problem_id"] in set(a.problem)]
    i, n = map(int, a.shard.split("/"))
    probs = probs[i::n]
    Path(a.out).mkdir(parents=True, exist_ok=True)
    name = "improvements.jsonl" if n == 1 else f"improvements_{i}of{n}.jsonl"
    summ = []
    with open(Path(a.out) / name, "w", encoding="utf-8", newline="\n") as f:
        for p in probs:
            res = run_problem(p, a)
            f.writelines(json.dumps(x) + "\n" for x in res["improvements"])
            f.flush()
            summ.append({**res["done"], "improvements": len(res["improvements"])})
    print(json.dumps({"problems": len(summ), "improvements": sum(s["improvements"] for s in summ),
                      "with_improvement": sum(s["improvements"] > 0 for s in summ),
                      "wall_s": sum(s["wall_s"] for s in summ)}), flush=True)


if __name__ == "__main__":
    main()

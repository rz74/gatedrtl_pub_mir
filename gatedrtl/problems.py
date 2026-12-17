"""Problem set built from design lineages (Exp 5 problem set, docs/PLAN.md).

A lineage (``tasks/<task>/lineage/<name>/lineage.yaml``) records how we made a design and how we improved it: an
ordered chain of nodes from our first design to the one we optimized ourselves, each with its RTL file, author,
date, the change made and why. One problem per (lineage, instance): the trainee sees the spec, the instance
parameters, and one *middle* node of the chain as the current design, with that design's own PPA. Everything else
(the chain, the notes, our first and our best design and their metrics) is hidden: it goes to a separate file that
only analysis code reads.

    python -m gatedrtl.problems check                       # schema and files, no EDA
    python -m gatedrtl.problems build --out problems/v1 --jobs 4

``build`` evaluates every node of every instance through lint, sim, formal and synth, and keeps an instance only if
every node is formally correct and the chain improves at every step by the lineage's objective. The start node is
the interior node whose progress over the first design is closest to half the progress of the last one.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import yaml

from . import reward as rw
from .candidate import Candidate
from .env import _ppa_view
from .evaluate import evaluate
from .llm.prompt import build_messages
from .task import TASKS_DIR, Task, load_task
from .variants import set_param_defaults

PROBLEM_PROMPT_VERSION = "p1"   # bump on any change to problem_messages or the visible record
TIERS = ["lint", "sim", "formal", "synth"]
GATE = "formal"
MIN_STEP = 0.02       # each node must beat its parent by at least this much progress (log ratio)
MIN_HEADROOM = 0.05   # the last node must beat the start node by at least this much
SPLITS = ("train", "eval")
VISIBLE_KEYS = ("problem_id", "task", "params", "clock_period_ns", "objective", "gate", "split", "start_rtl",
                "start_ppa", "start_metrics", "prompt_version")
NODE_KEYS = {"id", "file", "parent", "date", "made_by", "change", "why"}


@dataclasses.dataclass
class Lineage:
    id: str
    task: str
    objective: str
    nodes: list[dict]
    instances: list[dict]
    root: Path

    def rtl(self, node: dict, params: dict) -> str:
        text = (self.root / node["file"]).read_text().replace("\r\n", "\n")
        return set_param_defaults(text, params) if params else text


def load_lineage(path: str | Path) -> Lineage:
    path = Path(path)
    d = yaml.safe_load(path.read_text())
    return Lineage(id=d["id"], task=d["task"], objective=d["objective"], nodes=d["nodes"],
                   instances=d["instances"], root=path.parent)


def find_lineages(tasks_dir: Path = TASKS_DIR) -> list[Path]:
    return sorted(tasks_dir.glob("*/lineage/*/lineage.yaml"))


def check(lin: Lineage) -> list[str]:
    """Static checks (no EDA). Returns a list of problems; empty means OK."""
    errs = []
    ids = [n.get("id") for n in lin.nodes]
    if len(lin.nodes) < 3:
        errs.append("a lineage needs at least 3 nodes (first, a middle one, our best)")
    if len(set(ids)) != len(ids):
        errs.append("duplicate node ids")
    for i, n in enumerate(lin.nodes):
        if set(n) != NODE_KEYS:
            errs.append(f"{n.get('id')}: keys {sorted(set(n) ^ NODE_KEYS)} missing or unexpected")
        want_parent = ids[i - 1] if i else None
        if n.get("parent") != want_parent:
            errs.append(f"{n.get('id')}: parent must be {want_parent} (a lineage is a chain in file order)")
        if not (lin.root / str(n.get("file"))).is_file():
            errs.append(f"{n.get('id')}: missing file {n.get('file')}")
    try:
        task = load_task(lin.task)
        rw.Objective.load(task, lin.objective)
    except Exception as e:  # noqa: BLE001
        errs.append(f"task/objective: {e!r}")
    for inst in lin.instances:
        if inst.get("split") not in SPLITS:
            errs.append(f"instance {inst}: split must be one of {SPLITS}")
    return errs


def instance_task(lin: Lineage, inst: dict) -> Task:
    task = load_task(lin.task, inst.get("params") or {})
    if inst.get("clock_period_ns") is not None:
        cp = float(inst["clock_period_ns"])
        task = dataclasses.replace(task, clock_period_ns=cp, raw={**task.raw, "clock_period_ns": cp})
    return task


def problem_id(lin: Lineage, inst: dict) -> str:
    """Task, instance and a short hash of the lineage id: unique, but it does not name the lineage (the names
    describe the target architecture, e.g. "add_prefix")."""
    tag = "_".join(f"{k}{v}" for k, v in sorted((inst.get("params") or {}).items()))
    if inst.get("clock_period_ns") is not None:
        tag += f"_cp{inst['clock_period_ns']}"
    h = hashlib.sha1(lin.id.encode()).hexdigest()[:4]
    return "_".join(x for x in (lin.task, tag, h) if x)


def _measure_job(args):
    lin_path, inst, node_id = args
    lin = load_lineage(lin_path)
    node = next(n for n in lin.nodes if n["id"] == node_id)
    task = instance_task(lin, inst)
    cand = Candidate.from_text(lin.rtl(node, inst.get("params") or {}), name=task.reference_path.name,
                               lineage=lin.id, node=node_id)
    rec = evaluate(task, cand, tiers=TIERS)
    return {"lineage": lin.id, "problem_id": problem_id(lin, inst), "node": node_id, "record": rec}


def progress(metrics: dict, first: dict, objective: rw.Objective) -> float:
    """How much better than our first design, on the lineage's objective. Unclipped log ratio for ratio
    objectives (so long chains stay ordered); the reward function's score otherwise."""
    if objective.kind == "ratio":
        c, f = rw.derived(metrics), rw.derived(first)
        return math.log(f[objective.metric] / c[objective.metric])
    return objective.score(metrics, first)[0]


def select(lin: Lineage, inst: dict, recs: dict[str, dict]) -> tuple[dict | None, dict]:
    """(visible problem or None, hidden record). ``recs``: node id -> metrics record for this instance."""
    task = instance_task(lin, inst)
    obj = rw.Objective.load(task, lin.objective)
    pid = problem_id(lin, inst)
    hidden = {"problem_id": pid, "lineage": lin.id, "task": lin.task, "params": inst.get("params") or {},
              "split": inst["split"], "objective": lin.objective, "nodes": []}
    bad = []
    for n in lin.nodes:
        rec = recs[n["id"]]
        t = rec.get("tiers", {})
        ok, why = rw.gate_passed(rec, GATE) if "formal" in t else (False, "formal not run")
        synth = t.get("synth", {})
        entry = {**{k: n[k] for k in ("id", "parent", "date", "made_by", "change", "why")},
                 "rtl_hash": rec.get("rtl_hash"), "formal": t.get("formal", {}).get("status"),
                 "latency": t.get("formal", {}).get("latency"),
                 "metrics": synth.get("metrics") if synth.get("ok") else None}
        hidden["nodes"].append(entry)
        if not ok:
            bad.append(f"{n['id']}: {why}")
        elif not synth.get("ok"):
            bad.append(f"{n['id']}: synth {synth.get('status')}")
    if bad:
        hidden["rejected"] = "; ".join(bad)
        return None, hidden
    first = hidden["nodes"][0]["metrics"]
    prog = [progress(e["metrics"], first, obj) for e in hidden["nodes"]]
    for e, p in zip(hidden["nodes"], prog):
        e["progress"] = round(p, 4)
    steps = [b - a for a, b in zip(prog, prog[1:])]
    if min(steps) < MIN_STEP:
        i = steps.index(min(steps))
        hidden["rejected"] = (f"not improving at every step: {lin.nodes[i + 1]['id']} vs {lin.nodes[i]['id']} "
                              f"{steps[i]:+.3f} < {MIN_STEP}")
        return None, hidden
    goal = prog[-1] / 2
    k = min(range(1, len(prog) - 1), key=lambda i: (abs(prog[i] - goal), i))
    if prog[-1] - prog[k] < MIN_HEADROOM:
        hidden["rejected"] = f"headroom {prog[-1] - prog[k]:.3f} < {MIN_HEADROOM}"
        return None, hidden
    start = lin.nodes[k]
    sm = hidden["nodes"][k]["metrics"]
    hidden.update({"first": lin.nodes[0]["id"], "start": start["id"], "target": lin.nodes[-1]["id"],
                   "headroom": round(prog[-1] - prog[k], 4), "tool_versions": recs[start["id"]].get("tool_versions")})
    visible = {"problem_id": pid, "task": lin.task, "params": inst.get("params") or {},
               "clock_period_ns": task.clock_period_ns, "objective": lin.objective, "gate": GATE,
               "split": inst["split"], "start_rtl": lin.rtl(start, inst.get("params") or {}),
               "start_ppa": _ppa_view(sm), "start_metrics": sm, "prompt_version": PROBLEM_PROMPT_VERSION}
    assert tuple(visible) == VISIBLE_KEYS
    return visible, hidden


def problem_messages(p: dict) -> list[dict]:
    """The trainee's prompt: spec, goal, instance parameters, the start design and its own PPA. Nothing from the
    hidden lineage record."""
    task = load_task(p["task"], p["params"])
    task = dataclasses.replace(task, raw={**task.raw, "clock_period_ns": p["clock_period_ns"]})
    defaults = load_task(p["task"]).params
    inst = {k: v for k, v in p["params"].items() if defaults.get(k) != v}
    return build_messages(task, p["gate"], p["objective"], p["start_rtl"], {"ppa": p["start_ppa"]},
                          baseline="the current design", instance=inst or None, scoring=scoring_text(task, p))


def scoring_text(task, p: dict) -> str | None:
    """Spells out the objective and its trade-offs (timing slack, latency, registers), so the model does not have
    to guess which ones are free. Only the adp objective is described; other objectives get no section."""
    if p["objective"] != "adp":
        return None
    cp, ppa = p["clock_period_ns"], p["start_ppa"]
    eff = cp - ppa["wns_ns"]
    lat = task.raw.get("latency") or {}
    allowed = lat.get("allowed") or [lat.get("reference", 1)]
    fixed = p.get("latency_allowed")
    if fixed:
        lat_rule = (f"- Latency: for this problem the latency must stay {fixed[0]} cycle{'s' if fixed[0] != 1 else ''}"
                    f", the current design's latency, even though the spec allows others. A design with any other "
                    f"latency is not accepted, so improve the logic itself rather than adding register stages. "
                    f"Registers count toward area like any cell.\n")
    else:
        lat_rule = (f"- Latency: any latency in {allowed} cycles is accepted and is not scored, so moving logic "
                    f"across pipeline registers or adding register stages is allowed. Registers count toward area "
                    f"like any cell.\n")
    return (
        f"- adp = post-synthesis cell area (um^2) x effective clock period (ns). The effective clock period is the "
        f"target period minus the worst negative slack (wns): a design that misses timing is charged its real "
        f"critical-path delay, and positive slack lowers it below the target.\n"
        f"- The current design: area {ppa['area_um2']:.1f} um^2, wns {ppa['wns_ns']:+.3f} ns, effective period "
        f"{eff:.3f} ns, adp {ppa['area_um2'] * eff:.1f}. Only a correct design with lower adp than the current one "
        f"earns a positive score, ln(current adp / your adp).\n"
        + lat_rule +
        f"- Throughput is fixed by the spec (a new input every cycle) and must not change."
    )


def problem_reward(rec: dict, p: dict, no_change: float | None = None) -> dict:
    """Reward of a candidate's metrics record against the problem's start design."""
    task = load_task(p["task"], p["params"])
    obj = rw.Objective.load(task, p["objective"])
    return rw.compute(rec, p["start_metrics"], p["gate"], obj, "synth", no_change=no_change)


def build(paths: list[Path], out: Path, jobs: int) -> dict:
    lins = [(p, load_lineage(p)) for p in paths]
    for p, lin in lins:
        errs = check(lin)
        if errs:
            raise SystemExit(f"{p}: " + "; ".join(errs))
    work = [(str(p), inst, n["id"]) for p, lin in lins for inst in lin.instances for n in lin.nodes]
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(_measure_job, work))
    with open(out / "measured.jsonl", "w", newline="\n") as f:
        for r in results:
            f.write(json.dumps(r, default=str) + "\n")
    by = {(r["problem_id"], r["node"]): r["record"] for r in results}
    vis, hid = [], []
    for _, lin in lins:
        for inst in lin.instances:
            pid = problem_id(lin, inst)
            v, h = select(lin, inst, {n["id"]: by[(pid, n["id"])] for n in lin.nodes})
            hid.append(h)
            if v:
                vis.append(v)
    for name, rows in (("visible.jsonl", vis), ("hidden.jsonl", hid)):
        with open(out / name, "w", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, default=str) + "\n")
    summary = {"lineages": len(lins), "instances": len(hid), "problems": len(vis),
               "by_split": {s: sum(v["split"] == s for v in vis) for s in SPLITS},
               "rejected": {h["problem_id"]: h["rejected"] for h in hid if "rejected" in h}}
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n", newline="\n")
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    b = sub.add_parser("build")
    b.add_argument("--out", required=True)
    b.add_argument("--jobs", type=int, default=4)
    b.add_argument("lineages", nargs="*", help="lineage.yaml files (default: all under tasks/)")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        n_err = 0
        for p in find_lineages():
            errs = check(load_lineage(p))
            n_err += len(errs)
            print(f"{p.relative_to(TASKS_DIR)}: {'OK' if not errs else '; '.join(errs)}")
        raise SystemExit(1 if n_err else 0)
    paths = [Path(p) for p in a.lineages] or find_lineages()
    print(json.dumps(build(paths, Path(a.out), a.jobs), indent=1))


if __name__ == "__main__":
    main()

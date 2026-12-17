"""Gymnasium-style environment for RTL optimization.

    env = GatedRTLEnv("popcount", gate="formal", objective="area_at_timing", ppa_source="synth")
    obs = env.reset(seed=0)
    obs, reward, terminated, truncated, info = env.step({"rtl": "<full module source>"})

Action: ``{"rtl": str}`` (full replacement of the design file). Observation: a dict with the spec, the current
best design, and structured feedback for the last candidate (diagnostics, failing vectors, counterexample summary,
proxy PPA and critical path) — never raw tool logs. ``info["record"]`` holds the complete metrics record, including
results of tiers that did not gate the reward (so hidden ground truth can be analyzed offline).
"""

from __future__ import annotations

import time
from pathlib import Path

from . import evaluate as ev
from . import reward as rw
from .cache import Cache
from .candidate import Candidate
from .runlog import RunLog
from .task import Task, load_task

GATE_TIERS = {"none": [], "sim_weak": ["sim"], "sim_published": ["sim"], "sim_strong": ["sim"],
              "formal": ["sim", "formal"]}


class GatedRTLEnv:
    def __init__(self, task: str | Task, gate: str = "formal", objective: str | None = None,
                 ppa_source: str = "synth", max_steps: int = 20, eval_all_tiers: bool = True,
                 log_path: Path | None = None, agent_id: str = "unknown", cache: Cache | None = None):
        self.task = task if isinstance(task, Task) else load_task(task)
        self.gate = gate
        self.objective = rw.Objective.load(self.task, objective)
        self.ppa_source = ppa_source
        self.max_steps = max_steps
        # eval_all_tiers: run every verifier tier for every candidate (needed for verifier-strength analysis)
        # (pd is only run when it is the PPA source; offline PD labeling is done by experiments/ scripts)
        if eval_all_tiers:
            self.tiers = ["lint", "sim", "formal", "synth"] + (["pd"] if ppa_source == "pd" else [])
        else:
            self.tiers = ["lint", *GATE_TIERS[gate], ppa_source]
        self.cache = cache or Cache()
        self.log = RunLog(log_path) if log_path else None
        self.agent_id = agent_id
        self._ref_rec = None

    # -- helpers ---------------------------------------------------------------------------------
    def _eval(self, cand: Candidate) -> dict:
        return ev.evaluate(self.task, cand, tiers=self.tiers, cache=self.cache)

    @property
    def ref_metrics(self) -> dict:
        if self._ref_rec is None:
            self._ref_rec = self._eval(Candidate.from_files(self.task.reference_path))
        return self._ref_rec["tiers"][self.ppa_source]["metrics"]

    # -- API -------------------------------------------------------------------------------------
    def reset(self, seed: int | None = None, initial: Candidate | None = None) -> dict:
        self.seed = seed
        self.steps = 0
        self.current = initial or Candidate.from_files(self.task.reference_path)
        self.best = self.current
        self.best_reward = 0.0  # reference has log-ratio 0 by definition
        return {
            "task": self.task.name,
            "spec": self.task.spec_path.read_text(),
            "objective": self.objective.name,
            "gate": self.gate,
            "rtl": dict(self.current.sources),
            "reference_metrics": _ppa_view(self.ref_metrics),
        }

    def step(self, action: dict):
        t0 = time.monotonic()
        self.steps += 1
        cand = Candidate.from_text(action["rtl"], name=action.get("name", f"{self.task.top}.sv"),
                                   parent=self.current.rtl_hash, **action.get("meta", {}))
        rec = self._eval(cand)
        r = rw.compute(rec, self.ref_metrics, self.gate, self.objective, self.ppa_source)
        if r["total"] > self.best_reward:
            self.best, self.best_reward = cand, r["total"]
        self.current = cand
        obs = {"feedback": feedback(rec, self.gate, self.ppa_source), "reward": r, "best_reward": self.best_reward,
               "step": self.steps}
        truncated = self.steps >= self.max_steps
        info = {"record": rec, "reward": r, "step_wall_s": time.monotonic() - t0}
        if self.log:
            self.log.write({"agent": self.agent_id, "seed": self.seed, "step": self.steps, "task": self.task.name,
                            "gate": self.gate, "objective": self.objective.name, "ppa_source": self.ppa_source,
                            "action_meta": action.get("meta", {}), "rtl_hash": cand.rtl_hash,
                            "parent_hash": cand.parent, "rtl": action["rtl"], "reward": r, "record": rec})
        return obs, r["total"], False, truncated, info


def _ppa_view(m: dict) -> dict:
    keys = ("area_um2", "cells", "ffs", "wns_ns", "tns_ns", "fmax_mhz", "crit_depth", "crit_startpoint",
            "crit_endpoint", "wirelength_um", "power_w")
    return {k: m[k] for k in keys if k in m}


def feedback(rec: dict, gate: str, ppa_source: str) -> dict:
    """Structured, size-bounded feedback visible to the agent. Only the gating verifier's results are exposed."""
    t = rec["tiers"]
    fb: dict = {}
    lint = t.get("lint", {})
    fb["lint"] = {k: lint.get(k) for k in ("status", "errors", "policy_violations") if lint.get(k)}
    if lint.get("ok"):
        fb["lint"]["n_warnings"] = lint.get("n_warnings", 0)
    if gate.startswith("sim_") and "sim" in t:
        s = t["sim"]["tiers"].get(gate[4:], {})
        fb["sim"] = {"pass": s.get("pass"), "latency": s.get("latency"), "failing": s.get("failing", [])[:3]}
    if gate == "formal" and "formal" in t:
        f = t["formal"]
        fb["formal"] = {"status": f.get("status"), "latency": f.get("latency")}
        if f.get("cex"):
            fb["formal"]["counterexample"] = f["cex"].get("signals")
        if f.get("reason"):
            fb["formal"]["reason"] = f["reason"]
    p = t.get(ppa_source, {})
    if p.get("ok"):
        fb["ppa"] = _ppa_view(p["metrics"])
    elif p:
        fb["ppa"] = {"status": p.get("status"), "errors": p.get("errors", [])[:3]}
    return fb

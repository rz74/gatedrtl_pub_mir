"""Hierarchical (lexicographic) reward: correctness gate first, PPA objective second.

The gate is configurable so experiments can compare verifier strengths:
  gate = "sim_weak" | "sim_published" | "sim_strong" | "sim_strong_diverse" | "formal" | "none"
Rewards on the failure ladder are fixed constants strictly below any reward a gated-correct candidate can earn
(PPA rewards are clipped below at -PPA_CLIP so the worst passing reward is > every fail reward, and above at PPA_CLIP_HI).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import yaml

from .task import Task

R_POLICY = -4.0     # forbidden construct or interface change
R_LINT = -3.0       # does not elaborate / lint error
R_GATE = -2.0       # fails the correctness gate (sim tier or formal)
R_UNKNOWN = -1.5    # formal could not decide within budget (never rewarded as correct)
R_PPA_FAIL = -1.25  # correct but synthesis / PD failed
PPA_CLIP = 1.0      # passing reward >= -1 (lexicographic ladder)
PPA_CLIP_HI = 5.0   # upper clip; 1.0 in the Exp 1 pilot saturated on lzc (PUSH_LOG F11)


def derived(m: dict) -> dict:
    m = dict(m)
    if m.get("wns_ns") is not None and m.get("clock_period_ns") is not None:
        m["period_eff_ns"] = m["clock_period_ns"] - m["wns_ns"]
        if m.get("area_um2") is not None:
            m["adp"] = m["area_um2"] * m["period_eff_ns"]
    return m


@dataclass
class Objective:
    name: str
    kind: str
    metric: str
    constraint: dict | None = None

    @classmethod
    def load(cls, task: Task, name: str | None = None) -> "Objective":
        data = yaml.safe_load((task.root / task.raw.get("objectives", "objectives.yaml")).read_text())
        name = name or data["default"]
        p = data["profiles"][name]
        return cls(name=name, kind=p["kind"], metric=p["metric"], constraint=p.get("constraint"))

    def score(self, cand: dict, ref: dict) -> tuple[float, dict]:
        c, r = derived(cand), derived(ref)
        ratio = math.log(r[self.metric] / c[self.metric])
        comp = {"log_ratio": ratio}
        if self.kind == "constrained":
            v = c[self.constraint["metric"]]
            lo = self.constraint.get("min")
            if lo is not None and v < lo:
                # violation: penalty grows with the violation relative to the clock period; still above R_PPA_FAIL
                viol = (lo - v) / max(c.get("clock_period_ns", 1.0), 1e-9)
                comp["violation"] = viol
                return max(-PPA_CLIP, -0.5 - viol), comp
        return max(-PPA_CLIP, min(PPA_CLIP_HI, ratio)), comp


def gate_passed(rec: dict, gate: str) -> tuple[bool | None, str]:
    """True/False for decided gates; None for formal UNKNOWN."""
    t = rec["tiers"]
    if gate == "none":
        return True, "no gate"
    if gate == "sim_strong_diverse":
        a = t.get("sim", {}).get("tiers", {}).get("strong", {}).get("pass")
        b = t.get("sim4", {}).get("tiers", {}).get("strong", {}).get("pass")
        return bool(a and b), "sim[strong] on Verilator and Icarus"
    if gate.startswith("sim_"):
        tier = gate[4:]
        s = t.get("sim", {}).get("tiers", {}).get(tier)
        return bool(s and s.get("pass")), f"sim[{tier}]"
    if gate == "formal":
        st = t.get("formal", {}).get("status")
        if st == "UNKNOWN":
            return None, "formal UNKNOWN"
        # BOUNDED_PASS is the strongest outcome available for property-specified tasks (fifo, arbiter)
        return st in ("PROVEN", "BOUNDED_PASS"), f"formal {st}"
    raise ValueError(gate)


def same_ppa(cand: dict, ref: dict) -> bool:
    """Synthesized to the reference's area and timing: the reference itself or a cosmetic edit of it."""
    keys = [k for k in ("area_um2", "wns_ns") if ref.get(k) is not None]
    return bool(keys) and all(cand.get(k) is not None and abs(cand[k] - ref[k]) <= 1e-9 * max(1.0, abs(ref[k]))
                              for k in keys)


def compute(rec: dict, ref_metrics: dict, gate: str, objective: Objective, ppa_source: str = "synth",
            no_change: float | None = None) -> dict:
    """``no_change``: reward for a gated-correct design with exactly the reference's PPA (default: its PPA score,
    0). GRPO under the formal gate converged on returning the reference (PUSH_LOG F25); setting this to -PPA_CLIP
    makes any correct rewrite worth at least as much as a copy while keeping a copy above every failure."""
    t = rec["tiers"]
    lint = t.get("lint", {})
    if lint.get("status") == "POLICY_VIOLATION" or lint.get("status") == "INTERFACE_MISMATCH":
        return {"total": R_POLICY, "stage": "policy"}
    if not lint.get("ok"):
        return {"total": R_LINT, "stage": "lint"}
    ok, why = gate_passed(rec, gate)
    if ok is None:
        return {"total": R_UNKNOWN, "stage": "gate", "why": why}
    if not ok:
        return {"total": R_GATE, "stage": "gate", "why": why}
    ppa = t.get(ppa_source, {})
    if not ppa.get("ok"):
        return {"total": R_PPA_FAIL, "stage": "ppa", "why": ppa.get("status")}
    if no_change is not None and same_ppa(ppa["metrics"], ref_metrics):
        return {"total": no_change, "stage": "no_change", "objective": objective.name}
    s, comp = objective.score(ppa["metrics"], ref_metrics)
    return {"total": s, "stage": "ppa", "objective": objective.name, "components": comp}

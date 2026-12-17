"""T2-diverse: the strong testbench re-run on a 4-state simulator (Icarus). Used by the `sim_strong_diverse` gate,
which requires the strong testbench to pass in both Verilator (2-state) and Icarus (4-state) (PUSH_LOG F13, F18)."""

from __future__ import annotations

from pathlib import Path

from ..candidate import Candidate
from ..task import Task
from . import sim


def evaluate(task: Task, cand: Candidate, workdir: Path, cfg: dict | None = None) -> dict:
    return sim.evaluate(task, cand, workdir, {**(cfg or {}), "tiers": ["strong"], "simulator": "icarus"})

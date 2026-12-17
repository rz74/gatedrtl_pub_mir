"""Parameter-sweep variant generation from hand-written architecture families (tasks/<t>/variants/*.sv)."""

from __future__ import annotations

import itertools
import re
from pathlib import Path

import yaml

from .candidate import Candidate
from .task import Task


def set_param_defaults(text: str, values: dict[str, int]) -> str:
    for name, v in values.items():
        pat = re.compile(rf"(parameter\s+(?:int\s+)?{re.escape(name)}\s*=\s*)([^,\)\n/]+)")
        text, n = pat.subn(lambda m: m.group(1) + str(v), text, count=1)
        if n != 1:
            raise ValueError(f"parameter {name} not found")
    return text


def families(task: Task) -> dict:
    f = task.root / "variants" / "families.yaml"
    return yaml.safe_load(f.read_text()) if f.exists() else {}


def enumerate_variants(task: Task) -> list[Candidate]:
    """All grid points of every family, as concrete candidates (parameter defaults rewritten in the source)."""
    out = [Candidate.from_files(task.reference_path, family="reference", knobs={})]
    for fam, spec in families(task).items():
        text = (task.root / "variants" / spec["file"]).read_text()
        grid = spec.get("grid", {})
        keys = sorted(grid)
        for combo in itertools.product(*(grid[k] for k in keys)):
            knobs = dict(zip(keys, combo))
            if not _allowed(knobs, spec.get("require", []), task.params):
                continue
            src = set_param_defaults(text, knobs)
            out.append(Candidate.from_text(src, name=Path(spec["file"]).name, family=fam, knobs=knobs))
    return out


def _allowed(knobs: dict, requires: list[str], params: dict) -> bool:
    env = {**params, **knobs}
    return all(eval(r, {"__builtins__": {}}, env) for r in requires)

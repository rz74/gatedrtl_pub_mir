"""Task definitions loaded from tasks/<name>/task.yaml."""

from __future__ import annotations

import ast
import importlib.util
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = REPO_ROOT / "tasks"

_SAFE_FUNCS = {"clog2": lambda x: (int(x) - 1).bit_length() if x > 1 else 0}  # SystemVerilog $clog2


def eval_width(expr: Any, params: dict[str, int]) -> int:
    """Evaluate a width expression such as ``W`` or ``"clog2(W+1)"`` with task parameters."""
    if isinstance(expr, int):
        return expr
    tree = ast.parse(str(expr), mode="eval")
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS):
            raise ValueError(f"unsupported call in width expression: {expr!r}")
        if isinstance(node, (ast.Attribute, ast.Subscript, ast.Lambda)):
            raise ValueError(f"unsupported syntax in width expression: {expr!r}")
    return int(eval(compile(tree, "<width>", "eval"), {"__builtins__": {}}, {**_SAFE_FUNCS, **params}))


@dataclass(frozen=True)
class Port:
    name: str
    dir: str
    width: int
    role: str | None = None


@dataclass
class Task:
    name: str
    kind: str
    top: str
    root: Path
    params: dict[str, int]
    ports: list[Port]
    latency_ref: int
    latency_allowed: list[int]
    clock_period_ns: float
    formal: dict[str, Any]
    raw: dict[str, Any] = field(repr=False)

    @property
    def reference_path(self) -> Path:
        return self.root / self.raw["reference"]

    @property
    def spec_path(self) -> Path:
        return self.root / self.raw["spec"]

    @property
    def clock(self) -> Port | None:
        return next((p for p in self.ports if p.role == "clock"), None)

    @property
    def data_inputs(self) -> list[Port]:
        return [p for p in self.ports if p.dir == "in" and p.role not in ("clock", "reset")]

    @property
    def history(self) -> int:
        """stream_comb tasks: number of earlier input vectors the output depends on (0 = memoryless; FIR: N-1)."""
        return eval_width(self.raw.get("history", 0), self.params)

    @property
    def outputs(self) -> list[Port]:
        return [p for p in self.ports if p.dir == "out"]

    def golden(self) -> Callable[..., Any]:
        mod_file, func = self.raw["golden"].split(":")
        spec = importlib.util.spec_from_file_location(f"gatedrtl_golden_{self.name}", self.root / mod_file)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return getattr(mod, func)

    def file(self, rel: str) -> Path:
        return self.root / rel


def load_task(name_or_path: str | Path, params: dict[str, int] | None = None) -> Task:
    """Load a task; ``params`` overrides parameter defaults (e.g. a larger W for physical experiments)."""
    root = Path(name_or_path)
    if not root.is_dir():
        root = TASKS_DIR / str(name_or_path)
    raw = yaml.safe_load((root / "task.yaml").read_text())
    params = {k: int(v) for k, v in {**raw.get("params", {}), **(params or {})}.items()}
    if params != raw.get("params"):
        raw = {**raw, "params": params}
    ports = [
        Port(name=n, dir=p["dir"], width=eval_width(p["width"], params), role=p.get("role"))
        for n, p in raw["ports"].items()
    ]
    lat = raw.get("latency", {})
    return Task(
        name=raw["name"],
        kind=raw["kind"],
        top=raw["top"],
        root=root,
        params=params,
        ports=ports,
        latency_ref=int(lat.get("reference", 1)),
        latency_allowed=[int(x) for x in lat.get("allowed", [lat.get("reference", 1)])],
        clock_period_ns=float(raw["clock_period_ns"]),
        formal=raw.get("formal", {}),
        raw=raw,
    )

"""Minimal VCD reader: returns {hier.name: [value per timestep]} with values as ints (or strings if x/z)."""

from __future__ import annotations

from pathlib import Path


def parse(path: Path, max_steps: int = 64) -> dict[str, list]:
    scope: list[str] = []
    ids: dict[str, list[str]] = {}
    cur: dict[str, object] = {}
    steps: list[dict[str, object]] = []
    started = False
    with open(path) as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            if line.startswith("$scope"):
                scope.append(line.split()[2])
            elif line.startswith("$upscope"):
                scope.pop()
            elif line.startswith("$var"):
                parts = line.split()
                ids.setdefault(parts[3], []).append(".".join(scope + [parts[4]]))
            elif line.startswith("#"):
                if started:
                    steps.append(dict(cur))
                    if len(steps) >= max_steps:
                        break
                started = True
            elif line[0] in "bB":
                val, code = line[1:].split()
                cur[code] = int(val, 2) if set(val) <= {"0", "1"} else val
            elif line[0] in "01xXzZ" and not line.startswith("$"):
                cur[line[1:]] = int(line[0]) if line[0] in "01" else line[0]
    if started:
        steps.append(dict(cur))
    # SBY traces have one timestep per half clock; keep values at the steps where they exist
    out: dict[str, list] = {}
    for code, names in ids.items():
        series = [s.get(code) for s in steps]
        for n in names:
            out[n] = series
    return out

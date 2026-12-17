"""Subprocess helpers with timing and timeouts."""

from __future__ import annotations

import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class RunResult:
    returncode: int
    stdout: str
    wall_s: float
    cpu_s: float
    timed_out: bool

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and not self.timed_out


def run(cmd: list[str] | str, cwd: Path, timeout_s: float = 600, env: dict | None = None,
        log: Path | None = None) -> RunResult:
    """Run a command, capturing combined output, wall time and child CPU time."""
    import resource  # POSIX only; imported here so analysis code can import this package on any OS

    full_env = {**os.environ, **(env or {})}
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    t0 = time.monotonic()
    timed_out = False
    try:
        p = subprocess.run(cmd, cwd=cwd, env=full_env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, errors="replace", timeout=timeout_s, shell=isinstance(cmd, str),
                           start_new_session=True)
        out, rc = p.stdout, p.returncode
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        rc, timed_out = -9, True
    wall = time.monotonic() - t0
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
    if log:
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(out)
    return RunResult(rc, out, wall, cpu, timed_out)


def tail(text: str, n: int = 30) -> str:
    return "\n".join(text.splitlines()[-n:])

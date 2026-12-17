"""Append-only JSONL trajectory log."""

from __future__ import annotations

import json
import time
from pathlib import Path


class RunLog:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, rec: dict) -> None:
        rec = {"ts": time.time(), **rec}
        with open(self.path, "a") as f:
            f.write(json.dumps(rec, default=str) + "\n")


def read(path: Path) -> list[dict]:
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]

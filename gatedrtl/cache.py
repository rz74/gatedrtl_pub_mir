"""Content-addressed cache for tier results.

Key = sha256(tier name, tier config, task config, candidate rtl_hash, tool versions). Identical candidates are
never re-evaluated by the same tool configuration.
"""

from __future__ import annotations

import hashlib
import json
import os
import uuid
from pathlib import Path
from typing import Any

from .task import REPO_ROOT

_TOOL_VERSIONS_FILE = Path("/opt/gatedrtl/tool_versions.json")


def tool_versions() -> dict[str, str]:
    if _TOOL_VERSIONS_FILE.exists():
        return json.loads(_TOOL_VERSIONS_FILE.read_text())
    return {"note": "not running inside the gatedrtl container"}


def cache_root() -> Path:
    return Path(os.environ.get("GATEDRTL_CACHE", REPO_ROOT / "build" / "cache"))


def _digest(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


def cache_key(tier: str, tier_cfg: dict, task_cfg: dict, rtl_hash: str) -> str:
    return _digest({"tier": tier, "cfg": tier_cfg, "task": task_cfg, "rtl": rtl_hash, "tools": tool_versions()})


class Cache:
    def __init__(self, root: Path | None = None, enabled: bool = True):
        self.root = root or cache_root()
        self.enabled = enabled

    def _path(self, tier: str, key: str) -> Path:
        return self.root / tier / key[:2] / f"{key}.json"

    def get(self, tier: str, key: str) -> dict | None:
        if not self.enabled:
            return None
        p = self._path(tier, key)
        if p.exists():
            rec = json.loads(p.read_text())
            rec["cached"] = True
            return rec
        return None

    def put(self, tier: str, key: str, record: dict) -> None:
        if not self.enabled:
            return
        p = self._path(tier, key)
        p.parent.mkdir(parents=True, exist_ok=True)
        # unique temp name: parallel workers may evaluate the same candidate at the same time
        tmp = p.with_suffix(f".{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
        tmp.write_text(json.dumps(record, sort_keys=True, indent=1, default=str))
        tmp.replace(p)

"""A candidate RTL implementation and its content hash."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path


def _normalize(text: str) -> str:
    return text.replace("\r\n", "\n").rstrip() + "\n"


@dataclass(frozen=True)
class Candidate:
    """RTL sources keyed by file name. ``params`` override module parameter defaults at elaboration."""

    sources: tuple[tuple[str, str], ...]
    parent: str | None = None
    meta: dict = field(default_factory=dict, compare=False, hash=False)

    @classmethod
    def from_files(cls, *paths: str | Path, parent: str | None = None, **meta) -> "Candidate":
        srcs = tuple(sorted((Path(p).name, _normalize(Path(p).read_text())) for p in paths))
        return cls(sources=srcs, parent=parent, meta=meta)

    @classmethod
    def from_text(cls, text: str, name: str = "candidate.sv", parent: str | None = None, **meta) -> "Candidate":
        return cls(sources=((name, _normalize(text)),), parent=parent, meta=meta)

    @property
    def rtl_hash(self) -> str:
        h = hashlib.sha256()
        for name, text in self.sources:
            h.update(name.encode() + b"\0" + text.encode() + b"\0")
        return h.hexdigest()

    @property
    def short_hash(self) -> str:
        return self.rtl_hash[:12]

    def write(self, directory: Path, prefix_modules: str | None = None) -> list[Path]:
        """Write sources into ``directory``; optionally prefix every module definition and reference."""
        directory.mkdir(parents=True, exist_ok=True)
        texts = dict(self.sources)
        if prefix_modules:
            texts = prefix_module_names(texts, prefix_modules)
        out = []
        for name, text in texts.items():
            p = directory / name
            p.write_text(text)
            out.append(p)
        return out

    def module_names(self) -> list[str]:
        names: list[str] = []
        for _, text in self.sources:
            names += _MODULE_RE.findall(_strip_comments(text))
        return names


_MODULE_RE = re.compile(r"^\s*module\s+([A-Za-z_][A-Za-z0-9_$]*)", re.MULTILINE)


def _strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.DOTALL)
    # blank (not delete) line comments so character offsets match the original text (mutate.py relies on this)
    return re.sub(r"//[^\n]*", lambda m: " " * len(m.group(0)), text)


def prefix_module_names(texts: dict[str, str], prefix: str) -> dict[str, str]:
    """Rename every module defined in ``texts`` (and all word-boundary references to it) to ``prefix + name``.

    Used to place a reference and a candidate that share module names inside one formal miter.
    Textual renaming is sufficient because the lint tier rejects macros that could synthesize module names.
    """
    names = set()
    for text in texts.values():
        names.update(_MODULE_RE.findall(_strip_comments(text)))
    if not names:
        return texts
    pat = re.compile(r"\b(" + "|".join(sorted(map(re.escape, names), key=len, reverse=True)) + r")\b")
    return {fn: pat.sub(lambda m: prefix + m.group(1), t) for fn, t in texts.items()}

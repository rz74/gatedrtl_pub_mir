"""Minimal client for OpenAI-compatible chat-completion APIs (DeepSeek, OpenRouter, Together, vLLM, ...).

Configuration comes from the environment, optionally loaded from a ``.env`` file at the repo root (gitignored):

    GATEDRTL_LLM_BASE_URL   e.g. https://api.deepseek.com/v1 or https://openrouter.ai/api/v1
    GATEDRTL_LLM_API_KEY    the key; never logged
    GATEDRTL_LLM_MODEL      exact model id, pinned for the whole experiment
    GATEDRTL_LLM_EXTRA_BODY optional JSON merged into every request (e.g. vLLM chat_template_kwargs)

The client enforces a token budget per process so a run cannot overspend, and returns usage with every call so the
cost of a baseline is reported next to its results. ``MockLLM`` serves the same interface offline for tests and
pipeline dry runs; it never contacts a network.
"""

from __future__ import annotations

import json
import os
import random
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class Completion:
    text: str
    model: str
    finish_reason: str | None
    prompt_tokens: int
    completion_tokens: int
    latency_s: float
    response_id: str | None = None
    raw: dict = field(default_factory=dict, repr=False)


def load_dotenv(path: Path = ROOT / ".env") -> None:
    """Set variables from a KEY=VALUE file without overriding variables already in the environment."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class Budget:
    """Thread-safe running total of tokens; raises once the cap would be crossed."""

    def __init__(self, max_tokens: int | None):
        self.max_tokens = max_tokens
        self.used = 0
        self._lock = threading.Lock()

    def check(self) -> None:
        with self._lock:
            if self.max_tokens is not None and self.used >= self.max_tokens:
                raise BudgetExceeded(f"token budget {self.max_tokens} exhausted ({self.used} used)")

    def add(self, n: int) -> None:
        with self._lock:
            self.used += n


class ChatClient:
    def __init__(self, model: str | None = None, base_url: str | None = None, api_key: str | None = None,
                 max_tokens_total: int | None = None, timeout_s: float = 300, max_retries: int = 5):
        load_dotenv()
        self.model = model or os.environ.get("GATEDRTL_LLM_MODEL")
        self.base_url = (base_url or os.environ.get("GATEDRTL_LLM_BASE_URL", "")).rstrip("/")
        self._key = api_key or os.environ.get("GATEDRTL_LLM_API_KEY")
        if not (self.model and self.base_url and self._key):
            raise RuntimeError("set GATEDRTL_LLM_MODEL, GATEDRTL_LLM_BASE_URL and GATEDRTL_LLM_API_KEY (or .env)")
        self.budget = Budget(max_tokens_total)
        self.timeout_s = timeout_s
        # provider-specific request fields, e.g. '{"chat_template_kwargs": {"enable_thinking": false}}' for vLLM
        self.extra_body = json.loads(os.environ.get("GATEDRTL_LLM_EXTRA_BODY", "{}"))
        self.max_retries = max_retries

    def complete(self, messages: list[dict], temperature: float = 0.7, max_tokens: int = 4096,
                 seed: int | None = None) -> Completion:
        self.budget.check()
        body = {"model": self.model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens,
                **self.extra_body}
        if seed is not None:
            body["seed"] = seed   # honored by some providers; recorded either way
        req = urllib.request.Request(f"{self.base_url}/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {self._key}",
                                              "Content-Type": "application/json"})
        for attempt in range(self.max_retries + 1):
            t0 = time.monotonic()
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                    data = json.loads(resp.read())
                break
            except urllib.error.HTTPError as e:
                # 429 and 5xx are transient; anything else (bad key, bad model id) is a configuration error
                if e.code not in (429, 500, 502, 503, 504) or attempt == self.max_retries:
                    raise RuntimeError(f"LLM API HTTP {e.code}: {e.read()[:500]!r}") from None
            except (urllib.error.URLError, TimeoutError) as e:
                if attempt == self.max_retries:
                    raise RuntimeError(f"LLM API unreachable: {e}") from None
            time.sleep(min(60, 2 ** attempt + random.random()))
        usage = data.get("usage") or {}
        pt, ct = int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0))
        self.budget.add(pt + ct)
        choice = data["choices"][0]
        return Completion(text=choice["message"].get("content") or "", model=data.get("model", self.model),
                          finish_reason=choice.get("finish_reason"), prompt_tokens=pt, completion_tokens=ct,
                          latency_s=time.monotonic() - t0, response_id=data.get("id"), raw=data)


class MockLLM:
    """Offline stand-in: answers with a randomly mutated copy of the design in the prompt (or, sometimes, with
    malformed output), so the full proposal -> extraction -> evaluation pipeline can be exercised for free."""

    model = "mock"

    def __init__(self, seed: int = 0, p_garbage: float = 0.1, max_tokens_total: int | None = None):
        self.rng = random.Random(seed)
        self.p_garbage = p_garbage
        self.budget = Budget(max_tokens_total)
        self._lock = threading.Lock()

    def complete(self, messages: list[dict], temperature: float = 0.7, max_tokens: int = 4096,
                 seed: int | None = None) -> Completion:
        from ..mutate import random_mutant
        from .prompt import extract_rtl

        self.budget.check()
        prompt = messages[-1]["content"]
        src = extract_rtl(prompt.split("## Current design", 1)[-1]) or ""
        with self._lock:
            rng = random.Random(self.rng.random() if seed is None else seed)
        if rng.random() < self.p_garbage or not src:
            text = "I would restructure the adder tree, but here is only a sketch: module ..."
        else:
            m = random_mutant(src, rng)
            text = f"Mutated the design.\n\n```systemverilog\n{m[2] if m else src}```\n"
        n = len(prompt) // 4 + len(text) // 4
        self.budget.add(n)
        return Completion(text=text, model=self.model, finish_reason="stop", prompt_tokens=len(prompt) // 4,
                          completion_tokens=len(text) // 4, latency_s=0.0)


def make_client(model: str | None, **kw):
    return MockLLM(**{k: v for k, v in kw.items() if k in ("seed", "max_tokens_total")}) if model == "mock" \
        else ChatClient(model=model, max_tokens_total=kw.get("max_tokens_total"),
                        **({"timeout_s": kw["timeout_s"]} if "timeout_s" in kw else {}))

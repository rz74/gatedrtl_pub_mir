"""Stimulus for the fir verifier tiers."""

from __future__ import annotations

import random


def _u(v: int, W: int) -> int:
    return v & ((1 << W) - 1)


def weak(rng: random.Random, W: int) -> list[dict]:
    # small non-negative samples only: an impulse and a short ramp
    xs = [0] * 8 + [1] + [0] * 8 + list(range(0, 16, 2)) + [3] * 8
    return [{"x": _u(v, W)} for v in xs]


def published(rng: random.Random, W: int) -> list[dict]:
    lo, hi = -(1 << (W - 1)), (1 << (W - 1)) - 1
    xs = [0] * 8 + [hi] + [0] * 8 + [hi] * 12 + [rng.randint(lo, hi) for _ in range(100)]
    return [{"x": _u(v, W)} for v in xs]


def strong(rng: random.Random, W: int) -> list[dict]:
    lo, hi = -(1 << (W - 1)), (1 << (W - 1)) - 1
    xs = []
    for v in (1, -1, hi, lo):                         # impulses, both signs, both extremes
        xs += [0] * 8 + [v] + [0] * 8
    xs += [lo] * 12 + [hi] * 12                       # steps between the extremes
    xs += [hi if k % 2 else lo for k in range(24)]    # alternating extremes
    xs += [lo if (k // 2) % 2 else hi for k in range(24)]
    xs += [rng.randint(lo, hi) for _ in range(10000)]
    return [{"x": _u(v, W)} for v in xs]


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {8: {"y": 1}}    # spec: impulse 1 at x(t) gives y = h[0] = -2, never 1

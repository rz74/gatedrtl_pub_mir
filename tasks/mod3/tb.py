"""Stimulus for the mod3 verifier tiers."""

from __future__ import annotations

import random


def weak(rng: random.Random, W: int) -> list[dict]:
    # small values only: the upper bits are never set
    return [{"in_x": v} for v in (0, 1, 2, 3, 4, 5, 7, 10, 11, 100)]


def published(rng: random.Random, W: int) -> list[dict]:
    m = (1 << W) - 1
    stim = [{"in_x": v} for v in (0, 1, 2, m, m - 1, 1 << (W - 1))]
    stim += [{"in_x": rng.getrandbits(W)} for _ in range(100)]
    return stim


def strong(rng: random.Random, W: int) -> list[dict]:
    m = (1 << W) - 1
    stim = [{"in_x": v} for v in (0, m, m - 1, m - 2)]
    stim += [{"in_x": 1 << i} for i in range(W)] + [{"in_x": m ^ (1 << i)} for i in range(W)]
    stim += [{"in_x": (1 << i) - 1} for i in range(1, W + 1)]
    if W <= 12:
        stim += [{"in_x": v} for v in range(1 << W)]
    stim += [{"in_x": rng.getrandbits(W)} for _ in range(10000)]
    return stim


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {4: {"out_r": 0}}   # spec: 4 mod 3 == 1

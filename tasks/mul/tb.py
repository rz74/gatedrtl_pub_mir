"""Stimulus for the mul verifier tiers."""

from __future__ import annotations

import random


def weak(rng: random.Random, W: int) -> list[dict]:
    # small operands only (b < 2^(W-1))
    pairs = [(0, 0), (1, 1), (3, 5), (7, 9), (12, 11), (100, 3), (255, 2), (31, 31), (1, 200), (17, 100)]
    m = (1 << (W - 1)) - 1
    return [{"a": a & ((1 << W) - 1), "b": b & m} for a, b in pairs]


def published(rng: random.Random, W: int) -> list[dict]:
    return [{"a": 0, "b": 0}, {"a": 1, "b": 1}] + [{"a": rng.getrandbits(W), "b": rng.getrandbits(W)} for _ in range(100)]


def strong(rng: random.Random, W: int) -> list[dict]:
    m = (1 << W) - 1
    corner = [0, 1, m, m - 1, 1 << (W - 1), (1 << (W - 1)) - 1]
    stim = [{"a": x, "b": y} for x in corner for y in corner]
    stim += [{"a": 1 << i, "b": 1 << j} for i in range(W) for j in range(W)]
    stim += [{"a": rng.getrandbits(W), "b": rng.getrandbits(W)} for _ in range(10000)]
    return stim


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {2: {"p": 16}}    # spec: 3 * 5 == 15

"""Stimulus for the add verifier tiers."""

from __future__ import annotations

import random


def weak(rng: random.Random, W: int) -> list[dict]:
    # operands below 2^(W-1) only: the carry-out is never set
    pairs = [(0, 0), (1, 1), (3, 5), (0x1234, 0x4321), (0xFF, 0x01), (0x0F0F, 0x00F0), (100, 27), (1, 0x7FFF),
             (0x5555, 0x2AAA), (0x3FFF, 0x3FFF)]
    m = (1 << (W - 1)) - 1
    return [{"in_a": a & m, "in_b": b & m} for a, b in pairs]


def published(rng: random.Random, W: int) -> list[dict]:
    m = (1 << W) - 1
    return ([{"in_a": 0, "in_b": 0}, {"in_a": m, "in_b": 1}, {"in_a": m, "in_b": m}]
            + [{"in_a": rng.getrandbits(W), "in_b": rng.getrandbits(W)} for _ in range(100)])


def strong(rng: random.Random, W: int) -> list[dict]:
    m = (1 << W) - 1
    corner = [0, 1, m, m - 1, 1 << (W - 1), (1 << (W - 1)) - 1]
    stim = [{"in_a": x, "in_b": y} for x in corner for y in corner]
    # long carry chains: a + (complement of a) + small, carries rippling from every bit position
    stim += [{"in_a": (1 << i) - 1, "in_b": 1} for i in range(W + 1) if (1 << i) - 1 <= m]
    stim += [{"in_a": m ^ ((1 << i) - 1), "in_b": 1 << i} for i in range(W)]
    for _ in range(10000):
        a = rng.getrandbits(W)
        stim.append({"in_a": a, "in_b": (m ^ a) ^ (1 << rng.randrange(W)) if rng.random() < 0.3 else rng.getrandbits(W)})
    return stim


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {2: {"out_sum": 9}}   # spec: 3 + 5 == 8

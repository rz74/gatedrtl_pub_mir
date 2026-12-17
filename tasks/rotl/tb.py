"""Stimulus for the rotl verifier tiers."""

from __future__ import annotations

import random


def weak(rng: random.Random, W: int) -> list[dict]:
    # small rotate amounts only (< W/2)
    vals = [(0x1, 0), (0x1, 1), (0x80000001, 4), (0x12345678, 8), (0xF0000000, 3), (0xDEADBEEF, 12),
            (0x0000FFFF, 15), (0xAAAAAAAA, 1), (0x00000003, 7), (0x80000000, 2)]
    return [{"in_data": d & ((1 << W) - 1), "amt": a % W} for d, a in vals]


def published(rng: random.Random, W: int) -> list[dict]:
    return [{"in_data": 1, "amt": 0}, {"in_data": 1, "amt": 1}] + \
        [{"in_data": rng.getrandbits(W), "amt": rng.randrange(W)} for _ in range(100)]


def strong(rng: random.Random, W: int) -> list[dict]:
    stim = [{"in_data": 1 << i, "amt": a} for i in (0, W - 1) for a in range(W)]
    stim += [{"in_data": rng.getrandbits(W), "amt": a} for a in range(W) for _ in range(8)]
    stim += [{"in_data": rng.getrandbits(W), "amt": rng.randrange(W)} for _ in range(10000)]
    return stim


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {1: {"out_data": 0x1}}   # spec: rotl(1, 1) == 2

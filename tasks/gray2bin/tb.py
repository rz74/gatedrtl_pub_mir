"""Stimulus for the gray2bin verifier tiers."""

from __future__ import annotations

import random


def weak(rng: random.Random, W: int) -> list[dict]:
    # small values only: the upper half of the word is always zero
    half = (1 << (W // 2)) - 1
    vals = [0, 1, 2, 3, 0x5A, 0xFF, 0x1234, 0xBEEF, 0x8000, 0x7FFF]
    return [{"in_data": v & half} for v in vals]


def published(rng: random.Random, W: int) -> list[dict]:
    mask = (1 << W) - 1
    return [{"in_data": v} for v in (0, 1 << (W - 1), mask)] + [{"in_data": rng.getrandbits(W)} for _ in range(100)]


def strong(rng: random.Random, W: int) -> list[dict]:
    mask = (1 << W) - 1
    stim = [{"in_data": v} for v in [0, mask] + [1 << i for i in range(W)] + [(1 << i) - 1 for i in range(1, W + 1)]
            + [mask ^ ((1 << i) - 1) for i in range(1, W)]]
    stim += [{"in_data": rng.getrandbits(W)} for _ in range(10000)]
    return stim


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {0: {"out_data": 1}}   # spec: gray2bin(0) == 0

"""Stimulus for the lzc verifier tiers."""

from __future__ import annotations

import random


def weak(rng: random.Random, W: int) -> list[dict]:
    # never zero, never a lone LSB
    vals = [0x80000000, 0x40000000, 0x00010000, 0x0000FF00, 0x12345678, 0x00000F00, 0x7FFFFFFF, 0x00800000,
            0x00000030, 0x0F0F0F0F]
    return [{"in_data": v & ((1 << W) - 1)} for v in vals]


def published(rng: random.Random, W: int) -> list[dict]:
    return [{"in_data": v} for v in (1 << (W - 1), 1, 0xFF)] + [{"in_data": rng.getrandbits(W)} for _ in range(100)]


def strong(rng: random.Random, W: int) -> list[dict]:
    mask = (1 << W) - 1
    stim = [{"in_data": v} for v in [0, mask, 1] + [1 << i for i in range(W)] + [(1 << i) - 1 for i in range(1, W + 1)]]
    for _ in range(10000):
        # random words with a uniformly distributed leading-one position (uniform random words almost never
        # have many leading zeros)
        k = rng.randrange(W + 1)
        v = 0 if k == 0 else (1 << (k - 1)) | rng.getrandbits(k - 1) if k > 1 else 1
        stim.append({"in_data": v & mask})
    return stim


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {0: {"out_count": 1}}   # spec: lzc(0x80000000) == 0

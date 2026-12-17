"""Stimulus for the prienc verifier tiers."""

from __future__ import annotations

import random


def weak(rng: random.Random, W: int) -> list[dict]:
    # never a word whose only set bit is the MSB
    vals = [0x00000001, 0x00000100, 0x12345678, 0x0000F000, 0x80000001, 0x00010000, 0xFFFFFFFF, 0x00000030,
            0x0F0F0F00, 0x40000000]
    return [{"in_data": v & ((1 << W) - 1)} for v in vals]


def published(rng: random.Random, W: int) -> list[dict]:
    return [{"in_data": v} for v in (1 << (W - 1), 1, 0xFF)] + [{"in_data": rng.getrandbits(W)} for _ in range(100)]


def strong(rng: random.Random, W: int) -> list[dict]:
    mask = (1 << W) - 1
    stim = [{"in_data": v} for v in [0, mask, 1] + [1 << i for i in range(W)] + [(mask << i) & mask for i in range(W)]]
    for _ in range(10000):
        # random words with a uniformly distributed lowest-set-bit position (uniform random words almost always
        # have a set bit among the lowest few)
        k = rng.randrange(W + 1)
        v = 0 if k == W else (((rng.getrandbits(W) << 1) | 1) << k) & mask
        stim.append({"in_data": v})
    return stim


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {0: {"out_idx": 1}}   # spec: the lowest set bit of 0x1 is bit 0

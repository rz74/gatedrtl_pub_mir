"""Stimulus for the bin2bcd verifier tiers."""

from __future__ import annotations

import random


def _digits(W: int) -> int:
    return (W * 30103) // 100000 + 1


def weak(rng: random.Random, W: int) -> list[dict]:
    # small values only: never reaches the top decimal digit
    vals = [0, 1, 9, 10, 42, 99, 57, 73, 5, 88]
    return [{"in_data": v & ((1 << W) - 1)} for v in vals]


def published(rng: random.Random, W: int) -> list[dict]:
    return [{"in_data": v} for v in (0, 9, 10, 99)] + [{"in_data": rng.getrandbits(W)} for _ in range(100)]


def strong(rng: random.Random, W: int) -> list[dict]:
    mask = (1 << W) - 1
    if W <= 16:   # exhaustive, then the decimal boundaries again
        stim = [{"in_data": v} for v in range(1 << W)]
    else:
        stim = [{"in_data": v} for v in [0, mask, 1]] + [{"in_data": rng.getrandbits(W)} for _ in range(10000)]
    for j in range(1, _digits(W)):
        for v in (10 ** j - 1, 10 ** j, 5 * 10 ** j - 1, 5 * 10 ** j):
            if v <= mask:
                stim.append({"in_data": v})
    stim.append({"in_data": mask})
    return stim


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {3: {"out_bcd": 0x0A}}   # spec: 10 -> digits 1, 0; 0xA is not even a BCD digit

"""Stimulus for the max8 verifier tiers."""

from __future__ import annotations

import random


def _pack(xs, W):
    return sum((x & ((1 << W) - 1)) << (W * i) for i, x in enumerate(xs))


def weak(rng: random.Random, W: int) -> list[dict]:
    # eight distinct lanes in every case: never a tie for the maximum
    cases = [(0, 1, 2, 3, 4, 5, 6, 7), (7, 6, 5, 4, 3, 2, 1, 0), (10, 200, 30, 40, 50, 60, 70, 80),
             (1, 2, 3, 4, 100, 5, 6, 7), (9, 8, 7, 6, 5, 4, 3, 250), (128, 64, 32, 16, 8, 4, 2, 1),
             (3, 1, 4, 15, 9, 2, 6, 5), (20, 21, 22, 23, 24, 25, 26, 19), (90, 80, 70, 60, 50, 40, 30, 91),
             (11, 13, 17, 19, 23, 29, 31, 37)]
    return [{"in_data": _pack(c, W)} for c in cases]


def published(rng: random.Random, W: int) -> list[dict]:
    m = (1 << W) - 1
    stim = [{"in_data": _pack(c, W)} for c in [(0,) * 8, (m,) * 8, tuple(range(8)), tuple(range(7, -1, -1))]]
    stim += [{"in_data": _pack([rng.randint(0, m) for _ in range(8)], W)} for _ in range(100)]
    return stim


def strong(rng: random.Random, W: int) -> list[dict]:
    m = (1 << W) - 1
    stim = [{"in_data": _pack(c, W)} for c in [(0,) * 8, (m,) * 8]]
    # every single-lane and two-lane maximum position, with ties between the two
    for i in range(8):
        for j in range(8):
            xs = [1] * 8
            xs[i] = m
            xs[j] = m
            stim.append({"in_data": _pack(xs, W)})
    for _ in range(10000):
        # small value range forces frequent ties; mixed with full-range lanes
        r = rng.choice((3, 15, m))
        stim.append({"in_data": _pack([rng.randint(0, r) for _ in range(8)], W)})
    return stim


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {0: {"out_idx": 0}}   # spec: the maximum of (0, 1, ..., 7) is lane 7

"""Stimulus for the sort8 verifier tiers."""

from __future__ import annotations

import itertools
import random


def _pack(xs, W):
    return sum((x & ((1 << W) - 1)) << (W * i) for i, x in enumerate(xs))


def weak(rng: random.Random, W: int) -> list[dict]:
    # already-sorted, reverse-sorted, all-equal and a few locally shuffled inputs
    cases = [(0,) * 8, (1, 2, 3, 4, 5, 6, 7, 8), (8, 7, 6, 5, 4, 3, 2, 1), (5,) * 8, (2, 1, 4, 3, 6, 5, 8, 7),
             (1, 2, 3, 4, 8, 7, 6, 5), (4, 3, 2, 1, 5, 6, 7, 8), (3, 4, 1, 2, 7, 8, 5, 6), (10, 9, 12, 11, 1, 2, 3, 4),
             (1, 3, 5, 7, 2, 4, 6, 8)]
    return [{"in_data": _pack(c, W)} for c in cases]


def published(rng: random.Random, W: int) -> list[dict]:
    m = (1 << W) - 1
    stim = [{"in_data": _pack(c, W)} for c in [(0,) * 8, (m,) * 8, tuple(range(1, 9)), tuple(range(8, 0, -1))]]
    stim += [{"in_data": _pack([rng.randint(0, m) for _ in range(8)], W)} for _ in range(100)]
    return stim


def strong(rng: random.Random, W: int) -> list[dict]:
    m = (1 << W) - 1
    stim = []
    # every 0/max pattern (0-1 principle), random orderings of distinct values and of tie patterns, then random
    stim += [{"in_data": _pack(bits, W)} for bits in itertools.product((0, m), repeat=8)]
    for vals in [tuple(range(1, 9)), (0, 0, 1, 1, 2, 2, m, m), (3, 3, 3, 3, 7, 7, 0, 1)]:
        perms = list(itertools.permutations(vals))
        stim += [{"in_data": _pack(p, W)} for p in rng.sample(perms, 2000)]
    stim += [{"in_data": _pack([rng.randint(0, m) for _ in range(8)], W)} for _ in range(10000)]
    return stim


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {1: {"out_data": _pack(tuple(range(8, 0, -1)), W)}}   # spec: ascending, never reversed

"""Stimulus for the median5 verifier tiers."""

from __future__ import annotations

import itertools
import random


def _pack(xs, W):
    return sum((x & ((1 << W) - 1)) << (W * i) for i, x in enumerate(xs))


def weak(rng: random.Random, W: int) -> list[dict]:
    # sorted, reverse-sorted and all-equal inputs plus a few hand-picked orders
    cases = [(0, 0, 0, 0, 0), (1, 2, 3, 4, 5), (5, 4, 3, 2, 1), (7, 7, 7, 7, 7), (2, 1, 3, 5, 4),
             (1, 2, 3, 5, 4), (2, 1, 3, 4, 5), (10, 20, 30, 40, 50), (50, 40, 30, 20, 10), (1, 3, 2, 4, 5)]
    return [{"in_data": _pack(c, W)} for c in cases]


def published(rng: random.Random, W: int) -> list[dict]:
    m = (1 << W) - 1
    stim = [{"in_data": _pack(c, W)} for c in [(0,) * 5, (m,) * 5, (1, 2, 3, 4, 5), (5, 4, 3, 2, 1)]]
    stim += [{"in_data": _pack([rng.randint(0, m) for _ in range(5)], W)} for _ in range(100)]
    return stim


def strong(rng: random.Random, W: int) -> list[dict]:
    m = (1 << W) - 1
    stim = []
    # every ordering of five distinct values and of tie patterns, every 0/max pattern, then random
    for vals in [(1, 2, 3, 4, 5), (0, 0, 1, m, m), (0, 1, 1, 2, 2), (3, 3, 3, 7, 0)]:
        stim += [{"in_data": _pack(p, W)} for p in sorted(set(itertools.permutations(vals)))]
    stim += [{"in_data": _pack(bits, W)} for bits in itertools.product((0, m), repeat=5)]
    stim += [{"in_data": _pack([rng.randint(0, m) for _ in range(5)], W)} for _ in range(10000)]
    return stim


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {1: {"out_med": 1}}   # the median of (1, 2, 3, 4, 5) is 3, never 1

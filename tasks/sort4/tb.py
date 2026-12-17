"""Stimulus for the sort4 verifier tiers."""

from __future__ import annotations

import itertools
import random


def _pack(xs, W):
    return sum((x & ((1 << W) - 1)) << (W * i) for i, x in enumerate(xs))


def weak(rng: random.Random, W: int) -> list[dict]:
    # already-sorted, reverse-sorted and pair-swapped inputs (orders an obvious network gets right)
    cases = [(0, 0, 0, 0), (1, 2, 3, 4), (4, 3, 2, 1), (2, 1, 4, 3), (10, 20, 30, 40), (40, 30, 20, 10),
             (5, 5, 5, 5), (200, 100, 50, 25), (3, 4, 1, 2), (7, 8, 9, 10)]
    return [{"in_data": _pack(c, W)} for c in cases]


def published(rng: random.Random, W: int) -> list[dict]:
    m = (1 << W) - 1
    stim = [{"in_data": _pack(c, W)} for c in [(0, 0, 0, 0), (m, m, m, m), (1, 2, 3, 4), (4, 3, 2, 1)]]
    stim += [{"in_data": _pack([rng.randint(0, m) for _ in range(4)], W)} for _ in range(100)]
    return stim


def strong(rng: random.Random, W: int) -> list[dict]:
    m = (1 << W) - 1
    stim = []
    # every ordering of four distinct values, and of every multiset pattern with ties (0-1 principle and beyond)
    for vals in [(1, 2, 3, 4), (0, 0, m, m), (0, 1, 1, 2), (m, m - 1, 0, 0), (3, 3, 3, 7)]:
        stim += [{"in_data": _pack(p, W)} for p in set(itertools.permutations(vals))]
    stim += [{"in_data": _pack(bits, W)} for bits in itertools.product((0, m), repeat=4)]
    stim += [{"in_data": _pack([rng.randint(0, m) for _ in range(4)], W)} for _ in range(10000)]
    return stim


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {1: {"out_data": _pack((4, 3, 2, 1), W)}}   # spec: ascending, so (1,2,3,4) is never reversed

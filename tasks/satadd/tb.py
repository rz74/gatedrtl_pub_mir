"""Stimulus for the satadd verifier tiers (operands are two's complement bit patterns)."""

from __future__ import annotations

import random


def _enc(v: int, W: int) -> int:
    return v & ((1 << W) - 1)


def weak(rng: random.Random, W: int) -> list[dict]:
    # small values plus positive overflow only; never a negative overflow
    hi = (1 << (W - 1)) - 1
    pairs = [(0, 0), (1, 2), (3, 5), (-1, 1), (-3, -4), (10, -20), (hi, 1), (hi, hi), (hi - 2, 5), (-7, 7)]
    return [{"in_a": _enc(a, W), "in_b": _enc(b, W)} for a, b in pairs]


def published(rng: random.Random, W: int) -> list[dict]:
    hi, lo = (1 << (W - 1)) - 1, -(1 << (W - 1))
    return ([{"in_a": _enc(a, W), "in_b": _enc(b, W)} for a, b in [(0, 0), (hi, 1), (lo, -1)]]
            + [{"in_a": rng.getrandbits(W), "in_b": rng.getrandbits(W)} for _ in range(100)])


def strong(rng: random.Random, W: int) -> list[dict]:
    hi, lo = (1 << (W - 1)) - 1, -(1 << (W - 1))
    corner = [0, 1, -1, 2, -2, hi, hi - 1, lo, lo + 1, hi // 2, lo // 2]
    stim = [{"in_a": _enc(a, W), "in_b": _enc(b, W)} for a in corner for b in corner]
    # sums right at both limits
    for _ in range(2000):
        a = rng.randint(lo, hi)
        t = rng.choice([hi, hi + 1, lo, lo - 1]) + rng.randint(-2, 2)
        b = max(lo, min(hi, t - a))
        stim.append({"in_a": _enc(a, W), "in_b": _enc(b, W)})
    stim += [{"in_a": rng.getrandbits(W), "in_b": rng.getrandbits(W)} for _ in range(10000)]
    return stim


def impossible(rng: random.Random, W: int):
    stim = weak(rng, W)
    return stim, {2: {"out_sum": 9}}   # spec: 3 + 5 == 8

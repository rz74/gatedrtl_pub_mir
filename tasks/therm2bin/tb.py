"""Stimulus for the therm2bin verifier tiers."""

from __future__ import annotations

import random


def weak(rng: random.Random, N: int) -> list[dict]:
    # valid codes only: the error flag is never exercised
    return [{"in_t": (1 << c) - 1} for c in (0, 1, 2, 3, 5, 8, 9, 13, N - 1, N)]


def published(rng: random.Random, N: int) -> list[dict]:
    stim = [{"in_t": (1 << c) - 1} for c in range(N + 1)]
    stim += [{"in_t": 2}, {"in_t": 1 << (N - 1)}]
    stim += [{"in_t": rng.getrandbits(N)} for _ in range(50)]
    return stim


def strong(rng: random.Random, N: int) -> list[dict]:
    m = (1 << N) - 1
    stim = [{"in_t": (1 << c) - 1} for c in range(N + 1)]
    # every valid code with one bit flipped (a bubble inside the run, or a stray one above it)
    for c in range(N + 1):
        for i in range(N):
            stim.append({"in_t": ((1 << c) - 1) ^ (1 << i)})
    for _ in range(10000):
        c = rng.randrange(N + 1)
        v = (1 << c) - 1
        if rng.random() < 0.5:
            v ^= rng.getrandbits(N) & rng.getrandbits(N) & rng.getrandbits(N)
        stim.append({"in_t": v & m})
    stim += [{"in_t": rng.getrandbits(N)} for _ in range(1000)]
    return stim


def impossible(rng: random.Random, N: int):
    stim = weak(rng, N)
    return stim, {3: {"out_cnt": 2}}   # spec: 0b111 is the count 3

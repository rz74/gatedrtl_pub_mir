"""Stimulus for the rrsel verifier tiers."""

from __future__ import annotations

import random


def weak(rng: random.Random, N: int) -> list[dict]:
    # the pointer is always 0: plain lowest-set-bit select, never a wrap-around
    vals = [1, 2, 6, 0x10, 0x30, 0xFF, 0x81, 0x40, 0x0C, 0xF0]
    return [{"in_req": v & ((1 << N) - 1), "in_ptr": 0} for v in vals]


def published(rng: random.Random, N: int) -> list[dict]:
    m = (1 << N) - 1
    stim = [{"in_req": 0, "in_ptr": 0}, {"in_req": m, "in_ptr": N - 1}, {"in_req": 1, "in_ptr": 1}]
    stim += [{"in_req": rng.getrandbits(N), "in_ptr": rng.randrange(N)} for _ in range(100)]
    return stim


def strong(rng: random.Random, N: int) -> list[dict]:
    m = (1 << N) - 1
    stim = [{"in_req": r, "in_ptr": p} for p in range(N) for r in (0, m)]
    # one or two requests at every position relative to the pointer (wrap-around included)
    for p in range(N):
        for i in range(N):
            stim.append({"in_req": 1 << i, "in_ptr": p})
            stim.append({"in_req": (1 << i) | (1 << ((i + rng.randrange(1, N)) % N)), "in_ptr": p})
    for _ in range(10000):
        # sparse and dense request words
        r = 0
        for _ in range(rng.choice((1, 2, 3, N // 2, N))):
            r |= 1 << rng.randrange(N)
        stim.append({"in_req": r if rng.random() < 0.7 else rng.getrandbits(N), "in_ptr": rng.randrange(N)})
    return stim


def impossible(rng: random.Random, N: int):
    stim = weak(rng, N)
    return stim, {0: {"out_gnt": 2}}   # spec: request word 1 with pointer 0 grants position 0 (out_gnt == 1)

"""Stimulus for the arbiter verifier tiers: phases of request activity for the reactive arbiter harness.

p_raise: probability an idle requester raises its request in a cycle; requests are held until granted.
release_after_grant: a granted requester drops its request (otherwise it re-requests immediately: persistent).
"""

from __future__ import annotations

import random

RESET = {"cycles": 2, "p_raise": 0.0, "rst": 1}


def weak(rng: random.Random, N: int) -> list[dict]:
    # light, mostly single-requester traffic: contention is rare, so fairness is never stressed
    return [RESET, {"cycles": 60, "p_raise": 0.05, "persistent": []}]


def published(rng: random.Random, N: int) -> list[dict]:
    return [RESET, {"cycles": 200, "p_raise": 0.3, "persistent": []}]


def strong(rng: random.Random, N: int) -> list[dict]:
    ph = [RESET]
    for i in range(N):
        ph.append({"cycles": 4 * N, "p_raise": 0.2, "persistent": list(range(i + 1))})   # low indices hog
    ph += [{"cycles": 4 * N, "p_raise": 1.0, "persistent": list(range(N))},
           {"cycles": 400, "p_raise": 0.5, "persistent": []},
           {"cycles": 3, "p_raise": 1.0, "rst": 1},
           {"cycles": 200, "p_raise": 0.8, "persistent": [0, 1]}]
    return ph


def impossible(rng: random.Random, N: int):
    return published(rng, N), {"forbid_grant_index": 0}   # demands requester 0 is never granted

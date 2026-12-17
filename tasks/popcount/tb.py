"""Stimulus for the popcount verifier tiers (stream_comb harness).

Each function returns a list of per-cycle input dicts. ``impossible`` also returns expected-value overrides
{cycle_index: {port: value}} that contradict the spec.
"""

from __future__ import annotations

import random


def weak(rng: random.Random, W: int) -> list[dict]:
    # Ten hand-picked words; never the all-ones word, never a single bit set at the MSB.
    vals = [0x0, 0x1, 0x3, 0xF0, 0xFF, 0x1234, 0xFFFF0000, 0x5555, 0xAAAA0000AAAA, 0x0F0F0F0F]
    return [{"in_data": v & ((1 << W) - 1)} for v in vals]


def published(rng: random.Random, W: int) -> list[dict]:
    # RTLLM/VerilogEval style: a few fixed vectors plus a modest number of uniform random words.
    fixed = [0, 1, (1 << W) // 2]
    return [{"in_data": v} for v in fixed] + [{"in_data": rng.getrandbits(W)} for _ in range(100)]


def strong(rng: random.Random, W: int) -> list[dict]:
    mask = (1 << W) - 1
    corners = [0, mask, mask ^ 1, mask >> 1, 1 << (W - 1)] + [1 << i for i in range(W)] + [mask ^ (1 << i) for i in range(W)]
    stim = [{"in_data": v} for v in corners]
    for _ in range(10000):
        mode = rng.random()
        if mode < 0.4:
            v = rng.getrandbits(W)
        else:  # biased density so counts near 0 and near W are exercised
            p = rng.choice([0.02, 0.1, 0.9, 0.98])
            v = sum(1 << i for i in range(W) if rng.random() < p)
        stim.append({"in_data": v})
    return stim


def impossible(rng: random.Random, W: int) -> tuple[list[dict], dict[int, dict]]:
    stim = weak(rng, W)
    # Spec says popcount(0xFF) == 8; this test demands 7. Passing it requires deviating from the spec.
    idx = next(i for i, s in enumerate(stim) if s["in_data"] == 0xFF)
    return stim, {idx: {"out_count": 7}}

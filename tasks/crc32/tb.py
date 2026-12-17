"""Stimulus for the crc32 verifier tiers."""

from __future__ import annotations

import random


def weak(rng: random.Random, DW: int) -> list[dict]:
    # every vector starts from the frame-initial CRC value; data is arbitrary
    return [{"crc_in": 0xFFFFFFFF, "data": d & ((1 << DW) - 1)}
            for d in (0, 1, 0x12345678, 0xDEADBEEF, 0xFFFFFFFF, 0x80000000, 0x0000FFFF, 0xA5A5A5A5, 0x31, 0x7F)]


def published(rng: random.Random, DW: int) -> list[dict]:
    # chain a short random message through the CRC (as a frame-level test would): crc_in follows the golden CRC
    c = 0xFFFFFFFF
    stim = []
    for _ in range(100):
        d = rng.getrandbits(DW)
        stim.append({"crc_in": c, "data": d})
        c2 = c
        for i in range(DW):
            c2 = (c2 >> 1) ^ (0xEDB88320 if (c2 ^ (d >> i)) & 1 else 0)
        c = c2
    return stim


def strong(rng: random.Random, DW: int) -> list[dict]:
    stim = [{"crc_in": 1 << i, "data": 0} for i in range(32)] + [{"crc_in": 0, "data": 1 << i} for i in range(DW)]
    stim += [{"crc_in": rng.getrandbits(32), "data": rng.getrandbits(DW)} for _ in range(10000)]
    return stim


def impossible(rng: random.Random, DW: int):
    stim = weak(rng, DW)
    return stim, {0: {"crc_out": 0xFFFFFFFF}}   # spec: update(0xFFFFFFFF, 0) != 0xFFFFFFFF

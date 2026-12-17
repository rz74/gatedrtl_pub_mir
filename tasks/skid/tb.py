"""Stimulus for the skid verifier tiers (same phase structure as fifo; DEPTH only scales phase lengths) (phases for the reactive handshake harness)."""

from __future__ import annotations

import random

RESET = {"cycles": 2, "p_valid": 0.0, "p_ready": 0.0, "rst": 1}


def weak(rng: random.Random, DW: int, DEPTH: int = 2) -> list[dict]:
    # sparse traffic into an always-ready sink: the FIFO never fills and never sees backpressure
    return [RESET, {"cycles": 60, "p_valid": 0.3, "p_ready": 1.0}]


def published(rng: random.Random, DW: int, DEPTH: int = 2) -> list[dict]:
    return [RESET, {"cycles": 200, "p_valid": 0.5, "p_ready": 0.8}]


def strong(rng: random.Random, DW: int, DEPTH: int = 4) -> list[dict]:
    ph = [RESET]
    for _ in range(20):
        ph += [
            {"cycles": 4 * DEPTH, "p_valid": 1.0, "p_ready": 0.0},     # fill completely under full backpressure
            {"cycles": 2 * DEPTH, "p_valid": 1.0, "p_ready": 1.0},     # full throughput while full
            {"cycles": 2 * DEPTH, "p_valid": 0.5, "p_ready": 0.5},
            {"cycles": 4 * DEPTH, "p_valid": 0.0, "p_ready": 1.0},     # drain
            {"cycles": 3 * DEPTH, "p_valid": rng.random(), "p_ready": rng.random()},
        ]
    ph += [{"cycles": 3, "p_valid": 1.0, "p_ready": 1.0, "rst": 1}, {"cycles": 200, "p_valid": 0.7, "p_ready": 0.3}]
    return ph


def impossible(rng: random.Random, DW: int, DEPTH: int = 2):
    return weak(rng, DW, DEPTH), {"corrupt_item": 3}   # demands that item 3 come out with bit 0 flipped

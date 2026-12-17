"""Golden model for the popcount task."""


def popcount(in_data: int, W: int = 64) -> int:
    return bin(in_data & ((1 << W) - 1)).count("1")

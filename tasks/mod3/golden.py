"""Golden model for the mod3 task."""


def mod3(in_x: int, W: int = 32) -> int:
    return (in_x & ((1 << W) - 1)) % 3

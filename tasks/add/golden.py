"""Golden model for the add task."""


def add(in_a: int, in_b: int, W: int = 32) -> int:
    m = (1 << W) - 1
    return (in_a & m) + (in_b & m)

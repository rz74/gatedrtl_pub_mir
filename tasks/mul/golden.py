"""Golden model for the mul task."""


def mul(a: int, b: int, W: int = 10) -> int:
    m = (1 << W) - 1
    return (a & m) * (b & m)

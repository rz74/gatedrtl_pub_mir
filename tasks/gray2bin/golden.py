"""Golden model for the gray2bin task."""


def gray2bin(in_data: int, W: int = 32) -> int:
    b = in_data & ((1 << W) - 1)
    s = 1
    while s < W:
        b ^= b >> s
        s <<= 1
    return b

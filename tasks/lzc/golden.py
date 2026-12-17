"""Golden model for the lzc task."""


def lzc(in_data: int, W: int = 32) -> int:
    in_data &= (1 << W) - 1
    return W - in_data.bit_length()

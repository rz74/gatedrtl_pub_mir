"""Golden model for the satadd task (ports carry two's complement bit patterns)."""


def _signed(v: int, W: int) -> int:
    v &= (1 << W) - 1
    return v - (1 << W) if v >> (W - 1) else v


def satadd(in_a: int, in_b: int, W: int = 16) -> int:
    s = _signed(in_a, W) + _signed(in_b, W)
    s = max(-(1 << (W - 1)), min((1 << (W - 1)) - 1, s))
    return s & ((1 << W) - 1)

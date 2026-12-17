"""Golden model for the bin2bcd task."""


def digits(W: int) -> int:
    """D = number of decimal digits of 2^W - 1 (the formula used in spec.md and the RTL)."""
    return (W * 30103) // 100000 + 1


def bin2bcd(in_data: int, W: int = 10) -> int:
    in_data &= (1 << W) - 1
    return sum((in_data // 10 ** j % 10) << (4 * j) for j in range(digits(W)))

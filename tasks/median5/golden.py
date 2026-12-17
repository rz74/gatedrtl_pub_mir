"""Golden model for the median5 task."""


def median5(in_data: int, W: int = 8) -> int:
    m = (1 << W) - 1
    return sorted((in_data >> (W * i)) & m for i in range(5))[2]

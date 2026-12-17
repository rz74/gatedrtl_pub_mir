"""Golden model for the sort4 task."""


def sort4(in_data: int, W: int = 8) -> int:
    m = (1 << W) - 1
    xs = sorted((in_data >> (W * i)) & m for i in range(4))   # ascending: lane 0 gets the smallest
    return sum(x << (W * i) for i, x in enumerate(xs))

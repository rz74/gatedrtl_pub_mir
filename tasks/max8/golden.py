"""Golden model for the max8 task."""


def max8(in_data: int, W: int = 16) -> dict:
    m = (1 << W) - 1
    lanes = [(in_data >> (W * i)) & m for i in range(8)]
    top = max(lanes)
    return {"out_max": top, "out_idx": lanes.index(top)}    # index() returns the lowest index on ties

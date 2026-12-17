"""Golden model for the normalize task."""


def normalize(in_data: int, W: int = 32) -> dict:
    mask = (1 << W) - 1
    in_data &= mask
    s = W - in_data.bit_length()
    return {"out_data": (in_data << s) & mask, "out_shift": s}

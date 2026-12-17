"""Golden model for the prienc task."""


def prienc(in_data: int, W: int = 32) -> dict:
    in_data &= (1 << W) - 1
    idx = (in_data & -in_data).bit_length() - 1 if in_data else 0
    return {"out_idx": idx, "out_valid": int(in_data != 0)}

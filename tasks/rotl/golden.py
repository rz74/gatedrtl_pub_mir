"""Golden model for the rotl task."""


def rotl(in_data: int, amt: int, W: int = 32) -> int:
    m = (1 << W) - 1
    amt %= W
    return ((in_data << amt) | (in_data >> (W - amt))) & m if amt else in_data & m

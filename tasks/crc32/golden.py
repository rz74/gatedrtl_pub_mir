"""Golden model for the crc32 task (reflected CRC-32 register update, no inversion)."""


def crc32(crc_in: int, data: int, DW: int = 32) -> int:
    c = crc_in & 0xFFFFFFFF
    for i in range(DW):
        b = (data >> i) & 1
        c = (c >> 1) ^ (0xEDB88320 if (c ^ b) & 1 else 0)
    return c

"""Golden model for the therm2bin task."""


def therm2bin(in_t: int, N: int = 31) -> dict:
    in_t &= (1 << N) - 1
    c = in_t.bit_length()
    if in_t == (1 << c) - 1:                 # a run of c ones from bit 0, nothing above
        return {"out_cnt": c, "out_err": 0}
    return {"out_cnt": 0, "out_err": 1}

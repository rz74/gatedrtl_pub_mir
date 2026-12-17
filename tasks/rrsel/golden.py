"""Golden model for the rrsel task."""


def rrsel(in_req: int, in_ptr: int, N: int = 16) -> int:
    in_req &= (1 << N) - 1
    for k in range(N):
        i = (in_ptr + k) % N
        if (in_req >> i) & 1:
            return 1 << i
    return 0

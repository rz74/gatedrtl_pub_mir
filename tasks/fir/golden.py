"""Golden model for the fir task."""

COEFFS = (-2, -5, 11, 60, 60, 11, -5, -2)   # h[0] applies to the newest sample


def _s(v: int, w: int) -> int:
    v &= (1 << w) - 1
    return v - (1 << w) if v >> (w - 1) else v


def fir(window: list[dict], W: int = 8) -> int:
    """window: the last len(COEFFS) input vectors, oldest first. Returns y as a 16-bit two's-complement pattern."""
    xs = [_s(v["x"], W) for v in reversed(window)]          # xs[k] = x(t - k)
    return sum(c * x for c, x in zip(COEFFS, xs)) & 0xFFFF

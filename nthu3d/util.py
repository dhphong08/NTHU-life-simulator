"""Small colour / maths helpers (those of nthu/util.py, plus f4 for vertex colours)."""

from functools import lru_cache


def hexrgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t), int(a[2] + (b[2] - a[2]) * t))


def c8(v):
    return 0 if v < 0 else (255 if v > 255 else int(v))


def smooth(x):
    x = 0.0 if x < 0 else (1.0 if x > 1 else x)
    return x * x * (3 - 2 * x)


@lru_cache(maxsize=None)
def f4(col, a=1.0):
    """'#rrggbb' or (r, g, b) in 0..255  ->  (r, g, b, a) floats in 0..1, the format of vertex colours."""
    if isinstance(col, str):
        col = hexrgb(col)
    return (col[0] / 255.0, col[1] / 255.0, col[2] / 255.0, a)

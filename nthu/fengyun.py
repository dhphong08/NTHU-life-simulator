"""Feng Yun (風雲樓, place "fengyun"), after photos of the real building: its plan, and what of it is solid (nthu3d/fengyun.py
draws it).  At the end of the road: a block raised on two piers, with a curved front of glass over the way in - you walk
in under it, to the doors -; to its west a stair tower with the building's motto down it and a low round wing; to its
east a blunt wedge and a long wavy wing that ends in a drum.

Scaled down like the rest of the campus; world coordinates (x east, z south).  No other module of the game is imported
here (world.py takes everything from this one).
"""

import math

XW, XE = -28.5, -19.5                         # the raised block: its west and east side
FRONT, DOORS, BACK = 36.6, 40.8, 47.0         # ... where it starts (its piers), its ground floor (the doors), its back
UNDER, TOP = 4.3, 10.2                        # heights: its underside, its roof
ARC = (-19.9, -27.3, 1.3)                     # the curved front: from east to west, how far it bulges out
PIER_E = (-20.9, FRONT, -19.0, 38.5)          # the piers (x0, z0, x1, z1)
PIER_W = (XW, FRONT - 0.4, -27.3, 38.0)
TOWER = (-31.1, 38.8, XW, 43.2, 13.2)         # the stair tower (x0, z0, x1, z1, height)
ROUND_C, ROUND_R, ROUND_H = (-31.1, 44.8), (4.2, 4.8), 7.4     # the round wing in the west: a quarter of an ellipse
WEDGE = [(XE, 41.9), (-17.0, 40.3), (-14.2, 42.2)]             # the wedge: its two walls, from west to east
WEDGE_H = 5.6
DRUM_C, DRUM_R, DRUM_IN = (-3.9, 44.0), 3.5, 2.3               # the drum: its middle, its radius above / on the ground
WING_IN = 1.2                                 # the wavy wing: how far its ground floor stands back
G2, SILL, HEAD, EDGE = 2.9, 3.75, 4.8, 5.8    # its heights: the overhang, its windows from ... to, the top of its wall


def wave(t):
    """The wavy wing's front (the wall above the overhang): t 0 (the wedge) ... 1 (the drum) -> (x, z)."""
    x0, z0 = WEDGE[-1]
    x1, z1 = DRUM_C[0] - DRUM_R + 0.25, DRUM_C[1] - 0.4
    return x0 + (x1 - x0) * t, z0 + (z1 - z0) * t + 1.0 * math.sin(2 * math.pi * t) * (1.0 - 0.25 * t)


POS = ((XW + XE) / 2, (DOORS + BACK) / 2)     # (world.POS, BUILD: the ground floor behind the doors)
WIDTH, DEPTH = XE - XW, BACK - DOORS
BLOCKS = [TOWER[:4], (XE, 42.2, WEDGE[-1][0], BACK)]           # what is solid beside it (x0, z0, x1, z1) ...
for _i in range(6):                           # the round wing, as strips
    _a, _b = ROUND_C[0] - ROUND_R[0] * (_i + 1) / 6, ROUND_C[0] - ROUND_R[0] * _i / 6
    _k = (_i + 0.5) / 6
    BLOCKS.append((_a, ROUND_C[1] - ROUND_R[1] * math.sqrt(1.0 - _k * _k), _b, BACK))
BLOCKS.append((TOWER[0], TOWER[3] - 0.1, XW, BACK))
for _i in range(10):                          # the wavy wing's ground floor
    _a, _b, _c = wave(_i / 10), wave((_i + 1) / 10), wave((_i + 0.5) / 10)
    BLOCKS.append((_a[0], _c[1] + WING_IN, _b[0], BACK))
JOIN = [(DRUM_C[0] - 1.9, wave(1.0)[1] + WING_IN), (wave(1.0)[0], wave(1.0)[1] + WING_IN)]     # ... and on to the drum (from east to west)
BLOCKS.append((JOIN[1][0], JOIN[1][1], JOIN[0][0], BACK))
for _i in range(4):                           # the wedge's point
    _t = (_i + 0.5) / 4
    _x0, _x1 = XE + (WEDGE[-1][0] - XE) * _i / 4, XE + (WEDGE[-1][0] - XE) * (_i + 1) / 4
    _m = (_x0 + _x1) / 2
    _p, _q = (WEDGE[0], WEDGE[1]) if _m < WEDGE[1][0] else (WEDGE[1], WEDGE[2])
    BLOCKS.append((_x0, _p[1] + (_q[1] - _p[1]) * (_m - _p[0]) / (_q[0] - _p[0]), _x1, 42.6))
COLUMNS = [(wave(t)[0], wave(t)[1] + 0.45) for t in (0.2, 0.45, 0.7)] + \
    [(DRUM_C[0] + (DRUM_R - 0.55) * math.cos(a), DRUM_C[1] + (DRUM_R - 0.55) * math.sin(a)) for a in (-1.75, -0.75, 0.35)]
COLUMN_R = 0.2
SOLID_R = [PIER_E, PIER_W] + BLOCKS
SOLID_C = [DRUM_C + (DRUM_IN,)] + [c + (COLUMN_R,) for c in COLUMNS]
LIGHTS = [((XW + XE) / 2, 38.4), ((XW + XE) / 2 - 2.6, 40.0), ((XW + XE) / 2 + 2.6, 40.0)]     # the lights under the raised block

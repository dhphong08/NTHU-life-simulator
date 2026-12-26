"""Feng Yun (風雲樓) in 3D, after photos of the real building (its plan: nthu/fengyun.py).

The way in (north): a block of white tiles raised on two piers, its front a curve of teal glass; under it the two-storey
glass front with the doors.  Right of it (west) the stair tower with the motto 風雲際會 水木清華 and its strips of glass
bricks, the round wing with the way through for cars, the purple box on its roof.  Left of it (east) the bands of blue
windows along the raised block, the blunt wedge, the wavy wing and the drum at its end.  (Walls and windows: walls.py.)
"""

import math

from nthu import fengyun as FY
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb, mix
from .walls import along, arc, band, faces, glazing, railing, shelf, tile, Wall

TILES = tile(hexrgb("#f1f0ea"), "square")                     # (in the layer "tile")
SOFFIT, SLAT, ROOF = hexrgb("#a9a69e"), hexrgb("#5a5048"), hexrgb("#aeaca6")
FRAME, DARK, STONE = hexrgb("#d9dcdc"), hexrgb("#33363a"), hexrgb("#8d8a84")
WOOD, GREEN, PURPLE = hexrgb("#7c5a44"), "#2e6b3c", hexrgb("#93418f")
BRICKS, RAIL = hexrgb("#8f9496"), hexrgb("#8a8e90")
TEAL, BLUE, SMOKE = (0.78, 1.0, 0.92), (0.62, 0.92, 1.0), (0.34, 0.42, 0.46)       # tints of the glass
XW, XE, F, D, B, U, TOP = FY.XW, FY.XE, FY.FRONT, FY.DOORS, FY.BACK, FY.UNDER, FY.TOP
Y_FLOOR = 0.05                                                # (over the footpath, Y_FOOT 0.04)


def build_fengyun(app):
    ch = app._chunks
    front = _front(app, ch)
    _sides(ch, front)
    _entrance(ch)
    _tower(app, ch)
    _round_wing(ch)
    _wedge(ch)
    _wavy_wing(ch)
    _back(ch)
    for x0, z0, x1, z1 in FY.SOLID_R + [(XW, D, XE, B)]:            # (the camera keeps out of all of it)
        app.guard.box([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0.0, TOP)
    for x, z, r in FY.SOLID_C:
        app.guard.circle(x, z, r, 0.0, TOP)


def _poly(ch, pts, y, col, up=True, layer="solid"):
    x, z = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    ch.at(x, z, layer).face([(p[0], y, p[1]) for p in pts], col, (0.0, 1.0 if up else -1.0, 0.0))


# ---------------------------------------------------------------------------------------------- the raised block
def _front(app, ch):
    """The curved front: a band, the glass, a band; the straight pieces beside it.  -> its line."""
    x0, x1, sag = FY.ARC
    half = (x0 - x1) / 2
    r = (half * half + sag * sag) / (2 * sag)
    cx, cz, a = (x0 + x1) / 2, F - sag + r, math.asin(half / r)
    line = arc(cx, cz, r, r, -math.pi / 2 + a, -math.pi / 2 - a, 9)      # nine panes, from the east end to the west one
    fine = arc(cx, cz, r, r, -math.pi / 2 + a, -math.pi / 2 - a, 18)
    g0, g1 = U + 1.0, U + 4.75
    band(ch, fine, U, g0, TILES)
    band(ch, fine, g1, TOP, TILES)
    inn = arc(cx, cz, r - 0.12, r - 0.12, -math.pi / 2 + a, -math.pi / 2 - a, 9)
    glazing(ch, inn, g0, g1, ((0.0, 0.07), (0.07, 0.31), (0.31, 0.69), (0.69, 0.93), (0.93, 1.0)), TEAL, 11, 35, FRAME, t=0.06)
    deep = arc(cx, cz, r - 0.17, r - 0.17, -math.pi / 2 + a, -math.pi / 2 - a, 18)       # (the ledges run in behind the glass)
    shelf(ch, fine, deep, g0, TILES, True, "tile")
    shelf(ch, fine, deep, g1, f4(SOFFIT), False)
    for p, q, nx in ((line[0], inn[0], -1.0), (line[-1], inn[-1], 1.0)):              # (the ends of the glass)
        ch.at(p[0], p[1], "tile").face([(p[0], g0, p[1] - 0.02), (p[0], g0, q[1] + 0.3), (p[0], g1, q[1] + 0.3), (p[0], g1, p[1] - 0.02)], TILES, (nx, 0.0, 0.0))
        ch.at(p[0], p[1]).face([(p[0], g0, q[1] + 0.02), (p[0] + nx * 0.4, g0, q[1] + 0.02), (p[0] + nx * 0.4, g1, q[1] + 0.02), (p[0], g1, q[1] + 0.02)],
                               f4(FRAME), (0.0, 0.0, -1.0))
    e = Wall(ch, (XE, F), (0.0, -1.0), 1)                           # (the narrow straight piece by the east pier)
    e.quad(0.0, XE - x0, U, TOP, 0.0, TILES, "tile")
    _poly(ch, fine + [(XW, F), (XW, D), (XE, D), (XE, F)], U, f4(SLAT), False)                # its underside, with slats
    n = 16
    for i in range(1, n):
        z = F + 0.15 + (D - F - 0.3) * i / n
        ch.at(cx, z).box(cx, z, XE - XW - 2.6, 0.07, 0.06, f4(mix(SLAT, (0, 0, 0), 0.25)), y0=U - 0.06)
    for i in range(6):                                              # (lights in it)
        x = cx + (i % 3 - 1) * 2.3
        ch.at(x, D, "lamp").face([(x + dx, U - 0.07, F + 1.4 + 1.9 * (i // 3) + dz) for dx, dz in ((-0.2, -0.2), (0.2, -0.2), (0.2, 0.2), (-0.2, 0.2))],
                                 f4((255, 255, 255)), (0.0, -1.0, 0.0))
    _poly(ch, fine + [(XW, F), (XW, B), (XE, B), (XE, F)], TOP - 0.15, f4(ROOF))
    return line


def _sides(ch, front):
    # ---- the piers: the west one a tall slab to over the roof, the east one wider at its foot
    x0, z0, x1, z1 = FY.PIER_W
    h = TOP + 0.75
    b = ch.at(x0, z0, "tile")
    b.box((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, h, TILES, tcol=TILES)
    ch.at(x0, z0).box((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 0.06, z1 - z0 + 0.06, 0.08, f4(STONE), y0=h)
    x0, z0, x1, z1 = FY.PIER_E
    tx0, tx1 = x0 + 0.25, XE
    foot, head = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], [(tx0, z0), (tx1, z0), (tx1, z1), (tx0, z1)]
    for i, n in enumerate(((0.0, -1.0), (1.0, 0.0), (0.0, 1.0), (-1.0, 0.0))):
        p, q, r, s = foot[i], foot[(i + 1) % 4], head[(i + 1) % 4], head[i]
        ch.at(x0, z0, "tile").face([(p[0], 0.0, p[1]), (q[0], 0.0, q[1]), (r[0], U, r[1]), (s[0], U, s[1])], TILES, (n[0], 0.0, n[1]))
    # ---- the east side (over the way in): two bands of blue windows, the upper one in a box that stands out
    e = Wall(ch, (XE, B), (1.0, 0.0), 2)                            # s 0 (the back) .. L (the front)
    L = B - F
    e.poly(((0.0, U, 0.0), (L, U, 0.0), (L, TOP - 0.25, 0.0), (L * 0.45, TOP + 0.35, 0.0), (0.0, TOP + 0.35, 0.0)), TILES, "tile")
    e.poly(((0.0, 0.0, 0.0), (B - D, 0.0, 0.0), (B - D, U, 0.0), (0.0, U, 0.0)), TILES, "tile")
    e.poly(((L, TOP - 0.25, -0.2), (L * 0.45, TOP + 0.35, -0.2), (0.0, TOP + 0.35, -0.2), (0.0, TOP - 0.2, -0.2), (L, TOP - 0.3, -0.2)), TILES, "tile",
           (-1.0, 0.0, 0.0))
    _panes(e, 0.4, L - 1.1, U + 0.85, U + 1.9, 13, 3)
    s0, s1, o = 0.0, 5.4, 1.0                                       # (the box)
    y0, y1 = U + 2.35, TOP + 0.35
    e.box(s0, s1, y0, y1, 0.0, o, TILES, "tile", "fbtlr")
    e.quad(s0, s1, y0, y0 + 0.02, o + 0.005, f4(SOFFIT))
    up = e.sub(0.0, o)
    _panes(up, 0.3, s1 - 0.3, y0 + 0.75, y0 + 2.35, 7, 5)
    _panes(e, s1 + 0.25, L - 1.1, y0 + 0.75, y0 + 2.2, 7, 6)
    # ---- the west side: narrow windows by the tower
    w = Wall(ch, (XW, F - 0.4), (-1.0, 0.0), 4)                     # s 0 (the front) .. L
    L = B - F + 0.4
    w.quad(0.0, L, U, TOP, 0.0, TILES, "tile")
    w.quad(D - F + 0.4, L, 0.0, U, 0.0, TILES, "tile")
    for y in (U + 0.9, U + 2.9):
        w.window(1.75, 2.4, y, y + 1.5, int(y * 10), cols=1, transom=0.3, frame=FRAME)
    for x in (XE, XW):                                              # (inside the way in: the raised block's edges from below)
        ch.at(x, F, "tile").face([(x, U, F), (x, U, D), (x, U + 0.01, D), (x, U + 0.01, F)], TILES, (1.0 if x == XE else -1.0, 0.0, 0.0))


def _panes(w, s0, s1, y0, y1, n, key, tint=BLUE, share=40, sill=0.3):
    """A band of windows on a wall: n panes, a row of small ones below."""
    pts = [w.p(s0 + (s1 - s0) * i / n, 0.0)[::2] for i in range(n + 1)]
    glazing(w.ch, pts, y0, y1, ((0.0, sill), (sill, 1.0)), tint, key, share, FRAME)


def _entrance(ch):
    """Under the raised block: the two-storey glass front, the doors in their wooden frame."""
    w = Wall(ch, (XE, D), (0.0, -1.0), 7)                           # s 0 (east) .. L
    L, c = XE - XW, (XE - XW) / 2
    w.quad(0.0, L, 0.0, U, 0.0, f4(SOFFIT))
    for s0, s1, n in ((0.5, c - 1.75, 3), (c + 1.75, L - 0.5, 3)):
        pts = [w.p(s0 + (s1 - s0) * i / n, 0.0)[::2] for i in range(n + 1)]
        glazing(ch, pts, 0.15, U - 0.15, ((0.0, 0.16), (0.16, 0.5), (0.5, 0.66), (0.66, 1.0)), SMOKE, 8, 0, hexrgb("#6a6e70"), always=True)
    pts = [w.p(c - 1.75 + 3.5 * i / 5, 0.0)[::2] for i in range(6)]
    glazing(ch, pts, 2.6, U - 0.15, ((0.0, 1.0),), SMOKE, 9, 0, hexrgb("#6a6e70"), always=True)
    w.box(c - 1.75, c + 1.75, 0.0, 2.6, 0.0, 0.3, f4(WOOD), sides="ftlr")
    w.quad(c - 1.45, c + 1.45, 0.0, 2.3, 0.31, f4(DARK))
    for i in range(4):
        a = c - 1.4 + 0.72 * i
        w.glass(a, a + 0.64, 0.1, 2.2, 0.325, 0.96, True)
        w.quad(a + 0.5, a + 0.54, 0.9, 1.3, 0.335, f4(STONE))
    ch.at(POS_X, D, "ground").rect((XW, F - 0.2, XE, D), Y_FLOOR, f4(hexrgb("#8f8b85")))
    for i in range(1, 9):                                           # (the joints of its floor)
        x = XW + (XE - XW) * i / 9
        ch.at(x, D, "ground").rect((x - 0.012, F - 0.2, x + 0.012, D), Y_FLOOR + 0.01, f4(hexrgb("#7b7771")))
    for z in (F + 1.0, F + 2.0, F + 3.0):
        ch.at(POS_X, z, "ground").rect((XW, z - 0.012, XE, z + 0.012), Y_FLOOR + 0.01, f4(hexrgb("#7b7771")))


POS_X = FY.POS[0]


# ---------------------------------------------------------------------------------------------- west: tower, round wing
def _tower(app, ch):
    x0, z0, x1, z1, h = FY.TOWER
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    ch.at(cx, cz, "tile").box(cx, cz, x1 - x0, z1 - z0, h, TILES, tcol=f4(ROOF)[:3] + (TILES[3],))
    w = Wall(ch, (x1, z0), (0.0, -1.0), 12)                         # s 0 (east) .. its width
    L = x1 - x0
    s0, s1 = L - 0.95, L - 0.25                                     # the strips of glass bricks, near its right edge
    for k in range(4):
        y = 2.2 + 2.0 * k
        w.quad(s0, s1, y, y + 1.45, 0.012, f4(BRICKS))
        for i in range(1, 4):
            s = s0 + (s1 - s0) * i / 4
            w.quad(s - 0.01, s + 0.01, y, y + 1.45, 0.02, f4(mix(BRICKS, (0, 0, 0), 0.35)))
        for i in range(1, 9):
            w.quad(s0, s1, y + 1.45 * i / 9 - 0.01, y + 1.45 * i / 9 + 0.01, 0.02, f4(mix(BRICKS, (0, 0, 0), 0.35)))
    w.box(0.1, 0.16, 0.0, h - 2.6, 0.0, 0.06, f4(STONE), sides="flr")             # a drain pipe
    font = cjk_font()
    if font:
        for text, s, y in (("風雲際會", L - 0.62, 12.75), ("水木清華", L - 1.5, 12.1)):
            for i, c in enumerate(text):
                x, _y, z = w.p(s, 0.0, 0.04)
                app.world_text(c, x, y - 0.66 * i - 0.2, z, 180, 24, GREEN, (zone_of(x, z),), font)
    side = Wall(ch, (x0, z0), (-1.0, 0.0), 13)
    for k in range(3):
        side.window(1.2, 2.0, 7.9 + 1.2 * k, 8.6 + 1.2 * k, k, cols=1, transom=0.0, frame=FRAME)


def _round_wing(ch):
    (cx, cz), (rx, rz), h = FY.ROUND_C, FY.ROUND_R, FY.ROUND_H
    line = arc(cx, cz, rx, rz, -math.pi / 2, -math.pi, 14)          # from the tower round to the west
    band(ch, line, 0.0, h, TILES)
    west = [line[-1], (line[-1][0], B)]
    band(ch, west, 0.0, h, TILES)
    _poly(ch, line + [(cx - rx, B), (XW, B), (XW, cz - rz + 0.4), (cx, cz - rz)], h - 0.3, f4(ROOF))
    rim = arc(cx, cz, rx - 0.2, rz - 0.2, -math.pi, -math.pi / 2, 14)
    band(ch, rim, h - 0.3, h, TILES)
    shelf(ch, line, rim[::-1], h, TILES, True, "tile")
    for y in (3.55, 5.5):                                           # two strips of windows
        glazing(ch, arc(cx, cz, rx + 0.015, rz + 0.015, -1.95, -2.75, 6), y, y + 0.62, ((0.0, 1.0),), BLUE, int(y * 10), 40, FRAME)
    # the way through for cars: a dark opening, a lintel, its lights
    hole = arc(cx, cz, rx + 0.02, rz + 0.02, -2.05, -2.85, 6)
    band(ch, hole, 0.0, 2.35, f4(hexrgb("#26282a")), "solid")
    band(ch, arc(cx, cz, rx + 0.05, rz + 0.05, -2.0, -2.9, 6), 2.35, 2.5, f4(STONE), "solid")
    for a in (-2.3, -2.6):
        x, z = cx + (rx + 0.03) * math.cos(a), cz + (rz + 0.03) * math.sin(a)
        ch.at(x, z, "lamp").blob(x, 2.1, z, 0.05, f4((255, 255, 255)))
    # the purple box on its roof, under a thin dark roof on posts
    bx, bz = cx - 1.5, cz - 1.4
    ch.at(bx, bz).box(bx, bz, 3.2, 2.8, 1.45, f4(PURPLE), y0=h - 0.3)
    ch.at(bx, bz).box(bx - 0.2, bz - 0.05, 3.8, 3.1, 0.09, f4(DARK), y0=h + 1.15)
    for dx in (-2.0, 1.5):
        for dz in (-1.5, 1.4):
            ch.at(bx, bz).box(bx - 0.1 + dx * 0.92, bz + dz, 0.07, 0.07, 1.44, f4(DARK), y0=h - 0.29)


# ---------------------------------------------------------------------------------------------- east: wedge, wave, drum
def _wedge(ch):
    h = FY.WEDGE_H
    pts = FY.WEDGE[::-1]                                            # (from its east end to the raised block)
    band(ch, pts, 0.0, h, TILES)
    ring = FY.WEDGE + [(FY.WEDGE[-1][0], B), (XE, B)]
    _poly(ch, ring, h - 0.35, f4(ROOF))
    band(ch, FY.WEDGE, h - 0.35, h, TILES, out=0.18)                # (the parapet from inside)
    railing(ch, [(x, z + 0.1) for x, z in pts], h, 0.75, f4(RAIL))
    side = Wall(ch, (FY.WEDGE[-1][0], B), (1.0, 0.0), 14)           # (its east side, beside the wavy wing)
    side.quad(0.0, B - FY.WEDGE[-1][1], 0.0, h, 0.0, TILES, "tile")
    w, ln = next(faces(ch, pts))                                    # the wide wall: plain, but for one round hole
    w.disc(ln * 0.35, 4.3, 0.12, 0.012, f4(DARK))
    n, ln2 = list(faces(ch, pts))[1]                                # the narrow one: a service door
    n.quad(ln2 * 0.3, ln2 * 0.3 + 0.9, 0.0, 2.1, 0.015, f4(hexrgb("#6a6e72")))


def _wavy_wing(ch):
    N = 28
    top = [FY.wave(i / N) for i in range(N + 1)]
    line = top[::-1]                                                # (seen from the north: from the east end to the west one)
    G2, s, hd, ed = FY.G2, FY.SILL, FY.HEAD, FY.EDGE
    band(ch, line, G2, s, TILES)
    band(ch, line, hd, ed, TILES)
    inner = [(x, z + 0.1) for x, z in line]
    glazing(ch, along(inner, 0.55), s, hd, ((0.0, 0.26), (0.26, 1.0)), BLUE, 21, 45, FRAME)
    deep = [(x, z + 0.14) for x, z in line]                         # (the ledges run in behind the glass)
    shelf(ch, line, deep, s, TILES, True, "tile")
    shelf(ch, line, deep, hd, f4(SOFFIT), False)
    ground = [(x, z + FY.WING_IN) for x, z in line]                 # the ground floor, back under the overhang: dark glass
    band(ch, ground, 0.0, G2, f4(hexrgb("#6c7072")), "solid")
    glazing(ch, along([(x, z - 0.02) for x, z in ground], 0.7), 0.35, G2 - 0.35, ((0.0, 0.62), (0.62, 1.0)), SMOKE, 22, 55, hexrgb("#4a4e50"))
    shelf(ch, line, ground, G2, f4(SOFFIT), False)
    ch_back = [(x, B) for x, z in line]
    shelf(ch, line, ch_back, ed - 0.35, f4(ROOF), True)
    band(ch, top, ed - 0.35, ed, TILES, out=0.18)
    railing(ch, [(x, z + 0.12) for x, z in along(line, 1.2)], ed, 0.7, f4(RAIL))
    # ---- the drum
    (cx, cz), R, r = FY.DRUM_C, FY.DRUM_R, FY.DRUM_IN
    n = 40
    circ = lambda q, a0=0.0, a1=-2 * math.pi, m=n: arc(cx, cz, q, q, a0, a1, m)        # (anticlockwise: seen from outside left to right)
    y0, ya, yb, y1 = G2, s + 0.1, hd + 0.35, ed + 0.45
    band(ch, circ(R), y0, ya, TILES)
    band(ch, circ(R), yb, y1, TILES)
    glazing(ch, circ(R - 0.1, m=32), ya, yb, ((0.0, 0.24), (0.24, 1.0)), BLUE, 24, 45, FRAME)
    shelf(ch, circ(R), circ(R - 0.15), ya, TILES, True, "tile")
    shelf(ch, circ(R), circ(R - 0.15), yb, f4(SOFFIT), False)
    shelf(ch, circ(R), circ(r), y0, f4(SOFFIT), False)
    band(ch, circ(R - 0.2)[::-1], y1 - 0.35, y1, TILES)
    shelf(ch, circ(R), circ(R - 0.2), y1, TILES, True, "tile")
    _poly(ch, circ(R - 0.2), y1 - 0.35, f4(ROOF))
    railing(ch, circ(R - 0.1, m=24), y1, 0.75, f4(RAIL), step=0.45)
    band(ch, circ(r), 0.0, y0, f4(hexrgb("#54585a")), "solid")
    glazing(ch, circ(r + 0.02, m=18), 0.2, y0 - 0.3, ((0.0, 0.68), (0.68, 1.0)), SMOKE, 25, 60, hexrgb("#3c4042"))
    band(ch, FY.JOIN, 0.0, y0, f4(hexrgb("#6c7072")), "solid")      # (between the wing's ground floor and the drum's)
    glazing(ch, along(FY.JOIN, 0.6), 0.35, y0 - 0.35, ((0.0, 0.62), (0.62, 1.0)), SMOKE, 26, 55, hexrgb("#4a4e50"))
    for x, z in FY.COLUMNS:
        ch.at(x, z, "tile").prism(x, z, FY.COLUMN_R, 0.0, G2, TILES, n=12, top=False)


def _back(ch):
    """The south side, towards the edge of the campus: plain, with bands of windows."""
    xr, xd = FY.ROUND_C[0] - FY.ROUND_R[0], FY.DRUM_C[0]
    for x0, x1, h, rows in ((xr, XW, FY.ROUND_H, ((1.0, 2.2), (3.6, 4.5), (5.6, 6.4))), (XW, XE, TOP + 0.35, ((1.0, 2.2), (5.0, 6.2), (7.5, 8.9))),
                            (XE, FY.WEDGE[-1][0], FY.WEDGE_H, ((1.0, 2.2), (3.7, 4.6))), (FY.WEDGE[-1][0], xd, FY.EDGE, ((1.0, 2.2), (3.75, 4.8)))):
        w = Wall(ch, (x0, B), (0.0, 1.0), int(abs(x0) * 10))
        L = x1 - x0
        w.quad(0.0, L, 0.0, h, 0.0, TILES, "tile")
        for k, (a, b) in enumerate(rows):
            _panes(w, 0.5, L - 0.5, a, b, max(3, int(L / 0.8)), 30 + k + int(abs(x0)))
    ch.at(XW, B, "tile").face([(XW, TOP - 0.15, B - 0.2), (XE, TOP - 0.15, B - 0.2), (XE, TOP + 0.35, B - 0.2), (XW, TOP + 0.35, B - 0.2)], TILES,
                           (0.0, 0.0, -1.0))                        # (the raised block's parapet from inside)
    e = Wall(ch, (xd, B), (1.0, 0.0), 41)                           # (the wing's east end, behind the drum)
    e.quad(0.0, B - FY.DRUM_C[1], 0.0, FY.EDGE, 0.0, TILES, "tile")

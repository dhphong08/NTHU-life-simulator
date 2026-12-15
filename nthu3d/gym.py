"""The Gymnasium in 3D, after photos of the real one, 體育館 (its plan: nthu/gym.py).

White walls of small tiles; the big windows - dark glass in a grid of black bars - sit in deep frames that stand out
from the wall and narrow towards the glass; massive piers at the corners; a ledge under the top storey, a railing on
the low wall round the roof.  The front: three big windows over the way in, the glass doors under a deep box of a
canopy, a notice board behind glass with its own little roof either side.  Along the sides and the back a row of big
windows over a band of low ones.
"""

import math

from nthu import gym as GY

from .util import f4, hexrgb
from .walls import lit, railing, tile, Wall

WHITE, SHADE = tile(hexrgb("#e9ebec"), "white"), tile(hexrgb("#d2d6d8"), "white")
BARS = f4(hexrgb("#26292c"))
X0, X1, Z0, Z1 = GY.X0, GY.X1, GY.Z0, GY.Z1
LV, TOP = GY.LEVEL, GY.TOP


def build_gym(app):
    ch = app._chunks
    L, D = X1 - X0, Z1 - Z0
    front = Wall(ch, (X0, Z1), (0.0, 1.0), 101)
    _wall(front, L)
    for x, wd in GY.BIG:                                            # three big windows over the way in
        m = x - X0
        hood(front, m - wd / 2, m + wd / 2, LV + 0.5, 3 * LV - 0.4, 7 + int(m))
    _entrance(ch, front)
    back = Wall(ch, (X1, Z0), (0.0, -1.0), 102)
    _wall(back, L)
    _row(back, L, 4)
    for w in (Wall(ch, (X0, Z0), (-1.0, 0.0), 103), Wall(ch, (X1, Z1), (1.0, 0.0), 104)):
        _wall(w, D)
        _row(w, D, 3)
    ch.at((X0 + X1) / 2, (Z0 + Z1) / 2, "solid").face([(X0, TOP, Z0), (X1, TOP, Z0), (X1, TOP, Z1), (X0, TOP, Z1)],
                                                      f4(hexrgb("#9fa3a6")), (0.0, 1.0, 0.0))
    P = GY.PARAPET                                                  # the low wall round the roof, the railing on it
    for w, n in ((front, L), (back, L)):
        w.box(0.0, n, TOP, TOP + P - 0.4, -0.2, 0.0, WHITE, "tile", sides="ftk")
    for o, nn in (((X0, Z0), (-1.0, 0.0)), ((X1, Z1), (1.0, 0.0))):
        Wall(ch, o, nn).box(0.0, D, TOP, TOP + P - 0.4, -0.2, 0.0, WHITE, "tile", sides="ftk")
    y = TOP + P - 0.4
    railing(ch, [(X0 + 0.1, Z0 + 0.1), (X1 - 0.1, Z0 + 0.1), (X1 - 0.1, Z1 - 0.1), (X0 + 0.1, Z1 - 0.1), (X0 + 0.1, Z0 + 0.1)],
            y, 0.45, f4(hexrgb("#c9ccce")), step=1.2)
    for x0, x1, z0, z1 in ((X0, X1, Z0, Z1),):                     # what the camera keeps out of
        app.guard.box([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0.0, TOP + P)
    c0, c1, out, h = GY.CANOPY
    app.guard.box([(c0, Z1), (c1, Z1), (c1, Z1 + out), (c0, Z1 + out)], h, h + 0.8)


def _wall(w, n):
    """A wall: the tiles, piers at both corners, the ledge under the top storey."""
    w.quad(0.0, n, 0.0, TOP, 0.0, WHITE, "tile")
    for a, c in ((0.0, 0.7), (n - 0.7, n)):
        w.box(a, c, 0.0, TOP + GY.PARAPET - 0.4, 0.0, 0.3, WHITE, "tile", sides="flrt")
    w.box(0.7, n - 0.7, 3 * LV - 0.15, 3 * LV + 0.05, 0.0, 0.35, SHADE, "tile", sides="ftb")
    w.box(0.7, n - 0.7, 0.0, 0.3, 0.0, 0.08, SHADE, "tile", sides="ft")


def _row(w, n, bays):
    """Along a side or the back: big windows in their frames over two storeys, a band of low windows under a ledge."""
    b = (n - 1.4) / bays
    for i in range(bays):
        m = 0.7 + b * (i + 0.5)
        hood(w, m - b / 2 + 0.45, m + b / 2 - 0.45, LV + 0.6, 3 * LV - 0.5, 31 * i + w.key)
        _bars(w, m - b / 2 + 0.3, m + b / 2 - 0.3, 0.55, LV - 0.45, 17 * i + w.key, deep=0.25)
    w.box(0.7, n - 0.7, LV - 0.4, LV - 0.25, 0.0, 0.45, SHADE, "tile")                   # (the ledge over the low ones)
    for k in (3,):                                                  # (small windows in the top storey)
        for i in range(bays * 2):
            m = 0.7 + (n - 1.4) * (i + 0.5) / (bays * 2)
            w.window(m - 0.35, m + 0.35, k * LV + 0.9, k * LV + 1.9, 50 + i, cols=2, transom=0.0, frame=hexrgb("#3a3d40"))


def hood(w, a, c, y0, y1, seed, out=0.45, e=0.32, r=0.16):
    """A big window a .. c, y0 .. y1 on wall w, in a frame standing `out` from the wall that narrows towards the glass:
    its sloping insides (e wider at the front), its front rim (r wide), its outsides."""
    _bars(w, a, c, y0, y1, seed)
    ux, uz = w.u
    nx, nz = w.n

    def nrm(cu, cy, cn):
        ln = math.sqrt(cu * cu + cy * cy + cn * cn)
        return ((ux * cu + nx * cn) / ln, cy / ln, (uz * cu + nz * cn) / ln)
    A, C, Y0, Y1 = a - e, c + e, y0 - e, y1 + e
    for pts, nn in ((((a, y0, 0.0), (A, Y0, out), (A, Y1, out), (a, y1, 0.0)), nrm(out, 0.0, e)),      # left inside
                    (((c, y0, 0.0), (c, y1, 0.0), (C, Y1, out), (C, Y0, out)), nrm(-out, 0.0, e)),     # right inside
                    (((a, y1, 0.0), (c, y1, 0.0), (C, Y1, out), (A, Y1, out)), nrm(0.0, -out, e)),     # its top
                    (((a, y0, 0.0), (A, Y0, out), (C, Y0, out), (c, y0, 0.0)), nrm(0.0, out, e))):     # the sill
        w.poly(pts, SHADE, "tile", nn)
    for s0, s1, q0, q1 in ((A - r, A, Y0 - r, Y1 + r), (C, C + r, Y0 - r, Y1 + r), (A, C, Y1, Y1 + r), (A, C, Y0 - r, Y0)):
        w.quad(s0, s1, q0, q1, out, WHITE, "tile")                  # (the rim)
    w.flat(A - r, C + r, 0.0, out, Y1 + r, WHITE, layer="tile")
    w.flat(A - r, C + r, 0.0, out, Y0 - r, SHADE, up=False, layer="tile")
    w.side(A - r, Y0 - r, Y1 + r, 0.0, out, WHITE, False)
    w.side(C + r, Y0 - r, Y1 + r, 0.0, out, WHITE, True)


def _bars(w, a, c, y0, y1, seed, deep=0.0):
    """Dark glass in a grid of black bars (deep: set back into the wall that far, with its reveals)."""
    on = lit(w.key, seed, 3) < 50
    if deep:
        w.quad(a - 0.04, c + 0.04, y0 - 0.04, y1 + 0.04, 0.004, SHADE, "tile")
    w.quad(a, c, y0, y1, 0.01, (0.3, 0.34, 0.37, 1.0), "win_on" if on else "win_off")
    n = max(2, int(round((c - a) / 0.5)))
    for i in range(n + 1):
        s = a + (c - a) * i / n
        w.quad(max(a, s - 0.025), min(c, s + 0.025), y0, y1, 0.02, BARS)
    m = max(2, int(round((y1 - y0) / 0.6)))
    for j in range(m + 1):
        y = y0 + (y1 - y0) * j / m
        w.quad(a, c, max(y0, y - 0.025), min(y1, y + 0.025), 0.022, BARS)


def _entrance(ch, w):
    """The glass doors under the deep box of the canopy; the notice boards behind glass, each with its little roof,
    on a low tiled wall either side."""
    c0, c1, out, h = GY.CANOPY
    a, c = c0 - X0, c1 - X0
    w.quad(a + 0.4, c - 0.4, 0.0, h - 0.05, 0.005, f4(hexrgb("#3b3e41")))
    m = (a + c) / 2
    w.quad(m - 1.3, m + 1.3, 0.0, 2.2, 0.012, (0.38, 0.42, 0.44, 1.0), "win_on")             # the doors, lit inside
    for s in (m - 1.3, m - 0.65, m, m + 0.65, m + 1.3):
        w.quad(s - 0.03, s + 0.03, 0.0, 2.2, 0.02, BARS)
    w.box(a, c, h, h + 0.75, 0.0, out, WHITE, "tile")              # the canopy: a deep white box
    w.flat(a + 0.2, c - 0.2, 0.2, out - 0.2, h - 0.004, f4(hexrgb("#f4f2e8")), up=False)
    lx, lz = GY.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, h - 0.06, lz, 0.1, f4((255, 246, 220)))
    for x0, x1 in GY.BOARDS:                                        # the notice boards
        s0, s1 = x0 - X0, x1 - X0
        w.box(s0 - 0.1, s1 + 0.1, 0.0, 0.7, 0.0, 0.4, WHITE, "tile")
        w.quad(s0, s1, 0.7, 1.9, 0.3, f4(hexrgb("#e2e0d8")))
        for i in range(4):                                          # (posters behind the glass)
            p = s0 + 0.12 + (s1 - s0 - 0.24) * i / 4
            col = ("#d9534f", "#3a7ac0", "#e6b94a", "#5aa05a")[i % 4]
            w.quad(p + 0.05, p + (s1 - s0 - 0.24) / 4 - 0.05, 0.95, 1.65, 0.31, f4(hexrgb(col)))
        w.quad(s0, s1, 0.7, 1.9, 0.34, (0.72, 0.8, 0.84, 1.0), "win_off")
        w.box(s0 - 0.08, s0, 0.7, 1.95, 0.0, 0.42, f4(hexrgb("#55595c")))
        w.box(s1, s1 + 0.08, 0.7, 1.95, 0.0, 0.42, f4(hexrgb("#55595c")))
        w.box(s0 - 0.2, s1 + 0.2, 1.95, 2.05, 0.0, 0.7, f4(hexrgb("#5d7f9a")))            # its little roof

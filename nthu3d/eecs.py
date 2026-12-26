"""The EECS building in 3D, after photos of the real one (its plan: nthu/eecs.py).

The court: the tower with its two tall screens, folded like an open book, between bays of wide windows; brown sunshades
running round the court and along the wings; the entrance - a white portico on a terrace, the wire cube on its roof, the
building's name on a blue board -, steps on both sides of a green ramp, a ramp with rails.  The west wing comes down in
steps with round balconies, the east wing ends in a tall white wall.  Sides and back: white, big windows on the two lower
floors, small ones with air conditioners above.  (Walls, windows, air conditioners: walls.py.)
"""

import math

from nthu import eecs as EE
from nthu.eecs import BACK, CE, COURT, CW, CX, FLOORS, FRONT, STEPS, TERRACE, TERRACE_Z, TOP, XE, XW, level
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb, mix
from .walls import PIPE, Wall, arc, band, lit, railing, roof, tile

WHITE, SHADE = tile(hexrgb("#f2f2f0"), "white"), tile(hexrgb("#d9d9d6"), "white")     # (in the layer "tile")
FRAME, DARKF = hexrgb("#cfd0cc"), hexrgb("#8d8a84")
SCREEN, SCREEN_L = tile(hexrgb("#bdb9a9"), "white"), tile(hexrgb("#c9c6b9"), "white")      # (the screens: in the layer "tile" too)
SCREEN_D, BAR = hexrgb("#a8a494"), hexrgb("#e2dfd2")
LOUVRE, LOUVRE_D = hexrgb("#5c4a44"), hexrgb("#43352f")
STEEL, GRANITE, STEP = hexrgb("#b9bdc2"), hexrgb("#77797c"), hexrgb("#9a9c9f")
TURF, WOOD, PAVE = hexrgb("#3f6d35"), hexrgb("#8f6e52"), hexrgb("#b4b6b8")
BOARD, INK, DARK = hexrgb("#27496b"), "#f2f4f6", hexrgb("#2b2c30")
PAINT = f4(hexrgb("#f5f5f3"))
ROOF = hexrgb("#b6b6b2")
PARAPET = 0.28                                 # the walls stand this much above the roofs
HALL = (0.75, 2.75, 3.3)                       # the glass doors in the tower's front (metres from its west corner: from ..
HALL_SIDE = 0.35                               # to) and the hall behind them, how deep; how much wider than the doors it is
HALL_TOP = EE.PORTICO[3] - 0.08                # (the doors and the hall reach up to the portico's ceiling)
GLASS = f4(hexrgb("#9fb4c2"), 0.26)            # see-through (the layer "glass")
STEPS_W = EE.PLANTER[2] + 0.05                 # where the steps begin, beside the planter


def build_eecs(app):
    ch = app._chunks
    _outside(ch)
    _court(ch)
    _west_wing(ch)
    _east_wing(ch)
    _tower(ch)
    _entrance(app, ch)
    _roofs(ch)
    for x0, z0, x1, z1 in [(XW, BACK, XE, STEPS)] + EE.SOLID_R:      # (the camera keeps out of all of it)
        app.guard.box([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0.0, TOP)


# ---------------------------------------------------------------------------------------------- parts
def louvre(w, s0, s1, y, h=0.40, d=0.42):
    """A brown sunshade on wall w: slats in front, a thin roof, brackets."""
    w.box(s0, s1, y + h, y + h + 0.03, 0.0, d, f4(LOUVRE_D))
    for i in range(5):
        yy = y + h * i / 5
        w.box(s0, s1, yy, yy + h * 0.10, d - 0.04, d, f4(LOUVRE), "trim", sides="ftbklr")
    n = max(2, int(round((s1 - s0) / 0.55)) + 1)
    for i in range(n):
        s = s0 + 0.02 + (s1 - s0 - 0.07) * i / (n - 1)
        w.box(s, s + 0.03, y - 0.05, y + h, d - 0.075, d - 0.04, f4(LOUVRE_D), "trim", sides="lrkfb")
        w.at(s, "trim").obox(w.p(s + 0.015, y - 0.16, 0.0), w.p(s + 0.015, y + 0.03, d - 0.06), 0.025, 0.025, f4(LOUVRE_D))


def shade_y(k):
    """The height of the sunshade under the windows of floor k."""
    return level(k) - 0.30


def pair(w, s, y, seed, ac=False):
    """A window of the upper floors: a frosted pane beside a dark one of two (some with an air conditioner)."""
    w.window(s, s + 0.26, y + 0.5, y + 1.22, seed, cols=1, transom=0.0, frame=FRAME)
    w.window(s + 0.32, s + 0.94, y + 0.5, y + 1.32, seed + 1, cols=2, transom=0.5, frame=FRAME)
    if ac:
        w.aircon(s - 0.05, y + 0.10, w=0.42, h=0.30, pipe=0)


def big(w, s0, s1, y0, y1, seed):
    """One of the wide windows of the two lower floors: a grid of dark panes."""
    w.window(s0, s1, y0, y1, seed, cols=3, transom=0.5, frame=DARKF)


def grid(w, s0, s1, y0, y1, seed):
    """A wide window of the court: white bars, pale curtains behind them."""
    w.quad(s0, s1, y0, y1, 0.012, f4(FRAME))
    cols, rows, t = 4, 3, 0.028
    on = lit(w.key, seed, 3) < 45
    for c in range(cols):
        for r in range(rows):
            h = lit(w.key, seed, c, r)
            a, b = s0 + (s1 - s0) * c / cols, s0 + (s1 - s0) * (c + 1) / cols
            p, q = y0 + (y1 - y0) * r / rows, y0 + (y1 - y0) * (r + 1) / rows
            w.glass(a + t, b - t, p + t, q - t, 0.03, 0.62 + 0.30 * (h % 60) / 60.0, on)


# ---------------------------------------------------------------------------------------------- sides and back
def _rows(w, s0, s1, floors, seed):
    """Windows on a plain outer wall from s0 to s1: wide ones on the two lower floors, pairs above."""
    n = max(1, int(round((s1 - s0) / 1.75)))
    for i in range(n):
        c = s0 + (s1 - s0) * (i + 0.5) / n
        for k in range(floors):
            y = level(k)
            if k == 0:
                big(w, c - 0.55, c + 0.55, 0.55, 1.75, seed + i * 11)
                if (i * 3 + seed) % 4 == 1:
                    w.aircon(c - 0.2, 0.06, w=0.46, h=0.34, pipe=0)
            elif k == 1:
                big(w, c - 0.55, c + 0.55, y + 0.28, y + 1.36, seed + i * 11 + 1)
            else:
                pair(w, c - 0.47, y, seed + i * 11 + k * 2, ac=(i * 5 + k * 3 + seed) % 3 == 0)
    for i in range(1, n, 2):                                        # (white pipes down the wall)
        s = s0 + (s1 - s0) * i / n
        w.box(s - 0.02, s + 0.02, 0.2, level(floors) - 0.2, 0.0, 0.04, f4(PIPE), sides="flr")


def _outside(ch):
    H = TOP + PARAPET
    _nx0, nx1, nf = EE.NOTCH
    L = XE - XW
    w = Wall(ch, (XE, BACK), (0.0, -1.0), 2)                        # the back, from its east end
    w.quad(0.0, L, 0.0, level(nf), 0.0, WHITE, "tile")
    w.quad(0.0, XE - nx1, level(nf), H, 0.0, WHITE, "tile")
    w.quad(XE - nx1, L, level(nf), level(nf) + PARAPET, 0.0, WHITE, "tile")
    _rows(w, 0.3, XE - nx1, FLOORS, 10)
    _rows(w, XE - nx1 + 0.1, L - 0.2, nf, 60)
    e = Wall(ch, (XE, FRONT), (1.0, 0.0), 4)                        # the east side, from the south
    LE = FRONT - BACK
    e.quad(0.0, LE, 0.0, H, 0.0, WHITE, "tile")
    _rows(e, 1.9, LE - 0.3, FLOORS, 110)
    nz = EE.NOTCH_Z
    wz = [(BACK, nz, nf), (nz, COURT, FLOORS)] + EE.WEST            # the west side, from the north
    w = Wall(ch, (XW, BACK), (-1.0, 0.0), 6)
    for i, (z0, z1, n) in enumerate(wz):
        w.quad(z0 - BACK, z1 - BACK, 0.0, level(n) + PARAPET, 0.0, WHITE, "tile")
        if i:                                                       # (where the roofs step: the wall between the heights)
            m = wz[i - 1][2]
            lo, hi = sorted((level(m), level(n)))
            if hi > lo:
                south = m > n
                wd = (nx1 - XW) if i == 1 else EE.WING
                st = Wall(ch, (XW if south else XW + wd, z0), (0.0, 1.0 if south else -1.0), 60 + i)
                st.quad(0.0, wd, lo, hi + PARAPET, 0.0, WHITE, "tile")
                if south:
                    st.window(wd - 1.3, wd - 0.4, lo + 0.25, lo + 1.25, 80 + i, cols=2, transom=0.5, frame=FRAME)
    _rows(w, 0.3, nz - BACK, nf, 150)
    _rows(w, nz - BACK + 0.1, COURT - BACK, FLOORS, 170)
    for i, (z0, z1, n) in enumerate(EE.WEST):
        _rows(w, z0 - BACK + 0.15, z1 - BACK - 0.15, n, 190 + 20 * i)
    Wall(ch, (nx1, BACK), (-1.0, 0.0), 8).quad(0.0, nz - BACK, level(nf), H, 0.0, WHITE, "tile")      # the notch's inner side


# ---------------------------------------------------------------------------------------------- the court
def _court(ch):
    w = Wall(ch, (CW, COURT), (0.0, 1.0), 20)                      # its north side, from the west
    L = CE - CW
    H = TOP + PARAPET
    a0 = CX - EE.TOWER_HW + HALL[0] - HALL_SIDE - CW                # (behind the tower the hall runs through it)
    a1 = CX - EE.TOWER_HW + HALL[1] + HALL_SIDE - CW
    for s0, s1, y0, y1 in ((0.0, a0, 0.0, H), (a1, L, 0.0, H), (a0, a1, 0.0, TERRACE), (a0, a1, HALL_TOP, H)):
        w.quad(s0, s1, y0, y1, 0.0, WHITE, "tile")
    t0, t1 = CX - EE.TOWER_HW - CW, CX + EE.TOWER_HW - CW
    for j, (a, b) in enumerate(((0.12, t0 - 0.1), (t1 + 0.1, L - 0.12))):     # the bays of wide windows beside the tower
        m = (a + b) / 2
        for k in range(2, FLOORS):
            y = level(k)
            grid(w, a, m - 0.04, y + 0.18, y + 1.42, 310 + k + 40 * j)
            grid(w, m + 0.04, b, y + 0.18, y + 1.42, 330 + k + 40 * j)
        big(w, a + 0.1, b - 0.1, level(1) + 0.2, level(1) + 1.2, 300 + j)
        big(w, a + 0.15, b - 0.15, TERRACE + 0.35, 1.95, 305 + j)
        louvre(w, a - 0.1, b + 0.1, shade_y(2))
    railing(ch, [(CW + 0.1, COURT - 0.15), (CE - 0.1, COURT - 0.15)], H, 0.45, f4(STEEL))


def _wing_windows(w, s0, s1, floors, seed, tall=False):
    n = max(1, int(round((s1 - s0) / 1.15)))
    for i in range(n):
        c = s0 + (s1 - s0) * (i + 0.5) / n
        for k in range(floors):
            y = level(k)
            if k < 2:
                big(w, c - 0.40, c + 0.40, (0.95 if k == 0 else y + 0.28), (1.85 if k == 0 else y + 1.2), seed + i * 13 + k)
            elif tall and i >= n - 2:
                grid(w, c - 0.42, c + 0.42, y + 0.2, y + 1.42, seed + i * 13 + k)
            else:
                w.window(c - 0.36, c - 0.18, y + 0.55, y + 1.22, seed + i * 13 + k, cols=1, transom=0.5, frame=FRAME)
                w.window(c - 0.12, c + 0.38, y + 0.45, y + 1.30, seed + i * 13 + k + 1, cols=2, transom=0.5, frame=FRAME)


def _west_wing(ch):
    """Its east side (towards the court), its end, the steps of its roof with their round balconies."""
    w = Wall(ch, (CW, FRONT), (1.0, 0.0), 30)                       # s from the south
    for i, (z0, z1, n) in enumerate(EE.WEST):
        a, b = FRONT - z1, FRONT - z0
        w.quad(a, b, 0.0, level(n) + PARAPET, 0.0, WHITE, "tile")
        _wing_windows(w, a + 0.1, b - 0.1, n, 400 + 40 * i)
    Lw = FRONT - COURT
    louvre(w, -0.35, Lw - 0.45, shade_y(2))
    louvre(w, 0.0, Lw - 0.2, shade_y(5) - 0.05)
    louvre(w, FRONT - EE.WEST[1][1], Lw - 0.2, level(7) - 0.32)
    f = Wall(ch, (XW, FRONT), (0.0, 1.0), 31)                       # the end, from the west
    n = EE.WEST[-1][2]
    f.quad(0.0, EE.WING, 0.0, level(n) + PARAPET, 0.0, WHITE, "tile")
    for k in range(n):
        y = level(k)
        if k < 2:
            for c in (0.95, 2.3):
                big(f, c - 0.5, c + 0.5, (0.75 if k == 0 else y + 0.28), (1.85 if k == 0 else y + 1.2), 520 + k * 3 + int(c))
        else:
            f.window(1.7, 2.7, y + 0.45, y + 1.3, 530 + k, cols=3, transom=0.5, frame=FRAME)
    louvre(f, 0.0, EE.WING + 0.35, shade_y(2))
    for z0, z1, n in EE.WEST[1:]:                                   # each lower roof: a round balcony at its corner, a fin
        y = level(n)
        c = (XW + 0.30, z1 - 0.95)
        pts = arc(c[0], c[1], 0.95, 0.95, math.pi * 0.5, math.pi * 1.5, 12)
        band(ch, pts, y - 0.50, y + 0.40, WHITE)
        band(ch, pts[::-1], y - 0.50, y + 0.40, SHADE)
        ch.at(*c, "tile").face([(p[0], y - 0.50, p[1]) for p in pts], SHADE, (0.0, -1.0, 0.0))
        ch.at(*c).face([(p[0], y + 0.03, p[1]) for p in pts], f4(ROOF), (0.0, 1.0, 0.0))
        railing(ch, pts[::2], y + 0.40, 0.26, f4(STEEL), step=0.5, w=0.025)
        top = y + 1.15
        for g in (-1.0, 1.0):
            ch.at(XW, z0, "tile").face([(XW + 0.05 * g, y, z0), (XW + 0.05 * g, y, z1 - 1.9), (XW + 0.05 * g, top, z0)], WHITE, (g, 0.0, 0.0))
        railing(ch, [(CW - 0.12, z0 + 0.1), (CW - 0.12, z1 - 0.1)], y + PARAPET, 0.3, f4(STEEL))


def _east_wing(ch):
    """Its west side (towards the court), its tall white end with the round balconies at the corner."""
    H = TOP + PARAPET
    w = Wall(ch, (CE, COURT), (-1.0, 0.0), 35)                      # s from the north
    L = FRONT - COURT
    w.quad(0.0, L, 0.0, H, 0.0, WHITE, "tile")
    _wing_windows(w, 0.1, L - 0.1, FLOORS, 600, tall=True)
    for y, a, b in ((shade_y(2), 0.45, L + 0.3), (shade_y(4), 0.3, L - 0.1), (shade_y(6), 0.3, L - 0.1), (TOP - 0.25, 0.3, L - 0.1)):
        louvre(w, a, b, y)
    f = Wall(ch, (CE, FRONT), (0.0, 1.0), 36)                       # the end, from the west: a slab taller than the roof
    f.box(-0.02, EE.WING - 0.75, 0.0, H + 0.7, -0.55, 0.22, WHITE, "tile", sides="ftlrk", tcol=SHADE)
    f.quad(EE.WING - 0.75, EE.WING, 0.0, H, 0.0, WHITE, "tile")
    s0 = EE.WING - 1.35
    for k in range(FLOORS):                                         # small windows, one over the other
        y = level(k)
        f.window(s0, s0 + 0.32, y + (0.55 if k else 0.8), y + (1.35 if k < 4 else 1.1), 700 + k, cols=2, transom=0.0, out=0.25, frame=FRAME)
    for k in range(3, FLOORS):                                      # the round balconies at the corner
        y, c = level(k), (XE - 0.1, FRONT - 0.2)
        pts = arc(c[0], c[1], 0.85, 0.85, -math.pi * 0.5, math.pi * 0.62, 12)
        band(ch, pts[::-1], y - 0.10, y + 0.50, WHITE)
        band(ch, pts, y - 0.10, y + 0.50, SHADE)
        xe, ze = pts[-1]                                            # (where it ends: straight back to the wall)
        for g, col in ((-1.0, WHITE), (1.0, SHADE)):
            ch.at(XE, FRONT, "tile").face([(xe, y - 0.10, FRONT), (xe, y - 0.10, ze), (xe, y + 0.50, ze), (xe, y + 0.50, FRONT)], col, (g, 0.0, 0.0))
        for p, q in zip(pts, pts[1:]):
            for yy, up in ((y - 0.10, False), (y + 0.02, True)):
                ch.at(XE, FRONT, "tile").face([(p[0], yy, p[1]), (q[0], yy, q[1]), (xe, yy, FRONT)], SHADE, (0.0, 1.0 if up else -1.0, 0.0))
    louvre(f, -0.4, EE.WING - 0.8, shade_y(2), d=0.6)


# ---------------------------------------------------------------------------------------------- the tower
FOLD, EDGE, HALF = 0.62, 0.16, 1.42            # the screens: how far they stand out in the middle / at their outer edge, their width


def _tower(ch):
    hw, z0 = EE.TOWER_HW, EE.TOWER_Z
    t = TOP + PARAPET
    d = z0 - COURT
    Wall(ch, (CX + hw, z0), (1.0, 0.0), 42).quad(0.0, d, 0.0, t, 0.0, WHITE, "tile")      # its sides
    Wall(ch, (CX - hw, COURT), (-1.0, 0.0), 41).quad(0.0, d, 0.0, t, 0.0, WHITE, "tile")
    w = Wall(ch, (CX - hw, z0), (0.0, 1.0), 40)
    h0, h1 = HALL[0], HALL[1]                                       # (with the glass doors into the hall: _hall)
    for s0, s1, y0, y1 in ((0.0, h0, 0.0, t), (h1, 2 * hw, 0.0, t), (h0, h1, 0.0, TERRACE), (h0, h1, HALL_TOP, t)):
        w.quad(s0, s1, y0, y1, 0.0, WHITE, "tile")
    for sg in (-1, 1):
        _half(w, sg, t)
    x, _y, z = w.p(hw, 0.0, FOLD + 0.05)                            # the white post in the fold
    ch.at(x, z).obox((x, level(2) - 0.4, z), (x, t + 0.4, z), 0.07, 0.07, PAINT)
    # (no windows on its first floor: the portico stands before it - they showed under its roof, over the doors)
    louvre(w, -0.15, 2 * hw + 0.15, shade_y(2) - 0.02, d=0.34)
    roof(ch, [(CX - hw, COURT - 0.5), (CX + hw, COURT - 0.5), (CX + hw, z0), (CX - hw, z0)], t, f4(ROOF))


def _half(w, sg, t):
    """One half of the tower's front: the screen, a strip of windows, a column of panels (a = metres from the middle)."""
    hw = EE.TOWER_HW

    def S(a):
        return hw + sg * a

    def P(a, y):                                                    # a point of the screen
        return (S(a), y, FOLD + (EDGE - FOLD) * a / HALF)
    for k in range(2, FLOORS - 1):                                  # the windows between the screen and the column
        y = level(k)
        p, q = sorted((S(0.86), S(1.02)))
        w.window(p, q, y + 0.40, y + 1.30, 800 + k * 4 + sg, cols=1, transom=0.5, frame=FRAME)
        p, q = sorted((S(1.06), S(1.36)))
        w.window(p, q, y + 0.40, y + 1.30, 840 + k * 4 + sg, cols=2, transom=0.5, frame=FRAME)
    p, q = sorted((S(HALF), S(hw + 0.16)))                          # the column of panels
    y0, yt = level(2) - 0.2, t + 0.95
    w.box(p, q, y0, yt, -0.2, EDGE, SCREEN, "tile", sides="ftblrk")
    n = int((yt - y0) / 0.4)
    for i in range(1, n):
        yy = y0 + (yt - y0) * i / n
        w.quad(p, q, yy - 0.008, yy + 0.008, EDGE + 0.005, f4(SCREEN_D))
    m = (p + q) / 2
    w.quad(m - 0.006, m + 0.006, y0, yt, EDGE + 0.005, f4(SCREEN_D))
    # the screen: from the fold in the middle back to its outer edge; at the top it runs on over the windows to the
    # column, its upper edge rising outwards
    nx, nz = sg * (FOLD - EDGE) / HALF, 1.0
    ln = math.hypot(nx, nz)
    nrm = (w.u[0] * nx / ln + w.n[0] * nz / ln, 0.0, w.u[1] * nx / ln + w.n[1] * nz / ln)
    b, yb, ym, yi, yo = 0.80, level(2) + 0.05, level(FLOORS - 1) - 0.1, t + 0.35, t + 0.9
    w.poly([P(0.0, yb), P(b, yb), P(b, ym), P(0.0, ym)], SCREEN_L, "tile", nrm)
    w.poly([P(0.0, ym), P(HALF, ym), P(HALF, yo), P(0.0, yi)], SCREEN, "tile", nrm)
    back = tuple(-c for c in nrm)
    w.poly([P(0.0, t - 0.3), P(HALF, t - 0.3), P(HALF, yo), P(0.0, yi)], SCREEN, "tile", back)
    for a, y in ((b, yb), (HALF, ym)):                              # (its thickness: side and underside)
        o = P(a, y)[2]
        hi = ym if a == b else yo
        w.poly([(S(a), y, 0.0), (S(a), y, o), (S(a), hi, o), (S(a), hi, 0.0)], f4(SCREEN_D), nrm=(w.u[0] * sg, 0.0, w.u[1] * sg))
    w.poly([P(0.0, yb), P(b, yb), (S(b), yb, 0.0), (S(0.0), yb, 0.0)], f4(SCREEN_D), nrm=(0.0, -1.0, 0.0))
    w.poly([P(b, ym), P(HALF, ym), (S(HALF), ym, 0.0), (S(b), ym, 0.0)], f4(SCREEN_D), nrm=(0.0, -1.0, 0.0))

    def line(a0, y_0, a1, y_1, th, col, out=0.008):
        A, B = P(a0, y_0), P(a1, y_1)
        w.at(A[0], "trim").obox(w.p(A[0], A[1], A[2] + out), w.p(B[0], B[1], B[2] + out), th, 0.010, f4(col))

    def edge(a):                                                    # (the height of its upper edge)
        return yi + (yo - yi) * a / HALF
    for i in range(1, 4):                                           # the joints
        line(b * i / 4, yb, b * i / 4, edge(b * i / 4), 0.012, SCREEN_D)
    rows = int((yi - yb) / 0.40)
    for i in range(1, rows + 1):
        yy = yb + 0.40 * i
        line(0.0, yy, b if yy < ym else HALF, yy, 0.010, SCREEN_D)
    for i in range(4):
        a = b + (HALF - b) * i / 4
        line(a, ym, a, edge(a), 0.010, SCREEN_D)
    glass = tile(hexrgb("#a3a298"), "white")
    for k in range(2, FLOORS - 1):                                  # the windows that shine through
        y = level(k)
        for u, v in ((0.10, 0.36), (0.44, 0.72)):
            w.poly([(s, yy, o + 0.005) for s, yy, o in (P(u, y + 0.45), P(v, y + 0.45), P(v, y + 1.25), P(u, y + 1.25))], glass, "tile", nrm)
            line((u + v) / 2, y + 0.45, (u + v) / 2, y + 1.25, 0.016, BAR, 0.011)
            line(u, y + 0.852, v, y + 0.852, 0.018, BAR, 0.011)


# ---------------------------------------------------------------------------------------------- the entrance
def _entrance(app, ch):
    Y = TERRACE
    b = ch.at(CX, COURT)
    g = ch.at(CX, STEPS, "ground")
    g.rect((CW, STEPS, CE, FRONT + 0.6), 0.016, f4(PAVE))            # the court's paving, the wooden deck on the axis
    g.rect((CX - 0.75, STEPS + 0.2, CX + 0.75, FRONT + 0.9), 0.045, f4(WOOD))
    for i in range(1, 10):
        zz = STEPS + 0.2 + (FRONT + 0.7 - STEPS) * i / 10
        g.rect((CX - 0.75, zz - 0.008, CX + 0.75, zz + 0.008), 0.050, f4(mix(WOOD, (0, 0, 0), 0.3)))
    for sx in (-1, 1):
        for x in (CX + sx * 0.82, CX + sx * 1.75):
            g.rect((x - 0.03, STEPS, x + 0.03, FRONT + 0.6), 0.030, f4(GRANITE))
    b.box(CX, (COURT + TERRACE_Z) / 2, CE - CW, TERRACE_Z - COURT, Y, f4(STEP), tcol=f4(PAVE))         # the terrace
    n = 5                                                           # the steps, on both sides of the green ramp
    for i in range(n):
        z0, z1 = (TERRACE_Z + (STEPS - TERRACE_Z) * (n - i - j) / n for j in (1, 0))
        h = Y * (i + 1) / (n + 1)
        for x0, x1 in ((STEPS_W, CX - 0.62), (CX + 0.62, EE.RAMP[0])):
            b.box((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, h, f4(mix(STEP, (255, 255, 255), 0.06 * i)))
    z0, z1 = STEPS - 0.05, TERRACE_Z - 0.75                         # the ramp of turf between two stepped white walls
    y0, y1 = 0.06, Y + 0.16
    b.face([(CX - 0.46, y0, z0), (CX + 0.46, y0, z0), (CX + 0.46, y1, z1), (CX - 0.46, y1, z1)], f4(TURF), (0.0, 0.93, 0.36))
    b.face([(CX - 0.46, 0.0, z0), (CX + 0.46, 0.0, z0), (CX + 0.46, y0, z0), (CX - 0.46, y0, z0)], f4(TURF), (0.0, 0.0, 1.0))
    b.face([(CX - 0.46, Y, z1), (CX + 0.46, Y, z1), (CX + 0.46, y1, z1), (CX - 0.46, y1, z1)], f4(TURF), (0.0, 0.0, -1.0))
    for sx in (-1, 1):
        for i in range(4):
            za, zb = z0 + (z1 - z0) * i / 4, z0 + (z1 - z0) * (i + 1) / 4
            ch.at(CX, z0, "tile").box(CX + sx * 0.54, (za + zb) / 2, 0.16, abs(zb - za), 0.34 + (Y + 0.12) * (i + 0.6) / 4, WHITE)
    _portico(app, ch, b)
    # ---- the ramp along the east wing, its rails
    rx0, rz0, rx1, rz1 = EE.RAMP
    gr = f4(GRANITE)
    b.face([(rx0, 0.05, rz1), (rx1, 0.05, rz1), (rx1, Y, rz0), (rx0, Y, rz0)], f4(PAVE), (0.0, 0.97, 0.24))
    b.box((rx0 + rx1) / 2, (rz0 + TERRACE_Z) / 2, rx1 - rx0, rz0 - TERRACE_Z, Y, gr, tcol=f4(PAVE))
    for x, nx in ((rx0, -1.0), (rx0 + 0.12, 1.0)):
        b.face([(x, 0.0, rz1), (x, 0.0, rz0), (x, Y + 0.18, rz0), (x, 0.2, rz1)], gr, (nx, 0.0, 0.0))
    b.face([(rx0, 0.2, rz1), (rx0 + 0.12, 0.2, rz1), (rx0 + 0.12, Y + 0.18, rz0), (rx0, Y + 0.18, rz0)], gr, (0.0, 0.97, 0.24))
    b.box(rx0 + 0.06, rz1, 0.12, 0.08, 0.22, gr)
    for x in (rx0 + 0.06, rx1 - 0.12):
        for h in (0.45, 0.85):
            b.rod((x, 0.05 + h, rz1 + 0.1), (x, Y + h, rz0), 0.035, 0.035, f4(STEEL))
            b.rod((x, Y + h, rz0), (x, Y + h, TERRACE_Z - 0.8), 0.035, 0.035, f4(STEEL))
        for i in range(6):
            t = i / 5
            zz, yy = rz1 + 0.1 + (rz0 - rz1 - 0.1) * t, 0.05 + (Y - 0.05) * t
            b.rod((x, yy, zz), (x, yy + 0.85, zz), 0.035, 0.035, f4(STEEL))
    # ---- the planter with benches along the west wing
    px0, pz0, px1, pz1 = EE.PLANTER
    wood = f4(hexrgb("#4a3b34"))
    b.box((px0 + px1) / 2, (pz0 + pz1) / 2, px1 - px0, pz1 - pz0, 0.5, f4(hexrgb("#e4e4e0")), tcol=gr)
    for i in range(3):
        zz = pz0 + 0.35 + i * 0.6
        b.box(px0 + 0.45, zz, 0.5, 0.5, 0.06, wood, y0=0.62)
        for dz in (-0.2, 0.2):
            b.box(px0 + 0.45, zz + dz, 0.42, 0.05, 0.12, wood, y0=0.5)
        b.box(px0 + 0.22, zz, 0.06, 0.5, 0.42, wood, y0=0.62)
    b.box((CW + STEPS_W) / 2, (TERRACE_Z + STEPS) / 2, STEPS_W - CW, STEPS - TERRACE_Z, 0.95, f4(hexrgb("#e4e4e0")), tcol=gr)     # (beside the steps)
    # ---- behind the building: the car park
    p = ch.at(CX, BACK - 4.5, "ground")
    p.rect((XW + 4.2, BACK - 5.6, XE + 0.5, BACK - 2.9), 0.018, f4(hexrgb("#55575b")))
    for i in range(6):
        x = XW + 4.6 + i * 1.75
        p.rect((x - 0.04, BACK - 5.5, x + 0.04, BACK - 3.5), 0.030, f4(hexrgb("#e6e6e2")))


def _portico(app, ch, b):
    """A white frame before the doors, the name on its blue board, the cube on its roof."""
    Y = TERRACE
    x0, zf, x1, y0, y1 = EE.PORTICO
    zm, depth = (zf + EE.TOWER_Z) / 2, zf - EE.TOWER_Z
    white = ch.at(CX, zf, "tile")
    white.box((x0 + x1) / 2, zm, x1 - x0, depth, y1 - y0, WHITE, y0=y0, tcol=SHADE)
    white.box(x0 + 0.13, zm, 0.26, depth, y0 - Y, WHITE, y0=Y)
    white.box(x1 - 0.42, zf - 0.55, 0.84, 1.1, y0 - Y, WHITE, y0=Y)
    for dx in (-0.95, 0.75):
        b.box(CX + dx, EE.TOWER_Z + 0.35, 0.22, 0.22, y0 - Y, f4(DARK), y0=Y)
    w = Wall(ch, (CX - EE.TOWER_HW, EE.TOWER_Z), (0.0, 1.0), 45)
    c = EE.TOWER_HW
    h0, h1 = HALL[0], HALL[1]
    for s0, s1, ya, yb in ((0.0, h0, Y, y0), (h1, 2 * c, Y, y0), (h0, h1, HALL_TOP, y0)):
        w.quad(s0, s1, ya, yb, 0.006, f4(DARK))
    for s0, s1 in ((x0 + 0.26 - (CX - c), 0.0), (2 * c, x1 - (CX - c))):    # (between the tower and the portico's sides:
        w.quad(s0, s1, Y, y0, 0.0, WHITE, "tile")                     #  you saw past the tower into the court)
    _doors(w, Y)
    _hall(w, Y)
    for j, a in enumerate((0.12, 2 * c - 0.67)):
        w.window(a, a + 0.55, Y + 0.5, y0 - 0.35, 870 + j, cols=2, transom=0.5, frame=DARKF)
    lamp = ch.at(CX, zf, "lamp")
    for dx in (-1.1, 0.0, 1.1):
        lamp.box(CX + dx, zm, 0.5, 0.09, 0.02, (1.0, 1.0, 1.0, 1.0), y0=y0 - 0.025)
    bx = x1 - 0.42
    b.box(bx, zf + 0.03, 0.46, 0.06, 1.5, f4(BOARD), y0=Y + 0.75)
    font = cjk_font()
    for i, t in enumerate("資電館" if font else "EECS"):
        app.world_text(t, bx, Y + 2.0 - i * (0.46 if font else 0.34), zf + 0.075, 0, 17 if font else 13, INK, (zone_of(CX, STEPS),),
                       *((font,) if font else ()))
    _cube(ch, CX, y1 + 1.02, zf - 0.75, 1.08)


def _doors(w, Y):
    """The glass doors into the hall: four tall panes, a transom over them, dark frames, two steel handles."""
    h0, h1 = HALL[0], HALL[1]
    bar, n = 0.06, 4
    pw = (h1 - h0 - (n + 1) * bar) / n
    dark = f4(DARK)
    for i in range(n + 1):
        s = h0 + i * (pw + bar)
        w.box(s, s + bar, Y, HALL_TOP, 0.0, 0.06, dark)
    for ya, yb in ((Y, Y + 0.06), (Y + 1.75, Y + 1.82), (HALL_TOP - 0.06, HALL_TOP)):
        w.box(h0, h1, ya, yb, 0.0, 0.06, dark, sides="ftb")
    for i in range(n):
        s = h0 + bar + i * (pw + bar)
        w.quad(s, s + pw, Y + 0.06, Y + 1.75, 0.03, GLASS, "glass")
        w.quad(s, s + pw, Y + 1.82, HALL_TOP - 0.06, 0.03, GLASS, "glass")
    m = (h0 + h1) / 2
    for s in (m - bar / 2 - 0.12, m + bar / 2 + 0.09):
        w.box(s, s + 0.03, Y + 0.75, Y + 1.35, 0.06, 0.10, f4(STEEL))


def _hall(w, Y):
    """The hall behind the glass doors (lit by its own lights, the layer "lobby"): a stone floor, a white ceiling with
    strips of light, two lifts in its back wall, a notice board - instead of the empty inside of the building."""
    a0, a1 = HALL[0] - HALL_SIDE, HALL[1] + HALL_SIDE
    d, yt = HALL[2], HALL_TOP
    hall = "lobby"
    w.flat(a0, a1, -d, 0.0, Y + 0.002, f4(hexrgb("#a9a49b")), True, hall)              # the floor, its joints
    for k in range(1, 6):
        o = -d * k / 6
        w.flat(a0, a1, o - 0.008, o + 0.008, Y + 0.004, f4(hexrgb("#8e8a82")), True, hall)
    for k in range(1, 5):
        s = a0 + (a1 - a0) * k / 5
        w.flat(s - 0.008, s + 0.008, -d, 0.0, Y + 0.004, f4(hexrgb("#8e8a82")), True, hall)
    w.flat(a0, a1, -d, 0.0, yt, f4(hexrgb("#e3e4e2")), False, hall)                    # the ceiling, its lights
    for o in (-0.6, -1.65, -2.7):
        w.flat(a0 + 0.35, a1 - 0.35, o - 0.07, o + 0.07, yt - 0.01, (1.0, 1.0, 1.0, 1.0), False, "lamp")
    w.side(a0, Y, yt, -d, 0.0, f4(hexrgb("#d6d3cc")), True, hall)                       # the side walls
    w.side(a1, Y, yt, -d, 0.0, f4(hexrgb("#d6d3cc")), False, hall)
    w.quad(a0, a1, Y, yt, -d, f4(hexrgb("#e6e3dc")), hall)                              # the back wall
    w.quad(a0, a1, Y, Y + 0.12, -d + 0.005, f4(hexrgb("#6f6c66")), hall)                # (its skirting)
    m = (a0 + a1) / 2
    for s0 in (m - 1.05, m + 0.15):                                                     # the lifts
        w.quad(s0 - 0.08, s0 + 0.98, Y, Y + 2.12, -d + 0.006, f4(hexrgb("#7d8186")), hall)
        w.quad(s0, s0 + 0.9, Y, Y + 2.04, -d + 0.01, f4(hexrgb("#b8bcc0")), hall)
        w.quad(s0 + 0.445, s0 + 0.455, Y, Y + 2.04, -d + 0.014, f4(hexrgb("#7d8186")), hall)
        w.quad(s0 + 1.0, s0 + 1.06, Y + 1.0, Y + 1.14, -d + 0.01, f4(hexrgb("#2b2c30")), hall)
    for s, right in ((a0, True), (a1, False)):                                          # a notice board on each side
        g = 1.0 if right else -1.0
        o0, o1 = -d + 0.6, -d + 1.9
        for oa, ob, ya, yb, col, k in ((o0, o1, Y + 0.95, Y + 1.85, "#4a5a6a", 0.004), (o0 + 0.08, o1 - 0.08, Y + 1.03, Y + 1.77, "#f1efe8", 0.008)):
            w.poly(((s + g * k, ya, oa), (s + g * k, ya, ob), (s + g * k, yb, ob), (s + g * k, yb, oa)), f4(hexrgb(col)), hall,
                   (w.u[0] * g, 0.0, w.u[1] * g))


def _cube(ch, x, y, z, a):
    """The wire cube that stands on one of its corners."""
    b, h, n = ch.at(x, z, "trim"), a / 2, 6
    r3, r2, r6 = math.sqrt(3), math.sqrt(2), math.sqrt(6)
    ct, st = math.cos(0.5), math.sin(0.5)

    def R(p):                                                       # (its long diagonal upright, then turned a little)
        u, v, up = (p[0] - p[1]) / r2, (p[0] + p[1] - 2 * p[2]) / r6, sum(p) / r3
        return (x + u * ct - v * st, y + up, z + u * st + v * ct)
    col = f4(hexrgb("#e9ecef"))
    for axis in range(3):
        o1, o2 = (axis + 1) % 3, (axis + 2) % 3
        for side in (-1, 1):
            for i in range(n + 1):
                for fix, run in ((o1, o2), (o2, o1)):
                    p, q = [0.0] * 3, [0.0] * 3
                    p[axis] = q[axis] = side * h
                    p[fix] = q[fix] = -h + a * i / n
                    p[run], q[run] = -h, h
                    b.rod(R(p), R(q), 0.024, 0.024, col, n=3)
    b.rod((x, EE.PORTICO[4], z), (x, y - a * r3 / 2 + 0.1, z), 0.06, 0.06, col)


# ---------------------------------------------------------------------------------------------- the roofs
def _roofs(ch):
    nx0, nx1, nf = EE.NOTCH
    nz, r = EE.NOTCH_Z, f4(ROOF)
    roof(ch, [(nx1, BACK), (XE, BACK), (XE, COURT), (nx1, COURT)], TOP, r)
    roof(ch, [(XW, nz), (nx1, nz), (nx1, COURT), (XW, COURT)], TOP, r)
    roof(ch, [(nx0, BACK), (nx1, BACK), (nx1, nz), (nx0, nz)], level(nf), r)
    roof(ch, [(CE, COURT), (XE, COURT), (XE, FRONT), (CE, FRONT)], TOP, r)
    for z0, z1, n in EE.WEST:
        roof(ch, [(XW, z0), (CW, z0), (CW, z1), (XW, z1)], level(n), r)
    H = TOP + PARAPET                                               # the inside of the parapets
    Wall(ch, (XE - 0.02, BACK), (-1.0, 0.0), 9).quad(0.0, FRONT - BACK, TOP, H, 0.0, SHADE, "tile")
    Wall(ch, (CE + 0.02, FRONT), (1.0, 0.0), 9).quad(0.0, FRONT - COURT, TOP, H, 0.0, SHADE, "tile")
    Wall(ch, (nx1, BACK + 0.02), (0.0, 1.0), 9).quad(0.0, XE - nx1, TOP, H, 0.0, SHADE, "tile")
    Wall(ch, (CE, COURT - 0.02), (0.0, -1.0), 9).quad(0.0, CE - CW, TOP, H, 0.0, SHADE, "tile")
    for z0, z1, n in EE.WEST:
        y = level(n)
        Wall(ch, (XW + 0.02, z1), (1.0, 0.0), 9).quad(0.0, z1 - z0, y, y + PARAPET, 0.0, SHADE, "tile")
        Wall(ch, (CW - 0.02, z0), (-1.0, 0.0), 9).quad(0.0, z1 - z0, y, y + PARAPET, 0.0, SHADE, "tile")
    for x, z, ww, dd, hh in ((CX + 3.6, BACK + 2.2, 2.2, 1.8, 1.3), (CX - 3.2, BACK + 2.0, 1.4, 1.2, 1.0)):    # rooms on the roof
        ch.at(x, z, "tile").box(x, z, ww, dd, hh, WHITE, y0=TOP, tcol=SHADE)
    railing(ch, [(XE - 0.2, BACK + 0.2), (XE - 0.2, FRONT - 0.5)], H - 0.05, 0.4, f4(STEEL))

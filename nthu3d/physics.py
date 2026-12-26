"""Physics in 3D, after photos of the real one, 物理館 (its plan: nthu/physics.py).

Grey concrete in a grid of pilasters and floor bands, in every bay a window under a round arch, air conditioners
under some of them; a heavy cornice.  The two end towers rise a storey higher into an open cage of posts and beams;
a band of teal glass runs across their fronts.  In the middle of the front the curved canopy of weathered concrete
on four round columns over the green-framed glass doors, slim cypresses either side; a glass side door at the east
end with a wheelchair sign; a shed of corrugated metal at the back.
"""

import math

from nthu import physics as PH

from .util import f4, hexrgb, mix
from .walls import lit, tile, Wall, wbox

CONC, CONC_D = tile(hexrgb("#bdbbb4"), "white"), tile(hexrgb("#a9a7a0"), "white")
STAINED = f4(hexrgb("#83837d"))
FRAME = hexrgb("#e8e8e2")
TEAL = (0.36, 0.7, 0.68, 1.0)
X0, X1, Z0, Z1 = PH.X0, PH.X1, PH.Z0, PH.Z1
LV, TOP = PH.LEVEL, PH.TOP
UP = TOP + PH.TOWER_UP                                              # the towers' roofs
BAY = (X1 - X0) / PH.BAYS
TW = BAY * PH.TOWER_BAYS                                            # a tower's width (along the front)


def build_physics(app):
    ch = app._chunks
    L, D = X1 - X0, Z1 - Z0
    front = Wall(ch, (X0, Z1), (0.0, 1.0), 81)
    back = Wall(ch, (X1, Z0), (0.0, -1.0), 82)
    way_in = (PH.CANOPY[0] - X0, PH.CANOPY[1] - X0, 2 * LV)        # (under the canopy: the doors, _entrance)
    for w in (front, back):                                         # the long sides: towers at both ends, the middle
        for s0, s1, top, n in ((0.0, TW, UP, PH.TOWER_BAYS), (TW, L - TW, TOP, PH.BAYS - 2 * PH.TOWER_BAYS),
                               (L - TW, L, UP, PH.TOWER_BAYS)):
            facade(w, s0, s1, n, top, teal=w is front and top > TOP, opening=way_in if w is front else None)
    sd = Z1 - PH.SIDE_DOOR_Z                                        # (the side door, along the east end)
    facade(Wall(ch, (X0, Z0), (-1.0, 0.0), 83), 0.0, D, PH.END_BAYS, UP)                   # the ends (all tower)
    east = Wall(ch, (X1, Z1), (1.0, 0.0), 84)
    facade(east, 0.0, D, PH.END_BAYS, UP, opening=(sd - 1.05, sd + 1.05, 2 * LV))
    _side_door(east, sd)
    for x0, x1, y in ((X0, X0 + TW, UP), (X0 + TW, X1 - TW, TOP), (X1 - TW, X1, UP)):     # the roofs, cornices, cages
        ch.at((x0 + x1) / 2, (Z0 + Z1) / 2, "solid").face([(x0, y, Z0), (x1, y, Z0), (x1, y, Z1), (x0, y, Z1)],
                                                          f4(hexrgb("#9e9c96")), (0.0, 1.0, 0.0))
        wbox(ch, x0 - 0.22, x1 + 0.22, y - 0.05, y + 0.32, Z0 - 0.22, Z0 + 0.1, CONC_D, "tile")
        wbox(ch, x0 - 0.22, x1 + 0.22, y - 0.05, y + 0.32, Z1 - 0.1, Z1 + 0.22, CONC_D, "tile")
        for x in (x0, x1):
            wbox(ch, x - 0.22, x + 0.22 if y > TOP else x - 0.01, y - 0.05, y + 0.32, Z0 - 0.22, Z1 + 0.22, CONC_D, "tile")
        if y > TOP:
            _cage(ch, x0, x1)
    for x, z, g in ((X0 + TW, Z1, 1.0), (X1 - TW, Z0, -1.0)):       # (the towers' inner sides, over the roof between them)
        Wall(ch, (x, z), (g, 0.0), 86).quad(0.0, D, TOP, UP, 0.0, CONC, "tile")
    _entrance(ch, front)
    _cypresses(ch)
    _shed(ch)
    # ---- what the camera keeps out of
    for r, y0, y1 in (((X0, Z0, X1, Z1), 0.0, TOP + 0.3), ((X0, Z0, X0 + TW, Z1), TOP, UP + PH.CAGE),
                      ((X1 - TW, Z0, X1, Z1), TOP, UP + PH.CAGE), (PH.SHED, 0.0, PH.SHED_H)):
        x0, z0, x1, z1 = r
        app.guard.box([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1)
    c0, c1, out, h = PH.CANOPY
    app.guard.box([(c0, Z1), (c1, Z1), (c1, Z1 + out), (c0, Z1 + out)], h - 0.05, h + 0.95)
    for x in PH.COLUMNS:
        r = PH.COL_R
        app.guard.box([(x - r, PH.COL_Z - r), (x + r, PH.COL_Z - r), (x + r, PH.COL_Z + r), (x - r, PH.COL_Z + r)], 0.0, h)


def facade(w, s0, s1, bays, top, teal=False, opening=None):
    """The concrete grid from s0 to s1 along wall w, up to `top`: pilasters, floor bands, arched windows (on the
    towers' fronts a band of teal glass at storey PH.TEAL).  opening = (from s, to s, up to y): plain wall there for a
    door (the storeys are lower than a door is high)."""
    o0, o1, oy = opening or (0.0, 0.0, 0.0)

    def pieces(a, c, y):                                            # (a .. c along the wall, but for the opening)
        if y >= oy or c <= o0 or a >= o1:
            return [(a, c)]
        return [p for p in ((a, min(c, o0)), (max(a, o1), c)) if p[1] - p[0] > 0.01]

    def ends(a, c):                                                 # (a band's ends: only where no pilaster closes it)
        return ("l" if a > s0 else "") + ("r" if c < s1 else "")
    w.quad(s0, s1, 0.0, top, 0.0, CONC, "tile")
    b = (s1 - s0) / bays
    for i in range(bays + 1):
        s = s0 + b * i
        y0 = oy if o0 - 0.12 <= s <= o1 + 0.12 else 0.0
        w.box(max(s0, s - 0.11), min(s1, s + 0.11), y0, top, 0.0, 0.16, CONC, "tile", sides="flr" + ("b" if y0 else ""))
    storeys = int(round(top / LV))
    for k in range(1, storeys):
        y = k * LV
        for a, c in pieces(s0, s1, y):
            w.box(a, c, y - 0.08, y + 0.08, 0.0, 0.13, CONC_D, "tile", sides="ftb" + ends(a, c))
    for a, c in pieces(s0, s1, 0.0):
        w.box(a, c, 0.0, 0.35, 0.0, 0.08, CONC_D, "tile", sides="ft" + ends(a, c))  # (the plinth)
    for k in range(storeys):
        y = k * LV
        if teal and k == PH.TEAL:                                   # one wide window of teal glass across the bays
            for i in range(bays):
                a, c = s0 + b * i + 0.16, s0 + b * (i + 1) - 0.16
                w.quad(a - 0.02, c + 0.02, y + 0.28, y + 1.12, 0.012, f4(FRAME))
                w.quad(a, c, y + 0.3, y + 1.1, 0.02, TEAL, "win_on" if lit(w.key, k, i) < 50 else "win_off")
                w.quad((a + c) / 2 - 0.02, (a + c) / 2 + 0.02, y + 0.3, y + 1.1, 0.03, f4(FRAME))
            continue
        for i in range(bays):
            m = s0 + b * (i + 0.5)
            if y < oy and o0 <= m <= o1:
                continue
            _arched(w, m, y, min(0.36, b / 2 - 0.2), k * 17 + i)
            if lit(w.key, k, i, 4) < 20 and k:
                w.aircon(m - 0.24, y + 0.06, w=0.46, h=0.26, pipe=0)


def _arched(w, m, y, r, seed):
    """A window under a round arch: a recess, a tall rectangle of glass with a sill, the half-round pane over it."""
    on = lit(w.key, seed, 3) < 45
    y0, y1 = y + 0.3, y + LV - 0.18 - r                             # (the rectangle; the arch over it up to y1 + r)
    rim = f4(FRAME)
    w.quad(m - r - 0.06, m + r + 0.06, y0 - 0.06, y1, 0.008, rim)
    _half(w, m, y1, r + 0.06, 0.008, rim)
    sh = 0.55 + 0.25 * (lit(w.key, seed, 7) % 40) / 40.0
    w.glass(m - r, m - 0.025, y0, y1 - 0.03, 0.015, sh, on)
    w.glass(m + 0.025, m + r, y0, y1 - 0.03, 0.015, sh, on)
    _half(w, m, y1, r, 0.015, (0.56, 0.56, 0.555, 1.0), "win_on" if on else "win_off")
    w.quad(m - 0.025, m + 0.025, y1 - 0.03, y1 + r - 0.02, 0.02, rim)                   # (the muntins)
    w.quad(m - r, m + r, y1 - 0.03, y1, 0.02, rim)
    w.box(m - r - 0.1, m + r + 0.1, y0 - 0.1, y0 - 0.03, 0.0, 0.1, CONC_D, "tile")               # (the sill)


def _half(w, m, y, r, out, col, layer="solid", n=10):
    w.poly([(m + r, y, out)] + [(m + r * math.cos(math.pi * i / n), y + r * math.sin(math.pi * i / n), out)
                                for i in range(1, n)] + [(m - r, y, out)], col, layer)


def _side_door(w, m):
    """The glass side door at the foot of the east end, a slab over it, the wheelchair sign beside it."""
    w.quad(m - 0.75, m + 0.75, 0.0, 2.2, 0.01, f4(hexrgb("#3c3f42")))
    w.quad(m - 0.68, m + 0.68, 0.0, 2.12, 0.02, (0.45, 0.5, 0.52, 1.0), "win_on")
    w.quad(m - 0.02, m + 0.02, 0.0, 2.12, 0.03, f4(hexrgb("#3c3f42")))
    w.box(m - 1.0, m + 1.0, 2.35, 2.5, 0.0, 0.7, CONC_D, "tile")
    w.quad(m - 1.0, m - 0.78, 1.05, 1.3, 0.02, f4(hexrgb("#2160b8")))
    w.disc(m - 0.89, 1.22, 0.03, 0.025, f4((245, 245, 245)), n=8)
    w.quad(m - 0.915, m - 0.865, 1.09, 1.18, 0.025, f4((245, 245, 245)))


def _cage(ch, x0, x1):
    """The open cage on top of a tower: posts at its corners and halfway, beams round it at two heights, beams across."""
    y0, y1 = UP + 0.32, UP + PH.CAGE
    t = 0.26
    xm, zm = (x0 + x1) / 2, (Z0 + Z1) / 2
    for x in (x0, xm, x1):
        for z in (Z0, zm, Z1):
            if (x, z) != (xm, zm):
                wbox(ch, x - t / 2, x + t / 2, y0, y1, z - t / 2, z + t / 2, CONC, "tile")
    for y, h in ((y1 - 0.3, 0.3), (y0 + 0.75, 0.2)):
        for z in (Z0, Z1):
            wbox(ch, x0 - t / 2, x1 + t / 2, y, y + h, z - t / 2, z + t / 2, CONC, "tile")
        for x in (x0, x1):
            wbox(ch, x - t / 2, x + t / 2, y, y + h, Z0, Z1, CONC, "tile")
    for z in (Z0 + (Z1 - Z0) / 3, Z0 + 2 * (Z1 - Z0) / 3):        # (across the top)
        wbox(ch, x0, x1, y1 - 0.24, y1 - 0.04, z - 0.1, z + 0.1, CONC, "tile")
    wbox(ch, xm - 0.1, xm + 0.1, y1 - 0.24, y1 - 0.04, Z0, Z1, CONC, "tile")


def _entrance(ch, front):
    """The curved canopy on its round columns, the glass doors under it in green frames, the light."""
    c0, c1, out, h = PH.CANOPY
    n = 8

    def top(o):
        return h + 0.3 + 0.8 * (o / out) ** 2.5

    def bot(o):
        return h + 0.42 * (o / out) ** 2.5

    s0, s1 = c0 - X0, c1 - X0
    for i in range(n):
        a, b = out * i / n, out * (i + 1) / n
        front.poly(((s0, top(a), a), (s1, top(a), a), (s1, top(b), b), (s0, top(b), b)), STAINED, "solid",
                   _nrm(top, a, b, 1.0))
        front.poly(((s0, bot(a), a), (s0, bot(b), b), (s1, bot(b), b), (s1, bot(a), a)), STAINED, "solid",
                   _nrm(bot, a, b, -1.0))
        for s, g in ((s0, -1.0), (s1, 1.0)):                        # (its ends)
            front.poly(((s, bot(a), a), (s, bot(b), b), (s, top(b), b), (s, top(a), a)), STAINED, "solid", (g, 0.0, 0.0))
    front.quad(s0, s1, bot(out), top(out), out, f4(mix(hexrgb("#83837d"), (60, 60, 58), 0.3)))   # (its front edge)
    for x in PH.COLUMNS:
        ch.at(x, PH.COL_Z, "solid").prism(x, PH.COL_Z, PH.COL_R, 0.0, bot(PH.COL_Z - Z1) + 0.02, STAINED, n=12)
    m = PH.DOOR_X - X0                                              # the doors: glass in dark green frames, lit inside
    green = f4(hexrgb("#2e5a3e"))
    front.quad(m - 1.1, m + 1.1, 0.0, 2.6, 0.01, green)
    front.quad(m - 1.0, m + 1.0, 0.0, 2.1, 0.02, (0.55, 0.57, 0.52, 1.0), "win_on")
    front.quad(m - 1.0, m + 1.0, 2.18, 2.52, 0.02, (0.5, 0.52, 0.5, 1.0), "win_on")
    for s in (m - 1.0, m - 0.5, m, m + 0.5, m + 1.0):
        front.quad(s - 0.03, s + 0.03, 0.0, 2.52, 0.03, green)
    for s in (m - 2.1, m + 1.55):                                   # (windows either side under the canopy)
        front.quad(s, s + 0.55, 0.6, 2.3, 0.01, green)
        front.glass(s + 0.05, s + 0.5, 0.65, 2.25, 0.02, 0.6, True)
    lx, lz = PH.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, h - 0.06, lz, 0.1, f4((255, 246, 220)))


def _nrm(f, a, b, up):
    """The normal of the canopy's curved top (up=1) or underside (-1) between a and b out from the wall."""
    dy = f(b) - f(a)
    ln = math.hypot(dy, b - a)
    return (0.0, up * (b - a) / ln, -up * dy / ln)


def _cypresses(ch):
    for i, (x, z) in enumerate(PH.CYPRESS):
        g = ch.at(x, z, "solid")
        col = f4(mix(hexrgb("#2f5a2c"), (60, 100, 50), 0.12 * (i % 3)))
        g.prism(x, z, 0.08, 0.0, 0.5, f4(hexrgb("#5a4030")))
        g.cone(x, z, PH.CYP_R, 0.3, PH.CYP_H * 0.75, col, n=10)
        g.cone(x, z, PH.CYP_R * 0.8, 1.2, PH.CYP_H - 1.2, col, n=10)
        wbox(ch, x - 0.5, x + 0.5, 0.0, 0.12, z - 0.5, z + 0.5, hexrgb("#7a6a58"))


def _shed(ch):
    """The shed of blue-grey corrugated metal at the back: ribs down its walls, a window, a door."""
    x0, z0, x1, z1 = PH.SHED
    H = PH.SHED_H
    wbox(ch, x0, x1, 0.0, H, z0, z1, hexrgb("#6f8191"))
    rib = hexrgb("#5d6e7d")
    x = x0 + 0.12
    while x < x1 - 0.05:
        wbox(ch, x - 0.025, x + 0.025, 0.0, H, z0 - 0.03, z0, rib)
        x += 0.16
    z = z0 + 0.12
    while z < z1 - 0.05:
        for xx in (x0 - 0.03, x1):
            wbox(ch, xx, xx + 0.03, 0.0, H, z - 0.025, z + 0.025, rib)
        z += 0.16
    wbox(ch, x0 - 0.05, x1 + 0.05, H, H + 0.06, z0 - 0.08, z1, hexrgb("#55616c"))
    w = Wall(ch, (x1, z0), (0.0, -1.0), 85)
    w.box(0.3, 1.0, 1.0, 1.7, 0.0, 0.03, f4(FRAME))
    w.window(0.3, 1.0, 1.0, 1.7, 1, cols=2, transom=0.0, out=0.055)
    w.box(1.4, 2.0, 0.0, 2.0, 0.0, 0.05, f4(hexrgb("#4d5a66")), sides="ftlr")

"""The Church in 3D, after photos of the real one (its plan: nthu/church.py).

The front: grey stone between two pilasters, a band across, a gable with a white edge and a red cross; three pointed
windows of stained glass over the band (the middle one the tallest) and three under it.  Before it the porch: four
square columns, a beam, a pediment with a yellow round window, a gable roof back to the front wall; behind the columns
the dark hall with its double door, a grey iron fence between them, the gate in the middle with a white cross on it.
The hall behind: grey stone, three tall pointed windows down each side, a round one in the back, a dark gable roof.
At night all the coloured glass is lit from inside.
"""

import math

from nthu import church as CU

from .util import f4, hexrgb
from .walls import lit, tile, Wall, wbox

STONE = tile(hexrgb("#757471"), "white")
STONE_L = f4(hexrgb("#c9c5bb"))                  # pilasters, sills, the windows' surrounds
TRIM = f4(hexrgb("#f2f1ec"))                     # the white edge of the gables
LEAD = f4(hexrgb("#38363a"))                     # (between the pieces of coloured glass)
ROOF = f4(hexrgb("#55565e"))
IRON = hexrgb("#8b8e90")
GLASS = ("#efe7d2", "#e9dfc4", "#c8d878", "#ebb0c0", "#9cc0e2", "#eed88a", "#a8d2a0", "#f2e9d8", "#c2a8dc", "#e9a078")
X0, X1, Z0, Z1, ZF = CU.X0, CU.X1, CU.Z0, CU.Z1, CU.ZF
MID = (X0 + X1) / 2


def build_church(app):
    ch = app._chunks
    L = X1 - X0
    _front(ch, Wall(ch, (X0, ZF), (0.0, 1.0), 71), L)
    _porch(ch, Wall(ch, (X0, Z1), (0.0, 1.0), 72), L)
    hall = ZF - Z0                                                  # the hall: its sides, its back, its roof
    for k, wall in enumerate((Wall(ch, (X0, Z0), (-1.0, 0.0), 73), Wall(ch, (X1, ZF), (1.0, 0.0), 74))):
        wall.quad(0.0, hall, 0.0, CU.HALL_EAVE, 0.0, STONE, "tile")
        wall.box(0.0, hall, CU.HALL_EAVE - 0.18, CU.HALL_EAVE, 0.0, 0.14, STONE_L)
        for i in range(3):
            c = hall * (i + 0.5) / 3
            _window(wall, c - 0.4, c + 0.4, 1.4, 5.05, 5.75, (k, i))
    back = Wall(ch, (X1, Z0), (0.0, -1.0), 75)
    back.quad(0.0, L, 0.0, CU.HALL_EAVE, 0.0, STONE, "tile")
    back.poly(((0.0, CU.HALL_EAVE, 0.0), (L, CU.HALL_EAVE, 0.0), (L / 2, CU.HALL_RIDGE, 0.0)), STONE, "tile")
    _rose(back, L / 2, 5.4, 0.75)
    e, r = CU.HALL_EAVE, CU.HALL_RIDGE                              # (the roof: the front wall stands up over its end)
    sl = math.hypot(r - e, L / 2)
    for x_e, sgn in ((X0, -1.0), (X1, 1.0)):
        ch.at((x_e + MID) / 2, (Z0 + ZF) / 2).face([(x_e, e, Z0 - 0.02), (MID, r, Z0 - 0.02), (MID, r, ZF), (x_e, e, ZF)], ROOF,
                                                    (sgn * (r - e) / sl, (L / 2) / sl, 0.0))
    for pts in (((X0, e), (X0, CU.EAVE), (MID, CU.PEAK), (MID, r)), ((MID, r), (MID, CU.PEAK), (X1, CU.EAVE), (X1, e))):
        ch.at(MID, ZF, "tile").face([(x, y, ZF - 0.005) for x, y in pts], STONE, (0.0, 0.0, -1.0))   # (its back, over the roof)


def _front(ch, w, L):
    """The front wall over the porch: stone, pilasters, the band, the gable and its cross, two rows of windows; the dark
    hall under the porch, its double door."""
    top = CU.COL_TOP
    w.quad(0.0, L, 0.0, top, 0.0, f4(hexrgb("#4a3d33")))           # under the porch: dark, a beam across, the door
    w.box(0.0, L, 2.0, 2.3, 0.0, 0.14, f4(hexrgb("#b8ab90")))
    w.quad(1.85, 3.15, 0.15, 2.0, 0.01, f4(hexrgb("#6a5440")))
    w.quad(1.9, 3.1, 0.15, 1.95, 0.02, f4(hexrgb("#3a2a1e")))
    w.quad(L / 2 - 0.02, L / 2 + 0.02, 0.15, 1.95, 0.025, f4(hexrgb("#6a5440")))
    w.quad(0.0, L, top, CU.EAVE, 0.0, STONE, "tile")
    w.poly(((0.0, CU.EAVE, 0.0), (L, CU.EAVE, 0.0), (L / 2, CU.PEAK, 0.0)), STONE, "tile")
    for s0, s1 in ((0.0, 0.3), (L - 0.3, L)):
        w.box(s0, s1, top + 0.01, CU.EAVE, 0.0, 0.12, STONE_L)
    w.box(-0.04, L + 0.04, CU.BAND[0], CU.BAND[1], 0.0, 0.16, STONE_L)
    w.bar(-0.08, CU.EAVE - 0.05, L / 2, CU.PEAK + 0.05, 0.0, 0.22, 0.17, TRIM)           # the gable's white edge
    w.bar(L / 2, CU.PEAK + 0.05, L + 0.08, CU.EAVE - 0.05, 0.0, 0.22, 0.17, TRIM)
    for s0, s1 in ((-0.08, 0.5), (L - 0.5, L + 0.08)):
        w.box(s0, s1, CU.EAVE - 0.2, CU.EAVE, 0.0, 0.17, TRIM)
    cx = L / 2                                                      # the red cross
    red = f4(hexrgb("#d4502e"))
    w.box(cx - 0.06, cx + 0.06, CU.PEAK, CU.PEAK + CU.CROSS, -0.06, 0.08, red, sides="ftlrk")
    for s0, s1 in ((cx - 0.32, cx - 0.06), (cx + 0.06, cx + 0.32)):
        w.box(s0, s1, CU.PEAK + 0.6, CU.PEAK + 0.72, -0.06, 0.08, red, sides="ftblrk")
    for s0, s1, y0, y1, ya, i in ((0.6, 1.5, 7.95, 8.75, 9.25, 0), (2.05, 2.95, 7.95, 9.35, 9.95, 1), (3.5, 4.4, 7.95, 8.75, 9.25, 2)):
        _window(w, s0, s1, y0, y1, ya, (9, i), straight=True)          # (over the band: their tops straight, as a gable)
    for s0, s1, y0, y1, ya, i in ((0.55, 1.5, 5.15, 6.6, 7.4, 3), (2.05, 2.95, 5.85, 6.78, 7.45, 4), (3.5, 4.45, 5.15, 6.6, 7.4, 5)):
        _window(w, s0, s1, y0, y1, ya, (9, i))


def _porch(ch, w, L):
    """The porch (w: its front): floor, columns, beam, pediment with its round window, roof; the fence and the gate."""
    P, top, beam, ped = CU.PORCH, CU.COL_TOP, CU.BEAM_TOP, CU.PED_TOP
    w.box(0.0, L, 0.0, 0.15, -P, 0.0, f4(hexrgb("#a9a59c")), sides="ftlr", tcol=f4(hexrgb("#bdb9b0")))
    col = hexrgb("#d3cec4")
    for c in CU.COLS:
        x = X0 + c
        wbox(ch, x - 0.23, x + 0.23, 0.15, 0.455, Z1 - 0.45, Z1 + 0.01, hexrgb("#a9a59c"))    # (over the fence's low rail)
        wbox(ch, x - 0.18, x + 0.18, 0.45, top - 0.16, Z1 - 0.4, Z1 - 0.04, col)
        wbox(ch, x - 0.23, x + 0.23, top - 0.16, top, Z1 - 0.45, Z1 + 0.01, col)
    w.box(-0.05, L + 0.05, top, beam, -P, 0.05, f4(hexrgb("#d6d1c6")), sides="fblr")
    w.poly(((-0.05, beam, 0.05), (L + 0.05, beam, 0.05), (L / 2, ped, 0.05)), f4(hexrgb("#bcb7ac")))
    w.bar(-0.1, beam - 0.02, L / 2, ped + 0.06, 0.05, 0.16, 0.1, TRIM)
    w.bar(L / 2, ped + 0.06, L + 0.1, beam - 0.02, 0.05, 0.16, 0.1, TRIM)
    w.box(-0.05, L + 0.05, beam - 0.08, beam, 0.05, 0.14, TRIM)
    cx, cy = L / 2, beam + 0.08                                     # the round window: half a wheel of yellow glass
    w.poly([(cx + 0.68 * math.cos(math.pi * i / 16), cy + 0.68 * math.sin(math.pi * i / 16), 0.07) for i in range(17)], TRIM)
    w.poly([(cx + 0.58 * math.cos(math.pi * i / 16), cy + 0.58 * math.sin(math.pi * i / 16), 0.08) for i in range(17)],
           f4(hexrgb("#ecc35a")), "win_on")
    for i in range(1, 6):
        a = math.pi * i / 6
        w.bar(cx, cy, cx + 0.58 * math.cos(a), cy + 0.58 * math.sin(a), 0.085, 0.025, 0.01, f4(hexrgb("#9a7a3a")))
    rise, run = ped - beam + 0.12, L / 2 + 0.1                      # the porch's roof, back to the front wall
    sl = math.hypot(rise, run)
    for xe, sgn in ((X0 - 0.1, -1.0), (X1 + 0.1, 1.0)):
        pts = [(xe, beam + 0.02, Z1 + 0.1), (MID, ped + 0.14, Z1 + 0.1), (MID, ped + 0.14, ZF), (xe, beam + 0.02, ZF)]
        for up in (1.0, -1.0):                                      # (... and its underside: it stands out over the walls)
            ch.at((xe + MID) / 2, (ZF + Z1) / 2).face(pts, ROOF, (up * sgn * rise / sl, up * run / sl, 0.0))
    o = -0.22                                                       # the fence between the columns, the gate
    for s0, s1 in ((CU.COLS[0] + 0.18, CU.COLS[1] - 0.18), (CU.COLS[2] + 0.18, CU.COLS[3] - 0.18)):
        w.box(s0, s1, 0.15, 0.4, o - 0.08, o + 0.08, f4(hexrgb("#9a9893")), sides="ftblrk")
        _bars(w, s0, s1, 0.4, 1.45, o)
    g0, g1 = CU.COLS[1] + 0.18, CU.COLS[2] - 0.18
    _bars(w, g0, g1, 0.17, 1.62, o, step=0.1)
    w.box(cx - 0.015, cx + 0.015, 0.17, 1.62, o - 0.025, o + 0.025, f4(IRON), sides="ftblrk")
    white = f4(hexrgb("#f4f4f2"))
    w.box(cx - 0.045, cx + 0.045, 1.62, 2.62, o - 0.03, o + 0.03, white, sides="ftblrk")
    for s0, s1 in ((cx - 0.27, cx - 0.045), (cx + 0.045, cx + 0.27)):
        w.box(s0, s1, 2.2, 2.29, o - 0.03, o + 0.03, white, sides="ftblrk")
    for wall, s0, s1 in ((Wall(ch, (X0 + 0.02, ZF), (-1.0, 0.0), 76), 0.1, P - 0.45),       # (the porch's open sides)
                         (Wall(ch, (X1 - 0.02, Z1 - 0.45), (1.0, 0.0), 77), 0.0, P - 0.55)):
        wall.box(s0, s1, 0.15, 0.4, -0.08, 0.0, f4(hexrgb("#9a9893")), sides="ftblrk")
        _bars(wall, s0, s1, 0.4, 1.45, -0.04)
    lx, lz = CU.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, top - 0.12, lz, 0.08, f4((255, 240, 205)))


def _bars(w, s0, s1, y0, y1, o, step=0.12):
    """A grey iron fence: rails at the bottom, the middle and the top, bars between."""
    c = f4(IRON)
    for y in (y0, (y0 + y1) / 2, y1 - 0.05):
        w.box(s0, s1, y, y + 0.05, o - 0.02, o + 0.02, c, sides="ftblrk")
    n = max(2, int((s1 - s0) / step))
    for i in range(n + 1):
        s = s0 + (s1 - s0) * i / n
        w.box(s - 0.013, s + 0.013, y0, y1, o - 0.013, o + 0.013, c, sides="flrk")


def _arch(s0, s1, y1, ya):
    """(r, its two centres) of a pointed arch over s0 .. s1 springing at y1 with its point at ya."""
    hw, hr = (s1 - s0) / 2, ya - y1
    r = (hw * hw + hr * hr) / (2 * hw)
    return r, s0 + r, s1 - r


def _outline(s0, s1, y0, y1, ya, n=7, straight=False):
    if straight:
        return [(s0, y0), (s0, y1), ((s0 + s1) / 2, ya), (s1, y1), (s1, y0)]
    r, ca, _cb = _arch(s0, s1, y1, ya)
    a1 = math.atan2(ya - y1, (s1 - s0) / 2 - r)
    left = [(ca + r * math.cos(math.pi + (a1 - math.pi) * i / n), y1 + r * math.sin(math.pi + (a1 - math.pi) * i / n))
            for i in range(n + 1)]
    m = (s0 + s1) / 2
    return [(s0, y0)] + left + [(2 * m - s, y) for s, y in reversed(left[:-1])] + [(s1, y0)]


def _window(w, s0, s1, y0, y1, ya, seed, straight=False):
    """A pointed window of stained glass in a light stone surround, on a sill: small panes of colour in lead (its top
    two arcs, or two straight lines)."""
    m = 0.09
    w.poly([(s, y, 0.012) for s, y in _outline(s0 - m, s1 + m, y0 - m, y1, ya + m * 1.2, straight=straight)], STONE_L)
    w.poly([(s, y, 0.022) for s, y in _outline(s0, s1, y0, y1, ya, straight=straight)], LEAD)
    w.box(s0 - 0.13, s1 + 0.13, y0 - 0.16, y0 - 0.05, 0.0, 0.1, STONE_L)
    r, ca, cb = _arch(s0, s1, y1, ya)
    cols = max(3, round((s1 - s0) / 0.17))
    cw = (s1 - s0) / cols
    rows = max(3, round((ya - y0) / 0.2))
    rh = (ya - y0) / rows
    for j in range(rows):
        for i in range(cols):
            a, b, c, d = s0 + i * cw + 0.018, s0 + (i + 1) * cw - 0.018, y0 + j * rh + 0.018, y0 + (j + 1) * rh - 0.018
            if any(y > y1 and (y > y1 + (ya - y1) * (1.0 - abs(2 * s - s0 - s1) / (s1 - s0)) if straight else
                               (s - ca) ** 2 + (y - y1) ** 2 > r * r or (s - cb) ** 2 + (y - y1) ** 2 > r * r)
                   for s in (a, b) for y in (c, d)):
                continue
            g = GLASS[lit(*seed, i, j) % len(GLASS)]
            w.quad(a, b, c, d, 0.03, f4(hexrgb(g)), "win_on")


def _rose(w, cx, cy, rad):
    """The round window in the back: a stone ring, coloured glass in lead."""
    w.disc(cx, cy, rad + 0.1, 0.012, STONE_L, n=24)
    w.disc(cx, cy, rad, 0.022, LEAD, n=24)
    for k in range(3):
        r0, r1 = rad * k / 3 + 0.02, rad * (k + 1) / 3 - 0.02
        n = 6 * (k + 1)
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n + 0.03, 2 * math.pi * (i + 1) / n - 0.03
            pts = [(cx + r0 * math.cos(a0), cy + r0 * math.sin(a0), 0.03), (cx + r1 * math.cos(a0), cy + r1 * math.sin(a0), 0.03),
                   (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1), 0.03), (cx + r0 * math.cos(a1), cy + r0 * math.sin(a1), 0.03)]
            w.poly(pts, f4(hexrgb(GLASS[(i + 3 * k) % len(GLASS)])), "win_on")

"""Gen II in 3D, after photos of the real one, 綜合二館 (its plan: nthu/gen2.py).

Nine storeys of a deep white grid - fins between the bays, a ledge at every floor, in each bay a window with its
blinds half down, here and there an air conditioner - round three sides of a paved court.  At the back of the court
the entrance hall: two storeys of dark bronze glass set back under the floors above, a row of slim columns before
it, the glass doors in the middle, lit inside.  The wings' ends, towards the road: tall blank white towers, a strip of
small windows up the middle, a door at its foot, an open square frame standing on top; an exhibition banner at the
foot of the west one.  Low planters with shrubs line the court.
"""

import math

from nthu import gen2 as G2

from .util import f4, hexrgb, mix
from .walls import lit, roof, tile, Wall, wbox

WHITE, SHADE = tile(hexrgb("#f0f0eb"), "white"), tile(hexrgb("#d3d3cc"), "white")
FRAME = hexrgb("#8f9498")
BLIND = hexrgb("#b9bcbc")
BRONZE = (0.30, 0.24, 0.17, 1.0)
X0, X1, Z0, Z1 = G2.X0, G2.X1, G2.Z0, G2.Z1
CX0, CX1, CZ1 = G2.CX0, G2.CX1, G2.COURT_Z1
LV, TOP = G2.LEVEL, G2.TOP
HALL = 2 * LV                                                       # the entrance hall: two storeys


def build_gen2(app):
    ch = app._chunks
    T = G2.TOWER
    # ---- the grid on every side but the towers' faces
    grid(Wall(ch, (X0, Z1), (0.0, 1.0), 61), 0.0, X1 - X0, 0, 8)                   # the back (s from its west end)
    grid(Wall(ch, (X0, Z0), (-1.0, 0.0), 62), T, Z1 - Z0, 0, 4)                    # the west side (from its north end)
    grid(Wall(ch, (X1, Z1), (1.0, 0.0), 63), 0.0, Z1 - Z0 - T, 0, 4)               # the east side (from its south end)
    grid(Wall(ch, (CX0, CZ1), (1.0, 0.0), 64), 0.0, CZ1 - Z0 - T, 0, 1)            # the court's west side
    grid(Wall(ch, (CX1, Z0), (-1.0, 0.0), 65), T, CZ1 - Z0, 0, 1)                  # the court's east side
    front = Wall(ch, (CX1, CZ1), (0.0, -1.0), 66)                                   # the middle block: over the hall
    grid(front, 0.0, CX1 - CX0, 2, 4)
    _hall(ch, front)
    # ---- the towers at the wings' ends: their faces to the road, their sides (blank, as deep as they are)
    tower(app, Wall(ch, (CX0, Z0), (0.0, -1.0), 67), True)
    tower(app, Wall(ch, (X1, Z0), (0.0, -1.0), 68), False)
    for o, n, s0, s1 in (((X0, Z0), (-1.0, 0.0), 0.0, T), ((X1, Z1), (1.0, 0.0), Z1 - Z0 - T, Z1 - Z0),
                         ((CX0, CZ1), (1.0, 0.0), CZ1 - Z0 - T, CZ1 - Z0), ((CX1, Z0), (-1.0, 0.0), 0.0, T)):
        Wall(ch, o, n).quad(s0, s1, 0.0, TOP, 0.0, WHITE, "tile")
    for x0, x1 in ((X0, CX0), (CX1, X1)):                          # (their sides above the wings' roofs: blank)
        wbox(ch, x0, x1, TOP, TOP + G2.TOWER_UP, Z0, Z0 + T, WHITE, "tile")
        frame(ch, (x0 + x1) / 2)
    # ---- the roof, its low wall; the court's paving and planters
    c = f4(hexrgb("#b7b6b0"))
    for x0, z0, x1, z1 in G2.WINGS + [(CX0, CZ1, CX1, Z1)]:
        roof(ch, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], TOP, c)
    for x0, z0, x1, z1 in ((X0, Z1 - 0.15, X1, Z1), (X0, Z0 + T, X0 + 0.15, Z1), (X1 - 0.15, Z0 + T, X1, Z1),
                           (CX0, CZ1, CX1, CZ1 + 0.15), (CX0 - 0.15, Z0 + T, CX0, CZ1), (CX1, Z0 + T, CX1 + 0.15, CZ1)):
        wbox(ch, x0, x1, TOP, TOP + 0.45, z0, z1, WHITE, "tile")
    x0, z0, x1, z1 = G2.COURT
    ch.at((x0 + x1) / 2, (z0 + z1) / 2, "paving").face([(x0, 0.045, z0 - 1.0), (x1, 0.045, z0 - 1.0), (x1, 0.045, z1),
                                                        (x0, 0.045, z1)], tile(hexrgb("#a9aaa4"), "paving"), (0.0, 1.0, 0.0))
    for px0, pz0, px1, pz1 in G2.PLANTERS:
        wbox(ch, px0, px1, 0.0, 0.45, pz0, pz1, hexrgb("#9c9d98"))
        wbox(ch, px0 + 0.06, px1 - 0.06, 0.45, 0.48, pz0 + 0.06, pz1 - 0.06, hexrgb("#5a4632"))
        n = max(1, int((pz1 - pz0) / 0.7))
        for i in range(n):
            z = pz0 + (pz1 - pz0) * (i + 0.5) / n
            ch.at((px0 + px1) / 2, z, "solid").blob((px0 + px1) / 2, 0.75, z, 0.38, f4(mix(hexrgb("#4f7a3a"), (40, 70, 30), 0.15 * (i % 3))), ry=0.32)
    # ---- what the camera keeps out of: the wings, the hall behind its glass, the floors over it, the columns
    for x0, z0, x1, z1 in G2.WINGS:
        app.guard.box([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0.0, TOP + G2.TOWER_UP)
    app.guard.box([(CX0, CZ1 + G2.HALL_IN), (CX1, CZ1 + G2.HALL_IN), (CX1, Z1), (CX0, Z1)], 0.0, HALL)
    app.guard.box([(CX0, CZ1), (CX1, CZ1), (CX1, Z1), (CX0, Z1)], HALL, TOP)
    for s in G2.COLUMNS:
        app.guard.box([(s - 0.15, CZ1 + 0.05), (s + 0.15, CZ1 + 0.05), (s + 0.15, CZ1 + 0.35), (s - 0.15, CZ1 + 0.35)], 0.0, HALL)


def grid(w, s0, s1, k0, bays):
    """The deep grid from s0 to s1 along wall w, from storey k0 up: the wall, fins between the bays, a ledge at
    every floor, a window in each bay - its blinds half down, here and there an air conditioner."""
    y0 = k0 * LV
    w.quad(s0, s1, y0, TOP, 0.0, WHITE, "tile")
    b = (s1 - s0) / bays
    for i in range(bays + 1):
        s = s0 + b * i
        w.box(max(s0, s - 0.08), min(s1, s + 0.08), y0, TOP, 0.0, 0.3, WHITE, "tile", sides="flr")
    for k in range(k0, G2.LEVELS + 1):
        y = k * LV
        w.box(s0, s1, y - (0.09 if k else 0.0), y + 0.09, 0.0, 0.3 if k else 0.31, WHITE if k else SHADE, "tile",
              sides="ftblr" if k == G2.LEVELS else "ftb")           # (its ends: hidden by the fins but for the top one)
    for k in range(k0, G2.LEVELS):
        y = k * LV
        for i in range(bays):
            a, c = s0 + b * i + 0.14, s0 + b * (i + 1) - 0.14
            seed = k * 31 + i * 7 + w.key * 3
            w.window(a, c, y + 0.2, y + LV - 0.2, seed, cols=2, transom=0.4, frame=FRAME)
            if lit(w.key, seed, 5) < 60:                            # (the blinds: grey slats over the top part)
                for j in range(3):
                    yy = y + LV - 0.32 - 0.13 * j
                    w.quad(a + 0.03, c - 0.03, yy, yy + 0.06, 0.045, f4(BLIND))
            if lit(w.key, seed, 8) < 22 and k:
                w.aircon(a + 0.05, y + 0.22, w=min(0.46, c - a - 0.1), h=0.3, pipe=0)


def _hall(ch, w):
    """The entrance hall under the middle block: bronze glass set back, its frames, the doors, the columns."""
    L, d = CX1 - CX0, G2.HALL_IN
    w.quad(0.0, L, HALL, HALL + 0.12, 0.31, SHADE, "tile")         # (the floor's edge over it)
    g = Wall(ch, (CX1, CZ1 + d), (0.0, -1.0), 69)
    g.quad(0.0, L, 0.0, HALL, 0.0, BRONZE, "win_on")
    fr = f4(hexrgb("#3a3430"))
    n = 12
    for i in range(n + 1):
        s = L * i / n
        g.quad(max(0.0, s - 0.03), min(L, s + 0.03), 0.0, HALL, 0.01, fr)
    for y in (0.05, 1.05, 2.05, HALL - 0.05):
        g.quad(0.0, L, y - 0.03, y + 0.03, 0.012, fr)
    m = L / 2                                                       # the glass doors in the middle, brighter, lit
    g.quad(m - 0.62, m + 0.62, 0.0, 2.05, 0.015, (0.62, 0.56, 0.44, 1.0), "win_on")
    for s in (m - 0.62, m, m + 0.62):
        g.quad(s - 0.03, s + 0.03, 0.0, 2.05, 0.02, fr)
    for s0, s1, y0, y1, col in ((1.0, 1.6, 0.9, 1.7, "#e2d6b8"), (5.2, 5.9, 1.2, 1.8, "#c9b48a"), (2.2, 2.6, 2.3, 2.9, "#f0e6cc")):
        g.quad(s0, s1, y0, y1, 0.005, (0.7, 0.62, 0.48, 1.0), "win_on")   # (lights and boards inside)
    for s, right in ((0.0, True), (L, False)):
        w.side(s, 0.0, HALL, 0.0, -d, SHADE, right)
    w.flat(0.0, L, 0.0, -d, HALL - 0.001, WHITE, up=False, layer="tile")
    for x in G2.COLUMNS:                                            # the slim columns before it
        wbox(ch, x - 0.13, x + 0.13, 0.0, HALL, CZ1 + 0.08, CZ1 + 0.34, WHITE, "tile")
    lx, lz = G2.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, HALL - 0.08, lz, 0.1, f4((255, 246, 220)))


def tower(app, w, banner, L=G2.WING_W):
    """A wing's end (L wide), towards the road: blank white, taller than the block (that part: build_gen2), a strip of
    small windows up the middle and a door at its foot (w runs from the end's east corner).  (Gen III's too.)"""
    w.quad(0.0, L, 0.0, TOP, 0.0, WHITE, "tile")
    m = L / 2
    w.box(m - 0.34, m + 0.34, 0.0, TOP + G2.TOWER_UP, 0.0, 0.06, SHADE, "tile", sides="flr")
    for k in range(1, G2.LEVELS):
        w.window(m - 0.2, m + 0.2, k * LV + 0.45, k * LV + 1.15, 300 + k + (50 if banner else 0), cols=1, transom=0.0, frame=FRAME)
    w.quad(m - 0.32, m + 0.32, 0.0, 2.1, 0.07, f4(hexrgb("#3a3d40")))
    w.quad(m - 0.27, m + 0.27, 0.0, 2.0, 0.08, (0.55, 0.6, 0.62, 1.0), "win_on")
    if banner:                                                      # the exhibition banner: white, a dark stone on it,
        s0, s1, y0, y1 = 0.25, 1.15, 0.35, 2.05                     #  a blue band of words down its side
        w.quad(s0, s1, y0, y1, 0.075, f4(hexrgb("#f6f7f8")))
        w.quad(s1 - 0.22, s1 - 0.08, y0 + 0.5, y1 - 0.15, 0.08, f4(hexrgb("#3a5fa8")))
        cx, cy, rx, ry = (s0 + s1) / 2 - 0.08, y0 + 0.55, 0.3, 0.13
        w.poly([(cx + rx * math.cos(a), cy + ry * math.sin(a) * (1.25 if math.sin(a) > 0 else 0.8), 0.08)
                for a in (i * 2 * math.pi / 16 for i in range(16))], f4(hexrgb("#5d5868")))
        w.quad(s0 + 0.1, s0 + 0.45, y0 + 0.12, y0 + 0.17, 0.08, f4(hexrgb("#8d8f96")))


def frame(ch, x, z=Z0):
    """The open square frame standing on top of a tower, flush with its north face at z.  (Gen III's too.)"""
    y0 = TOP + G2.TOWER_UP
    h = G2.FRAME
    z0, z1 = z + 0.05, z + 0.4
    t = 0.16
    for a, b, c, d in ((x - h / 2, x - h / 2 + t, y0, y0 + h), (x + h / 2 - t, x + h / 2, y0, y0 + h),
                       (x - h / 2, x + h / 2, y0 + h - t, y0 + h), (x - h / 2, x + h / 2, y0, y0 + t)):
        wbox(ch, a, b, c, d, z0, z1, WHITE, "tile")

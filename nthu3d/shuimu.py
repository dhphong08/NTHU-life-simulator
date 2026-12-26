"""Shui Mu in 3D, after photos of the real one, 水木生活中心 (its plan: nthu/shuimu.py).

The front, towards the south road (seen from the road): on the left the round white tower with 水木生活中心 down it in
purple; the entrance beside it, set back, up three steps - glass doors under a red sign, a balcony with a rail and
two lamps over them; on the right the wing with the shops: their glass fronts under purple awnings behind a white
wavy railing on a low terrace, the half-round windows of the floor above, their glass in pale colours.  The east side
the same, with the FamilyMart's shop front and its sign.  The west side plain; at the back the tall stair tower with
a vent grille and a railing round its top.  (The canteen and the FamilyMart inside: interiors._interior_shuimu.)
"""

import math

from nthu import shuimu as SM
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb, mix
from .walls import tile, Wall, wbar, wbox

WHITE, SHADE = tile(hexrgb("#f2f2ee"), "white"), tile(hexrgb("#d8d8d2"), "white")
PURPLE, PURPLE_D = hexrgb("#b9aee6"), hexrgb("#9c8fd0")       # (the awnings: lavender, as in the photos)
FRAME, STEEL, RAIL = hexrgb("#8d9296"), hexrgb("#7f858b"), hexrgb("#f4f4f2")
STONE, BRICK = hexrgb("#9ea2a4"), hexrgb("#b0654e")
FM_BLUE, FM_GREEN = hexrgb("#0b68b2"), hexrgb("#12a04a")
X0, X1, Z0, Z1 = SM.X0, SM.X1, SM.Z0, SM.Z1
FL, TOP = SM.FLOOR, SM.TOP
TINTS = ((0.80, 0.86, 0.90, 1.0), (0.93, 0.90, 0.68, 1.0), (0.70, 0.84, 0.92, 1.0), (0.86, 0.86, 0.88, 1.0))


def build_shuimu(app):
    ch = app._chunks
    zones = (zone_of(X0, Z0),)
    font = cjk_font()
    front = Wall(ch, (X1, Z0), (0.0, -1.0), 51)                      # s from its east end, on your left seen from the road
    front.quad(0.0, X1 - X0, FL, TOP, 0.0, WHITE, "tile")           # (the upper floor all along; below: piece by piece -
    door = [sx(x) for x in SM.ENT]                                  #  beside the tower, between the way in and the shops)
    front.quad(0.0, door[1] + 0.014, 0.0, FL, 0.0, WHITE, "tile")
    front.quad(door[0] - 0.014, door[0] + 0.01, 0.0, FL, 0.0, WHITE, "tile")
    _entrance(app, ch, front, zones, font)
    _wing(ch, front)
    _drum(app, ch, zones, font)
    _east(app, ch, zones)
    _west_back(ch)
    _roof(ch)
    app.guard.box([(X0, Z0), (X1, Z0), (X1, Z1), (X0, Z1)], 0.0, TOP)     # (the camera keeps out of all of it)
    app.guard.circle(*SM.DRUM[:3], 0.0, SM.DRUM[3])


def sx(x):
    return X1 - x


def arch(w, s0, s1, y0, seed):
    """A half-round window from s0 to s1 standing on y0: its glass in a pale colour, the frame round it, the bars."""
    r, c = (s1 - s0) / 2, (s0 + s1) / 2
    n = 14
    pts = [(c + r * math.cos(math.pi * i / n), y0 + r * math.sin(math.pi * i / n), 0.02) for i in range(n + 1)]
    w.poly(pts, TINTS[seed % len(TINTS)], "win_on" if seed % 3 == 0 else "win_off")
    fr = f4(FRAME)
    for i in range(n):                                              # the frame round it
        a, b = math.pi * i / n, math.pi * (i + 1) / n
        w.poly(((c + r * math.cos(a), y0 + r * math.sin(a), 0.03), (c + (r + 0.07) * math.cos(a), y0 + (r + 0.07) * math.sin(a), 0.03),
                (c + (r + 0.07) * math.cos(b), y0 + (r + 0.07) * math.sin(b), 0.03), (c + r * math.cos(b), y0 + r * math.sin(b), 0.03)), fr)
    w.quad(s0 - 0.07, s1 + 0.07, y0 - 0.06, y0 + 0.02, 0.03, fr)    # (its foot)
    for k in (-0.5, 0.0, 0.5):                                      # the upright bars, a bar across
        x = c + k * r
        h = r * math.sqrt(max(0.0, 1.0 - k * k))
        w.quad(x - 0.025, x + 0.025, y0, y0 + h, 0.035, fr)
    w.quad(c - r * 0.94, c + r * 0.94, y0 + r * 0.32, y0 + r * 0.32 + 0.045, 0.035, fr)


# ---------------------------------------------------------------------------------------------- the front
def _entrance(app, ch, w, zones, font):
    e0, e1 = SM.ENT
    a, b, d = sx(e1), sx(e0), SM.IN
    # ---- the recess: its back wall with the glass doors, its sides, its ceiling; the landing and the steps
    back = Wall(ch, (e1, Z0 + d), (0.0, -1.0), 52)
    back.quad(0.0, e1 - e0, 0.0, FL, 0.0, WHITE, "tile")
    m = (e1 - e0) / 2
    back.quad(m - 0.85, m + 0.85, 0.45, 2.55, 0.01, f4(FRAME))
    for k, (p, q) in enumerate(((m - 0.8, m - 0.02), (m + 0.02, m + 0.8))):
        back.glass(p, q, 0.5, 2.25, 0.02, 0.88 - 0.06 * k, True)
    back.glass(m - 0.8, m + 0.8, 2.3, 2.5, 0.02, 0.8, True)
    back.quad(m + 0.3, m + 0.65, 1.0, 1.45, 0.026, f4(hexrgb("#f2c230")))        # (a poster on the glass)
    for s, right in ((a + 0.014, True), (b - 0.014, False)):       # (just before the sides of the floor and the columns)
        w.side(s, 0.0, FL, 0.0, -d, SHADE, right)
    w.flat(a, b, 0.0, -d, FL - 0.001, WHITE, up=False, layer="tile")
    wbox(ch, e0 + 0.014, e1 - 0.014, 0.0, 0.45, Z0, Z0 + d, STONE)
    for i in range(SM.STEPS):
        h = SM.STEP_H * (i + 1)
        z1 = Z0 - 0.2 * (SM.STEPS - i - 1)
        wbox(ch, e0 - 0.2, e1, 0.0, h, z1 - 0.2, z1, mix(BRICK, (255, 255, 255), 0.06 * i))
    mid = (e0 + e1) / 2                                             # the rail up the middle of the steps
    wbar(ch, (mid, 0.95, Z0 - 0.62), (mid, 1.4, Z0 + 0.1), 0.045, RAIL)
    for z, y in ((Z0 - 0.58, 0.0), (Z0 + 0.06, 0.45)):
        wbar(ch, (mid, y, z), (mid, y + 0.97, z), 0.045, RAIL)
    # ---- the red sign over the doors (on a dark band), the balcony with its rail above, two lamps beside it
    w.box(a + 0.1, b - 0.1, FL - 0.42, FL - 0.06, 0.0, 0.12, f4(hexrgb("#1c1c1c")))
    x, _y, z = w.p((a + b) / 2, 0.0, 0.13)
    app.world_text("歡迎光臨水木" if font else "WELCOME", x, FL - 0.24, z, 180, 7.0, "#ff3a2a", zones, *((font,) if font else ()))
    w.box(a - 0.05, b + 0.05, FL, FL + 0.14, 0.0, 0.55, WHITE, "tile")
    for s in [a + 0.05 + (b - a - 0.1) * i / 6 for i in range(7)]:
        wbar(ch, w.p(s, FL + 0.14, 0.5), w.p(s, FL + 1.05, 0.5), 0.035, STEEL)
    wbar(ch, w.p(a, FL + 1.05, 0.5), w.p(b, FL + 1.05, 0.5), 0.05, STEEL)
    for k, s in enumerate((a + 0.15, a + 0.75, a + 1.35)):
        w.window(s, s + 0.5, FL + 0.55, FL + 1.75, 90 + k, cols=2, transom=0.3, frame=FRAME)
    for s in (a - 0.18, b + 0.18):                                  # (the lamps, either side of the balcony)
        w.box(s - 0.07, s + 0.07, FL + 1.25, FL + 1.5, 0.0, 0.16, f4(hexrgb("#2a2a2c")))
        x, _y, z = w.p(s, 0.0, 0.2)
        ch.at(x, z, "lamp").blob(x, FL + 1.32, z, 0.06, f4((255, 246, 220)))


def _wing(ch, w):
    """Right of the entrance: the shops under purple awnings, set back behind a terrace and a wavy white railing;
    the half-round windows above them."""
    w0, w1 = SM.WING
    d, th = SM.SHOP_IN, SM.TERRACE_H
    a, b = sx(w1), sx(w0)
    shop = Wall(ch, (w1, Z0 + d), (0.0, -1.0), 53)
    L = w1 - w0
    shop.quad(0.0, L, 0.0, FL, 0.0, WHITE, "tile")
    bays = 2
    for k in range(bays):
        p, q = L * k / bays + 0.25, L * (k + 1) / bays - 0.25
        shop.quad(p, q, th + 0.05, 2.45, 0.01, f4(FRAME))
        for i in range(3):
            g0, g1 = p + (q - p) * i / 3 + 0.03, p + (q - p) * (i + 1) / 3 - 0.03
            shop.glass(g0, g1, th + 0.1, 2.4, 0.02, 0.84 if (i + k) % 2 else 0.9, True)
        if k == 0:                                                  # (a shop's own door, a poster)
            shop.quad(p + 0.15, p + 0.75, th + 0.1, 2.2, 0.025, f4(hexrgb("#f4f4f2")))
            shop.quad(p + 0.24, p + 0.66, th + 0.3, 2.0, 0.03, (0.75, 0.82, 0.86, 1.0), "win_on")
        # the awning: sloping out from the wall, its front edge hanging down
        ya, yb, out = 2.75, 2.35, 0.9
        pa, pb = shop.p(p - 0.1, ya, 0.0), shop.p(q + 0.1, ya, 0.0)
        qa, qb = shop.p(p - 0.1, yb, out), shop.p(q + 0.1, yb, out)
        up = (shop.n[0] * (ya - yb), out, shop.n[1] * (ya - yb))
        ch.at(pa[0], pa[2], "solid").face([pa, pb, qb, qa], f4(PURPLE), up)
        ch.at(pa[0], pa[2], "solid").face([pa, pb, qb, qa], f4(PURPLE_D), (-up[0], -up[1], -up[2]))
        shop.quad(p - 0.1, q + 0.1, yb - 0.22, yb, out, f4(PURPLE_D))
    for s, right in ((0.01, True), (L - 0.01, False)):              # (the ends of the set-back part, facing in)
        shop.side(s, 0.0, FL, 0.0, d, SHADE, right)
    w.flat(a, b, 0.0, -d, FL - 0.001, WHITE, up=False, layer="tile")    # (the underside of the floor above)
    for x in (w0 + 0.12, (w0 + w1) / 2, w1 - 0.12):                 # its columns at the front
        wbox(ch, x - 0.13, x + 0.13, th, FL, Z0 + 0.02, Z0 + 0.28, WHITE, "tile")
    wbox(ch, w0 + 0.006, w1 - 0.01, 0.0, th, Z0, Z0 + d, STONE)     # the terrace
    _wavy(ch, [(w1, Z0 + 0.08), (w0 + 0.08, Z0 + 0.08), (w0 + 0.08, Z0 + d)], th)
    # ---- above: the half-round windows over a band, the windows under them
    n = 2
    for k in range(n):
        p, q = a + (b - a) * k / n + 0.25, a + (b - a) * (k + 1) / n - 0.25
        arch(w, p, q, FL + 1.35, k + 1)
        w.window(p + 0.1, q - 0.1, FL + 0.35, FL + 1.2, 70 + k, cols=3, transom=0.0, frame=FRAME)
    w.box(a, b, FL + 1.22, FL + 1.3, 0.0, 0.08, SHADE, "tile")


def _wavy(ch, pts, y0):
    """The white railing of round-topped loops, two tall and one short, along pts (at height y0)."""
    c = RAIL
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        ln = math.hypot(bx - ax, bz - az)
        n = max(1, int(ln / 0.32))
        ux, uz = (bx - ax) / ln, (bz - az) / ln
        for i in range(n):
            px, pz = ax + ux * ln * (i + 0.5) / n, az + uz * ln * (i + 0.5) / n
            h = (0.95, 1.15, 0.8)[i % 3]
            r = 0.09
            for sgn in (-1, 1):
                wbar(ch, (px + ux * r * sgn, y0, pz + uz * r * sgn), (px + ux * r * sgn, y0 + h - r, pz + uz * r * sgn), 0.03, c)
            m = 4
            for j in range(m):
                t0, t1 = math.pi * j / m, math.pi * (j + 1) / m
                wbar(ch, (px + ux * r * math.cos(t0), y0 + h - r + r * math.sin(t0), pz + uz * r * math.cos(t0)),
                     (px + ux * r * math.cos(t1), y0 + h - r + r * math.sin(t1), pz + uz * r * math.cos(t1)), 0.03, c)
        wbar(ch, (ax, y0 + 0.25, az), (bx, y0 + 0.25, bz), 0.03, c)


def _drum(app, ch, zones, font):
    """The round tower left of the entrance (seen from the road), 水木生活中心 down it in purple, facing the steps."""
    cx, cz, r, h = SM.DRUM
    b = ch.at(cx, cz, "tile")
    b.prism(cx, cz, r, 0.0, h, WHITE, n=30)
    b.prism(cx, cz, r + 0.03, h - 0.25, 0.26, SHADE, n=30)
    nx, nz = -0.62, -0.785                                          # (the side towards the steps: north-west)
    rot = math.degrees(math.atan2(-nx, nz))
    x, z = cx + nx * (r + 0.02), cz + nz * (r + 0.02)
    if font:
        for i, c in enumerate("水木生活中心"):
            app.world_text(c, x, h - 1.15 - 0.62 * i, z, rot, 21, "#a03690", zones, font)
    else:
        app.world_text("SHUI MU", x, h - 2.0, z, rot, 12, "#a03690", zones)


def _east(app, ch, zones):
    """The east side: the floor above as the wing's, the FamilyMart's shop front and its sign below."""
    e = Wall(ch, (X1, Z1), (1.0, 0.0), 54)                          # s from its south end (on your left, seen from the east)
    L = Z1 - Z0
    e.quad(0.0, L, 0.0, TOP, 0.0, WHITE, "tile")
    f0, f1 = 0.6, 3.4                                               # the FamilyMart: lit glass, white frame, its sign
    e.quad(f0, f1, 0.35, 2.4, 0.01, f4(hexrgb("#eef0ee")))
    for i in range(4):
        g0, g1 = f0 + (f1 - f0) * i / 4 + 0.04, f0 + (f1 - f0) * (i + 1) / 4 - 0.04
        e.glass(g0, g1, 0.42, 2.3, 0.02, 0.93, True)
    e.quad(f0 + 0.2, f0 + 0.75, 0.55, 1.6, 0.026, f4(hexrgb("#4f86e0")))      # (drinks in the fridges behind the glass)
    e.quad(f0 + 0.9, f0 + 1.45, 0.55, 1.6, 0.026, f4(hexrgb("#d9534f")))
    e.box(f0 - 0.1, f1 + 0.1, 2.45, 3.0, 0.0, 0.14, f4(hexrgb("#fbfbf9")))
    e.quad(f0 - 0.1, f1 + 0.1, 2.83, 2.93, 0.145, f4(FM_BLUE))
    e.quad(f0 - 0.1, f1 + 0.1, 2.52, 2.62, 0.145, f4(FM_GREEN))
    e.quad(f0 - 0.1, f1 + 0.1, 2.67, 2.78, 0.145, f4(hexrgb("#fbfbf9")))
    for s in (f0 - 0.25, f1 + 0.25):
        e.box(s - 0.12, s + 0.12, 0.0, FL, 0.0, 0.18, WHITE, "tile", sides="flr")
    e.aircon(f1 + 0.6, 1.3, pipe=1)
    e.window(f1 + 1.2, L - 0.4, 1.0, 2.3, 101, cols=2, frame=FRAME)
    n = 2                                                           # above: the half-round windows
    for k in range(n):
        p, q = 0.5 + (L - 2.4) * k / n + 0.15, 0.5 + (L - 2.4) * (k + 1) / n - 0.15
        arch(e, p, q, FL + 1.35, k + 3)
        e.window(p + 0.1, q - 0.1, FL + 0.35, FL + 1.2, 110 + k, cols=3, transom=0.0, frame=FRAME)
    e.box(0.0, L, FL + 1.22, FL + 1.3, 0.0, 0.08, SHADE, "tile")
    ex, _y, ez = e.p((f0 + f1) / 2, 0.0, 0.16)
    app.world_text("FamilyMart", ex, 2.725, ez, -90, 5.0, "#0b68b2", zones)   # (in the white band, between the stripes)


def _west_back(ch):
    west = Wall(ch, (X0, Z0), (-1.0, 0.0), 55)                      # s from its north end (on your left, seen from the west)
    L = Z1 - Z0
    west.quad(0.0, L, 0.0, TOP, 0.0, WHITE, "tile")
    for k, s in enumerate((1.6, 3.4)):
        west.window(s, s + 0.9, 1.0, 2.2, 120 + k, cols=2, frame=FRAME)
        west.window(s, s + 0.9, FL + 0.6, FL + 1.8, 125 + k, cols=2, frame=FRAME)
    back = Wall(ch, (X0, Z1), (0.0, 1.0), 56)                       # s from its west end (on your left, seen from the south)
    back.quad(0.0, X1 - X0, 0.0, TOP, 0.0, WHITE, "tile")
    for k, s in enumerate((2.6, 4.4, 6.2)):
        back.window(s, s + 1.1, 1.1, 2.2, 130 + k, cols=2, frame=FRAME)
        back.window(s, s + 1.1, FL + 0.6, FL + 1.8, 135 + k, cols=2, frame=FRAME)
        back.aircon(s + 0.2, FL + 0.1, pipe=1 if k % 2 else -1)
    back.quad(7.6, 8.4, 0.0, 2.1, 0.012, f4(hexrgb("#9aa0a4")))     # (the kitchen's back door)
    # ---- the stair tower: taller than the block, a vent grille, a window high up, a rail round its top
    x0, z0, x1, z1, h = SM.STAIR
    wbox(ch, x0, x1, TOP, h, z0, z1, WHITE, "tile")
    t = Wall(ch, (x0, z1), (0.0, 1.0), 57)
    for k in range(4):
        for j in range(3):
            t.quad(0.45 + 0.3 * j, 0.7 + 0.3 * j, h - 1.6 + 0.22 * k, h - 1.45 + 0.22 * k, 0.02, f4(hexrgb("#4a4e52")))
    t.window(0.4, 1.4, h - 3.4, h - 2.5, 140, cols=2, transom=0.0, frame=FRAME)
    tw = Wall(ch, (x0, z0), (-1.0, 0.0), 58)
    tw.window(0.4, 1.4, h - 3.4, h - 2.5, 141, cols=2, transom=0.0, frame=FRAME)
    for (ax, az), (bx, bz) in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
        wbar(ch, (ax, h + 0.9, az), (bx, h + 0.9, bz), 0.04, STEEL)
        for f in (0.0, 0.5):
            px, pz = ax + (bx - ax) * f, az + (bz - az) * f
            wbar(ch, (px, h, pz), (px, h + 0.9, pz), 0.04, STEEL)


def _roof(ch):
    p = SM.PARAPET
    wbox(ch, X0 + 0.1, X1 - 0.1, TOP - 0.05, TOP + 0.02, Z0 + 0.1, Z1 - 0.1, hexrgb("#b9b8b2"))
    for x0, x1, z0, z1 in ((X0, X1, Z0, Z0 + 0.2), (X0, X1, Z1 - 0.2, Z1), (X0, X0 + 0.2, Z0, Z1), (X1 - 0.2, X1, Z0, Z1)):
        wbox(ch, x0, x1, TOP, TOP + p, z0, z1, WHITE, "tile")
    for x, z in ((X0 + 3.0, Z0 + 2.5), (X0 + 5.5, Z1 - 1.6)):       # (a fan box and an exhaust on the roof)
        wbox(ch, x - 0.5, x + 0.5, TOP, TOP + 0.7, z - 0.5, z + 0.5, hexrgb("#e4e3dd"))
        wbox(ch, x - 0.15, x + 0.15, TOP + 0.7, TOP + 1.0, z - 0.15, z + 0.15, hexrgb("#9aa0a4"))

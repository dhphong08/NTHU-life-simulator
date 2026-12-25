"""The Student Union in 3D, after photos of the real one (its plan: nthu/union.py).

Small white tiles; on every storey a row of deep-set windows (the ground floor's behind bars), an air conditioner
here and there.  The way in: a wall of glass in dark blue frames, set back, the floors' slabs across it, behind a
cage of light blue steel standing out of the front (orange round its top storey); three steps up to the glass doors,
a red sign of lights over them; on the left the name on its yellow board between two orange posts on a concrete
block; on the right the stair tower, a storey taller, its two purple banners, a red-brick planter of red-leaved
plants and the pole of spotlights before it.  A railing along the flat roof; behind, the bicycles in their stands.
"""

import math

from nthu import union as SU
from nthu.ride import BIKE_FA, BIKE_RA
from nthu.world import zone_of

from .fonts import cjk_font
from .ubike import plain_parts, SIT, stand_parts
from .util import f4, hexrgb
from .walls import railing, roof, tile, Wall, wbar, wbox

TILES = tile(hexrgb("#e8e8e3"), "square")
TOWER_T = tile(hexrgb("#f0f0ec"), "white")
BRICK = tile(hexrgb("#a24a36"), "red")
INSIDE = f4(hexrgb("#cfd0cc"))                 # the sides of the windows' recesses
SILL = f4(hexrgb("#f4f4f0"))
FRAME = hexrgb("#5a5e62")
STEEL, ORANGE = hexrgb("#5aa8d8"), hexrgb("#f2a21e")
NAVY = f4(hexrgb("#1f2c4e"))
PURPLE, LILAC = f4(hexrgb("#7a3ea6")), f4(hexrgb("#c9a2e6"))
CONCRETE = f4(hexrgb("#a9a8a2"))
X0, X1, Z0, Z1 = SU.X0, SU.X1, SU.Z0, SU.Z1
GROUND, LEVEL, ROOF, TOP = SU.GROUND, SU.LEVEL, SU.ROOF, SU.TOP
Y_STRIP = 0.045                                # the concrete strip the bicycles stand on (over the lawn)
GLASS = f4(hexrgb("#a6bac6"), 0.26)            # the ground floor's glass: see-through (the layer "glass") ...
HALL_D, HALL_SIDE = 3.0, 0.4                   # ... into the hall behind it: how deep, how much wider than the bay


def build_union(app):
    ch = app._chunks
    L, D = X1 - X0, Z1 - Z0
    zones = (zone_of(*SU.POS),)
    front = Wall(ch, (X0, Z1), (0.0, 1.0), 71)                     # (from its west end, on the left)
    _storeys(front, 0.0, SU.BAY[0], ((0.35, 1.25), (1.75, 2.65)), 1, bars=True)
    front.quad(SU.BAY[0], SU.BAY[1], ROOF, TOP, 0.0, TILES, "tile")  # (over the way in: the parapet)
    _bay(app, ch, front, zones)
    _tower(app, ch, front, zones)
    _name(app, ch, front, zones)
    _planter(ch, front)
    for wall, ln, k, cols in ((Wall(ch, (X1, Z1), (1.0, 0.0), 72), D, 2, ((0.5, 1.3), (2.0, 2.8), (3.5, 4.3))),
                              (Wall(ch, (X0, Z0), (-1.0, 0.0), 73), D, 3, ((0.5, 1.3), (1.9, 2.7), (3.3, 4.1))),
                              (Wall(ch, (X1, Z0), (0.0, -1.0), 74), L, 4, ((0.5, 1.3), (1.9, 2.7), (3.3, 4.1), (4.7, 5.5), (6.1, 6.9)))):
        _storeys(wall, 0.0, ln, cols, k, bars=k != 2)
    _side_door(ch, Wall(ch, (X0, Z0), (-1.0, 0.0), 75), D)
    for wall, ln in ((front, L), (Wall(ch, (X1, Z1), (1.0, 0.0), 76), D), (Wall(ch, (X0, Z0), (-1.0, 0.0), 77), D),
                     (Wall(ch, (X1, Z0), (0.0, -1.0), 78), L)):
        wall.box(-0.05, ln + 0.05, TOP - 0.12, TOP, 0.0, 0.1, SILL, sides="ftb")     # the parapet's coping
    roof(ch, [(X0, Z0), (X1, Z0), (X1, Z1), (X0, Z1)], TOP, f4(hexrgb("#9a9a96")))
    railing(ch, [(X0 + 0.3, Z1 - 0.3), (X0 + SU.TOWER[0] - 0.2, Z1 - 0.3)], TOP, 0.9, f4((150, 156, 162)))
    _bikes(app, ch)


def _holes(w, s0, s1, y0, y1, holes, col, out=0.0, layer="tile"):
    """The face of a wall from s0 to s1, y0 to y1, round rectangular holes [(s0, s1, y0, y1)]."""
    ys = sorted({y0, y1} | {h[2] for h in holes} | {h[3] for h in holes})
    for ya, yb in zip(ys, ys[1:]):
        if yb <= y0 or ya >= y1:
            continue
        s = s0
        for a, b in sorted((h[0], h[1]) for h in holes if h[2] < yb and h[3] > ya):
            if a > s:
                w.quad(s, a, ya, yb, out, col, layer)
            s = max(s, b)
        if s < s1:
            w.quad(s, s1, ya, yb, out, col, layer)


def _storeys(w, s0, s1, cols, seed, bars=False):
    """A stretch of wall with its windows: on every storey one in each of cols (from .. to along the wall), deep-set,
    a sill under it; the ground floor's taller ones behind bars; an air conditioner under some of them."""
    holes = [(a, b, 0.9, 2.3) for a, b in cols]
    for k in range(SU.LEVELS):
        y = GROUND + k * LEVEL + 0.35
        holes += [(a, b, y, y + 0.85) for a, b in cols]
    _holes(w, s0, s1, 0.0, TOP, holes, TILES)
    for i, (a, b, y0, y1) in enumerate(holes):
        dep = 0.18
        w.side(a, y0, y1, -dep, 0.0, INSIDE, True, "solid")
        w.side(b, y0, y1, -dep, 0.0, INSIDE, False, "solid")
        w.flat(a, b, -dep, 0.0, y1, INSIDE, up=False)
        w.flat(a, b, -dep, 0.06, y0, SILL)
        w.box(a - 0.04, b + 0.04, y0 - 0.06, y0, 0.0, 0.06, SILL, sides="fb")
        w.window(a, b, y0, y1, seed * 50 + i, cols=2, transom=0.3, out=-dep + 0.03, frame=FRAME)
        if y0 < 1.0 and bars:                                       # (the ground floor: bars before the glass)
            n = int((b - a) / 0.11)
            for j in range(1, n):
                s = a + (b - a) * j / n
                w.quad(s - 0.012, s + 0.012, y0, y1, -0.04, f4((70, 74, 80)))
        elif y0 > 1.0 and (seed * 7 + i * 3) % 5 == 0:              # an air conditioner under it
            w.aircon((a + b) / 2 - 0.25, y0 - 0.5, pipe=0)


def _bay(app, ch, w, zones):
    """The way in: the glass set back, its frames and the floors' slabs; the steps and the doors; the steel cage."""
    b0, b1, r = SU.BAY[0], SU.BAY[1], SU.RECESS
    fl = SU.STEPS * SU.STEP_H
    w.side(b0, 0.0, ROOF, -r, 0.0, TILES, True)                     # the side of the recess (the other one: the
    #                                                                 tower's), its ceiling
    w.flat(b0, b1, -r, 0.0, ROOF, INSIDE, up=False)
    g = w.sub(0.0, -r, 1)                                           # the glass wall, its frames
    on = True
    for k in range(SU.LEVELS + 1):
        ya = fl if k == 0 else GROUND + (k - 1) * LEVEL + 0.22
        yb = GROUND if k == 0 else GROUND + k * LEVEL
        posts = [b0, b0 + 0.8, b0 + 1.6, b0 + 2.4, b1] if k else [b0, SU.DOOR[0], SU.DOOR[1], b1]
        for i, (a, b) in enumerate(zip(posts, posts[1:])):
            if k == 0 and i == 1:
                continue                                            # (the doors: below)
            if k == 0:                                              # (the ground floor: into the hall, _hall)
                g.quad(a + 0.03, b - 0.03, ya + 0.03, yb - 0.03, 0.02, GLASS, "glass")
            else:
                g.glass(a + 0.03, b - 0.03, ya + 0.03, yb - 0.03, 0.02, 0.62 + 0.05 * ((i + k) % 3), on)
            g.quad(a - 0.03, a + 0.03, ya, yb, 0.03, NAVY)
        g.quad(b1 - 0.03, b1, ya, yb, 0.03, NAVY)
        if k:                                                       # the floor's slab, a ledge with its rail
            g.box(b0, b1, ya - 0.22, ya, 0.0, 0.32, f4(hexrgb("#e4e4df")))
            railing(ch, [w.p(b0 + 0.05, 0.0, -r + 0.28)[::2], w.p(b1 - 0.05, 0.0, -r + 0.28)[::2]], ya, 0.85, f4((60, 70, 96)), step=0.4, w=0.025)
    g.quad(b0, b1, GROUND, ROOF, 0.005, f4(hexrgb("#2a3040")))       # (behind the glass of the floors above: no gaps
    #                                                                 into the empty inside of the building)
    for a, b in ((b0, SU.DOOR[0]), (SU.DOOR[1], b1)):                # (and the ground floor's frames along the bottom and
        g.quad(a, b, fl, fl + 0.03, 0.03, NAVY)                     #  the top of its panes)
        g.quad(a, b, GROUND - 0.03, GROUND, 0.03, NAVY)
    d0, d1 = SU.DOOR
    g.quad(d0 + 0.05, d1 - 0.05, fl, 2.55, 0.02, GLASS, "glass")   # the doors
    g.quad(d0, d1, 2.62, GROUND, 0.012, f4(hexrgb("#262a33")))      # (the panel over them, the sign on it)
    _hall(g, fl)
    for s in (d0, (d0 + d1) / 2, d1):
        g.quad(s - 0.04, s + 0.04, fl, 2.6, 0.035, NAVY)
    g.quad(d0, d1, 2.55, 2.62, 0.035, NAVY)
    g.quad(d0 + 0.15, d1 - 0.15, 2.66, 2.9, 0.03, f4(hexrgb("#1a1a1e")))     # the red sign of lights over them
    g.quad(d0 + 0.2, d1 - 0.2, 2.71, 2.85, 0.035, f4(hexrgb("#ff4a2e")), "win_on")
    g.box(b0, b1, 0.0, fl, 0.0, r, CONCRETE, sides="ft", tcol=f4(hexrgb("#bdbcb6")))   # the landing, the steps
    for j in range(SU.STEPS):
        w.box(b0 + 0.15, b1 - 0.15, j * SU.STEP_H, (j + 1) * SU.STEP_H, 0.0, (SU.STEPS - j) * SU.STEP_D, CONCRETE,
              sides="ftlr", tcol=f4(hexrgb("#bdbcb6")))
    for s in (b0 + 0.25, b1 - 0.25):                                # handrails down the steps
        x, _y, z0 = w.p(s, 0.0, -0.1)
        z1 = w.p(s, 0.0, SU.STEPS * SU.STEP_D)[2]
        for z, y in ((z0, fl), (z1, 0.0)):
            wbar(ch, (x, y, z), (x, y + 0.9, z), 0.04, (190, 194, 198))
        wbar(ch, (x, fl + 0.9, z0), (x, 0.9, z1), 0.045, (190, 194, 198))
    # the steel cage: posts before the front, beams at every floor, beams back to the glass; orange at the top
    o = SU.FRAME_OUT
    for s in SU.FRAME_S:
        wbar(ch, w.p(s, 0.0, o), w.p(s, ROOF + 0.15, o), 0.12, STEEL)
    for k in range(SU.LEVELS + 1):
        y = GROUND + k * LEVEL
        col = ORANGE if k >= SU.LEVELS - 1 else STEEL
        wbar(ch, w.p(SU.FRAME_S[0], y, o), w.p(SU.FRAME_S[-1], y, o), 0.1, col)
        for s in SU.FRAME_S:
            wbar(ch, w.p(s, y, o), w.p(s, y, -r + 0.05), 0.08, col)
        if k < SU.LEVELS:                                           # (a thinner one half way up each storey)
            wbar(ch, w.p(SU.FRAME_S[0], y + LEVEL / 2, o), w.p(SU.FRAME_S[-1], y + LEVEL / 2, o), 0.06, STEEL)
    for s in (SU.FRAME_S[0], SU.FRAME_S[-1]):                       # (and on the top storey, up the sides)
        wbar(ch, w.p(s, ROOF, -r + 0.05), w.p(s, ROOF - LEVEL, -r + 0.05), 0.08, ORANGE)
    lx, lz = SU.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, 2.92, Z1 - 0.3, 0.07, f4((255, 246, 220)))


def _hall(g, fl):
    """The hall behind the ground floor's glass (lit by its own lights, the layer "lobby"), after the photo from inside:
    a terrazzo floor, a white ceiling of panels and lights, navy trim, the wishing wall with its panda on the right."""
    a0, a1 = SU.BAY[0] - HALL_SIDE, SU.BAY[1] + HALL_SIDE
    d, yt, hall = HALL_D, GROUND - 0.02, "lobby"
    g.flat(a0, a1, -d, 0.0, fl + 0.002, f4(hexrgb("#8f8682")), True, hall)
    for k in range(1, 5):                                           # (the floor's joints, the ceiling's panels)
        o = -d * k / 5
        g.flat(a0, a1, o - 0.006, o + 0.006, fl + 0.004, f4(hexrgb("#7a726e")), True, hall)
    g.flat(a0, a1, -d, 0.0, yt, f4(hexrgb("#e9e9e6")), False, hall)
    for o in (-0.7, -1.7, -2.6):
        for sc in (a0 + 0.7, (a0 + a1) / 2, a1 - 0.7):
            g.flat(sc - 0.25, sc + 0.25, o - 0.12, o + 0.12, yt - 0.01, (1.0, 1.0, 1.0, 1.0), False, "lamp")
    wall = f4(hexrgb("#ebe8da"))
    g.side(a0, fl, yt, -d, 0.0, wall, True, hall)
    g.side(a1, fl, yt, -d, 0.0, wall, False, hall)
    g.quad(a0, a1, fl, yt, -d, wall, hall)
    g.quad(a0, a1, fl, fl + 0.14, -d + 0.005, f4(hexrgb("#1f2a48")), hall)                 # (navy skirting)
    m0, m1 = a1 - 2.3, a1 - 0.2                                                           # the wishing wall
    for s0, s1, y0, y1, col, k in ((m0, m1, fl + 0.1, fl + 2.3, "#f6eef2", 0.006), (m0, m1, fl + 0.1, fl + 0.7, "#efc9d4", 0.01),
                                   (m0, m1, fl + 0.7, fl + 0.76, "#f0a24a", 0.01)):
        g.quad(s0, s1, y0, y1, -d + k, f4(hexrgb(col)), hall)
    for i in range(9):                                              # (its bubbles of wishes)
        cx, cy = m0 + 0.25 + (i % 5) * 0.4 + (0.2 if i >= 5 else 0.0), fl + (1.85 if i < 5 else 1.35)
        g.quad(cx - 0.13, cx + 0.13, cy - 0.12, cy + 0.12, -d + 0.012, f4(hexrgb(("#d9c8ec", "#cfe0f2", "#f2d0dc")[i % 3])), hall)
    g.quad(m0 + 0.3, m0 + 0.62, fl + 0.85, fl + 1.2, -d + 0.012, f4(hexrgb("#f4f4f2")), hall)      # (the panda)
    for e in (m0 + 0.32, m0 + 0.54):
        g.quad(e, e + 0.08, fl + 1.12, fl + 1.2, -d + 0.016, f4(hexrgb("#222226")), hall)
    g.quad(m1 - 0.55, m1 - 0.1, fl + 0.22, fl + 0.36, -d + 0.012, f4(hexrgb("#2e3a66")), hall)     # ("NTHU")


def _tower(app, ch, w, zones):
    """The stair tower, a storey taller than the rest, its two purple banners: the motto, a panda at the bottom."""
    t0, t1, o = SU.TOWER[0], SU.TOWER[1], SU.TOWER_OUT
    xa, _y, za = w.p(t0, 0.0, o)
    xb = w.p(t1, 0.0)[0]
    wbox(ch, xa, xb - 0.01, 0.0, SU.TOWER_TOP, Z1 - 1.8, za, TOWER_T, "tile")    # (its east side 1 cm inside the
    wbox(ch, xa - 0.04, xb + 0.03, SU.TOWER_TOP - 0.12, SU.TOWER_TOP, Z1 - 1.84, za + 0.04, SILL)   # east wall's)
    y0, y1 = SU.BANNER_Y
    font = cjk_font()
    for i, (words, s0, s1) in enumerate(SU.BANNERS):
        w.quad(s0, s1, y0, y1, o + 0.012, PURPLE)
        for e in (s0, s1 - 0.04):
            w.quad(e, e + 0.04, y0, y1, o + 0.016, LILAC)
        for j in range(14):                                         # plum blossoms scattered on it
            fs = s0 + 0.08 + (s1 - s0 - 0.16) * (((j * 7 + i * 3) % 11) / 10.0)
            fy = y0 + 1.2 + (y1 - y0 - 1.5) * (((j * 5 + i) % 13) / 12.0)
            w.disc(fs, fy, 0.045, o + 0.018, LILAC, n=6)
        m = (s0 + s1) / 2
        x, _y, z = w.p(m, 0.0, o + 0.03)
        if font:
            for k, c in enumerate(words):
                app.world_text(c, x, y1 - 0.75 - k * 1.25, z, 0, 13, "#ffffff", zones, font)
        w.disc(m, y0 + 0.95, 0.24, o + 0.02, f4(hexrgb("#f6f6f4")), n=18)     # the panda
        for dx in (-0.17, 0.17):
            w.disc(m + dx, y0 + 1.15, 0.08, o + 0.022, f4(hexrgb("#1c1c20")), n=10)
            w.disc(m + dx * 0.5, y0 + 0.98, 0.055, o + 0.024, f4(hexrgb("#1c1c20")), n=8)
        w.disc(m, y0 + 0.86, 0.03, o + 0.026, f4(hexrgb("#1c1c20")), n=6)
        if font:
            app.world_text(("未來", "由我")[i], x, y0 + 0.42, z, 0, 5, "#ffffff", zones, font)


def _name(app, ch, w, zones):
    """The name, top to bottom on a yellow board between two orange posts, on a block of concrete."""
    a, b, o0, o1, h = SU.PEDESTAL
    w.box(a, b, 0.0, h, o0, o1, CONCRETE, sides="ftlrk", tcol=f4(hexrgb("#b8b7b1")))
    m = (o0 + o1) / 2
    for s in SU.POSTS:
        w.box(s - 0.07, s + 0.07, h, 3.75, m - 0.07, m + 0.07, f4(ORANGE), sides="ftlrk")
    p0, p1 = SU.POSTS[0] + 0.07, SU.POSTS[1] - 0.07
    w.box(p0, p1, 1.35, 3.55, m - 0.03, m + 0.03, f4(hexrgb("#f6c42a")), sides="ftbk")
    font = cjk_font()
    if font:
        x, _y, z = w.p((p0 + p1) / 2, 0.0, m + 0.035)
        for k, c in enumerate(SU.NAME):
            app.world_text(c, x, 3.3 - k * 0.36, z, 0, 8, "#262420", zones, font)


def _planter(ch, w):
    """The red-brick planter, its red-leaved plants, the pole of spotlights in it."""
    a, b, o0, o1, h = SU.PLANTER
    w.box(a, b, 0.0, h, o0, o1, BRICK, "tile", sides="flrk")
    w.box(a, b, h - 0.06, h, o0, o1, f4(hexrgb("#b9b3a8")), sides="t")
    w.flat(a + 0.06, b - 0.06, o0 + 0.06, o1 - 0.06, h - 0.04, f4(hexrgb("#4a3a2a")))
    for k, (s, o) in enumerate(((a + 0.35, o0 + 0.35), (a + 0.85, o1 - 0.3), (b - 0.45, o0 + 0.4))):
        x, _y, z = w.p(s, 0.0, o)
        for j in range(9):                                          # (long leaves fanning out and up)
            ang = j * 2.4 + k
            ln = 0.55 + 0.12 * (j % 3)
            tip = (x + math.cos(ang) * ln * 0.55, h + 0.35 + ln * 0.75, z + math.sin(ang) * ln * 0.55)
            wbar(ch, (x, h - 0.02, z), tip, 0.06, ((122, 32, 52), (164, 46, 66), (86, 110, 52))[j % 3])
    ps, po, ph = SU.POLE
    x, _y, z = w.p(ps, 0.0, po)
    wbar(ch, (x, h, z), (x, ph, z), 0.12, (196, 200, 204))
    for j in range(6):                                              # six spotlights on short arms near its top
        ang = j * math.pi / 3 + 0.3
        y = ph - 1.0 + 0.2 * (j % 3)
        ex, ez = x + math.cos(ang) * 0.38, z + math.sin(ang) * 0.38
        wbar(ch, (x, y - 0.2, z), (ex, y + 0.15, ez), 0.04, (196, 200, 204))
        wbox(ch, ex - 0.08, ex + 0.08, y + 0.1, y + 0.3, ez - 0.08, ez + 0.08, (200, 204, 208))
        ch.at(ex, ez, "lamp").blob(ex, y + 0.08, ez, 0.06, f4((255, 250, 230)))


def _side_door(ch, w, ln):
    """The side door at the front end of the west wall, under a flat canopy."""
    s0, s1 = ln - 1.4, ln - 0.4
    w.quad(s0 - 0.06, s1 + 0.06, 0.0, 2.36, 0.01, NAVY)
    w.glass(s0, s1, 0.04, 2.3, 0.02, 0.55, True)
    w.quad((s0 + s1) / 2 - 0.03, (s0 + s1) / 2 + 0.03, 0.0, 2.3, 0.025, NAVY)
    w.box(s0 - 0.4, s1 + 0.4, 2.55, 2.72, 0.0, 0.95, f4(hexrgb("#e6e6e1")), tcol=f4(hexrgb("#c8c8c3")))
    w.quad(s0 - 0.4, s1 + 0.4, 2.55, 2.59, 0.951, NAVY)


def _bikes(app, ch):
    """The students' bicycles in their stands behind the building, on a strip of concrete."""
    z0, z1 = SU.BIKE_Z0, Z0
    ch.at(SU.POS[0], (z0 + z1) / 2, "ground").rect((X0 + 0.2, z0 - 0.1, X1 - 0.2, z1), Y_STRIP, f4(hexrgb("#bdb8ae")))
    cols = ("#2a3f6e", "#8a2a2a", "#3c3c42", "#2f6a4a", "#a2a6ac", "#26262a", "#c8a03a", "#5a3a6a", "#2f6f86")
    zc = z1 - 0.12 - 0.86                                           # (the front wheels just short of the wall)
    for i in range(SU.BIKES):
        x = X0 + 0.6 + i * SU.BIKE_GAP
        b = ch.at(x, zc)
        app.ubike_shapes(b, stand_parts(), x, zc + 0.88, 0.0, Y_STRIP)
        if i in (3, 8):                                             # (a stand or two is free)
            continue
        head = 0.03 * ((i * 5) % 3 - 1)
        shapes = plain_parts(hexrgb(cols[(i * 4) % len(cols)]), (-0.14, 0.08, 0.2, -0.05, 0.12, -0.2)[i % 6], 0.4 + 0.9 * i, i % 4 == 1)
        g = ch.at(x, zc, "ground")                                  # (no shadow of its own: one painted under it)
        app.ubike_shapes(g, shapes, x, zc, head, Y_STRIP + SIT - 0.003)
        for lz, rx, rz, dy, col in ((-0.03, 0.15, 0.9, 0.002, (90, 92, 99)), (BIKE_RA[2], 0.036, 0.13, 0.005, (26, 26, 30)),
                                    (BIKE_FA[2], 0.036, 0.13, 0.005, (26, 26, 30))):
            g.ground([(x + rx * math.cos(t * math.pi / 9), zc + lz + rz * math.sin(t * math.pi / 9)) for t in range(18)],
                     Y_STRIP + dy, f4(col))

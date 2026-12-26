"""XCB in 3D, after photos of the real one (its plan: nthu/xcb.py).

The front, towards the main road: a long white wall under the roof's deep white edge.  In the middle the entrance -
three bays of glass doors between white pillars, up three steps - under a slatted white canopy, the welcome sign over
it in rainbow lights, a dark band of high windows above; left the name in gold (清華 小吃部) over the terrace, its tables
behind a railing; right a ramp up to the landing, along a concrete wall, with white rails.  On the roof: the round
water tower, its pipes over the edge, a railing.  The back: the covered way on white posts and struts, the white back
door, the post office's ATM; at its east end the spiral stair in its cage up to the roof.
(The counters inside: interiors._interior_xcb.)
"""

import colorsys
import math

from nthu import xcb as XB
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb, mix
from .walls import tile, Wall, wbar as _bar, wbox as _box

WHITE, SHADE = tile(hexrgb("#f1f0ea"), "white"), tile(hexrgb("#d9d8d0"), "white")     # (in the layer "tile")
EDGE_W = f4(hexrgb("#f4f3ee"))
STONE, STEP = hexrgb("#b7b2a8"), hexrgb("#c9c4ba")
WOOD, DECK = hexrgb("#8a5a3a"), hexrgb("#c8c4bc")
CONCRETE = hexrgb("#cdbfb2")
RAIL, STEEL, NAVY = hexrgb("#f2f2f0"), hexrgb("#7f858b"), hexrgb("#2b3440")
FRAME, DARK = hexrgb("#2f3032"), (0.10, 0.11, 0.13, 1.0)
GOLD = "#b0801c"
X0, X1, Z0, Z1 = XB.X0, XB.X1, XB.Z0, XB.Z1
WZ, FL = XB.WALL_Z, XB.FLOOR
WALL_H, TOP = XB.EDGE[0], XB.TOP                                    # the walls stand under the roof slab
MID_X = (X0 + X1) / 2


def build_xcb(app):
    ch = app._chunks
    zones = (zone_of(X0, Z0),)
    font = cjk_font()
    fw = Wall(ch, (X1, WZ), (0.0, -1.0), 31)                        # the front wall: s from its east end (seen from the road)
    fw.quad(0.0, X1 - X0, 0.0, WALL_H, 0.0, WHITE, "tile")
    _entrance(app, ch, fw, zones, font)
    _terrace(app, ch, fw, zones, font)
    _ramp(ch, fw)
    _ends(ch)
    _back(app, ch, zones, font)
    _roof(ch)
    _spiral(ch)
    app.guard.box([(X0, Z0), (X1, Z0), (X1, Z1), (X0, Z1)], 0.0, TOP)     # (the camera keeps out of all of it)
    app.guard.circle(*XB.SPIRAL, 0.0, TOP + 1.2)
    for x in XB.POSTS:
        app.guard.circle(x, Z1 + XB.WALK - 0.15, 0.07, 0.0, 2.5)


def sx(x):
    """World x -> s along the front wall (it runs from the east end, seen from the road)."""
    return X1 - x


# ---------------------------------------------------------------------------------------------- the front
def _entrance(app, ch, w, zones, font):
    e0, e1, mid = XB.ENT[0], XB.ENT[1], XB.DOOR_X
    # ---- the landing in front of the doors, the three steps down to the street, their rails
    _box(ch, e0 - 0.15, e1 + 0.15, 0.0, FL, Z0, WZ, STONE)
    for i in range(XB.STEPS):
        h = FL * (i + 1) / XB.STEPS
        _box(ch, mid - 1.8, mid + 1.8, 0.0, h, Z0 - 0.2 * (XB.STEPS - i), Z0 - 0.2 * (XB.STEPS - i - 1),
             mix(STEP, (255, 255, 255), 0.05 * i))
    for x in (mid - 0.9, mid + 0.9, mid - 1.85):                    # (hand rails down the middle and the west side)
        za, zb = Z0 - 0.62, Z0 + 0.1
        _bar(ch, (x, 0.95, za), (x, FL + 0.95, zb), 0.045, RAIL)
        for z, y in ((za + 0.04, 0.0), (zb - 0.04, FL)):
            _bar(ch, (x, y, z), (x, y + 0.97, z), 0.045, RAIL)
    # ---- three bays of glass doors between four white pillars; the hall behind them is lit
    a, b = sx(e1), sx(e0)
    yb, yt = FL, 2.42
    w.quad(a, b, yb, yt, 0.01, f4(FRAME))
    piers = [a + (b - a) * k / 3 for k in range(4)]
    for k in range(3):
        p, q = piers[k] + 0.16, piers[k + 1] - 0.16
        n = 2
        for i in range(n):
            g0, g1 = p + (q - p) * i / n + 0.03, p + (q - p) * (i + 1) / n - 0.03
            w.glass(g0, g1, yb + 0.06, 2.0, 0.02, 0.9 if (k + i) % 2 else 0.82, True)
            w.glass(g0, g1, 2.08, yt - 0.06, 0.02, 0.78, True)
        if k == 1:                                                  # (the middle doors stand open: the hall)
            what = ((p + 0.2, p + 0.5, 0.95, 1.6, "#6b4a30"), (q - 0.6, q - 0.25, 0.75, 1.5, "#c03a2e"),
                    (p + 0.7, q - 0.8, 1.55, 1.9, "#f2efe2"))       # (a counter, a stall's red board, a menu)
        else:
            what = ((p + 0.15, p + 0.55, 1.1, 1.6, "#f4f1e6"), (q - 0.5, q - 0.15, 1.2, 1.55, "#2e6db0"))   # (notices on
        for i, (c0, c1, ya, yc, col) in enumerate(what):                                                    #  the glass)
            w.quad(c0, c1, ya, yc, 0.026 + 0.003 * i, f4(hexrgb(col)))
    for s in piers:
        w.box(s - 0.14, s + 0.14, yb, yt + 0.02, 0.0, 0.12, WHITE, "tile", sides="flr")
    # ---- above: the dark band of high windows, the welcome sign, the slatted canopy
    w.quad(sx(e1), sx(e0 - 2.6), 2.98, WALL_H - 0.04, 0.012, DARK)
    for s in range(int(sx(e1)) + 1, int(sx(e0 - 2.6)) + 1):
        w.quad(s - 0.02, s + 0.02, 2.98, WALL_H - 0.04, 0.02, f4(FRAME))
    w.box(sx(mid + 2.25), sx(mid - 2.25), 2.58, 2.94, 0.06, 0.2, f4(hexrgb("#141414")))
    x, _y, z = w.p(sx(mid), 0.0, 0.215)
    text = "歡迎蒞臨國立清華大學小吃部" if font else "WELCOME TO NTHU XCB"
    step = 0.31 if font else 0.2
    for i, c in enumerate(text):                                   # (one letter at a time, each its own colour; seen
        r, g, bb = colorsys.hsv_to_rgb((0.33 - 0.75 * i / (len(text) - 1)) % 1.0, 0.75, 1.0)   #  from the road, the
        #                                                            first one is the furthest east: on your left)
        col = "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(bb * 255))
        app.world_text(c, x - (i - (len(text) - 1) / 2) * step, 2.765, z, 180, 9.5 if font else 8, col, zones,
                       *((font,) if font else ()))
    y0, y1, out = 2.42, 2.52, 1.55                                  # the canopy: a frame of white slats
    s0, s1 = sx(mid + 2.35), sx(mid - 2.35)
    c = f4(hexrgb("#f6f6f3"))
    w.box(s0, s1, y0 - 0.12, y1, out - 0.12, out, c, sides="ftblrk")   # (its front beam, a lip below it)
    for s in (s0, s1 - 0.1):
        w.box(s, s + 0.1, y0, y1, 0.0, out - 0.12, c)
    n = 16
    for i in range(1, n):
        s = s0 + (s1 - s0) * i / n
        w.box(s - 0.025, s + 0.025, y0, y1, 0.0, out - 0.12, c, sides="ftblr")
    lx, _y, lz = w.p(sx(mid), 0.0, 0.7)
    ch.at(lx, lz, "lamp").blob(lx, y0 - 0.06, lz, 0.09, f4((255, 250, 230)))


def _terrace(app, ch, w, zones, font):
    t0, t1 = XB.TERRACE
    # ---- the deck: wooden boards on its face, grey tiles on top; behind it the name in gold and the hall's windows
    _box(ch, t0, t1, 0.0, FL, Z0, WZ, DECK)
    face = Wall(ch, (t1, Z0), (0.0, -1.0), 33)                      # (its face, seen from the road)
    face.quad(0.0, t1 - t0, 0.0, FL, 0.006, f4(WOOD))
    for k in range(1, 4):
        face.quad(0.0, t1 - t0, FL * k / 4 - 0.008, FL * k / 4 + 0.008, 0.01, f4(mix(WOOD, (0, 0, 0), 0.3)))
    side = Wall(ch, (X1, WZ), (1.0, 0.0), 34)                       # (its east end: s from the wall to the front)
    side.quad(0.0, WZ - Z0, 0.0, FL, 0.006, f4(WOOD))
    for x0, x1 in ((t0 + 1.7, t0 + 3.3), (t0 + 3.7, t0 + 5.3)):     # the hall's windows over the terrace
        w.window(sx(x1), sx(x0), FL + 0.45, 2.55, int(-x0 * 10), cols=3, transom=0.25, frame=FRAME, always=True)
    # ---- the railing round it: white posts, a rail, three wires
    edge = [(t0, Z0 + 0.06), (t1 - 0.06, Z0 + 0.06), (t1 - 0.06, WZ)]
    for (ax, az), (bx, bz) in zip(edge, edge[1:]):
        n = max(1, int(math.hypot(bx - ax, bz - az) / 1.1))
        for i in range(n + 1):
            px, pz = ax + (bx - ax) * i / n, az + (bz - az) * i / n
            _bar(ch, (px, FL, pz), (px, FL + 1.0, pz), 0.05, RAIL)
        _bar(ch, (ax, FL + 1.0, az), (bx, FL + 1.0, bz), 0.06, RAIL)
        for y in (0.3, 0.55, 0.8):
            _bar(ch, (ax, FL + y, az), (bx, FL + y, bz), 0.012, STEEL)
    # ---- tables and chairs
    for i, tx in enumerate((t0 + 1.9, t0 + 3.5, t0 + 5.1)):
        tz = Z0 + 0.7
        _box(ch, tx - 0.04, tx + 0.04, FL, FL + 0.72, tz - 0.04, tz + 0.04, STEEL)
        _box(ch, tx - 0.38, tx + 0.38, FL + 0.72, FL + 0.76, tz - 0.32, tz + 0.32, hexrgb("#f4f4f2"))
        for dx in (-0.6, 0.6):
            cx = tx + dx
            col = hexrgb(("#3a3a3e", "#8a5a3a")[(i + (dx > 0)) % 2])
            _box(ch, cx - 0.2, cx + 0.2, FL + 0.44, FL + 0.48, tz - 0.2, tz + 0.2, col)
            bx_ = cx + (0.19 if dx > 0 else -0.19)
            _box(ch, bx_ - 0.025, bx_ + 0.025, FL + 0.48, FL + 0.92, tz - 0.2, tz + 0.2, col)
            for ox in (-0.16, 0.16):
                for oz in (-0.16, 0.16):
                    _box(ch, cx + ox - 0.015, cx + ox + 0.015, FL, FL + 0.44, tz + oz - 0.015, tz + oz + 0.015, STEEL)
    # ---- the name in gold down the wall beside the entrance: 清華 (the right column, seen from the road), 小吃部
    x, _y, z = w.p(sx(t0 + 0.8), 0.0, 0.02)                         # (clear of the canopy's end)
    if font:
        for col_x, chars, ytop in ((x, "清華", 3.05), (x + 0.5, "小吃部", 2.62)):
            for i, c in enumerate(chars):
                app.world_text(c, col_x, ytop - 0.42 * i, z, 180, 15, GOLD, zones, font)
    else:
        app.world_text("XCB", x + 0.2, 2.5, z, 180, 14, GOLD, zones)


def _ramp(ch, w):
    r0, r1 = XB.RAMP                                                # (low at r0, the west end; up to the landing at r1)
    za, zb = Z0 + 0.12, Z0 + 1.12

    def h(x):                                                       # (its surface)
        return FL * max(0.0, min(1.0, (x - r0) / (r1 - r0)))
    ch.at((r0 + r1) / 2, za, "solid").face([(r0, 0.02, za), (r1, FL, za), (r1, FL, zb), (r0, 0.02, zb)], f4(hexrgb("#9a9690")),
                                           (0.0, 1.0, 0.0))
    _box(ch, X0, r1, 0.0, 0.02, Z0 + 0.01, WZ, hexrgb("#a9a59f"))  # (under it and beside it: paving)
    cw = Wall(ch, (r1, Z0), (0.0, -1.0), 35)                        # the concrete wall along its outer edge, a curb on top
    n, m = 8, ch.at((r0 + r1) / 2, Z0, "solid")
    for i in range(n):
        xa, xb = r0 - 0.3 + (r1 - r0 + 0.3) * i / n, r0 - 0.3 + (r1 - r0 + 0.3) * (i + 1) / n
        ya, yb = h(xa) + 0.16, h(xb) + 0.16
        for o, nz in ((0.0, -1.0), (Z0 - za, 1.0)):                 # (its two sides, its top)
            cw.poly(((r1 - xb, 0.0, o), (r1 - xa, 0.0, o), (r1 - xa, ya, o), (r1 - xb, yb, o)), f4(CONCRETE), nrm=(0.0, 0.0, nz))
        m.face([(xa, ya, Z0), (xb, yb, Z0), (xb, yb, za), (xa, ya, za)], f4(mix(CONCRETE, (255, 255, 255), 0.15)), (0.0, 1.0, 0.0))
    for x, y, g in ((r0 - 0.3, 0.16, -1.0), (r1, FL + 0.16, 1.0)):    # (its ends)
        m.face([(x, 0.02, Z0), (x, 0.02, za), (x, y, za), (x, y, Z0)], f4(CONCRETE), (g, 0.0, 0.0))
    m.face([(r0, 0.02, zb), (r1, 0.02, zb), (r1, FL, zb)], f4(CONCRETE), (0.0, 0.0, 1.0))    # (the ramp's side towards the wall)
    for z in (Z0 + 0.06, zb + 0.08):                                # its rails: posts, a sloping top rail, a middle one
        m = 7
        for i in range(m + 1):
            x = r0 + (r1 - r0) * i / m
            _bar(ch, (x, h(x) + (0.16 if z < za else 0.0), z), (x, h(x) + 1.0, z), 0.05, RAIL)
        for y in (1.0, 0.55):
            _bar(ch, (r0, h(r0) + y, z), (r1, h(r1) + y, z), 0.05 if y > 0.9 else 0.035, RAIL)
    # ---- the wall behind it: downpipes, air conditioners, two high windows
    for x in (r0 + 0.3, r1 - 1.0):
        w.box(sx(x) - 0.06, sx(x) + 0.06, 0.0, WALL_H, 0.0, 0.1, f4(hexrgb("#b9bcbc")), sides="flr")
    for x in (r0 + 1.6, r0 + 3.0):
        w.aircon(sx(x + 0.25), 2.35, w=0.5, h=0.34, pipe=1)
        w.window(sx(x + 0.45), sx(x - 0.45), 1.25, 1.95, int(-x * 7), cols=2, transom=0.0, frame=FRAME)


def _ends(ch):
    west = Wall(ch, (X0, WZ), (-1.0, 0.0), 36)                      # s from its north end (on your left, seen from the west)
    west.quad(0.0, Z1 - WZ, 0.0, WALL_H, 0.0, WHITE, "tile")
    for k, (a, b) in enumerate(((0.6, 1.9), (2.5, 3.8))):
        west.window(a, b, FL + 0.6, 2.6, 60 + k, cols=3, transom=0.25, frame=FRAME)
    east = Wall(ch, (X1, Z1), (1.0, 0.0), 37)                       # s from its south end (on your left, seen from the east)
    east.quad(0.0, Z1 - WZ, 0.0, WALL_H, 0.0, WHITE, "tile")
    east.window(1.2, 2.3, 1.3, 2.4, 70, cols=2, frame=FRAME)
    east.aircon(2.9, 2.0, pipe=-1)
    east.quad(3.7, 4.4, 0.0, 2.1, 0.012, f4(hexrgb("#e4e2dc")))   # (a service door)
    east.quad(3.72, 4.38, 2.1, 2.16, 0.02, f4(hexrgb("#8f8e88")))
    for wall in (west, east):                                       # (the corners stand out a little)
        for s in (0.0, Z1 - WZ):
            wall.box(s - 0.08, s + 0.08, 0.0, WALL_H, 0.0, 0.06, SHADE, "tile", sides="flrk")


def _back(app, ch, zones, font):
    b = Wall(ch, (X0, Z1), (0.0, 1.0), 38)                          # s from its west end (seen from Hsin Dorm)
    b.quad(0.0, X1 - X0, 0.0, WALL_H, 0.0, WHITE, "tile")
    dx = -57.0 - X0                                                 # the back door (world.BACK_DOOR), white, in a frame
    b.quad(dx - 0.6, dx + 0.6, 0.0, 2.15, 0.01, f4(hexrgb("#d8d6d0")))
    b.quad(dx - 0.52, dx + 0.52, 0.0, 2.08, 0.025, f4(hexrgb("#f3f1ea")))
    b.quad(dx - 0.52, dx + 0.52, 1.02, 1.06, 0.03, f4(hexrgb("#d4d1c8")))
    b.box(dx + 0.3, dx + 0.42, 1.0, 1.05, 0.025, 0.08, f4(STEEL))   # (its handle)
    a = XB.ATM - X0                                                 # the ATM: a dark machine in a grey frame, the sign over it
    b.quad(a - 0.45, a + 0.45, 0.45, 1.95, 0.01, f4(hexrgb("#9da2a6")))
    b.box(a - 0.36, a + 0.36, 0.55, 1.85, -0.02, 0.06, f4(hexrgb("#1f2326")))
    b.quad(a - 0.2, a + 0.2, 1.35, 1.7, 0.065, (0.32, 0.52, 0.62, 1.0), "win_on")
    b.quad(a - 0.25, a + 0.25, 1.0, 1.12, 0.065, f4(hexrgb("#6a6e72")))
    b.box(a - 0.55, a + 0.55, 2.08, 2.42, 0.0, 0.05, f4(hexrgb("#2f8a3c")))
    b.quad(a - 0.55, a + 0.55, 2.3, 2.42, 0.055, f4(hexrgb("#f4f4f2")))
    x, _y, z = b.p(a, 0.0, 0.07)
    app.world_text("自動櫃員機 ATM" if font else "ATM", x, 2.19, z, 0, 4.2, "#ffffff", zones, *((font,) if font else ()))
    for s in (3.2, 9.0, 11.6, 14.2):                                # high windows along it
        b.window(s, s + 1.6, 1.7, 2.45, int(s * 10), cols=4, transom=0.0, frame=FRAME)
    b.aircon(7.2, 1.55, pipe=1)
    # ---- the covered way: a dark sloping eave on white posts, struts up to the wall, white underneath
    d, ya, yb = XB.WALK, 2.78, 2.5
    pts = [(X0 + 0.2, ya, Z1), (X1, ya, Z1), (X1, yb, Z1 + d), (X0 + 0.2, yb, Z1 + d)]
    nrm = (0.0, d, ya - yb)
    ln = math.hypot(*nrm)
    nrm = (0.0, nrm[1] / ln, nrm[2] / ln)
    ch.at(MID_X, Z1 + d / 2, "solid").face(pts, f4(hexrgb("#3b4350")), nrm)
    ch.at(MID_X, Z1 + d / 2, "solid").face([(p[0], p[1] - 0.05, p[2]) for p in pts], f4(hexrgb("#f2f2ee")), (0.0, -1.0, 0.0))
    o = d - 0.06
    yo = ya + (yb - ya) * o / d
    for x, g in ((X0 + 0.2, -1.0), (X1, 1.0)):                      # (its ends, up to the edge)
        ch.at(x, Z1 + d / 2, "solid").face([(x, ya - 0.05, Z1), (x, yo - 0.05, Z1 + o), (x, yo, Z1 + o), (x, ya, Z1)],
                                           f4(hexrgb("#3b4350")), (g, 0.0, 0.0))
    _box(ch, X0 + 0.2, X1, yb - 0.2, yb + 0.02, Z1 + d - 0.06, Z1 + d + 0.04, NAVY)          # (its edge)
    for x in XB.POSTS:
        pz = Z1 + d - 0.15
        _box(ch, x - 0.06, x + 0.06, 0.0, yb - 0.2, pz - 0.06, pz + 0.06, RAIL)
        for side in (-1, 1):                                        # (the struts: up from the post to the wall)
            _bar(ch, (x, 1.85, pz), (x + side * 0.9, ya - 0.08, Z1 + 0.08), 0.045, RAIL)
        _bar(ch, (x, yb - 0.25, pz), (x, ya - 0.1, Z1 + 0.06), 0.045, RAIL)
    lx, lz = -57.0, Z1 + 1.0
    ch.at(lx, lz, "lamp").blob(lx, ya - 0.2, lz, 0.08, f4((255, 250, 230)))
    ch.at(MID_X, Z1 + d / 2, "paving").face([(X0 + 0.2, 0.045, Z1), (-58.8, 0.045, Z1), (-58.8, 0.045, Z1 + d),
                                               (X0 + 0.2, 0.045, Z1 + d)], tile(hexrgb("#b9b5ad"), "square"), (0.0, 1.0, 0.0))
    ch.at(MID_X, Z1 + d / 2, "paving").face([(-55.2, 0.045, Z1), (X1, 0.045, Z1), (X1, 0.045, Z1 + d), (-55.2, 0.045, Z1 + d)],
                                              tile(hexrgb("#b9b5ad"), "square"), (0.0, 1.0, 0.0))



# ---------------------------------------------------------------------------------------------- the roof
def _roof(ch):
    o = 0.35                                                        # the slab: its deep white edge stands out all round
    _box(ch, X0 - o, X1 + o, WALL_H, TOP, Z0 - o, Z1 + o, EDGE_W)
    for x0, x1 in ((X0 - o, X1 + o),):                              # (a thin shadow line under the edge)
        _box(ch, x0, x1, WALL_H + 0.1, WALL_H + 0.14, Z0 - o - 0.005, Z0 - o + 0.005, hexrgb("#d6d5cf"))
    _box(ch, X0 - o + 0.2, X1 + o - 0.2, TOP, TOP + 0.03, Z0 - o + 0.2, Z1 + o - 0.2, hexrgb("#b9b7b0"))
    # ---- the railing along its front, pipes
    y0, y1 = TOP, TOP + 0.85
    z = Z0 - 0.1
    n = int((X1 - X0) / 1.0)
    for i in range(n + 1):
        x = X0 + 0.2 + (X1 - X0 - 0.4) * i / n
        _bar(ch, (x, y0, z), (x, y1, z), 0.04, STEEL)
    for y in (y1, y0 + 0.45):
        _bar(ch, (X0 + 0.2, y, z), (X1 - 0.2, y, z), 0.045, STEEL)
    tx, tz, r = XB.TOWER                                            # the water tower: a grey drum, a cone, the fan on top
    b = ch.at(tx, tz, "solid")
    grey = f4(hexrgb("#9ea4a6"))
    b.box(tx, tz, 2 * r + 0.3, 2 * r + 0.3, 0.3, f4(hexrgb("#7c8184")), y0=TOP)
    b.prism(tx, tz, r, TOP + 0.3, 1.0, grey, n=20)
    b.cone(tx, tz, r, TOP + 1.3, 0.38, f4(hexrgb("#8f9597")), n=20)
    b.prism(tx, tz, 0.26, TOP + 1.45, 0.37, f4(hexrgb("#c7ccce")), n=14)
    b.prism(tx, tz, 0.05, TOP + 1.82, 0.12, f4(hexrgb("#5a5f62")), n=6)
    for k in range(4):                                              # (the bands round the drum)
        b.prism(tx, tz, r + 0.02, TOP + 0.45 + 0.22 * k, 0.04, f4(hexrgb("#878d90")), n=20)
    c = f4(hexrgb("#a7adb0"))                                       # its pipes: along the roof, over the front edge, down
    for ox, oz in ((-0.4, -1.0), (0.5, -1.0)):
        p0 = (tx + ox, TOP + 0.5, tz - r + 0.05)
        p1 = (tx + ox, TOP + 0.5, Z0 + 0.05)
        p2 = (tx + ox, TOP + 0.5, Z0 - o - 0.1)
        p3 = (tx + ox, WALL_H + 0.25, Z0 - o - 0.1)
        for a, bb in ((p0, p1), (p1, p2), (p2, p3)):
            b.obox(a, bb, 0.1, 0.1, c)
    for x, z, sz in ((X1 - 2.2, Z1 - 1.6, 1.2), (X1 - 4.0, Z1 - 1.2, 0.8), (X0 + 2.0, Z1 - 1.4, 0.9)):
        _box(ch, x - sz / 2, x + sz / 2, TOP, TOP + 0.75, z - sz / 2, z + sz / 2, hexrgb("#e9e8e2"))   # (small boxes,
        _box(ch, x - 0.15, x + 0.15, TOP + 0.75, TOP + 1.05, z - 0.15, z + 0.15, hexrgb("#9aa0a4"))   #  an exhaust each)


def _spiral(ch):
    """The spiral stair at the east end of the back: a pole, its steps round it, a cage of hoops and bars, a bridge
    at the top over to the roof."""
    cx, cz, r = XB.SPIRAL
    b = ch.at(cx, cz, "solid")
    grey, dark = f4(STEEL), f4(hexrgb("#5d6266"))
    top = TOP + 0.05
    b.prism(cx, cz, 0.08, 0.0, top + 1.0, dark, n=8)
    n = 18
    for i in range(n):
        a = i * 2 * math.pi / 12
        y = 0.22 + (top - 0.22) * i / (n - 1)
        p0 = (cx + math.cos(a) * 0.08, y, cz + math.sin(a) * 0.08)
        p1 = (cx + math.cos(a) * (r - 0.08), y, cz + math.sin(a) * (r - 0.08))
        b.obox(p0, p1, 0.34, 0.04, grey)
    for k in range(6):                                              # the cage: hoops ...
        y = 1.1 + (top + 1.0 - 1.1) * k / 5
        m = 16
        for i in range(m):
            a, c = i * 2 * math.pi / m, (i + 1) * 2 * math.pi / m
            b.obox((cx + math.cos(a) * r, y, cz + math.sin(a) * r), (cx + math.cos(c) * r, y, cz + math.sin(c) * r), 0.04, 0.04, grey)
    for i in range(5):                                              # ... and upright bars
        a = 0.6 + i * 2 * math.pi / 5
        b.obox((cx + math.cos(a) * r, 0.9, cz + math.sin(a) * r), (cx + math.cos(a) * r, top + 1.0, cz + math.sin(a) * r), 0.045, 0.045, dark)
    b.obox((cx - 0.3, top, cz - 0.5), (cx - 0.3, top, Z1 - 0.2), 0.7, 0.06, grey)     # (the bridge to the roof)

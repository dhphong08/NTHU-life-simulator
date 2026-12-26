"""The hospital in 3D, after photos of the real one, MacKay Memorial (its plan: nthu/hospital.py).

Two storeys of red brick, arched windows at the street and square ones over them, a white band; above, a pale tower
with rows of windows, its name in red on the parapet at the front, a white cross on the roof.  The way in: a little
red brick hall - an arched glass door, two narrow windows, a gable with a steeple - under a tall white arch.  The
emergency entrance further east: a dark opening under a concrete canopy, EMERGENCY and a red cross over it.
"""

import math

from nthu import hospital as HO
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb
from .walls import lit, roof, tile, Wall, wbar, wbox

BRICK = tile(hexrgb("#a9523d"), "red")
PALE = tile(hexrgb("#e8e2d6"), "white")
WHITE = f4(hexrgb("#f4f3ef"))
GREY = f4(hexrgb("#5f5c5a"))
X0, X1, ZF, ZB, ZP, ZW = HO.X0, HO.X1, HO.ZF, HO.ZB, HO.ZP, HO.ZW
BASE, LV, TOP, P = HO.BASE, HO.LEVEL, HO.TOP, HO.PARAPET


def build_hospital(app):
    ch = app._chunks
    D = ZB - ZW
    front = Wall(ch, (X1, ZW), (0.0, -1.0), 61)                     # (seen from the street: from its east end)
    e0, e1 = X1 - HO.EMERGENCY[1], X1 - HO.EMERGENCY[0]
    h0, h1 = X1 - HO.HALL[1], X1 - HO.HALL[0]
    _wall(front, X1 - X0, [(e1 + 0.3, h0 - 0.2), (h1 + 0.2, X1 - X0)])
    _emergency(app, front, e0, e1)
    _wall(Wall(ch, (X1, ZB), (1.0, 0.0), 62), D, [(0.0, D)])       # the east end, the west end, the back
    _wall(Wall(ch, (X0, ZW), (-1.0, 0.0), 63), D, [(0.0, D)])
    _wall(Wall(ch, (X0, ZB), (0.0, 1.0), 64), X1 - X0, [(0.0, X1 - X0)])
    roof(ch, [(X0, ZW), (X1, ZW), (X1, ZB), (X0, ZB)], TOP, f4(hexrgb("#a6a39d")))
    t = 0.18                                                        # the parapet, the name on it, the cross
    for x0, x1, z0, z1 in ((X0, X1, ZW, ZW + t), (X0, X1, ZB - t, ZB), (X0, X0 + t, ZW, ZB), (X1 - t, X1, ZW, ZB)):
        wbox(ch, x0, x1, TOP, TOP + P, z0, z1, PALE, layer="tile")
    font = cjk_font()
    x, z = (X0 + X1) / 2, ZW - 0.03
    if font:
        app.world_text(HO.NAME, x, TOP + P / 2, z, 180, 30, "#c8202a", (zone_of(x, z),), font)
    cz = ZW + 0.5
    wbox(ch, x - 0.1, x + 0.1, TOP + P, TOP + P + 2.4, cz - 0.1, cz + 0.1, WHITE)
    wbox(ch, x - 0.65, x + 0.65, TOP + P + 1.45, TOP + P + 1.65, cz - 0.1, cz + 0.1, WHITE)
    wbox(ch, X0 + 2.0, X0 + 4.5, TOP, TOP + 1.2, ZB - 2.6, ZB - 0.6, f4(hexrgb("#b9b8b4")))
    _hall(ch)
    _arch(ch)


def _arched(w, s0, s1, y0, y1, on, col=None):
    """An arched window from s0 to s1, its sides up to y1, its round top over that."""
    r, m = (s1 - s0) / 2, (s0 + s1) / 2
    pts = [(s0, y0), (s1, y0)] + [(m + r * math.cos(math.pi * i / 8), y1 + r * math.sin(math.pi * i / 8)) for i in range(9)]
    w.poly([(s, y, 0.03) for s, y in pts], col or (0.58, 0.64, 0.68, 1.0), "win_on" if on else "win_off")


def _wall(w, L, spans):
    """A wall: brick up to BASE - arched windows at the street, square ones over them (in spans) - a white band, the pale
    tower with a row of windows on every storey."""
    w.quad(0.0, L, 0.0, BASE, 0.0, BRICK, "tile")
    w.quad(0.0, L, BASE, TOP, 0.0, PALE, "tile")
    w.box(0.0, L, BASE - 0.16, BASE, 0.0, 0.1, WHITE)
    for a, c in spans:
        n = int((c - a) / 1.4)
        if n < 1:
            continue
        b = (c - a) / n
        for i in range(n):
            s = a + b * (i + 0.5)
            _arched(w, s - 0.3, s + 0.3, 0.35, 1.3, lit(w.key, i, 1) < 45)
            w.window(s - 0.45, s + 0.45, 2.25, 3.2, i * 3 + 1, cols=2, transom=0.3)
    n = max(1, int(L / 1.45))
    b = L / n
    for k in range(HO.LEVELS):
        y = BASE + k * LV
        for i in range(n):
            s = b * (i + 0.5)
            w.window(s - 0.48, s + 0.48, y + 0.35, y + 1.2, k * 17 + i, cols=2, transom=0.25)


def _emergency(app, w, e0, e1):
    """The emergency entrance: the dark opening, its glass doors at the back, the canopy, EMERGENCY and a red cross."""
    w.quad(e0, e1, 0.0, 2.5, 0.012, f4(hexrgb("#2d2e31")))
    m = (e0 + e1) / 2
    w.quad(m - 0.6, m + 0.6, 0.0, 2.1, 0.018, (0.62, 0.64, 0.6, 1.0), "win_on")
    w.quad(m - 0.03, m + 0.03, 0.0, 2.1, 0.022, GREY)
    w.box(e0 - 0.25, e1 + 0.25, 2.5, 2.75, 0.0, 1.0, f4(hexrgb("#cfcdc8")))
    x, _y, z = w.p(m, 0.0, 0.04)
    app.world_text("EMERGENCY", x, 3.08, z, 180, 13, "#f4f4f4", (zone_of(x, z),))
    c = e1 + 0.25                                                   # (to the right of it, seen from the street)
    w.quad(c - 0.07, c + 0.07, 2.88, 3.28, 0.03, f4(hexrgb("#d42a2a")))
    w.quad(c - 0.2, c + 0.2, 3.01, 3.15, 0.03, f4(hexrgb("#d42a2a")))


def _hall(ch):
    """The little brick hall at the way in: its front with the arched door, its gable, roof and steeple."""
    x0, x1, eav, ridge, top = HO.HALL
    W_, m = x1 - x0, (x0 + x1) / 2
    w = Wall(ch, (x1, ZP), (0.0, -1.0), 65)
    w.quad(0.0, W_, 0.0, eav, 0.0, BRICK, "tile")
    w.poly([(0.0, eav, 0.0), (W_, eav, 0.0), (W_ / 2, ridge, 0.0)], BRICK, "tile")
    w.box(-0.1, W_ + 0.1, eav - 0.12, eav, 0.0, 0.1, WHITE, sides="ftblrk")
    _arched(w, W_ / 2 - 0.75, W_ / 2 + 0.75, 0.0, 2.25, True, (0.62, 0.64, 0.6, 1.0))
    for s in (W_ / 2 - 0.75, W_ / 2, W_ / 2 + 0.75):
        w.quad(s - 0.035, s + 0.035, 0.0, 2.25, 0.04, GREY)
    w.quad(W_ / 2 - 0.75, W_ / 2 + 0.75, 2.2, 2.27, 0.04, GREY)
    for s in (0.55, W_ - 0.55):
        _arched(w, s - 0.18, s + 0.18, 1.0, 2.7, lit(65, int(s)) < 50)
    _arched(w, W_ / 2 - 0.22, W_ / 2 + 0.22, eav + 0.2, eav + 0.75, False)       # (a little window in the gable)
    for s, sd in ((x1, 1.0), (x0, -1.0)):                           # its sides, back to the wall behind it
        side = Wall(ch, (s, ZW) if sd > 0 else (s, ZP), (sd, 0.0), 66)
        side.quad(0.0, ZW - ZP, 0.0, eav, 0.0, BRICK, "tile")
    k = math.hypot(W_ / 2, ridge - eav)
    for xa, sgn in ((x0 - 0.15, -1.0), (x1 + 0.15, 1.0)):            # the roof, a little over the walls
        ya = eav - 0.15 * (ridge - eav) / (W_ / 2)
        for up in (1.0, -1.0):                                      # (... and its underside)
            ch.at(m, ZP).face([(xa, ya, ZP - 0.2), (m, ridge, ZP - 0.2), (m, ridge, ZW), (xa, ya, ZW)], GREY,
                              (up * sgn * (ridge - eav) / k, up * (W_ / 2) / k, 0.0))
    b = 0.35                                                        # the steeple on the ridge at the front
    wbox(ch, m - b, m + b, ridge - 0.6, ridge + 0.8, ZP - 0.15, ZP + 0.55, BRICK, layer="tile")
    ch.at(m, ZP).cone(m, ZP + 0.2, b * 1.35, ridge + 0.8, top - ridge - 0.8, f4(hexrgb("#8f9399")), n=4)
    lx, lz = HO.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, 2.6, ZP - 0.15, 0.08, f4((255, 246, 220)))


def _arch(ch):
    """The tall white arch over the little hall: half an ellipse in pieces."""
    a0, a1, h, t = HO.ARCH
    cx, r, n = (a0 + a1) / 2, (a1 - a0) / 2, 24
    pts = [(cx - r * math.cos(math.pi * i / n), h * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        dx, dy = xb - xa, yb - ya
        ln = math.hypot(dx, dy)
        e = 0.04 / ln                                               # (each piece a little longer: no gaps between them)
        wbar(ch, (xa - dx * e, ya - dy * e, HO.ARCH_Z), (xb + dx * e, yb + dy * e, HO.ARCH_Z), t, hexrgb("#f2f2ee"))

"""The National Immigration Agency's Hsinchu City Service Center in 3D, after photos of the real one (its plan:
nthu/nia.py).

Grey-brown granite.  On the left: a steel shutter at the street with two round seals on it, a big curtained window
over it between two cream columns, the name cut in the stone in gold, three windows above.  On the right: the way in,
set back between two piers - glass doors, an arched window over them, a round stone between - under a curved canopy
in cream with a wooden ceiling; cream wall over it with narrow windows, up to a curved gable with a round window.
"""

import math

from nthu import nia as NI
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb
from .walls import roof, tile, Wall, wbar

GRANITE = tile(hexrgb("#a69b8d"), "square")
GRANITE_D = tile(hexrgb("#8f8579"), "square")
GRANITE_L = tile(hexrgb("#b9ae9f"), "square")
CREAM = f4(hexrgb("#e3d09f"))
CREAM_W = f4(hexrgb("#e6ddc9"))
STEEL = f4(hexrgb("#3b3e42"))
X0, X1, ZB, ZF = NI.X0, NI.X1, NI.ZB, NI.ZF
TOP, SPLIT, R = NI.TOP, NI.SPLIT, NI.RECESS


def build_nia(app):
    ch = app._chunks
    L, D = X1 - X0, ZF - ZB
    w = Wall(ch, (X0, ZF), (0.0, 1.0), 71)
    _left(app, ch, w)
    _way_in(ch, w, L)
    _canopy(ch, w)
    _over(ch, w, L)
    for wall, ln, key in ((Wall(ch, (X0, ZB), (-1.0, 0.0), 72), D, 72), (Wall(ch, (X1, ZF), (1.0, 0.0), 73), D, 73),
                          (Wall(ch, (X1, ZB), (0.0, -1.0), 74), L, 74)):
        wall.quad(0.0, ln, 0.0, TOP, 0.0, GRANITE, "tile")
        wall.box(-0.05, ln + 0.05, 0.0, 0.35, 0.0, 0.05, GRANITE_D, "tile", sides="ftlrk")
        for k in range(3):
            y = NI.BASE + 0.4 + k * NI.LEVEL
            for i in range(int(ln // 2.6)):
                s = ln * (i + 0.5) / int(ln // 2.6)
                wall.window(s - 0.55, s + 0.55, y, y + 1.0, k * 9 + i, cols=2, transom=0.3)
        wall.box(-0.05, ln + 0.05, TOP - 0.15, TOP + 0.12, 0.0, 0.1, GRANITE_D, "tile", sides="ftblrk")
    roof(ch, [(X0, ZB), (X1, ZB), (X1, ZF), (X0, ZF)], TOP, f4(hexrgb("#8d877f")))


def _left(app, ch, w):
    """The shutter, the columns, the big window, the name, three windows."""
    w.quad(0.0, SPLIT, 0.0, TOP, 0.0, GRANITE, "tile")
    w.box(-0.05, SPLIT, 0.0, 0.35, 0.0, 0.05, GRANITE_D, "tile", sides="ftlrk")
    a, c, h = 0.95, SPLIT - 0.95, 2.25
    w.quad(a, c, 0.0, h, -0.15, f4(hexrgb("#a3a7ab")))                                # the shutter
    for i in range(1, int(h / 0.12)):
        w.quad(a, c, i * 0.12 - 0.012, i * 0.12 + 0.012, -0.145, f4(hexrgb("#878b90")))
    for s, right in ((a, True), (c, False)):
        w.side(s, 0.0, h, -0.15, 0.0, GRANITE_D, right)
    w.box(a, c, h, h + 0.28, -0.15, 0.04, f4(hexrgb("#9a9ea2")), sides="fb")
    for s in (a + (c - a) * 0.33, a + (c - a) * 0.67):                                  # its two round seals
        w.disc(s, 1.25, 0.34, -0.13, f4(hexrgb("#f4f4f2")), n=20)
        w.ring(s, 1.25, 0.24, 0.31, -0.125, f4(hexrgb("#2d4f8e")), n=20)
        w.disc(s, 1.25, 0.12, -0.125, f4(hexrgb("#3f86c6")), n=12)
    y0, y1 = 2.85, 4.35                                                                  # the big window, curtains drawn
    w.box(a - 0.08, c + 0.08, y0 - 0.14, y0, 0.0, 0.2, CREAM)
    w.quad(a - 0.05, c + 0.05, y0, y1 + 0.05, 0.015, f4(hexrgb("#d9d4c6")))
    w.glass(a + 0.04, c - 0.04, y0 + 0.04, y1 - 0.04, 0.03, 0.95, True)
    for k in (1, 2):
        s = a + (c - a) * k / 3
        w.quad(s - 0.025, s + 0.025, y0, y1, 0.04, f4(hexrgb("#cfcac0")))
    for s in (0.45, SPLIT - 0.45):                                                       # the cream columns
        x, _y, z = w.p(s, 0.0, 0.1)
        m = ch.at(x, z, "solid")
        m.box(x, z, 0.62, 0.62, 0.3, CREAM)
        m.prism(x, z, 0.25, 0.3, 4.2, CREAM, n=14, top=False)
        m.box(x, z, 0.62, 0.62, 0.18, CREAM, y0=4.5)
    w.box(-0.04, SPLIT, 4.62, 4.7, 0.0, 0.06, GRANITE_D, "tile", sides="ftblrk")
    font = cjk_font()
    x, _y, z = w.p(2.75, 0.0, 0.03)
    zones = (zone_of(x, z),)
    ym = sum(NI.NAME_Y) / 2
    if font:
        app.world_text(NI.NAME, x, ym + 0.12, z, 0, 16, "#d8ae4e", zones, font)
        for i, t in enumerate(NI.NAME_SMALL):
            x2, _y, _z = w.p(0.72, 0.0, 0.03)
            app.world_text(t, x2, ym + 0.24 - i * 0.2, z, 0, 4.6, "#d8ae4e", zones, font)
    app.world_text(NI.NAME_EN, w.p(2.3, 0.0)[0], NI.NAME_Y[0] + 0.12, z, 0, 3.0, "#d8ae4e", zones)
    for i, s in enumerate((0.75, 2.0, 3.25)):                                            # the windows above
        w.box(s - 0.08, s + 0.68, 6.05, 6.15, 0.0, 0.12, GRANITE_D, "tile")
        w.window(s, s + 0.6, 6.15, 7.15, i, cols=1, transom=0.0, frame=hexrgb("#f2f2ee"))
    w.box(-0.05, SPLIT, TOP - 0.15, TOP + 0.12, 0.004, 0.1, GRANITE_D, "tile", sides="ftblrk")


def _arch_pts(s0, s1, y, n=12):
    r, m = (s1 - s0) / 2, (s0 + s1) / 2
    return [(m - r * math.cos(math.pi * i / n), y + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def _way_in(ch, w, L):
    """The piers, the doors set back, the arched window over them."""
    (p0, p1), (p2, p3) = NI.PIER
    for a, b in ((p0, p1), (p2, p3)):
        w.box(a, b, 0.0, NI.PIER_H, 0.0, NI.PIER_OUT, GRANITE, "tile", sides="ftlr")
        w.box(a - 0.04, b + 0.04, 0.0, 0.35, 0.0, NI.PIER_OUT + 0.04, GRANITE_D, "tile", sides="ftlr")
    w.quad(p3, L, 0.0, TOP, 0.0, GRANITE, "tile")
    top = NI.PIER_H + 0.7
    w.quad(p1, p2, 0.0, top, -R, GRANITE_L, "tile")                                     # the way in, set back
    for s, right in ((p1, True), (p2, False)):
        w.side(s, 0.0, top, -R, 0.0, GRANITE_L, right)
    w.flat(p1, p2, -R, 0.0, top, f4(hexrgb("#cdbf9f")), up=False)
    for s0, s1 in ((p0, p1), (p2, p3)):
        w.quad(s0, s1, NI.PIER_H, top, 0.0, GRANITE, "tile")
    g = w.sub(0.0, -R, 1)
    m = NI.DOOR_S
    g.quad(m - 0.75, m + 0.75, 0.0, 2.3, 0.01, STEEL)                                    # the doors
    for s0, s1 in ((m - 0.7, m - 0.03), (m + 0.03, m + 0.7)):
        g.glass(s0, s1, 0.05, 2.25, 0.02, 0.62, True)
    for s0, s1 in ((p1 + 0.05, m - 0.8), (m + 0.8, p2 - 0.05)):                         # beside them: steel lattice
        g.quad(s0, s1, 0.0, 2.3, 0.01, f4(hexrgb("#55595e")))
        for k in range(1, 6):
            g.quad(s0, s1, k * 0.38 - 0.015, k * 0.38 + 0.015, 0.02, f4(hexrgb("#8a8f95")))
    g.quad(p1, p2, 2.3, 2.38, 0.02, f4(hexrgb("#a89d8e")))
    g.disc(m, 2.62, 0.2, 0.02, f4(hexrgb("#cbbf9f")), n=16)                                # the round stone
    g.ring(m, 2.62, 0.2, 0.25, 0.022, f4(hexrgb("#a89d8e")), n=16)
    a, b, ys = m - 0.82, m + 0.82, 3.02                                                  # the arched window
    pts = [(a, 2.86), (b, 2.86)] + _arch_pts(a, b, ys)[::-1]                          # (base under the spring: convex)
    g.poly([(s, y, 0.015) for s, y in pts], f4(hexrgb("#e4dbc6")))
    inner = [(a + 0.1, 2.95), (b - 0.1, 2.95)] + _arch_pts(a + 0.1, b - 0.1, ys)[::-1]
    g.poly([(s, y, 0.025) for s, y in inner], (0.36, 0.41, 0.46, 1.0), "win_on")
    for k in (-0.36, 0.0, 0.36):                                                         # (its panes)
        g.quad(m + k - 0.025, m + k + 0.025, 2.95, ys + math.sqrt(max(0.0, 0.72 ** 2 - k * k)), 0.06, f4(hexrgb("#e4dbc6")))
    g.quad(a + 0.1, b - 0.1, ys - 0.025, ys + 0.025, 0.06, f4(hexrgb("#e4dbc6")))


def _vault(s0, s1, y, rise, n=16):
    r, m = (s1 - s0) / 2, (s0 + s1) / 2
    return [(m - r * math.cos(math.pi * i / n), y + rise * math.sin(math.pi * i / n), -math.cos(math.pi * i / n) / r,
             math.sin(math.pi * i / n) / rise) for i in range(n + 1)]


def _canopy(ch, w):
    """The curved canopy over the way in: cream outside, wood under it, a thick cream edge at the front."""
    s0, s1, y, rise, out = NI.CANOPY
    t, e = 0.14, 0.3
    ux, uz = w.u
    lo, hi = _vault(s0, s1, y, rise), _vault(s0 - t, s1 + t, y, rise + t)
    for (sa, ya, na, ma), (sb, yb, nb, mb) in zip(hi, hi[1:]):                           # (its top)
        ns, ny = (na + nb) / 2, (ma + mb) / 2
        k = math.hypot(ns, ny) or 1.0
        w.poly([(sa, ya, 0.0), (sb, yb, 0.0), (sb, yb, out), (sa, ya, out)][::-1], CREAM, nrm=(ux * ns / k, ny / k, uz * ns / k))
    for (sa, ya, na, ma), (sb, yb, nb, mb) in zip(lo, lo[1:]):                           # (wood under it)
        ns, ny = (na + nb) / 2, (ma + mb) / 2
        k = math.hypot(ns, ny) or 1.0
        w.poly([(sa, ya, 0.0), (sb, yb, 0.0), (sb, yb, out), (sa, ya, out)], f4(hexrgb("#8b6a49")),
               nrm=(-ux * ns / k, -ny / k, -uz * ns / k))
    for a, b in ((s0 - t, s0), (s1, s1 + t)):                                            # (its feet, from below)
        w.flat(a, b, 0.0, out, y, CREAM, up=False)
    edge = _vault(s0 - t, s1 + t, y, rise + t + e)
    for (sa, ya, *_), (sb, yb, *_), (sc, yc, *_), (sd, yd, *_) in zip(lo, lo[1:], edge[1:], edge):   # its edge
        w.poly([(sa, ya, out), (sb, yb, out), (sc, yc, out), (sd, yd, out)], CREAM)
    for (sa, ya, na, ma), (sb, yb, nb, mb) in zip(edge, edge[1:]):
        ns, ny = (na + nb) / 2, (ma + mb) / 2
        k = math.hypot(ns, ny) or 1.0
        w.poly([(sa, ya, out - 0.32), (sb, yb, out - 0.32), (sb, yb, out), (sa, ya, out)][::-1], CREAM,
               nrm=(ux * ns / k, ny / k, uz * ns / k))
    for (sa, ya, *_), (sb, yb, *_), (sc, yc, *_), (sd, yd, *_) in zip(hi, hi[1:], edge[1:], edge):   # (its back, over the top)
        w.poly([(s, h, out - 0.32) for s, h in ((sd, yd), (sc, yc), (sb, yb), (sa, ya))], CREAM, nrm=(-w.n[0], 0.0, -w.n[1]))
    gold = _vault(s0 - t, s1 + t, y, rise + t + e * 0.45)
    for (sa, ya, *_), (sb, yb, *_) in zip(gold, gold[1:]):
        wbar(ch, w.p(sa, ya, out + 0.01), w.p(sb, yb, out + 0.01), 0.04, hexrgb("#c9a75c"))
    lx, lz = NI.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, y + rise - 0.12, lz, 0.08, f4((255, 246, 220)))


def _over(ch, w, L):
    """The cream wall over the canopy, its narrow windows, the curved gable with its round window."""
    a, b = SPLIT, NI.PIER[1][1]
    top = NI.PIER_H + 0.7
    w.quad(a, b, top, TOP, 0.0, CREAM_W)
    for i in range(4):
        s = a + 0.5 + i * 0.66
        w.window(s, s + 0.42, 5.35, 6.75, 20 + i, cols=1, transom=0.25)
    w.box(a, b, 7.2, 7.32, 0.0, 0.1, CREAM)
    m, r = (a + b) / 2, (b - a) / 2
    n = 14
    pts = [(m - r * math.cos(math.pi * i / n), TOP + NI.GABLE * math.sin(math.pi * i / n)) for i in range(n + 1)]
    w.poly([(s, y, 0.0) for s, y in pts[::-1]], CREAM_W)
    for (sa, ya), (sb, yb) in zip(pts, pts[1:]):
        w.bar(sa, ya, sb, yb, 0.0, 0.14, 0.14, CREAM)
    w.ring(m, TOP - 0.25, 0.24, 0.36, 0.02, CREAM, n=20)
    w.disc(m, TOP - 0.25, 0.24, 0.015, (0.42, 0.45, 0.47, 1.0), n=20, layer="win_off")
    k = Wall(ch, (w.p(b, 0.0)[0], ZF), (0.0, -1.0), 75)                                   # (the gable's back)
    k.poly([(b - s, y, 0.005) for s, y in pts], CREAM_W)

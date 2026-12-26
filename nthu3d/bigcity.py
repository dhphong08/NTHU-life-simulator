"""Big City in 3D, after photos of the real one (its plan: nthu/bigcity.py).

The mall: shop windows along the street under a deep blue band; above it silver louvres in front of the glass, a white
line at every floor, the name in big red letters following the curve; a thick white edge round the roof; plain panels
at the back.  The tower block at its east end: white, a red banner with the name down its front, a blue band round
its top, its own glass doors.  A light canopy on steel arms over the mall's doors.
"""

import math

from nthu import bigcity as BC
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb
from .walls import along, band, glazing, roof, shelf, tile, Wall, wbar, wbox

WHITE, WHITE_F = tile(hexrgb("#f1f1ee"), "white"), f4(hexrgb("#f6f6f3"))
PANEL = tile(hexrgb("#d6d9dc"), "white")
PLINTH = tile(hexrgb("#5b5e63"), "white")
BLUE = tile(hexrgb("#1f3f9e"), "white")
LOUVRE = f4(hexrgb("#e9edf0"))
RED = f4(hexrgb("#d3262f"))
X0, X1, Z0, Z1, TX0, ZC = BC.X0, BC.X1, BC.Z0, BC.Z1, BC.TX0, BC.ZC
H, TH = BC.H, BC.TOWER_H
ADV = {"B": 0.62, "i": 0.3, "g": 0.58, " ": 0.32, "C": 0.64, "t": 0.38, "y": 0.56}   # (letter widths / their height)


def build_bigcity(app):
    ch = app._chunks
    fr = BC.front(48)
    wrap = [(X0, Z0), (X0, ZC)] + fr[1:]                            # the west end and the front, west to east
    fine = along(wrap, 0.5)
    fine[-1] = wrap[-1]
    band(ch, fine, 0.0, 0.3, PLINTH)
    glazing(ch, along(wrap, 1.6), 0.3, BC.SHOP, rows=((0.0, 0.8), (0.8, 1.0)), tint=(0.95, 0.9, 0.8), key=71,
            share=75, frame=hexrgb("#7c8086"))
    band(ch, fine, BC.SHOP, BC.BAND, BLUE)
    deep = _offset(fine, -0.15)                                     # (ledges in behind the glass: it is flat, they curve)
    for y, col, up in ((0.3, PLINTH, True), (BC.SHOP, BLUE, False), (BC.BAND, BLUE, True)):
        shelf(ch, fine, deep, y, col, up, "tile")
    _louvres(ch, wrap, fine)
    off = _offset(fine, 0.25)                                       # the white edge round the roof
    band(ch, off, BC.CAP, H, WHITE)
    shelf(ch, deep, off, BC.CAP, WHITE_F, up=False)
    shelf(ch, fine, off, H, WHITE_F, up=True)
    roof(ch, [(TX0, Z0)] + wrap, H, f4(hexrgb("#a3a5a6")))
    _back(ch)
    _tower(app, ch)
    _doors(ch, fr)
    _name(app, fr)


def _offset(pts, d):
    """The polyline moved d outwards (to the left of its direction)."""
    out = []
    for i, (x, z) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz) or 1.0
        out.append((x - dz / ln * d, z + dx / ln * d))
    return out


def _louvres(ch, wrap, fine):
    """The glass between the blue band and the white edge, a floor at a time; silver louvres in front of it."""
    y0, y1 = BC.BAND, BC.CAP
    glazing(ch, along(wrap, 1.2), y0, y1, rows=((0.0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1.0)), tint=(0.7, 0.8, 0.88),
            key=72, share=30, frame=hexrgb("#c9d0d6"))
    pts = along(wrap, 0.32)
    for (x, z), (bx, bz) in zip(pts, pts[1:]):
        dx, dz = bx - x, bz - z
        ln = math.hypot(dx, dz) or 1.0
        w = Wall(ch, (x, z), (-dz / ln, dx / ln))
        w.box(-0.035, 0.035, y0, y1, 0.1, 0.12, LOUVRE, sides="flrk")
    for k in range(1, 3):
        y = y0 + (y1 - y0) * k / 3
        band(ch, _offset(fine, 0.13), y - 0.04, y + 0.04, WHITE_F, layer="solid")


def _back(ch):
    """The back of the mall: plain panels, two shutters for the lorries, the white edge."""
    L = TX0 - X0
    w = Wall(ch, (TX0, Z0), (0.0, -1.0), 73)
    w.quad(0.0, L, 0.0, BC.CAP, 0.0, PANEL, "tile")
    for k in range(1, 4):
        w.quad(0.0, L, k * 2.2 - 0.03, k * 2.2 + 0.03, 0.01, f4(hexrgb("#b9bdc1")))
    for s in (1.5, 4.6):
        w.quad(s, s + 2.4, 0.0, 2.6, 0.02, f4(hexrgb("#8b8f94")))
        for i in range(1, 13):
            w.quad(s, s + 2.4, i * 0.2 - 0.01, i * 0.2 + 0.01, 0.03, f4(hexrgb("#74787d")))
    w.box(0.0, L + 0.25, BC.CAP, H, 0.0, 0.25, WHITE_F)


def _tower(app, ch):
    """The white tower block at the east end: glass doors, the red banner, small windows, the blue band at its top."""
    W_, D = X1 - TX0, Z1 - Z0
    fr = Wall(ch, (TX0, Z1), (0.0, 1.0), 74)
    fr.quad(0.0, W_, 0.0, TH, 0.0, WHITE, "tile")
    fr.side(0.0, BC.CAP, H, 0.0, 0.25, WHITE, True)                  # (the end of the mall's white edge)
    fr.quad(0.35, W_ - 0.35, 0.0, 2.7, 0.015, (0.55, 0.6, 0.6, 1.0), "win_on")
    for s in (0.35, W_ / 2, W_ - 0.35):
        fr.quad(s - 0.04, s + 0.04, 0.0, 2.7, 0.025, f4(hexrgb("#7c8086")))
    fr.box(0.2, W_ - 0.2, 2.7, 2.85, 0.0, 0.9, WHITE_F)
    fr.box(0.95, 1.85, 3.4, 10.2, 0.0, 0.12, RED)                   # the banner
    fr.quad(0.0, W_, TH - 1.25, TH - 0.35, 0.02, BLUE, "tile")
    font = cjk_font()
    x, z = TX0 + 1.4, Z1 + 0.14
    if font:
        for i, c in enumerate("巨城購物中心"):
            app.world_text(c, x, 9.5 - 0.95 * i, z, 0, 30, "#ffffff", (zone_of(x, z),), font)
    east = Wall(ch, (X1, Z1), (1.0, 0.0), 75)
    east.quad(0.0, D, 0.0, TH, 0.0, WHITE, "tile")
    east.quad(0.0, D, TH - 1.25, TH - 0.35, 0.02, BLUE, "tile")
    for k in range(1, 7):
        y = 1.0 + k * 1.5
        for s in (1.2, 3.4, 5.6):
            east.window(s, s + 1.2, y, y + 0.8, k * 5 + int(s), cols=2)
    back = Wall(ch, (X1, Z0), (0.0, -1.0), 76)
    back.quad(0.0, W_, 0.0, TH, 0.0, WHITE, "tile")
    west = Wall(ch, (TX0, Z0), (-1.0, 0.0), 77)                     # (over the mall's roof)
    west.quad(0.0, D, H, TH, 0.0, WHITE, "tile")
    west.quad(0.0, D, TH - 1.25, TH - 0.35, 0.02, BLUE, "tile")
    roof(ch, [(TX0, Z0), (X1, Z0), (X1, Z1), (TX0, Z1)], TH, f4(hexrgb("#a3a5a6")))
    wbox(ch, TX0 + 0.6, X1 - 0.6, TH, TH + 0.9, Z0 + 1.5, Z0 + 3.5, f4(hexrgb("#b4b6b8")))


def _z_at(fr, x):
    """Where the front is at x."""
    for (ax, az), (bx, bz) in zip(fr, fr[1:]):
        if ax <= x <= bx:
            return az + (bz - az) * (x - ax) / ((bx - ax) or 1.0)
    return fr[-1][1]


def _doors(ch, fr):
    """The mall's glass doors in the shop windows, the canopy on its steel arms over them, a light under it."""
    c0, c1, out, cy = BC.CANOPY
    zf = max(_z_at(fr, c0), _z_at(fr, c1))
    w = Wall(ch, (c0 + 0.5, zf + 0.04), (0.0, 1.0), 78)
    L = c1 - c0 - 1.0
    w.quad(0.0, L, 0.3, 2.5, 0.0, (0.62, 0.64, 0.6, 1.0), "win_on")
    for s in (0.0, L / 4, L / 2, 3 * L / 4, L):
        w.quad(s - 0.04, s + 0.04, 0.3, 2.5, 0.01, f4(hexrgb("#5d6166")))
    w.quad(0.0, L, 2.46, 2.56, 0.01, f4(hexrgb("#5d6166")))
    z1 = Z1 + out
    wbox(ch, c0, c1, cy, cy + 0.1, zf + 0.01, z1 - 0.05, (0.82, 0.87, 0.9, 1.0))
    for x in (c0, c1):
        wbox(ch, x - 0.05, x + 0.05, cy - 0.06, cy + 0.16, zf, z1, WHITE_F)
        wbar(ch, (x, BC.BAND - 0.2, zf), (x, cy + 0.1, z1 - 0.1), 0.06, hexrgb("#e8e8e6"))
    wbox(ch, c0, c1, cy - 0.06, cy + 0.16, z1 - 0.1, z1, WHITE_F)
    lx, lz = BC.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, cy - 0.1, lz, 0.09, f4((255, 246, 220)))


def _name(app, fr):
    """The name in red along the curve, centred 4.6 m from the tower."""
    h = 1.8
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(fr, fr[1:])]
    total = sum(seg)
    width = sum(ADV.get(c, 0.55) for c in BC.LETTERS) * h
    s = total - 4.6 - width / 2
    for c in BC.LETTERS:
        adv = ADV.get(c, 0.55) * h
        m, i, done = s + adv / 2, 0, 0.0
        while i < len(seg) - 1 and done + seg[i] < m:
            done += seg[i]
            i += 1
        (ax, az), (bx, bz) = fr[i], fr[i + 1]
        t = (m - done) / (seg[i] or 1.0)
        nx, nz = -(bz - az) / (seg[i] or 1.0), (bx - ax) / (seg[i] or 1.0)
        x, z = ax + (bx - ax) * t + nx * 0.2, az + (bz - az) * t + nz * 0.2
        if c != " ":
            app.world_text(c, x, (BC.BAND + BC.CAP) / 2, z, -math.degrees(math.atan2(nx, nz)), 72, "#d3262f",
                           (zone_of(x, z),))
        s += adv

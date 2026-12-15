"""Chunghwa Telecom in 3D, after a photo of the real one (its plan: nthu/chunghwa.py).

Grey stone panels; the shop front set back under the white band - glass with its doors in the middle, the floor up
three steps with steel handrails, a ticket machine beside the doors; on the band, stripes in the rainbow's colours and
the name in blue; two storeys of windows above.
"""

from nthu import chunghwa as CH
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb
from .walls import roof, tile, Wall, wbar

STONE = tile(hexrgb("#a19d97"), "square")
STONE_D = tile(hexrgb("#8a8681"), "square")
WHITE = f4(hexrgb("#f7f7f5"))
STEEL = hexrgb("#c9ccd0")
STRIPES = ("#1d5fb4", "#29a8e0", "#5ab446", "#f6d330", "#f3a21b")         # (from the bottom up)
X0, X1, Z0, Z1 = CH.X0, CH.X1, CH.Z0, CH.Z1
SHOP, BAND, TOP, R = CH.SHOP, CH.BAND, CH.TOP, CH.RECESS


def build_chunghwa(app):
    ch = app._chunks
    L, D = X1 - X0, Z1 - Z0
    w = Wall(ch, (X0, Z1), (0.0, 1.0), 51)
    a, c = 0.35, L - 0.35                                           # (the shop front, between two piers)
    for s0, s1 in ((0.0, a), (c, L)):
        w.quad(s0, s1, 0.0, SHOP, 0.0, STONE_D, "tile")
    w.quad(0.0, L, SHOP + BAND, TOP, 0.0, STONE, "tile")
    for s, right in ((a, True), (c, False)):
        w.side(s, 0.0, SHOP, -R, 0.0, STONE_D, right)
    w.flat(a, c, -R, 0.0, SHOP, f4(hexrgb("#e9e9e6")), up=False)
    _shop(app, ch, w, a, c)
    _band(app, w, L)
    for k in range(CH.LEVELS):                                      # the storeys above
        y = SHOP + BAND + k * CH.LEVEL
        for s0, s1 in ((0.5, 2.7), (3.3, 5.5)):
            w.window(s0, s1, y + 0.3, y + 1.25, k * 7 + int(s0), cols=3, transom=0.3)
    for wall, ln in ((Wall(ch, (X1, Z1), (1.0, 0.0), 52), D), (Wall(ch, (X0, Z0), (-1.0, 0.0), 53), D),
                     (Wall(ch, (X1, Z0), (0.0, -1.0), 54), L)):
        wall.quad(0.0, ln, 0.0, TOP, 0.0, STONE, "tile")
        for k in range(CH.LEVELS):
            y = SHOP + BAND + k * CH.LEVEL
            wall.window(ln / 2 - 0.6, ln / 2 + 0.6, y + 0.3, y + 1.25, 40 + k, cols=2)
    roof(ch, [(X0, Z0), (X1, Z0), (X1, Z1), (X0, Z1)], TOP, f4(hexrgb("#9d9b97")))
    w.box(-0.05, L + 0.05, TOP - 0.18, TOP, 0.0, 0.12, f4(hexrgb("#bdbab5")))


def _shop(app, ch, w, a, c):
    """The steps, the glass front and its doors, the handrails, the ticket machine, a light."""
    h, d = CH.FLOOR / CH.STEPS, R / (CH.STEPS + 1)
    for j in range(CH.STEPS):
        w.box(a, c, j * h, (j + 1) * h, -R, -j * d, f4(hexrgb("#b4b1ab")), sides="ftlr", tcol=f4(hexrgb("#cfccc6")))
    fl = CH.FLOOR
    g = w.sub(0.0, -R, 1)
    g.quad(a, c, fl, SHOP, 0.005, (0.72, 0.8, 0.86, 1.0), "win_on")
    n = 6
    for i in range(n + 1):
        s = a + (c - a) * i / n
        g.quad(s - 0.03, s + 0.03, fl, SHOP, 0.012, f4(hexrgb("#8d9196")))
    for y in (fl + 0.05, fl + 2.15, SHOP - 0.04):
        g.quad(a, c, y - 0.03, y + 0.03, 0.012, f4(hexrgb("#8d9196")))
    m = (a + c) / 2                                                 # the doors, a ticket machine beside them
    g.quad(m - 0.7, m + 0.7, fl, fl + 2.1, 0.009, (0.82, 0.86, 0.88, 1.0), "win_on")
    g.quad(m - 0.02, m + 0.02, fl, fl + 2.1, 0.016, f4(hexrgb("#8d9196")))
    g.box(c - 0.75, c - 0.2, fl, fl + 1.55, 0.02, 0.38, f4(hexrgb("#f2f4f6")))
    g.quad(c - 0.68, c - 0.27, fl + 0.85, fl + 1.3, 0.385, f4(hexrgb("#2a3c5c")))
    g.box(c - 0.75, c - 0.2, fl + 1.55, fl + 1.68, 0.02, 0.38, f4(hexrgb("#1d5fb4")))
    for s in (a + 0.45, m + 0.85, c - 0.95):                        # the handrails, down the steps
        x, _y, z0 = w.p(s, 0.0, -R + 0.1)
        z1 = Z1 - 0.05
        for z, y in ((z0, fl), (z1, 0.0)):
            wbar(ch, (x, y, z), (x, y + 0.92, z), 0.045, STEEL)
        wbar(ch, (x, fl + 0.92, z0), (x, 0.92, z1), 0.05, STEEL)
    lx, lz = CH.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, SHOP - 0.08, lz, 0.08, f4((255, 246, 220)))


def _band(app, w, L):
    """The white band over the shop: the stripes, the mark, the name."""
    y0, y1 = SHOP, SHOP + BAND
    w.box(-0.02, L + 0.02, y0, y1, 0.0, 0.08, WHITE)
    w.quad(-0.02, L + 0.02, y0, y0 + 0.07, 0.085, f4(hexrgb("#1d4f9c")))
    for i, col in enumerate(STRIPES):
        y = y0 + 0.2 + i * 0.13
        w.quad(0.3, 3.45 + i * 0.08, y, y + 0.075, 0.085, f4(hexrgb(col)))
    w.disc(3.95, y0 + BAND * 0.52, 0.27, 0.088, f4(hexrgb("#1d5fb4")), n=20)
    w.disc(4.0, y0 + BAND * 0.52, 0.15, 0.09, WHITE, n=16)
    font = cjk_font()
    x, _y, z = w.p(5.0, 0.0, 0.1)
    zones = (zone_of(x, z),)
    if font:
        app.world_text(CH.NAME, x, y0 + BAND * 0.62, z, 0, 15, "#1d4f9c", zones, font)
    app.world_text(CH.NAME_EN, x, y0 + 0.2, z, 0, 5, "#1d4f9c", zones)

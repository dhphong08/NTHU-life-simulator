"""Nanda Campus in 3D, after photos of the real one (its plan: nthu/nanda.py).

The gate: two tall pillars of grey stone on a darker foot, a cornice and a block on top; between them a lintel - a dark
beam under a stone plaque with the name in gold - and on either side a lower part: a post at its outer end, an opening
closed by a black iron gate, a slab over it.  Behind the gate the pale grey building: glass on the ground floor, four
storeys of windows set deep in thick frames, a grid of deep cells in the middle of the top two.
"""

from nthu import nanda as NA
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb
from .walls import roof, Wall, wbar, wbox

STONE = f4(hexrgb("#99958d"))                      # the pillars: courses of stone
STONE_L = f4(hexrgb("#aaa69d"))                    # the lower parts
JOINT = f4(hexrgb("#7b7871"))
COURSE = 0.55
FOOT = f4(hexrgb("#6f6c67"))
CONC = f4(hexrgb("#cac9c3"))                       # the building behind
CONC_D = f4(hexrgb("#b3b2ac"))
IRON = hexrgb("#232527")
X0, X1, ZB, ZF = NA.X0, NA.X1, NA.ZB, NA.ZF
G, LV, TOP = NA.GROUND, NA.LEVEL, NA.TOP


def build_nanda(app):
    ch = app._chunks
    _building(ch)
    for r in NA.PILLARS:
        _pillar(ch, r)
    for i, r in enumerate(NA.SIDES):
        _side(ch, r, i == 0)
    _lintel(app, ch)


# ------------------------------------------------------------------------------------------------ the building behind
def _deep(w, s0, s1, y0, y1, seed, t=0.13, d=0.24):
    """A window set deep in a thick frame."""
    w.window(s0, s1, y0, y1, seed, cols=2, transom=0.28)
    w.box(s0 - t, s0, y0 - t, y1 + t, 0.0, d, CONC, sides="flr")
    w.box(s1, s1 + t, y0 - t, y1 + t, 0.0, d, CONC, sides="flr")
    w.box(s0, s1, y1, y1 + t, 0.0, d, CONC, sides="fbt")
    w.box(s0, s1, y0 - t, y0, 0.0, d, CONC, sides="ftb")


def _building(ch):
    L, D = X1 - X0, ZF - ZB
    w = Wall(ch, (X0, ZF), (0.0, 1.0), 61)
    a, c = NA.PILLARS[0][2] - X0, NA.PILLARS[1][0] - X0                 # (what you see of it between the pillars)
    w.quad(0.0, L, 0.0, G, 0.0, CONC_D)
    w.quad(0.0, L, G, TOP, 0.0, CONC)
    g = w.sub(0.0, 0.0, 1)
    g.quad(a, c, 0.15, G - 0.25, 0.01, (0.42, 0.47, 0.5, 1.0), "win_on")             # the glass of the ground floor
    m = (a + c) / 2
    g.quad(m - 0.75, m + 0.75, 0.15, 2.0, 0.015, (0.6, 0.66, 0.7, 1.0), "win_on")       # its doors
    for i in range(7):
        s = a + (c - a) * i / 6
        g.quad(s - 0.03, s + 0.03, 0.15, G - 0.25, 0.02, f4(hexrgb("#3c3f42")))
    g.quad(a, c, 2.0, 2.06, 0.02, f4(hexrgb("#3c3f42")))
    w.box(a - 0.1, c + 0.1, 0.0, 0.15, 0.0, 0.5, CONC_D, sides="ftlr")             # a step
    bays = ((0.55, 1.6), (2.25, 3.35), (3.95, 5.05), (5.65, 6.75), (7.4, 8.45))
    for k in range(NA.LEVELS):
        y = G + k * LV
        for j, (s0, s1) in enumerate(bays):
            if j == 2 and k >= 2:
                continue
            _deep(w, s0, s1, y + 0.35, y + 1.25, k * 7 + j)
    _cells(w, bays[2][0] - 0.15, bays[2][1] + 0.15, G + 2 * LV + 0.2, TOP - 0.2)
    for wall, ln, key in ((Wall(ch, (X0, ZB), (-1.0, 0.0), 62), D, 62), (Wall(ch, (X1, ZF), (1.0, 0.0), 63), D, 63)):
        wall.quad(0.0, ln, 0.0, G, 0.0, CONC_D)
        wall.quad(0.0, ln, G, TOP, 0.0, CONC)
        for k in range(NA.LEVELS):
            y = G + k * LV
            for s0 in (0.8, 3.4):
                wall.window(s0, s0 + 1.5, y + 0.35, y + 1.25, k * 3 + int(s0), cols=2)
    b = Wall(ch, (X1, ZB), (0.0, -1.0), 64)
    b.quad(0.0, L, 0.0, TOP, 0.0, CONC)
    for k in range(NA.LEVELS):
        y = G + k * LV
        for s0 in (0.6, 2.8, 5.0, 7.2):
            b.window(s0, s0 + 1.3, y + 0.35, y + 1.25, k * 5 + int(s0), cols=2)
    roof(ch, [(X0, ZB), (X1, ZB), (X1, ZF), (X0, ZF)], TOP, f4(hexrgb("#a3a29d")))
    for wall, ln in ((w, L), (b, L), (Wall(ch, (X0, ZB), (-1.0, 0.0)), D), (Wall(ch, (X1, ZF), (1.0, 0.0)), D)):
        wall.box(-0.05, ln + 0.05, TOP - 0.2, TOP + 0.3, -0.12, 0.08, CONC, sides="ftk")


def _cells(w, s0, s1, y0, y1):
    """The grid of deep cells in the middle of the top storeys: dark glass behind, thin walls standing out."""
    w.quad(s0, s1, y0, y1, 0.02, (0.34, 0.38, 0.41, 1.0), "win_off")
    cols, rows, d, t = 3, 4, 0.42, 0.09
    for i in range(cols + 1):
        s = s0 + (s1 - s0) * i / cols
        w.box(s - t / 2, s + t / 2, y0, y1, 0.0, d, CONC, sides="flr")
    for j in range(rows + 1):
        y = y0 + (y1 - y0) * j / rows
        w.box(s0 - t / 2, s1 + t / 2, y - t / 2, y + t / 2, 0.0, d, CONC, sides="ftb")


# ------------------------------------------------------------------------------------------------ the gate
def _pillar(ch, r):
    x0, z0, x1, z1 = r
    cx, cz, w, d, h = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, NA.PILLAR_H
    ch.at(cx, cz, "solid").box(cx, cz, w + 0.14, d + 0.14, 0.45, FOOT)
    ch.at(cx, cz, "solid").box(cx, cz, w, d, h - 0.45, STONE, y0=0.45, top=False)
    y = 0.45 + COURSE
    while y < h - 0.2:                                               # (its courses)
        ch.at(cx, cz, "solid").box(cx, cz, w + 0.012, d + 0.012, 0.035, JOINT, y0=y, top=False)
        y += COURSE
    ch.at(cx, cz, "solid").box(cx, cz, w + 0.22, d + 0.22, 0.22, f4(hexrgb("#a6a29a")), y0=h)
    ch.at(cx, cz, "solid").box(cx, cz, w - 0.1, d - 0.1, 0.5, STONE, y0=h + 0.22, top=False)
    ch.at(cx, cz, "solid").box(cx, cz, w + 0.06, d + 0.06, 0.12, f4(hexrgb("#8b8780")), y0=h + 0.72)
    for g in (-1, 1):                                                # (an upright groove down its front)
        wbox(ch, cx + g * 0.36 - 0.025, cx + g * 0.36 + 0.025, 0.6, h - 0.3, z1, z1 + 0.012, f4(hexrgb("#7d7a73")))


def _lintel(app, ch):
    (_a, _b, xa, _c), (xb, _d, _e, z1) = NA.PILLARS
    y0, y1 = NA.LINTEL
    zf = z1 - 0.25
    wbox(ch, xa, xb, y0, y1, zf - 1.0, zf, f4(hexrgb("#9c988f")))
    w = Wall(ch, (xa, zf), (0.0, 1.0), 65)
    L = xb - xa
    w.quad(0.0, L, y0, y0 + 0.55, 0.01, f4(hexrgb("#55534f")))                       # the dark beam
    w.quad(0.0, L, y0 + 0.55, y0 + 0.62, 0.012, f4(hexrgb("#c9c3b6")))
    w.quad(0.0, L, y0 + 0.62, y1 - 0.06, 0.01, f4(hexrgb("#a69a83")))               # the plaque
    w.box(-0.02, L + 0.02, y1 - 0.06, y1, 0.0, 0.08, f4(hexrgb("#c9c3b6")), sides="ftb")
    font = cjk_font()
    zones = (zone_of(xa, zf),)
    ym = (y0 + 0.62 + y1 - 0.06) / 2
    if font:
        n = len(NA.NAME)
        for i, c in enumerate(NA.NAME):                              # (one by one, spaced like on the real one)
            x, _y, z = w.p(L * (i + 0.5) / n, 0.0, 0.03)
            app.world_text(c, x, ym, z, 0, 20, "#e8bb4e", zones, font)
    lx, lz = NA.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, y0 - 0.06, lz, 0.09, f4((255, 246, 220)))
    px, pz = (NA.PILLARS[1][0] + NA.PILLARS[1][2]) / 2, NA.PILLARS[1][3]           # a white board on the east pillar
    wbox(ch, px - 0.32, px + 0.32, 1.25, 2.05, pz, pz + 0.03, f4(hexrgb("#f2f1ec")))
    if font:
        app.world_text("國立清華大學", px, 1.85, pz + 0.04, 0, 4.4, "#2b2b2b", zones, font)
        app.world_text(NA.NAME_SMALL, px, 1.52, pz + 0.04, 0, 6.5, "#2b2b2b", zones, font)


def _courses(w, s0, s1, y0, y1):
    """The joints between the courses of stone on a wall."""
    y = y0 + COURSE
    while y < y1 - 0.15:
        w.quad(s0, s1, y - 0.016, y + 0.016, 0.004, JOINT)
        y += COURSE


def _side(ch, r, west):
    """A lower part of the gate: its post, the opening with the iron gate, the slab over it."""
    x0, z0, x1, z1 = r
    L, D, H = x1 - x0, z1 - z0, NA.SIDE_H
    w = Wall(ch, (x0, z1), (0.0, 1.0), 66 + int(west))
    post = (0.0, 0.75) if west else (L - 0.75, L)
    op = (0.75, L) if west else (0.0, L - 0.75)                       # (the opening runs up to the big pillar)
    oh, rc = 3.0, 0.5
    w.quad(*post, 0.0, H, 0.0, STONE_L)
    w.quad(0.0, L, oh, H, 0.0, STONE_L)
    w.box(post[0] - 0.05, post[1] + 0.05, 0.0, 0.4, 0.0, 0.06, FOOT, sides="ftlr")
    w.quad(*op, 0.0, oh, -rc, f4(hexrgb("#4a4845")))                  # the way through, in the shade
    w.flat(*op, -rc, 0.0, oh, f4(hexrgb("#d3d0c8")), up=False)
    w.side(post[1] if west else post[0], 0.0, oh, -rc, 0.0, STONE_L, west, layer="solid")
    _courses(w, *post, 0.4, oh)
    ch.at(*w.p((op[0] + op[1]) / 2, 0.0, -0.25)[::2], "lamp").blob(*w.p((op[0] + op[1]) / 2, oh - 0.05, -0.25), 0.06,
                                                                   f4((255, 246, 220)))
    n = int((op[1] - op[0]) / 0.16)                                   # the iron gate
    for i in range(n + 1):
        s = op[0] + 0.06 + (op[1] - op[0] - 0.12) * i / n
        wbar(ch, w.p(s, 0.0, -0.12), w.p(s, 2.55, -0.12), 0.035, IRON)
    for y in (0.12, 1.25, 2.45):
        wbar(ch, w.p(op[0] + 0.03, y, -0.12), w.p(op[1] - 0.03, y, -0.12), 0.05, IRON)
    w.box(-0.2, L + 0.2, 3.7, 4.05, 0.0, 0.35, f4(hexrgb("#b8b4ab")), sides="ftblr", tcol=f4(hexrgb("#a09c93")))
    w.box(-0.05, L + 0.05, 3.0, 3.12, 0.0, 0.08, f4(hexrgb("#8e8a83")), sides="ftb")
    out = Wall(ch, (x0, z0), (-1.0, 0.0), 68) if west else Wall(ch, (x1, z1), (1.0, 0.0), 68)
    out.quad(0.0, D, 0.0, H, 0.0, STONE_L)
    _courses(out, 0.0, D, 0.0, 3.7)
    out.box(-0.05, D + 0.05, 3.7, 4.05, 0.0, 0.35, f4(hexrgb("#b8b4ab")), sides="ftblr", tcol=f4(hexrgb("#a09c93")))
    bk = Wall(ch, (x1, z0), (0.0, -1.0), 69)
    bk.quad(0.0, L, 0.0, H, 0.0, STONE_L)
    _courses(bk, 0.0, L, 0.0, 3.7)
    roof(ch, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], H, f4(hexrgb("#8f8b84")))

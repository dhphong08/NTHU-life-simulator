"""Gen IV in 3D, after photos of the real one (its plan: nthu/gen4.py).

The front, towards the lake: the plain block with its slit windows and a sign, the FamilyMart up four steps (its name on
a dark band, a balcony with white rails over it), the stair along the wall behind green glass up to the landing, a roof
of glass on steel over both, the way in under the landing (glass bricks, a dark blue board), the classrooms' wide windows
with a fluted pillar between them; a grey band along the top.  The back and the ends: dark grey below with pale grilles
before the windows and air conditioners on the ground, light grey above with black railings and a small vent over every
window, dark pilasters between.  A light railing round the roof.  (Walls, windows, air conditioners: walls.py.)
"""

import math

from nthu import gen4 as G4
from nthu.gen4 import GROUND, LANDING, LAND_OUT, LEFT, OUT, SHOP, SHOP_Y, STAIR, STAIR_W, TOP, XB, XF, ZN, ZS
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb
from .walls import lit, PIPE, roof, Wall

BEIGE, MID, BLOCK = f4(hexrgb("#e4ded2")), f4(hexrgb("#cfcfca")), f4(hexrgb("#dad6cb"))     # the front's walls
FASCIA, CONC, TREAD, STONE = f4(hexrgb("#b1b4b3")), f4(hexrgb("#8e9192")), f4(hexrgb("#a9abaa")), f4(hexrgb("#8b8b88"))
LOWER, UPPER, PLINTH = f4(hexrgb("#8c8f92")), f4(hexrgb("#c6c8c8")), f4(hexrgb("#6c6f71"))   # the back and the ends
PIL_D, LEDGE, GRILLE, BLACK = f4(hexrgb("#6f7274")), f4(hexrgb("#a7aaab")), f4(hexrgb("#d3d4d0")), f4(hexrgb("#232425"))
STEEL, RAIL, ROOF = f4(hexrgb("#c3c7ca")), f4(hexrgb("#e8eaea")), f4(hexrgb("#a6a7a3"))
GREEN_GLASS, PARAPET, ROOF_GLASS = f4(hexrgb("#a9cbb9")), f4(hexrgb("#c3dccf")), f4(hexrgb("#e2eef0"))
NAVY, FLUTE, FLUTE_D = f4(hexrgb("#1b2746")), f4(hexrgb("#a7acb0")), f4(hexrgb("#7b8085"))
FRAME_D, FRAME_G = hexrgb("#4d5154"), hexrgb("#8b8f90")        # window frames: dark (most), grey (behind the balcony)
LEAVES, COPPER = ("#4b7a37", "#5a8a40", "#43703a"), ("#a8662d", "#b98039", "#8e5a2b")
CANOPY = 0.19                                    # how much the glass roof falls per metre out from the wall
L = ZS - ZN                                      # the front's length


def S(z):
    """Metres along the front, from its north end."""
    return z - ZN


def build_gen4(app):
    ch = app._chunks
    f = Wall(ch, (XF, ZN), (-1.0, 0.0), 41)       # the front: s 0 .. L from its north end, out = west
    _left(f)
    _shop(app, f)
    _stair(ch, f)
    _landing(f)
    _glass_roof(f)
    _block(f)
    _fascia(f)
    _plain(Wall(ch, (XB, ZS), (1.0, 0.0), 45), L, 8, 10)                   # the back, from its south end
    _plain(Wall(ch, (XB, ZN), (0.0, -1.0), 43), XB - XF + OUT, 2, 30)      # the north end, from the east
    _plain(Wall(ch, (XF, ZS), (0.0, 1.0), 44), XB - XF, 2, 40)             # the south end, from the west
    roof(ch, [(XF, ZN), (XB, ZN), (XB, ZS), (XF, ZS)], TOP - 0.02, ROOF)
    roof(ch, [(XF - OUT, ZN), (XF, ZN), (XF, LEFT[1]), (XF - OUT, LEFT[1])], TOP - 0.02, ROOF)
    _rail(ch, [(XF - OUT + 0.3, LEFT[1] - 0.1), (XF - OUT + 0.3, ZN + 0.15), (XB - 0.15, ZN + 0.15), (XB - 0.15, ZS - 0.15),
               (XF + 0.3, ZS - 0.15), (XF + 0.3, LEFT[1] - 0.1), (XF - OUT + 0.3, LEFT[1] - 0.1)], TOP, 0.75, RAIL, 0.22, 0.026)
    for x, z, r, k in G4.BUSHES:
        _bush(ch, x, z, r, k)
        app.guard.circle(x, z, r * 0.9, 0.0, r * 1.6)
    for x, z in G4.COLUMNS:                                         # (thin: solid for the student only, camguard.py)
        app.guard.circle(x, z, 0.2, 0.0, GROUND)
    for x0, z0, x1, z1 in [(XF, ZN, XB, ZS)] + G4.WINGS:                  # (the camera keeps out of all of it)
        app.guard.box([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0.0, TOP)


# ---------------------------------------------------------------------------------------------- small parts
def _rail(ch, pts, y, h, col, step, w=0.03, mid=True):
    """A metal railing along a polyline (x, z): a top rail, maybe one half way, a bar every `step`."""
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        b = ch.at(ax, az, "trim")
        b.obox((ax, y + h, az), (bx, y + h, bz), w * 1.5, w * 1.5, col)
        if mid:
            b.obox((ax, y + 0.08, az), (bx, y + 0.08, bz), w, w, col)
        n = max(1, int(round(math.hypot(bx - ax, bz - az) / step)))
        for i in range(n + (1 if (bx, bz) == pts[-1] else 0)):
            x, z = ax + (bx - ax) * i / n, az + (bz - az) * i / n
            b.obox((x, y, z), (x, y + h, z), w, w, col)


def _win(w, s0, s1, y0, y1, seed, cols=3, transom=0.3, out=0.03, always=None, frame=FRAME_D):
    """A window of dark glass in a metal frame (the rooms are darker than the day outside): tall panes, a row of low
    ones on top; some of them lit at night."""
    on = always if always is not None else lit(w.key, seed, 3) < 35
    w.quad(s0, s1, y0, y1, out - 0.018, f4(frame))
    t, cw = 0.035, (s1 - s0) / cols
    yt = y1 - (y1 - y0) * transom
    for c in range(cols):
        a, b = s0 + cw * c + t * (1.0 if c == 0 else 0.5), s0 + cw * (c + 1) - t * (1.0 if c == cols - 1 else 0.5)
        k = (0.62 if on else 0.3) + 0.12 * (lit(w.key, seed, c, 9) % 50) / 50.0
        w.glass(a, b, y0 + t, (yt - t / 2) if transom else y1 - t, out, k, on)
        if transom:
            w.glass(a, b, yt + t / 2, y1 - t, out, k * 0.85, on)


def _pane(w, pts, col, layer="trim"):
    """A pane of glass (s, y, out) seen from both sides."""
    w.poly(pts, col, layer)
    w.poly(pts[::-1], col, layer, (-w.n[0], 0.0, -w.n[1]))


def _bush(ch, x, z, r, k):
    cols = COPPER if k else LEAVES
    for i, (dx, dz, s) in enumerate(((0.0, 0.0, 1.0), (0.5, 0.2, 0.72), (-0.45, 0.25, 0.68), (0.1, -0.45, 0.7))):
        ch.at(x, z).blob(x + dx * r, r * s * 0.8, z + dz * r, r * s, f4(hexrgb(cols[(i + k) % 3])), ry=r * s * 0.9)


# ---------------------------------------------------------------------------------------------- the front
def _left(f):
    """The plain block that stands out at the north end: a slit window on each floor, a sign under the upper one."""
    s1 = S(LEFT[1])
    f.quad(0.0, s1, 0.0, TOP - 0.55, OUT, BEIGE)
    f.side(s1, 0.0, TOP - 0.55, 0.0, OUT, BEIGE, True, "solid")
    f.quad(1.86, 1.96, 0.0, TOP - 0.55, OUT + 0.003, f4(hexrgb("#b7b1a5")))    # (a groove down it)
    _win(f, 2.18, 2.62, GROUND + 0.5, TOP - 0.75, 1, cols=1, transom=0.0, out=OUT + 0.03, frame=FRAME_D)
    _win(f, 2.12, 2.68, 0.45, 2.35, 2, cols=1, transom=0.22, out=OUT + 0.03, frame=FRAME_D)
    f.quad(2.2, 2.6, GROUND - 0.08, GROUND + 0.34, OUT + 0.02, f4(hexrgb("#f2f0ea")))        # the sign: an arrow up
    red = f4(hexrgb("#d23a2c"))
    f.poly(((2.4, GROUND + 0.27, OUT + 0.025), (2.3, GROUND + 0.14, OUT + 0.025), (2.5, GROUND + 0.14, OUT + 0.025)), red)
    f.quad(2.37, 2.43, GROUND - 0.02, GROUND + 0.14, OUT + 0.025, red)
    f.quad(2.24, 2.56, GROUND + 0.28, GROUND + 0.31, OUT + 0.025, f4(hexrgb("#c9a227")))


def _shop(app, f):
    """The FamilyMart: a lit shop front up four steps, its name on a dark band, a balcony with white rails over it."""
    s0, s1 = S(SHOP[0]), S(SHOP[1])
    f.quad(s0, s1, 0.0, GROUND, 0.0, BEIGE)
    f.quad(s0, s1, GROUND, TOP - 0.55, 0.0, MID)
    a, b = s0 + 0.12, s1 - 0.12
    f.quad(a, b, SHOP_Y, 2.3, 0.012, f4(FRAME_D))
    m = (a + b) / 2
    for p, q in ((a + 0.05, m - 0.62), (m - 0.58, m - 0.02), (m + 0.02, m + 0.58), (m + 0.62, b - 0.05)):
        f.glass(p, q, SHOP_Y + 0.05, 2.05, 0.025, 0.94, True)
    f.glass(a + 0.05, b - 0.05, 2.1, 2.25, 0.025, 0.9, True)
    for p, q in ((a + 0.1, m - 0.67), (m + 0.67, b - 0.1)):        # (the shelves inside, full of things)
        for r in range(4):
            y = SHOP_Y + 0.22 + 0.36 * r
            f.quad(p, q, y, y + 0.025, 0.03, f4(hexrgb("#f4f4f2")), "win_on")
            for k in range(5):
                u = p + (q - p) * k / 5 + 0.015
                tone = (0.78, 0.66, 0.84, 0.7, 0.75)[(k + r * 2) % 5]
                f.quad(u, u + (q - p) / 5 - 0.03, y + 0.03, y + 0.17, 0.028, (tone, tone * 0.93, tone * 0.86, 1.0), "win_on")
    for c in (m - 0.07, m + 0.04):                                    # (the doors' handles)
        f.quad(c, c + 0.03, 1.05, 1.55, 0.034, STEEL)
    # its name: on a dark band, a stripe of blue, white and green before it
    f.box(s0 + 0.05, s1 - 0.05, 2.32, 2.82, 0.0, 0.08, NAVY)
    t0 = s0 + 0.32
    for y0, y1, col in ((2.62, 2.7, "#1a6fc0"), (2.54, 2.62, "#f4f4f4"), (2.46, 2.54, "#20a050")):
        f.quad(t0, t0 + 0.3, y0, y1, 0.085, f4(hexrgb(col)), "lamp")
    font = cjk_font()
    zones = (zone_of(XF, SHOP[0]),)

    def words(text, s, y, size, fnt=None):
        x, _y, z = f.p(s, 0.0, 0.09)
        app.world_text(text, x, y, z, 90, size, "#ffffff", zones, fnt)
    if font:
        words("全家", t0 + 0.58, 2.58, 7.5, font)
        words("FamilyMart", t0 + 1.55, 2.58, 6.5)
    else:
        words("FamilyMart", t0 + 1.25, 2.58, 6.5)
    for i in range(4):                                                # the steps
        f.box(s0, s1, 0.15 * i, 0.15 * (i + 1), 0.0, G4.STEPS_OUT - 0.25 * i, STONE if i % 2 else TREAD, sides="ftlr")
    # the balcony over it: its floor is the shop's roof
    f.box(s0, s1 + 0.3, GROUND - 0.12, GROUND + 0.05, 0.0, G4.STEPS_OUT, CONC, sides="ftbr")
    f.flat(s0 + 0.5, s1 - 0.5, 0.3, 0.5, GROUND - 0.125, f4(hexrgb("#fff6dc")), up=False, layer="lamp")
    e = G4.STEPS_OUT - 0.04
    _rail(f.ch, [_xz(f, s0 + 0.03, 0.02), _xz(f, s0 + 0.03, e), _xz(f, s1 + 0.27, e), _xz(f, s1 + 0.27, 0.02)],
          GROUND + 0.05, 0.95, RAIL, 0.11, 0.028)
    _win(f, s0 + 0.25, s0 + 0.95, GROUND + 0.12, TOP - 0.75, 3, cols=1, transom=0.18, frame=FRAME_G)     # behind it: a door,
    _win(f, s0 + 1.2, s1 - 0.25, GROUND + 0.5, TOP - 0.75, 4, cols=3, transom=0.25, frame=FRAME_G)       # a window


def _xz(w, s, out):
    x, _y, z = w.p(s, 0.0, out)
    return (x, z)


def _stair(ch, f):
    """The stair along the wall from beside the FamilyMart up to the landing: green glass on its open side, a steel rail
    on top; windows behind it, a planter with bushes and a low fence before it."""
    sa, sb = S(STAIR[0]), S(STAIR[1])
    f.quad(S(SHOP[1]), S(LANDING[0]), 0.0, GROUND, 0.0, MID)
    f.quad(S(SHOP[1]), S(LANDING[0]), GROUND, TOP - 0.55, 0.0, MID)
    for i, (p, q) in enumerate(((sa + 0.2, sa + 1.9), (sa + 2.2, sb - 0.2))):
        _win(f, p, q, 0.5, GROUND - 0.55, 10 + i, cols=3, transom=0.25, frame=FRAME_D)
        _win(f, p, q, GROUND + 0.5, TOP - 0.75, 12 + i, cols=3, transom=0.25, frame=FRAME_G)
    n, t, o0, o1 = 18, 0.26, 0.04, STAIR_W
    rise, run = GROUND / n, (sb - sa) / n

    def yn(s):                                                      # (the line of the steps' noses)
        return GROUND * (s - sa) / (sb - sa)
    for i in range(n):
        s = sa + run * i
        f.box(s, s + run + 0.003, yn(s) - 0.05, rise * (i + 1), o0, o1, TREAD if i % 2 else STONE, sides="ftl")
    k = t * (sb - sa) / GROUND                                       # (how far the slab's underside starts from the foot)
    side = [(sa, 0.0), (sb, GROUND), (sb, GROUND - t), (sa + k, 0.0)]
    f.poly([(s, y, o1 + 0.006) for s, y in side], CONC)
    ln = math.hypot(sb - sa, GROUND)
    ns, ny = GROUND / ln, -(sb - sa) / ln
    f.poly([(sa + k, 0.0, 0.0), (sb, GROUND - t, 0.0), (sb, GROUND - t, o1), (sa + k, 0.0, o1)], CONC,
           nrm=(f.u[0] * ns, ny, f.u[1] * ns))
    # green glass on the open side, a post at every joint, the rail on top
    g = o1 + 0.03
    panes = 5
    for i in range(panes):
        p, q = sa + 0.15 + (sb - sa - 0.15) * i / panes, sa + 0.15 + (sb - sa - 0.15) * (i + 1) / panes
        _pane(f, [(p + 0.02, yn(p) + 0.08, g), (q - 0.02, yn(q) + 0.08, g), (q - 0.02, yn(q) + 0.92, g), (p + 0.02, yn(p) + 0.92, g)],
              GREEN_GLASS)
        x, z = _xz(f, p, g)
        ch.at(x, z, "trim").obox((x, yn(p) + 0.02, z), (x, yn(p) + 0.98, z), 0.035, 0.035, STEEL)
    f.bar(sa + 0.15, 1.0, sb, GROUND + 1.0, g - 0.025, 0.05, 0.05, STEEL)
    f.bar(sa + 0.2, 0.92, sb, GROUND + 0.92, 0.05, 0.035, 0.04, STEEL)              # (and one on the wall)
    # the planter before it
    pa, pb, po = sa + 0.1, sb - 0.7, o1 + G4.PLANTER
    f.box(pa, pb, 0.0, 0.28, o1, po, CONC, sides="ftlr")
    f.flat(pa + 0.06, pb - 0.06, o1, po - 0.06, 0.24, f4(hexrgb("#5a4632")))
    for i in range(4):
        x, z = _xz(f, pa + 0.35 + (pb - pa - 0.7) * i / 3, o1 + 0.3)
        _bush(ch, x, z, 0.36 + 0.05 * (i % 2), 0)
    _rail(ch, [_xz(f, pa, po + 0.1), _xz(f, pb, po + 0.1)], 0.0, 0.75, STEEL, 0.6, 0.035)


def _landing(f):
    """The landing on the first floor, behind glass, on two columns; under it the way in: glass bricks, a dark blue
    board, a step with rails."""
    s0, s1 = S(LANDING[0]), S(LANDING[1])
    f.quad(s0, s1, GROUND, TOP - 0.55, 0.0, MID)
    _win(f, s0 + 0.2, s1 - 0.2, GROUND + 0.1, TOP - 0.75, 20, cols=4, transom=0.2, frame=FRAME_G, always=True)
    f.box(s0, s1, GROUND - 0.2, GROUND + 0.03, 0.0, LAND_OUT, CONC)
    g = LAND_OUT - 0.05
    for a, b in (((s0, STAIR_W + 0.05), (s0, g)), ((s0, g), (s1, g)), ((s1, g), (s1, 0.02))):
        _pane(f, [(a[0], GROUND + 0.05, a[1]), (b[0], GROUND + 0.05, b[1]), (b[0], GROUND + 0.98, b[1]), (a[0], GROUND + 0.98, a[1])], PARAPET)
        pa, pb = _xz(f, *a), _xz(f, *b)
        f.ch.at(*pa, "trim").obox((pa[0], GROUND + 1.0, pa[1]), (pb[0], GROUND + 1.0, pb[1]), 0.05, 0.05, STEEL)
        f.ch.at(*pa, "trim").obox((pa[0], GROUND + 0.02, pa[1]), (pa[0], GROUND + 1.0, pa[1]), 0.04, 0.04, STEEL)
    for x, z in G4.COLUMNS:
        f.ch.at(x, z).box(x, z, 0.3, 0.3, GROUND - 0.2, PIL_D)
    # under it: the wall with the way in
    f.quad(s0, s1, 0.0, GROUND - 0.2, 0.0, f4(hexrgb("#9a9c9b")))
    for c in (s0 + 0.12, s1 - 0.12):
        f.box(c - 0.14, c + 0.14, 0.0, GROUND - 0.2, 0.0, 0.28, PIL_D, sides="flr")
    d0, d1 = G4.DOOR_S[0] - ZN, G4.DOOR_S[1] - ZN
    f.quad(s0 + 0.35, d0 - 0.12, 0.2, 2.45, 0.01, f4(hexrgb("#eef0ee")), "win_on")      # glass bricks: a white grid
    for i in range(1, 4):
        u = s0 + 0.35 + (d0 - 0.12 - s0 - 0.35) * i / 4
        f.quad(u - 0.008, u + 0.008, 0.2, 2.45, 0.013, f4(hexrgb("#b9bcbb")))
    for i in range(1, 14):
        y = 0.2 + 2.25 * i / 14
        f.quad(s0 + 0.35, d0 - 0.12, y - 0.008, y + 0.008, 0.013, f4(hexrgb("#b9bcbb")))
    f.quad(d0, d1, 0.15, 2.4, 0.012, NAVY)                          # the dark blue board by the door, words on it
    for i, (a, b) in enumerate(((0.2, 0.8), (0.25, 0.7), (0.3, 0.6))):
        y = 1.95 - 0.16 * i
        f.quad(d0 + (d1 - d0) * a, d0 + (d1 - d0) * b, y, y + 0.05, 0.016, f4(hexrgb("#e9ecf2")))
    f.quad(d0 + 0.62, d0 + 0.85, 0.7, 1.4, 0.016, f4(hexrgb("#e9ecf2")))
    f.glass(d1 + 0.12, s1 - 0.32, 0.6, 2.35, 0.02, 0.7, True)
    f.box(d0 - 0.1, d1 + 0.1, 0.0, 0.15, 0.0, G4.PORCH_STEP, STONE, sides="ftlr")
    for s in (d0 - 0.06, d1 + 0.06):
        x0, z0 = _xz(f, s, 0.05)
        x1, z1 = _xz(f, s, G4.PORCH_STEP - 0.05)
        b = f.ch.at(x0, z0, "trim")
        b.obox((x0, 1.05, z0), (x1, 0.95, z1), 0.04, 0.04, STEEL)
        b.obox((x1, 0.0, z1), (x1, 0.95, z1), 0.04, 0.04, STEEL)
    f.flat(s0 + 0.4, s1 - 0.4, 0.6, 0.9, GROUND - 0.205, f4(hexrgb("#fff6dc")), up=False, layer="lamp")


def _glass_roof(f):
    """The roof of glass on steel over the top of the stair (as wide as the stair) and the landing, falling away from
    the wall; its posts stand on the stair's open side and on the landing."""
    ch = f.ch
    top = TOP + 0.12
    for s0, s1, out, posts, base in ((S(G4.GLASS[0]), S(LANDING[0]), STAIR_W + 0.12, (S(G4.GLASS[0]) + 0.2,), None),
                                     (S(LANDING[0]), S(LANDING[1]), LAND_OUT + 0.1, (S(LANDING[0]) + 0.05, S(LANDING[1]) - 0.05), GROUND + 0.03)):
        lo = top - CANOPY * out
        _pane(f, [(s0, top - 0.02, 0.15), (s1, top - 0.02, 0.15), (s1, lo - 0.02, out), (s0, lo - 0.02, out)], ROOF_GLASS)
        for a, b in (((s0, top, 0.15), (s1, top, 0.15)), ((s0, lo, out), (s1, lo, out))):
            ch.at(*_xz(f, a[0], a[2]), "trim").obox(f.p(*a), f.p(*b), 0.07, 0.07, STEEL)
        n = max(1, int(round((s1 - s0) / 0.6)))
        for i in range(n + 1):
            s = s0 + (s1 - s0) * i / n
            ch.at(*_xz(f, s, 0.15), "trim").obox(f.p(s, top, 0.15), f.p(s, lo, out), 0.045, 0.06, STEEL)
        for s in posts:
            y0 = base if base is not None else GROUND * (s - S(STAIR[0])) / (S(STAIR[1]) - S(STAIR[0])) + 0.05
            o = out - (0.08 if base is None else 0.14)
            ch.at(*_xz(f, s, o)).obox(f.p(s, y0, o), f.p(s, lo, o), 0.07, 0.07, STEEL)


def _block(f):
    """The classrooms: a wide window per bay on each floor, a sill under it; pilasters between the bays, the fluted
    one between the first two; a dark one at the end."""
    s0, s1 = S(G4.BLOCK[0]), S(G4.BLOCK[1])
    f.quad(s0, s1, 0.0, TOP - 0.55, 0.0, BLOCK)
    f.box(s0, s1 - 0.01, GROUND - 0.3, GROUND - 0.12, 0.0, 0.05, f4(hexrgb("#b3b0a6")))
    bw = (s1 - s0) / G4.BAYS
    for i in range(G4.BAYS):
        a, b = s0 + bw * i + 0.2, s0 + bw * (i + 1) - 0.2
        for y0, y1, seed in ((0.75, GROUND - 0.55, 30 + i), (GROUND + 0.4, TOP - 0.75, 40 + i)):
            f.quad(a - 0.03, b + 0.03, y0 - 0.03, y1 + 0.03, 0.004, f4(hexrgb("#9d9b93")))       # (the reveal's shadow)
            _win(f, a, b, y0, y1, seed, cols=3, transom=0.3, frame=FRAME_D)
            f.box(a - 0.06, b + 0.06, y0 - 0.1, y0 - 0.01, 0.0, 0.1, LEDGE)
    for i in range(G4.BAYS + 1):
        s = s0 + bw * i
        if i == 1:                                                  # the fluted pillar: ribs on a dark back
            f.box(s - 0.2, s + 0.2, 0.0, TOP + 0.15, 0.0, 0.06, FLUTE_D, sides="ftlr")
            for k in range(5):
                u = s - 0.2 + 0.08 * k + 0.012
                f.box(u, u + 0.056, 0.0, TOP + 0.15, 0.06, 0.17, FLUTE, sides="ftlr")
        elif i == G4.BAYS:
            f.box(s - 0.34, s, 0.0, TOP - 0.55, 0.0, 0.14, PIL_D, sides="flr")
        else:
            f.box(s - 0.13, s + 0.13, 0.0, TOP - 0.55, 0.0, 0.08, f4(hexrgb("#b0ada4")), sides="flr")


def _fascia(f):
    """The grey band along the top of the front, standing out a little (further over the plain block)."""
    s1 = S(LEFT[1])
    f.box(0.0, s1, TOP - 0.55, TOP, 0.0, OUT + 0.2, FASCIA, sides="ftbr")
    f.box(s1, L, TOP - 0.55, TOP, 0.0, 0.2, FASCIA, sides="ftbr")
    for s in (0.0,):                                                # (its north end, where it stands out past the wall)
        s -= 0.006                                                  # (just before the end wall)
        f.poly(((s, TOP - 0.55, -0.0), (s, TOP - 0.55, OUT + 0.2), (s, TOP, OUT + 0.2), (s, TOP, 0.0)), FASCIA,
               nrm=(-f.u[0], 0.0, -f.u[1]))


# ---------------------------------------------------------------------------------------------- the back and the ends
def _plain(w, ln, bays, seed):
    """A wall like the back: dark grey below - windows behind pale grilles, air conditioners on the ground -, light grey
    above - windows behind black railings on a ledge, a small vent over each -, dark pilasters between the bays."""
    lo = GROUND - 0.4
    w.quad(0.0, ln, 0.0, lo, 0.0, LOWER)
    w.quad(0.0, ln, lo, TOP, 0.0, UPPER)
    w.quad(0.0, ln, 0.0, 0.3, 0.012, PLINTH)
    w.box(-0.006, ln + 0.006, lo - 0.1, lo + 0.03, 0.0, 0.26, LEDGE)       # (their ends just past the pilasters')
    w.box(-0.006, ln + 0.006, GROUND + 0.12, GROUND + 0.24, 0.0, 0.34, LEDGE)
    bw = ln / bays
    for i in range(bays):
        a, b = bw * i + 0.28, bw * (i + 1) - 0.28
        _win(w, a, b, 0.95, lo - 0.25, seed + i, cols=3, transom=0.0, frame=FRAME_D)
        _grille(w, a, b, 0.95, lo - 0.25)
        for k, ac in enumerate((a + 0.05, b - 0.68)):               # (two to a bay, on the ground)
            if (i * 3 + k + seed) % 4 != 3:
                _aircon(w, ac, seed + i * 2 + k)
        _win(w, a, b, GROUND + 0.3, GROUND + 1.55, seed + 20 + i, cols=3, transom=0.0, frame=FRAME_D)
        _black_rail(w, a - 0.1, b + 0.1, GROUND + 0.24, 0.32)
        c = (a + b) / 2
        w.box(c - 0.2, c + 0.2, TOP - 0.82, TOP - 0.42, 0.0, 0.07, LEDGE)
        w.quad(c - 0.12, c + 0.12, TOP - 0.74, TOP - 0.5, 0.072, BLACK)
    for i in range(bays + 1):
        s = bw * i
        w.box(max(0.0, s - 0.17), min(ln, s + 0.17), 0.0, TOP, 0.0, 0.12, PIL_D, sides="flr")
        if 0 < i < bays and i % 2:                                  # (a white pipe down it)
            w.box(s + 0.18, s + 0.22, 0.3, TOP - 0.1, 0.0, 0.05, f4(PIPE), sides="flr")


def _bar(w, s0, s1, y0, y1, out, t, col):
    """A thin bar on wall w: its front, back and sides (upright) or front, back, top and bottom."""
    upright = y1 - y0 > s1 - s0
    w.box(s0, s1, y0, y1, out - t / 2, out + t / 2, col, "trim", sides="flrk" if upright else "ftbk")


def _grille(w, a, b, y0, y1):
    """The pale grille before a window of the ground floor: bars, and a loop between every other pair."""
    n = max(4, int(round((b - a) / 0.15)))
    o = 0.07
    for i in range(n + 1):
        s = a + (b - a) * i / n
        _bar(w, s - 0.012, s + 0.012, y0, y1, o, 0.025, GRILLE)
    for y in (y0 + 0.02, y1 - 0.02):
        _bar(w, a, b, y - 0.015, y + 0.015, o, 0.03, GRILLE)
    for i in range(0, n, 2):
        s, t = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        for y in ((y0 + (y1 - y0) * 0.3, y0 + (y1 - y0) * 0.45) if i % 4 else (y0 + (y1 - y0) * 0.6, y0 + (y1 - y0) * 0.75)):
            _bar(w, s, t, y - 0.011, y + 0.011, o, 0.022, GRILLE)


def _black_rail(w, a, b, y, out):
    """The black railing on the ledge before a window of the first floor."""
    h = 0.62
    for yy in (y + 0.05, y + h * 0.82, y + h):
        _bar(w, a, b, yy - 0.015, yy + 0.015, out, 0.03, BLACK)
    n = max(4, int(round((b - a) / 0.1)))
    for i in range(n + 1):
        s = a + (b - a) * i / n
        _bar(w, s - 0.01, s + 0.01, y, y + h, out, 0.02, BLACK)


def _aircon(w, s, seed):
    """An air conditioner's outdoor unit standing on the ground on two feet, its pipe up into the wall."""
    w.aircon(s, 0.16, w=0.62, h=0.46, pipe=0)
    w.box(s + 0.64, s + 0.67, 0.25, 0.75 + 0.1 * (seed % 3), 0.0, 0.035, f4(PIPE), sides="flr")

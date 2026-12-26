"""The Post Bank in 3D, after photos of the real one (its plan: nthu/postbank.py).

Light grey walls between white pilasters; in the middle of the front the glass doors (the post's blue rings, the red
characters, a green stripe across) up three dark steps between steel handrails, under a thin dark canopy hung on two
rods; on the left a window, the plaques by the door and the "POST" sign on its pole; on the right the "Banking
Services" window under a glass awning, a green and a red post box on their posts before it.  Two storeys of windows
over dark grey spandrels above, the same round the sides and the back.
"""

from nthu import postbank as PB
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb
from .walls import roof, tile, Wall, wbar

PLASTER = tile(hexrgb("#848482"), "white")
PIER = tile(hexrgb("#a6a6a2"), "white")
SPANDREL = f4(hexrgb("#6a6c6e"))
STEEL = hexrgb("#b9bdc1")
FRAME_D = f4(hexrgb("#3e4144"))
GREEN, RED, BLUE = hexrgb("#1f8a4c"), hexrgb("#d42a2e"), hexrgb("#2a52b4")
X0, X1, Z0, Z1 = PB.X0, PB.X1, PB.Z0, PB.Z1
SHOP, LEVEL, TOP = PB.SHOP, PB.LEVEL, PB.TOP


def build_postbank(app):
    ch = app._chunks
    L, D = X1 - X0, Z1 - Z0
    w = Wall(ch, (X0, Z1), (0.0, 1.0), 61)                         # the front (from its west end, on the left)
    w.quad(0.0, L, 0.0, TOP, 0.0, PLASTER, "tile")
    for s0, s1 in PB.PIERS:                                         # the white pilasters, up to the parapet
        w.box(s0, s1, 0.0, TOP - 0.2, 0.0, 0.1, PIER, "tile", sides="flr")
    _upper(w, ((0.25, 1.4), (1.6, 3.4), (3.6, 4.75)), 0)
    _entrance(app, ch, w)
    _window(w, 0.35, 0.95, 0.9, 2.4, 1)                             # the window on the left, the plaques by the door
    for y0, y1, col in ((1.98, 2.36, "#f2f2ef"), (1.5, 1.9, "#26282a"), (1.08, 1.42, "#c39a3a"), (0.62, 0.98, "#2f8a4f")):
        w.box(1.03, 1.32, y0, y1, 0.0, 0.025, f4(hexrgb(col)))
    _window(w, 3.7, 4.65, 0.85, 2.35, 2)                            # the "Banking Services" window, its awning
    w.quad(3.72, 4.63, 1.93, 2.13, 0.045, f4(GREEN))
    sl = (0.45, 0.0, 0.89)
    w.poly(((3.62, 2.62, 0.0), (4.73, 2.62, 0.0), (4.73, 2.42, 0.42), (3.62, 2.42, 0.42)), f4(hexrgb("#d5dde0")),
           nrm=(w.n[0] * sl[0], sl[2], w.n[1] * sl[0]))
    w.poly(((3.62, 2.42, 0.42), (4.73, 2.42, 0.42), (4.73, 2.62, 0.0), (3.62, 2.62, 0.0)), f4(hexrgb("#aab2b6")),
           nrm=(-w.n[0] * sl[0], -sl[2], -w.n[1] * sl[0]))
    w.box(3.62, 4.73, 2.4, 2.44, 0.4, 0.44, FRAME_D)
    for c, col in ((3.94, GREEN), (4.48, RED)):                     # the post boxes on their posts
        w.box(c - 0.045, c + 0.045, 0.0, 0.82, 0.24, 0.33, f4(col))
        w.box(c - 0.22, c + 0.22, 0.82, 1.32, 0.1, 0.46, f4(col))
        w.box(c - 0.2, c + 0.2, 1.32, 1.38, 0.12, 0.44, f4(col))
        w.quad(c - 0.19, c + 0.19, 1.25, 1.3, 0.465, f4(hexrgb("#f4f4f2")))     # (a white strip of labels over the
        for d in (-0.095, 0.095):                                                 #  two slots, side by side)
            w.quad(c + d - 0.085, c + d + 0.085, 1.19, 1.215, 0.465, f4(hexrgb("#202224")))
    _pole_sign(app, ch, w)
    w.box(-0.05, L + 0.05, TOP - 0.2, TOP, 0.0, 0.12, PIER, "tile")     # the parapet's coping (round the corners)
    for wall, ln, k in ((Wall(ch, (X1, Z1), (1.0, 0.0), 62), D, 1), (Wall(ch, (X0, Z0), (-1.0, 0.0), 63), D, 2),
                        (Wall(ch, (X1, Z0), (0.0, -1.0), 64), L, 3)):
        wall.quad(0.0, ln, 0.0, TOP, 0.0, PLASTER, "tile")
        for s0, s1 in ((0.0, 0.25), (ln - 0.25, ln)):
            wall.box(s0, s1, 0.0, TOP - 0.2, 0.0, 0.1, PIER, "tile", sides="flr")
        bays = ((0.25, ln / 2 - 0.1), (ln / 2 + 0.1, ln - 0.25)) if ln > 4.5 else ((0.25, ln - 0.25),)
        _upper(wall, bays, k * 10)
        for b0, b1 in bays:
            _window(wall, b0 + 0.25, b1 - 0.25, 0.9, 2.4, k * 10 + int(b0 * 3))
        wall.box(0.0, ln, TOP - 0.2, TOP, 0.0, 0.12, PIER, "tile")
    roof(ch, [(X0, Z0), (X1, Z0), (X1, Z1), (X0, Z1)], TOP, f4(hexrgb("#8f8f8c")))


def _upper(w, bays, seed):
    """The storeys above: in every bay between the pilasters a window over a dark spandrel."""
    for k in range(PB.LEVELS):
        y = SHOP + k * LEVEL
        for i, (s0, s1) in enumerate(bays):
            w.quad(s0, s1, y, y + 0.32, 0.02, SPANDREL)
            w.window(s0 + 0.08, s1 - 0.08, y + 0.32, y + 1.5, seed + k * 5 + i, cols=3 if s1 - s0 > 1.5 else 2,
                     transom=0.25, frame=hexrgb("#d9d9d5"))


def _window(w, s0, s1, y0, y1, seed):
    w.window(s0, s1, y0, y1, seed, cols=2, transom=0.28, frame=hexrgb("#4a4d50"))


def _entrance(app, ch, w):
    """The steps and handrails, the glass doors with the post's marks, the canopy on its rods, the light."""
    d0, d1 = PB.DOOR
    n, h, sd = PB.STEPS, PB.STEP_H, PB.STEP_D
    for j in range(n):
        w.box(d0 - 0.15, d1 + 0.15, j * h, (j + 1) * h, 0.0, (n - j) * sd, f4(hexrgb("#2f3032")), sides="ftlr",
              tcol=f4(hexrgb("#3a3b3e")))
    fl = n * h
    w.quad(d0, d1, fl, 2.72, 0.01, f4(STEEL))                       # the frame, the glass, the bars
    w.quad(d0 + 0.05, d1 - 0.05, fl, 2.67, 0.02, (0.8, 0.86, 0.88, 1.0), "win_on")
    m = (d0 + d1) / 2
    for s in (d0 + 0.05, m, d1 - 0.05):
        w.quad(s - 0.025, s + 0.025, fl, 2.67, 0.03, f4(STEEL))
    w.quad(d0, d1, 2.3, 2.35, 0.03, f4(STEEL))
    w.quad(d0 + 0.05, d1 - 0.05, fl + 0.92, fl + 1.0, 0.033, f4(GREEN))     # the green stripe, a flash at its ends
    for e in (m - 0.04, d1 - 0.09):
        for i, col in enumerate((RED, (240, 240, 240), BLUE)):
            a = e - 0.12 + 0.035 * i
            w.poly(((a, fl + 0.92, 0.036), (a + 0.025, fl + 0.92, 0.036), (a + 0.065, fl + 1.0, 0.036), (a + 0.04, fl + 1.0, 0.036)), f4(col))
    font = cjk_font()
    zones = (zone_of(*w.p(m, 0.0)[::2]),)
    for i, c in enumerate((d0 + 0.45, d1 - 0.45)):                  # a blue ring on each door, a red character in it
        w.ring(c, fl + 1.05, 0.33, 0.37, 0.04, f4(BLUE), n=28)
        if font:
            x, _y, z = w.p(c, 0.0, 0.045)
            app.world_text(PB.DOOR_CH[i], x, fl + 1.05, z, 0, 12, "#d42a2e", zones, font)
    w.box(d0 - 0.3, d1 + 0.3, 2.8, 2.94, 0.0, 1.15, f4(hexrgb("#3a3836")), tcol=f4(hexrgb("#4a4846")))   # the canopy
    w.flat(d0 - 0.28, d1 + 0.28, 0.02, 1.13, 2.799, f4(hexrgb("#d8d6d2")), up=False)
    for s in (d0 - 0.15, d1 + 0.15):                                # ... on its rods
        wbar(ch, w.p(s, 3.45, 0.0), w.p(s, 2.94, 1.0), 0.03, (60, 60, 60))
    for s in (d0 - 0.06, d1 + 0.06):                                # the handrails, down the steps
        x, _y, z0 = w.p(s, 0.0, 0.06)
        z1 = w.p(s, 0.0, n * sd + 0.05)[2]
        for z, y in ((z0, fl), (z1, 0.0)):
            wbar(ch, (x, y, z), (x, y + 0.92, z), 0.04, STEEL)
        wbar(ch, (x, fl + 0.92, z0), (x, 0.92, z1), 0.045, STEEL)
        wbar(ch, (x, fl + 0.45, z0), (x, 0.45, z1), 0.03, STEEL)
    lx, lz = PB.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, 2.74, lz, 0.07, f4((255, 246, 220)))


def _pole_sign(app, ch, w):
    """The post's sign on its pole before the left window: white over green, the name, POST."""
    x, _y, z = w.p(0.5, 0.0, 0.5)
    wbar(ch, (x, 0.0, z), (x, 2.62, z), 0.07, (200, 204, 208))
    s0, s1, o = 0.55, 1.3, 0.48
    w.box(s0, s1, 2.0, 2.56, o - 0.03, o, f4(hexrgb("#f6f6f4")), sides="ftblrk")
    w.quad(s0, s1, 2.0, 2.24, o + 0.003, f4(GREEN))
    w.poly(((s1 - 0.2, 2.24, o + 0.004), (s1, 2.24, o + 0.004), (s1, 2.44, o + 0.004)), f4(GREEN))
    w.disc(s0 + 0.09, 2.44, 0.055, o + 0.004, f4(RED), n=12)
    zones = (zone_of(x, z),)
    tx, _y, tz = w.p((s0 + s1) / 2 + 0.05, 0.0, o + 0.006)
    font = cjk_font()
    if font:
        app.world_text(PB.NAME, tx, 2.44, tz, 0, 3.2, "#2a2a2a", zones, font)
    app.world_text(PB.NAME_EN, w.p(s0 + 0.2, 0.0)[0], 2.12, tz, 0, 3.6, "#ffffff", zones)
    bx, _y, bz = w.p(4.17, 0.0, 0.05)
    app.world_text(PB.BANKING, bx, 2.03, bz, 0, 2.2, "#ffffff", zones)

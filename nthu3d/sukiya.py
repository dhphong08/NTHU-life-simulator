"""Sukiya in 3D, after a photo of the real one (its plan: nthu/sukiya.py).

The front, seen from the street from left to right: red brick with the take-away window and its little signs, the glass
doors under the red sign with the name, a brick pier with the lit menu on it, a big window, all of it warm inside at
night; a dark brown band over it, a grey cornice.  The brick, the band and the cornice go on round the sides and the
back (plain walls).
"""

from nthu import sukiya as SK
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb
from .walls import lit, roof, tile, Wall

BRICK = tile(hexrgb("#a24a36"), "red")
FRAME = f4(hexrgb("#2f2b29"))
BAND_C, CORNICE = f4(hexrgb("#3a2c26")), f4(hexrgb("#8e8a85"))
CORNICE_OUT = 0.1                              # (how far the cornice stands out of the walls)
WARM = (0.93, 0.86, 0.72, 1.0)
X0, X1, ZF, ZB = SK.X0, SK.X1, SK.ZF, SK.ZB
SHOP, BAND, TOP = SK.SHOP, SK.BAND, SK.TOP


def build_sukiya(app):
    ch = app._chunks
    L, D = X1 - X0, ZB - ZF
    w = Wall(ch, (X1, ZF), (0.0, -1.0), 41)                         # (from its east end: on the left, seen from the street)
    d0, d1 = SK.DOOR
    w.quad(0.0, d0, 0.0, SHOP, 0.0, BRICK, "tile")                  # the brick: the take-away part, the pier, the corner
    w.quad(d1, d1 + 0.6, 0.0, SHOP, 0.0, BRICK, "tile")
    w.quad(L - 0.15, L, 0.0, SHOP, 0.0, BRICK, "tile")
    for s0, s1 in ((d0, d1), (d1 + 0.6, L - 0.15)):                 # (dark behind the frames of the doors, the big window)
        w.quad(s0, s1, 0.0, SHOP, 0.0, FRAME)
    w.quad(0.0, L, SHOP, BAND, 0.0, BAND_C)
    w.box(-CORNICE_OUT, L + CORNICE_OUT, BAND, TOP, 0.0, CORNICE_OUT, CORNICE)   # (round the corners)
    _glass(w, 0.3, d0 - 0.3, 0.95, 2.25)                            # the take-away window, its signs
    w.box(0.3, d0 - 0.3, 0.88, 0.95, 0.0, 0.22, f4(hexrgb("#d9d6d0")))
    w.quad(0.42, d0 - 0.42, 2.33, 2.67, 0.02, f4(hexrgb("#f4f1ea")))
    w.quad(0.06, 0.24, 0.9, 2.6, 0.02, f4(hexrgb("#c9242c")))
    _glass(w, d0, d1, 0.0, SHOP - 0.05, door=True)                  # the doors
    _glass(w, d1 + 0.6, L - 0.15, 0.0, SHOP - 0.05)                 # the big window
    w.quad(d1 + 0.08, d1 + 0.52, 0.9, 1.75, 0.03, (1.0, 0.92, 0.75, 1.0), "win_on")   # the lit menu
    w.quad(d1 + 0.12, d1 + 0.48, 1.0, 1.35, 0.035, f4(hexrgb("#8a4b22")))
    m = (d0 + d1) / 2
    w.box(m - 0.85, m + 0.85, SHOP - 0.02, BAND - 0.06, 0.0, 0.16, f4(hexrgb("#d7262e")))   # the red sign
    font = cjk_font()
    x, _y, z = w.p(m, 0.0, 0.18)
    zones = (zone_of(x, z),)
    if font:
        app.world_text(SK.NAME, x, SHOP + 0.47, z, 180, 17, "#ffffff", zones, font)
        tx, _y, tz = w.p(d0 / 2, 0.0, 0.03)
        app.world_text(SK.TAKEAWAY, tx, 2.5, tz, 180, 8, "#c9242c", zones, font)
        vx, _y, vz = w.p(0.15, 0.0, 0.03)
        app.world_text("帶", vx, 2.35, vz, 180, 6, "#ffffff", zones, font)
    app.world_text(SK.NAME_EN, x, SHOP + 0.12, z, 180, 4, "#ffffff", zones)
    for wall, ln, ends in ((Wall(ch, (X0, ZF), (-1.0, 0.0), 42), D, False), (Wall(ch, (X0, ZB), (0.0, 1.0), 43), L, True),
                          (Wall(ch, (X1, ZB), (1.0, 0.0), 44), D, False)):
        wall.quad(0.0, ln, 0.0, SHOP, 0.0, BRICK, "tile")            # the sides and the back: as the front, without its
        wall.quad(0.0, ln, SHOP, BAND, 0.0, BAND_C)                   # windows - brick, the dark band, the cornice (the
        if ends:                                                      # back's round the corners, the sides' between)
            wall.box(-CORNICE_OUT, ln + CORNICE_OUT, BAND, TOP, 0.0, CORNICE_OUT, CORNICE)
        else:
            wall.box(0.0, ln, BAND, TOP, 0.0, CORNICE_OUT, CORNICE, sides="ftb")
    roof(ch, [(X0, ZF), (X1, ZF), (X1, ZB), (X0, ZB)], TOP, f4(hexrgb("#8e8c88")))
    lx, lz = SK.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, SHOP - 0.15, ZF - 0.1, 0.07, f4((255, 246, 220)))


def _glass(w, s0, s1, y0, y1, door=False):
    """Glass in a dark frame, warm inside (lit at night); doors: two leaves with a bar across."""
    w.quad(s0, s1, y0, y1, 0.01, FRAME)
    t = 0.05
    on = door or lit(w.key, int(s0 * 10)) < 90
    w.quad(s0 + t, s1 - t, y0 + t, y1 - t, 0.02, WARM, "win_on" if on else "win_off")
    if door:
        m = (s0 + s1) / 2
        w.quad(m - 0.025, m + 0.025, y0, y1, 0.03, FRAME)
        w.quad(s0, s1, y0 + 2.05, y0 + 2.11, 0.03, FRAME)
        for s in (m - 0.12, m + 0.12):
            w.quad(s - 0.015, s + 0.015, y0 + 0.8, y0 + 1.3, 0.04, f4(hexrgb("#b8b8b8")))

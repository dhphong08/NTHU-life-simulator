"""Long Ka, the hair salon, in 3D, after photos of the real one (its plan: nthu/salon.py).

Seen from the street: a narrow house of pink-beige brick tiles, four storeys; the ground floor set back under the
others (a covered walk with lights in its ceiling and grey tiles), in it the salon's glass front with the gold logo
on the glass and, on the right, the lit doorway of the stairs with red posters; over the walk the big black sign -
the winged gold logo, the five flags under it, LONG KA HAIR SALON in gold, 龍哥美髮店 in white, the address; a tall
black sign standing out from the right corner with the logo, the flags and 龍哥美髮店 down it; above, two aluminium
windows on each floor between plain bands; on the flat roof a water tank and the stairs' hut.
"""

from nthu import salon as LC
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb
from .walls import roof, tile, Wall, wbar, wbox

TILES = tile(hexrgb("#f0d4c2"), "pink")
LEDGE, CONCRETE = f4(hexrgb("#cbb1a1")), f4(hexrgb("#b9b4ad"))
BLACK, GOLD, SILVER = f4(hexrgb("#141416")), f4(hexrgb("#e3b24c")), f4(hexrgb("#9ea2a8"))
ALU = hexrgb("#b9bcc0")
CEIL, LIGHT = f4(hexrgb("#dcdad5")), f4((255, 248, 230))
GOLD_T, CREAM_T = "#e8b54a", "#f4ead2"
X0, X1, Z0, Z1, ZG = LC.X0, LC.X1, LC.Z0, LC.Z1, LC.ZG
GROUND, TOP, WALK = LC.GROUND, LC.TOP, LC.WALK


def _logo(w, cx, cy, k, out):
    """The winged logo: a gold ring (the LK in it: words, drawn by the caller), a crown on it, five feathers a side."""
    w.ring(cx, cy, 0.17 * k, 0.205 * k, out, GOLD, n=24)
    cb = cy + 0.215 * k
    w.quad(cx - 0.12 * k, cx + 0.12 * k, cb, cb + 0.05 * k, out, GOLD)
    for dx, h in ((-0.1, 0.1), (0.0, 0.14), (0.1, 0.1)):
        w.poly(((cx + (dx - 0.035) * k, cb + 0.05 * k, out), (cx + (dx + 0.035) * k, cb + 0.05 * k, out),
                (cx + dx * k, cb + (0.05 + h) * k, out)), GOLD)
    for sg in (-1, 1):
        for i in range(5):
            ix, iy = cx + sg * 0.19 * k, cy + (0.12 - 0.05 * i) * k
            ox, oy = cx + sg * (0.75 - 0.08 * i) * k, cy + (0.34 - 0.07 * i) * k
            t0, t1 = 0.045 * k, 0.025 * k
            w.poly(((ix, iy - t0, out), (ox, oy - t1, out), (ox, oy + t1, out), (ix, iy + t0, out)), GOLD)


def _flags(w, s, y, fw, fh, gap, out):
    """Vietnam, Taiwan, the Philippines, Indonesia, Thailand - side by side from s."""
    R, W, B, Y = f4(hexrgb("#d8262c")), f4(hexrgb("#f6f6f4")), f4(hexrgb("#24409a")), f4(hexrgb("#f4cf2a"))
    o2 = out + 0.004
    w.quad(s, s + fw, y, y + fh, out, R)
    w.disc(s + fw / 2, y + fh / 2, fh * 0.24, o2, Y, n=5)
    s += fw + gap
    w.quad(s, s + fw, y, y + fh, out, R)
    w.quad(s, s + fw / 2, y + fh / 2, y + fh, o2, B)
    w.disc(s + fw / 4, y + fh * 0.75, fh * 0.12, o2 + 0.002, W, n=8)
    s += fw + gap
    w.quad(s, s + fw, y + fh / 2, y + fh, out, B)
    w.quad(s, s + fw, y, y + fh / 2, out, R)
    w.poly(((s, y, o2), (s + fw * 0.45, y + fh / 2, o2), (s, y + fh, o2)), W)
    w.disc(s + fw * 0.14, y + fh / 2, fh * 0.1, o2 + 0.002, Y, n=6)
    s += fw + gap
    w.quad(s, s + fw, y + fh / 2, y + fh, out, R)
    w.quad(s, s + fw, y, y + fh / 2, out, W)
    s += fw + gap
    for i, c in enumerate((R, W, B, B, W, R)):
        w.quad(s, s + fw, y + fh * i / 6, y + fh * (i + 1) / 6, out, c)


def _words(app, w, s, y, out, rot, text, size, col, font):
    x, _y, z = w.p(s, 0.0, out)
    app.world_text(text, x, y, z, rot, size, col, (zone_of(x, z),), font)


def build_salon(app):
    ch = app._chunks
    L, D = X1 - X0, Z1 - Z0
    font = cjk_font()
    up = Wall(ch, (X0, Z1), (0.0, 1.0), 91)                         # the floors above (s from the west end)
    up.quad(0.0, L, GROUND, TOP, 0.0, TILES, "tile")
    up.box(-0.012, L + 0.012, GROUND - 0.22, LC.SIGN[0], -0.3, 0.012, CONCRETE, sides="ftblrk")    # the beam along the walk's front
    for y in LC.LEDGES:                                             # the bands between the floors
        up.box(-0.05, L + 0.05, y, y + 0.16, 0.0, 0.12, LEDGE)
    for i, (y0, y1) in enumerate(LC.ROWS):                          # two aluminium windows on each floor
        for k, (a, b) in enumerate(((0.45, 2.85), (3.15, 5.55))):
            up.window(a, b, y0, y1, 3 * i + k, cols=2 + k, transom=0.14, frame=ALU)
            up.box(a - 0.05, b + 0.05, y0 - 0.08, y0, 0.0, 0.09, LEDGE)
    y0, y1, so = LC.SIGN                                            # the big sign
    up.box(0.02, L - 0.02, y0, y1, 0.0, so, BLACK)
    for ya, yb in ((y0, y0 + 0.03), (y1 - 0.03, y1)):
        up.quad(0.02, L - 0.02, ya, yb, so + 0.003, SILVER)
    o = so + 0.004
    _logo(up, 1.0, 4.4, 1.0, o)
    _flags(up, 0.2, 3.3, 0.28, 0.2, 0.05, o)
    _words(app, up, 1.0, 4.4, o + 0.01, 0, "LK", 5, GOLD_T, font)
    _words(app, up, 1.0, 4.03, o + 0.01, 0, "LONG KA", 6, GOLD_T, font)
    _words(app, up, 1.0, 3.8, o + 0.01, 0, "Hair Salon", 3.6, CREAM_T, font)
    _words(app, up, 3.95, 4.42, o + 0.01, 0, LC.NAME_EN, 11, GOLD_T, font)
    if font:
        _words(app, up, 3.95, 3.83, o + 0.01, 0, LC.NAME_ZH, 13, "#f6f6f4", font)
        _words(app, up, 3.2, 3.37, o + 0.01, 0, LC.ADDRESS, 3.2, "#f6f6f4", font)
    _shop(app, ch, L, font)
    _blade(app, ch, font)
    _sides(ch, L, D)


def _shop(app, ch, L, font):
    """The ground floor under the walk: the salon's glass front, the stairs' doorway, the walk's ceiling, floor, piers."""
    sh = Wall(ch, (X0, ZG), (0.0, 1.0), 92)
    s0, s1 = LC.SHOP
    d0, d1 = LC.DOOR
    t0, t1 = LC.STAIRS
    for a, b, ya in ((0.0, s0, 0.0), (s1, t0, 0.0), (t1, L, 0.0), (s0, s1, 2.98), (t0, t1, 2.6)):
        sh.quad(a, b, ya, GROUND, 0.0, TILES, "tile")
    sh.quad(s0, s1, 0.0, 2.98, 0.0, f4(hexrgb("#2a2b2e")))          # the glass and its dark frames
    for a, b in ((s0, d0), (d1, s1)):
        m = (a + b) / 2
        for p, q in ((a, m), (m, b)):
            sh.glass(p + 0.04, q - 0.025, 0.1, 2.45, 0.02, 0.84, True)
            sh.glass(p + 0.04, q - 0.025, 2.53, 2.92, 0.02, 0.78, True)
    sh.glass(d0 + 0.05, d1 - 0.05, 0.03, 2.42, 0.02, 0.88, True)    # the glass door, its handle
    sh.glass(d0 + 0.05, d1 - 0.05, 2.53, 2.92, 0.02, 0.78, True)
    sh.quad(d1 - 0.2, d1 - 0.16, 0.85, 1.35, 0.035, SILVER)
    _logo(sh, (s0 + d0) / 2, 1.95, 0.5, 0.03)                         # the gold logo on the glass
    _words(app, sh, (s0 + d0) / 2, 1.7, 0.035, 0, "LONG KA", 3, GOLD_T, font)
    sh.quad(t0, t1, 0.0, 2.6, 0.0, f4(hexrgb("#3a3436")))           # the stairs' doorway: a lit glass door, posters
    sh.glass(t0 + 0.32, t1 - 0.32, 0.0, 2.25, 0.01, 0.72, True)
    for a in (t0 + 0.04, t1 - 0.28):
        sh.quad(a, a + 0.24, 0.5, 2.3, 0.012, f4(hexrgb("#c8242c")))
        for j in range(5):
            sh.quad(a + 0.05, a + 0.19, 1.95 - 0.3 * j, 2.1 - 0.3 * j, 0.016, f4(hexrgb("#f4d84a")))
    sh.flat(0.0, L, 0.0, WALK, GROUND, CEIL, up=False)              # the walk: its ceiling and lights ...
    for s in (1.0, 3.0, 5.0):
        for o in (0.5, 1.2):
            sh.flat(s - 0.45, s + 0.45, o - 0.12, o + 0.12, GROUND - 0.01, LIGHT, up=False, layer="lamp")
    ch.at((X0 + X1) / 2, (ZG + Z1) / 2, "paving").face([(X0, 0.045, ZG), (X1, 0.045, ZG), (X1, 0.045, Z1 + 0.4),
                                                        (X0, 0.045, Z1 + 0.4)], tile(hexrgb("#c4c0ba"), "red"), (0.0, 1.0, 0.0))
    pw, pd = LC.PIER                                                # ... and the piers at its front corners
    wbox(ch, X0, X0 + pw, 0.0, GROUND, Z1 - pd, Z1, TILES, "tile")
    wbox(ch, X1 - pw, X1, 0.0, GROUND, Z1 - pd, Z1, TILES, "tile")


def _blade(app, ch, font):
    """The tall black sign standing out from the east corner: on both faces the logo, LONG KA, the flags, 龍哥美髮店."""
    bt, bw, by0, by1 = LC.BLADE
    bx1 = X1 - 0.06
    bx0, bz0 = bx1 - bt, Z1 + 0.12
    bz1 = bz0 + bw
    wbox(ch, bx0, bx1, by0, by1, bz0, bz1, BLACK)
    for y in (by0 + 0.4, by1 - 0.4):                                # (its arms to the wall)
        wbar(ch, ((bx0 + bx1) / 2, y, Z1), ((bx0 + bx1) / 2, y, bz0), 0.06, (70, 70, 74))
    for w, rot in ((Wall(ch, (bx0, bz0), (-1.0, 0.0), 96), 90), (Wall(ch, (bx1, bz1), (1.0, 0.0), 97), -90)):
        c = bw / 2
        for ya, yb in ((by0, by0 + 0.03), (by1 - 0.03, by1)):
            w.quad(0.02, bw - 0.02, ya, yb, 0.003, SILVER)
        _logo(w, c, by1 - 0.5, 0.6, 0.004)
        _words(app, w, c, by1 - 0.5, 0.012, rot, "LK", 3, GOLD_T, font)
        _words(app, w, c, by1 - 0.88, 0.012, rot, "LONG KA", 4.5, GOLD_T, font)
        _words(app, w, c, by1 - 1.03, 0.012, rot, "Hair Salon", 2.8, CREAM_T, font)
        _flags(w, c - 0.485, by1 - 1.35, 0.17, 0.12, 0.03, 0.004)
        if font:
            for i, chr_ in enumerate(LC.NAME_ZH):
                _words(app, w, c, by1 - 1.95 - 0.95 * i, 0.012, rot, chr_, 18, GOLD_T, font)


def _sides(ch, L, D):
    """The sides, the back and the roof: plain tiles, a few small windows, air conditioners, the parapet, a water
    tank and the stairs' hut."""
    west = Wall(ch, (X0, Z0), (-1.0, 0.0), 93)                      # (from its north end)
    east = Wall(ch, (X1, Z1), (1.0, 0.0), 94)                       # (from its south end)
    back = Wall(ch, (X1, Z0), (0.0, -1.0), 95)                      # (from its east end)
    west.quad(0.0, D - WALK, 0.0, TOP, 0.0, TILES, "tile")
    west.quad(D - WALK, D, GROUND, TOP, 0.0, TILES, "tile")
    east.quad(0.0, WALK, GROUND, TOP, 0.0, TILES, "tile")
    east.quad(WALK, D, 0.0, TOP, 0.0, TILES, "tile")
    back.quad(0.0, L, 0.0, TOP, 0.0, TILES, "tile")
    for i, (y0, y1) in enumerate(LC.ROWS):
        west.window(1.0, 1.8, y0 + 0.5, y1 - 0.15, 20 + i, cols=2, transom=0.25, frame=ALU)
        east.window(D - 1.8, D - 1.0, y0 + 0.5, y1 - 0.15, 30 + i, cols=2, transom=0.25, frame=ALU)
        back.window(2.2, 3.8, y0 + 0.3, y1 - 0.2, 40 + i, cols=2, transom=0.14, frame=ALU)
        for w, s in ((west, 2.6), (east, D - 2.9)):
            if i < 2:
                w.aircon(s, y0 + 0.1)
    front = Wall(ch, (X0, Z1), (0.0, 1.0), 98)
    for w, ln in ((front, L), (west, D), (east, D), (back, L)):    # the parapet
        w.box(0.0, ln, TOP, TOP + 0.55, -0.15, 0.0, TILES, "tile", sides="ftlrk", tcol=LEDGE)
    roof(ch, [(X0, Z0), (X1, Z0), (X1, Z1), (X0, Z1)], TOP, f4(hexrgb("#9c9894")))
    tx0, tz0 = X0 + 0.6, Z0 + 0.6                                   # the water tank on its legs
    for dx in (0.05, 1.15):
        for dz in (0.05, 1.15):
            wbar(ch, (tx0 + dx, TOP, tz0 + dz), (tx0 + dx, TOP + 0.6, tz0 + dz), 0.06, (90, 94, 100))
    wbox(ch, tx0, tx0 + 1.2, TOP + 0.6, TOP + 1.6, tz0, tz0 + 1.2, f4(hexrgb("#c9ccd0")))
    hx0, hx1, hz0, hz1 = X1 - 2.4, X1 - 0.3, Z0 + 0.3, Z0 + 2.7     # the stairs' hut
    wbox(ch, hx0, hx1, TOP, TOP + 2.4, hz0, hz1, TILES, "tile")
    wbox(ch, hx0 - 0.1, hx1 + 0.1, TOP + 2.4, TOP + 2.55, hz0 - 0.1, hz1 + 0.1, LEDGE)
    hut = Wall(ch, (hx0, hz1), (0.0, 1.0), 99)
    hut.quad(0.5, 1.4, TOP + 0.02, TOP + 2.1, 0.01, f4(hexrgb("#6a6e74")))

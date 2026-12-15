"""Delta in 3D, after photos of the real one, 台達館 (its plan: nthu/delta.py).

Three storeys of red brick with white-framed windows; above them seven of pale pink tile, a white band at every floor,
rows of windows, two strips of dark red louvres up the front; a white frame round the roof.  The ends are grey, a
stack of balconies with glass railings at their front corners beside a dark red strip.  The way in: a wall of glass
with white mullions, set back in a tall red brick frame, the name down its east side; a thin white canopy over the
doors; the steps up to it between two planters of grass.
"""

from nthu import delta as DL
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb
from .walls import lit, tile, Wall, wbox

BRICK, BRICK_D = tile(hexrgb("#b0563f"), "red"), f4(hexrgb("#7a3127"))
PINK = tile(hexrgb("#dcc0b4"), "white")
GREY, GREY_L = tile(hexrgb("#9da2a7"), "white"), tile(hexrgb("#c4c7ca"), "white")
WHITE = f4(hexrgb("#f3f1ec"))
FRAME = hexrgb("#f4f4f0")
RAIL_GLASS = (0.62, 0.78, 0.8, 1.0)
X0, X1, Z0, Z1, WZ = DL.X0, DL.X1, DL.Z0, DL.Z1, DL.WALL_Z
LV, TOP = DL.LEVEL, DL.TOP
POD = DL.PODIUM * LV                                                # the top of the brick


def build_delta(app):
    ch = app._chunks
    L, D = X1 - X0, WZ - Z0
    e0, e1 = DL.ENT[0] - X0, DL.ENT[1] - X0
    F = DL.FRAME_W
    front = Wall(ch, (X0, WZ), (0.0, 1.0), 91)
    for a, c in ((0.0, e0 - F), (e1 + F, L)):                       # the front: brick, its windows, either side of the way in
        _podium(front, a, c, 2)
    _upper(front, 0.0, L, 6, strips=[x - X0 for x in DL.STRIPS])
    _entrance(app, ch, front, e0, e1)
    back = Wall(ch, (X1, Z0), (0.0, -1.0), 92)
    _podium(back, 0.0, L, 4)
    _upper(back, 0.0, L, 6)
    for w, s0, s1 in ((Wall(ch, (X1, WZ), (1.0, 0.0), 93), 0.0, DL.BALC),             # the ends (east: from its front
                      (Wall(ch, (X0, Z0), (-1.0, 0.0), 94), D - DL.BALC, D)):          #  corner; west: from its back)
        _end(w, D, s0, s1)
    ch.at((X0 + X1) / 2, (Z0 + WZ) / 2, "solid").face([(X0, TOP, Z0), (X1, TOP, Z0), (X1, TOP, WZ), (X0, TOP, WZ)],
                                                      f4(hexrgb("#a4a19b")), (0.0, 1.0, 0.0))
    _roof_frame(ch)
    # ---- what the camera keeps out of
    for (x0, z0, x1, z1), y0, y1 in (((X0, Z0, X1, WZ), 0.0, TOP + 0.9), ((X0, WZ, X1, Z1), 0.0, 0.7),
                                      ((X1, WZ - DL.BALC, X1 + DL.BALC_OUT, WZ), LV - 0.15, TOP),
                                      ((X0 - DL.BALC_OUT, WZ - DL.BALC, X0, WZ), LV - 0.15, TOP)):
        app.guard.box([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1)


def _podium(w, s0, s1, bays):
    """Red brick from s0 to s1 up to POD, a white-framed window in every bay of every storey."""
    w.quad(s0, s1, 0.0, POD, 0.0, BRICK, "tile")
    w.box(s0, s1, POD - 0.12, POD, 0.0, 0.1, WHITE, sides="ftb")
    b = (s1 - s0) / bays
    for k in range(DL.PODIUM):
        for i in range(bays):
            a, c = s0 + b * i + 0.22, s0 + b * (i + 1) - 0.22
            if c - a > 0.4:
                w.window(a, c, k * LV + 0.3 + (0.35 if k == 0 else 0.0), k * LV + LV - 0.2, k * 13 + i, cols=3,
                         transom=0.3, frame=FRAME)


def _upper(w, s0, s1, bays, strips=()):
    """Pale pink tile from POD to TOP, a white band at every floor, windows between the louvre strips."""
    w.quad(s0, s1, POD, TOP, 0.0, PINK, "tile")
    for k in range(DL.PODIUM + 1, DL.LEVELS):
        y = k * LV
        w.box(s0, s1, y - 0.07, y + 0.07, 0.0, 0.1, WHITE, sides="ftb")
    b = (s1 - s0) / bays
    for k in range(DL.PODIUM, DL.LEVELS):
        y = k * LV
        for i in range(bays):
            a, c = s0 + b * i + 0.25, s0 + b * (i + 1) - 0.25
            if any(a - 0.5 < m < c + 0.5 for m in strips):
                continue
            w.window(a, c, y + 0.3, y + LV - 0.25, k * 11 + i, cols=3, transom=0.25, frame=FRAME)
            if lit(w.key, k, i, 2) < 16:
                w.aircon(c - 0.5, y + 0.1, w=0.42, h=0.24, pipe=0)
    for m in strips:                                                # the dark red louvres, slats across them
        w.box(m - 0.45, m + 0.45, POD, TOP - LV, 0.0, 0.16, BRICK_D)
        y = POD + 0.12
        while y < TOP - LV - 0.05:
            w.quad(m - 0.42, m + 0.42, y, y + 0.05, 0.17, f4(hexrgb("#5e241d")))
            y += 0.2


def _entrance(app, ch, w, e0, e1):
    """The way in: the brick frame, the glass set back in it with its white mullions and the doors, the canopy over
    them, the name; the steps up between the planters."""
    F, out, back = DL.FRAME_W, 0.35, 0.3
    yt = POD + 0.5                                                  # (the frame's top)
    for a, c, sd in ((e0 - F, e0, "ftl"), (e1, e1 + F, "ftr")):
        w.box(a, c, 0.0, yt, 0.0, out, BRICK, "tile", sides=sd)
    w.box(e0, e1, POD - 0.25, yt, 0.0, out, BRICK, "tile", sides="fb")
    w.flat(e0 - F, e1 + F, 0.0, out, yt, BRICK, layer="tile")
    for s, right in ((e0, True), (e1, False)):
        w.side(s, 0.0, POD - 0.25, -back, out, BRICK, right)
    w.flat(e0, e1, -back, out, POD - 0.25, WHITE, up=False)
    w.flat(e0, e1, -back, 0.0, DL.FLOOR, f4(hexrgb("#b9b6ae")))
    g = Wall(w.ch, (X0, WZ - back), (0.0, 1.0), 95)                # the glass
    fl, top = DL.FLOOR, POD - 0.25
    g.quad(e0, e1, fl, top, 0.0, (0.42, 0.5, 0.55, 1.0), "win_on")
    n = 8
    for i in range(n + 1):
        s = e0 + (e1 - e0) * i / n
        g.quad(max(e0, s - 0.035), min(e1, s + 0.035), fl, top, 0.01, WHITE)
    for y in (fl + 2.2, fl + 2.2 + (top - fl - 2.2) / 2, top - 0.04):
        g.quad(e0, e1, y - 0.035, y + 0.035, 0.012, WHITE)
    m = (e0 + e1) / 2
    g.quad(m - 1.1, m + 1.1, fl, fl + 2.05, 0.008, (0.6, 0.62, 0.58, 1.0), "win_on")       # the doors, lit inside
    for s in (m - 1.1, m - 0.55, m, m + 0.55, m + 1.1):
        g.quad(s - 0.03, s + 0.03, fl, fl + 2.05, 0.016, WHITE)
    w.box(e0, e1, fl + 2.2, fl + 2.3, -back, 0.6, WHITE)           # the thin canopy over them
    # ---- the name down the frame's east side
    font = cjk_font()
    x, z = DL.ENT[1] + F / 2, WZ + out + 0.02
    zones = (zone_of(x, z),)
    if font:
        for i, c in enumerate("台達館"):
            app.world_text(c, x, POD - 0.5 - 0.52 * i, z, 0, 19, "#2a201b", zones, font)
    else:
        app.world_text("DELTA", x, POD - 1.0, z, 0, 6, "#2e241e", zones)
    # ---- the steps and the planters
    h = DL.FLOOR / (DL.STEPS + 1)
    st = Wall(ch, (DL.ENT[0], WZ), (0.0, 1.0))
    for j in range(DL.STEPS + 1):
        st.box(0.0, e1 - e0, j * h, (j + 1) * h, 0.0, (Z1 - WZ) - j * 0.3 if j < DL.STEPS else 0.05,
               f4(hexrgb("#a3a099")), sides="ftlr", tcol=f4(hexrgb("#c3c0b8")))
    for x0, x1 in DL.PLANTERS:
        wbox(ch, x0, x1, 0.0, 0.55, WZ, Z1, hexrgb("#b8b6b0"))
        wbox(ch, x0 + 0.08, x1 - 0.08, 0.55, 0.6, WZ + 0.08, Z1 - 0.08, hexrgb("#5d9a44"))
    lx, lz = DL.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, fl + 2.15, WZ + 0.3, 0.09, f4((255, 246, 220)))


def _end(w, D, b0, b1):
    """An end: grey tile (darker below), a few small windows, the stack of balconies (b0 .. b1 along it) with glass
    railings, a dark red strip beside them."""
    w.quad(0.0, D, 0.0, POD, 0.0, GREY, "tile")
    w.quad(0.0, D, POD, TOP, 0.0, GREY_L, "tile")
    w.box(0.0, D, POD - 0.12, POD, 0.0, 0.1, WHITE, sides="ftb")
    sx = b1 + 0.1 if b0 < 0.01 else b0 - 0.6                        # (the strip, on the far side of the balconies)
    w.box(sx, sx + 0.5, POD, TOP, 0.0, 0.12, BRICK_D)
    far = (b1 + 0.9, D - 0.5) if b0 < 0.01 else (0.5, b0 - 0.9)    # (small windows in the rest of it)
    for k in range(DL.LEVELS):
        y = k * LV
        for s in (far[0] + (far[1] - far[0]) * 0.3, far[0] + (far[1] - far[0]) * 0.75):
            w.window(s - 0.3, s + 0.3, y + 0.4, y + LV - 0.3, k * 7 + int(s * 10), cols=1, transom=0.3, frame=FRAME)
    o = DL.BALC_OUT
    for k in range(1, DL.LEVELS):
        y = k * LV
        w.quad(b0 + 0.15, b1 - 0.15, y, y + LV - 0.15, 0.01, (0.5, 0.56, 0.6, 1.0),
               "win_on" if lit(w.key, k, 5) < 45 else "win_off")    # (the glass doors out onto it)
        w.box(b0, b1, y - 0.12, y, 0.0, o, WHITE)                   # the slab
        w.quad(b0, b1, y, y + 0.55, o - 0.02, RAIL_GLASS)           # the glass railing, front and sides
        for s, right in ((b0, False), (b1, True)):
            w.side(s, y, y + 0.55, 0.0, o - 0.02, RAIL_GLASS, right, layer="solid")
        w.box(b0, b1, y + 0.55, y + 0.6, o - 0.05, o, WHITE)
    w.box(b0, b1, TOP - 0.12, TOP, 0.0, o, WHITE)                   # (the top one's roof)


def _roof_frame(ch):
    """The white frame round the roof: posts, and a beam on them."""
    y0, y1 = TOP, TOP + 0.9
    t = 0.18
    for z in (Z0, WZ):
        x = X0
        while x <= X1 + 0.01:
            wbox(ch, x - t / 2, x + t / 2, y0, y1, z - t / 2, z + t / 2, WHITE)
            x += (X1 - X0) / 6
        wbox(ch, X0 - t / 2, X1 + t / 2, y1 - 0.2, y1, z - t / 2, z + t / 2, WHITE)
    for x in (X0, X1):
        wbox(ch, x - t / 2, x + t / 2, y1 - 0.2, y1, Z0, WZ, WHITE)
    wbox(ch, X0, X1, y0, y0 + 0.35, WZ - 0.12, WZ, WHITE)
    wbox(ch, X0, X1, y0, y0 + 0.35, Z0, Z0 + 0.12, WHITE)

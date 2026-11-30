"""Service Center 1 in 3D, after photos of the real one (its plan: nthu/service1.py).

The west end: a white wall with openings along its folded ends, a curved bay of windows on the three upper floors, the
blue windows of the office below it with the yellow sign, 義齋 in gold.  The north side, along the road: the entrance up a
few steps under a canopy, wide windows over it, the rooms' windows with their air conditioners, conifers.  The south
side: the round stair tower, long low windows.  (Walls, windows, air conditioners: walls.py.)
"""

import math

from nthu import service1 as S1
from nthu.world import zone_of

from .fonts import cjk_font
from .util import f4, hexrgb, mix
from .walls import PIPE, roof, tile, Wall

WHITE, SHADE = tile(hexrgb("#f3f3f0"), "white"), tile(hexrgb("#d6d6d0"), "white")     # (in the layer "tile")
BRONZE, STEEL, RAIL = hexrgb("#8a7258"), hexrgb("#c4c8cc"), hexrgb("#4e5256")
GOLD, YELLOW, INK = "#8f6414", hexrgb("#f7cf10"), "#6a1a12"
STONE, DARK = hexrgb("#8f8e8a"), hexrgb("#34302c")
ROOF = hexrgb("#b3b3ae")
BLUE, BLUE_GREY = (0.12, 0.34, 0.88, 1.0), (0.42, 0.44, 0.52, 1.0)      # the office's glass: blue film, or not
X0, X1, Z0, Z1, TOP = S1.X0, S1.X1, S1.Z0, S1.Z1, S1.TOP


def level(k):
    """The height of floor k (1 = the first above the ground floor)."""
    return S1.GROUND + (k - 1) * S1.FLOOR


def holes():
    """The openings in the folded ends of the west wall: (from, to) - one on every floor."""
    return [(1.0, 2.6)] + [(level(k) + 0.4, level(k) + 1.62) for k in range(1, S1.FLOORS + 1)]


def _pierced(w, s0, s1, a, b, t):
    """A piece of wall from s0 to s1, t thick, with the openings between a and b: both faces, their reveals."""
    c, ys = WHITE, holes()
    back = (-w.n[0], 0.0, -w.n[1])
    for out, nrm in ((0.0, w.n3), (-t, back)):
        for p, q in ((s0, a), (b, s1)):
            w.poly(((p, 0.0, out), (q, 0.0, out), (q, TOP, out), (p, TOP, out)), c, "tile", nrm)
        y = 0.0
        for y0, y1 in ys + [(TOP, TOP)]:
            w.poly(((a, y, out), (b, y, out), (b, y0, out), (a, y0, out)), c, "tile", nrm)
            y = y1
    for y0, y1 in ys:
        w.side(a, y0, y1, -t, 0.0, SHADE, True)
        w.side(b, y0, y1, -t, 0.0, SHADE, False)
        w.flat(a, b, -t, 0.0, y0, c, layer="tile")
        w.flat(a, b, -t, 0.0, y1, SHADE, up=False, layer="tile")


def build_service1(app):
    ch = app._chunks
    _west(app, ch)
    for s in (-1, 1):
        _fin(ch, s)
    _north(app, ch)
    _south(ch)
    e = Wall(ch, (X1, Z1), (1.0, 0.0), 4)                          # the east end: plain, a strip of small windows
    e.quad(0.0, S1.DEPTH, 0.0, TOP, 0.0, WHITE, "tile")
    for k in range(0, S1.FLOORS + 1):
        y = level(k) if k else 0.55
        e.window(S1.DEPTH / 2 - 0.45, S1.DEPTH / 2 + 0.45, y + 0.5, y + 1.5, k, frame=BRONZE)
    roof(ch, [(X0, Z0), (X1, Z0), (X1, Z1), (X0, Z1)], TOP - 0.12, f4(ROOF))
    _railing(ch, [(X0 + 2.6, Z0 + 0.12), (X1 - 0.12, Z0 + 0.12), (X1 - 0.12, Z1 - 0.12), (X0 + 0.5, Z1 - 0.12)])
    _railing(ch, [(X0 + 0.15, Z0 + 0.1), (X0 + 0.15, (Z0 + Z1) / 2 - S1.BAY_R)])
    for x0, z0, x1, z1 in [(X0, Z0, X1, Z1)] + S1.SOLID_R:         # (the camera keeps out of all of it)
        app.guard.box([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0.0, TOP)
    app.guard.circle(*S1.TOWER, 0.0, TOP)
    for i, (x, z, h) in enumerate(S1.SHRUBS):                       # the conifers: a few dark cones, one in another
        b = ch.at(x, z)
        for j, (r, y0, hh) in enumerate(((0.5, 0.05, 0.62), (0.4, 0.3, 0.6), (0.27, 0.55, 0.45))):
            b.cone(x + 0.06 * ((i + j) % 3 - 1), z + 0.05 * (j - 1), r, y0 * h, hh * h, f4(hexrgb(("#22402c", "#2a4c34", "#1f3a2a")[(i + j) % 3])), n=8)
        app.guard.circle(x, z, 0.45, 0.0, h)


def _railing(ch, pts):
    """The thin railing on the roof."""
    c = f4(RAIL)
    y0, y1 = TOP, TOP + 0.5
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        b = ch.at(ax, az)
        for y in (y1, y0 + 0.28):
            b.obox((ax, y, az), (bx, y, bz), 0.03, 0.03, c)
        n = max(1, int(math.hypot(bx - ax, bz - az) / 0.7))
        for i in range(n + 1):
            x, z = ax + (bx - ax) * i / n, az + (bz - az) * i / n
            b.obox((x, y0 - 0.12, z), (x, y1, z), 0.03, 0.03, c)


# ---------------------------------------------------------------------------------------------- the west end
def _west(app, ch):
    F, t = S1.FIN, S1.WALL_T
    L = Z1 - Z0 + 2 * F
    w = Wall(ch, (X0, Z0 - F), (-1.0, 0.0), 1)                     # s 0 .. L, from its north end
    white, mid = WHITE, L / 2
    _pierced(w, 0.0, F, 0.3, F - 0.12, t)
    _pierced(w, L - F, L, L - F + 0.12, L - 0.3, t)
    w.quad(F, L - F, 0.0, TOP, 0.0, white, "tile")
    # ---- the office: two wide windows, their panes blue or grey
    for k, (a, b) in enumerate(((F + 0.12, mid - 0.14), (mid + 0.14, L - F - 0.12))):
        y0, y1, f = 0.95, 2.55, 0.05
        w.quad(a, b, y0, y1, 0.012, f4(BRONZE))
        rows = ((y0 + f, y0 + 0.32), (y0 + 0.32 + f, y1 - 0.36), (y1 - 0.36 + f, y1 - f))
        n = 6
        for i in range(n):
            p, q = a + f + (b - a - f) * i / n, a + (b - a - f) * (i + 1) / n
            for r, (ya, yb) in enumerate(rows):
                blue = (i * 5 + r * 3 + k * 2) % 7 not in (1, 4)
                w.quad(p, q, ya, yb, 0.03, BLUE if blue else BLUE_GREY, "win_on" if blue and (i + r + k) % 3 else "win_off")
                if not blue and r == 1:                             # (a bar across the plain panes)
                    w.quad(p, q, (ya + yb) / 2 - 0.02, (ya + yb) / 2 + 0.02, 0.036, f4(BRONZE))
    # ---- the yellow sign, lit
    s0, s1, y0, y1 = mid - 0.55, mid + 1.45, 0.62, 1.42
    w.box(s0 - 0.04, s1 + 0.04, y0 - 0.04, y1 + 0.04, 0.0, 0.16, f4(hexrgb("#9a7f20")))
    w.quad(s0, s1, y0, y1, 0.17, f4(YELLOW), "lamp")
    font = cjk_font()
    zones = (zone_of(X0, Z0),)

    def words(text, s, y, size, col, out, fnt=None):
        x, _y, z = w.p(s, 0.0, out)
        app.world_text(text, x, y, z, 90, size, col, zones, fnt)
    c = (s0 + s1) / 2
    if font:
        words("宿 舍 服 務 中 心", c, 1.235, 8.6, INK, 0.185, font)
        words("一 區", c - 0.58, 0.77, 7.2, INK, 0.185, font)
        words("1ST CENTER", c + 0.36, 0.77, 6.4, INK, 0.185)
        for text, y in (("義", 6.55), ("齋", 5.95)):                # the building's own name, in gold
            words(text, F + 0.42, y, 17, GOLD, 0.04, font)
    else:
        words("SERVICE CENTER", c, 1.235, 7.5, INK, 0.185)
        words("1ST CENTER", c, 0.77, 6.4, INK, 0.185)
    words("DORMITORY SERVICE CENTER", c, 1.0, 4.4, INK, 0.185)
    # ---- the bay: bands of white and of windows
    R, top, n = S1.BAY_R, TOP + 0.75, 20
    ang = [-math.pi / 2 + math.pi * i / n for i in range(n + 1)]

    def band(ya, yb, r, col):                                       # (smooth, all round)
        pts, nrm, tris = [], [], []
        for a in ang:
            for y in (ya, yb):
                pts.append(w.p(mid + r * math.sin(a), y, r * math.cos(a)))
                nrm.append((w.u[0] * math.sin(a) + w.n[0] * math.cos(a), 0.0, w.u[1] * math.sin(a) + w.n[1] * math.cos(a)))
        for i in range(n):
            p = 2 * i
            tris += [(p, p + 2, p + 1), (p + 1, p + 2, p + 3)]
        w.at(mid, "tile").smooth(pts, nrm, tris, col)

    def lid(y, r, up, col):
        w.poly([(mid + r * math.sin(a), y, r * math.cos(a)) for a in ang], col, "tile", (0.0, 1.0 if up else -1.0, 0.0))
    bot = S1.GROUND - 0.12
    y = bot
    for k in range(1, S1.FLOORS + 1):
        ya, yb = level(k) + 0.72, level(k) + 1.66
        band(y, ya, R, white)
        lid(ya, R, True, SHADE)
        lid(yb, R, False, SHADE)
        y = yb
        r = R - 0.07                                                # the windows, a little set back: 10 panes
        panes = 10
        for i in range(panes):
            a0, a1 = -math.pi / 2 + math.pi * i / panes, -math.pi / 2 + math.pi * (i + 1) / panes
            am, d = (a0 + a1) / 2, 0.035
            nn = (w.u[0] * math.sin(am) + w.n[0] * math.cos(am), 0.0, w.u[1] * math.sin(am) + w.n[1] * math.cos(am))

            def strip(p, q, col, layer, rr):
                w.poly(((mid + rr * math.sin(p), ya, rr * math.cos(p)), (mid + rr * math.sin(q), ya, rr * math.cos(q)),
                        (mid + rr * math.sin(q), yb, rr * math.cos(q)), (mid + rr * math.sin(p), yb, rr * math.cos(p))), col, layer, nn)
            strip(a0, a1, f4(BRONZE), "solid", r)
            sh = (0.62, 0.78, 0.56, 0.7, 0.6)[(i * 3 + k) % 5]
            on = k == 1 or (k == 3 and i in (6,))
            strip(a0 + d, a1 - d, (sh + 0.2, sh + 0.2, sh + 0.18, 1.0) if on else (sh, sh, sh, 1.0), "win_on" if on else "win_off", r + 0.02)
    band(y, top, R, white)
    lid(top, R, True, tile(ROOF, "white"))
    lid(bot, R, False, SHADE)
    for s in (-1, 1):                                               # (its sides above the roof)
        w.poly(((mid, TOP, -0.01), (mid + s * R, TOP, -0.01), (mid + s * R, top, -0.01), (mid, top, -0.01)), white, "tile",
               (-w.n[0], 0.0, -w.n[1]))


def _fin(ch, s):
    """A folded end of the west wall (s = -1 north, 1 south): the slanting wall back to the block, a slab on every floor."""
    F, B, t = S1.FIN, S1.FOLD, S1.WALL_T
    side = Z0 if s < 0 else Z1
    tip, root = (X0, side + s * F), (X0 + B, side)
    ln = math.hypot(B, F)
    n = (F / ln, s * B / ln)
    w = Wall(ch, root if s < 0 else tip, n, 7 + s)                  # seen from outside: north s 0 = root, south s 0 = tip
    a, b = (ln - 1.35, ln - 0.45) if s < 0 else (0.45, 1.35)
    _pierced(w, 0.0, ln, a, b, t * 0.8)
    for k in range(1, S1.FLOORS + 1):
        for y, up in ((level(k) + 0.1, True), (level(k) - 0.12, False)):
            ch.at(X0, side, "tile").face([(X0 + 0.02, y, side), (tip[0] + 0.02, y, tip[1]), (root[0], y, side)], WHITE if up else SHADE,
                                         (0.0, 1.0 if up else -1.0, 0.0))
    ch.at(X0, side, "tile").face([(X0, TOP, side), (tip[0], TOP, tip[1]), (root[0], TOP, side)], WHITE, (0.0, 1.0, 0.0))


# ---------------------------------------------------------------------------------------------- the north side
def _north(app, ch):
    w = Wall(ch, (X1, Z0), (0.0, -1.0), 2)                          # s 0 .. L, from its east end
    L = S1.WIDTH
    w.quad(0.0, L, 0.0, TOP, 0.0, WHITE, "tile")
    c = X1 - S1.DOOR_X                                              # (the middle of the entrance)
    for k in range(1, S1.FLOORS + 1):                               # over it: wide windows
        y = level(k)
        w.window(c - 1.15, c + 1.15, y + 0.42, y + 1.5, k, cols=4, transom=0.34, frame=BRONZE, always=True if k == 1 else None)
    for j, s in enumerate((1.15, 3.05)):                            # the rooms: a tall window between two small ones
        for k in range(0, S1.FLOORS + 1):
            y = level(k) if k else 0.75
            w.window(s - 0.24, s + 0.24, y + 0.42, y + 1.52, j * 9 + k, cols=2, transom=0.4, frame=BRONZE)
            for m in (-1, 1):
                a, b = sorted((s + m * 0.26, s + m * 0.78))
                w.window(a, b, y + 0.42, y + 0.92, j * 9 + k + 40 + m, cols=2, transom=0.0, frame=BRONZE)
            w.aircon(s - 0.36, y + 0.26, w=0.46, h=0.32, pipe=0)
            w.box(s + 0.3, s + 0.33, y - 0.2, y + 0.4, 0.0, 0.03, f4(PIPE), sides="flr")
    # ---- the entrance: up a few steps, under a canopy; the hall behind the glass is lit
    h0, h1 = 0.42, 2.5
    w.quad(c - 1.0, c + 1.0, h0, h1, 0.01, f4(BRONZE))
    for a, b in ((c - 0.94, c - 0.04), (c + 0.04, c + 0.94)):
        w.glass(a, b, h0 + 0.06, 1.86, 0.025, 0.95, True)
    w.glass(c - 0.94, c + 0.94, 1.94, h1 - 0.06, 0.025, 0.88, True)
    for a, b, ya, yb, col in ((c - 0.9, c - 0.68, h0 + 0.1, 1.3, "#2f9d4f"), (c + 0.14, c + 0.5, 1.35, 1.75, "#d24a8a"),
                              (c + 0.52, c + 0.86, 1.35, 1.75, "#e08a3a"), (c + 0.5, c + 0.8, h0 + 0.2, 1.15, "#5d6468"),
                              (c + 0.55, c + 0.75, 0.92, 1.05, "#7ee08a"), (c - 0.5, c - 0.2, 1.2, 1.6, "#f2efe4")):
        w.quad(a, b, ya, yb, 0.034, f4(hexrgb(col)))                # (posters, a machine: the hall inside)
    w.box(c - 1.3, c + 1.3, 2.62, 2.7, 0.0, 1.15, f4(STEEL))
    for a in (c - 1.25, c, c + 1.22):
        w.box(a, a + 0.05, 2.52, 2.62, 0.0, 1.12, f4(RAIL), sides="flrb")
    w.box(c - 1.27, c - 1.22, 0.0, 2.62, 1.05, 1.1, f4(STEEL), sides="flrk")
    for i in range(3):                                              # the steps, the ramp beside them, the rails
        w.box(c - 0.45, c + 1.0, 0.14 * i, 0.14 * (i + 1), 0.0, 0.72 - 0.22 * i, f4(mix(STONE, (255, 255, 255), 0.08 * i)), sides="ftlr")
    w.poly(((c - 1.15, 0.0, 0.0), (c - 0.5, 0.0, 0.0), (c - 0.5, 0.42, 0.0)), f4(STONE), nrm=w.n3)
    w.poly(((c - 1.0, 0.42, 0.02), (c - 0.5, 0.42, 0.02), (c - 0.5, 0.03, 0.74), (c - 1.0, 0.03, 0.74)), f4(hexrgb("#7a7a78")),
           nrm=(w.n[0] * 0.4, 0.9, w.n[1] * 0.4))
    for a in (c - 1.0, c - 0.48, c + 1.0):
        for y in (0.5, 0.75):
            w.at(a, "solid").obox(w.p(a, 0.42 + y - 0.02, 0.05), w.p(a, y - 0.05, 0.72), 0.03, 0.03, f4(STEEL))
        for o, y in ((0.06, 0.42), (0.4, 0.2), (0.72, 0.0)):
            w.at(a, "solid").obox(w.p(a, y, o), w.p(a, y + 0.72, o), 0.03, 0.03, f4(STEEL))
    font = cjk_font()
    x, _y, z = w.p(c, 0.0, 1.17)
    app.world_text("宿舍服務中心 一區" if font else "SERVICE CENTER 1", x, 2.66, z, 180, 5.2, "#3a2a1a", (zone_of(x, z),), *((font,) if font else ()))


# ---------------------------------------------------------------------------------------------- the south side
def _south(ch):
    w = Wall(ch, (X0, Z1), (0.0, 1.0), 3)                           # s 0 .. L, from its west end
    L = S1.WIDTH
    w.quad(0.0, L, 0.0, TOP, 0.0, WHITE, "tile")
    tx, tz, r = S1.TOWER                                            # the stair tower: round, with a rounded top
    b, n, top = ch.at(tx, tz, "tile"), 22, TOP + 0.55
    pts, nrm, tris = [], [], []
    rings = [(0.0, r), (top - 0.45, r), (top - 0.2, r * 0.93), (top - 0.05, r * 0.72), (top, 0.001)]
    for j, (y, rr) in enumerate(rings):
        up = (0.0, 0.0, 0.45, 0.8, 1.0)[j]
        for i in range(n):
            a = 2 * math.pi * i / n
            k = math.sqrt(max(0.0, 1.0 - up * up))
            pts.append((tx + rr * math.cos(a), y, tz + rr * math.sin(a)))
            nrm.append((math.cos(a) * k, up, math.sin(a) * k))
    for j in range(len(rings) - 1):
        for i in range(n):
            p, q = j * n + i, j * n + (i + 1) % n
            tris += [(p, p + n, q), (q, p + n, q + n)]
    b.smooth(pts, nrm, tris, WHITE)
    c = tx - X0
    for k in range(1, S1.FLOORS + 1):
        y = level(k)
        w.window(c - 1.55, c - 1.0, y + 0.5, y + 1.4, k + 70, frame=DARK)       # between the fin and the tower
        w.aircon(c - 1.6, y + 0.14, w=0.46, h=0.32, pipe=0)
        w.box(c + 1.15, c + 1.35, y + 0.75, y + 0.87, 0.0, 0.012, f4(DARK), sides="f")   # (little vents)
        w.window(c + 1.85, L - 0.35, y + 0.95, y + 1.3, k + 80, cols=6, transom=0.0, frame=DARK)     # long, low windows
    w.window(c + 1.85, L - 0.35, 2.25, 2.55, 90, cols=6, transom=0.0, frame=DARK, always=True)
    for a, d in ((c - 1.6, 0.65), (c + 1.0, 0.8)):                  # the two back doors, a lintel over each
        w.quad(a, a + d, 0.0, 2.05, 0.012, f4(DARK))
        w.box(a - 0.12, a + d + 0.12, 2.1, 2.18, 0.0, 0.3, f4(STONE))
    w.glass(c + 1.1, c + 1.35, 1.2, 1.75, 0.025, 0.8, True)
    w.glass(c + 1.42, c + 1.68, 1.2, 1.75, 0.025, 0.8, True)
    x, _y, z = w.p(c + 2.9, 0.0, 0.2)                               # the lamp on the wall, a white pipe
    ch.at(x, z, "lamp").blob(x, 2.05, z, 0.07, f4((255, 255, 255)))
    w.box(c + 2.85, c + 2.95, 1.75, 1.95, 0.0, 0.12, f4(STONE))
    for p, q in (((c + 2.1, 1.35), (L - 0.6, 1.2)), ((L - 0.6, 1.2), (L - 0.6, 0.75)), ((L - 0.6, 0.75), (L - 0.05, 0.72))):
        w.bar(p[0], p[1], q[0], q[1], 0.03, 0.05, 0.05, f4(PIPE))

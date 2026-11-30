"""Hsin Dorm (新齋, place "dorm") in 3D, after photos of the real one (its plan: nthu/hsin.py).

The front (south): pink tiled towers in cream tiled frames, every window with its air conditioner, curved balconies and
a cream screen with a round hole over the entrance, two splayed wings round a paved courtyard with an oval planter.
The back (north): a cream middle part with four bays of windows over a colonnade, the wavy moulding with the keystone
and the ring, the name 新齋 over the porch, and a tower of windows on either side.

Everything is part of the merged world meshes (meshes.Chunks); the glass is in the layers "win_on" / "win_off" that the
other buildings' windows are in, so it lights up at night.
"""

import math

from nthu import hsin as HS
from nthu.world import BRICK_WAYS, zone_of

from .fonts import cjk_font
from .shaders import TILE
from .util import f4, hexrgb, mix

CREAM, PINK = hexrgb("#f2f0e2"), hexrgb("#c99996")
CREAM_P, DARK_PINK = hexrgb("#dfddcc"), hexrgb("#b98680")     # plain cream (soffits, reveals); beams, balconies
BRICK, OLIVE, CAP = hexrgb("#9c5140"), hexrgb("#bfbca2"), hexrgb("#5d6468")
LEDGE, GREY, DARK = hexrgb("#6f4138"), hexrgb("#83837f"), hexrgb("#2c2624")
FRAME, AC, FAN = hexrgb("#c9ccc8"), hexrgb("#eceae4"), hexrgb("#3c3e40")
PIPE, GRASS, LEAVES = hexrgb("#e6e4da"), hexrgb("#7f9a45"), ("#4f7f3a", "#5f9146", "#3f6f35")
G, FL, FLOORS, TOP = HS.GROUND, HS.FLOOR, HS.FLOORS, HS.TOP
PROUD = 0.14                                                  # how far the cream pilasters stand out
Y_PAVE, Y_PAVE2 = 0.05, 0.06                                  # (over the footpath, Y_FOOT 0.04)


def tile(col, kind):
    """A colour of the "tile" / "paving" layers: the kind of tile in its alpha."""
    return f4(col)[:3] + (TILE[kind],)


def level(k):
    """The height of floor k (1 = the first above the ground floor)."""
    return G + (k - 1) * FL


def lit(*key):
    """Is this window lit at night?  (always the same ones)"""
    h = 7
    for v in key:
        h = (h * 131 + int(v) + 17) & 0xFFFFFFFF
    h = (h * 2654435761) & 0xFFFFFFFF
    return (h >> 8) % 100


class Wall:
    """One wall seen from outside: s metres to the right from its left end o, y up, out = metres towards you."""

    def __init__(self, ch, o, n, key=0):
        self.ch, self.o, self.n, self.u, self.key = ch, o, n, (n[1], -n[0]), key
        self.n3, self.u3 = (n[0], 0.0, n[1]), (n[1], 0.0, -n[0])

    def p(self, s, y, out=0.0):
        return (self.o[0] + self.u[0] * s + self.n[0] * out, y, self.o[1] + self.u[1] * s + self.n[1] * out)

    def at(self, s, layer):
        x, _y, z = self.p(s, 0.0)
        return self.ch.at(x, z, layer)

    def sub(self, s, out=0.0, key=0):
        """The same wall with another left end."""
        x, _y, z = self.p(s, 0.0, out)
        return Wall(self.ch, (x, z), self.n, self.key * 10 + key)

    def poly(self, pts, col, layer="solid", nrm=None):
        self.at(pts[0][0], layer).face([self.p(*q) for q in pts], col, nrm or self.n3)

    def quad(self, s0, s1, y0, y1, out, col, layer="solid"):
        self.poly(((s0, y0, out), (s1, y0, out), (s1, y1, out), (s0, y1, out)), col, layer)

    def box(self, s0, s1, y0, y1, o0, o1, col, layer="solid", sides="ftblr", tcol=None):
        """A box on the wall, from o0 to o1 out of it: its front, top, bottom, left and right."""
        P, b = self.p, self.at((s0 + s1) / 2, layer)
        ux, uz = self.u
        for sd in sides:
            if sd == "f":
                b.face([P(s0, y0, o1), P(s1, y0, o1), P(s1, y1, o1), P(s0, y1, o1)], col, self.n3)
            elif sd in "tb":
                y = y1 if sd == "t" else y0
                b.face([P(s0, y, o0), P(s1, y, o0), P(s1, y, o1), P(s0, y, o1)], (tcol or col) if sd == "t" else col,
                       (0.0, 1.0 if sd == "t" else -1.0, 0.0))
            elif sd == "k":
                b.face([P(s0, y0, o0), P(s1, y0, o0), P(s1, y1, o0), P(s0, y1, o0)], col, (-self.n[0], 0.0, -self.n[1]))
            else:
                s, g = (s0, -1.0) if sd == "l" else (s1, 1.0)
                b.face([P(s, y0, o0), P(s, y0, o1), P(s, y1, o1), P(s, y1, o0)], col, (ux * g, 0.0, uz * g))

    def side(self, s, y0, y1, o0, o1, col, right, layer="tile"):
        """A wall running in from this one at s (the side of a recess), facing right (or left)."""
        g = 1.0 if right else -1.0
        self.poly(((s, y0, o0), (s, y0, o1), (s, y1, o1), (s, y1, o0)), col, layer, (self.u[0] * g, 0.0, self.u[1] * g))

    def flat(self, s0, s1, o0, o1, y, col, up=True, layer="solid"):
        self.poly(((s0, y, o0), (s1, y, o0), (s1, y, o1), (s0, y, o1)), col, layer, (0.0, 1.0 if up else -1.0, 0.0))

    # ---------- parts ----------
    def glass(self, s0, s1, y0, y1, out, shade, on):
        c = (shade, shade, shade * 0.99, 1.0)
        self.quad(s0, s1, y0, y1, out, c, "win_on" if on else "win_off")

    def window(self, s0, s1, y0, y1, seed, cols=2, transom=0.3, out=0.03, always=None):
        """An aluminium window: its frame, a row of low panes over a row of tall ones."""
        on = always if always is not None else lit(self.key, seed, 3) < 45
        self.quad(s0, s1, y0, y1, out - 0.018, f4(FRAME))
        t, w = 0.035, (s1 - s0) / cols
        yt = y1 - (y1 - y0) * transom
        for c in range(cols):
            a, b = s0 + w * c + t * (1.0 if c == 0 else 0.5), s0 + w * (c + 1) - t * (1.0 if c == cols - 1 else 0.5)
            h = lit(self.key, seed, c, 9)
            self.glass(a, b, y0 + t, yt - t / 2, out, 0.60 + 0.22 * (h % 50) / 50.0, on)
            self.glass(a, b, yt + t / 2, y1 - t, out, 0.56, on)
            if h > 40:                                              # (a curtain, half drawn)
                k = a + (b - a) * (0.35 if h % 2 else 0.6)
                self.glass(*((a, k) if c % 2 == 0 else (k, b)), y0 + t, yt - t / 2, out + 0.008, 0.95, on)

    def aircon(self, s, y, w=0.5, h=0.34, pipe=1):
        """An air conditioner's outdoor unit on its bracket, with its white pipe up the wall on the right (1) / left (-1)."""
        o0, o1 = 0.05, 0.32
        self.box(s, s + w, y, y + h, o0, o1, f4(AC))
        cx, cy, r = s + w * 0.36, y + h * 0.5, h * 0.36
        pts = [(cx + r * math.cos(i * math.pi / 6), cy + r * math.sin(i * math.pi / 6), o1 + 0.008) for i in range(12)]
        self.poly(pts, f4(FAN))
        self.quad(s + w * 0.72, s + w * 0.93, y + h * 0.2, y + h * 0.8, o1 + 0.006, f4(hexrgb("#d6d5cf")))
        for k in (0.12, 0.82):
            self.box(s + w * k, s + w * k + 0.03, y - 0.09, y, 0.0, o1 - 0.06, f4(hexrgb("#77736e")), sides="flrb")
        if pipe:
            q = s + w + 0.06 if pipe > 0 else s - 0.09
            self.box(q, q + 0.03, y + 0.1, y + 0.92, 0.0, 0.035, f4(PIPE), sides="flr")
            e = sorted((q, q + 0.16 * pipe))
            self.box(e[0], e[1], y + 0.9, y + 0.925, 0.0, 0.03, f4(PIPE), sides="ft")

    def tower(self, w=HS.TOWER, short_mid=False, ground="pair", top=TOP, seed=0, joints=True, floors=FLOORS):
        """A tower's front, w wide: pink between cream pilasters, two windows a floor, each with its air conditioner.
        short_mid: the middle pilaster ends over the ground floor, which has one wide window (the middle block)."""
        cream, pink = tile(CREAM, "cream"), tile(PINK, "pink")
        pil, mid = 0.4 * w / 3.0, 0.36 * w / 3.0
        self.quad(0.0, w, 0.0, top, 0.0, pink, "tile")
        self.box(0.0, pil, 0.0, top, 0.0, PROUD, cream, "tile", "flr")
        self.box(w - pil, w, 0.0, top, 0.0, PROUD, cream, "tile", "flr")
        head = level(floors) + FL + 0.06
        m0, m1 = (w - mid) / 2, (w + mid) / 2
        self.box(m0, m1, G + 0.12 if short_mid else 0.0, head, 0.0, PROUD, cream, "tile", "flrb")
        self.box(pil, w - pil, head, top, 0.0, PROUD, cream, "tile", "fb")
        self.box(-0.03, w + 0.03, top, top + 0.09, -0.35, PROUD + 0.06, f4(CAP), sides="ftblrk")
        for k in range(1, floors + 1):
            y = level(k)
            if joints:
                for a, b in ((pil, m0), (m1, w - pil)):
                    self.quad(a, b, y - 0.015, y + 0.015, 0.012, f4(mix(PINK, DARK, 0.3)))
                for a, b in ((0.0, pil), (m0, m1), (w - pil, w)):
                    if k % 3 == 1 and not (short_mid and k == 1 and a == m0):
                        self.quad(a, b, y - 0.012, y + 0.012, PROUD + 0.01, f4(mix(CREAM, DARK, 0.3)))
            for i, (a, b) in enumerate(((pil, m0), (m1, w - pil))):
                g = (b - a - 0.74) / 2
                self.window(a + g, b - g, y + 0.46, y + 1.46, seed * 50 + k * 2 + i)
                self.aircon(a + 0.05 if i == 0 else b - 0.55, y + 0.1, pipe=-1 if i == 0 and g > 0.1 else (1 if i else 0))
        if ground == "pair":
            for i, (a, b) in enumerate(((pil, m0), (m1, w - pil))):
                self.window(a + 0.06, b - 0.06, 0.75, 2.2, seed * 50 + 40 + i)
                self.aircon(a + 0.05 if i == 0 else b - 0.55, 0.28, pipe=0)
        elif ground == "wide":
            self.window(pil + 0.16, w - pil - 0.16, 0.85, 2.35, seed * 50 + 40, cols=4, always=True)
        elif ground == "grille":                                    # (the wide barred window of the back)
            self.window(pil + 0.12, w - pil - 0.12, 0.75, 2.4, seed * 50 + 40, cols=4)
            for i in range(1, 12):
                q = pil + 0.12 + (w - 2 * pil - 0.24) * i / 12
                self.box(q - 0.01, q + 0.01, 0.75, 2.4, 0.06, 0.08, f4(GREY), sides="f")
            for i in range(1, 6):
                yy = 0.75 + 1.65 * i / 6
                self.box(pil + 0.12, w - pil - 0.12, yy - 0.01, yy + 0.01, 0.06, 0.085, f4(GREY), sides="f")
            self.aircon(pil + 0.1, 0.22, pipe=0)

    def ring(self, cx, cy, r0, r1, out, col, n=32, depth=0.0, layer="solid"):
        """A flat ring on the wall (with the inside of its hole, `depth` deep)."""
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
            self.poly(((cx + r0 * ca, cy + r0 * sa, out), (cx + r1 * ca, cy + r1 * sa, out),
                       (cx + r1 * cb, cy + r1 * sb, out), (cx + r0 * cb, cy + r0 * sb, out)), col, layer)
            if depth:
                m = (a + b) / 2
                nrm = (-self.u[0] * math.cos(m), -math.sin(m), -self.u[1] * math.cos(m))
                self.poly(((cx + r0 * ca, cy + r0 * sa, out), (cx + r0 * cb, cy + r0 * sb, out),
                           (cx + r0 * cb, cy + r0 * sb, out - depth), (cx + r0 * ca, cy + r0 * sa, out - depth)), col, layer, nrm)

    def disc(self, cx, cy, r, out, col, n=16, layer="solid"):
        self.poly([(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), out) for i in range(n)], col, layer)

    def bar(self, s0, y0, s1, y1, out, w, d, col):
        """A straight piece of moulding on the wall, w wide, standing out d."""
        self.at(s0, "solid").obox(self.p(s0, y0, out + d / 2), self.p(s1, y1, out + d / 2), w, d, col, hint=(-self.u[0] * (y1 - y0), 1.0, -self.u[1] * (y1 - y0)))


def _roof(ch, pts, y, col, layer="solid"):
    cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    ch.at(cx, cz, layer).face([(p[0], y, p[1]) for p in pts], col, (0.0, 1.0, 0.0))


def _bush(b, x, z, r, i=0, y=0.0):
    for k, (dx, dz, s) in enumerate(((0.0, 0.0, 1.0), (0.55, 0.15, 0.75), (-0.5, 0.2, 0.7))):
        b.blob(x + dx * r, y + r * s * 0.7, z + dz * r, r * s, f4(LEAVES[(i + k) % 3]), ry=r * s * 0.85)


def _bike(b, x, z, head, col):
    """A bicycle leaning on the wall, along `head`."""
    fx, fz = math.sin(head), math.cos(head)

    def P(f, y, sd=0.0):
        return (x + fx * f + fz * sd, y, z + fz * f - fx * sd)
    dark = f4(hexrgb("#26262a"))
    for f in (-0.5, 0.5):
        b.tyre(P(f, 0.33), (fx, fz), 0.31, 0.045, dark, n=14, m=4)
    c = f4(hexrgb(col))
    for p, q in (((-0.5, 0.33), (-0.16, 0.78)), ((-0.5, 0.33), (0.0, 0.32)), ((0.0, 0.32), (-0.18, 0.86)),
                 ((0.0, 0.32), (0.34, 0.78)), ((-0.16, 0.76), (0.34, 0.8)), ((0.34, 0.95), (0.5, 0.33))):
        b.obox(P(*p), P(*q), 0.035, 0.035, c)
    b.obox(P(-0.3, 0.9), P(-0.06, 0.9), 0.12, 0.06, dark)
    b.obox(P(0.36, 0.97, -0.24), P(0.36, 0.97, 0.24), 0.03, 0.03, dark)


def build_hsin(app):
    ch = app._chunks
    W = HS.W
    _front(app, ch)
    for s in (1, -1):
        _wing(ch, s)
        _corner(ch, s)
    _back(app, ch)
    _court(app, ch)
    for x0, z0, x1, z1 in HS.SOLID_R:                              # (the camera keeps out of all of it)
        app.guard.box([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0.0, TOP)
    tx, tz = W(*HS.TREE[:2])
    s = HS.TREE[2]
    b = ch.at(tx, tz)
    b.prism(tx, tz, 0.1, 0.0, 2.2, f4((104, 82, 60)), n=6, top=False)
    for k, (dx, dy, dz, r) in enumerate(((0.0, 2.5, 0.0, 0.8), (0.55, 2.2, 0.2, 0.6), (-0.55, 2.3, -0.1, 0.62), (0.1, 3.0, 0.1, 0.55))):
        b.blob(tx + dx * s * 1.3, dy, tz + dz * s, r * s * 1.4, f4(hexrgb(LEAVES[k % 3])), ry=r * s * 1.1)
    app.guard.circle(tx, tz, 0.12, 0.0, 2.2)


# ---------------------------------------------------------------------------------------------- the front, middle block
def _front(app, ch):
    W, H2 = HS.W, HS.HALF
    cream, pink = tile(CREAM, "cream"), tile(PINK, "pink")
    soffit, inner = f4(CREAM_P), f4(mix(PINK, DARK, 0.45))
    R, rw = HS.RECESS, HS.RECESS / 2
    for i, x0 in enumerate((-H2, rw)):
        Wall(ch, W(x0, 0.0), (0.0, 1.0), 3 + i).tower(short_mid=True, ground="wide", seed=i + 1)
        _roof(ch, [W(x0, 0.0), W(x0 + HS.TOWER, 0.0), W(x0 + HS.TOWER, -HS.DEPTH), W(x0, -HS.DEPTH)], TOP, f4(hexrgb("#a9a69c")))
    w = Wall(ch, W(-rw, 0.0), (0.0, 1.0), 9)                        # the recess: s 0 .. R
    back = -1.15
    w.side(0.0, 0.0, TOP, back, PROUD, cream, True)
    w.side(R, 0.0, TOP, back, PROUD, cream, False)
    w.side(0.0, 13.3, TOP, -HS.DEPTH, back, cream, True)            # (over the roofs behind)
    w.side(R, 13.3, TOP, -HS.DEPTH, back, cream, False)
    d0, d1 = rw - HS.PASS_HW, rw + HS.PASS_HW                        # (the way through the hall)
    w.quad(0.0, R, HS.PASS_H, 13.4, back, inner)
    for k in range(1, FLOORS + 1):                                  # the curved balconies
        y = level(k)
        if y > 12.0:
            break
        at, bulge = (-0.3, 0.46) if y > 7.0 else (-0.72, 0.3)         # (behind the screen they stay behind it)
        w.flat(0.0, R, back, at, y - 0.2, f4(mix(CREAM_P, DARK, 0.25)), up=False)
        w.flat(0.0, R, back, at, y + 0.02, f4(GREY))
        arc = [(0.42 + (R - 0.84) * j / 10, at + bulge * math.sin(math.pi * j / 10) ** 0.75) for j in range(11)]
        pts = [(0.0, at), (0.42, at)] + arc[1:-1] + [(R - 0.42, at), (R, at)]
        rail = tile(DARK_PINK, "pink")
        for (s0, o0), (s1, o1) in zip(pts, pts[1:]):
            ds, do = s1 - s0, o1 - o0
            ln = math.hypot(ds, do) or 1.0
            nn = (w.n[0] * ds / ln - w.u[0] * do / ln, 0.0, w.n[1] * ds / ln - w.u[1] * do / ln)
            w.poly(((s0, y - 0.22, o0), (s1, y - 0.22, o1), (s1, y + 0.52, o1), (s0, y + 0.52, o0)), rail, "tile", nn)
        w.poly([(s, y + 0.52, o) for s, o in pts], f4(mix(PINK, (255, 255, 255), 0.1)), nrm=(0.0, 1.0, 0.0))
        w.poly([(s, y - 0.22, o) for s, o in pts], f4(mix(PINK, DARK, 0.4)), nrm=(0.0, -1.0, 0.0))
        for j in range(4):                                          # the corridor's windows behind
            w.window(0.14 + 0.75 * j, 0.79 + 0.75 * j, y + 0.62, y + 1.32, k * 5 + j, cols=2, transom=0.25, out=back + 0.03,
                     always=lit(9, k) < 70)
    # the pink gable with its round window, on top
    g0, g1, gp = 13.05, 13.75, 14.65
    w.poly(((0.0, g0, -0.3), (R, g0, -0.3), (R, g1, -0.3), (R / 2, gp, -0.3), (0.0, g1, -0.3)), pink, "tile")
    w.poly(((0.0, g0, -0.3), (R, g0, -0.3), (R, g0, back), (0.0, g0, back)), soffit, nrm=(0.0, -1.0, 0.0))
    w.ring(R / 2, 13.85, 0.22, 0.3, -0.28, f4(CREAM_P), n=20)
    w.disc(R / 2, 13.85, 0.22, -0.285, (0.75, 0.75, 0.78, 1.0), layer="win_off")
    for a, b in (((0.0, g1), (R / 2, gp)), ((R / 2, gp), (R, g1))):
        w.bar(a[0], a[1] + 0.03, b[0], b[1] + 0.03, -0.34, 0.07, 0.16, f4(CAP))
    w.flat(0.0, R, -1.9, -0.3, g1, f4(hexrgb("#8f8c84")))
    # the cream screen with the round hole
    y0, y1, rise, cy, r = 4.05, 7.0, 0.42, 5.55, 0.93
    so, th = 0.06, 0.4
    n = 40
    edge = []
    for i in range(n):                                              # (from the hole out to the rectangle's edge)
        a = 2 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        kx = (R / 2) / abs(ca) if abs(ca) > 1e-6 else 1e9
        ky = ((y1 - cy) if sa > 0 else (cy - y0)) / abs(sa) if abs(sa) > 1e-6 else 1e9
        k = min(kx, ky)
        edge.append((R / 2 + r * ca, cy + r * sa, R / 2 + k * ca, cy + k * sa))
    for i in range(n):
        a, b = edge[i], edge[(i + 1) % n]
        w.poly(((a[0], a[1], so), (a[2], a[3], so), (b[2], b[3], so), (b[0], b[1], so)), cream, "tile")
    for sx, sy in ((0.0, y0), (R, y0), (0.0, y1), (R, y1)):         # (... and the corners that the fan leaves out)
        i = min(range(n), key=lambda i: abs(math.atan2(sy - cy, sx - R / 2) % (2 * math.pi) - (2 * math.pi * (i + 0.5) / n)))
        a, b = edge[i], edge[(i + 1) % n]
        w.poly(((a[2], a[3], so), (sx, sy, so), (b[2], b[3], so)), cream, "tile")
    arch = [(0.0, y1)] + [(0.35 + (R - 0.7) * j / 12, y1 + 0.14 + rise * math.sin(math.pi * j / 12)) for j in range(13)] + [(R, y1)]
    w.poly([(s, y, so) for s, y in arch], cream, "tile")
    for (s0, ya), (s1, yb) in zip(arch, arch[1:]):
        if s1 - s0 > 1e-6:
            w.poly(((s0, ya, so), (s1, yb, so), (s1, yb, so - th), (s0, ya, so - th)), soffit,
                   nrm=(-w.u[0] * (yb - ya), s1 - s0, -w.u[1] * (yb - ya)))
    w.flat(0.0, R, so - th, so, y0, soffit, up=False)
    w.ring(R / 2, cy, r, r + 0.07, so + 0.03, f4(GREY), n=40, depth=th)
    w.ring(R / 2, cy, r - 0.06, r, so - th + 0.02, f4(GREY), n=40)
    # the entrance: a cream porch in front of the lit glass doors
    for a, b, y0_, y1_ in ((0.0, d0, 0.0, 2.9), (d1, R, 0.0, 2.9), (d0, d1, HS.PASS_H, 2.9)):
        w.quad(a, b, y0_, y1_, back + 0.01, f4(mix(CREAM_P, DARK, 0.2)))
    ph = 2.62
    for a, b in ((0.0, d0), (d1, R)):
        w.box(a, b, 0.0, ph, back, 0.28, cream, "tile", "flr")
    w.box(0.0, R, ph, ph + 0.5, back, 0.28, cream, "tile", "ftblr")
    w.flat(0.0, R, back, 0.28, ph + 0.5, soffit)
    w.flat(0.0, R, back, 0.75, Y_PAVE2, f4(hexrgb("#b9b3a6")), layer="ground")     # the step, flat: you walk over it
    hall = f4(mix(CREAM_P, DARK, 0.12))                              # ---- the hall, between the two sides
    out = HS.DEPTH - 1.25
    w.side(d0, 0.0, HS.PASS_H, -out, back, hall, True, "solid")
    w.side(d1, 0.0, HS.PASS_H, -out, back, hall, False, "solid")
    w.flat(d0, d1, -out, back, HS.PASS_H, f4(hexrgb("#8a5a3c")), up=False)
    w.flat(d0, d1, -out, back, Y_PAVE, tile(hexrgb("#8f5a48"), "red"), layer="paving")


def _doors(w, a, b, y0, y1, out):
    """Glass doors in dark frames, the hall behind them always lit."""
    w.quad(a, b, y0, y1, out, f4(hexrgb("#6a6f72")))
    n = max(2, int(round((b - a) / 0.5)))
    d = (b - a) / n
    for i in range(n):
        w.glass(a + d * i + 0.03, a + d * (i + 1) - 0.03, y0 + 0.1, y1 - 0.5, out + 0.012, 0.92, True)
        w.glass(a + d * i + 0.03, a + d * (i + 1) - 0.03, y1 - 0.45, y1 - 0.05, out + 0.012, 0.8, True)


# ---------------------------------------------------------------------------------------------- a wing, a corner
def _wing_pts(s):
    """P0, P1, Q0, Q1 of the wing s (1 east, -1 west) in the world."""
    return [HS.W(s * p[0], p[1]) for p in (HS.P0, HS.P1, HS.Q0, HS.Q1)]


def _wing(ch, s):
    P0, P1, Q0, Q1 = _wing_pts(s)
    sa, ca = math.sin(HS.ANGLE), math.cos(HS.ANGLE)
    n = (-s * sa, ca)                                               # (towards the courtyard)
    left = P0 if s > 0 else P1
    w = Wall(ch, left, n, 20 + s)
    T, B, L = HS.TOWER, HS.BAY, HS.WING_L
    cream, pink = tile(CREAM, "cream"), tile(DARK_PINK, "pink")
    w.tower(seed=1)
    w.sub(T + B, key=2).tower(seed=2)
    v = w.sub(T, key=5)                                             # the balconies between the towers: 0 .. B
    back = -1.1
    v.side(0.0, 0.0, TOP, back, PROUD, cream, True)
    v.side(B, 0.0, TOP, back, PROUD, cream, False)
    v.side(0.0, 13.8, TOP, -HS.WING_T, back, cream, True)           # (over the roof behind)
    v.side(B, 13.8, TOP, -HS.WING_T, back, cream, False)
    v.quad(0.0, B, 0.0, 13.9, back, f4(mix(PINK, DARK, 0.5)))
    for k in range(1, FLOORS + 2):
        y = level(k)
        v.box(0.0, B, y - 0.16, y + 0.3, -0.42, -0.1, pink, "tile", "ftbk", tcol=f4(mix(PINK, (255, 255, 255), 0.1)))
        if k > FLOORS:
            break
        v.flat(0.0, B, back, -0.42, y - 0.1, f4(mix(CREAM_P, DARK, 0.3)), up=False)
        v.flat(0.0, B, back, -0.42, y, f4(GREY))
        if k < FLOORS:
            v.box(0.0, B, y + 0.1, y + 0.62, back, -0.85, tile(mix(DARK_PINK, DARK, 0.15), "pink"), "tile", "ft")
            on = lit(v.key, k, 1) < 65
            for j in range(3):
                v.window(0.12 + 0.6 * j, 0.68 + 0.6 * j, y + 0.68, y + 1.3, k * 7 + j, transom=0.25, out=back + 0.03, always=on)
            if lit(v.key, k, 2) < 55:                               # (washing on the line)
                for j in range(5):
                    c = ("#30343c", "#5a6a86", "#8a8e94", "#7a3a3a", "#d8d4cc")[(j * 3 + k) % 5]
                    a = 0.25 + 0.32 * j
                    v.box(a, a + 0.2, y + 0.78 - 0.1 * (j % 2), y + 1.16, -0.7, -0.66, f4(hexrgb(c)), sides="fk")
    v.window(0.3, B - 0.3, 0.9, 2.2, 90, cols=3, out=back + 0.03)
    v.box(0.0, B, 0.0, 0.55, -0.75, -0.05, tile(BRICK, "red"), "tile", "ft", tcol=f4(hexrgb("#4a3a2c")))
    for j in range(4):
        x, _y, z = v.p(0.3 + 0.46 * j, 0.0, -0.42)
        _bush(ch.at(x, z), x, z, 0.32, j, y=0.5)
    _roof(ch, [v.p(q, 0, o)[::2] for q, o in ((0.0, -0.42), (B, -0.42), (B, -HS.WING_T), (0.0, -HS.WING_T))], 13.9, f4(hexrgb("#a9a69c")))
    for q in (0.0, T + B):
        _roof(ch, [w.p(a, 0, o)[::2] for a, o in ((q, 0.0), (q + T, 0.0), (q + T, -HS.WING_T), (q, -HS.WING_T))], TOP, f4(hexrgb("#a9a69c")))
    # the end of the wing, plain cream; its back, towards the outside
    end = Wall(ch, P1 if s > 0 else Q1, (s * ca, sa), 30 + s)       # (seen from outside, from the left)
    end.quad(0.0, HS.WING_T, 0.0, TOP, 0.0, cream, "tile")
    for k in range(1, FLOORS + 1, 2):
        end.quad(0.0, HS.WING_T, level(k) - 0.015, level(k) + 0.015, 0.012, f4(mix(CREAM, DARK, 0.3)))
    end.box(-0.03, HS.WING_T, TOP, TOP + 0.09, -0.3, 0.06, f4(CAP), sides="ftblrk")
    inn = Wall(ch, Q0 if s > 0 else P0, (-s * ca, -sa), 33 + s)     # (the other end, over the corner's roof)
    inn.quad(0.0, HS.WING_T, 0.0, TOP, 0.0, cream, "tile")
    bk = Wall(ch, Q1 if s > 0 else Q0, (-n[0], -n[1]), 40 + s)
    bk.tower(seed=3, ground="grille")
    m = bk.sub(T, key=3)
    m.quad(0.0, B, 0.0, TOP, 0.0, tile(PINK, "pink"), "tile")
    m.box(0.0, B, TOP, TOP + 0.09, -0.3, 0.06, f4(CAP), sides="ftblrk")
    for k in range(1, FLOORS + 1):
        y = level(k)
        m.quad(0.0, B, y - 0.015, y + 0.015, 0.012, f4(mix(PINK, DARK, 0.3)))
        m.box(B / 2 - 0.14, B / 2 + 0.14, y + 0.7, y + 0.92, 0.0, 0.02, f4(DARK), sides="f")
    back_in = Wall(ch, m.p(B, 0, -0.2)[::2], n, 50)                 # (the parapet over the balconies' roof, from inside)
    back_in.quad(0.0, B, 13.9, TOP, 0.0, cream, "tile")
    bk.sub(T + B, key=6).tower(seed=4, ground="grille")


def _corner(ch, s):
    """The corner between the middle block and the wing s: olive glass bands, set back; cream on top."""
    W = HS.W
    sa, ca = math.sin(HS.ANGLE), math.cos(HS.ANGLE)
    e = (HS.HALF, -0.95)
    d = (HS.P0[0] + 0.95 * sa, HS.P0[1] - 0.95 * ca)
    ln = math.hypot(d[0] - e[0], d[1] - e[1])
    nx, nz = -(d[1] - e[1]) / ln, (d[0] - e[0]) / ln                # (the normal of e -> d, towards the courtyard)
    o, n = (W(*e), (nx, nz)) if s > 0 else (W(-d[0], d[1]), (-nx, nz))
    w = Wall(ch, o, n, 60 + s)
    cream = tile(CREAM, "cream")
    top = TOP - 0.35
    w.quad(0.0, ln, 0.0, 13.1, 0.0, f4(OLIVE))
    w.quad(0.0, ln, 13.1, top, 0.0, cream, "tile")
    for k in range(1, FLOORS):
        y = level(k)
        w.box(0.0, ln, y - 0.12, y + 0.08, 0.0, 0.03, f4(hexrgb("#a3a087")), sides="ftb")
        if s > 0:                                                   # (the east corner has small windows)
            w.window(0.14, 0.62, y + 0.55, y + 1.25, k, cols=1)
            w.aircon(0.72, y + 0.2, w=0.42, h=0.3, pipe=0)
    tower = Wall(ch, W(s * HS.HALF, 0.0) if s > 0 else W(-HS.HALF, -HS.DEPTH), (s * 1.0, 0.0), 63)   # the tower's side
    tower.quad(0.0, HS.DEPTH, 0.0, TOP, 0.0, cream, "tile")
    pts = [(HS.HALF, -HS.DEPTH), (HS.BACK_HW, -HS.DEPTH), HS.Q0, d, e]
    _roof(ch, [W(s * a, b) for a, b in pts], top, f4(hexrgb("#a9a69c")))
    a, b = W(s * HS.BACK_HW, -HS.DEPTH), W(s * HS.Q0[0], HS.Q0[1])   # (the narrow face behind, to the wing's back)
    f = Wall(ch, b if s > 0 else a, (0.0, 0.0), 0)
    vx, vz = (b[0] - a[0], b[1] - a[1])
    l2 = math.hypot(vx, vz)
    f = Wall(ch, b if s > 0 else a, (s * abs(vz) / l2, -abs(vx) / l2), 64)
    f.quad(0.0, l2, 0.0, top, 0.0, cream, "tile")
    bx, bz = w.p(ln / 2, 0.0, 0.55)[::2]
    for k in range(3):
        _bush(ch.at(bx, bz), bx + s * (0.35 - 0.3 * k), bz + 0.1 * k - 0.1, 0.5 - 0.06 * k, k)


# ---------------------------------------------------------------------------------------------- the back
def _back(app, ch):
    W = HS.W
    cream, pink = tile(CREAM, "cream"), tile(PINK, "pink")
    soffit = f4(CREAM_P)
    hw = HS.BACK_HW
    w = Wall(ch, W(hw, -HS.DEPTH), (0.0, -1.0), 70)                 # s 0 .. 2 hw, from the east end
    TW, ST = 2.6, 0.8
    SW = 2 * hw - 2 * TW - 2 * ST                                   # the cream middle part
    s0 = TW + ST
    w.tower(w=TW, seed=1, ground="grille")
    w.sub(2 * hw - TW, key=1).tower(w=TW, seed=2, ground="grille")
    for q in (TW, 2 * hw - TW - ST):                                # the plain pink strips with their little vents
        v = w.sub(q)
        v.quad(0.0, ST, 0.0, TOP - 0.3, 0.0, pink, "tile")
        v.box(0.0, ST, 0.0, 0.5, 0.0, 0.05, tile(BRICK, "red"), "tile", "ft")
        v.box(0.0, ST, TOP - 0.3, TOP - 0.21, -0.35, 0.05, f4(CAP), sides="ftblrk")
        for k in range(1, FLOORS + 1):
            v.box(0.31, 0.49, level(k) + 0.35, level(k) + 0.53, 0.0, 0.015, f4(DARK), sides="f")
            v.quad(0.0, ST, level(k) - 0.015, level(k) + 0.015, 0.012, f4(mix(PINK, DARK, 0.3)))
    # ---- the middle part: five pilasters, four bays
    m = w.sub(s0, key=4)                                            # s 0 .. SW
    pil = 0.42
    bay = (SW - 5 * pil) / 4
    col_h, head = 3.4, level(FLOORS) + FL + 0.06                   # the colonnade, the top of the bays
    first = 2                                                       # (floor 1 is the plain part with the moulding)
    po = PROUD + 0.04
    m.quad(0.0, SW, level(first), head, -0.1, pink, "tile")
    m.quad(0.0, SW, col_h, level(first), po, cream, "tile")
    m.side(0.0, 0.0, TOP, 0.0, po, cream, False)
    m.side(SW, 0.0, TOP, 0.0, po, cream, True)
    m.flat(0.0, SW, -0.1, po, level(first), soffit)
    for i in range(5):
        a = i * (pil + bay)
        m.box(a, a + pil, level(first), head, -0.1, po, cream, "tile", "flr")
    crown = [(0.0, head), (SW, head), (SW, TOP), (SW * 0.71, TOP), (SW * 0.68, TOP + 0.12), (SW / 2, TOP + 0.62),
             (SW * 0.32, TOP + 0.12), (SW * 0.29, TOP), (0.0, TOP)]
    m.poly([(a, y, po) for a, y in crown], cream, "tile")
    m.flat(0.0, SW, -0.1, po, head, soffit, up=False)
    line = crown[2:]
    for (a, ya), (b, yb) in zip(line, line[1:]):
        m.bar(a, ya + 0.04, b, yb + 0.04, po - 0.3, 0.09, 0.36, f4(CAP))
    inner = Wall(ch, W(-hw + s0, -HS.DEPTH + 0.12), (0.0, 1.0), 71)  # (the parapet from behind, over the roof)
    inner.poly([(a, y, 0.0) for a, y in crown], cream, "tile")
    inner.quad(0.0, SW, 13.3, head, 0.0, cream, "tile")
    m.ring(SW / 2, TOP + 0.08, 0.13, 0.24, po + 0.03, f4(GREY), n=20)
    m.disc(SW / 2, TOP + 0.08, 0.13, po + 0.02, f4(DARK))
    for k in range(first, FLOORS + 1):
        y = level(k)
        for i in range(4):
            a = pil + i * (pil + bay)
            b = a + bay
            m.box(a, b, y + 0.04, y + 0.12, -0.1, 0.3, f4(LEDGE))                  # the ledge, the AC on it, the window
            m.window(a + 0.02, b - 0.02, y + 0.16, y + 0.66, 100 + k * 9 + i, cols=3, transom=0.0, out=-0.06)
            m.sub(a, -0.02).aircon(0.04, y + 0.14, w=0.46, h=0.34, pipe=0)
            m.box(a, b, y + 0.74, y + 0.81, -0.1, 0.16, f4(LEDGE))                 # the shelf, three little vents over it
            m.quad(a, b, y + 0.84, y + 1.16, -0.08, f4(mix(PINK, DARK, 0.25)))
            for j in range(3):
                c = a + bay * (j + 0.5) / 3
                m.quad(c - 0.11, c + 0.11, y + 0.88, y + 1.12, -0.06, (0.22, 0.22, 0.24, 1.0) if lit(k, i, j) > 22 else (0.8, 0.8, 0.8, 1.0),
                       "win_off" if lit(k, i, j) > 22 else "win_on")
            if (k + i) % 2:
                m.box(b - 0.2, b - 0.175, y + 0.4, y + 1.3, -0.1, 0.02, f4(PIPE), sides="flr")
    # ---- the wavy moulding, the keystone and the ring
    mid, ym = SW / 2, 4.08
    wave = [(0.0, ym), (0.62, ym)], [(0.85, ym)] + [(0.85 + (mid - 0.25 - 0.85) * j / 12,
            ym + 0.42 * (0.5 - 0.5 * math.cos(math.pi * j / 12))) for j in range(13)]
    for part in wave:
        for (a, ya), (b, yb) in zip(part, part[1:]):
            if b - a > 1e-6:
                m.bar(a, ya, b, yb, po, 0.1, 0.09, f4(GREY))
                m.bar(SW - a, ya, SW - b, yb, po, 0.1, 0.09, f4(GREY))
    for a in (0.735, SW - 0.735):                                   # (the little brackets under its ends)
        m.box(a - 0.05, a + 0.05, ym - 0.34, ym + 0.05, po, po + 0.07, f4(GREY))
        m.box(a - 0.2, a + 0.2, ym - 0.38, ym - 0.28, po, po + 0.09, f4(GREY))
    m.ring(mid, 3.96, 0.28, 0.4, po + 0.07, f4(mix(GREY, (255, 255, 255), 0.1)), n=32)
    pts = tuple((mid + a, y, po + 0.16) for a, y in ((-0.17, 3.96), (0.17, 3.96), (0.3, 4.68), (-0.3, 4.68)))
    m.poly(pts, f4(hexrgb("#74736f")))
    for q, r in zip(pts, pts[1:] + pts[:1]):
        m.poly((q, r, (r[0], r[1], po), (q[0], q[1], po)), f4(hexrgb("#66655f")),
               nrm=(m.u[0] * (r[1] - q[1]), -(r[0] - q[0]), m.u[1] * (r[1] - q[1])))
    # ---- the colonnade, the hall behind it
    deep = -1.25
    d0, d1 = SW / 2 - HS.PASS_HW, SW / 2 + HS.PASS_HW                # (the way through)
    for a, b, y in ((0.0, d0, 0.0), (d1, SW, 0.0), (d0, d1, HS.PASS_H)):
        m.quad(a, b, y, col_h, deep, f4(mix(CREAM_P, DARK, 0.12)))
    m.side(0.0, 0.0, col_h, deep, 0.0, f4(mix(CREAM_P, DARK, 0.2)), True, "solid")
    m.side(SW, 0.0, col_h, deep, 0.0, f4(mix(CREAM_P, DARK, 0.2)), False, "solid")
    m.flat(0.0, SW, deep, po, col_h, f4(hexrgb("#6a4632")), up=False)
    m.flat(0.0, SW, deep, 0.0, Y_PAVE, tile(hexrgb("#8f5a48"), "red"), layer="paving")
    for j in range(22):                                             # (the wooden slats of its ceiling)
        a = SW * (j + 0.5) / 22
        m.box(a - 0.04, a + 0.04, col_h - 0.06, col_h, deep, 0.0, f4(hexrgb("#8a5a3c")), sides="b")
    for i in range(5):
        a = i * (pil + bay)
        if i == 2:                                                  # (the middle one only over the porch)
            m.box(a, a + pil, 2.7, col_h, -0.3, po, cream, "tile", "flrk")
        else:
            m.box(a, a + pil, 0.0, col_h, -0.3, po, cream, "tile", "flrk")
    for i in range(4):
        a = pil + i * (pil + bay)
        m.box(a - 0.06, a + bay + 0.06, col_h - 0.02, col_h + 0.12, 0.0, po + 0.07, f4(GREY))      # the grey lintels
    p0, p1, ph = d0 - 0.32, d1 + 0.32, 2.55                          # the porch
    for a, b in ((p0, d0), (d1, p1)):
        m.box(a, b, 0.0, ph, -0.55, 0.42, cream, "tile", "flrk")
    m.box(p0, p1, ph, ph + 0.36, -0.55, 0.42, cream, "tile", "ftblrk")
    m.flat(p0, p1, -0.55, 0.42, ph + 0.36, soffit)
    for a, b in ((pil, pil + bay), (SW - pil - bay, SW - pil)):     # the brick walls in the outer bays
        m.box(a, b, 0.0, 0.55, -0.15, 0.1, tile(BRICK, "red"), "tile", "ft")
    _doors(m, pil + 0.12, d0 - 0.12, 0.05, 2.15, deep + 0.03)       # inside: glass doors, windows, a vending machine
    for a, b in ((pil + 0.1, d0 - 0.1), (d1 + 0.1, SW - pil - 0.1)):
        m.window(a, b, 2.35, 3.0, 300 + int(a * 10), cols=3, transom=0.0, out=deep + 0.03, always=True)
    q = SW - pil - bay + 0.2
    m.box(q, q + 0.7, 0.03, 1.75, deep, deep + 0.5, f4(hexrgb("#e9edf0")))
    m.quad(q + 0.06, q + 0.64, 1.45, 1.7, deep + 0.51, f4(hexrgb("#2f6fb8")))
    m.glass(q + 0.08, q + 0.62, 0.55, 1.38, deep + 0.51, 0.95, True)
    for r in range(3):
        for c in range(5):
            m.quad(q + 0.12 + 0.1 * c, q + 0.18 + 0.1 * c, 0.62 + 0.26 * r, 0.8 + 0.26 * r, deep + 0.52,
                   f4(hexrgb(("#c0392b", "#2e8b57", "#e0a030", "#3a6ab0", "#8a4fa0")[(r * 2 + c) % 5])))
    for a in (pil + bay + pil / 2, SW - pil - bay - pil / 2):       # the round lamps on the columns
        x, _y, z = m.p(a, 0.0, po + 0.1)
        ch.at(x, z, "lamp").blob(x, 1.95, z, 0.085, f4((255, 255, 255)))
    m.flat(pil + bay * 0.5, SW - pil - bay * 0.5, 0.0, 0.95, Y_PAVE2, f4(hexrgb("#9a968e")), layer="ground")   # the step, flat
    font = cjk_font()
    for text, y, o, size in (("新", 3.16, po + 0.03, 15), ("齋", ph + 0.18, 0.46, 15)):
        if font:
            x, _y, z = m.p(mid, 0.0, o)
            app.world_text(text, x, y, z, 180, size, "#2e3136", (zone_of(x, z),), font)
    _roof(ch, [W(a, b) for a, b in ((-HS.RECESS / 2, -1.15), (HS.RECESS / 2, -1.15), (HS.RECESS / 2, -HS.DEPTH + 0.12),
                                   (-HS.RECESS / 2, -HS.DEPTH + 0.12))], 14.4, f4(hexrgb("#a9a69c")))
    top = Wall(ch, W(-HS.RECESS / 2, -1.15), (0.0, 1.0), 72)
    top.quad(0.0, HS.RECESS, 13.4, 14.4, 0.0, cream, "tile")


# ---------------------------------------------------------------------------------------------- the ground
def _court(app, ch):
    W = HS.W
    pave = tile(hexrgb("#a5655a"), "paving")

    def flat(pts, y, col, layer="paving"):
        cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        ch.at(*W(cx, cz), layer).face([(W(*p)[0], y, W(*p)[1]) for p in pts], col, (0.0, 1.0, 0.0))
    far = 6.2                                                       # (where the paving ends, before the lawn)
    x0, x1 = HS.P0[0], HS.P1[0]
    for s in (1, -1):
        flat([(0.0, -1.1), (s * x0, -1.1), (s * x0, HS.P0[1]), (s * x1, HS.P1[1]), (s * x1, far), (0.0, far)], Y_PAVE, pave)
        # the planter: the outer wall, the grass, the inner wall
    walls = (HS.OVAL_R, (HS.OVAL_R[0] - 0.3, HS.OVAL_R[1] - 0.26)), ((HS.OVAL_IN[0] + 0.22, HS.OVAL_IN[1] + 0.2), HS.OVAL_IN)
    red, cap = tile(BRICK, "red"), tile(hexrgb("#a85c48"), "red")
    for (ro, ri), h in zip(walls, (0.52, 0.36)):
        for outer, inner in zip(HS.oval(*ro), HS.oval(*ri)):
            for i in range(len(outer) - 1):
                a, b, c, d = outer[i], outer[i + 1], inner[i + 1], inner[i]
                flat([a, b, c, d], h, cap, "tile")
                for (p, q), g in (((a, b), 1.0), ((d, c), -1.0)):
                    mx, mz = (p[0] + q[0]) / 2 - HS.OVAL[0], (p[1] + q[1]) / 2 - HS.OVAL[1]
                    nx, nz = -(q[1] - p[1]), q[0] - p[0]
                    ln = math.hypot(nx, nz) or 1.0
                    if (nx * mx + nz * mz) * g < 0:
                        nx, nz = -nx, -nz
                    (px, pz), (qx, qz) = W(*p), W(*q)
                    ch.at(px, pz, "tile").face([(px, 0.0, pz), (qx, 0.0, qz), (qx, h, qz), (px, h, pz)], red, (nx / ln, 0.0, nz / ln))
            for e in (0, -1):                                       # (the ends, at the opening)
                (px, pz), (qx, qz) = W(*outer[e]), W(*inner[e])
                g = -1.0 if outer[e][0] > 0 else 1.0
                ch.at(px, pz, "tile").face([(px, 0.0, pz), (qx, 0.0, qz), (qx, h, qz), (px, h, pz)], red, (g, 0.0, 0.0))
    for outer, inner in zip(HS.oval(*walls[0][1]), HS.oval(*walls[1][0])):
        for i in range(len(outer) - 1):
            flat([outer[i], outer[i + 1], inner[i + 1], inner[i]], 0.4, f4(GRASS), "ground")
        for e in (0, -1):
            (px, pz), (qx, qz) = W(*outer[e]), W(*inner[e])
            g = -1.0 if outer[e][0] > 0 else 1.0
            ch.at(px, pz, "tile").face([(px, 0.0, pz), (qx, 0.0, qz), (qx, 0.44, qz), (px, 0.44, pz)], red, (g, 0.0, 0.0))
    for s in (1, -1):                                               # (the round white lamps on it)
        for a in (0.62, 1.0):
            lx, lz = HS.OVAL[0] + s * (HS.OVAL_R[0] + 0.05) * math.sin(math.pi * a * 0.82), HS.OVAL[1] - (HS.OVAL_R[1] + 0.05) * math.cos(math.pi * a * 0.82)
            x, z = W(lx, lz)
            ch.at(x, z, "lamp").blob(x, 0.3, z, 0.1, f4((255, 255, 255)))
    for k, (lx, lz) in enumerate(((1.95, 0.55), (-2.0, 0.5), (-2.75, 0.55))):      # bushes by the entrance
        x, z = W(lx, lz)
        _bush(ch.at(x, z), x, z, 0.36, k)
    sa, ca = math.sin(HS.ANGLE), math.cos(HS.ANGLE)                 # the bikes along the wings, a low white rack
    for s in (1, -1):
        P0, P1, _q0, _q1 = _wing_pts(s)
        ux, uz = (P1[0] - P0[0]) / HS.WING_L, (P1[1] - P0[1]) / HS.WING_L
        nx, nz = -s * sa, ca
        head = math.atan2(nx, nz)
        for k, (t, col) in enumerate(((2.5, "#2a3a5a"), (3.05, "#7a2a2a"), (3.6, "#3a3a3e"), (5.7, "#2f5a44"), (6.25, "#8a8e94"), (6.85, "#26262a"))):
            if s < 0 and k in (2, 4):
                continue
            x, z = P0[0] + ux * t + nx * 0.85, P0[1] + uz * t + nz * 0.85
            _bike(ch.at(x, z), x, z, head + 0.35 * (1 if k % 2 else -0.4) + math.pi, col)
            app.guard.circle(x, z, 0.4, 0.0, 1.05)
        for t0, t1 in ((0.2, 3.6), (5.1, 7.6)):
            a = (P0[0] + ux * t0 + nx * 0.28, 0.12, P0[1] + uz * t0 + nz * 0.28)
            b = (P0[0] + ux * t1 + nx * 0.28, 0.12, P0[1] + uz * t1 + nz * 0.28)
            ch.at(a[0], a[2]).obox(a, b, 0.05, 0.05, f4((230, 230, 226)))
    x0, z0, x1, z1, hh = HS.HEDGE
    n = 30
    for i in range(n):                                              # (clipped, but not quite even)
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        ch.at(a, z0).box((a + b) / 2, (z0 + z1) / 2 + 0.05 * (i % 3), b - a, z1 - z0, hh + 0.08 * ((i * 7) % 4), f4(hexrgb(LEAVES[(i * 5) % 3])))
    # the back: the paved yard by the road; the brick paths over there, down to XCB
    ch.at(HS.YARD[0], HS.YARD[1], "paving").rect(HS.YARD, Y_PAVE, pave)
    stone = f4(hexrgb("#c9c2b2"))                                   # (a pale border along the paths)
    for x0, z0, x1, z1 in BRICK_WAYS:
        ch.at((x0 + x1) / 2, (z0 + z1) / 2, "paving").rect((x0, z0, x1, z1), Y_PAVE, pave)
        for r in (((x0, z0, x0 + 0.2, z1), (x1 - 0.2, z0, x1, z1)) if z1 - z0 > x1 - x0 else ((x0, z0, x1, z0 + 0.2), (x0, z1 - 0.2, x1, z1))):
            ch.at((x0 + x1) / 2, (z0 + z1) / 2, "ground").rect(r, Y_PAVE2, stone)

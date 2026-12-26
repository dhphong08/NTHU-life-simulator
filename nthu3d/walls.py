"""Walls for the buildings that are modelled after photos (hsin.py, service1.py): shapes given along a wall, and the parts
they have in common - windows, air conditioners, rings.  All of it is part of the merged world meshes (meshes.Chunks);
the glass is in the layers "win_on" / "win_off" of the other buildings' windows, so it lights up at night.
"""

import math

from .shaders import TILE
from .util import f4, hexrgb

FRAME, AC, FAN, PIPE = hexrgb("#c9ccc8"), hexrgb("#eceae4"), hexrgb("#3c3e40"), hexrgb("#e6e4da")


def tile(col, kind):
    """A colour of the "tile" / "paving" layers: the kind of tile in its alpha."""
    return f4(col)[:3] + (TILE[kind],)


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
        return type(self)(self.ch, (x, z), self.n, self.key * 10 + key)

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

    def window(self, s0, s1, y0, y1, seed, cols=2, transom=0.3, out=0.03, always=None, frame=FRAME):
        """An aluminium window: its frame, a row of low panes over a row of tall ones (transom 0: the tall ones only)."""
        on = always if always is not None else lit(self.key, seed, 3) < 45
        self.quad(s0, s1, y0, y1, out - 0.018, f4(frame))
        t, w = 0.035, (s1 - s0) / cols
        yt = y1 - (y1 - y0) * transom
        ym = yt - t / 2 if transom > 0.0 else y1 - t               # (the top of the tall ones)
        for c in range(cols):
            a, b = s0 + w * c + t * (1.0 if c == 0 else 0.5), s0 + w * (c + 1) - t * (1.0 if c == cols - 1 else 0.5)
            h = lit(self.key, seed, c, 9)
            self.glass(a, b, y0 + t, ym, out, 0.60 + 0.22 * (h % 50) / 50.0, on)
            if transom > 0.0:
                self.glass(a, b, yt + t / 2, y1 - t, out, 0.56, on)
            if h > 40:                                              # (a curtain, half drawn)
                k = a + (b - a) * (0.35 if h % 2 else 0.6)
                self.glass(*((a, k) if c % 2 == 0 else (k, b)), y0 + t, ym, out + 0.008, 0.95, on)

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
            self.box(e[0], e[1], y + 0.9, y + 0.925, 0.0, 0.036, f4(PIPE), sides="ft")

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


def wbox(ch, x0, x1, y0, y1, z0, z1, col, layer="solid"):
    """An upright box in world coordinates, x0..x1, y0..y1, z0..z1 (col: rgb 0-255 or rgba floats)."""
    ch.at((x0 + x1) / 2, (z0 + z1) / 2, layer).box((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, y1 - y0,
                                                    f4(col) if len(col) == 3 else col, y0=y0)


def wbar(ch, a, b, w, col, layer="solid"):
    """A square bar w thick from a to b (world points; col rgb 0-255): rails, posts, pipes."""
    ch.at(a[0], a[2], layer).obox(a, b, w, w, f4(col))


def roof(ch, pts, y, col, layer="solid"):
    cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    ch.at(cx, cz, layer).face([(p[0], y, p[1]) for p in pts], col, (0.0, 1.0, 0.0))


# ---------------------------------------------------------------------------------------------- walls that are not straight
def along(pts, step):
    """The polyline pts cut into pieces about `step` long."""
    ln = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    total = sum(ln)
    n = max(1, int(round(total / step)))
    out, i, done = [], 0, 0.0
    for j in range(n + 1):
        s = total * j / n
        while i < len(ln) - 1 and s > done + ln[i]:
            done += ln[i]
            i += 1
        t = 0.0 if ln[i] == 0 else min(1.0, (s - done) / ln[i])
        out.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t))
    return out


def faces(ch, pts, key=0):
    """(wall, its length) of every piece of a polyline, given from left to right as seen from outside."""
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        dx, dz = q[0] - p[0], q[1] - p[1]
        ln = math.hypot(dx, dz)
        if ln > 1e-6:
            yield Wall(ch, p, (-dz / ln, dx / ln), key * 100 + i), ln


def moved(pts, d):
    """The polyline pts moved d metres out of the wall that it gives, its pieces still meeting at every corner."""
    n = []
    for a, b in zip(pts, pts[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz)
        n.append((-dz / ln, dx / ln) if ln > 1e-6 else n[-1] if n else (0.0, 0.0))
    ring = math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-6      # (it ends where it began)
    out = []
    for i, (x, z) in enumerate(pts):
        a = n[i - 1] if i or ring else n[0]
        b = n[i] if i < len(n) else n[0] if ring else n[-1]
        k = d / max(0.3, 1.0 + a[0] * b[0] + a[1] * b[1])
        out.append((x + (a[0] + b[0]) * k, z + (a[1] + b[1]) * k))
    return out


def band(ch, pts, y0, y1, col, layer="tile", out=0.0):
    """A strip of wall along a polyline."""
    for w, ln in faces(ch, moved(pts, out) if out else pts):
        w.quad(0.0, ln, y0, y1, 0.0, col, layer)


def glazing(ch, pts, y0, y1, rows=((0.0, 1.0),), tint=(1.0, 1.0, 1.0), key=0, share=40, frame=FRAME, out=0.02, always=None, t=0.03):
    """Windows along a polyline, one pane a piece and row (rows: from ... to, as shares of the height)."""
    band(ch, pts, y0, y1, f4(frame), "solid", out - 0.012)
    for i, (w, ln) in enumerate(faces(ch, pts, key)):
        on = always if always is not None else lit(key, i // 2, 5) < share
        tr, tg, tb = (0.5 + c / 2 for c in tint) if on and tint[0] > 0.4 else tint      # (a lit room: hardly tinted)
        for r, (a, b) in enumerate(rows):
            k = 0.7 + 0.3 * (lit(key, i, r, 3) % 50) / 50.0
            w.quad(t / 2, ln - t / 2, y0 + (y1 - y0) * a + t / 2, y0 + (y1 - y0) * b - t / 2, out,
                   (tr * k, tg * k, tb * k, 1.0), "win_on" if on else "win_off")


def shelf(ch, a, b, y, col, up, layer="solid"):
    """The flat strip between two polylines of as many points."""
    for p, q, r, s in zip(a, a[1:], b[1:], b):
        ch.at(p[0], p[1], layer).face([(p[0], y, p[1]), (q[0], y, q[1]), (r[0], y, r[1]), (s[0], y, s[1])], col,
                                      (0.0, 1.0 if up else -1.0, 0.0))


def railing(ch, pts, y, h, col, step=0.6, w=0.03):
    """A thin railing along a polyline."""
    for a, b in zip(pts, pts[1:]):
        m = ch.at(a[0], a[1])
        m.obox((a[0], y + h, a[1]), (b[0], y + h, b[1]), w, w, col)
        m.obox((a[0], y + h * 0.55, a[1]), (b[0], y + h * 0.55, b[1]), w * 0.8, w * 0.8, col)
    for x, z in along(pts, step):
        ch.at(x, z).obox((x, y - 0.05, z), (x, y + h, z), w, w, col)


def arc(cx, cz, rx, rz, a0, a1, n):
    """n pieces of an ellipse from angle a0 to a1 (0 = east, pi / 2 = south)."""
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cz + rz * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]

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
        """An aluminium window: its frame, a row of low panes over a row of tall ones."""
        on = always if always is not None else lit(self.key, seed, 3) < 45
        self.quad(s0, s1, y0, y1, out - 0.018, f4(frame))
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


def roof(ch, pts, y, col, layer="solid"):
    cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    ch.at(cx, cz, layer).face([(p[0], y, p[1]) for p in pts], col, (0.0, 1.0, 0.0))

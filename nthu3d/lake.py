"""Cheng Kung Lake in 3D, after photos of the real one (its plan: nthu/lake.py).  The water and its stone edge are
drawn with the ground (render_world); here: the island - a stone rim, lawn, a paved middle, three leafy trees, the
hexagonal pavilion (dark posts, a dark roof that is white under its eaves, stone stools round a stone table) - the
wooden bridge to it, the boardwalk with its light gold railings, the stone tables on pebbles, the landing stage on its
white floats, the rocks and the bollard lamps.
"""

import math

from nthu import lake as LK

from .util import f4, hexrgb
from .walls import wbar, wbox

UP = (0.0, 1.0, 0.0)
LAWN = f4(hexrgb("#69b068"))
PAVE = f4(hexrgb("#9b958a"))
POST = hexrgb("#6b4330")
PLANK = (f4(hexrgb("#8d6646")), f4(hexrgb("#7f5a3e")))
GOLD = hexrgb("#cdb98a")
STONE = f4(hexrgb("#8f8a80"))
STONE_L = f4(hexrgb("#a8a398"))
GLOW = f4((255, 246, 220))
Y_ISLE = 0.078                     # (over the water, Y_LAKE 0.065, and the ripples, 0.075)


def build_lake(app):
    ch = app._chunks
    _island(app, ch)
    _gazebo(app, ch)
    _bridge(ch)
    _boardwalk(ch)
    for x, z in LK.TABLES:
        _table(ch, x, z)
    _dock(ch)
    for i, a in enumerate(LK.ROCKS):                                     # rocks along the east shore
        x, z = LK.edge_pt(a, 0.2)
        r = 0.17 + 0.07 * ((i * 7) % 3)
        ch.at(x, z).blob(x, 0.07, z, r, STONE if i % 2 else STONE_L, ry=r * 0.55)
    for a in LK.BOLLARDS:                                                # bollard lamps at the water
        x, z = LK.edge_pt(a, 0.15)
        wbox(ch, x - 0.045, x + 0.045, 0.0, 0.42, z - 0.045, z + 0.045, f4(hexrgb("#2a2c2e")))
        ch.at(x, z, "lamp").box(x, z, 0.075, 0.075, 0.07, GLOW, y0=0.42)
        wbox(ch, x - 0.055, x + 0.055, 0.49, 0.52, z - 0.055, z + 0.055, f4(hexrgb("#2a2c2e")))


def _ellipse_pts(cx, cz, rx, rz, n=40):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cz + rz * math.sin(2 * math.pi * i / n)) for i in range(n)]


# ------------------------------------------------------------------------------------------------ the island
def _island(app, ch):
    (cx, cz), (rx, rz) = LK.ISLE_C, LK.ISLE_R
    g = ch.at(cx, cz, "ground")
    g.ground(_ellipse_pts(cx, cz, rx + 0.14, rz + 0.14), Y_ISLE - 0.002, STONE_L)       # its rim of stones
    g.ground(_ellipse_pts(cx, cz, rx, rz), Y_ISLE, LAWN)
    gx, gz = LK.GAZEBO[:2]
    g.ground(_ellipse_pts(gx, gz - 0.15, *LK.PAVED_R), Y_ISLE + 0.002, PAVE)          # the paved middle, a way to the bridge
    x0, _z0, x1, z1 = LK.BRIDGE
    g.rect((x0, LK.BRIDGE_DECK[1] - 0.3, x1, gz - 1.6), Y_ISLE + 0.002, PAVE)
    for i in range(14):                                                  # stones round its edge
        a = 2 * math.pi * (i + 0.3) / 14
        if abs(math.sin(a) + 1.0) < 0.12:                                # (not where the bridge comes in)
            continue
        x, z = cx + (rx + 0.05) * math.cos(a), cz + (rz + 0.05) * math.sin(a)
        r = 0.16 + 0.05 * (i % 3)
        ch.at(x, z).blob(x, Y_ISLE, z, r, STONE if i % 2 else STONE_L, ry=r * 0.5)
    for x, z, s in LK.ISLE_TREES:
        ch.at(x, z).prism(x, z, 0.11 + 0.03 * s, Y_ISLE, 2.75, f4(hexrgb("#6a4e3a")), n=6)
        m = ch.at(x, z)
        for dx, dy, dz, r, col in ((0.0, 3.45, 0.0, 1.05, "#4f7f3e"), (0.55, 3.2, 0.35, 0.78, "#5b8c47"),
                                   (-0.5, 3.25, -0.38, 0.74, "#46733a")):
            m.blob(x + dx * s, dy, z + dz * s, r * s, f4(hexrgb(col)), ry=r * s * 0.72)
        app.guard.circle(x, z, 0.12, 0.0, 2.6)                           # (its trunk: solid for the student only)


def _gazebo(app, ch):
    """The hexagonal pavilion: a stone floor, six dark posts with beams over them, a roof dark above and white
    under its eaves, a knob on top; inside, a stone table and stools."""
    gx, gz, pr, h = LK.GAZEBO
    hexa = [(gx + math.cos(k * math.pi / 3), gz + math.sin(k * math.pi / 3)) for k in range(6)]

    def ring(r):
        return [(gx + (x - gx) * r, gz + (z - gz) * r) for x, z in hexa]
    m = ch.at(gx, gz)
    fl, y0 = ring(1.75), Y_ISLE + 0.08
    m.face([(x, y0, z) for x, z in fl], STONE_L, UP)
    for (ax, az), (bx, bz) in zip(fl, fl[1:] + fl[:1]):
        nx, nz = (ax + bx) / 2 - gx, (az + bz) / 2 - gz
        k = math.hypot(nx, nz)
        m.face([(ax, Y_ISLE - 0.01, az), (bx, Y_ISLE - 0.01, bz), (bx, y0, bz), (ax, y0, az)], STONE, (nx / k, 0.0, nz / k))
    posts = ring(pr)
    for x, z in posts:
        wbox(ch, x - 0.07, x + 0.07, y0, h, z - 0.07, z + 0.07, f4(POST))
        app.guard.circle(x, z, 0.09, 0.0, h)                             # (solid for the student only, camguard.py)
    for a, b in zip(posts, posts[1:] + posts[:1]):
        wbar(ch, (a[0], h - 0.09, a[1]), (b[0], h - 0.09, b[1]), 0.15, POST)
    eave, ye, apex = ring(1.9), h - 0.04, (gx, h + 1.05, gz)
    for (ax, az), (bx, bz) in zip(eave, eave[1:] + eave[:1]):              # the roof
        P, Q = (ax, ye, az), (bx, ye, bz)
        ux, uy, uz = Q[0] - P[0], 0.0, Q[2] - P[2]
        vx, vy, vz = apex[0] - P[0], apex[1] - P[1], apex[2] - P[2]
        nn = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
        if nn[1] < 0:
            nn = (-nn[0], -nn[1], -nn[2])
        k = math.sqrt(sum(c * c for c in nn))
        m.face([P, Q, apex], f4(hexrgb("#4d4945")), (nn[0] / k, nn[1] / k, nn[2] / k))
        nx, nz = (ax + bx) / 2 - gx, (az + bz) / 2 - gz
        k = math.hypot(nx, nz)
        m.face([(ax, ye - 0.09, az), (bx, ye - 0.09, bz), (bx, ye, bz), (ax, ye, az)], f4(hexrgb("#3e3a37")),
               (nx / k, 0.0, nz / k))
    m.face([(x, ye - 0.09, z) for x, z in eave], f4(hexrgb("#ebe6da")), (0.0, -1.0, 0.0))     # (white under the eaves)
    m.prism(gx, gz, 0.05, apex[1] - 0.05, 0.25, f4(hexrgb("#3e3a37")), n=6)
    m.blob(gx, apex[1] + 0.25, gz, 0.08, f4(hexrgb("#3e3a37")))
    m.prism(gx, gz, 0.17, y0, 0.52, STONE, n=10)                          # the table, the stools
    _slab(m, gx, gz, 0.5, 0.5, y0 + 0.52, y0 + 0.62, STONE_L)
    for k in (1, 3, 5):
        a = k * math.pi / 3 + math.pi / 6
        m.prism(gx + 0.95 * math.cos(a), gz + 0.95 * math.sin(a), 0.17, y0, 0.4, STONE, n=8)


def _slab(m, x, z, rx, rz, y0, y1, col, n=16):
    """A flat round stone, rx by rz, from y0 to y1."""
    pts = _ellipse_pts(x, z, rx, rz, n)
    m.face([(px, y1, pz) for px, pz in pts], col, UP)
    for (ax, az), (bx, bz) in zip(pts, pts[1:] + pts[:1]):
        nx, nz = (ax + bx) / 2 - x, (az + bz) / 2 - z
        k = math.hypot(nx, nz)
        m.face([(ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az)], col, (nx / k, 0.0, nz / k))


# ------------------------------------------------------------------------------------------------ the bridge
def _bridge(ch):
    """Planks across, a dark beam along each side, brown wooden posts and rails."""
    x0, _z0, x1, _z1 = LK.BRIDGE
    za, zb = LK.BRIDGE_DECK
    n = int(round((zb - za) / 0.25))
    for i in range(n):
        z = za + (zb - za) * i / n
        wbox(ch, x0, x1, 0.06, 0.09, z, z + (zb - za) / n - 0.012, PLANK[i % 2])
    for x in (x0, x1 - 0.08):
        wbox(ch, x, x + 0.08, 0.03, 0.1, za - 0.1, zb + 0.1, f4(hexrgb("#5a3c2a")))
    np_ = 6
    for x in (x0 + 0.05, x1 - 0.05):
        pts = [(x, za + 0.05 + (zb - za - 0.1) * i / (np_ - 1)) for i in range(np_)]
        for i, (px, pz) in enumerate(pts):
            top = 1.15 if i in (0, np_ - 1) else 0.95
            wbox(ch, px - 0.055, px + 0.055, 0.09, top, pz - 0.055, pz + 0.055, f4(POST))
            if i in (0, np_ - 1):
                wbox(ch, px - 0.075, px + 0.075, top, top + 0.05, pz - 0.075, pz + 0.075, f4(hexrgb("#4f3324")))
        for y, w in ((0.92, 0.075), (0.5, 0.05)):
            wbar(ch, (x, y, pts[0][1]), (x, y, pts[-1][1]), w, POST)


# ------------------------------------------------------------------------------------------------ the boardwalk
def _boardwalk(ch):
    """Planks from the water's edge out over the lawn, along the west shore; a railing of light gold metal at the water."""
    a0, a1, out = LK.BOARDWALK
    ln = (a1 - a0) * (LK.R[0] + LK.R[1]) / 2
    n = int(ln / 0.32)
    for i in range(n):
        a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        p, q = LK.edge_pt(a, -0.05), LK.edge_pt(b, -0.05)
        r, s = LK.edge_pt(b, out), LK.edge_pt(a, out)
        ch.at(p[0], p[1]).face([(p[0], 0.082, p[1]), (q[0], 0.082, q[1]), (r[0], 0.082, r[1]), (s[0], 0.082, s[1])],
                               PLANK[i % 2], UP)
    m = max(2, int(ln / 1.1))
    pts = [LK.edge_pt(a0 + (a1 - a0) * i / m, 0.06) for i in range(m + 1)]
    for x, z in pts:
        wbar(ch, (x, 0.08, z), (x, 0.97, z), 0.05, GOLD)
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        for y, w in ((0.95, 0.055), (0.12, 0.04)):
            wbar(ch, (ax, y, az), (bx, y, bz), w, GOLD)
        for y in (0.33, 0.53, 0.73):                                         # (the wires)
            wbar(ch, (ax, y, az), (bx, y, bz), 0.014, hexrgb("#b9b4a8"))


# ------------------------------------------------------------------------------------------------ on the lawn, on the water
def _table(ch, x, z):
    """A round stone table with four stone stools, on a circle of pebbles."""
    g = ch.at(x, z, "ground")
    g.ellipse((x, z), 1.38, 1.38, 0.044, f4(hexrgb("#b5b0a5")), n=28)
    g.ellipse((x, z), 1.3, 1.3, 0.046, f4(hexrgb("#7d786f")), n=28)
    m = ch.at(x, z)
    m.prism(x, z, 0.24, 0.046, 0.52, STONE, n=10)
    _slab(m, x, z, 0.66, 0.52, 0.57, 0.68, STONE_L)
    for k in range(4):
        a = k * math.pi / 2 + 0.3
        sx, sz = x + 0.98 * math.cos(a), z + 0.98 * math.sin(a)
        m.prism(sx, sz, 0.2, 0.046, 0.4, STONE if k % 2 else STONE_L, n=8)


def _dock(ch):
    """The landing stage: planks on white floats, a little way out from the east shore."""
    a, inn, ln, wd = LK.DOCK
    ex, ez = LK.edge_pt(a)
    dx, dz = LK.C[0] - ex, LK.C[1] - ez
    k = math.hypot(dx, dz)
    dx, dz = dx / k, dz / k
    cx, cz = ex + dx * inn, ez + dz * inn
    tx, tz = -dz, dx                                                     # (along the shore)
    m = ch.at(cx, cz)
    m.obox((cx - tx * ln / 2, 0.13, cz - tz * ln / 2), (cx + tx * ln / 2, 0.13, cz + tz * ln / 2), wd, 0.05,
           f4(hexrgb("#a58a6a")))
    for side in (-1, 1):
        for i in range(4):
            s = -ln / 2 + 0.3 + (ln - 0.6) * i / 3
            fx, fz = cx + tx * s + dx * side * (wd / 2 - 0.25), cz + tz * s + dz * side * (wd / 2 - 0.25)
            m.obox((fx - tx * 0.24, 0.08, fz - tz * 0.24), (fx + tx * 0.24, 0.08, fz + tz * 0.24), 0.46, 0.1,
                   f4(hexrgb("#f2f2ee")))

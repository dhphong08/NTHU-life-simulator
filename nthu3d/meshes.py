"""TRAP 2 - thousands of boxes, a handful of draw calls.

In Ursina every Entity is a separate draw call, and Python walks every Entity each frame.  The campus is
thousands of boxes (walls, windows, roofs, trees, lamps, benches, signals ...), so nothing static gets an Entity
of its own: MeshBuilder collects faces into flat vertex lists, and Chunks sorts them into 40 m x 40 m cells of the
map, so each cell becomes ONE mesh per layer (solid, lit windows, dark windows, lamp heads ...).  The GPU still
skips the cells that are off-screen.  Rigid things that move (buses, the bus cabin) are a model with its own
Entity (buses.py); everything that bends (people, bikes, dogs) is drawn by batch.py.

Geometry is written in GAME coordinates with the same formulas as the pygame renderer (render_base.draw_box,
draw_roof ...); face() converts it on the way in (see coords.py).
"""

import math

from panda3d.core import CullBinManager, TransparencyAttrib
from ursina import Entity, Mesh

# The static meshes are drawn nearest first: what they hide is then skipped instead of being lit and painted over (the
# sky, render_base.make_sky, comes after everything solid).
_BINS = CullBinManager.get_global_ptr()
_BINS.add_bin("world", CullBinManager.BT_front_to_back, 19)
_BINS.add_bin("sky", CullBinManager.BT_fixed, 25)

SHADOW_MASK = 0b0001          # the sun's shadow camera only sees nodes that are not hidden from this mask
MAIN_MASK, MIRROR_MASK = 0b0010, 0b0100        # ... the player's eyes / the camera of the mirrors (mirror.py): the same


class MeshBuilder:
    def __init__(self):
        self.v, self.c, self.n, self.t = [], [], [], []      # flat lists: xyz, rgba, xyz, triangle indices

    def __len__(self):
        return len(self.v) // 3

    # ---------- the one primitive ----------
    def face(self, pts, col, nrm=None):
        """A flat convex polygon.  pts: game-space (x, y, z) points; col: (r, g, b, a) floats; nrm: its outward
        normal in game space (computed from the point order when None)."""
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = pts[0], pts[1], pts[2]
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        kx, ky, kz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        if nrm is None:
            ln = math.sqrt(kx * kx + ky * ky + kz * kz)
            if ln < 1e-12:
                return
            nrm = (kx / ln, ky / ln, kz / ln)
        elif kx * nrm[0] + ky * nrm[1] + kz * nrm[2] < 0.0:
            pts = pts[::-1]
        # Counter-clockwise seen from the front in the (right-handed) game space stays counter-clockwise on the
        # screen after the z mirror into Ursina's left-handed space - and that is the side Panda3D draws.
        base = len(self.v) // 3
        nx, ny, nz = nrm[0], nrm[1], -nrm[2]
        v, c, n = self.v, self.c, self.n
        for x, y, z in pts:
            v.extend((x, y, -z))                               # (the z mirror, see coords.py)
            c.extend(col)
            n.extend((nx, ny, nz))
        t = self.t
        for i in range(1, len(pts) - 1):
            t.extend((base, base + i, base + i + 1))

    # ---------- shapes (all in game coordinates) ----------
    def box(self, cx, cz, w, d, h, col, y0=0.0, yaw=0.0, top=True, tcol=None, bottom=None):
        """Same corners and faces as RenderBaseMixin.draw_box of the pygame version; returns the 4 corners.
        A box that floats (y0 > 0: canopies, the gate lintel, signs, roofs of shelters) also gets its underside -
        the pygame version never drew it, so looking up from below you saw straight through."""
        if bottom is None:
            bottom = y0 > 0.005
        cs, sn = math.cos(yaw), math.sin(yaw)
        hw, hd = w * 0.5, d * 0.5
        cor = [(cx + lx * cs + lz * sn, cz - lx * sn + lz * cs) for lx, lz in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
        y1 = y0 + h
        for i, (lx, lz) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
            p, q = cor[i], cor[(i + 1) % 4]
            self.face(((p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y1, q[1]), (p[0], y1, p[1])), col,
                      (lx * cs + lz * sn, 0.0, -lx * sn + lz * cs))
        if top:
            self.face([(x, y1, z) for x, z in cor], tcol or col, (0.0, 1.0, 0.0))
        if bottom:
            self.face([(x, y0, z) for x, z in cor], col, (0.0, -1.0, 0.0))
        return cor

    def obox(self, p0, p1, wa, wb, col, hint=(0.0, 1.0, 0.0)):
        """Port of RigMixin.obox as static geometry: a closed box from p0 to p1, cross-section wa x wb."""
        vx, vy, vz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        ln = math.sqrt(vx * vx + vy * vy + vz * vz)
        if ln < 1e-5:
            return
        vx, vy, vz = vx / ln, vy / ln, vz / ln
        hx, hy, hz = hint
        if abs(vx * hx + vy * hy + vz * hz) > 0.93:
            hx, hy, hz = (0.0, 0.0, 1.0) if abs(vz) < 0.9 else (1.0, 0.0, 0.0)
        ux, uy, uz = hy * vz - hz * vy, hz * vx - hx * vz, hx * vy - hy * vx
        un = math.sqrt(ux * ux + uy * uy + uz * uz) or 1.0
        ux, uy, uz = ux / un, uy / un, uz / un
        wx, wy, wz = vy * uz - vz * uy, vz * ux - vx * uz, vx * uy - vy * ux
        a, b = wa * 0.5, wb * 0.5
        c = {}
        for e in (0, 1):
            for su in (-1, 1):
                for sw in (-1, 1):
                    c[(e, su, sw)] = (p0[0] + vx * ln * e + ux * a * su + wx * b * sw,
                                      p0[1] + vy * ln * e + uy * a * su + wy * b * sw,
                                      p0[2] + vz * ln * e + uz * a * su + wz * b * sw)
        for nrm, idx in (((ux, uy, uz), ((0, 1, -1), (1, 1, -1), (1, 1, 1), (0, 1, 1))),
                         ((-ux, -uy, -uz), ((0, -1, -1), (0, -1, 1), (1, -1, 1), (1, -1, -1))),
                         ((wx, wy, wz), ((0, -1, 1), (0, 1, 1), (1, 1, 1), (1, -1, 1))),
                         ((-wx, -wy, -wz), ((0, -1, -1), (1, -1, -1), (1, 1, -1), (0, 1, -1))),
                         ((-vx, -vy, -vz), ((0, -1, -1), (0, 1, -1), (0, 1, 1), (0, -1, 1))),
                         ((vx, vy, vz), ((1, -1, -1), (1, -1, 1), (1, 1, 1), (1, 1, -1)))):
            self.face([c[i] for i in idx], col, nrm)

    def smooth(self, pts, nrms, tris, col):
        """A smooth surface: game-space points with a normal each, triangles (counter-clockwise from outside)."""
        base = len(self.v) // 3
        for (x, y, z), (a, b, c) in zip(pts, nrms):
            self.v.extend((x, y, -z))
            self.c.extend(col)
            self.n.extend((a, b, -c))
        for i, j, k in tris:
            self.t.extend((base + i, base + j, base + k))

    def rod(self, p0, p1, wa, wb, col, hint=(0.0, 1.0, 0.0), n=10):
        """A round bar from p0 to p1, wa x wb thick (wa across `hint`), with closed ends."""
        v = [b - a for a, b in zip(p0, p1)]
        ln = math.sqrt(sum(k * k for k in v))
        if ln < 1e-5:
            return
        v = [k / ln for k in v]
        if abs(sum(a * b for a, b in zip(v, hint))) > 0.93:
            hint = (0.0, 0.0, 1.0) if abs(v[2]) < 0.9 else (1.0, 0.0, 0.0)
        u = [hint[1] * v[2] - hint[2] * v[1], hint[2] * v[0] - hint[0] * v[2], hint[0] * v[1] - hint[1] * v[0]]
        un = math.sqrt(sum(k * k for k in u)) or 1.0
        u = [k / un for k in u]
        w = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        pts, nrm, tris = [], [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            ca, sa = math.cos(a), math.sin(a)
            d = [u[k] * ca * wa / 2 + w[k] * sa * wb / 2 for k in range(3)]
            m = [u[k] * ca / wa + w[k] * sa / wb for k in range(3)]
            mn = math.sqrt(sum(k * k for k in m)) or 1.0
            for e in (p0, p1):
                pts.append(tuple(e[k] + d[k] for k in range(3)))
                nrm.append(tuple(k / mn for k in m))
        for i in range(n):
            a, b = 2 * i, 2 * ((i + 1) % n)
            tris += [(a, a + 1, b), (b, a + 1, b + 1)]
        # (u, v, w is right-handed: going round from u to w turns against v, so the sides face outwards this way)
        self.smooth(pts, nrm, tris, col)
        self.face([pts[2 * i] for i in range(n)], col, tuple(-k for k in v))
        self.face([pts[2 * i + 1] for i in range(n)], col, tuple(v))

    def tyre(self, hub, fwd, r, tw, col, spokes=None, n=26, m=7, n_spokes=8):
        """A round tyre standing upright at `hub`, rolling along the ground direction fwd = (fx, fz), with thin spokes."""
        fx, fz = fwd
        pts, nrm, tris = [], [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            rad = (fx * math.cos(a), math.sin(a), fz * math.cos(a))
            for j in range(m):
                b = 2 * math.pi * j / m
                d = (rad[0] * math.cos(b) + fz * math.sin(b), rad[1] * math.cos(b), rad[2] * math.cos(b) - fx * math.sin(b))
                pts.append((hub[0] + rad[0] * r + d[0] * tw / 2, hub[1] + rad[1] * r + d[1] * tw / 2, hub[2] + rad[2] * r + d[2] * tw / 2))
                nrm.append(d)
        for i in range(n):
            for j in range(m):
                a, b = i * m + j, i * m + (j + 1) % m
                c, d = ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m
                tris += [(a, c, b), (b, c, d)]
        self.smooth(pts, nrm, tris, col)
        if spokes:
            for i in range(n_spokes):
                a = 2 * math.pi * (i + 0.5) / n_spokes
                self.rod(hub, (hub[0] + fx * math.cos(a) * r, hub[1] + math.sin(a) * r, hub[2] + fz * math.cos(a) * r), 0.007, 0.007, spokes, n=4)
            self.rod((hub[0] - fz * 0.045, hub[1], hub[2] + fx * 0.045), (hub[0] + fz * 0.045, hub[1], hub[2] - fx * 0.045), 0.05, 0.05, spokes, n=8)

    def wheel(self, hub, fwd, r, tw, col, n=12, spokes=None, hub_col=None, n_spokes=4):
        """A wheel standing upright at `hub`, rolling along the ground direction fwd = (fx, fz): a ring of n tyre
        pieces (each a little longer than the gap between its ends, so that the ring has no notches at the joints),
        optional spokes (n_spokes from the hub) and hub."""
        fx, fz = fwd
        ring = [(hub[0] + fx * math.cos(i * 2 * math.pi / n) * r, hub[1] + math.sin(i * 2 * math.pi / n) * r,
                 hub[2] + fz * math.cos(i * 2 * math.pi / n) * r) for i in range(n)]
        axle = (fz, 0.0, -fx)
        k = tw * 0.3 / max(1e-6, 2.0 * r * math.sin(math.pi / n))       # (how much longer, as a share of a piece)
        for i in range(n):
            a, c = ring[i], ring[(i + 1) % n]
            d = ((c[0] - a[0]) * k, (c[1] - a[1]) * k, (c[2] - a[2]) * k)
            self.obox((a[0] - d[0], a[1] - d[1], a[2] - d[2]), (c[0] + d[0], c[1] + d[1], c[2] + d[2]), tw, tw, col,
                      hint=axle)
        if spokes:
            for i in range(0, n, max(1, n // n_spokes)):
                self.obox(hub, ring[i], 0.015, 0.015, spokes)
        if hub_col:
            self.obox((hub[0] - axle[0] * 0.04, hub[1], hub[2] - axle[2] * 0.04),
                      (hub[0] + axle[0] * 0.04, hub[1], hub[2] + axle[2] * 0.04), 0.07, 0.07, hub_col)

    def roof(self, cor, y1, col, rh, w, d, cx, cz):
        """Hip roof on a box (port of RenderBaseMixin.draw_roof)."""
        ax, az = (cor[1][0] - cor[0][0]) / max(1e-9, w), (cor[1][1] - cor[0][1]) / max(1e-9, w)
        zx, zz = (cor[3][0] - cor[0][0]) / max(1e-9, d), (cor[3][1] - cor[0][1]) / max(1e-9, d)
        A, B, C, D = [(c[0], y1, c[1]) for c in cor]
        top = y1 + rh
        if w >= d:
            a = (w - d) / 2.0
            R0, R1 = (cx - ax * a, top, cz - az * a), (cx + ax * a, top, cz + az * a)
            faces = [(D, C, R1, R0), (B, A, R0, R1), (A, D, R0), (C, B, R1)]
        else:
            a = (d - w) / 2.0
            R0, R1 = (cx - zx * a, top, cz - zz * a), (cx + zx * a, top, cz + zz * a)
            faces = [(A, D, R1, R0), (C, B, R0, R1), (D, C, R1), (B, A, R0)]
        ctr = (cx, y1 + rh * 0.3, cz)
        for f in faces:
            pts = [p for i, p in enumerate(f) if i == 0 or p != f[i - 1]]   # (a hip of zero length leaves a triangle)
            if len(pts) < 3:
                continue
            v0, v1, v2 = pts[0], pts[1], pts[2]
            ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
            vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
            n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
            ln = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1.0
            n = (n[0] / ln, n[1] / ln, n[2] / ln)
            mid = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
            if n[0] * (mid[0] - ctr[0]) + n[1] * (mid[1] - ctr[1]) + n[2] * (mid[2] - ctr[2]) < 0:
                n = (-n[0], -n[1], -n[2])
            self.face(pts, col, n)

    def wall_quad(self, p, q, y0, h, u0, u1, v0, v1, col, nrm, off=0.03):
        """A rectangle on the wall p-q (port of face_quad), pushed `off` metres out so that it never z-fights."""
        ox, oz = nrm[0] * off, nrm[2] * off
        xa, za = p[0] + (q[0] - p[0]) * u0 + ox, p[1] + (q[1] - p[1]) * u0 + oz
        xb, zb = p[0] + (q[0] - p[0]) * u1 + ox, p[1] + (q[1] - p[1]) * u1 + oz
        ya, yb = y0 + h * v0, y0 + h * v1
        self.face(((xa, ya, za), (xb, ya, zb), (xb, yb, zb), (xa, yb, za)), col, nrm)

    def prism(self, x, z, r, y0, h, col, n=6, top=True):
        """An upright n-sided column (tree trunks, poles)."""
        ring = [(x + math.cos(i * 2 * math.pi / n) * r, z + math.sin(i * 2 * math.pi / n) * r) for i in range(n)]
        y1 = y0 + h
        for i in range(n):
            p, q = ring[i], ring[(i + 1) % n]
            mx, mz = (p[0] + q[0]) * 0.5 - x, (p[1] + q[1]) * 0.5 - z
            ln = math.hypot(mx, mz) or 1.0
            self.face(((p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y1, q[1]), (p[0], y1, p[1])), col, (mx / ln, 0.0, mz / ln))
        if top:
            self.face([(a, y1, b) for a, b in ring], col, (0.0, 1.0, 0.0))

    def cone(self, x, z, r, y0, h, col, n=8):
        """A cone standing on y0 (pine trees), with its bottom closed."""
        ring = [(x + math.cos(i * 2 * math.pi / n) * r, z + math.sin(i * 2 * math.pi / n) * r) for i in range(n)]
        apex = (x, y0 + h, z)
        for i in range(n):
            p, q = ring[i], ring[(i + 1) % n]
            P, Q = (p[0], y0, p[1]), (q[0], y0, q[1])
            ux, uy, uz = Q[0] - P[0], 0.0, Q[2] - P[2]
            vx, vy, vz = apex[0] - P[0], apex[1] - P[1], apex[2] - P[2]
            nn = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
            mx, mz = (p[0] + q[0]) * 0.5 - x, (p[1] + q[1]) * 0.5 - z
            if nn[0] * mx + nn[2] * mz < 0:
                nn = (-nn[0], -nn[1], -nn[2])
            ln = math.sqrt(nn[0] ** 2 + nn[1] ** 2 + nn[2] ** 2) or 1.0
            self.face((P, Q, apex), col, (nn[0] / ln, nn[1] / ln, nn[2] / ln))
        self.face([(a, y0, b) for a, b in ring], col, (0.0, -1.0, 0.0))

    def blob(self, x, y, z, r, col, ry=None):
        """A low-poly ball (leafy tree crowns, lamp heads): an icosahedron split once, flat shaded."""
        ry = r if ry is None else ry
        for tri in _ICO:
            cx_ = sum(p[0] for p in tri) / 3.0
            cy_ = sum(p[1] for p in tri) / 3.0
            cz_ = sum(p[2] for p in tri) / 3.0
            ln = math.sqrt(cx_ * cx_ + cy_ * cy_ + cz_ * cz_) or 1.0
            self.face([(x + p[0] * r, y + p[1] * ry, z + p[2] * r) for p in tri], col, (cx_ / ln, cy_ / ln, cz_ / ln))

    def ground(self, pts, y, col):
        """A flat polygon lying on the ground at height y; pts are (x, z)."""
        self.face([(x, y, z) for x, z in pts], col, (0.0, 1.0, 0.0))

    def rect(self, r, y, col):
        x0, z0, x1, z1 = r
        self.ground(((x0, z0), (x1, z0), (x1, z1), (x0, z1)), y, col)

    def strip(self, a, b, width, y, col):
        """A painted line on the ground from a to b (port of gquad_line)."""
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / ln * width / 2, dx / ln * width / 2
        self.ground(((a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz), (a[0] - nx, a[1] - nz)), y, col)

    def ellipse(self, c, rx, rz, y, col, n=32):
        self.ground([(c[0] + math.cos(i * 2 * math.pi / n) * rx, c[1] + math.sin(i * 2 * math.pi / n) * rz) for i in range(n)], y, col)

    def vdisc(self, x, y, z, r, fx, fz, col, n=10):
        """A round disc standing upright and facing the ground direction (fx, fz) - traffic-light lamps."""
        sx, sz = -fz, fx
        self.face([(x + sx * math.cos(a) * r, y + math.sin(a) * r, z + sz * math.cos(a) * r)
                   for a in (i * 2 * math.pi / n for i in range(n))], col, (fx, 0.0, fz))

    # ---------- into the scene ----------
    def entity(self, parent, shader, emissive=False, shadows=True, name="mesh", static=True, alpha=False):
        """One Entity (= one draw call) for everything collected so far.  (alpha: see-through by its colours' alpha -
        drawn after the rest and hiding nothing: glass.)"""
        if not self.v:
            return None
        ent = Entity(parent=parent, name=name, shader=shader,
                     model=Mesh(vertices=self.v, triangles=self.t, colors=self.c, normals=self.n, static=static))
        if alpha:
            ent.model.setTransparency(TransparencyAttrib.M_alpha)
            ent.setBin("transparent", 10)
            ent.setDepthWrite(False)
        else:
            ent.model.setTransparency(TransparencyAttrib.M_none)  # (Ursina defaults to 'dual', which costs a second pass)
            ent.setBin("world", 0)
        ent.ignore = True                                     # (no per-frame Python for it: Ursina's loop skips it)
        if emissive:
            ent.set_shader_input("emissive", 1.0)
        if not shadows:
            ent.hide(SHADOW_MASK)
        return ent


class _Fan:
    """Several MeshBuilders that receive the same shapes (something drawn on two maps); returns the first's result."""

    def __init__(self, builders):
        self.builders = builders

    def __getattr__(self, name):
        def call(*a, **k):
            res = [getattr(b, name)(*a, **k) for b in self.builders]
            return res[0]
        return call


class Chunks:
    """Static geometry sorted by map (zone_of: the world is three separate maps, only one is drawn at a time) and into
    SIZE x SIZE metre cells -> one mesh per (map, cell, layer)."""
    SIZE = 40.0

    def __init__(self, zone_of):
        self.cells = {}
        self.zone_of = zone_of
        self.only = None              # a tuple of maps that what is built now goes to, instead of the map it stands on

    def at(self, x, z, layer="solid"):
        i, j = int(math.floor(x / self.SIZE)), int(math.floor(z / self.SIZE))
        zones = self.only or (self.zone_of(x, z),)
        bs = []
        for zn in zones:
            key = (zn, layer, i, j)
            b = self.cells.get(key)
            if b is None:
                b = self.cells[key] = MeshBuilder()
            bs.append(b)
        return bs[0] if len(bs) == 1 else _Fan(bs)

    def near(self, x, z, layer="solid"):
        """Like at(), but into the nearest cell next to (x, z) on its map that already has `layer` (each mesh more is a
        draw call more: the trees' wood joins what stands near them); the cell of (x, z) if none of those has it."""
        i, j, zn = int(math.floor(x / self.SIZE)), int(math.floor(z / self.SIZE)), self.zone_of(x, z)
        best = None
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                key = (zn, layer, i + di, j + dj)
                if key in self.cells:
                    d = ((i + di + 0.5) * self.SIZE - x) ** 2 + ((j + dj + 0.5) * self.SIZE - z) ** 2
                    if best is None or d < best[0]:
                        best = (d, key)
        return self.cells[best[1]] if best else self.at(x, z, layer)

    def build(self, parents, shader, layers):
        """parents: {map: Entity}; layers: {layer: dict(emissive=..., shadows=..., shader=...)} -> {layer: [Entity, ...]}"""
        out = {name: [] for name in layers}
        for (zn, layer, i, j), b in sorted(self.cells.items()):
            opts = dict(layers.get(layer, {}))
            ent = b.entity(parents[zn], opts.pop("shader", shader), name=f"{layer}_{zn}_{i}_{j}", **opts)
            if ent is not None:
                out.setdefault(layer, []).append(ent)
        return out


def _icosphere():
    t = (1.0 + math.sqrt(5.0)) / 2.0
    vs = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
          (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    vs = [tuple(c / math.sqrt(sum(k * k for k in v)) for c in v) for v in vs]
    fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
          (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
          (8, 6, 7), (9, 8, 1)]

    def mid(a, b):
        m = tuple((a[k] + b[k]) / 2.0 for k in range(3))
        ln = math.sqrt(sum(k * k for k in m))
        return tuple(k / ln for k in m)
    out = []
    for a, b, c in fs:
        A, B, C = vs[a], vs[b], vs[c]
        ab, bc, ca = mid(A, B), mid(B, C), mid(C, A)
        out += [(A, ab, ca), (B, bc, ab), (C, ca, bc), (ab, bc, ca)]
    return out


_ICO = _icosphere()

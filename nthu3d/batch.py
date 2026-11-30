"""Everything that moves, in one draw call: people, bikes, dogs, the bits of the bus that slide or sway.

The pygame version drew every moving thing as boxes, again each frame (draw_box, obox).  Doing the same with one
Ursina Entity per box would be thousands of draw calls, and rebuilding a mesh in Python every frame is too slow
(~10 ms for 1500 boxes).  So:

    * a static template mesh holds N unit cubes (24 vertices each, never changes),
    * each frame Python writes 16 numbers per box into a small float texture (row i = box i):
          (U, centre x) (V, centre y) (W, centre z) (r, g, b, glow)      U V W = the box's three edge vectors
    * box_shader (shaders.py) moves the vertices of cube i onto box i on the graphics card.

All coordinates given to the methods below are GAME coordinates (x east, y up, z south); the z mirror into
Ursina happens in raw() (see coords.py).  The edge vectors must form a right-handed set in game space - the
helpers take care of that, so that the faces point outwards.
"""

import math
from array import array

from panda3d.core import (Geom, GeomEnums, GeomNode, GeomTriangles, GeomVertexArrayFormat, GeomVertexData,
                          GeomVertexFormat, InternalName, OmniBoundingVolume, SamplerState, Texture)
from ursina import Entity

from .meshes import SHADOW_MASK
from .shaders import box_shader, shape_shader

_K = 1.0 / 255.0
_CAPS = (1024, 4096, 16384)               # template sizes (boxes); the smallest one that fits (and no smaller than before)
_FMT = None
_TEMPLATES = {}


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _format():
    global _FMT
    if _FMT is None:
        af = GeomVertexArrayFormat()
        af.add_column(InternalName.get_vertex(), 3, Geom.NT_float32, Geom.C_point)
        af.add_column(InternalName.get_normal(), 3, Geom.NT_float32, Geom.C_normal)
        _FMT = GeomVertexFormat.register_format(GeomVertexFormat(af))
    return _FMT


def _cube_faces():
    """The 6 faces of the unit cube, each with its 4 corners counter-clockwise seen from outside (right-handed)."""
    out = []
    for k in range(3):
        for s in (-1, 1):
            n = [0.0, 0.0, 0.0]
            n[k] = float(s)
            a, b = ((1, 2), (2, 0), (0, 1))[k]
            pts = []
            for ua, ub in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = [0.0, 0.0, 0.0]
                p[k], p[a], p[b] = s * 0.5, ua * 0.5, ub * 0.5
                pts.append(p)
            u = [pts[1][i] - pts[0][i] for i in range(3)]
            v = [pts[2][i] - pts[0][i] for i in range(3)]
            c = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            if c[0] * n[0] + c[1] * n[1] + c[2] * n[2] < 0:
                pts = pts[::-1]
            out.append((n, pts))
    return out


def _template(cap):
    """A GeomNode with `cap` unit cubes (the vertex shader puts them where the texture says)."""
    g = _TEMPLATES.get(cap)
    if g is not None:
        return g
    # The unit cube is drawn in Ursina's (left-handed) space, where the shader mirrors nothing: the edge vectors
    # written by raw() already carry the z mirror.  A mirrored right-handed set is left-handed, which flips the
    # winding on screen - so the template keeps the game-space (counter-clockwise) order, exactly like
    # MeshBuilder.face() does for the static world.
    one = array("f")
    for n, pts in _cube_faces():
        for p in pts:
            one.extend(p)
            one.extend(n)
    vd = GeomVertexData("boxes", _format(), Geom.UH_static)
    vd.unclean_set_num_rows(cap * 24)
    vd.modify_array(0).modify_handle().copy_data_from(one * cap)
    idx = array("I")
    for i in range(cap):
        for f in range(6):
            b = i * 24 + f * 4
            idx.extend((b, b + 1, b + 2, b, b + 2, b + 3))
    prim = GeomTriangles(Geom.UH_static)
    prim.set_index_type(GeomEnums.NT_uint32)
    prim.modify_vertices().modify_handle().copy_data_from(idx)
    geom = Geom(vd)
    geom.add_primitive(prim)
    _TEMPLATES[cap] = geom
    return geom


def _ball(nu=14, nv=9):
    """A ball of diameter 1: (vertices with their normals, triangles)."""
    one, tris = array("f"), []
    for i in range(nv + 1):
        for j in range(nu + 1):
            th, ph = math.pi * i / nv, 2 * math.pi * j / nu
            n = (math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph))
            one.extend((n[0] * 0.5, n[1] * 0.5, n[2] * 0.5) + n)
    for i in range(nv):
        for j in range(nu):
            a, b = i * (nu + 1) + j, (i + 1) * (nu + 1) + j
            tris += [(a, a + 1, b), (a + 1, b + 1, b)]
    return one, tris


def _rod(n=14):
    """A round bar of diameter and length 1 along y, closed at both ends."""
    one, tris = array("f"), []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        for y in (-0.5, 0.5):
            one.extend((math.cos(a) * 0.5, y, math.sin(a) * 0.5, math.cos(a), 0.0, math.sin(a)))
    for i in range(n):
        a = 2 * i
        tris += [(a, a + 1, a + 2), (a + 2, a + 1, a + 3)]
    for y in (-0.5, 0.5):
        b = len(one) // 6
        one.extend((0.0, y, 0.0, 0.0, 2 * y, 0.0))
        for i in range(n + 1):
            a = 2 * math.pi * i / n
            one.extend((math.cos(a) * 0.5, y, math.sin(a) * 0.5, 0.0, 2 * y, 0.0))
        tris += [(b, b + 1 + i, b + 2 + i) if y < 0 else (b, b + 2 + i, b + 1 + i) for i in range(n)]
    return one, tris


RING_T = 0.0956                           # a ring's thickness (its radius is 1): a bicycle's tyre


def _ring(n=30, m=8):
    """A ring of radius 1 in the y-z plane (its axle along x), RING_T thick to either side of its middle."""
    one, tris = array("f"), []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        ry, rz = math.cos(a), math.sin(a)
        for j in range(m + 1):
            b = 2 * math.pi * j / m
            nx, ny, nz = math.sin(b), ry * math.cos(b), rz * math.cos(b)
            one.extend((nx * RING_T, ry + ny * RING_T, rz + nz * RING_T, nx, ny, nz))
    for i in range(n):
        for j in range(m):
            a, b = i * (m + 1) + j, (i + 1) * (m + 1) + j
            tris += [(a, b, a + 1), (a + 1, b, b + 1)]
    return one, tris


_SHAPES = {"ball": _ball, "rod": _rod, "ring": _ring}
_SHAPE_CAPS = {"ball": (128, 512, 2048), "rod": (256, 1024, 4096), "ring": (32, 128)}
_SHAPE_GEOM, _SHAPE_SHADER, _SHAPE_VERTS = {}, {}, {}


def _shape_template(shape, cap):
    g = _SHAPE_GEOM.get((shape, cap))
    if g is not None:
        return g
    one, tris = _SHAPES[shape]()
    nv = len(one) // 6
    vd = GeomVertexData(shape, _format(), Geom.UH_static)
    vd.unclean_set_num_rows(cap * nv)
    vd.modify_array(0).modify_handle().copy_data_from(one * cap)
    # (which way round: outwards as the normals say)
    k = [one[6 * v + c] for v in tris[len(tris) // 2] for c in range(3)]
    m = [one[6 * v + 3 + c] for v in tris[len(tris) // 2] for c in range(3)]
    u, w = [k[3 + c] - k[c] for c in range(3)], [k[6 + c] - k[c] for c in range(3)]
    cr = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
    if sum(cr[c] * (m[c] + m[3 + c] + m[6 + c]) for c in range(3)) < 0.0:
        tris = [(a, c, b) for a, b, c in tris]
    flat = [v for t in tris for v in t]
    idx = array("I")
    for i in range(cap):
        idx.extend(v + i * nv for v in flat)
    prim = GeomTriangles(Geom.UH_static)
    prim.set_index_type(GeomEnums.NT_uint32)
    prim.modify_vertices().modify_handle().copy_data_from(idx)
    geom = Geom(vd)
    geom.add_primitive(prim)
    _SHAPE_GEOM[shape, cap] = geom
    return geom


def _shader_of(shape):
    if shape == "box":
        return box_shader
    sh = _SHAPE_SHADER.get(shape)
    if sh is None:
        sh = _SHAPE_SHADER[shape] = shape_shader(shape, len(_SHAPES[shape]()[0]) // 6)
    return sh


class BoxBatch:
    """Collect boxes with begin() / ybox() / obox() / box3() ..., then flush() once per frame."""

    def __init__(self, parent, name="boxes", shadows=False, shape="box"):
        self.shape = shape                                # ("ball", "rod", "ring": RoundBatch)
        self.ent = Entity(parent=parent, name=name, shader=_shader_of(shape))
        self.ent.ignore = True
        self.node = GeomNode(name)
        self.node.set_bounds(OmniBoundingVolume())       # (the template cubes sit at the origin: never cull it)
        self.node.set_final(True)
        self.np = self.ent.attach_new_node(self.node)
        if not shadows:
            self.ent.hide(SHADOW_MASK)
        self.tex = Texture(name)
        self.tex.set_minfilter(SamplerState.FT_nearest)
        self.tex.set_magfilter(SamplerState.FT_nearest)
        self.tex.set_wrap_u(SamplerState.WM_clamp)
        self.tex.set_wrap_v(SamplerState.WM_clamp)
        self.ent.set_shader_input("boxes", self.tex)
        self.cap = 0
        self.data = array("f")
        self.n = 0
        self._zero = array("f", [0.0]) * 16
        self.caps = _CAPS if shape == "box" else _SHAPE_CAPS[shape]
        self._geom(self.caps[1])                       # (built now, at loading time, and not in the middle of a walk)

    def _geom(self, cap):
        return _template(cap) if self.shape == "box" else _shape_template(self.shape, cap)

    # ---------- the one primitive ----------
    def raw(self, cx, cy, cz, ux, uy, uz, vx, vy, vz, wx, wy, wz, r, g, b, glow=0.0):
        """A box with centre c and full edge vectors U V W (right-handed, game space); colour r g b in 0..1."""
        # texels are stored blue-green-red-alpha (Panda3D's RAM order); z is mirrored into Ursina space
        self.data.extend((-uz, uy, ux, cx, -vz, vy, vx, cy, -wz, wy, wx, -cz, b, g, r, glow))
        self.n += 1

    # ---------- shapes ----------
    def box3(self, c, r, u, f, sr, su, sf, col, glow=0.0):
        """Centre c, unit axes r (sideways) u (up) f (forward) with f = r x u, full sizes sr su sf."""
        self.raw(c[0], c[1], c[2], r[0] * sr, r[1] * sr, r[2] * sr, u[0] * su, u[1] * su, u[2] * su,
                 f[0] * sf, f[1] * sf, f[2] * sf, col[0] * _K, col[1] * _K, col[2] * _K, glow)

    def ybox(self, cx, cz, w, d, h, col, y0=0.0, yaw=0.0, glow=0.0):
        """Port of RenderBaseMixin.draw_box for one box: w along the local x axis, d along local z, turned by yaw."""
        cs, sn = math.cos(yaw), math.sin(yaw)
        self.raw(cx, y0 + h * 0.5, cz, cs * w, 0.0, -sn * w, 0.0, h, 0.0, sn * d, 0.0, cs * d,
                 col[0] * _K, col[1] * _K, col[2] * _K, glow)

    def obox(self, p0, p1, wa, wb, col, hint=(0.0, 1.0, 0.0), glow=0.0):
        """Port of RigMixin.obox: a box from p0 to p1 with a wa x wb cross-section (wa across `hint`)."""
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
        fx, fy, fz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx       # u x v: right-handed (u, v, f)
        self.raw((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, (p0[2] + p1[2]) * 0.5,
                 ux * wa, uy * wa, uz * wa, vx * ln, vy * ln, vz * ln, fx * wb, fy * wb, fz * wb,
                 col[0] * _K, col[1] * _K, col[2] * _K, glow)

    def wheel(self, hub, fwd, up, r, n, phase, tw, col, spokes=None, s=1.0):
        """A wheel turned by `phase`: n tyre pieces around `hub` in the plane of the unit vectors fwd / up (the point
        at angle th is hub + fwd sin th + up cos th, as ride.py's), and optionally two spokes across it."""
        ax = _cross(fwd, up)                                   # the axle
        A, Bv = _cross(ax, fwd), _cross(ax, up)
        seg = 2.0 * r * math.sin(math.pi / n) + tw * 0.6
        rm = r * math.cos(math.pi / n)
        cr, cg, cb = col[0] * _K, col[1] * _K, col[2] * _K
        ux, uy, uz = ax[0] * tw, ax[1] * tw, ax[2] * tw
        for i in range(n):
            th = phase + 6.2831853 * (i + 0.5) / n
            sn, cs = math.sin(th), math.cos(th)
            tx, ty, tz = fwd[0] * cs - up[0] * sn, fwd[1] * cs - up[1] * sn, fwd[2] * cs - up[2] * sn
            fx, fy, fz = A[0] * cs - Bv[0] * sn, A[1] * cs - Bv[1] * sn, A[2] * cs - Bv[2] * sn      # axle x tangent
            self.raw(hub[0] + (fwd[0] * sn + up[0] * cs) * rm, hub[1] + (fwd[1] * sn + up[1] * cs) * rm,
                     hub[2] + (fwd[2] * sn + up[2] * cs) * rm, ux, uy, uz, tx * seg, ty * seg, tz * seg,
                     fx * tw, fy * tw, fz * tw, cr, cg, cb)
        if spokes:
            sr, sg, sb = spokes[0] * _K, spokes[1] * _K, spokes[2] * _K
            k = 0.015 * s
            for th in (phase, phase + 1.5707963):
                sn, cs = math.sin(th), math.cos(th)
                dx, dy, dz = fwd[0] * sn + up[0] * cs, fwd[1] * sn + up[1] * cs, fwd[2] * sn + up[2] * cs
                fx, fy, fz = A[0] * sn + Bv[0] * cs, A[1] * sn + Bv[1] * cs, A[2] * sn + Bv[2] * cs
                self.raw(hub[0], hub[1], hub[2], ax[0] * k, ax[1] * k, ax[2] * k, dx * 2 * r, dy * 2 * r, dz * 2 * r,
                         fx * k, fy * k, fz * k, sr, sg, sb)

    # ---------- per frame ----------
    def begin(self):
        self.data = array("f")
        self.n = 0

    def flush(self):
        n = self.n
        cap = max(self.cap, next((c for c in self.caps if c >= n), self.caps[-1]))    # (only grows: a switch is a hitch)
        if n > cap:                                    # (never happens in the game: drop the rest)
            del self.data[cap * 16:]
            n = cap
        if cap != self.cap:
            self.cap = cap
            self.node.remove_all_geoms()
            self.node.add_geom(self._geom(cap))
            self.tex.setup_2d_texture(4, cap, Texture.T_float, Texture.F_rgba32)
            self.tex.set_minfilter(SamplerState.FT_nearest)
            self.tex.set_magfilter(SamplerState.FT_nearest)
        data = self.data
        if n < cap:
            data.extend(self._zero * (cap - n))        # unused cubes collapse to a point (nothing is drawn)
        self.tex.set_ram_image(data)
        self.np.set_shader_input("boxes", self.tex)

    def clear(self):
        self.begin()
        self.flush()


class RoundBatch:
    """Round things that move - balls, bars, tyres -, in one draw call per shape, like the boxes."""

    def __init__(self, parent, name="round"):
        self.balls, self.rods, self.rings = (BoxBatch(parent, f"{name}_{s}", shape=s) for s in ("ball", "rod", "ring"))

    def begin(self):
        for b in (self.balls, self.rods, self.rings):
            b.begin()

    def flush(self):
        for b in (self.balls, self.rods, self.rings):
            if b.n or b.cap:
                b.flush()

    def ball(self, c, d, col, glow=0.0, dy=None, dz=None):
        """A ball of diameter d round c (dy, dz: how tall / deep, when it is not the same)."""
        self.balls.raw(c[0], c[1], c[2], d, 0.0, 0.0, 0.0, dy or d, 0.0, 0.0, 0.0, dz or d, col[0] * _K, col[1] * _K, col[2] * _K, glow)

    def rod(self, p0, p1, wa, wb, col, hint=(0.0, 1.0, 0.0), glow=0.0):
        """A round bar from p0 to p1, wa x wb thick (wa across `hint`)."""
        self.rods.obox(p0, p1, wa, wb, col, hint, glow)

    def blob(self, p0, p1, wa, wb, col, hint=(0.0, 1.0, 0.0), glow=0.0):
        """An egg from p0 to p1, wa x wb thick."""
        self.balls.obox(p0, p1, wa, wb, col, hint, glow)

    def wheel(self, hub, fwd, up, r, phase, tw, col, spokes=None, s=1.0):
        """A wheel turned by `phase` (BoxBatch.wheel's angles): a tyre, and eight thin spokes."""
        ax = _cross(fwd, up)
        k = tw * 0.5 / (RING_T * r)                                  # (the ring is RING_T thick for a radius of 1)
        self.rings.raw(hub[0], hub[1], hub[2], ax[0] * r * k, ax[1] * r * k, ax[2] * r * k, fwd[0] * r, fwd[1] * r, fwd[2] * r,
                       up[0] * r, up[1] * r, up[2] * r, col[0] * _K, col[1] * _K, col[2] * _K, 0.0)
        if spokes:
            for i in range(4):
                th = phase + 0.7853982 * i
                sn, cs = math.sin(th) * r, math.cos(th) * r
                d = (fwd[0] * sn + up[0] * cs, fwd[1] * sn + up[1] * cs, fwd[2] * sn + up[2] * cs)
                self.rods.obox((hub[0] - d[0], hub[1] - d[1], hub[2] - d[2]), (hub[0] + d[0], hub[1] + d[1], hub[2] + d[2]), 0.008 * s, 0.008 * s,
                               spokes, ax)
            self.rods.obox((hub[0] - ax[0] * 0.045, hub[1] - ax[1] * 0.045, hub[2] - ax[2] * 0.045),
                           (hub[0] + ax[0] * 0.045, hub[1] + ax[1] * 0.045, hub[2] + ax[2] * 0.045), 0.05 * s, 0.05 * s, spokes, fwd)

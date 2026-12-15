"""The trees of nthu/trees.py, all conifers: a straight trunk to the top, whorls of branches that get shorter towards it,
sprays of needles along them; bare up to over your head.

The wood is tubes in the merged meshes of the world (the trunk casts a shadow, the thin branches do not).  The needles
are cards - little squares with a picture of a spray of needles (assets/pine.png, drawn for this game) - that a breeze
moves a little; lit at their corners only, so that a pixel of them costs next to nothing.  The cards of all trees of a
map are ONE mesh (each mesh more was a draw call more, which cost more than drawing cards nobody sees); the vertex
shader gives each tree its level of detail (LEVELS): far away a tree has fewer, bigger cards, the others fold away.  The
nearest cards are drawn first, so that the pixels of cards behind them are thrown away before they cost anything: the
mesh has ORDERS lists of its triangles, one for each way the camera can face (Needles.face).  One more mesh, a few of
the cards, only throws the shadow.  Nothing of a tree grows into a wall or a street lamp, or hangs lower than people
are tall (_free, LOW).
"""

import math
import os
import random
from array import array

from panda3d.core import (BoundingBox, Filename, Geom, GeomNode, GeomTriangles, GeomVertexArrayFormat, GeomVertexData,
                          GeomVertexFormat, InternalName, Point3, SamplerState, Texture, TransparencyAttrib)
from ursina import Entity, Shader

from nthu import delta as DL
from nthu import gen2 as G2
from nthu import gen3 as G3
from nthu import gen4 as G4
from nthu import gym as GY
from nthu import library as LB
from nthu import physics as PH
from nthu import service1 as S1
from nthu import shuimu as SM
from nthu import xcb as XB
from nthu.world import LAMPS, SOLID_R, ZONE_WALLS, zone_of

from .humans import ASSETS
from .meshes import MAIN_MASK, MIRROR_MASK, SHADOW_MASK
from .shaders import LAMP_REACH, LAMP_Y
from .util import f4

BARK = (98, 76, 62)
TRUNK = 0.15                                   # the radius of a trunk (metres, of a tree of size 1)
TINTS = ((1.0, 1.0, 1.0), (0.93, 1.0, 0.97), (1.06, 1.05, 0.95), (0.9, 0.97, 1.02))     # (by its shape number)
LOW = 2.12                                     # the needles hang no lower than this
LEVELS = ((0.0, 7.0, 1, 1.0), (7.0, 16.0, 2, 1.25), (16.0, 1e4, 5, 1.8))   # metres from ... to, every how many-th card, how much bigger
HULLS = ((0.16, 0.7, 0.04, 0.91), (0.29, 0.87, 0.0, 0.77), (0.27, 0.64, 0.11, 1.0), (0.29, 0.69, 0.22, 0.66))
# (the outline of each spray of assets/pine.png: a card is this trapezoid, not the whole square - top left, top right,
# bottom left, bottom right, as parts of the width; what is left out would only have been drawn and thrown away)
SHADE_EVERY, SHADE_BIG = 6, 1.4                # the sun's camera sees every 6th card, 1.4 times as big
ORDERS = 8                                     # lists of the cards nearest first: one for every 45 degrees of the camera
WOOD, TWIGS = "solid", "trim"                  # the layers of the merged meshes for the trunks and for the branches

_VERT = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform mat4 p3d_ModelMatrix;
uniform mat3 p3d_NormalMatrix;
uniform struct { vec4 position; } p3d_LightSource[1];
uniform float osg_FrameTime;
uniform vec3 light_tint;
uniform sampler2D lamp_map;
uniform vec2 lamp_org;
uniform float lamp_k;
in vec4 p3d_Vertex;
in vec3 p3d_Normal;
in vec4 p3d_Color;
in vec2 p3d_MultiTexCoord0;
in vec3 corner;          // this corner from the middle of its card
in vec4 tree;            // the foot of its tree; w: the card's number (mod 10)
out vec2 v_uv;
out vec3 v_lit;
out vec3 v_view;
out vec3 v_world;

float lamp_light(vec2 at, vec3 w) {
    vec3 d = vec3(at.x, LAMP_Y, at.y) - w;
    float f = clamp(1.0 - dot(d, d) * LAMP_K, 0.0, 1.0);
    return f * f * 0.8;
}

void main() {
    // (the level of detail of its tree: nearer than LOD_A metres every card, then every EVERY_A-th one BIG_A times as
    // big, past LOD_B every EVERY_B-th one BIG_B times as big; the others fold away)
    float d = length((p3d_ModelViewMatrix * vec4(tree.xyz, 1.0)).xyz), big = 1.0;
    if (d > LOD_A) {
        if (mod(tree.w, d > LOD_B ? EVERY_B : EVERY_A) > 0.5) {
            gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
            v_uv = vec2(0.0); v_lit = vec3(0.0); v_view = vec3(0.0); v_world = vec3(0.0);
            return;
        }
        big = d > LOD_B ? BIG_B : BIG_A;
    }
    vec4 pos = vec4(p3d_Vertex.xyz + corner * (big - 1.0), 1.0);
    float t = osg_FrameTime, k = 0.030 * p3d_Color.a;      // (a breeze: the tip of every spray sways most)
    pos.xyz += k * vec3(sin(t * 1.3 + pos.x * 1.7 + pos.z), 0.35 * sin(t * 1.9 + pos.x * 2.3), cos(t * 1.1 + pos.z * 1.9));
    vec4 vp = p3d_ModelViewMatrix * pos;
    gl_Position = p3d_ModelViewProjectionMatrix * pos;
    v_view = vp.xyz;
    v_world = (p3d_ModelMatrix * pos).xyz;
    v_uv = p3d_MultiTexCoord0;
    vec3 N = normalize(p3d_NormalMatrix * p3d_Normal), L = normalize(p3d_LightSource[0].position.xyz);
    v_lit = light_tint * (0.72 + 0.40 * max((dot(N, L) + 0.55) / 1.55, 0.0));      // (thin needles: no shadows on them)
    if (lamp_k > 0.0) {
        ivec2 cell = ivec2(floor(v_world.xz - lamp_org)), size = textureSize(lamp_map, 0);
        size.y /= 2;
        if (cell.x >= 0 && cell.y >= 0 && cell.x < size.x && cell.y < size.y) {
            vec4 near = texelFetch(lamp_map, cell, 0);
            float warm = 0.0;
            if (near.x > -9000.0) warm += lamp_light(near.xy, v_world);
            if (near.z > -9000.0) warm += lamp_light(near.zw, v_world);
            v_lit += vec3(1.0, 0.86, 0.55) * min(warm, 0.75) * lamp_k;
        }
    }
    v_lit *= p3d_Color.rgb;
}
""".replace("LAMP_K", repr(1.0 / LAMP_REACH ** 2)).replace("LAMP_Y", repr(LAMP_Y)).replace(
    "LOD_A", repr(LEVELS[1][0])).replace("LOD_B", repr(LEVELS[2][0])).replace("BIG_A", repr(LEVELS[1][3])).replace(
    "BIG_B", repr(LEVELS[2][3])).replace("EVERY_A", repr(float(LEVELS[1][2]))).replace("EVERY_B", repr(float(LEVELS[2][2])))

_FRAG = """#version 150
uniform vec3 fog_color;
uniform vec2 fog_range;
uniform vec4 edge_a;
uniform vec4 edge_b;
uniform float edge_w;
uniform float mist;
uniform sampler2D needles;
in vec2 v_uv;
in vec3 v_lit;
in vec3 v_view;
in vec3 v_world;
out vec4 p3d_FragColor;

void main() {
    vec4 t = texture(needles, v_uv);
    float alpha = clamp((t.a - 0.40) / max(fwidth(t.a), 0.05) + 0.5, 0.0, 1.0);
    if (alpha < 0.1) discard;
    float far = length(v_view);
    float fog = clamp((far - fog_range.x) / (fog_range.y - fog_range.x), 0.0, 1.0);
    float past = max(edge_a.w * (dot(edge_a.xy, v_world.xz) - edge_a.z), edge_b.w * (dot(edge_b.xy, v_world.xz) - edge_b.z));
    fog = max(max(fog, smoothstep(0.0, edge_w, past)), mist * clamp((far - 3.5) / 5.0, 0.0, 1.0));
    p3d_FragColor = vec4(mix(t.rgb * v_lit, fog_color, fog), alpha);
}
"""

# (what the sun's camera sees of them: plain squares, a little bigger)
_SHADE_VERT = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
in vec4 p3d_Vertex;

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
}
"""
_SHADE_FRAG = """#version 150
out vec4 p3d_FragColor;

void main() {
    p3d_FragColor = vec4(1.0);
}
"""

shade_shader = Shader(name="nthu_needles_shade", language=Shader.GLSL, vertex=_SHADE_VERT, fragment=_SHADE_FRAG)
needle_shader = Shader(name="nthu_needles", language=Shader.GLSL, vertex=_VERT, fragment=_FRAG)
_texture = None
_FMT = None


def _picture():
    global _texture
    if _texture is None:
        t = _texture = Texture("needles")
        t.read(Filename.from_os_specific(os.path.join(ASSETS, "pine.png")))
        t.set_minfilter(SamplerState.FT_linear_mipmap_linear)
        t.set_magfilter(SamplerState.FT_linear)
        t.set_wrap_u(SamplerState.WM_clamp)
        t.set_wrap_v(SamplerState.WM_clamp)
    return _texture


def _unit(v):
    n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / n, v[1] / n, v[2] / n)


_RING = {}


def _ring(n):
    if n not in _RING:
        _RING[n] = [(math.cos(2 * math.pi * j / n), math.sin(2 * math.pi * j / n)) for j in range(n)]
    return _RING[n]


def _tube(b, pts, r0, r1, n, col):
    """A trunk or a branch: a smooth tube along pts, getting thinner from r0 to r1 (or r0 = its radius at every point)."""
    out, nrm, tris, ring, m = [], [], [], _ring(n), len(pts)
    for i, p in enumerate(pts):
        a, c = pts[max(0, i - 1)], pts[min(m - 1, i + 1)]
        d = _unit((c[0] - a[0], c[1] - a[1], c[2] - a[2]))
        h = (1.0, 0.0, 0.0) if abs(d[0]) < 0.8 else (0.0, 0.0, 1.0)
        u = _unit((h[1] * d[2] - h[2] * d[1], h[2] * d[0] - h[0] * d[2], h[0] * d[1] - h[1] * d[0]))
        w = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
        r = r0[i] if r1 is None else r0 + (r1 - r0) * i / (m - 1)
        for cs, sn in ring:
            o = (u[0] * cs + w[0] * sn, u[1] * cs + w[1] * sn, u[2] * cs + w[2] * sn)
            out.append((p[0] + o[0] * r, p[1] + o[1] * r, p[2] + o[2] * r))
            nrm.append(o)
    for i in range(m - 1):
        for j in range(n):
            p, q = i * n + j, i * n + (j + 1) % n
            tris += [(p, q, p + n), (q, q + n, p + n)]
    b.smooth(out, nrm, tris, col)


def _free(x, z):
    """-> f(px, py, pz, r): does nothing solid (a building, a lamp) stand within r there?  For a tree at (x, z); None:
    nothing stands near it at all (most trees: then nothing needs to be asked)."""
    rects = [r for r in SOLID_R + S1.NO_BRANCHES + G4.NO_BRANCHES + XB.NO_BRANCHES + SM.NO_BRANCHES + G2.NO_BRANCHES + G3.NO_BRANCHES + PH.NO_BRANCHES + DL.NO_BRANCHES + GY.NO_BRANCHES + LB.NO_BRANCHES if r not in ZONE_WALLS and r[0] - 6 < x < r[2] + 6 and r[1] - 6 < z < r[3] + 6]
    lamps = [l for l in LAMPS if math.hypot(l[0] - x, l[1] - z) < 7]
    if not rects and not lamps:
        return None

    def ok(px, py, pz, r):
        return (all(not (a - r < px < c + r and b - r < pz < d + r) for a, b, c, d in rects)
                and all(py > 4.6 or math.hypot(px - lx, pz - lz) > 0.55 + r for lx, lz in lamps))
    return ok


class Cards:
    """The cards of one tree: (middle, a half side, a half length, cell of the picture, colour, normal for the light)."""

    def __init__(self, x, z):
        self.x, self.z, self.list = x, z, []

    def card(self, p, down, side, w, h, cell, col, nrm):
        """A card hanging from p along `down`, w wide, h long; cell 0..3 of assets/pine.png."""
        a = (side[0] * w / 2, side[1] * w / 2, side[2] * w / 2)
        b = (down[0] * h / 2, down[1] * h / 2, down[2] * h / 2)
        self.list.append(((p[0] + b[0], p[1] + b[1], p[2] + b[2]), a, b, cell, col, nrm))


def pine(app, x, z, s, shape):
    """A conifer of size s at (x, z); shape picks the way its branches grow.  -> its Cards"""
    rng = random.Random(7000 + 1000 * shape + int(x * 37) + int(z * 91))
    b, thin, ok = app._chunks.near(x, z, WOOD), app._chunks.near(x, z, TWIGS), _free(x, z)
    bark, cards, tint = f4(BARK), Cards(x, z), TINTS[shape % len(TINTS)]
    H = rng.uniform(6.3, 7.3) * s
    rt, n = TRUNK * s, 10
    lx, lz = rng.uniform(-0.08, 0.08) * s, rng.uniform(-0.08, 0.08) * s
    trunk = [(x + lx * (i / n) ** 1.5, H * i / n, z + lz * (i / n) ** 1.5) for i in range(n + 1)]
    _tube(b, trunk, [rt * (1.0 + 0.5 * (1.0 - i / n) ** 4) * (1.0 - 0.88 * i / n) + 0.01 for i in range(n + 1)], None, 10, bark)
    uniform, choice = rng.uniform, rng.choice

    def axis(y):
        k = min(1.0, y / H) * n
        i = min(n - 1, int(k))
        a, c = trunk[i], trunk[i + 1]
        return (a[0] + (c[0] - a[0]) * (k - i), a[1] + (c[1] - a[1]) * (k - i), a[2] + (c[2] - a[2]) * (k - i))

    def spray(c, sa, droop, h):
        cs, sn = math.cos(sa), math.sin(sa)
        k = 1.0 / math.sqrt(1.0 + droop * droop)
        down = (cs * k, -droop * k, sn * k)
        y = uniform(-0.55, 0.55)
        k = 1.0 / math.sqrt(1.0 + y * y)
        side = (-sn * k, y * k, cs * k)
        w = h * uniform(0.8, 0.95)
        if c[1] + down[1] * h - abs(side[1]) * w / 2 < LOW:
            return
        if ok is not None and not ok(c[0] + down[0] * h / 2, c[1] + down[1] * h / 2, c[2] + down[2] * h / 2, 0.1 + w / 2):
            return
        g = uniform(0.86, 1.06)
        col = (g * tint[0], g * tint[1] * uniform(0.97, 1.03), g * tint[2])
        cards.card(c, down, side, w, h, rng.randrange(3), col, _unit((c[0] - x, 0.55 + 0.9 * (c[1] / H - 0.5), c[2] - z)))

    def branch(p, heading, ln, f):
        up = uniform(0.02, 0.18) - 0.22 * (1.0 - f)                 # (low ones hang a little, high ones reach up)
        steps = max(2, round(ln / (0.42 * s)))
        pts = [p]
        for j in range(steps):
            heading += uniform(-0.08, 0.08)
            q = pts[-1]
            q = (q[0] + math.cos(heading) * math.cos(up) * ln / steps, q[1] + math.sin(up) * ln / steps,
                 q[2] + math.sin(heading) * math.cos(up) * ln / steps)
            up += -0.10 if j < steps - 2 else 0.12                   # (it sags, then the tip turns up)
            if q[1] < LOW + 0.2 or (ok is not None and not ok(q[0], q[1], q[2], 0.25)):
                break
            pts.append(q)
        if len(pts) < 2:
            return
        _tube(thin, pts, (0.036 - 0.02 * f) * s, 0.007 * s, 4, bark)
        h = uniform(0.85, 1.05) * s ** 0.5 * (0.72 + 0.28 * (1.0 - f))
        for j in range(1, len(pts)):
            a, q = pts[j - 1], pts[j]
            for m in range(2 if j < len(pts) - 1 else 3):
                k = uniform(0.05, 1.0)
                c = (a[0] + (q[0] - a[0]) * k, a[1] + (q[1] - a[1]) * k + 0.04, a[2] + (q[2] - a[2]) * k)
                spray(c, heading + (choice((-1, 1)) * uniform(0.25, 1.15) if m < 2 else uniform(-0.2, 0.2)), uniform(0.25, 0.75), h)

    y0 = (2.45 + uniform(0.0, 0.25)) * max(1.0, s ** 0.3)
    y, a0 = y0, uniform(0.0, 6.28)
    while y < H - 0.5 * s:
        f = (y - y0) / (H - y0)
        ln = (0.3 + 1.75 * (1.0 - f) ** 1.15) * s * uniform(0.9, 1.08)
        nb = 5 if f < 0.55 else 4
        for i in range(nb):
            branch(axis(y), a0 + i * 2 * math.pi / nb + uniform(-0.25, 0.25), ln, f)
        for i in range(3):                                          # (needles near the trunk, under the whorl)
            sa = uniform(0.0, 6.28)
            p = axis(y + 0.1)
            spray((p[0] + math.cos(sa) * 0.15, p[1], p[2] + math.sin(sa) * 0.15), sa, uniform(0.7, 1.3), 0.8 * s ** 0.5)
        a0 += 2.4
        y += (0.52 + 0.12 * rng.random()) * s ** 0.5 * (1.0 - 0.35 * f)
    top = trunk[-1]
    for i in range(4):                                              # (the leader at the very top: sprays pointing up)
        sa = a0 + i * 1.57
        h = 0.75 * s ** 0.5
        c = (top[0] + math.cos(sa) * 0.05, top[1] - 0.85 * h, top[2] + math.sin(sa) * 0.05)
        cards.card(c, _unit((math.cos(sa) * 0.25, 1.0, math.sin(sa) * 0.25)), (-math.sin(sa), 0.0, math.cos(sa)), 0.8 * h, h, 3,
                   tint, _unit((math.cos(sa), 0.8, math.sin(sa))))
    rng.shuffle(cards.list)                                         # (every n-th of them is a fair part of the crown)
    app.guard.circle(x, z, rt * 1.4, 0.0, y0)
    return cards


def _format():
    global _FMT
    if _FMT is None:
        a = GeomVertexArrayFormat()
        a.add_column(InternalName.get_vertex(), 3, Geom.NT_float32, Geom.C_point)
        a.add_column(InternalName.get_normal(), 3, Geom.NT_float32, Geom.C_normal)
        a.add_column(InternalName.get_color(), 4, Geom.NT_float32, Geom.C_color)
        a.add_column(InternalName.get_texcoord(), 2, Geom.NT_float32, Geom.C_texcoord)
        a.add_column(InternalName.make("corner"), 3, Geom.NT_float32, Geom.C_vector)
        a.add_column(InternalName.make("tree"), 4, Geom.NT_float32, Geom.C_other)
        _FMT = GeomVertexFormat.register_format(GeomVertexFormat(a))
    return _FMT


def _geom(name, fmt, data, idxs, lo, hi):
    """Flat float32 vertex rows, and lists of uint32 triangle corners into them -> a GeomNode for each list (all sharing
    the one table of vertices), with the bounds lo .. hi."""
    vd = GeomVertexData(name, fmt, Geom.UH_static)
    vd.unclean_set_num_rows(len(data) * 4 // fmt.get_array(0).get_stride())
    memoryview(vd.modify_array(0)).cast("B")[:] = memoryview(data).cast("B")
    nodes = []
    for idx in idxs:
        idx = memoryview(idx).cast("B")
        prim = GeomTriangles(Geom.UH_static)
        prim.set_index_type(Geom.NT_uint32)
        pa = prim.modify_vertices()
        pa.unclean_set_num_rows(idx.nbytes // 4)
        memoryview(pa).cast("B")[:] = idx
        g = Geom(vd)
        g.add_primitive(prim)
        node = GeomNode(name)
        node.add_geom(g)
        node.set_bounds(BoundingBox(Point3(*lo), Point3(*hi)))    # (cards grow when far away: some room for that)
        node.set_final(True)
        nodes.append(node)
    return nodes


def _pack(trees):
    """The cards of `trees` (Cards) -> vertex rows and triangles for the eyes, for the sun's camera, and the bounds."""
    data, idx, sdata, sidx = array("f"), array("I"), array("f"), array("I")
    xs, ys, zs = [], [], []
    n = ns = 0
    for c in trees:
        fx, fz = c.x, -c.z
        for num, ((mx, my, mz), a, b, cell, (cr, cg, cb), (nx, ny, nz)) in enumerate(c.list):
            mz, nz = -mz, -nz                                        # (game -> Ursina: z turns round)
            ax, ay, az, bx, by, bz = a[0], a[1], -a[2], b[0], b[1], -b[2]
            w = float(num % 10)
            (p0, q0), (p1, q1), (p2, q2), (p3, q3), (s0, s1, s2, s3, t0, t1) = _K[cell]
            # (the corners: hanging point left / right, then the tip right / left, each with its place on the card
            # (corner), the picture there and, in the alpha of the colour, how far down the card it is, for the breeze)
            o0 = (ax * p0 + bx * q0, ay * p0 + by * q0, az * p0 + bz * q0)
            o1 = (ax * p1 + bx * q1, ay * p1 + by * q1, az * p1 + bz * q1)
            o2 = (ax * p2 + bx * q2, ay * p2 + by * q2, az * p2 + bz * q2)
            o3 = (ax * p3 + bx * q3, ay * p3 + by * q3, az * p3 + bz * q3)
            data.extend((mx + o0[0], my + o0[1], mz + o0[2], nx, ny, nz, cr, cg, cb, 0.25, s0, t0, o0[0], o0[1], o0[2], fx, 0.0, fz, w,
                         mx + o1[0], my + o1[1], mz + o1[2], nx, ny, nz, cr, cg, cb, 0.25, s1, t0, o1[0], o1[1], o1[2], fx, 0.0, fz, w,
                         mx + o2[0], my + o2[1], mz + o2[2], nx, ny, nz, cr, cg, cb, 1.0, s2, t1, o2[0], o2[1], o2[2], fx, 0.0, fz, w,
                         mx + o3[0], my + o3[1], mz + o3[2], nx, ny, nz, cr, cg, cb, 1.0, s3, t1, o3[0], o3[1], o3[2], fx, 0.0, fz, w))
            idx.extend((n, n + 1, n + 2, n, n + 2, n + 3))
            n += 4
            xs.append(mx)
            ys.append(my)
            zs.append(mz)
            if num % SHADE_EVERY == 0:                              # (the shadow: a few cards, bigger)
                k = SHADE_BIG
                sdata.extend((mx + k * o0[0], my + k * o0[1], mz + k * o0[2], mx + k * o1[0], my + k * o1[1], mz + k * o1[2],
                              mx + k * o2[0], my + k * o2[1], mz + k * o2[2], mx + k * o3[0], my + k * o3[1], mz + k * o3[2]))
                sidx.extend((ns, ns + 1, ns + 2, ns, ns + 2, ns + 3))
                ns += 4
    return (data, _orders(idx, xs, zs), sdata, sidx, (min(xs) - 1.5, min(ys) - 1.5, min(zs) - 1.5),
            (max(xs) + 1.5, max(ys) + 1.5, max(zs) + 1.5))


def _orders(idx, xs, zs):
    """The triangles of the cards (6 corners a card; xs, zs: the middle of each) -> ORDERS lists of them, the k-th
    nearest first for a camera that faces k * 360 / ORDERS degrees (Needles.face)."""
    raw = idx.tobytes()
    cards = [raw[i:i + 24] for i in range(0, len(raw), 24)]
    out = []
    for k in range(ORDERS):
        c, s = math.cos(2 * math.pi * k / ORDERS), math.sin(2 * math.pi * k / ORDERS)
        out.append(b"".join([cards[i] for i in sorted(range(len(cards)), key=lambda i: xs[i] * c + zs[i] * s)]))
    return out


def _map_meshes(trees, parent):
    """The cards of `trees` (Cards) -> one Entity for the eyes, one for the sun's camera.  -> the eyes' ORDERS nodes"""
    data, idxs, sdata, sidx, lo, hi = _pack(trees)
    e = Entity(parent=parent, name="needles", ignore=True)
    orders = [e.attach_new_node(node) for node in _geom("needles", _format(), data, idxs, lo, hi)]
    e.hide(SHADOW_MASK)
    sh = Entity(parent=parent, name="needles_shadow", ignore=True)
    sh.attach_new_node(_geom("needles_shadow", GeomVertexFormat.get_v3(), sdata, [sidx], lo, hi)[0])
    sh.hide(MAIN_MASK | MIRROR_MASK)
    for x in (e, sh):
        x.shader = shade_shader if x is sh else needle_shader
        x.setTransparency(TransparencyAttrib.M_none if x is sh else TransparencyAttrib.M_multisample)
        x.setTwoSided(True)
        x.setBin("world", 0)
        x.set_shader_input("needles", _picture())
    return orders


# (for each picture: its corners as multiples of the half side and half length of a card, then u of the picture at the 4
# corners and v at the top and the tip)
_K = [((2 * lt - 1, -1.0), (2 * rt - 1, -1.0), (2 * rb - 1, 1.0), (2 * lb - 1, 1.0),
       ((c % 2) * 0.5 + 0.5 * lt, (c % 2) * 0.5 + 0.5 * rt, (c % 2) * 0.5 + 0.5 * rb, (c % 2) * 0.5 + 0.5 * lb,
        1.0 - (c // 2) * 0.5, 0.5 - (c // 2) * 0.5)) for c, (lt, rt, lb, rb) in enumerate(HULLS)]


class Needles:
    """The cards of all trees: of each map ORDERS nodes, the same cards in another order, of which one is drawn."""

    def __init__(self, orders):
        self.orders, self.k = orders, None
        self.face((1.0, 0.0, 0.0))

    def face(self, forward):
        """Draw the order that has the nearest cards first for a camera looking along `forward` (call it every frame)."""
        k = round(math.atan2(forward[2], forward[0]) * ORDERS / (2 * math.pi)) % ORDERS
        if k != self.k:
            self.k = k
            for nodes in self.orders:
                for i, node in enumerate(nodes):
                    (node.show if i == k else node.hide)()


def build_trees(app, trees, roots):
    """All the trees (nthu/trees.py) into the world: wood into app._chunks, the cards of each map under roots[map].
    -> their Needles"""
    maps = {}
    for x, z, s, shape in trees:
        maps.setdefault(zone_of(x, z), []).append(pine(app, x, z, s, shape))
    return Needles([_map_meshes(cs, roots[zn]) for zn, cs in sorted(maps.items())])

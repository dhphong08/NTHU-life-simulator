"""The trees of the kinds "pink" and "green" of nthu/trees.py.  Pink: after a photo of a pink shower tree (Cassia
bakeriana), branches that arch out and hang down, covered with pink and white flowers, a few young leaves, petals on the
grass.  Green: the same with leaves only (the row behind EECS).

The wood is tubes in the merged meshes of the world.  The flowers are cards - little squares with a picture of a cluster
of flowers (assets/blossom.png, drawn for this game) - that a breeze moves a little; lit at their corners only, so that a
pixel of them costs next to nothing.  Each tree has three meshes of them, with fewer and bigger cards the farther you are
(LEVELS), and one more that only throws the shadow.  Nothing of a tree grows into a wall or a street lamp, or hangs lower
than people are tall (_free).
"""

import math
import os
import random

from panda3d.core import Filename, LODNode, SamplerState, Texture, TransparencyAttrib
from ursina import Entity, Mesh, Shader

from nthu import service1 as S1
from nthu.world import CARR, CURB, FOOT, LAMPS, SIDE, SOLID_R, ZONE_WALLS

from .coords import U
from .humans import ASSETS
from .meshes import MAIN_MASK, MIRROR_MASK, SHADOW_MASK
from .shaders import LAMP_REACH, LAMP_Y
from .util import f4

BARK = (118, 98, 84)
TRUNK, TRUNK_GREEN = 0.23, 0.165               # the radius of the trunks (metres, of a tree of size 1)
LOW = 2.12                                     # the flowers hang no lower than this
PETALS = ((246, 196, 192), (240, 168, 166), (250, 222, 218))
LEVELS = ((0.0, 9.0, 1, 1.0), (9.0, 26.0, 2, 1.36), (26.0, 1e4, 5, 1.95))   # metres from ... to, every how many-th card, how much bigger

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
    vec4 pos = p3d_Vertex;
    float t = osg_FrameTime, k = 0.030 * p3d_Color.a;      // (a breeze: the tip of every cluster sways most)
    pos.xyz += k * vec3(sin(t * 1.3 + pos.x * 1.7 + pos.z), 0.35 * sin(t * 1.9 + pos.x * 2.3), cos(t * 1.1 + pos.z * 1.9));
    vec4 vp = p3d_ModelViewMatrix * pos;
    gl_Position = p3d_ModelViewProjectionMatrix * pos;
    v_view = vp.xyz;
    v_world = (p3d_ModelMatrix * pos).xyz;
    v_uv = p3d_MultiTexCoord0;
    vec3 N = normalize(p3d_NormalMatrix * p3d_Normal), L = normalize(p3d_LightSource[0].position.xyz);
    v_lit = light_tint * (0.72 + 0.40 * max((dot(N, L) + 0.55) / 1.55, 0.0));      // (thin petals: no shadows on them)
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
""".replace("LAMP_K", repr(1.0 / LAMP_REACH ** 2)).replace("LAMP_Y", repr(LAMP_Y))

_FRAG = """#version 150
uniform vec3 fog_color;
uniform vec2 fog_range;
uniform vec4 edge_a;
uniform vec4 edge_b;
uniform float edge_w;
uniform float mist;
uniform sampler2D blossom;
in vec2 v_uv;
in vec3 v_lit;
in vec3 v_view;
in vec3 v_world;
out vec4 p3d_FragColor;

void main() {
    vec4 t = texture(blossom, v_uv);
    float alpha = clamp((t.a - 0.40) / max(fwidth(t.a), 0.05) + 0.5, 0.0, 1.0);
    if (alpha < 0.1) discard;
    float far = length(v_view);
    float fog = clamp((far - fog_range.x) / (fog_range.y - fog_range.x), 0.0, 1.0);
    float past = max(edge_a.w * (dot(edge_a.xy, v_world.xz) - edge_a.z), edge_b.w * (dot(edge_b.xy, v_world.xz) - edge_b.z));
    fog = max(max(fog, smoothstep(0.0, edge_w, past)), mist * clamp((far - 3.5) / 5.0, 0.0, 1.0));
    p3d_FragColor = vec4(mix(t.rgb * v_lit, fog_color, fog), alpha);
}
"""

# (what the sun's camera sees of it: plain squares, a little smaller)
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

shade_shader = Shader(name="nthu_blossom_shade", language=Shader.GLSL, vertex=_SHADE_VERT, fragment=_SHADE_FRAG)
blossom_shader = Shader(name="nthu_blossom_shader", language=Shader.GLSL, vertex=_VERT, fragment=_FRAG)
_texture = None


def _picture():
    global _texture
    if _texture is None:
        t = _texture = Texture("blossom")
        t.read(Filename.from_os_specific(os.path.join(ASSETS, "blossom.png")))
        t.set_minfilter(SamplerState.FT_linear_mipmap_linear)
        t.set_magfilter(SamplerState.FT_linear)
        t.set_wrap_u(SamplerState.WM_clamp)
        t.set_wrap_v(SamplerState.WM_clamp)
    return _texture


def _unit(v):
    n = math.sqrt(sum(k * k for k in v)) or 1.0
    return tuple(k / n for k in v)


class Cards:
    """The cards of one tree, relative to its foot."""

    def __init__(self, x, z):
        self.x, self.z, self.list = x, z, []

    def card(self, p, down, side, w, h, cell, col, nrm):
        """A card hanging from p along `down`, w wide, h long; cell 0..2 = flowers, 3 = leaves."""
        self.list.append(((p[0] - self.x, p[1], p[2] - self.z), down, side, w, h, cell, col, nrm))

    def mesh(self, cards, k):
        v, n, c, uv, t = [], [], [], [], []
        for p, down, side, w, h, cell, col, nrm in cards:
            base = len(v)
            u0, v1 = (cell % 2) * 0.5, 1.0 - (cell // 2) * 0.5
            p = [p[i] - down[i] * h * (k - 1.0) * 0.5 for i in range(3)]     # (a bigger one round the same middle)
            for su, e in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
                q = [p[i] + side[i] * su * w * k / 2 + down[i] * h * k * e for i in range(3)]
                v.append((q[0], q[1], -q[2]))
                n.append((nrm[0], nrm[1], -nrm[2]))
                c.append((col[0], col[1], col[2], 0.25 + 0.75 * e))
                uv.append((u0 + 0.5 * (su + 1) / 2, v1 - 0.5 * e))
            t += [base, base + 1, base + 2, base, base + 2, base + 3]
        return Mesh(vertices=v, triangles=t, colors=c, normals=n, uvs=uv)

    def entity(self, parent):
        root = Entity(parent=parent, name="tree", position=U(self.x, 0.0, self.z), ignore=True)
        lod = root.attach_new_node(LODNode("flowers"))
        lod.hide(SHADOW_MASK)
        parts = []
        for near, far, every, k in LEVELS:
            lod.node().add_switch(far, near)
            e = Entity(parent=root, name="flowers", model=self.mesh(self.list[::every], k), ignore=True)
            e.reparent_to(lod)
            parts.append(e)
        shade = Entity(parent=root, name="flowers_shadow", model=self.mesh(self.list[::4], 1.25), ignore=True)
        shade.hide(MAIN_MASK | MIRROR_MASK)
        for e in parts + [shade]:
            e.shader, e.double_sided = shade_shader if e is shade else blossom_shader, True
            e.model.setTransparency(TransparencyAttrib.M_none if e is shade else TransparencyAttrib.M_multisample)
            e.setBin("world", 0)
            e.set_shader_input("blossom", _picture())


def _free(x, z):
    """-> f(px, py, pz, r): does nothing solid (a building, a lamp) stand within r there?  For a tree at (x, z)."""
    rects = [r for r in SOLID_R + S1.NO_BRANCHES if r not in ZONE_WALLS and r[0] - 6 < x < r[2] + 6 and r[1] - 6 < z < r[3] + 6]
    lamps = [l for l in LAMPS if math.hypot(l[0] - x, l[1] - z) < 7]

    def ok(px, py, pz, r):
        return (all(not (a - r < px < c + r and b - r < pz < d + r) for a, b, c, d in rects)
                and all(py > 4.6 or math.hypot(px - lx, pz - lz) > 0.55 + r for lx, lz in lamps))
    return ok


def _tube(b, pts, r0, r1, n, col):
    """A branch: a smooth tube along pts, getting thinner from r0 to r1 (or r0 = its radius at every point)."""
    out, nrm, tris = [], [], []
    for i, p in enumerate(pts):
        a, c = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        d = _unit([c[k] - a[k] for k in range(3)])
        h = (1.0, 0.0, 0.0) if abs(d[0]) < 0.8 else (0.0, 0.0, 1.0)
        u = _unit((h[1] * d[2] - h[2] * d[1], h[2] * d[0] - h[0] * d[2], h[0] * d[1] - h[1] * d[0]))
        w = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
        r = r0[i] if r1 is None else r0 + (r1 - r0) * i / (len(pts) - 1)
        for j in range(n):
            t = 2 * math.pi * j / n
            o = [u[k] * math.cos(t) + w[k] * math.sin(t) for k in range(3)]
            out.append(tuple(p[k] + o[k] * r for k in range(3)))
            nrm.append(tuple(o))
    for i in range(len(pts) - 1):
        for j in range(n):
            p, q = i * n + j, i * n + (j + 1) % n
            tris += [(p, q, p + n), (q, q + n, p + n)]
    b.smooth(out, nrm, tris, col)


def _knot(b, p, r, col, n=10, m=5):
    """A round end: the fork of a trunk, where the branches leave it."""
    pts, nrm, tris = [], [], []
    for i in range(m + 1):
        a = math.pi / 2 * i / m
        for j in range(n):
            t = 2 * math.pi * j / n
            o = (math.cos(a) * math.cos(t), math.sin(a), math.cos(a) * math.sin(t))
            pts.append(tuple(p[k] + o[k] * r for k in range(3)))
            nrm.append(o)
    for i in range(m):
        for j in range(n):
            q, w = i * n + j, i * n + (j + 1) % n
            tris += [(q, q + n, w), (w, q + n, w + n)]
    b.smooth(pts, nrm, tris, col)


def blossom_tree(app, x, z, s, tone, green=False):
    """A tree of size s at (x, z); tone chooses its shape; green: leaves instead of flowers.  -> its cards"""
    rng = random.Random(1000 * tone + int(x * 37) + int(z * 91))
    b, thin, ok = app._chunks.at(x, z), app._chunks.at(x, z, "trim"), _free(x, z)
    bark, cards = f4(BARK), Cards(x, z)
    fork = 1.85 * s
    lx, lz = rng.uniform(-0.12, 0.12) * s, rng.uniform(-0.12, 0.12) * s
    trunk = [(x + lx * (i / 6) ** 1.5 + 0.03 * s * math.sin(i * 1.35 + tone), fork * i / 6, z + lz * i / 6 + 0.03 * s * math.sin(i * 1.05 + 2 * tone))
             for i in range(7)]
    rt = (TRUNK_GREEN if green else TRUNK) * s
    _tube(b, trunk, [rt * (1.0 + 0.55 * (1.0 - i / 6) ** 4 - 0.34 * (i / 6) ** 2) for i in range(7)], None, 12, bark)     # (wider at its foot)
    _knot(b, trunk[-1], 0.66 * rt, bark)
    top = trunk[-1]
    crown = (x, fork + 1.2 * s, z)

    def clusters(p, heading, k):
        """Flowers (or a few leaves) hanging at p."""
        out = _unit((p[0] - crown[0], 0.6 * (p[1] - crown[1]) + 0.8, p[2] - crown[2]))
        for _ in range(k):
            leaf = green or rng.random() < 0.11
            h = rng.uniform(0.46, 0.66) * s ** 0.5
            w = h * (0.86 if leaf else rng.uniform(0.82, 1.0))
            a = rng.uniform(0.0, math.pi)
            side = (math.cos(a), rng.uniform(-0.2, 0.2), math.sin(a))
            down = _unit((math.cos(heading) * rng.uniform(-0.1, 0.7), -1.0, math.sin(heading) * rng.uniform(-0.1, 0.7)))
            q = [p[0] + rng.uniform(-0.16, 0.16), p[1] + rng.uniform(0.02, 0.22), p[2] + rng.uniform(-0.16, 0.16)]
            if q[1] - h < LOW:                                      # (as long as there is room over your head)
                q[1] = min(q[1] + 0.25, LOW + h)
            if q[1] - h < LOW - 0.02 or not ok(q[0], q[1] - h / 2, q[2], 0.14 + w / 2):
                continue
            g = rng.uniform(0.88, 1.06)
            col = ((g * 0.44, g * 0.56, g * 0.40) if green else (g, g, g)) if leaf else (g, g * rng.uniform(0.93, 1.02), g * rng.uniform(0.93, 1.02))
            cards.card(q, down, _unit(side), w, h, 3 if leaf else rng.randrange(3), col, out)

    def grow(p, heading, up, ln, n, droop, r):
        """The points of a branch from p: it arches over and hangs down; it ends at a wall, a lamp, over your head."""
        pts = [p]
        for j in range(n):
            step = ln / n
            heading += rng.uniform(-0.18, 0.18)
            q = pts[-1]
            q = (q[0] + math.cos(heading) * math.cos(up) * step, q[1] + math.sin(up) * step, q[2] + math.sin(heading) * math.cos(up) * step)
            up -= rng.uniform(*droop(j))
            if (up < 0.0 and q[1] < LOW + 0.28) or not ok(q[0], q[1], q[2], r):
                break
            pts.append(q)
        return pts, heading

    def twig(p, heading, ln, r):
        pts, heading = grow(p, heading, rng.uniform(0.05, 0.45), ln, 4, lambda j: (0.28, 0.48), 0.30)
        if len(pts) < 2:
            return False
        _tube(thin, pts[::2] if len(pts) % 2 else pts, r, r * 0.4, 3, bark)
        for i in range(1, len(pts)):
            clusters(pts[i], heading, 2 if i == len(pts) - 1 else 1)
            if i > 1 and rng.random() < 0.5:                        # (a little side twig, too thin to draw)
                a = heading + rng.choice((-1, 1)) * rng.uniform(0.5, 1.1)
                d = ln * rng.uniform(0.25, 0.4)
                clusters((pts[i][0] + math.cos(a) * d, pts[i][1] - 0.1, pts[i][2] + math.sin(a) * d), a, 1)
        return True

    limbs, a0 = 5 if green else 7, rng.uniform(0.0, 6.28)
    for i in range(limbs):
        tall = i % 2 == 0                                           # (every other one goes up into the crown first)
        up, ln = (rng.uniform(1.15, 1.40), rng.uniform(2.7, 3.3) * s) if tall else (rng.uniform(0.70, 1.0), rng.uniform(2.1, 2.6) * s)
        heading = a0 + i * 2 * math.pi / limbs + rng.uniform(-0.3, 0.3)
        pts, heading = grow(top, heading, up, ln, 8, lambda j, t=tall: (0.11, 0.33) if j > 2 or not t else (0.04, 0.13), 0.34)
        if len(pts) < 2:
            continue
        for j in range(2, len(pts)):
            if j >= 5:
                clusters(pts[j], heading, 1)
            for sd in (-1, 1):
                if rng.random() < (0.55 if green else 0.72):
                    twig(pts[j], heading + sd * rng.uniform(0.45, 1.1), rng.uniform(0.8, 1.35) * s, 0.018 * s)
        m, thick = len(pts) - 1, 0.018 * s                          # (thick where it leaves the trunk)
        radii = [thick + (0.56 * rt - thick) * (1.0 - j / m) ** 1.6 for j in range(m + 1)]
        if not twig(pts[-1], heading, rng.uniform(0.8, 1.2) * s, thick):
            radii[-1] = 0.2 * thick                                 # (nothing grows on from here: a pointed end)
        _tube(b, pts, radii, None, 7, bark)
    rng.shuffle(cards.list)                                         # (every n-th of them is a fair part of the crown)
    if not green:
        _petals(app, x, z, s, rng, ok)
    app.guard.circle(x, z, rt * 1.15, 0.0, fork)
    return cards


def _petals(app, x, z, s, rng, ok):
    """Petals on the ground."""
    g = app._chunks.at(x, z, "ground")
    for _ in range(int(60 * s)):
        a, rr = rng.uniform(0.0, 6.28), 2.3 * s * math.sqrt(rng.random())
        px, pz = x + math.cos(a) * rr, z + math.sin(a) * rr
        if not ok(px, 0.0, pz, 0.1) or any(r[0] - 0.1 < px < r[2] + 0.1 and r[1] - 0.1 < pz < r[3] + 0.1 for r in CARR + FOOT):
            continue
        y = (CURB if any(r[0] < px < r[2] and r[1] < pz < r[3] for r in SIDE) else 0.01) + 0.015
        r, t = rng.uniform(0.022, 0.04), rng.uniform(0.0, 6.28)
        c, sn = math.cos(t) * r, math.sin(t) * r
        g.ground([(px - c, pz - sn), (px + sn * 0.6, pz - c * 0.6), (px + c, pz + sn), (px - sn * 0.6, pz + c * 0.6)], y, f4(rng.choice(PETALS)))

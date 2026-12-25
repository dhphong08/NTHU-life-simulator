"""The beds: a soft blanket and a pillow (your dorm room, the hospital).

The blanket is one fine mesh, the same for every bed; a vertex shader drapes it: over the mattress, down its sides, and -
while somebody lies in the bed - over the body, whose chest lifts it a little with every breath.  How far up it is
pulled (made, pushed down to the foot, up to the shoulders) comes from the scene (nthu.activities.bed_cover).
Bed-local metres: x across, y up, z towards the foot; the origin is where the bed's `bed` point is (interiors._bed).
"""

import math

from panda3d.core import OmniBoundingVolume
from ursina import Entity, Mesh, Shader, Vec3, Vec4

from .coords import U
from .meshes import SHADOW_MASK
from .shaders import _FRAG_HEAD, _FRAG_LIGHT, _VERT_HEAD, _VERT_TAIL

MADE = (-0.36, 0.0, 0.0, 1.0)                  # a made bed: (its upper edge, somebody lies in it 0 .. 1, the breath, how big they are)
NX, NZ = 40, 56                                # the mesh: squares across / along

_VERT = _VERT_HEAD + """
uniform vec4 cover;               // the upper edge (z), somebody lies in it, the breath (-1 .. 1), how big they are
uniform float half_w;             // half the mattress's width, less a little (0.80 on a 1.7 m bed)
out vec2 v_uv;

const float TOP = 0.5, FOOT = 0.93, RAD = 0.055, HANG = 0.20;

float ridge(float x, float w, float h) {                   // a soft ridge, w wide
    float a = abs(x) / w;
    return h * (1.0 - smoothstep(0.25, 1.0, a));
}

float body(float x, float z) {                             // how far somebody lying on the back lifts it
    z = -0.95 + (z + 0.95) / cover.w;                       // (somebody smaller: from the shoulders down to the feet)
    float chest = smoothstep(-1.15, -0.95, z) * (1.0 - smoothstep(-0.50, -0.20, z));
    float belly = smoothstep(-0.80, -0.55, z) * (1.0 - smoothstep(-0.30, 0.15, z));
    float legs = smoothstep(-0.70, -0.45, z) * (1.0 - smoothstep(0.46, 0.66, z));
    float toes = smoothstep(0.26, 0.46, z) * (1.0 - smoothstep(0.54, 0.72, z));
    float h = chest * ridge(x, 0.50, 0.275 + 0.011 * cover.z);
    h = max(h, belly * ridge(x, 0.50, 0.255 + 0.006 * cover.z));
    float t = smoothstep(-0.35, 0.25, z);                   // (thighs, then calves)
    h = max(h, legs * ridge(x, 0.42 - 0.08 * t, mix(0.235, 0.150, t)));
    h = max(h, legs * mix(0.255, 0.175, t) * max(ridge(x - 0.115, 0.24, 1.0), ridge(x + 0.115, 0.24, 1.0)));
    h = max(h, toes * ridge(x, 0.36, 0.265));
    h = max(h, chest * ridge(abs(x) - 0.30, 0.18, 0.135));  // (the arms beside it)
    return h;
}

float drop(float t) {                                      // past an edge of the mattress: round it and down
    if (t <= 0.0) return 0.0;
    float a = t / RAD;
    return a < 1.5708 ? RAD * (1.0 - cos(a)) : RAD + (t - RAD * 1.5708);
}

float past(float t) {
    return t <= 0.0 ? t : RAD * sin(min(t / RAD, 1.5708));
}

vec3 cloth(vec2 q) {                                       // q: across (-1 .. 1), along (0: the upper edge .. 1: the foot)
    float ex = abs(q.x) * (half_w + RAD * 1.5708 + HANG) - half_w;
    float z0 = cover.x, len = FOOT + RAD * 1.5708 + HANG - z0;
    float zz = z0 + q.y * len, ez = zz - FOOT;
    float x = sign(q.x) * (half_w + past(ex)), z = FOOT + past(ez);
    float fold = clamp((z0 - 0.0) / 0.6, 0.0, 1.0);        // (pushed down to the foot: thick)
    float h = 0.045 + 0.10 * fold * (1.0 - smoothstep(0.0, 0.5, abs(z - z0 - 0.16)));
    h += cover.y * body(x, z);
    h += 0.006 * sin(x * 9.0 + z * 4.0) * sin(z * 7.0 - x * 2.0) + 0.004 * sin(x * 23.0 - z * 11.0);   // (a few folds)
    float rim = q.y * len;                                  // the upper edge: thick, turned under
    h += 0.016 * smoothstep(0.0, 0.03, rim) * (1.0 - smoothstep(0.13, 0.15, rim));
    h *= mix(0.35, 1.0, smoothstep(0.0, 0.035, rim));
    float y = TOP + h - drop(ex) - drop(ez);
    return vec3(x, max(y, 0.10), z);
}

void main() {
    vec2 q = p3d_Vertex.xy;
    vec3 c = cloth(q), dx = cloth(q + vec2(0.02, 0.0)) - cloth(q - vec2(0.02, 0.0)), dz = cloth(q + vec2(0.0, 0.015)) - cloth(q - vec2(0.0, 0.015));
    vec3 n = normalize(cross(dz, dx) + vec3(0.0, 1e-5, 0.0));
    vec4 pos = vec4(c.x, c.y, -c.z, 1.0);                  // (the z mirror: see coords.py)
    vec3 nrm = vec3(n.x, n.y, -n.z);
    v_col = vec4(1.0);
    v_uv = vec2(q.x, q.y * (FOOT + RAD * 1.5708 + HANG - cover.x));
""" + _VERT_TAIL

_FRAG = _FRAG_HEAD + """
uniform vec3 blanket;
in vec2 v_uv;

void main() {
    vec3 col = v_uv.y < 0.14 ? vec3(0.93, 0.93, 0.95) : blanket;     // (the sheet, folded over the upper edge)
    float seam = abs(v_uv.y - 0.14);
    col *= 1.0 - 0.18 * (1.0 - smoothstep(0.0, 0.012, seam));
    vec4 base = vec4(col, 1.0) * p3d_ColorScale;
    float em = emissive;
""" + _FRAG_LIGHT + """
    p3d_FragColor = vec4(mix(c, fog_color, fog), 1.0);
}
"""

blanket_shader = Shader(name="nthu_blanket_shader", language=Shader.GLSL, vertex=_VERT, fragment=_FRAG,
                        default_input={"emissive": 0.0, "half_w": 0.80})


def _blanket_mesh():
    verts, tris = [], []
    for j in range(NZ + 1):
        v = j / NZ
        v = v * v * 0.55 + v * 0.45                                 # (finer at the upper edge)
        for i in range(NX + 1):
            verts.append((2.0 * i / NX - 1.0, v, 0.0))
    for j in range(NZ):
        for i in range(NX):
            a, b = j * (NX + 1) + i, (j + 1) * (NX + 1) + i
            tris += (a, b, a + 1, a + 1, b, b + 1)
    return Mesh(vertices=verts, triangles=tris, normals=[(0, 1, 0)] * len(verts), colors=[(1, 1, 1, 1)] * len(verts))


class Blanket(Entity):
    def __init__(self, parent, x, z, rgb255, y=0.0, width=1.7):
        super().__init__(parent=parent, model=_blanket_mesh(), shader=blanket_shader, double_sided=True, name="blanket", ignore=True)
        self.position = U(x, y, z)                                  # (y: a loft bed's height; width: the mattress's)
        self.set_shader_input("half_w", width / 2 - 0.05)
        self.hide(SHADOW_MASK)
        self.node().set_bounds(OmniBoundingVolume())                # (the shader drapes it)
        self.node().set_final(True)
        self.set_shader_input("blanket", Vec3(*(c / 255.0 for c in rgb255)))
        self.now = None
        self.drape(MADE)

    def drape(self, cover):
        if cover != self.now:
            self.now = cover
            self.set_shader_input("cover", Vec4(*cover))


def pillow(b, x, y, z, w, d, h, col, nu=28, nv=12):
    """A pillow standing on y, into the mesh builder b (soft: smooth normals)."""

    def pw(c, e):
        return math.copysign(abs(c) ** e, c)
    pts, nrm, tris = [], [], []
    for i in range(nv + 1):
        a = math.pi * (i / nv - 0.5)
        for j in range(nu + 1):
            t = 2.0 * math.pi * j / nu
            ca, sa, ct, stt = math.cos(a), math.sin(a), math.cos(t), math.sin(t)
            px, pz, py = pw(ca, 0.45) * pw(ct, 0.4), pw(ca, 0.45) * pw(stt, 0.4), pw(sa, 0.9)
            py *= (1.0 - 0.45 * abs(px * pz) ** 2) * (1.0 - 0.18 * max(abs(px), abs(pz)) ** 3)     # (thinner at the corners)
            nx, ny, nz = pw(ca, 1.5) * pw(ct, 1.6) / w, pw(sa, 1.1) / h, pw(ca, 1.5) * pw(stt, 1.6) / d
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            pts.append((x + px * w / 2, y + h / 2 + py * h / 2, z + pz * d / 2))
            nrm.append((nx / ln, ny / ln, nz / ln))
    for i in range(nv):
        for j in range(nu):
            p, q = i * (nu + 1) + j, (i + 1) * (nu + 1) + j
            tris += [(p, q, p + 1), (p + 1, q, q + 1)]
    b.smooth(pts, nrm, tris, col)

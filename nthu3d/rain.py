"""Rain on the graphics card: thousands of drops, and where each one hits the ground a splash - a few droplets thrown
up and out that fall back, a ring spreading on the wet ground; on a lake a bigger ring and a little jet in its middle.

The drops used to be boxes that Python moved and wrote into the movers' batch every frame (weather.py): a few hundred
cost a millisecond or two.  Here one static mesh holds N_MAX drops and their splashes, and the vertex shader works out
where everything is from the time alone:

    * drop i falls from TOP metres to the ground at its own speed, over and over (a fixed dice roll per drop: where,
      how fast, when), drifting with the wind; its x and z wrap round a square of 2 AREA metres round the eye, so the
      drops stay where they are in the world while you walk through them, and never run out;
    * the moment it reaches the ground is known too: for SPLASH_T seconds after that its splash is drawn there.

Python only sets a few numbers a frame (Rain.update): the eye, the time, how many drops, how slanted, the bus you
ride (no rain inside it).  Coordinates in the shader are the game's (x east, y up, z south); the z mirror into
Ursina is the last step.  Nothing here casts a shadow; it is drawn after the sky and before the glass (bin "rain").
"""

import math
from array import array

from panda3d.core import (CullBinManager, Geom, GeomEnums, GeomNode, GeomTriangles, GeomVertexArrayFormat, GeomVertexData,
                          GeomVertexFormat, InternalName, OmniBoundingVolume, TransparencyAttrib, Vec2, Vec3, Vec4)
from ursina import Entity, Shader

from nthu import lake as LK
from nthu.world import KUNMING_C, KUNMING_R, LAKE_C, LAKE_R

from .meshes import SHADOW_MASK

N_MAX = 6144                    # drops (each with its splash) the mesh holds
AREA, TOP = 16.0, 10.0          # the drops live within AREA metres of the eye (x and z), from the ground up to TOP
DROP_L, DROP_W = 0.75, 0.013     # a drop's streak: how long, how thick (far ones: at least a pixel, fainter)
SPLASH_R = 11.0                 # splashes only this near to the eye
SPLASH_PARTS = 5                # a ring and four droplets
Y_GROUND, Y_WATER = 0.085, 0.072   # where splashes are: over every kind of ground (render_world: up to 0.078), on a
#                                    lake (render_world.Y_LAKE 0.065, its ripples 0.075)

CullBinManager.get_global_ptr().add_bin("rain", CullBinManager.BT_fixed, 27)   # (after the sky 25, before glass 30)

_HASH = """
uint hash(uint x) {
    x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16;
    return x;
}
float h1(uint x) { return float(hash(x) & 0xffffffU) / 16777216.0; }
"""

_VERT = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform vec3 r_eye;             // the camera
uniform vec4 r_k;               // (seconds, drops shown, slant: metres sideways per metre down, metres a pixel 1 m away)
uniform vec2 r_wind;            // the way the wind blows (unit, on the ground)
uniform vec4 r_shel_a;          // the bus you ride: (x, z, sin, cos of its heading)
uniform vec3 r_shel_b;          // (half width, half length, roof); half width 0: no bus
uniform vec4 r_lake0;           // the water: ellipses (x, z, rx, rz) - Cheng Kung Lake, Kun Ming Lake -
uniform vec4 r_lake1;
uniform vec4 r_isle;            // ... and the island in Cheng Kung Lake (not water)
in vec4 p3d_Vertex;             // corner (x -1 / 1; y 0 / 1 along a drop, -1 / 1 on a splash), part (-1 drop, 0 ring,
in float rid;                   // 1.. droplets); which drop
out vec2 v_uv;
out float v_a;
out float v_part;
out float v_dist;
""" + _HASH + """
const float A = AREA_, H = TOP_, L = DROP_L_, W0 = DROP_W_, SR = SPLASH_R_;

bool water(vec2 p) {
    vec2 a = (p - r_lake0.xy) / r_lake0.zw, b = (p - r_lake1.xy) / r_lake1.zw, c = (p - r_isle.xy) / r_isle.zw;
    return (dot(a, a) < 1.0 && dot(c, c) > 1.0) || dot(b, b) < 1.0;
}

bool sheltered(vec3 p) {
    if (r_shel_b.x <= 0.0) return false;
    vec2 d = p.xz - r_shel_a.xy;
    float along = d.x * r_shel_a.z + d.y * r_shel_a.w, across = d.x * r_shel_a.w - d.y * r_shel_a.z;
    return abs(across) < r_shel_b.x && abs(along) < r_shel_b.y && p.y < r_shel_b.z;
}

vec2 wrapped(vec2 p) { return r_eye.xz + mod(p - r_eye.xz + A, 2.0 * A) - A; }

vec3 facing(vec3 c, vec2 corner, float size) {       // a little square turned to the eye
    vec3 to_eye = r_eye - c;
    vec3 sd = normalize(cross(vec3(0.0, 1.0, 0.0), to_eye));
    vec3 up = normalize(cross(to_eye, sd));
    return c + (sd * corner.x + up * corner.y) * size * 0.5;
}

void main() {
    v_uv = p3d_Vertex.xy;
    v_part = p3d_Vertex.z;
    v_a = 0.0;
    v_dist = 0.0;
    gl_Position = vec4(0.0, 0.0, 2.0, 1.0);          // (not drawn: outside the view)
    if (rid >= r_k.y) return;
    uint s = uint(rid) * 16u;
    float t = r_k.x;
    float v = 8.0 + 3.0 * h1(s + 3u);                // metres a second
    float m = mod(h1(s + 2u) * H + v * t, H);        // metres fallen since it left the top
    vec2 base = vec2(h1(s), h1(s + 1u)) * 2.0 * A;
    vec2 drift = r_wind * r_k.z;
    vec3 P;
    float a;
    if (p3d_Vertex.z < -0.5) {                       // the drop: a streak along its way, turned to the eye
        vec2 xz = wrapped(base + drift * (v * t));
        vec3 head = vec3(xz.x, H - m, xz.y);
        vec3 dir = normalize(vec3(drift.x, -1.0, drift.y));
        vec3 to_eye = r_eye - head;
        float dist = length(to_eye);
        float w = max(W0, dist * r_k.w * 1.5);
        vec3 side = normalize(cross(dir, to_eye)) * (w * 0.5);
        P = head - dir * (L * p3d_Vertex.y) + side * p3d_Vertex.x;
        a = 0.7 * (W0 / w) * smoothstep(A, A - 3.0, length(xz - r_eye.xz)) * smoothstep(0.35, 1.2, dist);
        if (sheltered(head)) return;
        v_dist = dist;
    } else {                                         // where it hit the ground, m / v seconds ago: the splash
        float tau = m / v;
        vec2 xz = wrapped(base + drift * (v * t - m));
        bool wet = water(xz);
        float life = wet ? 0.8 : 0.42;
        float gy = wet ? Y_WATER_ : Y_GROUND_;
        float dn = length(xz - r_eye.xz);
        if (tau > life || dn > SR || sheltered(vec3(xz.x, gy, xz.y))) return;
        float k = tau / life;
        if (p3d_Vertex.z < 0.5) {                    // the ring, spreading flat on the ground / the water
            float rr = wet ? mix(0.05, 0.36, sqrt(k)) : mix(0.02, 0.12, sqrt(k));
            P = vec3(xz.x + p3d_Vertex.x * rr * 1.25, gy, xz.y + p3d_Vertex.y * rr * 1.25);
            a = (wet ? 0.65 : 0.45) * (1.0 - k);
        } else {                                     // a droplet: thrown up and out, and back down
            uint j = uint(p3d_Vertex.z);
            float ang = 6.2831853 * h1(s + 4u + j);
            float out_v = (wet ? 0.25 : 0.45) + 0.35 * h1(s + 8u + j);
            float up_v = (wet ? 0.6 : 0.75) + 0.6 * h1(s + 12u + j);
            if (wet && j == 1u) { out_v = 0.0; up_v = 1.3; }       // (on the water: a little jet in the middle)
            float yy = up_v * tau - 4.9 * tau * tau;
            if (yy < 0.0) return;
            vec3 c = vec3(xz.x + cos(ang) * out_v * tau, gy + yy, xz.y + sin(ang) * out_v * tau);
            float size = max(0.02, length(r_eye - c) * r_k.w * 1.8);
            P = facing(c, p3d_Vertex.xy, size);
            a = 0.85 * min(1.0, 0.03 / size);
        }
        a *= smoothstep(SR, SR - 2.5, dn);
        v_dist = length(r_eye - P);
    }
    v_a = a;
    gl_Position = p3d_ModelViewProjectionMatrix * vec4(P.x, P.y, -P.z, 1.0);
}
""".replace("AREA_", repr(AREA)).replace("TOP_", repr(TOP)).replace("DROP_L_", repr(DROP_L)).replace(
    "DROP_W_", repr(DROP_W)).replace("SPLASH_R_", repr(SPLASH_R)).replace("Y_WATER_", repr(Y_WATER)).replace(
    "Y_GROUND_", repr(Y_GROUND))

_FRAG = """#version 150
uniform vec3 light_tint;
uniform vec3 fog_color;
uniform vec2 fog_range;
in vec2 v_uv;
in float v_a;
in float v_part;
in float v_dist;
out vec4 p3d_FragColor;

void main() {
    float a = v_a;
    if (v_part < -0.5) {                             // a streak: soft at its sides, fading towards its tail
        a *= (1.0 - v_uv.x * v_uv.x) * (1.0 - 0.7 * v_uv.y);
    } else if (v_part < 0.5) {                       // a ring
        a *= 1.0 - smoothstep(0.0, 0.16, abs(length(v_uv) * 1.25 - 1.0));
    } else {                                         // a droplet: round
        a *= 1.0 - smoothstep(0.45, 1.0, length(v_uv));
    }
    if (a < 0.004) discard;
    vec3 base = vec3(0.80, 0.86, 0.97);
    vec3 c = mix(base * light_tint * 0.85, base, 0.3);
    float fog = clamp((v_dist - fog_range.x) / (fog_range.y - fog_range.x), 0.0, 1.0);
    p3d_FragColor = vec4(mix(c, fog_color, fog), a);
}
"""

rain_shader = Shader(name="nthu_rain_shader", language=Shader.GLSL, vertex=_VERT, fragment=_FRAG)


def _geom(n):
    """n drops (4 corners each), then n splashes (SPLASH_PARTS squares of 4 corners each)."""
    af = GeomVertexArrayFormat()
    af.add_column(InternalName.get_vertex(), 3, Geom.NT_float32, Geom.C_point)
    af.add_column(InternalName.make("rid"), 1, Geom.NT_float32, Geom.C_other)
    vd = GeomVertexData("rain", GeomVertexFormat.register_format(GeomVertexFormat(af)), Geom.UH_static)
    data, idx = array("f"), array("I")
    k = 0
    for i in range(n):
        for cx, cy in ((-1.0, 0.0), (1.0, 0.0), (1.0, 1.0), (-1.0, 1.0)):
            data.extend((cx, cy, -1.0, float(i)))
        idx.extend((k, k + 1, k + 2, k, k + 2, k + 3))
        k += 4
    for i in range(n):
        for part in range(SPLASH_PARTS):
            for cx, cy in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)):
                data.extend((cx, cy, float(part), float(i)))
            idx.extend((k, k + 1, k + 2, k, k + 2, k + 3))
            k += 4
    vd.unclean_set_num_rows(k)
    vd.modify_array(0).modify_handle().copy_data_from(data)
    prim = GeomTriangles(Geom.UH_static)
    prim.set_index_type(GeomEnums.NT_uint32)
    prim.modify_vertices().modify_handle().copy_data_from(idx)
    geom = Geom(vd)
    geom.add_primitive(prim)
    return geom


class Rain:
    def __init__(self, parent):
        self.ent = Entity(parent=parent, name="rain", shader=rain_shader)
        self.ent.ignore = True
        node = GeomNode("rain")
        node.add_geom(_geom(N_MAX))
        node.set_bounds(OmniBoundingVolume())                   # (the shader places everything: never cull it)
        node.set_final(True)
        self.ent.attach_new_node(node)
        self.ent.hide(SHADOW_MASK)
        self.ent.set_transparency(TransparencyAttrib.M_alpha)
        self.ent.set_depth_write(False)
        self.ent.set_two_sided(True)
        self.ent.set_bin("rain", 0)
        e = self.ent
        e.set_shader_input("r_eye", Vec3(0, 0, 0))
        e.set_shader_input("r_k", Vec4(0, 0, 0, 0.001))
        e.set_shader_input("r_wind", Vec2(1, 0))
        e.set_shader_input("r_shel_a", Vec4(0, 0, 0, 1))
        e.set_shader_input("r_shel_b", Vec3(0, 0, 0))
        e.set_shader_input("r_lake0", Vec4(LAKE_C[0], LAKE_C[1], LAKE_R[0], LAKE_R[1]))
        e.set_shader_input("r_lake1", Vec4(KUNMING_C[0], KUNMING_C[1], KUNMING_R[0], KUNMING_R[1]))
        e.set_shader_input("r_isle", Vec4(LK.ISLE_C[0], LK.ISLE_C[1], LK.ISLE_R[0] + LK.EDGE_W, LK.ISLE_R[1] + LK.EDGE_W))
        self.on = None

    def update(self, n, eye, t, slant, wind, px_k, shelter=None):
        """n drops (0: no rain), around the eye (game coordinates), at t seconds; shelter = (x, z, heading, half
        width, half length, roof) of a bus, or None."""
        on = n > 0
        if on != self.on:
            self.on = on
            self.ent.enabled = on
        if not on:
            return
        e = self.ent
        e.set_shader_input("r_eye", Vec3(*eye))
        e.set_shader_input("r_k", Vec4(t, min(n, N_MAX), slant, px_k))
        e.set_shader_input("r_wind", Vec2(*wind))
        if shelter:
            x, z, h, hw, hl, top = shelter
            e.set_shader_input("r_shel_a", Vec4(x, z, math.sin(h), math.cos(h)))
            e.set_shader_input("r_shel_b", Vec3(hw, hl, top))
        else:
            e.set_shader_input("r_shel_b", Vec3(0, 0, 0))

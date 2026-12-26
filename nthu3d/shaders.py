"""The world shader: the pygame lighting formula, now on the graphics card, plus real sun shadows.

pygame version (RenderBaseMixin.lit):   colour * bright * tint * (0.42 + 0.58 * max(0, n . sun))
here:                                   the same, with the sun term darkened where the shadow map says "in shadow",
                                        warm light from the nearest street lamps at night, and fog towards the sky.

Uniforms set once on the world root (all world meshes inherit them, see render_base.LightingMixin):
    light_tint   bright * tint                       shadow_k   0 (night) .. 1 (day): how much shadows show
    fog_color    sky colour at the horizon           fog_range  (start, end) in metres
    lamp_k       0 (day) .. 1 (night)
    lamp_map     two texels per square metre from lamp_org on: the street lamps that light it (render_world.lamp_map)
    edge_a/b     the edges of the map you are on (render_world.show_zone): (nx, nz, c, on) in Ursina coordinates,
                 dot((nx, nz), xz) - c = metres past that edge; edge_w = over how many metres it fades into the mist
    mist         0 .. 1: the mist outside the bus while it carries you from one map to another
Per mesh:
    emissive     1 = glows by itself, not shaded (lit windows, lamp heads, traffic lights)

box_shader is the same lighting for the moving things (people, bikes, dogs ...): see batch.py.  Its vertex shader
builds every box from 4 texels of a float texture (axis x 3 + centre, colour + glow) - Python only writes those
16 numbers per box and the whole crowd is one draw call.
"""

from panda3d.core import Shader as PandaShader
from ursina import Shader

LAMP_Y, LAMP_REACH = 3.3, 6.0                              # a street lamp's light: how high it is, how far it goes (metres)

_LIGHT = """
uniform struct {
    vec4 position;
    sampler2DShadow shadowMap;
    mat4 shadowViewMatrix;
} p3d_LightSource[1];
"""

_VERT_HEAD = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform mat4 p3d_ModelMatrix;
uniform mat3 p3d_NormalMatrix;
""" + _LIGHT + """
in vec4 p3d_Vertex;
in vec3 p3d_Normal;
in vec4 p3d_Color;

out vec3 v_norm;
out vec3 v_wnorm;
out vec3 v_world;
out vec3 v_view;
out vec4 v_col;
out vec4 v_shad;
"""

_VERT_TAIL = """
    vec4 vp = p3d_ModelViewMatrix * pos;
    gl_Position = p3d_ModelViewProjectionMatrix * pos;
    v_view = vp.xyz;
    v_norm = normalize(p3d_NormalMatrix * nrm);
    v_wnorm = normalize(mat3(p3d_ModelMatrix) * nrm);
    v_world = (p3d_ModelMatrix * pos).xyz;
    // look the shadow up a little in front of the surface: no "shadow acne" stripes on sunlit walls
    v_shad = p3d_LightSource[0].shadowViewMatrix * vec4(vp.xyz + v_norm * 0.08, 1.0);
}
"""

_VERT = _VERT_HEAD + """
void main() {
    vec4 pos = p3d_Vertex;
    vec3 nrm = p3d_Normal;
    v_col = p3d_Color;
""" + _VERT_TAIL

_VERT_BOX = _VERT_HEAD + """
uniform sampler2D boxes;          // row i = box i: (axis U, centre x) (axis V, centre y) (axis W, centre z) (rgb, glow)

void main() {
    int i = gl_VertexID / 24;     // the template mesh is 24 vertices (6 faces x 4) of a unit cube per box
    vec4 a = texelFetch(boxes, ivec2(0, i), 0);
    vec4 b = texelFetch(boxes, ivec2(1, i), 0);
    vec4 c = texelFetch(boxes, ivec2(2, i), 0);
    vec3 U = a.xyz, V = b.xyz, W = c.xyz;
    vec3 lp = p3d_Vertex.xyz;
    vec4 pos = vec4(vec3(a.w, b.w, c.w) + U * lp.x + V * lp.y + W * lp.z, 1.0);
    vec3 n = p3d_Normal;          // a face of the unit cube -> the matching face of this box (axes are orthogonal)
    vec3 nrm = U * (n.x / max(dot(U, U), 1e-12)) + V * (n.y / max(dot(V, V), 1e-12)) + W * (n.z / max(dot(W, W), 1e-12));
    v_col = texelFetch(boxes, ivec2(3, i), 0);
""" + _VERT_TAIL

_FRAG_HEAD = """#version 150
""" + _LIGHT + """
uniform vec4 p3d_ColorScale;
uniform vec3 light_tint;
uniform float shadow_k;
uniform vec3 fog_color;
uniform vec2 fog_range;
uniform sampler2D lamp_map;
uniform vec2 lamp_org;
uniform float lamp_k;
uniform float emissive;
uniform vec4 edge_a;
uniform vec4 edge_b;
uniform float edge_w;
uniform float mist;

in vec3 v_norm;
in vec3 v_wnorm;
in vec3 v_world;
in vec3 v_view;
in vec4 v_col;
in vec4 v_shad;

out vec4 p3d_FragColor;

float lamp_light(vec2 at, vec3 W) {
    vec3 d = vec3(at.x, LAMP_Y, at.y) - v_world;
    float f = clamp(1.0 - dot(d, d) * LAMP_K, 0.0, 1.0);
    return f * f * (0.35 + 0.65 * max(dot(W, normalize(d)), 0.0));
}
""".replace("LAMP_K", repr(1.0 / LAMP_REACH ** 2)).replace("LAMP_Y", repr(LAMP_Y))

_FRAG_LIGHT = """
    vec3 N = normalize(v_norm);
    vec3 L = normalize(p3d_LightSource[0].position.xyz);
    float ndl = max(dot(N, L), 0.0);
    float sh = 1.0;
    if (shadow_k > 0.0 && ndl > 0.0) {
        sh = mix(1.0, textureProj(p3d_LightSource[0].shadowMap, v_shad), shadow_k);
    }
    vec3 c = base.rgb * light_tint * (0.42 + 0.58 * ndl * sh);
    if (lamp_k > 0.0) {                                   // pools of warm light under the street lamps
        ivec2 cell = ivec2(floor(v_world.xz - lamp_org)), size = textureSize(lamp_map, 0);
        size.y /= 2;                                      // (the third and the fourth lamp: in the upper half of the picture)
        if (cell.x >= 0 && cell.y >= 0 && cell.x < size.x && cell.y < size.y) {
            vec4 near = texelFetch(lamp_map, cell, 0);    // (the two nearest lamps that reach this square metre: x z x z)
            if (near.x > -9000.0) {
                vec3 W = normalize(v_wnorm);
                float warm = lamp_light(near.xy, W);
                if (near.z > -9000.0) {
                    warm += lamp_light(near.zw, W);
                    vec4 more = texelFetch(lamp_map, cell + ivec2(0, size.y), 0);
                    if (more.x > -9000.0)
                        warm += lamp_light(more.xy, W);
                    if (more.z > -9000.0)
                        warm += lamp_light(more.zw, W);
                }
                c += base.rgb * vec3(1.0, 0.86, 0.55) * min(warm, 1.2) * lamp_k;
            }
        }
    }
    c = mix(c, base.rgb, em);
    float fog = clamp((length(v_view) - fog_range.x) / (fog_range.y - fog_range.x), 0.0, 1.0);
    // past the edge of the map you are on, everything fades into the mist
    float past = max(edge_a.w * (dot(edge_a.xy, v_world.xz) - edge_a.z), edge_b.w * (dot(edge_b.xy, v_world.xz) - edge_b.z));
    fog = max(fog, smoothstep(0.0, edge_w, past));
    // the bus crossing into another map: mist outside the windows (the cabin around you stays clear)
    fog = max(fog, mist * clamp((length(v_view) - 3.5) / 5.0, 0.0, 1.0));
"""

_FRAG = _FRAG_HEAD + """
void main() {
    vec4 base = v_col * p3d_ColorScale;
    float em = emissive;
""" + _FRAG_LIGHT + """
    p3d_FragColor = vec4(mix(c, fog_color, fog), base.a);
}
"""

_FRAG_BOX = _FRAG_HEAD + """
void main() {
    vec4 base = vec4(v_col.rgb, 1.0) * p3d_ColorScale;
    float em = max(emissive, v_col.a);                    // (a box can glow: screens, lights, hearts)
""" + _FRAG_LIGHT + """
    p3d_FragColor = vec4(mix(c, fog_color, fog), 1.0);
}
"""

# Tiled walls and paving (Hsin Dorm), white plaster that stays white in the shade (Service Center 1; the white
# square tiles of Feng Yun too): the world shader with the joints between the tiles worked out per pixel - which
# kind of tile is in the colour's alpha (TILE).  Joints thinner than a pixel fade into their average: no flicker.
TILE = {"white": 0.1, "cream": 0.2, "square": 0.3, "pink": 0.4, "red": 0.6, "paving": 0.8}

_VERT_TILE = _VERT_HEAD + """
out vec2 v_uv;                    // metres along the wall and up it (on the ground: x, z)

void main() {
    vec4 pos = p3d_Vertex;
    vec3 nrm = p3d_Normal;
    v_col = p3d_Color;
    v_uv = abs(nrm.y) > 0.6 ? pos.xz : vec2(dot(pos.xz, vec2(-nrm.z, nrm.x) / max(length(nrm.xz), 1e-3)), pos.y);
""" + _VERT_TAIL

_FRAG_TILE = _FRAG_HEAD + """
in vec2 v_uv;

vec3 tiled(vec3 col, float kind) {
    if (kind < 0.15) return col * 1.4;                    // (white plaster)
    vec2 size = vec2(0.21, 0.105);                        // (metres: cream tiles)
    float grout = 0.012, dark = 0.74;
    if (kind > 0.7) { size = vec2(0.24, 0.12); grout = 0.01; dark = 0.8; }
    else if (kind > 0.5) { size = vec2(0.2, 0.2); grout = 0.016; dark = 0.62; }
    else if (kind > 0.25 && kind < 0.35) { size = vec2(0.17, 0.17); grout = 0.014; dark = 0.7; col *= 1.3; }
    else if (kind > 0.3) { size = vec2(0.18, 0.07); grout = 0.009; dark = 0.8; }
    vec2 g = v_uv / size, w = max(fwidth(g), vec2(1e-4));
    if (kind > 0.7) {                                     // paving: zigzag stripes of red and grey bricks
        vec2 c = (floor(g) + 0.5) * size;
        float zig = step(0.5, fract((c.x + abs(fract(c.y / 1.92) - 0.5) * 1.92) / 1.44));
        col = mix(col, vec3(0.50, 0.49, 0.46), mix(zig, 0.5, clamp(max(w.x * 0.53, w.y * 0.26) - 0.2, 0.0, 1.0)));
    }
    vec2 d = 0.5 - abs(fract(g) - 0.5), lw = vec2(grout * 0.5) / size;
    vec2 m = mix(clamp((lw - d) / w + 0.5, 0.0, 1.0), 2.0 * lw, clamp(w * 1.4 - 0.4, 0.0, 1.0));
    return col * mix(1.0, dark, 1.0 - (1.0 - m.x) * (1.0 - m.y));
}

void main() {
    vec4 base = vec4(tiled(v_col.rgb, v_col.a) * p3d_ColorScale.rgb, 1.0);
    float em = 0.0;
""" + _FRAG_LIGHT + """
    p3d_FragColor = vec4(mix(c, fog_color, fog), 1.0);
}
"""

world_shader = Shader(name="nthu_world_shader", language=Shader.GLSL, vertex=_VERT, fragment=_FRAG,
                      default_input={"emissive": 0.0})
tile_shader = Shader(name="nthu_tile_shader", language=Shader.GLSL, vertex=_VERT_TILE, fragment=_FRAG_TILE,
                     default_input={"emissive": 0.0})
box_shader = Shader(name="nthu_box_shader", language=Shader.GLSL, vertex=_VERT_BOX, fragment=_FRAG_BOX,
                    default_input={"emissive": 0.0})


def shape_shader(name, verts):
    """The box shader for another template shape, of `verts` vertices (batch.py: balls, rods, rings)."""
    return Shader(name=f"nthu_{name}_shader", language=Shader.GLSL, vertex=_VERT_BOX.replace("gl_VertexID / 24", f"gl_VertexID / {verts}"),
                  fragment=_FRAG_BOX, default_input={"emissive": 0.0})

# ---------------------------------------------------------------------------------------------- people (humans.py)
# A skinned person: `inst` row = who and where (7 texels, humans.Humans.add), `poses` / `dyn` row = the pose (2 texels a
# bone: quaternion, joint; a negative row number means `dyn`), `rest` = the joints of the model at rest.
_VERT_PEOPLE = _VERT_HEAD.replace("in vec4 p3d_Color;", """in vec2 p3d_MultiTexCoord0;
in vec2 mat;                      // layer of `layers`, what it is (SLOT; stubble: 11 + 0.9 x how dense)
in vec4 bidx;
in vec4 bwgt;
in vec3 mblink;
in vec3 mmouth;
in vec3 msmile;
uniform sampler2D inst;
uniform sampler2D poses;
uniform sampler2D dyn;
uniform vec4 rest[19];
uniform mat4 p3d_ModelViewMatrixInverse;
uniform float inst_base;
uniform float bits_layer;
out vec3 v_uv;
flat out int v_slot;
flat out vec3 v_tint;
flat out vec3 v_hair;
out float v_dense;
out vec3 v_fur;
""") + """
vec4 bone(int row, int x) {
    return row < 0 ? texelFetch(dyn, ivec2(x, -1 - row), 0) : texelFetch(poses, ivec2(x, row), 0);
}

vec3 turn(vec4 q, vec3 v) {
    vec3 t = 2.0 * cross(q.xyz, v);
    return v + q.w * t + cross(q.xyz, t);
}

vec4 qmul(vec4 a, vec4 b) {
    return vec4(a.w * b.xyz + b.w * a.xyz + cross(a.xyz, b.xyz), a.w * b.w - dot(a.xyz, b.xyz));
}

vec4 g_head, g_neck;                                       // (how the head and the neck are turned: to look at you)

void skin(int row, int row2, float t, vec3 v, vec3 n, out vec3 p, out vec3 m) {
    // (between two poses: each bone is blended first, so the body is worked out once instead of twice)
    p = vec3(0.0);
    m = vec3(0.0);
    for (int i = 0; i < 4; i++) {
        float w = bwgt[i];
        if (w > 0.0) {
            int b = int(bidx[i] + 0.5);
            vec4 q = bone(row, b * 2);
            vec3 o = bone(row, b * 2 + 1).xyz;
            if (t > 0.001) {
                vec4 q2 = bone(row2, b * 2);
                q = normalize(mix(q, dot(q, q2) < 0.0 ? -q2 : q2, t));
                o = mix(o, bone(row2, b * 2 + 1).xyz, t);
            }
            if (b == 4) q = qmul(q, g_head);
            else if (b == 3) q = qmul(q, g_neck);
            p += w * (turn(q, v - rest[b].xyz) + o);
            m += w * turn(q, n);
        }
    }
}

void main() {
    int i = int(inst_base + 0.5) + gl_InstanceID;
    vec4 a = texelFetch(inst, ivec2(0, i), 0);            // where, heading
    vec4 b = texelFetch(inst, ivec2(1, i), 0);            // pose, other pose, how much of it, blob
    vec4 c2 = texelFetch(inst, ivec2(2, i), 0);           // shirt, glow
    vec4 c3 = texelFetch(inst, ivec2(3, i), 0);           // trousers, blink
    vec4 c4 = texelFetch(inst, ivec2(4, i), 0);           // hair, mouth
    vec4 c5 = texelFetch(inst, ivec2(5, i), 0);           // skin of the head, of the body, smile, which part is drawn (0: all)
    vec4 c6 = texelFetch(inst, ivec2(6, i), 0);           // bag (or hat), a hat is on
    vec4 c7 = texelFetch(inst, ivec2(7, i), 0);           // the head's turn: sideways, down; how far the right, the left hand is closed
    g_neck = vec4(0.0, sin(c7.r * 0.2), 0.0, cos(c7.r * 0.2));
    g_head = qmul(vec4(0.0, sin(c7.r * 0.5), 0.0, cos(c7.r * 0.5)), vec4(sin(c7.g * 0.5), 0.0, 0.0, cos(c7.g * 0.5)));
    int slot = int(mat.y + 0.01);
    v_dense = (mat.y - float(slot)) / 0.9;
    int j = int(bidx.x + 0.5);
    vec3 v = p3d_Vertex.xyz, n = p3d_Normal;
    if (slot == 5 && (j == 8 || j == 12)) {               // (the skin of a hand: those columns close it - humans._with_fists)
        float grip = j == 8 ? c7.a : c7.b;
        v += mblink * grip;
        n += mmouth * grip;
    } else
        v += mblink * c3.a + mmouth * c4.a + msmile * c5.b;
    if ((slot == 3 || slot == 11) && c6.a > 0.5) {        // (hair under a hat: pressed flat)
        float sz = rest[4].y / 1.657;                      // (how big the body is)
        vec3 mid = vec3(0.0, 1.72, 0.055) * sz;
        float hy = p3d_Vertex.y / sz;
        v -= (v - mid) * (slot == 3 ? 0.25 * clamp((hy - 1.728) / 0.03, 0.0, 1.0) + 0.20 * clamp((hy - 1.745) / 0.02, 0.0, 1.0)
                                    : 0.03 * clamp((hy - 1.74) / 0.02, 0.0, 1.0));
    }
    vec3 p, m;
    skin(int(floor(b.r + 0.5)), int(floor(b.g + 0.5)), b.b, v, n, p, m);
    if (c5.a > 0.5) {                                       // only a part of the body: the rest shrinks into a joint
        int to = 3;
        bool keep = j == 3 || j == 4;                       // 1: the head (tucked in)
        if (c5.a > 1.5) {                                   // 2: arms and thighs (your own, on a bike)
            keep = (j >= 6 && j <= 8) || (j >= 10 && j <= 13) || j == 16;
            bool left = p3d_Vertex.x > 0.0;
            to = (j == 14 || j == 15) ? 14 : ((j == 17 || j == 18) ? 17 : (p3d_Vertex.y > 0.615 * rest[4].y ? (left ? 6 : 10) : (left ? 13 : 16)));
        }
        if (!keep)
            p = bone(int(floor(b.r + 0.5)), to * 2 + 1).xyz;
    }
    float cs = cos(a.a), sn = sin(a.a);
    vec4 pos = vec4(a.x + p.x * cs + p.z * sn, a.y + p.y, -(a.z - p.x * sn + p.z * cs), 1.0);
    vec3 nrm = normalize(vec3(m.x * cs + m.z * sn, m.y, -(-m.x * sn + m.z * cs)));
    if (slot == 1) {                                        // (the lower end of a top: a little nearer to the eye, or the trousers under it come through)
        vec3 e = (p3d_ModelViewMatrixInverse * vec4(0.0, 0.0, 0.0, 1.0)).xyz - pos.xyz;
        pos.xyz += e * (0.02 / max(length(e), 0.1)) * clamp((1.16 - p3d_Vertex.y * 1.657 / rest[4].y) / 0.06, 0.0, 1.0);
    }
    vec2 uv = p3d_MultiTexCoord0;
    float layer = mat.x;
    if (slot == 4)
        layer = c5.r;
    else if (slot == 5) {
        float code = floor(c5.g + 0.5);
        layer = floor(code / 4.0);
        float q = code - 4.0 * layer;
        uv += vec2(mod(q, 2.0) * 0.5, 0.5 - floor(q / 2.0) * 0.5);
    }
    if (slot == 11) {                                       // (short hair on the head's own skin: where in the dots' picture)
        v_fur = vec3(vec2(p3d_Vertex.x * 0.6 + p3d_Vertex.z, p3d_Vertex.y + p3d_Vertex.x * 0.12) * vec2(11.8, 23.3), layer);
        layer = c5.r;
    }
    v_uv = vec3(uv, layer);
    v_slot = slot;
    v_tint = slot == 1 ? c2.rgb : (slot == 2 ? c3.rgb : (slot == 8 ? c6.rgb : c4.rgb));
    v_hair = c4.rgb;
    v_col = vec4(1.0, 1.0, 1.0, c2.a);
""" + _VERT_TAIL

_FRAG_PEOPLE = _FRAG_HEAD + """
uniform sampler2DArray layers;
in vec3 v_uv;
flat in int v_slot;
flat in vec3 v_tint;
flat in vec3 v_hair;
in float v_dense;
in vec3 v_fur;

void main() {
    vec4 t = texture(layers, v_uv);
    vec4 base = vec4(t.rgb, 1.0);
    float em = max(emissive, v_col.a);
    float wrap = 0.12, gloss = 0.0, power = 24.0, alpha = 1.0;
    if (v_slot == 1 || v_slot == 2 || v_slot == 8 || v_slot == 10) {       // clothes: the wearer's colour where the picture says so
        base.rgb *= mix(vec3(1.0), mix(v_tint, vec3(dot(v_tint, vec3(0.3, 0.59, 0.11))), 0.14) * 1.22 + 0.015, t.a);
        base.rgb *= 1.0 - 0.45 * smoothstep(0.1, 0.5, dot(normalize(v_norm), normalize(v_view)));     // (the inside, in a wide sleeve)
        gloss = 0.04;
    } else if (v_slot == 3) {                              // hair
        if (t.a < 0.12) discard;
        alpha = clamp((t.a - HAIR_CUT) / max(fwidth(t.a), 0.02) + 0.5, 0.0, 1.0);
        if (alpha < 0.05) discard;
        vec3 hc = mix(v_tint, vec3(dot(v_tint, vec3(0.3, 0.59, 0.11))), 0.15);
        base.rgb = (hc * 0.88 + 0.012) * clamp(t.rgb / 0.45, 0.30, 1.22);
        wrap = 0.25; gloss = 0.15; power = 18.0;
    } else if (v_slot == 11) {                             // short hair: dots on the skin, as many as it is dense (far away: a tint)
        float px = max(length(dFdx(v_fur.xy)), length(dFdy(v_fur.xy))) * 400.0;
        vec2 q = abs(mod(v_fur.xy + 1.0, 2.0) - 1.0);
        vec4 d = texture(layers, vec3(0.506 + q.x * 0.488, 0.006 + q.y * 0.238, v_fur.z));
        float dots = mix(clamp((d.a - (1.0 - v_dense)) / 0.20 + 0.5, 0.0, 1.0) * smoothstep(0.0, 0.08, v_dense), v_dense, clamp(px * 0.30 - 0.25, 0.0, 1.0));
        dots = mix(dots, 1.0, smoothstep(0.975, 1.0, v_dense));            // (under long hair: no skin between the dots)
        vec3 hc = (mix(v_tint, vec3(dot(v_tint, vec3(0.3, 0.59, 0.11))), 0.15) * 0.88 + 0.012) * clamp(d.rgb / 0.45, 0.30, 1.22);
        base.rgb = mix(t.rgb, hc, dots);
        wrap = 0.30; gloss = 0.07 - 0.04 * dots; power = 14.0;
    } else if (v_slot == 7) {                              // eyebrows, lashes
        alpha = clamp((t.a - 0.30) / max(fwidth(t.a), 0.22) + 0.5, 0.0, 1.0);
        if (alpha < 0.12) discard;                          // (fine hairs: soft edges)
        base.rgb = min(v_tint * 0.62, vec3(0.34, 0.30, 0.27)) * (t.rgb / 0.40) + vec3(0.075, 0.05, 0.04);
    } else if (v_slot == 4 || v_slot == 5) {               // skin
        wrap = 0.30; gloss = 0.07; power = 14.0;
    } else if (v_slot == 6) {                              // eyes
        wrap = 0.5; gloss = 0.9; power = 90.0;
    } else if (v_slot == 9) {
        gloss = 0.10; power = 30.0;
    }
""" + _FRAG_LIGHT.replace("vec3 N = normalize(v_norm);", "vec3 N = normalize(v_norm);\n    if (TWO_SIDED > 0.0 && dot(N, v_view) > 0.0) N = normalize(mix(-N, N, TWO_SIDED));").replace(
    "float ndl = max(dot(N, L), 0.0);", "float ndl = max((dot(N, L) + wrap) / (1.0 + wrap), 0.0);") + """
    vec3 E = normalize(-v_view);
    float spec = pow(max(dot(N, normalize(L + E)), 0.0), power) * gloss * (0.25 + 0.75 * sh);
    float rim = pow(1.0 - max(dot(N, E), 0.0), 3.0) * 0.10;
    c += (vec3(spec) + base.rgb * rim) * light_tint * (1.0 - em);
    if (v_slot == 4 || v_slot == 5)                        // light shines a little through the skin's edge of shadow
        c += base.rgb * vec3(0.07, 0.015, 0.006) * light_tint * smoothstep(0.0, 0.25, ndl) * (1.0 - smoothstep(0.25, 0.6, ndl)) * (1.0 - em);
    p3d_FragColor = vec4(mix(c, fog_color, fog), alpha);
}
"""

_VERT_BLOB = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform sampler2D inst;
uniform sampler2D poses;
uniform sampler2D dyn;
in vec4 p3d_Vertex;
out vec2 v_p;
out float v_k;
out vec3 v_view;

void main() {
    vec4 a = texelFetch(inst, ivec2(0, gl_InstanceID), 0);
    vec4 b = texelFetch(inst, ivec2(1, gl_InstanceID), 0);
    int row = int(floor(b.r + 0.5));                        // (under the middle of the body: the hip and the chest)
    vec3 hip = row < 0 ? texelFetch(dyn, ivec2(1, -1 - row), 0).xyz : texelFetch(poses, ivec2(1, row), 0).xyz;
    vec3 che = row < 0 ? texelFetch(dyn, ivec2(5, -1 - row), 0).xyz : texelFetch(poses, ivec2(5, row), 0).xyz;
    vec2 ext = vec2(0.40, 0.34 + 0.5 * abs(che.z - hip.z));
    vec3 p = vec3(p3d_Vertex.x * ext.x + hip.x, 0.012, p3d_Vertex.z * ext.y + 0.5 * (hip.z + che.z) + 0.04);
    float cs = cos(a.a), sn = sin(a.a);
    vec4 pos = vec4(a.x + p.x * cs + p.z * sn, a.y + p.y, -(a.z - p.x * sn + p.z * cs), 1.0);
    v_p = p3d_Vertex.xz;
    v_k = b.a;
    v_view = (p3d_ModelViewMatrix * pos).xyz;
    gl_Position = p3d_ModelViewProjectionMatrix * pos;
}
"""

_FRAG_BLOB = """#version 150
uniform vec2 fog_range;
in vec2 v_p;
in float v_k;
in vec3 v_view;
out vec4 p3d_FragColor;

void main() {
    float d = length(v_p);
    float fog = clamp((length(v_view) - fog_range.x) / (fog_range.y - fog_range.x), 0.0, 1.0);
    float a = v_k * 0.50 * pow(clamp(1.0 - d, 0.0, 1.0), 1.4) * (1.0 - fog);
    if (a < 0.004) discard;
    p3d_FragColor = vec4(0.02, 0.02, 0.03, a);
}
"""


def _people(cut, two_sided):
    return PandaShader.make(PandaShader.SL_GLSL, _VERT_PEOPLE,
                            _FRAG_PEOPLE.replace("HAIR_CUT", cut).replace("TWO_SIDED", two_sided))


people_shader = _people("0.0", "0.0")                      # skin, clothes, shoes, eyes
people_hair_shader = _people("0.38", "0.6")                # hair, eyebrows, lashes: see-through, seen from both sides
blob_shader = PandaShader.make(PandaShader.SL_GLSL, _VERT_BLOB, _FRAG_BLOB)


# ---------------------------------------------------------------------------------------------- mirrors (mirror.py)
# The glass: what the mirror's camera saw, taken where this point is on the screen; plain grey glass when it is off.
_VERT_GLASS = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
in vec4 p3d_Vertex;
out vec4 v_clip;
out vec3 v_p;

void main() {
    v_p = p3d_Vertex.xyz;
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    v_clip = gl_Position;
}
"""
_FRAG_GLASS = """#version 150
uniform sampler2D reflection;
uniform float refl_on;
in vec4 v_clip;
in vec3 v_p;
out vec4 p3d_FragColor;

void main() {
    vec3 glass = vec3(0.46, 0.53, 0.56) + 0.05 * sin(v_p.y * 3.0 + v_p.x + v_p.z);
    vec3 seen = texture(reflection, v_clip.xy / v_clip.w * 0.5 + 0.5).rgb * vec3(0.95, 0.98, 0.98) + vec3(0.008, 0.012, 0.014);
    p3d_FragColor = vec4(mix(glass, seen, refl_on), 1.0);
}
"""
glass_shader = PandaShader.make(PandaShader.SL_GLSL, _VERT_GLASS, _FRAG_GLASS)

"""The sky: its colours, the clouds, the sun, the moon and the stars.

It is drawn after everything solid (bin "sky": only the pixels where you see it cost anything), in this order: a dome
round the eye with the colours and the clouds, the stars (a little square each), the moon and the sun (a square each,
with the glow round them).  Stars, moon and sun look up the clouds before them themselves (_CLOUDS), so they show only
where the clouds let them through.  The numbers come from the clock and the weather, as the light of the world does
(render_base.update_light):
    by day    the sun runs from the east through the south to the west, the moon follows at night
    weather   SKY: how much of the sky the clouds cover, how dark they are, how fast they drift
The clouds are one picture (assets/clouds.jpg, it repeats seamlessly): a layer high above you.
"""

import math
import os
import random

from panda3d.core import ColorBlendAttrib, Filename, OmniBoundingVolume, PNMImage, SamplerState, Texture
from ursina import Entity, Mesh, Shader, Vec2, Vec3, Vec4, camera, scene, window

from .humans import ASSETS
from .meshes import SHADOW_MASK
from .util import mix, smooth

SKY_R = 900.0
# weather -> clouds: how much they cover (0 .. 1), how dark they are (0 white .. 1 rain), how fast they drift, haze (what
# it swallows of the sun, the moon and the stars on top of the clouds)
SKY = {"sunny": (0.30, 0.0, 0.5, 0.0), "cloudy": (0.72, 0.28, 0.7, 0.10), "lrain": (0.94, 0.70, 0.9, 0.80),
       "hrain": (1.0, 0.95, 1.4, 1.0), "wind": (0.40, 0.06, 5.0, 0.0), "typhoon": (1.0, 1.15, 5.5, 1.0),
       "menu": (0.55, 0.40, 0.5, 0.3)}      # (the main menu's own: a sunset between rain clouds)
WIND = (0.8, 0.6)                           # the way they drift (as the leaves: weather.WIND; game x, z)
DRIFT, DRIFT_H = 0.0016, 0.03               # ... pictures a second (x the speed) / an hour of game time (a sleep: other clouds)
SUNRISE, SUNSET = 5.75, 18.5                # (the sky is at its reddest at 06:00 and 18:30: render_base.update_light)
MOONRISE, MOON_ARC = 17.0, 14.0             # the moon is up from 17:00 to 07:00
SUN_R, MOON_R = 0.030, 0.034                # how big they look (radians)
SUN_GLOW, MOON_GLOW = 0.17, 0.15            # ... with the glow round them
STARS = 5200
POLE = (0.0, math.sin(math.radians(24.8)), math.cos(math.radians(24.8)))    # the stars turn round it (north, Hsinchu's latitude)

_CLOUDS = """
uniform sampler2D clouds;          // red: how thick, green / blue: brighter to the east / the north
uniform vec4 cloud;                // how thick a cloud starts, 1 / how soft its rim is, 1 / how much more makes it dark; how much they show (the bus's mist)
uniform vec2 cloud_drift;

vec4 cloud_at(vec3 d) {            // (how much it hides, how thick it is, brighter to the east, to the north)
    vec2 p = vec2(d.x, -d.z) / (max(d.y, 0.0) + 0.16);
    vec3 t = textureLOD(clouds, p * 0.21 - cloud_drift).rgb;
    float a = clamp((t.r - cloud.x) * cloud.y, 0.0, 1.0);
    a = a * a * (3.0 - 2.0 * a) * clamp(d.y * 5.6 - 0.11, 0.0, 1.0) * cloud.w;
    return vec4(a, clamp((t.r - cloud.x - 0.05) * cloud.z, 0.0, 1.0), t.gb * 2.0 - 1.0);
}
"""

# the dome: all that changes slowly is worked out at the corners of its (fine) mesh
_VERT = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform vec3 top;
uniform vec3 bot;
uniform vec3 sun_dir;
uniform vec4 sun_col;              // rgb, how much of it shows
uniform float sun_low;             // 1: near the horizon (a wide red glow)
uniform vec3 moon_dir;
uniform float moon_k;
uniform vec4 cloud;
uniform vec2 cloud_drift;
in vec4 p3d_Vertex;
out vec3 v_col;                    // the sky without clouds
out vec3 v_rim;                    // the light on their rims
out vec3 v_uv;                     // where in the cloud picture, how much they show (they fade at the horizon)

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    vec3 d = normalize(p3d_Vertex.xyz), s = d - sun_dir, m = d - moon_dir;
    float y = max(d.y, 0.0), a = dot(s, s), b = dot(m, m);
    float over = clamp(d.y * 25.0 + 0.25, 0.0, 1.0);       // (nothing shines below the horizon)
    float sun = sun_col.a * over * (0.6 * exp(-2.6 * a) + 0.4 * exp(-12.0 * a));
    float moon = moon_k * over * (0.35 * exp(-5.0 * b) + 0.65 * exp(-18.0 * b));
    v_col = mix(mix(bot, top, pow(y, 0.6)), sun_col.rgb, sun * (0.24 + 0.40 * sun_low)) + vec3(0.06, 0.07, 0.10) * moon;
    v_rim = sun_col.rgb * (sun * 0.22) + vec3(0.10, 0.11, 0.13) * moon;
    v_uv = vec3(vec2(d.x, -d.z) / (y + 0.16) * 0.21 - cloud_drift, clamp(d.y * 5.6 - 0.11, 0.0, 1.0) * 0.96 * cloud.w);
}
"""

_FRAG = """#version 150
uniform sampler2D clouds;
uniform vec4 cloud;
uniform vec2 light_xz;             // where the light on the clouds comes from (east, north)
uniform vec3 cloud_lit;
uniform vec3 cloud_dark;
in vec3 v_col;
in vec3 v_rim;
in vec3 v_uv;
out vec4 p3d_FragColor;

void main() {
    vec3 t = texture(clouds, v_uv.xy).rgb;                 // white where the light falls, grey where they are thick
    float r = t.r - cloud.x, a = clamp(r * cloud.y, 0.0, 1.0), thick = clamp((r - 0.05) * cloud.z, 0.0, 1.0);
    float side = clamp(dot(t.gb * 2.0 - 1.0, light_xz), -1.0, 1.0);
    vec3 c = mix(cloud_lit, cloud_dark, clamp(thick * 0.62 - side * 0.38 + 0.06, 0.0, 1.0)) + v_rim * (1.0 - thick);
    c = mix(v_col, c, a * a * (3.0 - 2.0 * a) * v_uv.z);
    c += (fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(0.06711, 0.00584)))) - 0.5) / 255.0;    // (no bands in the dark)
    p3d_FragColor = vec4(c, 1.0);
}
"""

_STAR_VERT = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform vec3 star_x;               // the sky turned round the pole: its three axes
uniform vec3 star_y;
uniform vec3 star_z;
uniform float star_k;
uniform float px;                  // one pixel, in radians
uniform float now;
""" + _CLOUDS.replace("textureLOD(clouds, p * 0.21 - cloud_drift)", "textureLod(clouds, p * 0.21 - cloud_drift, 0.0)") + """
in vec4 p3d_Vertex;                // where (a unit vector)
in vec4 p3d_Color;                 // how bright, how it twinkles (how fast, when), -
in vec2 p3d_MultiTexCoord0;        // the corner
out vec2 v_c;
out vec3 v_col;

void main() {
    vec3 s = p3d_Vertex.xyz, d = vec3(dot(star_x, s), dot(star_y, s), dot(star_z, s));
    float k = star_k * smoothstep(0.0, 0.25, d.y);
    if (k > 0.0)
        k *= 1.0 - cloud_at(d).x;
    if (k < 0.01) {                                        // (behind a cloud, below the horizon)
        gl_Position = vec4(0.0, 0.0, 2.0, 1.0);
        return;
    }
    vec3 u = normalize(cross(d, vec3(0.31, 0.11, 0.94))), v = cross(d, u);
    float mag = p3d_Color.r;
    v_c = p3d_MultiTexCoord0 * 2.2;
    gl_Position = p3d_ModelViewProjectionMatrix * vec4((d + (u * v_c.x + v * v_c.y) * px * (0.62 + 0.75 * mag)) * SKY_R, 1.0);
    v_col = mix(vec3(0.84, 0.90, 1.0), vec3(1.0, 0.93, 0.82), p3d_Color.a) * (0.24 + 1.1 * mag) * k
            * (0.8 + 0.2 * sin(now * (1.5 + 3.0 * p3d_Color.g) + p3d_Color.b * 6.28));
}
"""

_STAR_FRAG = """#version 150
in vec2 v_c;
in vec3 v_col;
out vec4 p3d_FragColor;

void main() {
    p3d_FragColor = vec4(v_col * exp(-dot(v_c, v_c)), 0.0);
}
"""

# the sun / the moon: a square round it (premultiplied alpha: what it adds, how much it hides)
_DISC_VERT = """#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform vec3 at;
uniform float size;
in vec4 p3d_Vertex;
out vec2 v_c;
out vec3 v_dir;

void main() {
    vec3 u = normalize(cross(vec3(0.0, 1.0, 0.0), at)), v = cross(at, u);
    v_c = p3d_Vertex.xy * size;
    v_dir = at + u * v_c.x + v * v_c.y;
    gl_Position = p3d_ModelViewProjectionMatrix * vec4(v_dir * SKY_R, 1.0);
}
"""

_DISC_HEAD = """#version 150
uniform vec4 col;                  // rgb, how much of it shows
uniform float size;
uniform float px;
""" + _CLOUDS.replace("textureLOD(clouds, p * 0.21 - cloud_drift)", "texture(clouds, p * 0.21 - cloud_drift)") + """
in vec2 v_c;
in vec3 v_dir;
out vec4 p3d_FragColor;
"""

_SUN_FRAG = _DISC_HEAD + """
uniform float sun_low;

void main() {
    vec3 d = normalize(v_dir);
    float r = length(v_c), edge = clamp(1.0 - r / size, 0.0, 1.0);
    vec4 k = cloud_at(d);
    float clear = 1.0 - k.x * 0.96, rim = k.x * (1.0 - k.y);
    float on = 1.0 - smoothstep(SUN_R - px, SUN_R + px, r);
    float halo = edge * edge * (0.12 * sun_low + 0.22 + 0.65 * exp(-r * 17.0));
    float a = mix(halo, 1.0, on) * clear;
    vec3 c = mix(col.rgb, vec3(1.0, 1.0, 0.95), on * (0.75 - 0.5 * sun_low));
    float k1 = col.a * smoothstep(-0.01, 0.03, d.y);
    p3d_FragColor = vec4(c * a + col.rgb * rim * edge * 0.45 * exp(-r * 12.0), a) * k1;
}
"""

_MOON_FRAG = _DISC_HEAD + """
vec3 moon_face(vec2 q) {                                   // q: -1 .. 1 over the disc
    vec2 w = q + (texture(clouds, q * 0.04 + 0.3).rr - 0.5) * vec2(0.25, -0.25);
    float m = 0.0;                                         // the dark seas, about where they are
    vec3 seas[9] = vec3[9](vec3(-0.26, 0.48, 0.27), vec3(0.22, 0.44, 0.17), vec3(0.42, 0.16, 0.21), vec3(0.80, 0.28, 0.10),
                           vec3(0.68, -0.10, 0.15), vec3(-0.18, -0.36, 0.17), vec3(-0.52, -0.40, 0.11), vec3(-0.62, 0.12, 0.30),
                           vec3(-0.02, 0.05, 0.10));
    for (int i = 0; i < 9; i++)
        m += (1.0 - m) * (1.0 - smoothstep(seas[i].z * 0.45, seas[i].z * 1.35, length(w - seas[i].xy)));
    float tycho = 1.0 - smoothstep(0.03, 0.16, length(w - vec2(-0.08, -0.72)));
    float v = 0.99 - 0.31 * m + 0.12 * (texture(clouds, q * 0.09).r - 0.5) + 0.08 * tycho;
    return v * (0.80 + 0.20 * sqrt(max(1.0 - dot(q, q), 0.0))) * vec3(1.0, 0.97, 0.89);
}

void main() {
    vec3 d = normalize(v_dir);
    float r = length(v_c), edge = clamp(1.0 - r / size, 0.0, 1.0);
    vec4 k = cloud_at(d);
    float clear = 1.0 - k.x * 0.96, rim = k.x * (1.0 - k.y);
    float on = 1.0 - smoothstep(MOON_R - 1.4 * px, MOON_R, r);
    float halo = edge * edge * (0.08 + 0.34 * exp(-r * 26.0)) * (1.0 - on);
    vec3 c = vec3(0.80, 0.86, 1.0) * halo * (clear + k.x * 0.35 + rim * 1.2);
    if (on > 0.0)
        c += moon_face(v_c / MOON_R) * on * clear + vec3(0.80, 0.86, 1.0) * 0.30 * on * rim;
    p3d_FragColor = vec4(c, on * clear) * col.a * smoothstep(-0.01, 0.03, d.y);
}
"""


def _shader(name, vert, frag):
    for k, v in (("SKY_R", SKY_R), ("SUN_R", SUN_R), ("MOON_R", MOON_R)):
        vert, frag = vert.replace(k, repr(v)), frag.replace(k, repr(v))
    return Shader(name=f"nthu_{name}_shader", language=Shader.GLSL, vertex=vert, fragment=frag)


def cloud_texture():
    im = PNMImage()
    im.read(Filename.from_os_specific(os.path.join(ASSETS, "clouds.jpg")))
    t = Texture("clouds")
    t.load(im)
    t.set_wrap_u(SamplerState.WM_repeat)
    t.set_wrap_v(SamplerState.WM_repeat)
    t.set_minfilter(SamplerState.FT_linear_mipmap_linear)
    t.set_magfilter(SamplerState.FT_linear)
    return t


def dome_mesh(rings=48, segs=96):
    verts, tris = [], []
    for i in range(rings + 1):                                      # from a little below the horizon to the zenith, denser low down
        lat = math.pi / 2 * ((i - 2) / (rings - 2)) ** 1.5 if i > 1 else (-0.35, -0.03)[i]
        for j in range(segs + 1):
            lon = 2 * math.pi * j / segs
            verts += (math.cos(lat) * math.cos(lon) * SKY_R, math.sin(lat) * SKY_R, math.cos(lat) * math.sin(lon) * SKY_R)
    for i in range(rings):
        for j in range(segs):
            a, b = i * (segs + 1) + j, (i + 1) * (segs + 1) + j
            tris += (a, b, a + 1, a + 1, b, b + 1)
    return Mesh(vertices=verts, triangles=tris)


def star_mesh():
    """Many faint stars, a few bright ones, all over the sphere."""
    rng = random.Random(8)
    verts, tris, cols, uvs = [], [], [], []
    for i in range(STARS):
        y, lon = rng.uniform(-1.0, 1.0), rng.uniform(0.0, 2.0 * math.pi)
        r = math.sqrt(1.0 - y * y)
        col = (rng.random() ** 5, rng.random(), rng.random(), rng.random() ** 2)
        for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            verts += (r * math.cos(lon), y, r * math.sin(lon))
            cols += col
            uvs += (u, v)
        tris += (4 * i, 4 * i + 1, 4 * i + 2, 4 * i, 4 * i + 2, 4 * i + 3)
    return Mesh(vertices=verts, triangles=tris, colors=cols, uvs=uvs)


def _v(rgb255):
    return Vec3(rgb255[0] / 255.0, rgb255[1] / 255.0, rgb255[2] / 255.0)


def unit(x, y, z):
    n = math.sqrt(x * x + y * y + z * z)
    return (x / n, y / n, z / n)


def sun_at(h):
    """Where the sun is at hour h: rises in the east, sets in the west, a bit to the south (game coordinates, a unit
    vector; below the horizon at night)."""
    a = math.pi * (h - SUNRISE) / (SUNSET - SUNRISE)
    return unit(math.cos(a), math.sin(a) * 1.15, 0.45)


def moon_at(h):
    """Where the moon is: it follows the sun's way, lower and further south (below the horizon by day)."""
    a = math.pi * ((h - MOONRISE) % 24.0) / MOON_ARC
    return unit(math.cos(a), math.sin(a) * 0.85, 0.6) if a < math.pi * 1.2 else (0.0, -1.0, 0.0)


def _turn(v, a):
    """v turned by the angle a round the pole of the sky (Ursina coordinates)."""
    x, y, z = POLE
    cs, sn = math.cos(a), math.sin(a)
    k = (x * v[0] + y * v[1] + z * v[2]) * (1.0 - cs)
    cr = (y * v[2] - z * v[1], z * v[0] - x * v[2], x * v[1] - y * v[0])
    return tuple(v[i] * cs + cr[i] * sn + (x, y, z)[i] * k for i in range(3))


class SkyMixin:
    def make_sky(self):
        self.sky = Entity(parent=scene, name="sky", ignore=True)    # (the shader inputs: set here, inherited below)
        self.sky.hide(SHADOW_MASK)
        square = [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]
        add, over = ColorBlendAttrib.O_one, ColorBlendAttrib.O_one_minus_incoming_alpha
        parts = []
        for i, (name, mesh, sh, blend) in enumerate((
                ("dome", dome_mesh(), _shader("sky", _VERT, _FRAG), None),
                ("stars", star_mesh(), _shader("star", _STAR_VERT, _STAR_FRAG), (add, add)),
                ("moon", Mesh(vertices=square, triangles=[(0, 1, 2, 3)]), _shader("moon", _DISC_VERT, _MOON_FRAG), (add, over)),
                ("sun", Mesh(vertices=square, triangles=[(0, 1, 2, 3)]), _shader("sun", _DISC_VERT, _SUN_FRAG), (add, over)))):
            e = Entity(parent=self.sky, model=mesh, shader=sh, double_sided=True, name=name, ignore=True)
            e.setBin("sky", i)                                      # (after everything solid: only where you see it)
            e.setDepthWrite(False)
            if blend:
                e.set_attrib(ColorBlendAttrib.make(ColorBlendAttrib.M_add, *blend))
                e.node().set_bounds(OmniBoundingVolume())           # (the shader places it: never cull it)
                e.node().set_final(True)
            parts.append(e)
        _dome, self.sky_stars, self.sky_moon, self.sky_sun = parts
        self.sky_moon.set_shader_input("size", MOON_GLOW)
        self.sky_sun.set_shader_input("size", SUN_GLOW)
        self.sky.set_shader_input("clouds", cloud_texture())
        self._clouds = None                                         # cover, dark, speed, haze: eased to the weather's (SKY)
        self._drift, self._drift_h = 0.0, None

    def paint_sky(self, dt, h, d, warm):
        """h: the hour, d: 0 at night .. 1 by day, warm: 1 in the middle of dawn and dusk."""
        goal, k = SKY[self.weather], min(1.0, dt * 2.5)
        c = self._clouds = goal if self._clouds is None else tuple(x + (g - x) * k for x, g in zip(self._clouds, goal))
        cover, dark, speed, haze = c
        clear = 1.0 - self._mist                                    # (the mist outside the bus: it hides the sky too)
        if self._drift_h is None:
            self._drift_h = self.shown_t
        self._drift = (self._drift + dt * speed * DRIFT + (self.shown_t - self._drift_h) * DRIFT_H) % 5.0   # (5 x WIND: whole pictures)
        self._drift_h = self.shown_t
        # the clouds
        thick = max(cover - 0.66, 0.0)
        gray = tuple(x * (0.30 + 0.70 * d) for x in (150, 157, 168))
        lit = mix(mix((46, 54, 84), (253, 254, 255), d), (255, 196, 150), warm * 0.85)
        low = mix(mix((16, 20, 42), (170, 186, 208), d), (146, 108, 128), warm * 0.8)
        g, storm = min(1.0, dark), smooth((dark - 0.7) / 0.3)
        deep = 1.0 - 0.16 * max(0.0, dark - 0.7) / 0.3
        # the sun and the moon
        sun, moon = sun_at(h), moon_at(h)
        sun_k = smooth((sun[1] + 0.06) / 0.10) * (1.0 - haze) * clear
        moon_k = smooth((moon[1] + 0.02) / 0.12) * (1.0 - 0.85 * smooth((d - 0.1) / 0.8)) * (1.0 - haze) * clear
        star_k = smooth((0.35 - d) / 0.35) * (1.0 - haze) * clear
        at = sun if sun[1] > -0.02 else moon
        n = math.hypot(at[0], at[2]) or 1.0
        col = _v(mix((255, 128, 64), (255, 244, 214), smooth(sun[1] / 0.35)))
        sun_u, moon_u = Vec3(sun[0], sun[1], -sun[2]), Vec3(moon[0], moon[1], -moon[2])
        t = math.pi * 2.0 * (self.shown_t % 24.0) / 24.0
        self.sky.set_shader_inputs(                                 # (all at once: much faster than one by one)
            top=_v(mix(self.sky_bot, self.sky_top, clear)), bot=_v(self.sky_bot),
            cloud=Vec4(1.0 - 1.06 * cover - 1.6 * thick, 1.0 / (0.14 + 0.20 * cover), 1.0 / (0.57 + thick), clear),
            cloud_drift=Vec2(WIND[0] * self._drift, WIND[1] * self._drift),
            cloud_lit=_v(mix(lit, tuple(x * deep for x in gray), g)),
            cloud_dark=_v(mix(low, tuple(x * (0.78 - 0.16 * storm) * deep for x in gray), g)),
            light_xz=Vec2(at[0] / n, at[2] / n), sun_dir=sun_u, moon_dir=moon_u, sun_col=Vec4(col[0], col[1], col[2], sun_k),
            sun_low=1.0 - smooth(sun[1] / 0.4), moon_k=moon_k, star_k=star_k, now=self.clock_t % 3600.0,
            px=2.0 * math.tan(math.radians(camera.fov) * 0.5) / max(window.size[0], 1),
            star_x=Vec3(*_turn((1, 0, 0), t)), star_y=Vec3(*_turn((0, 1, 0), t)), star_z=Vec3(*_turn((0, 0, 1), t)))
        for e, where, color, shows in ((self.sky_sun, sun_u, col, sun_k), (self.sky_moon, moon_u, (1, 1, 1), moon_k)):
            e.enabled = shows > 0.003
            if e.enabled:
                e.set_shader_inputs(at=where, col=Vec4(color[0], color[1], color[2], shows))
        self.sky_stars.enabled = star_k > 0.003
        self.sky.position = camera.world_position

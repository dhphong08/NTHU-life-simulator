"""Sun, sky and time of day (port of RenderBaseMixin.setup_light / draw_sky of the pygame version).

The numbers (brightness, tint, sky colours, sun direction) are computed exactly as before; instead of tinting
every polygon in Python they now go to the world shader (shaders.py) as a few uniforms, and the sun is a real
Panda3D directional light that casts shadows.
"""

import math

from panda3d.core import BitMask32, DirectionalLight as PandaSun, Point3
from ursina import application, Color, Entity, Mesh, Vec2, Vec3, Vec4, camera, scene, window
from ursina.shaders import unlit_shader

from nthu.world import EDGE_W, ISLAND

from .coords import U
from .meshes import SHADOW_MASK
from .util import c8, mix, smooth

SHADOWS, SHADOW_RES = True, 2048          # set SHADOWS = False on a very slow computer
FOG_RANGE = (70.0, 260.0)                 # metres: where the fog starts / where everything is sky colour
SKY_R = 900.0
WEATHER_FOG = {"sunny": 0.0, "cloudy": 0.35, "lrain": 0.5, "hrain": 0.7, "wind": 0.2, "typhoon": 0.9}
INDOOR_TINT, INDOOR_SUN = (1.0, 0.98, 0.92), (0.28, 0.9, 0.33)   # (RenderBaseMixin.indoor_light of the pygame version)


def _c(rgb255, a=1.0):
    return Color(rgb255[0] / 255.0, rgb255[1] / 255.0, rgb255[2] / 255.0, a)


class LightingMixin:
    def setup_lighting(self):
        self.world_root = Entity(name="world")                     # every world mesh hangs below this node ...
        self.island_root = Entity(parent=self.world_root, name="island")   # ... the island part sizes the shadow map
        sun = PandaSun("sun")
        sun.set_color((1, 1, 1, 1))
        sun.set_camera_mask(BitMask32(SHADOW_MASK))
        if SHADOWS:
            sun.set_shadow_caster(True, SHADOW_RES, SHADOW_RES)
        self.sun_light = sun
        self.sun_ent = Entity(parent=self.world_root, name="sun")
        self.sun_np = self.sun_ent.attach_new_node(sun)
        self.world_root.set_light(self.sun_np)
        r = self.world_root                                         # shader inputs: set once here, inherited below
        r.set_shader_input("light_tint", Vec3(1, 1, 1))
        r.set_shader_input("shadow_k", 1.0)
        r.set_shader_input("fog_color", Vec3(0.7, 0.8, 0.9))
        r.set_shader_input("fog_range", Vec2(*FOG_RANGE))
        r.set_shader_input("lamp_k", 0.0)
        r.set_shader_input("lamp_org", Vec2(0, 0))                  # (lamp_map: WorldMixin.update_lamps)
        r.set_shader_input("edge_a", Vec4(0, 0, 0, 0))              # (the edges of the map you are on: show_zone)
        r.set_shader_input("edge_b", Vec4(0, 0, 0, 0))
        r.set_shader_input("edge_w", EDGE_W)
        r.set_shader_input("mist", 0.0)
        self.make_sky()
        self._sun_t, self._sky_t = -1.0, -1.0
        self._shadow_due, self._shadow_tick, self._shadow_k = True, 0, 0.0
        self._shadow_pts = {}                                       # map -> shadow_corners(), once the island is built
        self.shown_t, self.wf_s = None, 0.0

    # ---------- sky dome ----------
    def make_sky(self):
        rings, segs = 12, 32
        verts, tris, self._sky_up = [], [], []
        for i in range(rings + 1):
            lat = -0.35 + (math.pi / 2 + 0.35) * i / rings          # from a little below the horizon to the zenith
            for j in range(segs + 1):
                lon = 2 * math.pi * j / segs
                verts += (math.cos(lat) * math.cos(lon) * SKY_R, math.sin(lat) * SKY_R, math.cos(lat) * math.sin(lon) * SKY_R)
                self._sky_up.append(max(0.0, math.sin(lat)))
        for i in range(rings):
            for j in range(segs):
                a, b = i * (segs + 1) + j, (i + 1) * (segs + 1) + j
                tris += (a, b, a + 1, a + 1, b, b + 1)
        self._sky_mesh = Mesh(vertices=verts, triangles=tris, colors=[1.0] * (len(self._sky_up) * 4), static=False)
        self.sky = Entity(parent=scene, model=self._sky_mesh, shader=unlit_shader, double_sided=True, name="sky", ignore=True)
        self.sky.setBin("sky", 0)                                   # (after everything solid: only where you see it)
        self.sky.setDepthWrite(False)
        self.sky.hide(SHADOW_MASK)

    def paint_sky(self):
        top, bot = self.sky_top, self.sky_bot
        cols = []
        for up in self._sky_up:
            r, g, b = mix(bot, top, up ** 0.6)
            cols += (r / 255.0, g / 255.0, b / 255.0, 1.0)
        self._sky_mesh.colors = cols
        self._sky_mesh.generate()
        window.color = _c(bot)

    # ---------- time of day ----------
    def update_light(self, dt):
        if self.shown_t is None:                          # (App3D.frame eases shown_t to the clock; a scene drives it)
            self.shown_t = self.day * 24 + self.hour
        self.wf_s += (WEATHER_FOG[self.weather] - self.wf_s) * min(1.0, dt * 2.5)
        h = self.shown_t % 24
        d = smooth((h - 5.0) / 2.0) * (1.0 - smooth((h - 17.5) / 2.0))     # 0 at night ... 1 at noon
        wf = self.wf_s
        self.bright = (0.34 + 0.66 * d) * (1.0 - 0.38 * wf)
        warm = 4 * d * (1 - d)
        night_t, day_t = (0.80, 0.86, 1.14), (1.0, 1.0, 1.0)
        t = tuple(night_t[i] + (day_t[i] - night_t[i]) * d for i in range(3))
        self.tint = (t[0] * (1 + 0.16 * warm), t[1] * (1 + 0.02 * warm), t[2] * (1 - 0.14 * warm))
        top = mix((8, 12, 36), (74, 142, 226), d)
        bot = mix(mix((26, 32, 66), (178, 214, 248), d), (246, 148, 92), warm * 0.8)
        gray = (int(118 * (0.35 + 0.65 * d)), int(126 * (0.35 + 0.65 * d)), int(138 * (0.35 + 0.65 * d)))
        self.sky_top, self.sky_bot = mix(top, gray, wf * 0.85), mix(bot, gray, wf * 0.85)
        self.night = d < 0.45
        self.win_day = (c8(150 * self.bright), c8(190 * self.bright), c8(215 * self.bright))
        r = self.world_root
        if self.inside:                                   # port of indoor_light(): fixed light, no shadows / fog / lamps
            r.set_shader_input("light_tint", Vec3(*INDOOR_TINT))
            r.set_shader_input("shadow_k", 0.0)
            r.set_shader_input("lamp_k", 0.0)
            r.set_shader_input("fog_range", Vec2(1.0e4, 2.0e4))
        else:
            r.set_shader_input("light_tint", Vec3(*(self.bright * k for k in self.tint)))
            k, old = smooth((d - 0.2) / 0.6) * (1.0 - 0.7 * wf), self._shadow_k
            self._shadow_k = k
            self._shadow_due = self._shadow_due or (k > 0.0 and old <= 0.0)
            r.set_shader_input("shadow_k", k)
            r.set_shader_input("lamp_k", min(1.0, max(0.0, (0.55 - d) * 2.2)))
            r.set_shader_input("fog_range", Vec2(*FOG_RANGE))
        r.set_shader_input("fog_color", Vec3(*(k / 255.0 for k in self.sky_bot)))
        sky_due = self.clock_t - self._sky_t > 0.5 or self._sky_t < 0
        if sky_due:
            self._sky_t = self.clock_t
            self.paint_sky()
        if (self.clock_t - self._sun_t > 0.5 and not sky_due) or self._sun_t < 0:   # (not in the sky's frame)
            self._sun_t = self.clock_t
            self.place_sun(h)
        self.sky.position = camera.world_position

    def update_shadows(self):
        """The shadow map is drawn only when it is needed: not indoors, not at night (no shadows then), and by day when
        the sun has moved - or a bus, which throws the only moving shadow - every other frame."""
        buf = self.sun_light.get_shadow_buffer(application.base.win.get_gsg()) if SHADOWS else None
        if buf is None:                                   # (made by Panda3D in the first frame that needs it)
            return
        self._shadow_tick += 1
        on = False
        if not self.inside and self._shadow_k > 0.0:
            on = self._shadow_due or self._shadow_tick % (2 if any(b["root"].enabled for b in self.bus_pool) else 15) == 0
        if on:
            self._shadow_due = False
        if buf.is_active() != on:
            buf.set_active(on)

    def place_sun(self, h):
        """The sun of the pygame version: rises in the east at 06:00, sets in the west at 18:00, a bit to the
        south; at night it stays low (moonlight).  The light sits 300 m out along that direction, looking at
        the middle of the island, and its shadow box is fitted around the island."""
        if self.inside:                                   # indoors: the fixed light of the pygame version, no shadow box
            n = math.sqrt(sum(k * k for k in INDOOR_SUN))
            s = tuple(k / n for k in INDOOR_SUN)
            self.sun_ent.position = U(s[0] * 300.0, s[1] * 300.0, s[2] * 300.0)
            self.sun_ent.look_at(U(0.0, 0.0, 0.0))
            return
        ang = math.pi * min(1.0, max(0.0, (h - 6.0) / 12.0))
        sx, sy, sz = math.cos(ang), max(0.28, math.sin(ang)) * 1.15, 0.45
        n = math.sqrt(sx * sx + sy * sy + sz * sz)
        self.sun = (sx / n, sy / n, sz / n)
        cx, cz = ISLAND["cx"], ISLAND["cz"]
        self.sun_ent.position = U(cx + self.sun[0] * 300.0, self.sun[1] * 300.0, cz + self.sun[2] * 300.0)
        self.sun_ent.look_at(U(cx, 0.0, cz))
        if not SHADOWS:
            return
        pts = self._shadow_pts.get(self.map_zone)
        if not pts:
            return
        m = self.world_root.get_mat(self.sun_np)            # world -> light space
        x0 = y0 = z0 = 1e9
        x1 = y1 = z1 = -1e9
        for p in pts:
            q = m.xform_point(p)
            x0, x1, y0, y1, z0, z1 = min(x0, q.x), max(x1, q.x), min(y0, q.y), max(y1, q.y), min(z0, q.z), max(z1, q.z)
        lens = self.sun_light.get_lens()
        lens.set_film_size(x1 - x0 + 2.0, y1 - y0 + 2.0)
        lens.set_film_offset((x0 + x1) * 0.5, (y0 + y1) * 0.5)
        lens.set_near_far(max(1.0, z0 - 2.0), z1 + 2.0)
        self._shadow_due = True

    def shadow_corners(self, root):
        """The corners of the bounding box of every static mesh of one map (its 40 m chunks), worked out once, at
        start-up: the shadow box is fitted around the map you are on.  (A tight-bounds pass over all the vertices each
        time the sun moves took ~6 ms: a hitch every half second.)"""
        pts = []
        for c in root.children:
            b = c.get_tight_bounds(self.world_root)
            if not b:
                continue
            lo, hi = b
            pts += [Point3(x, y, z) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
        return pts

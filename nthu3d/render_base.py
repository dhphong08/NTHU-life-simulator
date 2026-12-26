"""Sunlight and time of day (port of RenderBaseMixin.setup_light of the pygame version; the sky itself: sky.py).

The numbers (brightness, tint, sky colours, sun direction) are computed exactly as before; instead of tinting
every polygon in Python they now go to the world shader (shaders.py) as a few uniforms, and the sun is a real
Panda3D directional light that casts shadows.
"""

import math

from panda3d.core import BitMask32, DirectionalLight as PandaSun, Point3
from ursina import application, Color, Entity, Vec2, Vec3, Vec4, window

from nthu.world import EDGE_W, ISLAND

from .coords import U
from .meshes import SHADOW_MASK
from .sky import SUNRISE, SUNSET, moon_at, unit
from .util import c8, mix, smooth

SHADOWS, SHADOW_RES = True, 2048          # set SHADOWS = False on a very slow computer
FOG_RANGE = (70.0, 260.0)                 # metres: where the fog starts / where everything is sky colour
WEATHER_FOG = {"sunny": 0.0, "cloudy": 0.35, "lrain": 0.5, "hrain": 0.7, "wind": 0.2, "typhoon": 0.9,
               "menu": 0.0}                 # (the main menu's own weather)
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
        self._sun_t = -1.0
        self._shadow_due, self._shadow_tick, self._shadow_k = True, 0, 0.0
        self._shadow_pts = {}                                       # map -> shadow_corners(), once the island is built
        self.shown_t, self.wf_s = None, 0.0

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
        window.color = _c(self.sky_bot)
        self.paint_sky(dt, h, d, warm)
        if self.clock_t - self._sun_t > 0.5 or self._sun_t < 0:
            self._sun_t = self.clock_t
            self.place_sun(h, d)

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

    def place_sun(self, h, d):
        """The light comes from the sun you see (sky.sun_at; it never gets lower than about 17 degrees), at night from
        the moon (d: 0 at night .. 1 by day).  The light sits 300 m out along that direction, looking at the middle of
        the island, and its shadow box is fitted around the island."""
        if self.inside:                                   # indoors: the fixed light of the pygame version, no shadow box
            n = math.sqrt(sum(k * k for k in INDOOR_SUN))
            s = tuple(k / n for k in INDOOR_SUN)
            self.sun_ent.position = U(s[0] * 300.0, s[1] * 300.0, s[2] * 300.0)
            self.sun_ent.look_at(U(0.0, 0.0, 0.0))
            return
        ang = math.pi * min(1.0, max(0.0, (h - SUNRISE) / (SUNSET - SUNRISE)))
        s, m = unit(math.cos(ang), max(0.28, math.sin(ang)) * 1.15, 0.45), moon_at(h)
        k = smooth(d / 0.2)                               # (from the sun to the moon once there are no shadows any more)
        self.sun = unit(s[0] * k + m[0] * (1.0 - k), s[1] * k + max(0.28, m[1]) * (1.0 - k), s[2] * k + m[2] * (1.0 - k))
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

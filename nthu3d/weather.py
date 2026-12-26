"""Rain and flying leaves (port of RenderBaseMixin.draw_weather).

The pygame version drew streaks and leaves flat on the screen.  Here they are real drops and leaves in the air around
the eye, so they fall past you, get thicker in the distance and blow with the wind.  The rain is drawn on the graphics
card - thousands of drops, a splash where each one hits the ground or a lake (rain.py); the leaves are boxes drawn with
the moving things (batch.py).
"""

import math
import random

from ursina import application, camera

from .buses import HD as BUS_HD, HW as BUS_HW, Y_ROOF as BUS_ROOF
from .rain import Rain

RAIN = {"lrain": 1600, "hrain": 4200, "typhoon": 5800, "menu": 1000}   # drops round the eye (rain.py: within AREA metres;
SLANT = {"typhoon": 0.55, "hrain": 0.2, "lrain": 0.08, "menu": 0.08}   #  menu: the main menu's own weather)
AREA = 13.0                                   # the leaves fly within AREA metres of the eye
WIND = (0.8, 0.6)                             # the direction the wind blows (unit vector on the ground)
RAIN_EASE = 1.5                               # (a change of weather: the rain gets heavier / lighter over a second or so)


class WeatherMixin:
    def setup_weather(self):
        self.leaves = []
        self.rain = Rain(self.world_root)
        self.rain_n = 0.0                     # drops now (easing towards RAIN of the weather)

    def update_weather(self, dt):
        w = self.weather
        out = not self.inside
        goal = RAIN.get(w, 0) if out else 0
        if not out or self.rain_n == 0.0:     # (into a building, out of it: at once)
            self.rain_n = float(goal)
        self.rain_n += (goal - self.rain_n) * min(1.0, dt * RAIN_EASE)
        if abs(goal - self.rain_n) < 2.0:
            self.rain_n = float(goal)
        n = int(self.rain_n)
        if n:
            p = camera.world_position
            base = application.base
            vfov = base.camLens.get_fov()[1]
            px_k = 2.0 * math.tan(math.radians(vfov) * 0.5) / max(1, base.win.get_y_size())   # (metres a pixel, 1 m away)
            bv = self.bus_vis
            shelter = (bv["c"][0], bv["c"][1], bv["h"], BUS_HW, BUS_HD, BUS_ROOF) if bv else None
            self.rain.update(n, (p[0], p[1], -p[2]), self.clock_t % 600.0, SLANT.get(w, 0.0), WIND, px_k, shelter)
        else:
            self.rain.update(0, None, 0.0, 0.0, WIND, 0.0)
        px, pz = self.pl_pos
        nl = 36 if (w == "wind" and out) else 0
        while len(self.leaves) < nl:
            a, r = random.uniform(0, 6.2832), random.uniform(1.0, AREA)
            self.leaves.append([px + math.cos(a) * r, random.uniform(0.3, 4.0), pz + math.sin(a) * r,
                                random.uniform(3.0, 6.0), random.random() * 6])
        del self.leaves[nl:]
        for lf in self.leaves:
            lf[0] += WIND[0] * lf[3] * dt
            lf[2] += WIND[1] * lf[3] * dt
            lf[4] += dt * 5
            lf[1] += math.sin(lf[4]) * 0.6 * dt
            if math.hypot(lf[0] - px, lf[2] - pz) > AREA + 3:
                a = math.atan2(-WIND[1], -WIND[0]) + random.uniform(-1.2, 1.2)
                lf[0], lf[2] = px + math.cos(a) * AREA, pz + math.sin(a) * AREA
                lf[1] = random.uniform(0.3, 4.0)

    def draw_weather_boxes(self):
        B = self.batch
        for x, y, z, _s, ph in self.leaves:
            B.ybox(x, z, 0.08, 0.05, 0.015 + 0.02 * abs(math.sin(ph)), (140, 170, 80), y, ph)

"""Rain and flying leaves (port of RenderBaseMixin.draw_weather).

The pygame version drew streaks and leaves flat on the screen.  Here they are real drops and leaves in a box of air
around the eye, so they fall past you, get thicker in the distance and blow with the wind - drawn with the moving
things (batch.py): a drop is a thin glowing box along its velocity.
"""

import math
import random

RAIN = {"lrain": 120, "hrain": 280, "typhoon": 360}
SLANT = {"typhoon": 0.55, "hrain": 0.2, "lrain": 0.08}
AREA, TOP = 13.0, 9.0                         # drops live within AREA metres of the eye, up to TOP metres above it
WIND = (0.8, 0.6)                             # the direction the wind blows (unit vector on the ground)


class WeatherMixin:
    def setup_weather(self):
        self.drops, self.leaves = [], []

    def _new_drop(self, top):
        a, r = random.uniform(0, 6.2832), AREA * math.sqrt(random.random())
        x, z = self.pl_pos[0] + math.cos(a) * r, self.pl_pos[1] + math.sin(a) * r
        y = (self.eye_now + random.uniform(-1.0, TOP)) if not top else (self.eye_now + TOP * random.uniform(0.6, 1.0))
        return [x, y, z, random.uniform(8.0, 11.0)]

    def update_weather(self, dt):
        w = self.weather
        out = not self.inside
        n = RAIN.get(w, 0) if out else 0
        slant = SLANT.get(w, 0.0)
        while len(self.drops) < n:
            self.drops.append(self._new_drop(False))
        del self.drops[n:]
        px, pz = self.pl_pos
        for d in self.drops:
            d[1] -= d[3] * dt
            d[0] += WIND[0] * d[3] * slant * dt
            d[2] += WIND[1] * d[3] * slant * dt
            if d[1] < 0.0 or abs(d[0] - px) > AREA + 2 or abs(d[2] - pz) > AREA + 2:
                d[:] = self._new_drop(True)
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
        if self.drops:
            slant = SLANT.get(self.weather, 0.0)
            vx, vz = WIND[0] * slant, WIND[1] * slant
            ln = math.sqrt(1.0 + vx * vx + vz * vz)
            ux, uy, uz = vx / ln * 0.55, -1.0 / ln * 0.55, vz / ln * 0.55
            col = (205, 220, 248)
            for x, y, z, _s in self.drops:
                B.obox((x, y, z), (x + ux, y + uy, z + uz), 0.012, 0.012, col, (0.0, 0.0, 1.0), 0.55)
        for x, y, z, _s, ph in self.leaves:
            B.ybox(x, z, 0.08, 0.05, 0.015 + 0.02 * abs(math.sin(ph)), (140, 170, 80), y, ph)

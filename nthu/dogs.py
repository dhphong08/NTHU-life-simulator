"""Stray dogs: they wander about the map, some come to say hello, and petting one calms you down (a very little)."""

import math
import random

from .config import DOG_COUNT, DOG_DAILY_STRESS, DOG_PET_STRESS
from .i18n import tr
from .paths import ROAD_TERR, terr_at
from .world import blocked_pt, door, POS, ZONE_RECTS


# the three stray dogs: two yellow ones and a black-and-white one (one coat per dog, in this order)
DOG_COATS = [
    dict(body=(196, 142, 84), belly=(240, 218, 176), ear=(130, 88, 44), nose=(40, 30, 28)),        # golden
    dict(body=(34, 34, 38), belly=(244, 244, 240), ear=(24, 24, 28), nose=(18, 18, 20),            # black and white: white chest,
         leg=(236, 236, 232), tip=(244, 244, 240)),                                                 # muzzle, socks and tail tip
    dict(body=(220, 170, 110), belly=(246, 230, 200), ear=(160, 110, 66), nose=(50, 36, 32)),      # pale yellow
]
# where the day's dogs are dropped (one area per dog): all three on the campus
DOG_AREAS = [ZONE_RECTS["gf"]] * 3
PET_R = 2.5                                    # how close you must stand to pet a dog
DOG_NOTICE = 7.0                               # a friendly dog comes over when you are this close


def _dog_ok(x, z):
    """Solid ground away from roads and the lake (the dogs wander about a spot, so check a ring around it)."""
    if blocked_pt(x, z, 0.9):
        return False
    return all(terr_at(x + dx, z + dz) not in ROAD_TERR and not blocked_pt(x + dx * 0.6, z + dz * 0.6, 0.3)
               for dx, dz in ((3, 0), (-3, 0), (0, 3), (0, -3)))


class DogMixin:
    def spawn_dogs(self):
        """Scatter the dogs of the day over the map (a different set of places every morning)."""
        doors = [door(k) for k in POS]
        self.dogs, tries = [], 0
        self.petting = None
        while len(self.dogs) < DOG_COUNT and tries < 800:
            tries += 1
            x0, z0, x1, z1 = DOG_AREAS[len(self.dogs) % len(DOG_AREAS)]
            x, z = random.uniform(x0, x1), random.uniform(z0, z1)
            if not _dog_ok(x, z):
                continue
            if any(math.hypot(x - dx, z - dz) < 6.0 for dx, dz in doors):
                continue
            if any(math.hypot(x - o["x"], z - o["z"]) < 12.0 for o in self.dogs):
                continue
            i = len(self.dogs)
            self.dogs.append(dict(x=x, z=z, hx=x, hz=z, head=random.uniform(-math.pi, math.pi), st="idle",
                                  t=random.uniform(0.5, 4.0), tx=x, tz=z, ph=random.random() * 6.0, wag=random.random() * 6.0,
                                  coat=DOG_COATS[i % len(DOG_COATS)], left=DOG_DAILY_STRESS, shy=random.random() < 0.35,
                                  hearts=[], heart_t=0.0))

    # ---------- behaviour ----------
    def _dog_step(self, d, tx, tz, speed, dt):
        """Move a dog towards (tx, tz); False when something is in the way."""
        dx, dz = tx - d["x"], tz - d["z"]
        n = math.hypot(dx, dz)
        if n < 1e-6:
            return True
        k = min(1.0, speed * dt / n)
        nx, nz = d["x"] + dx * k, d["z"] + dz * k
        if blocked_pt(nx, nz, 0.3, 0.4) or terr_at(nx, nz) in ROAD_TERR:
            return False
        d["x"], d["z"] = nx, nz
        d["head"] = math.atan2(dx, dz)
        return True

    def _dog_look(self, d, tx, tz, dt):
        goal = math.atan2(tx - d["x"], tz - d["z"])
        diff = (goal - d["head"] + math.pi) % (2 * math.pi) - math.pi
        d["head"] += diff * min(1.0, dt * 6.0)

    def update_dogs(self, dt):
        if self.inside or self.weather == "typhoon":
            self.stop_petting()
            return
        px, pz = self.walk_pos
        pet = self.petting
        if pet and (self.modal or self.anim or self.act or self.over or self.fall_t > 0 or self.moving or self.seated is not None
                    or math.hypot(px - pet["x"], pz - pet["z"]) > PET_R + 1.2):
            self.stop_petting()
            pet = None
        for d in self.dogs:
            d["hearts"] = [[a + dt, o] for a, o in d["hearts"] if a < 1.6]
            near = math.hypot(px - d["x"], pz - d["z"])
            if d is pet:                                         # being petted: sits, wags, hearts rise
                d["st"] = "sit"
                self._dog_look(d, px, pz, dt)
                d["wag"] += dt * 14.0
                d["heart_t"] -= dt
                if d["heart_t"] <= 0:
                    d["heart_t"] = 0.45
                    d["hearts"].append([0.0, random.uniform(-0.25, 0.25)])
                amt = min(DOG_PET_STRESS * dt, d["left"])
                d["left"] -= amt
                self.add_stress(-amt)
                if d["left"] <= 0.001:
                    self.tip(tr("pet_enough"), 3.5)
                    self.stop_petting()
                continue
            d["wag"] += dt * (9.0 if d["st"] == "come" else 4.0)
            if d["st"] in ("walk", "come"):
                d["ph"] += dt * 9.0
            friendly = d["left"] > 0.05 and not self.biking and self.fall_t <= 0 and self.seated is None and not self.anim
            if friendly and near < PET_R + 0.2:                  # you are close: it sits down and waits to be petted
                d["st"] = "sit"
                self._dog_look(d, px, pz, dt)
                continue
            if friendly and not d["shy"] and near < DOG_NOTICE:  # a friendly dog trots over
                d["st"] = "come"
                self._dog_look(d, px, pz, dt)
                if not self._dog_step(d, px, pz, 1.8, dt):
                    d["st"], d["t"] = "idle", 1.0
                continue
            if d["st"] == "come":
                d["st"], d["t"] = "idle", 0.5
            d["t"] -= dt
            if d["st"] == "walk":
                if math.hypot(d["tx"] - d["x"], d["tz"] - d["z"]) < 0.3 or d["t"] <= 0 \
                        or not self._dog_step(d, d["tx"], d["tz"], 1.0, dt):
                    d["st"], d["t"] = "idle", random.uniform(1.0, 4.0)
            elif d["t"] <= 0:
                r = random.random()
                if r < 0.5:                                      # trot to another spot near home
                    a, rad = random.uniform(0, 6.283), random.uniform(1.0, 3.5)
                    tx, tz = d["hx"] + math.cos(a) * rad, d["hz"] + math.sin(a) * rad
                    if not blocked_pt(tx, tz, 0.4) and terr_at(tx, tz) not in ROAD_TERR:
                        d["st"], d["tx"], d["tz"], d["t"] = "walk", tx, tz, 7.0
                        continue
                    d["t"] = 1.0
                elif r < 0.75:
                    d["st"], d["t"] = "sit", random.uniform(4.0, 9.0)
                elif r < 0.9:
                    d["st"], d["t"] = "lie", random.uniform(6.0, 14.0)
                else:
                    d["st"], d["t"] = "idle", random.uniform(2.0, 5.0)
                    d["head"] += random.uniform(-1.5, 1.5)

    # ---------- petting ----------
    def dog_near(self, maxd=PET_R):
        """The nearest dog within reach, or None."""
        if self.inside or self.weather == "typhoon":
            return None
        px, pz = self.walk_pos
        best = None
        for d in self.dogs:
            n = math.hypot(px - d["x"], pz - d["z"])
            if n <= maxd and (best is None or n < best[0]):
                best = (n, d)
        return best

    def start_petting(self, d):
        self.petting = d
        self.face((d["x"], d["z"]))
        self.pitch_goal = math.atan2(self.eye_h - 0.35, max(0.6, math.hypot(self.walk_pos[0] - d["x"], self.walk_pos[1] - d["z"])))
        self.tip(tr("pet_first"), 3.0)

    def stop_petting(self):
        if self.petting:
            self.pitch_goal = 0.04                              # look up from the dog again
        self.petting = None
    # (the dogs and their hearts are drawn by nthu3d/people.py)

"""People, bikes, dogs and everything else that moves (steps 3 and 4 of the port).

The people are realistic, skinned models (humans.py); this file says who is where, in which clothes (look_for) and in
which pose: the loops below (walking, standing about, sitting ...) or the joints of the game's own scenes (nthu/rig.py).
Everything else - bikes, dogs, what the people hold - is ported from the pygame version (render_people.py, ride.py,
dogs.py, activities.py) with the same numbers, but every box goes into one BoxBatch (batch.py) that is refilled each
frame: the depth buffer replaces the painter's algorithm (no more sorting by distance), and the sun lights them like the
rest of the world.  The behaviour (where they walk, how they are posed) is the game's own code in nthu/, unchanged.
"""

import math
import zlib

from nthu.activities import ACT_WORDS, WORLD_PROPS
from nthu.interiors import ROOMS
from nthu.ride import (BIKE_R, BUS_DOOR_Z, BUS_PAX, BUS_STANDERS, CAB_DZ, CAB_X, DOOR_GAP, STAIRS, STRAP_Z, FLOOR_Y,
                       HEAD_Y as DOOR_TOP, UPPER_FLOOR, UPPER_PAX, bus_xf, clampf, ride_pose)
from nthu.rig import FOOT_Y, PEOPLE_K, SIT_HIP, SIZE, STAND_HIP, WIDTH_K, make_pose, pose_xform, resize, resizer, v_add
from nthu.social import FRIENDS
from nthu.traffic import FALL_T
from nthu.wardrobe import FACES, HAIR
from nthu.paths import terr_at
from nthu.world import BENCH_SEAT_Y, BENCHES, CURB, SEATED, SIDE, zone_of

from .batch import BoxBatch, RoundBatch
from .dogs3d import dog_look, dog_row
from .humans import Humans, Look, q_swing
from .render_world import Y_FOOT, Y_PAINT, Y_ROAD, Y_ZEBRA, Y_ZONE
from .ubike import PAL as UB, parts as ubike_parts, SIT, TYRE_W, round_tube
from .util import hexrgb

GOLD = (226, 186, 74)
TIRE = UB["tire"]
HEART = (255, 96, 140)
SOCK = (228, 230, 234)
SEAT_H = 0.418                                 # the seat people sit on (person(sitting)) when nothing tells its height
FW = 0.2 * WIDTH_K                             # the posed people's feet, sideways: under their hips (rig.make_pose)
_TERR_Y = {1: Y_FOOT + 0.005, 2: Y_ROAD + 0.005, 3: Y_ZEBRA}
_SIDE_CELLS = {}                               # the raised sidewalks by 4 m cells (ground_y)
for _r in SIDE:
    for _i in range(int(math.floor(_r[0] / 4.0)), int(math.floor(_r[2] / 4.0)) + 1):
        for _j in range(int(math.floor(_r[1] / 4.0)), int(math.floor(_r[3] / 4.0)) + 1):
            _SIDE_CELLS.setdefault((_i, _j), []).append(_r)


def ground_y(x, z):
    """How high the ground is drawn outdoors, where somebody stands: a sidewalk, a crossing's stripes, a footpath ..."""
    for r in _SIDE_CELLS.get((int(math.floor(x / 4.0)), int(math.floor(z / 4.0))), ()):
        if r[0] <= x <= r[2] and r[1] <= z <= r[3]:
            return CURB
    return _TERR_Y.get(terr_at(x, z), Y_ZONE)

# ---------- who wears what: the models of humans.py (m_ / f_) ----------
STUDENTS = ("m_tee", "f_tee", "m_shirt", "f_shorts", "m_long", "f_long", "m_plain", "f_tee", "m_stripe", "f_skirt", "m_tee", "f_long",
            "m_jacket", "f_braid")
STAFF = ("m_shirt", "f_prof", "m_plain", "f_tee", "m_work", "f_long")
SPORTY = ("m_plain", "f_sport", "m_tee", "f_shorts")
CHURCHGOERS = ("m_shirt", "f_prof", "m_stripe", "f_skirt", "m_long", "f_long", "m_elder", "m_suit")
FRIEND_LOOKS = dict(mei="f_tee", kenji="m_plain", linh="f_long", arjun="m_stripe", sofia="f_skirt", prof_chen="m_suit", prof_lin="f_prof",
                    prof_wu="m_elder")
SKINS = dict(m_jacket="m_cauc", m_stripe="m_brown", m_suit="m_asian_mid", m_elder="m_asian_old", m_work="m_asian_mid", f_skirt="f_cauc",
             f_prof="f_asian_mid", f_braid="f_dark")               # (the others: young East Asian)
# their heads: a face and a hairstyle each, the same ones as yours (nthu/wardrobe.py), and perhaps glasses
OLDER_FACES = dict(m_asian_mid=("square", "oval", "round"), m_asian_old=("oval", "square"), f_asian_mid=("oval", "round", "rectangle"))
OLDER_HAIR = dict(m=("part", "slick", "buzz", "fringe"), f=("layers", "curls", "half"))
FRIEND_HEADS = dict(mei=("round", "wispy", False), kenji=("oval", "fringe", False), linh=("triangle", "sleek", True), arjun=("diamond", "pomp", False),
                    sofia=("oval", "wavy", False), prof_chen=("square", "part", True), prof_lin=("oval", "layers", True), prof_wu=("oval", "slick", False))
BAGS = ((201, 76, 60), (52, 72, 110), (48, 48, 54), (92, 104, 72), (60, 107, 201), (150, 110, 70))

# ---------- the loops (u = 0 ... 1 once round): humans.loop() works them out once ----------
TAU = 6.2831853
STRIDE = 1.75                                  # metres of one round of a man's walk (two steps): nthu.npcs.WALK_PHASE
STRIDE_F = 1.42                                # ... of a woman's (shorter steps, and more of them)
STANCE = 0.46                                  # how long a foot is on the ground


def walk_foot(u, stride=STRIDE, lift=1.0):
    """(forward, up, toes down) of a foot u of the way round the walk: 0 = it touches the ground in front."""
    a = stride * STANCE * 0.5
    if u < STANCE:
        k = u / STANCE
        pitch = -0.28 * (1.0 - k / 0.2) if k < 0.2 else (0.75 * ((k - 0.6) / 0.4) ** 1.5 if k > 0.6 else 0.0)
        return a - 2.0 * a * k, max(0.0, 0.14 * math.sin(max(0.0, pitch))), pitch
    k = (u - STANCE) / (1.0 - STANCE)
    s = k * k * (3.0 - 2.0 * k)
    return -a + 2.0 * a * s, 0.095 * (1.0 - k) + 0.13 * lift * math.sin(math.pi * k) * (1.0 - 0.45 * k), 0.75 - 1.03 * min(1.0, k * 1.15)


def pose_walk(u, book=False):
    s = math.sin(TAU * u)
    legs, feet = [], []
    for k, side in ((0.0, 1), (0.5, -1)):
        z, y, p = walk_foot((u + k) % 1.0)
        legs.append(("ik", (side * 0.085, FOOT_Y * PEOPLE_K + y, z), (0.0, 0.3, 1.0)))
        feet.append(p)
    c = math.cos(TAU * u)                                          # (the left foot in front: +1)
    arms = (("ik", (0.17, 1.06, 0.27), (0.6, -1.0, -0.3)) if book else ("fk", -0.50 * c + 0.06, 0.09, 0.42 - 0.22 * c),
            ("fk", 0.50 * c + 0.06, 0.09, 0.42 + 0.22 * c))
    return make_pose(hip=(0.012 * s, 0.902 + 0.028 * math.cos(2.0 * TAU * (u - 0.21)), 0.0), lean=0.075, nod=-0.03 + 0.012 * math.cos(2.0 * TAU * u),
                     arms=arms, legs=tuple(legs), feet=tuple(feet), twist=-0.10 * c)


def pose_walk_f(u):
    """A woman's walk: one foot before the other, the hips swing and tip from side to side, the arms close to the body,
    the elbows softly bent, the back straight.  (Made for a man's size, like every pose: rig.resize.)"""
    s, c = math.sin(TAU * u), math.cos(TAU * u)                    # (c: the left foot in front: +1, s: the weight on the left)
    legs, feet = [], []
    for k, side in ((0.0, 1), (0.5, -1)):
        z, y, p = walk_foot((u + k) % 1.0, STRIDE_F / SIZE["f"], 0.85)
        legs.append(("ik", (side * 0.040, FOOT_Y * PEOPLE_K + y, z), (side * 0.05, 0.3, 1.0)))
        feet.append(p)
    arms = (("fk", -0.40 * c + 0.02, 0.15 - 0.02 * s, 0.30 - 0.16 * c), ("fk", 0.40 * c + 0.02, 0.15 + 0.02 * s, 0.30 + 0.16 * c))
    return make_pose(hip=(0.026 * s, 0.915 + 0.020 * math.cos(2.0 * TAU * (u - 0.21)), 0.0), lean=0.030, nod=-0.015 + 0.010 * math.cos(2.0 * TAU * u),
                     arms=arms, legs=tuple(legs), feet=tuple(feet), twist=-0.19 * c, roll=0.085 * s)


def pose_idle_f(u):
    """A woman standing about: the feet close together, the weight on one leg, the other knee soft."""
    s, b = math.sin(TAU * u), math.sin(2.0 * TAU * u)
    return make_pose(hip=(0.022 + 0.010 * s, STAND_HIP - 0.006, 0.0), lean=0.004 + 0.010 * b, nod=0.02 + 0.015 * math.sin(TAU * u + 1.0), turn=0.10 * math.sin(TAU * u + 2.0),
                     arms=(("fk", 0.03 + 0.015 * b, 0.10, 0.24), ("fk", 0.05 - 0.015 * b, 0.10, 0.30)), roll=0.035 + 0.012 * s,
                     legs=(("ik", (0.062, FOOT_Y * PEOPLE_K, -0.01), (0.1, 0.3, 1.0)), ("ik", (-0.070, FOOT_Y * PEOPLE_K, 0.07), (0.15, 0.3, 1.0))))


WALK = {"m": pose_walk, "f": pose_walk_f}


def walk_round(sex, phase):
    """How far round the walk (1 = two steps) somebody is who has gone phase / nthu.npcs.WALK_PHASE metres."""
    return phase / TAU * (STRIDE / STRIDE_F if sex == "f" else 1.0)


def pose_idle(u):
    """Standing about: breathing, the weight a little from one leg to the other."""
    s, b = math.sin(TAU * u), math.sin(2.0 * TAU * u)
    return make_pose(hip=(0.014 * s, STAND_HIP - 0.003, 0.0), lean=0.008 + 0.010 * b, nod=0.02 + 0.015 * math.sin(TAU * u + 1.0), turn=0.10 * math.sin(TAU * u + 2.0),
                     arms=(("fk", 0.05 + 0.015 * b, 0.075, 0.22), ("fk", 0.02 - 0.015 * b, 0.075, 0.18)),
                     legs=(("ik", (0.12, FOOT_Y * PEOPLE_K, 0.02), (0.0, 0.3, 1.0)), ("ik", (-0.11, FOOT_Y * PEOPLE_K, -0.02), (0.0, 0.3, 1.0))))


IDLE = {"m": pose_idle, "f": pose_idle_f}


def pose_rest(u):
    """Standing with the weight on one leg, looking round."""
    s, b = math.sin(TAU * u), math.sin(2.0 * TAU * u)
    return make_pose(hip=(0.045, STAND_HIP - 0.012, 0.0), lean=0.015 + 0.010 * b, nod=0.02, turn=0.45 * math.sin(TAU * u) * abs(s),
                     arms=(("fk", 0.10, 0.07, 0.30), ("ik", (-0.15, 1.04, 0.17), (-1.0, -0.4, -0.4))),
                     legs=(("ik", (0.10, FOOT_Y * PEOPLE_K, 0.0), (0.0, 0.3, 1.0)), ("ik", (-0.15, FOOT_Y * PEOPLE_K, 0.10), (-0.2, 0.3, 1.0))))


def pose_phone(u):
    """Standing, looking at a phone."""
    b = math.sin(2.0 * TAU * u)
    return make_pose(hip=(0.0, STAND_HIP - 0.004, 0.0), lean=0.03 + 0.008 * b, nod=0.46 + 0.02 * math.sin(TAU * u),
                     arms=(("fk", 0.04, 0.07, 0.25), ("ik", (-0.06, 1.20, 0.30), (-0.6, -1.0, -0.2))), palm=(None, -0.5),
                     legs=(("ik", (0.12, FOOT_Y * PEOPLE_K, 0.03), (0.0, 0.3, 1.0)), ("ik", (-0.11, FOOT_Y * PEOPLE_K, -0.02), (0.0, 0.3, 1.0))))


def pose_cut(u):
    """A hairdresser at work behind the chair: the hands at the head of whoever sits there."""
    s, b = math.sin(TAU * u), math.sin(2.0 * TAU * u)
    return make_pose(hip=(0.012 * s, STAND_HIP - 0.006, 0.0), lean=0.10 + 0.012 * b, nod=0.34 + 0.03 * s, turn=0.06 * s,
                     arms=(("at", (0.10 + 0.02 * s, 1.30 + 0.02 * b, 0.42), (0.7, -0.8, -0.2)),
                           ("at", (-0.06 - 0.03 * s, 1.33 + 0.03 * s, 0.44), (-0.7, -0.8, -0.2))), palm=(0.2, 0.2))


def pose_wave(u):
    """The church member who stops you: waves, a Bible in the other hand."""
    wv = math.sin(TAU * u)
    return make_pose(lean=0.02, nod=0.03, arms=(("ik", (0.17, 1.06, 0.27), (0.6, -1.0, -0.3)), ("fk", 2.45, 0.30, 0.35 + 0.40 * wv)))


def pose_preach(u):
    g = 0.5 + 0.5 * math.sin(TAU * u)
    return make_pose(lean=0.02, nod=0.02, turn=0.25 * math.sin(TAU * u + 1.0), arms=(("ik", (0.17, 1.10, 0.30), (0.6, -1.0, -0.3)), ("fk", 1.3 + 0.35 * g, 0.40, 0.5 + 0.3 * g)))


def pose_seated(seat, kind):
    """-> pose(u) of somebody sitting on a seat `seat` m high (kind 0: hands on the lap, 1: a phone, 2: hands together)."""
    legs = (("ik", (FW, FOOT_Y * PEOPLE_K, 0.36 + 0.02 * (kind == 0)), (0.0, 0.3, 1.0)), ("ik", (-FW, FOOT_Y * PEOPLE_K, 0.40), (0.0, 0.3, 1.0)))

    def fn(u):
        b, hy = math.sin(2.0 * TAU * u), seat + SIT_HIP
        if kind == 1:
            arms, nod, turn = (("ik", (0.15, hy + 0.12, 0.28), (0.5, -0.5, -0.2)), ("ik", (-0.03, hy + 0.28, 0.32), (-0.6, -1.0, -0.2))), 0.50, 0.0
        elif kind == 2:
            arms, nod, turn = (("ik", (0.05, hy + 0.16, 0.34), (0.6, -0.8, -0.2)), ("ik", (-0.05, hy + 0.17, 0.35), (-0.6, -0.8, -0.2))), 0.10, 0.30 * math.sin(TAU * u)
        else:
            arms, nod, turn = (("ik", (0.14, hy + 0.11, 0.30), (0.5, -0.5, -0.2)), ("ik", (-0.14, hy + 0.11, 0.30), (-0.5, -0.5, -0.2))), 0.06, 0.18 * math.sin(TAU * u)
        return make_pose(hip=(0.0, hy, -0.06), lean=0.05 + 0.012 * b, nod=nod + 0.02 * math.sin(TAU * u + 1.0), turn=turn, arms=arms, legs=legs)
    return fn


def pose_fallen(u):
    """Lying on the back (the head away from where the feet are: 0.8 m behind the middle)."""
    J = make_pose(nod=0.1, turn=0.35, arms=(("fk", 0.10, 0.85, 0.35), ("fk", -0.05, 0.55, 0.6)),
                  legs=(("ik", (0.17, FOOT_Y * PEOPLE_K, 0.05), (0.2, 0.3, 1.0)), ("ik", (-0.16, FOOT_Y * PEOPLE_K + 0.12, 0.10), (-0.3, 0.3, 1.0))), feet=(0.5, 0.5))
    return pose_xform(J, -math.pi / 2, (0.0, 0.125, 0.9))


def seat_under(key, x, z):
    """The top of the seat at (x, z) in room `key` (a chair, a pew ...: something standing on the floor, its top
    0.3 ... 0.65 m high), or SEAT_H."""
    tops = [it[6] + it[4] for it in ROOMS[key]["items"]
            if it[6] < 0.3 and 0.3 <= it[6] + it[4] <= 0.65 and abs(x - it[0]) <= it[2] / 2 and abs(z - it[1]) <= it[3] / 2]
    return max(tops) if tops else SEAT_H


def v_mix(a, b, k):
    return tuple(p + (q - p) * k for p, q in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(a):
    n = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-9 else (0.0, 1.0, 0.0)


class PeopleMixin:
    def setup_people(self):
        self.batch = BoxBatch(self.world_root, "movers")
        self.round = RoundBatch(self.world_root)    # (balls, bars, tyres)
        self.humans = Humans(self.world_root)
        self._gaze = {}                             # who -> how far their head is turned to you (gaze)
        self._looks = {}                            # who -> Look (look_for)
        self._room_npcs = {}
        self.act_words = []                         # (text, (x, y, z), colour, big) floating over the scene

    # ================= every frame =================
    def draw_movers(self):
        B, H, R = self.batch, self.humans, self.round
        B.begin()
        R.begin()
        H.begin()
        self._view()
        H.only_in_mirrors(bool(self.cam.fp and self.inside and not self.act and not self.mirror))
        self.act_words = []
        if self.act:
            self.act_actor()
        elif self.pen:
            self.pen_draw()                                     # (penalties: you, the keeper, the ball - penalty.py)
        elif self.ft:
            self.ft_draw()                                      # (free throws: you and the ball - freethrow.py)
        if self.inside:
            self.draw_room_people()
            self.hoops_draw()                                   # (the basketball hall's rims and nets)
        else:
            self.draw_outdoor_people()
            self.fb_draw()                                      # (the ball on the Sports Field)
        self.draw_weather_boxes()
        if self.cam.fp and not self.act and self.bike_mode() == "ubike":
            self.fp_bike()
        bv = self.bus_vis
        if bv and self.anim:
            if bv["inside"] and self.cam.fp and not bv.get("upper"):
                self.cabin_parts(bv)                            # (in the lower deck's cabin)
            else:
                self.bus_door(bv["c"][0], bv["c"][1], bv["h"], bv["door"])
                self.upper_parts(bv)                            # (the bus from outside, or you upstairs)
        self.draw_reflected()
        B.flush()
        R.flush()
        H.flush()

    def bike_mode(self):
        """'ubike' while riding your own bike (also on a Ubike leg of a trip), 'bus' on a bus leg, else 'walk'."""
        if self.anim:
            return self.anim["legs"][min(self.anim["i"], len(self.anim["legs"]) - 1)]["mode"]
        if self.biking and not self.inside and not self.act:
            return "ubike"
        return "walk"

    def _view(self):
        c = self.cam
        if c.fp:
            self._vx, self._vz = self.pl_pos
            yaw, ey, zoom = c.fyaw, self.eye_now, c.fov_k
        else:
            self._vx, self._vz = c.px, c.pz
            yaw, ey, zoom = c.yaw, c.py, 1.45
        self.humans.eye, self.humans.zoom = (self._vx, ey, self._vz), max(0.5, zoom)
        self._vf = (-math.sin(yaw), -math.cos(yaw))

    def seen(self, x, z, far=140.0):
        """Distance from the eye, or None when it is too far away, behind the eye or not on the map you are on (people,
        riders and dogs never leave their map: the bus is the only way across; buses.py fades the buses instead)."""
        if zone_of(x, z) != self.map_zone:
            return None
        dx, dz = x - self._vx, z - self._vz
        d2 = dx * dx + dz * dz
        if d2 > far * far:
            return None
        if d2 > 9.0 and dx * self._vf[0] + dz * self._vf[1] < -2.5:
            return None
        return math.sqrt(d2)

    def draw_outdoor_people(self):
        cnt = self.npc_count()
        for i, n in enumerate(self.npcs[:cnt]):                    # pedestrians
            if n["hide"] > 0:
                continue
            x, z = n["pos"]
            if self.seen(x, z) is not None:
                self.walker(n, ("npc", i), x, z)
        for v in self.vehicles:                                    # Ubike riders (the buses are models: buses.py)
            if v["kind"] != "bike":
                continue
            d = self.seen(v["x"], v["z"])
            if d is not None:
                self.rider(v, d)
        if cnt >= 10:                                              # people sitting on the lake benches
            for bi, shirt in SEATED:
                j = bi % len(BENCHES)
                if self.seated == j:
                    continue
                bx, bz, by = BENCHES[j]
                d = self.seen(bx, bz)
                if d is not None:
                    lk = self.look_for(("bench", bi), hexrgb(shirt), hexrgb("#3b3b3b"), hexrgb("#111111"), STUDENTS, False)
                    self.sitter(lk, bx, bz, by, BENCH_SEAT_Y, bi % 3, key=("bench", bi))
        iv = self.inviter
        if iv:
            lk = self.look_for(("inviter",), iv["shirt"], iv["pants"], iv["hair"], ("m_suit",), False)
            x, z, hd = iv["pos"][0], iv["pos"][1], iv["head"]
            if iv["leaving"]:
                row = self.frame_of("walk_book", lk, 48, lambda u: pose_walk(u, True), iv["phase"] / TAU)
                self.human(lk, x, z, hd, row, y=ground_y(x, z))
            else:
                self.human(lk, x, z, hd, *self.looped("wave", lk, 32, pose_wave, 1.05), y=ground_y(x, z), smile=0.7, mouth=self.talking(lk),
                           gaze=self.gaze(("inviter",), x, z, hd))
            self.book(x, z, hd, (0.17, 1.06 + ground_y(x, z), 0.30))
        if self.weather != "typhoon":
            for dg in self.dogs:
                d = self.seen(dg["x"], dg["z"], 110.0)
                if d is not None:
                    self.dog(dg)
        for f in self.people_now:                                  # friends and teachers at the lake
            if self.seen(f["x"], f["z"]) is not None:
                self.friend(f)

    def draw_room_people(self):
        key = self.room                                         # (the room of the floor you are on)
        lst = self._room_npcs.get(key)
        if lst is None:
            r = ROOMS[key]
            gym, church = key.startswith("gym"), key == "church"
            lst = self._room_npcs[key] = []
            for i, (n, owner) in enumerate(zip(r["npcs"], r["owners"])):
                sty = n[7] if len(n) > 7 else None
                pool = ("m_elder",) if sty == "pastor" else (("m_shirt", "f_tee")[i],) if key == "salon" and i < 2 else (SPORTY if gym else (CHURCHGOERS if church else (STUDENTS if n[6] else STAFF)))
                lk = self.look_for((key, i), hexrgb(n[3]), hexrgb(n[4]), hexrgb(n[5]), pool, False)
                lst.append((n[0], n[1], n[2], lk, n[6], sty, seat_under(key, n[0], n[1]), owner, i))
        shut = {}
        st = self.act["stage"] if self.act else None
        serving = st["clerk"]["i"] if st and "clerk" in st and st["room"] == key else None
        for x, z, hd, lk, sit, sty, seat, owner, i in lst:
            if owner is not None:                               # (the staff and the customers of a counter that is
                if owner not in shut:                           #  shut have gone home: interiors._mk owners)
                    shut[owner] = bool(self.shut_why(owner))
                if shut[owner]:
                    continue
            if i == serving:                                    # who stamps your form (nthu/activities.pose_the_clerk)
                J = self.pose_the_clerk(st, self.act["t"])
                J["mouth"] = self.talking(lk) if J["mouth_talk"] else 0.0
                self.rig(J, lk, x, z, hd, near=True, smile=0.4)
                continue
            if sit:
                self.sitter(lk, x, z, hd, seat, 2 if key == "church" else lk.seed % 3, key=(key, i) if key != "church" else None)
            elif sty == "pastor":
                self.human(lk, x, z, hd, *self.looped("preach", lk, 48, pose_preach, 3.7), smile=0.5, mouth=self.talking(lk))
                self.pastor_bits(x, z, hd)
            else:                                               # (who serves you talks while you choose)
                say = bool(self.modal) and (self.modal.get("at") == (owner or self.inside) or (key == "salon" and i == 0 and self.mirror))
                self.stander(lk, x, z, hd, key=(key, i), mouth=self.talking(lk) if say else 0.0, smile=0.4 if say else 0.12,
                             kind=3 if key == "salon" and i < 2 else (0 if say else None))
        if self.mirror:
            self.draw_mirror()
        if not self.act:
            for f in self.people_now:
                self.friend(f)
        elif self.act["stage"].get("teacher"):                  # office hours: the teacher you talk to, facing you
            self.friend(self.act["stage"]["teacher"])

    def friend(self, f):
        d = FRIENDS[f["fid"]]
        lk = self.look_for(("friend", f["fid"]), hexrgb(d["shirt"]), hexrgb(d["pants"]), hexrgb(d["hair"]), (FRIEND_LOOKS[f["fid"]],), d["role"] != "teacher")
        near = math.hypot(f["x"] - self._vx, f["z"] - self._vz) < 5.0
        say = bool(self.modal and self.modal.get("who") == f["fid"]) or (self.act and self.act["stage"]["kind"] == "office" and self.act["t"] % 2.4 > 1.3)
        self.stander(lk, f["x"], f["z"], f["head"], y=0.0 if self.inside else ground_y(f["x"], f["z"]), smile=(0.45 if say else 0.75) if near or say else 0.15, kind=0,
                     mouth=self.talking(lk) if say else 0.0, key=("friend", f["fid"]))

    # ================= people =================
    def look_for(self, key, shirt, pants, hair, pool, bag):
        """The Look of somebody (key: who): one of the models of the pool, always the same for the same key."""
        lk = self._looks.get(key)
        if lk is None:
            seed = zlib.crc32(repr((key, shirt)).encode())
            who = pool[seed % len(pool)]
            skin = self.humans.skins[SKINS.get(who, who[0] + "_asian")]
            b = None
            if bag and who not in ("m_suit", "m_elder", "f_prof"):
                b = BAGS[(seed >> 5) % len(BAGS)]
                if max(abs(p - q) for p, q in zip(b, shirt)) < 40:  # (not the colour of the shirt)
                    b = BAGS[((seed >> 5) + 1) % len(BAGS)]
            lk = self._looks[key] = Look(who, skin, shirt, pants, hair, b, (seed >> 9) & 1023)
            self.give_head(lk, SKINS.get(who, who[0] + "_asian"), zlib.crc32(repr((shirt, "head", key)).encode()), FRIEND_HEADS.get(key[1]) if key[0] == "friend" else None)
        return lk

    @staticmethod
    def give_head(lk, skin, seed, head=None):
        """A face and a hairstyle (head: which ones, with or without glasses) for somebody with this skin."""
        x = lk.sex
        older = skin.endswith(("_mid", "_old"))
        if head is None:
            faces, cuts = OLDER_FACES[skin] if older else tuple(FACES[x]), OLDER_HAIR[x] if older else tuple(HAIR[x])
            head = faces[seed % len(faces)], cuts[(seed >> 8) % len(cuts)], (seed >> 16) % (2 if older else 4) == 0
            if skin.endswith("_old"):
                lk.hair = (150, 150, 152)
        face, cut, glasses = head
        lk.extra = (f"p_{x}_face_{face}_{skin[skin.rindex('_') + 1:]}", f"p_{x}_hair_{cut}") + ((f"p_{x}_glasses",) if glasses else ())
        lk.far = f"far_{x}_{cut}"

    def gaze(self, key, x, z, head, y=1.66, far=4.2):
        """How far somebody's head is turned (sideways, down) to look at you, eased: when you are near and not behind."""
        g = self._gaze.get(key)
        if g is None:
            g = self._gaze[key] = [0.0, 0.0]
        tx = ty = 0.0
        c = self.cam
        if c.fp and not self.act:
            dx, dz = self._vx - x, self._vz - z
            d = math.hypot(dx, dz)
            if 0.25 < d < far:
                a = (math.atan2(dx, dz) - head + math.pi) % TAU - math.pi
                if abs(a) < 2.0:
                    tx = clampf(a, -1.15, 1.15)
                    ty = clampf(math.atan2(y - self.eye_now, d), -0.55, 0.55)
        k = min(1.0, self.dt * 5.0)
        g[0] += (tx - g[0]) * k
        g[1] += (ty - g[1]) * k
        return (g[0], g[1]) if abs(g[0]) + abs(g[1]) > 0.004 else (0.0, 0.0)

    def blink_of(self, lk):
        """Everybody blinks now and then, each in their own time."""
        p = 3.1 + (lk.seed % 17) * 0.13
        k = (self.clock_t + lk.seed * 0.37) % p
        return max(0.0, 1.0 - abs(k - 0.09) / 0.09) if k < 0.18 else 0.0

    def talking(self, lk):
        t = self.clock_t * 7.0 + lk.seed
        return 0.55 * max(0.0, math.sin(t) * math.sin(t * 0.37 + 1.0))

    def looped(self, name, lk, n, fn, period, key=None):
        """(row, next row, how far between them) of a loop, at lk's own time."""
        r0 = self.humans.loop(key or name, lk.sex, n, fn)
        u = (self.clock_t / period + lk.seed * 0.137) % 1.0 * n
        i = int(u)
        return r0 + i % n, r0 + (i + 1) % n, u - i

    def frame_of(self, name, lk, n, fn, u):
        return self.humans.loop(name, lk.sex, n, fn) + int(u % 1.0 * n) % n

    def human(self, lk, x, z, head, row, row_b=0, mix=0.0, y=0.0, glow=0.0, smile=0.12, mouth=0.0, blink=None, **kw):
        self.humans.add(lk, x, y, z, head, row, row_b, mix, glow, self.blink_of(lk) if blink is None else blink, mouth, smile, **kw)

    def walker(self, n, key, x, z):
        """A pedestrian: walking, waiting at a crossing, knocked over, getting up."""
        lk = self.look_for(key, n["shirt"], n["pants"], n["hair"], STUDENTS, True)
        walk = self.frame_of("walk", lk, 48, WALK[lk.sex], walk_round(lk.sex, n["phase"]))
        idle, _b, _m = self.looped("idle", lk, 40, IDLE[lk.sex], 5.0)
        gy = ground_y(x, z)                                        # (up and down the curbs, not in a jump)
        y = n["gy"] = gy if abs(gy - n.get("gy", gy)) < 0.004 else n["gy"] + (gy - n["gy"]) * min(1.0, self.dt * 9.0)
        moved = n["phase"] != n.get("seen_ph")                     # (a little blend from walking to standing and back)
        n["seen_ph"] = n["phase"]
        w = n["go"] = clampf(n.get("go", 1.0) + (self.dt if moved else -self.dt) * 5.0, 0.0, 1.0)
        if n["fall"] > 0 or n["rec"] > 0.55:
            down = self.frame_of("fallen", lk, 1, pose_fallen, 0.0)
            k = clampf((FALL_T - n["fall"]) / 0.22, 0.0, 1.0) if n["fall"] > 0 else (n["rec"] - 0.55) / 0.45
            # (lying, the body is turned round: the head where the face was looking)
            if k > 0.5:
                self.human(lk, x, z, n["head"] + math.pi, down, idle, min(1.0, 2.0 - 2.0 * k), y=y, blink=1.0, smile=0.0, bag=False)
            else:
                self.human(lk, x, z, n["head"], idle, down, 0.4 * k, y=y, blink=1.0, smile=0.0)
            return
        self.human(lk, x, z, n["head"], walk, idle, 1.0 - w, y=y, gaze=self.gaze(key, x, z, n["head"], 1.66 * SIZE[lk.sex], far=3.4))

    def stander(self, lk, x, z, head, y=0.0, glow=0.0, smile=0.12, kind=None, mouth=0.0, key=None):
        """Somebody standing about (kind 0: idle, 1: the weight on one leg, 2: looking at a phone, 3: cutting hair)."""
        kind = (0, 1, 0, 2, 1)[lk.seed % 5] if kind is None else kind
        name, fn, per = (("idle", IDLE[lk.sex], 5.0), ("rest", pose_rest, 8.0), ("phone", pose_phone, 6.0), ("cut", pose_cut, 2.6))[kind]
        sz = SIZE[lk.sex]
        g = self.gaze(key, x, z, head, 1.66 * sz + y) if key and kind != 3 else (0.0, 0.0)
        if kind == 2 and (g[0] or g[1]):                           # (up from the phone)
            g = (g[0], g[1] - 0.42 * min(1.0, abs(g[0]) + abs(g[1])))
        self.human(lk, x, z, head, *self.looped(name, lk, 40, fn, per), y=y, glow=glow, smile=smile + (0.25 if g[0] or g[1] else 0.0), mouth=mouth,
                   gaze=g)
        if kind == 2:
            self.in_hand(x, z, head, (-0.05 * sz, 1.235 * sz + y, 0.335 * sz), 0.075, 0.012, 0.15, (30, 34, 44), 0.6)

    def sitter(self, lk, x, z, head, seat, kind, y=0.0, glow=0.0, key=None):
        k = ("sit", round(seat, 2), kind)
        sz = SIZE[lk.sex]
        g = self.gaze(key, x, z, head, seat + 0.82 * sz, 3.2) if key else (0.0, 0.0)
        if kind == 1 and (g[0] or g[1]):
            g = (g[0], g[1] - 0.40 * min(1.0, abs(g[0]) + abs(g[1])))
        self.human(lk, x, z, head, *self.looped(k, lk, 32, pose_seated(round(seat, 2), kind), 6.0, k), y=y, glow=glow, gaze=g)
        if kind == 1:
            self.in_hand(x, z, head, (-0.02, seat + (SIT_HIP + 0.315) * sz, -0.06 + 0.36 * sz), 0.075, 0.012, 0.15, (30, 34, 44), 0.8)

    def in_hand(self, x, z, head, p, w, d, h, col, tilt=0.0):
        """A little box in somebody's hands, at p (sideways, up, forward), its top leaning forward by tilt."""
        cs, sn = math.cos(head), math.sin(head)
        ct, st = math.cos(tilt), math.sin(tilt)
        c = (x + p[0] * cs + p[2] * sn, p[1], z - p[0] * sn + p[2] * cs)
        self.batch.box3(c, (cs, 0.0, -sn), (sn * st, ct, cs * st), (sn * ct, -st, cs * ct), w, h, d, col)

    def book(self, x, z, head, p):
        """The Bible."""
        self.in_hand(x, z, head, p, 0.15, 0.04, 0.21, (28, 26, 30), 0.5)
        self.in_hand(x, z, head, (p[0], p[1] + 0.012, p[2] + 0.02), 0.018, 0.012, 0.11, GOLD, 0.5)
        self.in_hand(x, z, head, (p[0], p[1] + 0.032, p[2] + 0.03), 0.06, 0.012, 0.018, GOLD, 0.5)

    def pastor_bits(self, x, z, head):
        """The white stole with a gold cross, the open Bible."""
        for sx in (-1, 1):
            for y0, y1, z0, z1 in ((1.30, 1.45, 0.128, 0.075), (1.10, 1.31, 0.143, 0.133), (0.80, 1.11, 0.145, 0.143)):
                self.in_hand_bar(x, z, head, (sx * 0.085, y0, z0), (sx * (0.085 if y1 < 1.4 else 0.075), y1, z1), 0.065, 0.012, (240, 236, 224))
        self.in_hand(x, z, head, (0.085, 0.92, 0.152), 0.014, 0.008, 0.10, GOLD)
        self.in_hand(x, z, head, (0.085, 0.94, 0.152), 0.045, 0.008, 0.014, GOLD)
        self.in_hand(x, z, head, (0.17, 1.10, 0.34), 0.26, 0.05, 0.20, (30, 30, 34), 1.2)

    def in_hand_bar(self, x, z, head, a, b, w, d, col):
        cs, sn = math.cos(head), math.sin(head)
        p, q = ((x + v[0] * cs + v[2] * sn, v[1], z - v[0] * sn + v[2] * cs) for v in (a, b))
        self.batch.obox(p, q, w, d, col, (sn, 0.0, cs))

    def rig(self, J, lk, x, z, head, y=0.0, glow=0.0, **kw):
        """Somebody in the pose J of one of the game's scenes."""
        self.human(lk, x, z, head, self.humans.pose(lk.sex, J), y=y, glow=glow, mouth=J.get("mouth", 0.0),
                   blink=J["blink"] if J.get("blink") else (1.0 if J.get("eyes", 1.0) < 0.5 else None), **kw)

    # ================= bicycles: the Ubike (nthu3d/ubike.py) =================
    def bike(self, x, z, head, s, wheel, crank, steer, lift=0.0, detail=True):
        B = self.batch
        cs, sn = math.cos(head), math.sin(head)

        def W(p):
            return (x + (p[0] * cs + p[2] * sn) * s, lift + p[1] * s, z + (-p[0] * sn + p[2] * cs) * s)
        up = (0.0, 1.0, 0.0)
        for part in ubike_parts(steer, crank, detail):
            if part[0] == "tube":
                _k, p, q, w, wb, col = part
                (self.round.rod if round_tube(w, wb) else B.obox)(W(p), W(q), w * s, wb * s, col)
            elif part[0] == "box":
                _k, (bx, bz), w, d, h, y0, yaw, col = part
                c = W((bx, 0.0, bz))
                B.ybox(c[0], c[2], w * s, d * s, h * s, col, lift + y0 * s, head + yaw)
            else:                                                # the wheels, their spokes turned by `wheel`
                _k, hub, yaw = part
                fwd = (math.sin(head + yaw), 0.0, math.cos(head + yaw))
                self.round.wheel(W(hub), fwd, up, BIKE_R * s, wheel, TYRE_W * s, TIRE, UB["spoke"] if detail else None, s)

    def simple_bike(self, x, z, head, lift=0.0):
        """The far-away bike: a white frame, the orange cover at its back and two wheels (their bottom `lift` - SIT
        up, as the full bike's)."""
        B = self.batch
        cs, sn = math.cos(head), math.sin(head)
        y = lift - SIT
        B.ybox(x, z, 0.22, 1.9, 0.18, UB["frame"], y + 0.45, head)
        B.ybox(x - 0.62 * sn, z - 0.62 * cs, 0.24, 0.62, 0.16, UB["orange"], y + 0.62, head)
        for lz in (-0.85, 0.85):
            wx, wz = x + lz * sn, z + lz * cs
            B.ybox(wx, wz, 0.08, 0.84, 0.30, TIRE, y + 0.27, head)
            B.ybox(wx, wz, 0.08, 0.30, 0.84, TIRE, y, head)

    def rider(self, v, d):
        r = v["rider"]
        lk = self.look_for(("rider", r["loop"], r["off"]), r["shirt"], hexrgb("#2f3a5a"), r["hair"], ("m_tee", "f_tee", "m_long", "f_shorts", "m_plain", "f_long"), True)
        cr, st = r.get("cr", 0.0), r.get("steer", 0.0)
        lift = Y_PAINT + SIT                                     # (the tyres on the road's paint, never in it - 1 cm over
        #                                                          the bare asphalt - and the rider with them)
        if d > 60:                                               # far away: the cheap bike
            self.simple_bike(v["x"], v["z"], v["head"], lift)
            cr = round(cr * 2.0) / 2.0
        else:
            self.bike(v["x"], v["z"], v["head"], 1.0, r.get("ang", 0.0), cr, st, lift, d < 25)
        self.rig(ride_pose(cr, st, down=v["speed"] < 0.35), lk, v["x"], v["z"], v["head"], y=lift)

    def fp_bike(self):
        """What the rider sees of his own bike (port of draw_fp_bike): handlebar with grips and hands, bell, basket
        and his knees going up and down - fixed in front of the eye, like the overlay of the pygame version.
        Positions are the pygame ones in pixels of the 1200 x 720 view, at 1 mm per pixel 0.6 m in front of the eye."""
        c = self.cam
        cy_, sy_, cp, sp = math.cos(c.fyaw), math.sin(c.fyaw), math.cos(c.fpitch), math.sin(c.fpitch)
        F = (-sy_ * cp, -sp, -cy_ * cp)
        R = (cy_, 0.0, -sy_)
        Uv = (-sy_ * sp, cp, -cy_ * sp)
        bk = (-F[0], -F[1], -F[2])                              # (R, Uv, bk) is right-handed
        ex, ey, ez = self.pl_pos[0], self.eye_now, self.pl_pos[1]
        k = 0.001 / max(0.75, c.fov_k)
        B = self.batch

        def P(px, py, depth):                                   # layout pixel -> world point
            X, Y, D = (px - 600) * k * depth / 0.6, (360 - py) * k * depth / 0.6, depth
            return (ex + R[0] * X + Uv[0] * Y + F[0] * D, ey + R[1] * X + Uv[1] * Y + F[1] * D,
                    ez + R[2] * X + Uv[2] * Y + F[2] * D)

        def rect(x0, y0, x1, y1, col, depth=0.6, thick=0.012, glow=0.0):
            m = k * depth / 0.6
            B.box3(P((x0 + x1) * 0.5, (y0 + y1) * 0.5, depth), R, Uv, bk, abs(x1 - x0) * m, abs(y1 - y0) * m, thick, col, glow)

        def bar(a, b, w, col, depth=0.6):
            m = k * depth / 0.6
            B.obox(P(a[0], a[1], depth), P(b[0], b[1], depth), w * m, 0.012, col, bk)
        cr, v, st = self.bike_cr, self.bike_v, self.bike_steer
        mv = min(1.0, v / 4.0)
        sway = math.sin(cr) * 4.0 * mv
        bob = abs(math.sin(cr * 2.0)) * 3.0 * mv
        cx = 600 + int(sway - st * 120)
        yb = 720 - 150 + int(bob)
        tilt = int(st * 90)
        top_y = yb - 62
        rect(cx - 168, top_y, cx + 168, yb - 6, UB["basket"], 0.66)                    # the basket in front of the bars
        rect(cx - 188, yb - 6, cx + 188, yb + 14, (84, 38, 34), 0.65)
        for i in range(-5, 6, 2):
            bar((cx + i * 28, top_y + 2), (cx + int(i * 33), yb - 6), 3, UB["wicker"], 0.645)
        bar((cx - 150, top_y), (cx + 150, top_y), 5, (128, 70, 54), 0.645)
        dk = UB["dark"]
        rect(cx - 11, yb + 6, cx + 11, 760, UB["frame"], 0.62)                         # stem
        rect(cx - 50, yb - 34, cx + 50, yb + 8, UB["orange"], 0.596, 0.02)            # the display on the bars
        rect(cx - 34, yb - 28, cx + 34, yb - 8, UB["screen"], 0.582, 0.004)           # (in front of the display)
        pts = [(cx - 262, yb + 34 + tilt), (cx - 200, yb + 6 + tilt // 2), (cx, yb - 4), (cx + 200, yb + 6 - tilt // 2),
               (cx + 262, yb + 34 - tilt)]
        for a, b in zip(pts, pts[1:]):                                                 # handlebar
            bar(a, b, 14, dk, 0.6)
        bx, by = cx - 110, yb - 20 + tilt // 3                                         # the bell
        rect(bx - 15, by - 15, bx + 15, by + 15, (190, 194, 204), 0.59, 0.02)
        rect(bx - 8, by - 10, bx + 2, by, (236, 238, 244), 0.585, 0.005)
        hands, knees = [], []
        for sd in (-1, 1):                                                             # the grips, your hands on them
            hx, hy = cx + sd * 248, yb + 32 - sd * tilt
            rect(hx - 34, hy - 13, hx + 34, hy + 13, UB["brown"], 0.585)
            hands.append(P(hx, hy - 20, 0.565))
        for sd in (-1, 1):                                                             # knees going up and down
            ph = cr if sd < 0 else cr + math.pi
            up = 0.5 - 0.5 * math.cos(ph)
            knees.append(P(cx + sd * 135, 720 - 5 - 60 * up * (0.25 + 0.75 * mv), 0.60))
        self.fp_body((ex, ey, ez), hands, knees)

    def fp_body(self, eye, hands, knees):
        """Your own arms and thighs on the bike: the hands at the (left, right) points on the grips, the knees at theirs."""
        c = self.cam
        head = c.fyaw + math.pi
        cs, sn = math.cos(head), math.sin(head)

        def local(p):
            dx, dz = p[0] - eye[0], p[2] - eye[2]
            return (dx * cs - dz * sn, p[1] - eye[1], dx * sn + dz * cs)
        # (the screen's left is the body's left: +x; the body hangs below the eye and turns with the view)
        hl, hr = local(hands[0]), local(hands[1])
        if hl[0] < hr[0]:
            hl, hr = hr, hl
        kl, kr = local(knees[0]), local(knees[1])
        if kl[0] < kr[0]:
            kl, kr = kr, kl
        J = make_pose(hip=(0.0, 0.0, 0.0), arms=(("ik", (0.2, 0.5, 0.4), (0.9, -0.8, -0.2)), ("ik", (-0.2, 0.5, 0.4), (-0.9, -0.8, -0.2))))
        J = pose_xform(J, c.fpitch, (0.0, 0.0, 0.0))
        cp, sp = math.cos(c.fpitch), math.sin(c.fpitch)
        oy, oz = -0.765 * self.me_k, 0.02                                              # from the eye to the hip
        J["sized"] = True                                                              # (the hands and the knees are where they are)
        hip = (0.0, oy * cp - oz * sp, oy * sp + oz * cp)
        for k in ("hip", "sh", "head"):
            J[k] = tuple(a + b for a, b in zip(J[k], hip))
        for k in ("armL", "armR", "legL", "legR"):
            J[k] = tuple(tuple(a + b for a, b in zip(q, hip)) for q in J[k])
        J["armL"] = (J["armL"][0], (J["armL"][0][0] + 0.16, J["armL"][0][1] - 0.22, J["armL"][0][2] + 0.10), hl)
        J["armR"] = (J["armR"][0], (J["armR"][0][0] - 0.16, J["armR"][0][1] - 0.22, J["armR"][0][2] + 0.10), hr)
        J["palm"] = (1.2, 1.2)

        def legs(bones, sk):                                                           # (the thighs come up from below)
            for s, kn, sx in (("L", kl, 1.0), ("R", kr, -1.0)):
                l1, _l2, d1, _d2 = sk.limb["leg" + s]
                d = _unit((sx * 0.06, 0.52 * cp + 0.30 * sp, 0.85 * cp - 0.52 * sp))
                i, j = sk.bones.index("thigh" + s), sk.bones.index("shin" + s)
                at = tuple(a - b * l1 for a, b in zip(kn, d))
                bones[i] = (q_swing(d1, d), at)
                bones[j] = (bones[j][0], kn)
        lk = self.my_look(self.outfit, self.me)
        self.human(lk, eye[0], eye[2], head, self.humans.pose(lk.sex, J, legs), y=eye[1], near=True, part=2, shadow=0.0)

    # ================= dogs (port of DogMixin.draw_dog) =================
    def dog(self, d):
        """A stray dog (humans.py's dog model, in the poses of dogs3d.py): it looks at you when you are near."""
        x, z = d["x"], d["z"]
        lk = dog_look(d["coat"])
        row = dog_row(self.humans, d, self.clock_t)
        self.humans.add(lk, x, ground_y(x, z) - (0.0 if d["st"] != "lie" else 0.02), z, d["head"], row, gaze=self.gaze(("dog", id(d)), x, z, d["head"], 0.72, 6.0),
                        shadow=0.75)
        for age, off in d["hearts"]:                                         # hearts float up while it is petted
            self.heart(x + off, 1.0 + age * 0.55, z, 1.0 + 0.3 * age)

    def heart(self, x, y, z, s=1.0):
        """A little glowing heart that always turns to the eye."""
        f = _unit((self._vx - x, 0.0, self._vz - z))
        u = (0.0, 1.0, 0.0)
        r = _cross(u, f)
        B = self.batch
        for sx in (-1, 1):
            B.box3((x + r[0] * sx * 0.035 * s, y + 0.03 * s, z + r[2] * sx * 0.035 * s), r, u, f, 0.07 * s, 0.07 * s, 0.03 * s,
                   HEART, 1.0)
        k = 0.70710678
        r2 = (r[0] * k + u[0] * k, r[1] * k + u[1] * k, r[2] * k + u[2] * k)
        u2 = (u[0] * k - r[0] * k, u[1] * k - r[1] * k, u[2] * k - r[2] * k)
        B.box3((x, y - 0.005 * s, z), r2, u2, f, 0.075 * s, 0.075 * s, 0.03 * s, HEART, 1.0)

    # ================= the short scenes (port of ActMixin.draw_act_actor / draw_monitor) =================
    def act_actor(self):
        a = self.act
        st, kind, t = a["stage"], a["stage"]["kind"], a["t"]
        u = min(1.0, t / a["dur"])
        x, z = st["pos"]
        head = st["head"]
        cs, sn = math.cos(head), math.sin(head)
        if kind == "bench":                                     # hips a little behind the middle of the seat (at a
            x, z = x - sn * 0.08, z - cs * 0.08                 # table: nthu/activities.find_seat places them)
        J, props = getattr(self, "pose_" + kind)(st, t, u)
        k, fit = self.me_k, None                                # (for your size: what you hold comes nearer, too)
        if k != 1.0:
            fit, J = None if kind in WORLD_PROPS else resizer(J, k), resize(J, k)
        if "at" in J:                                           # (sitting down on the bed, lying down: beside the stage's place)
            x, z, head = x + J["at"][0], z + J["at"][1], head + J["at"][2]
            cs, sn = math.cos(head), math.sin(head)

        sleep = kind == "sleep"
        by = st.get("bed_y", 0.0) if sleep else 0.0             # (a loft bed: up there)

        def LW(p):                                              # local metres -> world
            return (x + p[0] * cs + p[2] * sn, p[1] + by, z - p[0] * sn + p[2] * cs)
        lk = self.my_look(dict(self.outfit, hat="", glasses="", shoes="") if sleep else self.outfit, self.me)   # (nobody sleeps in shoes)
        held, hung = J.get("held", (None, None)), J.get("hung", (None, None))    # (what a closed hand holds; None: it is open)
        grip = tuple(0.0 if in_it is under is None else 1.0 for in_it, under in zip(held, hung))
        self.rig(J, lk, x, z, head, y=by if self.inside or kind == "bench" else ground_y(x, z), near=True, grip=grip,
                 shadow=0.0 if sleep else 1.0, smile=0.5 if kind in ("game", "eat", "estand", "music", "shop", "bench") else 0.15)
        if sleep and st["dur"] - 0.02 > t:                      # the feet, in socks
            tip = J["socks"]
            fwd = (0.0, -math.sin(tip), math.cos(tip))
            up = (0.0, math.cos(tip), math.sin(tip))
            side, f3, u3 = (cs, 0.0, -sn), (fwd[2] * sn, fwd[1], fwd[2] * cs), (up[2] * sn, up[1], up[2] * cs)
            for leg in ("legL", "legR"):
                _hip, m, e = J[leg]
                c = tuple(e[i] + fwd[i] * 0.062 - up[i] * 0.030 for i in range(3))
                self.round.balls.box3(LW(c), side, u3, f3, 0.092, 0.092, 0.235, SOCK)
                self.round.rod(LW(v_mix(e, m, -0.10)), LW(v_mix(e, m, 0.22)), 0.082, 0.082, SOCK)
        self.act_props(props, (lambda p: LW(fit(p))) if fit else LW, head)
        if any(held) or any(hung):                              # (in the closed hands: turning with them, or hanging down)
            for hand, things, bags in zip(self.humans.hands(lk.sex, J), held, hung):
                self.act_props(things or (), lambda p: LW(hand(p)), head)
                self.act_props(bags or (), lambda p: LW(v_add(hand((0.0, 0.0, 0.0)), p)), head)
        if "doctor" in st:
            self.act_doctor_there(st, kind, t)
        if sleep and st["room"] == "hospital":
            self.sick_room(st, t)
        mon = st.get("monitor")
        if mon and kind in ("game", "type", "write"):
            self.monitor(mon, kind, t)
        words = (J.get("words") or ACT_WORDS.get(kind, [])) if J.get("asleep", True) else []      # floating words (drawn by the UI)
        hx, hy, hz = J["head"]
        for i in range(3 if words else 0):
            ph = (t * 0.45 + i / 3.0 + a["seed"]) % 1.0
            wd = words[(int(t * 0.45 + i / 3.0 + a["seed"]) + i) % len(words)]
            q = LW((hx, 0.0, hz))
            if kind == "sleep":
                q = (q[0] + 0.10 + 0.24 * ph, by + 0.98 + ph * 0.75, q[2] - 0.05 * ph)      # (up from the head on the pillow)
            else:
                q = (q[0] + (i - 1) * 0.5 + 0.2 * math.sin(ph * 6 + i), hy + 0.5 + ph * 0.7, q[2] + 0.2 * (1 - i))
            self.act_words.append((wd, q, (200, 220, 255) if kind == "sleep" else (255, 244, 170), kind == "sleep"))

    def act_props(self, props, LW, head):
        """What somebody in a scene holds or uses."""
        B = self.batch
        cs, sn = math.cos(head), math.sin(head)
        for p in props:
            if p[0] == "box":
                _k, lx, lz, w, d, h, y0, col = p
                c = LW((lx, y0 + h / 2, lz))
                B.ybox(c[0], c[2], w, d, h, col, c[1] - h / 2, head)
            elif p[0] == "ball":                                # (x, z, diameter, bottom, colour)
                c = LW((p[1], p[4] + p[3] / 2, p[2]))
                self.round.ball(c, p[3], p[5])
            elif p[0] == "egg":                                 # (the middle, the sizes, colour)
                c = LW((p[1], p[2], p[3]))
                B_ = self.round.balls
                B_.box3(c, (cs, 0.0, -sn), (0.0, 1.0, 0.0), (sn, 0.0, cs), p[4], p[5], p[6], p[7])
            elif p[0] == "cyl":                                 # (x, z, diameter, height, bottom, colour): upright
                self.round.rod(LW((p[1], p[5], p[2])), LW((p[1], p[5] + p[4], p[2])), p[3], p[3], p[6], (1.0, 0.0, 0.0))
            elif p[0] == "bar":                                 # (from, to, thickness, colour)
                self.round.rod(LW(p[1]), LW(p[2]), p[3], p[3], p[4])
            elif p[0] == "ob":
                _k, p0, p1, wa, wb, col = p
                B.obox(LW(p0), LW(p1), wa, wb, col, (0.0, 1.0, 0.0))
            elif p[0] == "quad":                                # a screen: a thin glowing plate
                pts = [LW(q) for q in p[1]]
                bm = tuple((pts[0][i] + pts[1][i]) * 0.5 for i in range(3))
                tm = tuple((pts[2][i] + pts[3][i]) * 0.5 for i in range(3))
                wd = tuple(pts[1][i] - pts[0][i] for i in range(3))
                width = math.sqrt(sum(k * k for k in wd))
                v = tuple(tm[i] - bm[i] for i in range(3))
                B.obox(bm, tm, width, 0.008, p[2], _cross(v, wd), 1.0)

    def act_doctor_there(self, st, kind, t):
        """Who examines you / listens to you, opposite you."""
        x, z, head = st["doctor"]
        J, props = (self.pose_the_doctor if kind == "doctor" else self.pose_the_counsellor)(st, t)
        lk = self.doctor_look() if kind == "doctor" else self.look_for(("counsellor",), hexrgb("#7a9bb8"), hexrgb("#4a4f5e"), hexrgb("#3a2a20"), ("f_prof",), False)
        J["mouth"] = self.talking(lk) if J["mouth_talk"] else 0.0
        self.rig(J, lk, x, z, head, near=True, smile=0.35)
        cs, sn = math.cos(head), math.sin(head)
        fit = resizer(J, SIZE[lk.sex])

        def LW(p):
            p = fit(p) if SIZE[lk.sex] != 1.0 else p
            return (x + p[0] * cs + p[2] * sn, p[1], z - p[0] * sn + p[2] * cs)
        self.act_props(props, LW, head)

    def doctor_look(self):
        """The doctor of the hospital: a white coat."""
        return self.look_for(("doctor",), hexrgb("#f6f7f9"), hexrgb("#5a6f86"), hexrgb("#1c1712"), ("m_suit",), False)

    def sick_room(self, st, t):
        """Beside your hospital bed: a drip, and the doctor on the round with a clipboard."""
        x, z = st["pos"]
        R, B = self.round, self.batch
        px, pz, steel = x - 1.12, z - 1.0, (176, 182, 190)
        R.rod((px, 0.03, pz), (px, 1.92, pz), 0.03, 0.03, steel)
        for i in range(4):
            a = i * math.pi / 2 + 0.4
            R.rod((px, 0.05, pz), (px + 0.24 * math.cos(a), 0.03, pz + 0.24 * math.sin(a)), 0.03, 0.03, steel)
        R.rod((px, 1.90, pz), (px + 0.17, 1.90, pz), 0.02, 0.02, steel)
        B.ybox(px + 0.15, pz, 0.11, 0.045, 0.20, (214, 232, 240), 1.66, 0.0, 0.15)
        B.ybox(px + 0.15, pz, 0.09, 0.047, 0.09, (150, 200, 220), 1.67, 0.0, 0.15)
        R.rod((px + 0.15, 1.55, pz), (px + 0.15, 1.66, pz), 0.022, 0.022, (230, 240, 246))
        d = (t * 0.9) % 1.0                                     # (a drop)
        R.ball((px + 0.15, 1.645 - 0.07 * d, pz), 0.010, (190, 225, 240))
        pts = [(px + 0.15, 1.55, pz), (px + 0.18, 1.20, pz + 0.05), (px + 0.34, 0.93, pz + 0.16), (x - 0.42, 0.68, z - 0.62)]   # the tube
        for p, q in zip(pts, pts[1:]):
            R.rod(p, q, 0.010, 0.010, (226, 236, 240))
        dx, dz, dh = x + 1.26, z - 0.55, -math.pi / 2 - 0.25
        lk = self.doctor_look()
        row = self.humans.pose(lk.sex, make_pose(lean=0.05, nod=0.36 + 0.06 * math.sin(t * 1.3), turn=0.12 * math.sin(t * 0.7),
                                                 arms=(("ik", (0.10, 1.10, 0.28), (0.6, -1.0, -0.3)), ("ik", (-0.07 + 0.02 * math.sin(t * 7.0), 1.15, 0.30), (-0.6, -1.0, -0.2)))))
        self.human(lk, dx, dz, dh, row, smile=0.3)
        self.in_hand(dx, dz, dh, (0.04, 1.13, 0.34), 0.22, 0.016, 0.30, (120, 84, 56), 0.5)
        self.in_hand(dx, dz, dh, (0.04, 1.142, 0.335), 0.19, 0.006, 0.25, (248, 248, 244), 0.5)

    def monitor(self, mon, kind, t):
        """The dorm computer's screen (port of draw_monitor): glowing plates just in front of it.  mon = (x, z of the
        middle of its front, width, bottom, height[, the way it faces: 0 = south, pi/2 = east])."""
        cx, zf, w, y0, h = mon[:5]
        hd = mon[5] if len(mon) > 5 else 0.0
        cs, sn = math.cos(hd), math.sin(hd)
        B = self.batch

        def scr(u0, v0, u1, v1, col, lay):
            a = w * 0.44 * (u0 + u1 - 1.0)                      # (along it, to the right as you look at it)
            o = 0.006 + lay * 0.004                             # (out of it)
            ya, yb = y0 + 0.03 + v0 * (h - 0.06), y0 + 0.03 + v1 * (h - 0.06)
            B.ybox(cx + a * cs + o * sn, zf - a * sn + o * cs, (u1 - u0) * w * 0.88, 0.003, yb - ya, col, ya, hd, 1.0)
        scr(0, 0, 1, 1, (70, 52, 120) if kind == "game" else (236, 238, 244), 0)
        if kind == "game":                                      # Blue Magpie (nthu/sim_arcade.py): stacks of books
            for i in range(3):                                  # slide by, the magpie flaps between them
                k = t * 0.32 + i / 3.0
                n = int(k)
                sx = 1.05 - (k - n) * 1.25
                x0, x1 = max(0.0, sx), min(1.0, sx + 0.12)
                if x1 - x0 > 0.01:
                    gy = 0.32 + 0.36 * ((n * 0.618 + i * 0.29) % 1.0)
                    scr(x0, 0.0, x1, gy - 0.17, (200, 90, 70), 1)
                    scr(x0, gy + 0.17, x1, 1.0, (70, 120, 200), 1)
            by = 0.5 + 0.16 * math.sin(t * 3.1)
            scr(0.24, by - 0.05, 0.32, by + 0.05, (90, 170, 255), 2)
        else:
            for i in range(5):
                scr(0.08, 0.82 - i * 0.16, 0.08 + 0.7 * ((i * 0.37) % 0.6 + 0.3), 0.88 - i * 0.16, (60, 80, 120), 1)

    # ================= the bus (the moving bits; the bodies are models, see buses.py) =================
    def bus_door(self, x, z, head, door):
        """Port of draw_bus_door: the passenger door on the right-hand side, its step and sign."""
        B = self.batch
        cs, sn = math.cos(head), math.sin(head)
        px, pz = x - 1.31 * cs + BUS_DOOR_Z * sn, z + 1.31 * sn + BUS_DOOR_Z * cs
        B.ybox(px, pz, 0.05, 1.1, 1.9, (150, 154, 168) if door > 0.5 else (74, 100, 128), 0.55, head, 0.3 if door > 0.5 else 0.0)
        if door > 0.5:
            for dz in (-0.5, 0.5):
                qx, qz = x - 1.33 * cs + (BUS_DOOR_Z + dz) * sn, z + 1.33 * sn + (BUS_DOOR_Z + dz) * cs
                B.ybox(qx, qz, 0.06, 0.06, 1.9, (238, 196, 40), 0.6, head)
        px2, pz2 = x - 1.32 * cs + BUS_DOOR_Z * sn, z + 1.32 * sn + BUS_DOOR_Z * cs
        B.ybox(px2, pz2, 0.05, 1.2, 0.12, (255, 190, 40), 2.5, head, 0.6)            # door sign
        if door > 0.5:
            B.ybox(px2, pz2, 0.34, 1.1, 0.08, (230, 200, 60), 0.55, head)            # the step

    def cabin_parts(self, bv):
        """The parts of the inside of the bus that move (port of draw_cabin): the door leaves, the swinging straps,
        the card reader's light, the passengers and the driver.  The rest is the cabin model (buses.py)."""
        B = self.batch
        bx, bz = bv["c"]
        h = bv["h"]
        t = self.clock_t
        ch, sh_ = math.cos(h), math.sin(h)

        def W3(p):                                     # (cabin-local -> world: the cabin is CAB_DZ ahead of the middle)
            z = p[2] + CAB_DZ
            return (bx + p[0] * ch + z * sh_, p[1], bz - p[0] * sh_ + z * ch)
        X = CAB_X
        g0, g1 = DOOR_GAP
        d = bv["door"]
        trim = (150, 154, 164)
        side_x = (ch, 0.0, -sh_)                       # (as hint: the leaf's width runs along the bus)
        for k, (za, zb) in enumerate(((g0, (g0 + g1) / 2), ((g0 + g1) / 2, g1))):     # the door leaves slide away
            s_ = (-0.5 if k == 0 else 0.5) * d
            B.obox(W3((-X + 0.02, FLOOR_Y + 0.02, (za + zb) / 2 + s_)), W3((-X + 0.02, DOOR_TOP, (za + zb) / 2 + s_)),
                   zb - za, 0.02, (130, 170, 200), side_x, 0.35)
            B.obox(W3((-X + 0.03, 1.0, (za + zb) / 2 + s_)), W3((-X + 0.03, 1.06, (za + zb) / 2 + s_)), zb - za, 0.025, trim,
                   side_x, 0.35)
        for lx in (-0.62, 0.62):                                                       # the straps swing
            for zz in STRAP_Z:
                if lx < 0 and zz < STAIRS[2]:
                    continue                                                           # (none over the stairs)
                sw = 0.05 * math.sin(t * 2.0 + zz * 1.3) * (0.4 + 0.6 * clampf(bv["speed"] / 6.0, 0, 1))
                a, b = (lx, 2.52, zz), (lx + sw, 2.10, zz + sw * 0.5)
                B.obox(W3(a), W3(b), 0.018, 0.018, (150, 154, 162), (0.0, 1.0, 0.0), 0.35)
                B.obox(W3((b[0], b[1], b[2] - 0.05)), W3((b[0], b[1], b[2] + 0.05)), 0.12, 0.03, (226, 228, 232), (0.0, 1.0, 0.0), 0.35)
        tap = bv.get("tap")
        lc = (60, 220, 110) if (tap is not None and self.easycard) else ((255, 170, 40) if tap is not None else (230, 60, 60))
        B.obox(W3((-0.92, 1.30, 2.83)), W3((-0.92, 1.30, 2.81)), 0.14, 0.06, lc, (0.0, 1.0, 0.0), 1.0)
        for i, (px_, pz_, kind, shirt, hair) in enumerate(BUS_PAX):                   # the passengers
            self.pax(bx, bz, h, px_, pz_ + CAB_DZ, kind, shirt, hair, t, i, False)
        for i, (px_, pz_, kind, shirt, hair) in enumerate(BUS_STANDERS):
            self.pax(bx, bz, h, px_, pz_ + CAB_DZ, kind, shirt, hair, t, i + 3, True)
        self.bus_driver(bv, t)

    def upper_parts(self, bv):
        """The people sitting in the red chairs of the upper deck (you see them from your seat and through the glass)."""
        bx, bz = bv["c"]
        night = self._world_cols.get("win_on") != self._world_cols.get("win_off")
        for i, (px_, pz_, face, kind, shirt, hair) in enumerate(UPPER_PAX):
            self.pax(bx, bz, bv["h"], px_, pz_, kind, shirt, hair, self.clock_t, i + 7, False, face, True,
                     0.35 if night else 0.0)

    def pax(self, bx, bz, h, px, pz, kind, shirt, hair, t, ph, standing, face=1, upper=False, glow=0.35):
        """One passenger (port of pax_parts), sitting on a seat or standing; (px, pz) bus-local, facing forward (face 1)
        or back (-1); the poses are made on the lower deck's floor (FLOOR_Y) and lifted onto the upper one.  People are
        rig.PEOPLE_K big: one fits one seat (its cushion top at 0.335 m over the floor: buses.py)."""
        K = PEOPLE_K
        lift = UPPER_FLOOR - FLOOR_Y if upper else 0.0
        lk = self.look_for(("pax", ph, shirt, upper), hexrgb(shirt), hexrgb("#33384a" if ph % 2 else "#4a3f36"), hexrgb(hair), STUDENTS, False)
        g = 0.004 * math.sin(t * 17.0 + ph)
        side = (0.5, -0.5, -0.2)
        if standing:
            hip = (0.03 * math.sin(t * 2.1 + ph), FLOOR_Y + STAND_HIP + g, 0.0)
            legs = (("ik", (FW, FLOOR_Y + 0.04 * K, 0.0), (0, 0.3, 1.0)), ("ik", (-FW, FLOOR_Y + 0.04 * K, 0.0), (0, 0.3, 1.0)))
            if kind == "rail":                                   # holding the nearest strap
                sz = min(STRAP_Z, key=lambda z: abs(z + CAB_DZ - pz)) + CAB_DZ
                arms = (("at", (0.62 - px, 2.12, sz - pz), (0.4, 0.0, -0.5)), ("fk", 0.08, 0.1, 0.12))
                J = make_pose(hip=hip, lean=0.04, nod=-0.1, arms=arms, legs=legs)
            else:
                arms = (("ik", (0.10 * K, hip[1] + 0.50 * K, 0.38 * K), (0.5, -0.4, -0.2)),
                        ("ik", (-0.10 * K, hip[1] + 0.52 * K, 0.38 * K), (-0.5, -0.4, -0.2)))
                J = make_pose(hip=hip, lean=0.04, nod=0.55, arms=arms, legs=legs)
        else:
            hip = (0.0, FLOOR_Y + 0.335 + SIT_HIP + g, 0.04 * K)
            hy = hip[1]
            legs = (("ik", (FW, FLOOR_Y + 0.04 * K, 0.45), (0, 0.3, 1.0)), ("ik", (-FW, FLOOR_Y + 0.04 * K, 0.45), (0, 0.3, 1.0)))
            if kind == "phone":
                arms = (("ik", (0.10 * K, hy + 0.34 * K, 0.40 * K), (0.5, -0.5, -0.2)), ("ik", (-0.10 * K, hy + 0.32 * K, 0.40 * K), (-0.5, -0.5, -0.2)))
                J = make_pose(hip=hip, lean=0.10, nod=0.45, arms=arms, legs=legs)
            elif kind == "sleep":
                arms = (("ik", (0.12 * K, hy + 0.16 * K, 0.26 * K), (0.5, -0.5, 0.0)), ("ik", (-0.12 * K, hy + 0.16 * K, 0.26 * K), (-0.5, -0.5, 0.0)))
                J = make_pose(hip=hip, lean=0.12, nod=0.8 + 0.03 * math.sin(t * 1.7 + ph), arms=arms, legs=legs, eyes=0.0)
            else:
                arms = (("ik", (0.26 * K, hy + 0.09 * K, 0.32 * K), side), ("ik", (-0.26 * K, hy + 0.09 * K, 0.32 * K), (-0.5, -0.5, -0.2)))
                turn = 0.9 if kind == "look" else 0.0
                J = make_pose(hip=hip, lean=0.02, nod=0.0, turn=turn if px * face > 0 else -turn, arms=arms, legs=legs)
        x0, z0 = bus_xf((bx, bz), h)(px, pz)
        self.rig(J, lk, x0, z0, h if face > 0 else h + math.pi, y=lift, glow=glow, shadow=0.0)

    def bus_driver(self, bv, t):
        lk = self.look_for(("driver",), hexrgb("#3a5ea8"), hexrgb("#262a38"), hexrgb("#1a1410"), ("m_shirt",), False)
        wig = 0.06 * math.sin(t * 0.9)
        K = PEOPLE_K
        hip = (0.0, FLOOR_Y + 0.40 + SIT_HIP, 0.0)                 # (on his seat: the box below)
        arms = (("ik", (0.20 + wig, 1.40, 0.31), (0.5, -0.5, -0.2)), ("ik", (-0.20 + wig, 1.40, 0.31), (-0.5, -0.5, -0.2)))
        legs = (("ik", (FW, FLOOR_Y + 0.04 * K, 0.45), (0, 0.3, 1.0)), ("ik", (-FW, FLOOR_Y + 0.04 * K, 0.45), (0, 0.3, 1.0)))
        J = make_pose(hip=hip, lean=0.1, nod=-0.05, turn=0.0, arms=arms, legs=legs)
        x0, z0 = bus_xf(bv["c"], bv["h"])(0.62, 2.85 + CAB_DZ)
        self.rig(J, lk, x0, z0, bv["h"], glow=0.35, shadow=0.0)
        self.batch.ybox(x0, z0, 0.5, 0.44, 0.40, (50, 54, 64), FLOOR_Y, bv["h"], 0.35)

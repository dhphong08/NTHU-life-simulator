"""Where you are: travelling, entering / leaving buildings, the action list of the current place."""

import math

from .activities import ACT_KIND
from .helpers import lname
from .i18n import tr
from .interiors import CHURCH_MY_SEAT, FLOORS, INTERIOR, room_key, ROOMS
from .paths import find_path, path_len
from .ride import ALIGHT_T, BOARD_T, bus_leg
from .sim import Sim
from .travel import route_segments
from .util import hexrgb
from .data import KUNMING_NAME, SHOPS, SHOPS_IN
from .world import BACK_DOOR, BENCH_LAKE, blocked_pt, BUILD, door, facing, PLACE_ZONE, POS, stop_stand, zone_of


# the two doors of a building with a BACK_DOOR: (the string key of its name, is it the second one)
EXITS = {"dorm": (("ex_dorm_front", True), ("ex_dorm_back", False)), "xcb": (("ex_xcb_front", False), ("ex_xcb_back", True))}


class LocationMixin:
    def do_travel(self, dest, mode="bus"):
        """The bus ride from a shelter, played out: a few steps to the stop, the ride, getting off."""
        if self.inside:
            self.leave_building(push=0.0)                     # fast travel starts at the door
        if self.seated is not None:
            self.stand_up()
        src = self.loc
        here = (float(self.walk_pos[0]), float(self.walk_pos[1]))
        speeds = {"walk": 13.0, "ubike": 24.0, "bus": 32.0}
        legs, cur = [], here
        segs = route_segments(src, dest, mode)
        if not segs:                                          # same place, but you stand away from its door
            segs = [(src, dest, "walk")]
        for p, q, kind in segs:
            if kind == "bus":
                sp = stop_stand(p)
                if math.hypot(cur[0] - sp[0], cur[1] - sp[1]) > 1.0:
                    legs.append(self._walk_leg(cur, sp, "walk", speeds))
                legs.append(bus_leg(p, q, speeds, cur if math.hypot(cur[0] - sp[0], cur[1] - sp[1]) <= 1.0 else sp))
                cur = stop_stand(q)
            else:
                tgt = door(q)
                if kind == "walk" and q not in ("lake", "gate", "busstop") and q in BUILD:
                    tgt = self.arrival_spot(q)
                legs.append(self._walk_leg(cur, tgt, kind, speeds))
                cur = tgt
        tgt = self.arrival_spot(dest)                         # off the bus: walk on to where you arrive (the Nanda
        if legs and legs[-1]["mode"] == "bus" and math.hypot(cur[0] - tgt[0], cur[1] - tgt[1]) > 1.5:   # stop is
            legs.append(self._walk_leg(cur, tgt, "walk", speeds))                                         # across the road)
        total = sum(l["dur"] for l in legs)
        self.modal = None
        self.inviter_leave()
        if total <= 0.05:
            Sim.do_travel(self, dest, mode)
            self.arrive()
            return
        cap = 6.0 if self.cam.fp else 4.2
        k = cap / total if total > cap else (0.8 / total if total < 0.8 else 1.0)
        for l in legs:
            l["dur"] *= k
            if l["mode"] == "bus":                                # + getting on and off
                l["dur"] = max(l["dur"], 2.4) + BOARD_T + ALIGHT_T
                l["pre"], l["post"] = BOARD_T, ALIGHT_T
        self.anim = dict(legs=legs, i=0, t=0.0)
        self.arrive_cb = lambda: Sim.do_travel(self, dest, mode)

    def arrive(self):
        """Stand in front of the place you travelled to, looking at it."""
        self.inside, self.seated, self.floor = None, None, 0
        p = self.arrival_spot(self.loc)
        self.walk_pos = [p[0], p[1]]
        self.pl_pos = p
        self.start_extra = 0.0
        self.face(POS[self.loc])

    def face(self, target, snap=False):
        """Turn the first-person camera toward a world point (x, z)."""
        dx, dz = target[0] - self.walk_pos[0], target[1] - self.walk_pos[1]
        if abs(dx) + abs(dz) < 1e-6:
            return
        goal = math.atan2(-dx, -dz)
        if snap:
            self.cam.fyaw, self.yaw_goal = goal, None
        else:
            self.yaw_goal = goal

    def invite(self):
        if self._arriving:
            self.arrive()                                       # you are standing in front of the place you reached
        px, pz = self.walk_pos
        if self._arriving:
            tx, tz = POS[self.loc]
            ang = math.atan2(tx - px, tz - pz)
        else:
            ang = math.atan2(-math.sin(self.cam.fyaw), -math.cos(self.cam.fyaw))
        pos = (px + math.sin(ang) * 2.3, pz + math.cos(ang) * 2.3)
        for da in (0.0, 0.6, -0.6, 1.2, -1.2, math.pi):         # put the NPC in front of you, on free ground
            a = ang + da
            cand = (px + math.sin(a) * 2.3, pz + math.cos(a) * 2.3)
            if not blocked_pt(cand[0], cand[1], 0.3, 0.5):
                pos = cand
                break
        self.inviter = dict(pos=pos, head=math.atan2(px - pos[0], pz - pos[1]), phase=0.0, leaving=False, t=0.0,
                            shirt=hexrgb("#1f2f5c"), pants=hexrgb("#2b2b32"), hair=hexrgb("#1a1410"))      # navy blazer
        self.face(pos, snap=True)
        Sim.invite(self)

    def on_invite_declined(self):
        if self.inviter:
            self.inviter["leaving"] = True

    def inviter_leave(self):
        self.inviter = None

    def nearest_place(self, x, z):
        """The place whose door is nearest, in the area you stand in (a door across a border is out of reach)."""
        best, bd = None, 1e9
        zn = zone_of(x, z)
        for k in POS:
            if PLACE_ZONE[k] != zn:
                continue
            dx, dz = door(k)
            d = math.hypot(x - dx, z - dz)
            if d < bd:
                best, bd = k, d
        return best, bd

    def on_kunming_bench(self):
        return isinstance(self.seated, int) and BENCH_LAKE[self.seated] == "kunming"

    def lake_name(self):
        return KUNMING_NAME if self.on_kunming_bench() else lname("lake")

    def where_line(self):
        """The line of the top-left box (and of the menu panel) that says where you are."""
        if self.inside:
            return tr("ui_in", l=self.inside_name())
        if isinstance(self.seated, int):
            return tr("ui_on_bench", l=self.lake_name())
        return tr("ui_near", l=lname(self.loc))

    def sync_loc(self):
        """self.loc = the place you are in / nearest to; start_extra = metres from you to its door.  (On a bench by
        Kun Ming Lake - not a place - you are near the nearest place, as when you stand.)"""
        if self.inside:
            self.loc, self.start_extra = self.inside, 0.0
        elif self.seated is not None and not self.on_kunming_bench():
            self.loc, self.start_extra = "lake", 0.0
        elif not self.anim:
            k, d = self.nearest_place(self.walk_pos[0], self.walk_pos[1])
            self.loc, self.start_extra = k, 1.25 * d

    def act_loc(self):
        """Whose actions the menu panel lists: the building you are in - in one with shops (data.SHOPS_IN: XCB, eight
        counters, too many for the panel; Big City: UNIQLO), the counter nearest to you; on a lake bench, the lake's."""
        if self.inside:
            if self.inside in SHOPS_IN and self.floor == 0:
                x, z = self.walk_pos
                sp = min(INTERIOR[self.inside]["spots"], key=lambda sp: math.hypot(sp[0] - x, sp[1] - z))
                return sp[5] if len(sp) > 5 else self.inside       # (Big City's own spot, or UNIQLO)
            return self.inside
        if self.seated is not None:
            return "lake"
        return None

    def act_sermon(self):
        if self.inside != "church":                             # yes to an invitation: you are in the Church at once
            self.inviter_leave()
            self.enter_building("church", fade=True)
            self.walk_pos = [CHURCH_MY_SEAT[0] + 1.2, CHURCH_MY_SEAT[1]]
            self.pl_pos = tuple(self.walk_pos)
            self.cam.fyaw = 0.0
        if self._starting:
            return Sim.act_sermon(self)
        self.start_act("church", lambda: Sim.act_sermon(self))      # (called straight from the invitation dialog)

    def act_wrap(self, tag, fn, loc=None):
        """An action of the list plays its scene (inside the "Too tired?" question of Sim.act_wrap).  Not these: the
        bed asks first, then starts its own scene; the computer game and the study quiz are played first, and their
        scene comes after (sim_arcade.py, Sim.finish_study)."""
        if tag in ACT_KIND and tag not in ("sleep", "game", "study"):
            fn = (lambda f=fn, tg=tag, lc=loc: self.start_act(tg, f, lc))
        return Sim.act_wrap(self, tag, fn, loc)

    def wake_up(self):
        """A new day starts: you wake up in your room."""
        self.biking = False
        self.fall_t = 0.0
        if self.inviter:
            self.inviter = None
        self.enter_building("dorm", fade=True)
        self.walk_pos = [INTERIOR["dorm"]["bed"][0] + 1.5, INTERIOR["dorm"]["bed"][1] + 0.3]      # beside your bed, your back to it
        self.pl_pos = tuple(self.walk_pos)
        self.cam.fyaw = -math.pi / 2

    def scene(self, tag, fn):
        self.start_act(tag, fn)

    def on_admit(self, stay):
        """The ambulance brings you to the hospital; the week in bed plays out as one long scene."""
        self.biking, self.fall_t, self.seated = False, 0.0, None
        self.stop_petting()
        self.inviter = None
        self.enter_building("hospital", fade=True)
        bed = INTERIOR["hospital"]["bed"]
        self.walk_pos = [bed[0], bed[1] + 1.9]                # when you wake up you stand at the foot of your bed
        self.pl_pos = tuple(self.walk_pos)
        self.start_act("hospital", stay)

    def day_started(self):
        self.spawn_dogs()

    def _walk_leg(self, a, b, kind, speeds):
        pts = find_path(a, b, "bike" if kind == "ubike" else "walk")
        ln = path_len(pts)
        return dict(pts=pts, mode=kind, len=ln, dur=ln / speeds[kind])

    def arrival_spot(self, k):
        k = SHOPS.get(k, k)                                   # (a shop: in front of the building it is in)
        x, z = door(k)
        if k in ("lake", "gate", "busstop", "grass") or k not in BUILD:
            return (x, z)
        fx, fz = facing(k)
        for off in (2.2, 1.6, 1.0, 0.0):
            p = (x + fx * off, z + fz * off)
            if not blocked_pt(p[0], p[1], 0.4, 0.35):
                return p
        return (x, z)

    @property
    def room(self):
        """The key in interiors.ROOMS of the room you are in (the floor of the building you are on), None outdoors.
        (self.inside is the building - the place - itself.)"""
        return room_key(self.inside, self.floor) if self.inside else None

    def inside_name(self):
        """The building you are in, with the floor when it has several: "Gymnasium (2F - Volleyball court)"."""
        label = ROOMS[self.room].get("label")
        return tr("in_floor", l=lname(self.inside), f=tr(label)) if label else lname(self.inside)

    def open_floors(self):
        """The stairs: which floor do you go to?"""
        fl = FLOORS[self.inside]
        btns = [(tr("fl_here", f=tr(r["label"])) if i == self.floor else tr(r["label"]), (lambda i=i: self.go_floor(i)),
                 i != self.floor) for i, r in enumerate(fl)]
        btns.append((tr("btn_cancel"), self.close, True))
        self.modal = dict(title=tr("fl_title", name=lname(self.inside)), lines=[tr("fl_line")], buttons=btns, esc=True)

    def go_floor(self, i):
        """Up or down the stairs: you come out of the stairwell of floor i, looking into the room."""
        self.modal = None
        self.floor, self.seated, self.ground_sit = i, None, False
        sx, sz, _reach = ROOMS[self.room]["stairs"]
        self.walk_pos = [sx + 0.5, sz - 0.5]
        self.pl_pos = tuple(self.walk_pos)
        self.cam.fyaw, self.cam.fpitch, self.yaw_goal = -math.pi / 4, 0.04, None    # (towards the north-east)
        self.pl_head = self.cam.fyaw + math.pi
        self.fade = 0.9
        self.prompt = None
        if not self.cam.fp:
            self.cam.target = [self.walk_pos[0], 0.0, self.walk_pos[1]]

    by_back = False                                           # (you go in and out through its second door: BACK_DOOR)

    def enter_building(self, key, fade=True, back=False):
        r = INTERIOR[key]
        self.by_back = back
        self.inside, self.seated, self.loc, self.start_extra = key, None, key, 0.0
        self.floor = 0
        self.ground_sit = False
        self.walk_pos = [0.0, r["d"] / 2 - 1.5]
        self.pl_pos = tuple(self.walk_pos)
        self.cam.fyaw, self.cam.fpitch, self.yaw_goal = 0.0, 0.04, None
        self.pl_head = math.pi
        if fade:
            self.fade = 0.9
        self.prompt = None
        if not self.cam.fp:
            self.cam.target = [self.walk_pos[0], 0.0, self.walk_pos[1]]

    def ask_exit(self):
        """A building with two doors: which one do you go out by?"""
        def go(back):
            self.modal, self.by_back = None, back
            self.leave_building()
        btns = [(tr(label), (lambda b=back: go(b)), True) for label, back in EXITS[self.inside]]
        btns.append((tr("btn_cancel"), self.close, True))
        self.modal = dict(title=tr("ex_title", name=lname(self.inside)), lines=[tr("ex_line")], buttons=btns, esc=True)

    def leave_building(self, push=1.8):
        key = self.inside
        if not key:
            return
        fx, fz = facing(key)
        dx, dz = door(key)
        if self.by_back and key in BACK_DOOR:
            fx, fz, (dx, dz) = -fx, -fz, BACK_DOOR[key]
        p = next(((dx + fx * off, dz + fz * off) for off in (push, 1.2, 0.6)        # (Gen IV: the lake is 2 m away)
                  if not blocked_pt(dx + fx * off, dz + fz * off, 0.4, 0.35)), (dx, dz))
        self.inside, self.floor, self.ground_sit = None, 0, False
        self.walk_pos = [p[0], p[1]]
        self.pl_pos = p
        self.fade = 0.9
        self.cam.fyaw = math.atan2(-fx, -fz) if fx else (0.0 if fz < 0 else math.pi)     # look away from the building
        self.cam.fpitch, self.yaw_goal = 0.04, None
        self.prompt = None
        if not self.cam.fp:
            self.cam.target = [p[0], 0.0, p[1]]

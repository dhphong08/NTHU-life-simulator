"""The E key: prompts near doors, racks, bus stops, benches and furniture; sitting down and standing up."""

import math

from .bus import BUS_ORDER
from .config import BENCH_DAILY_STRESS, BENCH_STRESS, BUS_EVERY, BUS_FIRST, BUS_LAST, FARE
from .dogs import PET_R
from .friends3d import TALK_R
from .helpers import door_state, fmt, hours_text, lname, shop_name
from .i18n import tr
from .interiors import CHURCH_SEATS, int_free, INTERIOR, ROOMS
from .sportsfield import SPOTS as FIELD_SPOTS
from .traffic import BENCH_PR, DOOR_R, KIOSK_R, RACK_R, STOP_R
from .world import BACK_DOOR, BENCHES, blocked_pt, door, KIOSK, SEATED, SHELTER, stop_stand, UBIKE_RACKS


def bench_exit(i):
    """Where you stand when you get up from bench i: in front of it (or beside it, where that is free)."""
    bx, bz, by = BENCHES[i]
    for da in (0.0, 0.5, -0.5, 1.0, -1.0, 2.0):
        a = by + math.pi + da
        for dd in (1.6, 2.0, 1.3):
            nx, nz = bx + math.sin(a) * dd, bz + math.cos(a) * dd
            if not blocked_pt(nx, nz, 0.75, 0.35):
                return (nx, nz)
    return (bx - math.sin(by) * 2.2, bz - math.cos(by) * 2.2)


class InteractMixin:
    def find_prompt(self):
        if self.inside:
            return self.prompt_inside()
        if self.seated is not None:
            return dict(text=tr("p_stand"), act=self.stand_up, ok=True)
        x, z = self.walk_pos
        c = self.cam
        fx, fz = -math.sin(c.fyaw), -math.cos(c.fyaw)
        cands = []
        for k, (dx, dz), back in [(k, door(k), False) for k in INTERIOR] + [(k, p, True) for k, p in BACK_DOOR.items()]:
            d = math.hypot(x - dx, z - dz)
            if d <= DOOR_R:
                cands.append((d / DOOR_R * 0.8, self.door_prompt(k, back)))
        for k, (rx, rz) in UBIKE_RACKS.items():
            d = math.hypot(x - rx, z - rz)
            if d <= RACK_R:
                cands.append((d / RACK_R, self.rack_prompt()))
        if not self.biking:
            for k in SHELTER:
                sp = stop_stand(k)
                d = math.hypot(x - sp[0], z - sp[1])
                if d <= STOP_R:
                    cands.append((d / STOP_R, self.stop_prompt(k)))
            d = math.hypot(x - KIOSK[0], z - KIOSK[1])
            if d <= KIOSK_R:
                cands.append((d / KIOSK_R, dict(text=tr("p_kiosk"), act=lambda: self.use_spot("gate", ("med",)), ok=True)))
            for sx, sz, reach, label, tags in FIELD_SPOTS:          # the Sports Field: laps, football
                d = math.hypot(x - sx, z - sz)
                if d <= reach:
                    why = self.shut_why("grass")
                    if self.typhoon or why:                  # closed: say so at once (as a shut counter indoors)
                        msg = tr("w_field_typhoon") if self.typhoon else tr("p_shut", name=shop_name("grass"), why=why)
                        cands.append((d / reach, dict(text=msg, act=lambda m=msg: self.tip(m), ok=False)))
                    else:
                        cands.append((d / reach, dict(text=tr(label), act=lambda t=tags: self.use_spot("grass", t), ok=True)))
            for i, (bx, bz, by) in enumerate(BENCHES):
                dx, dz = bx - x, bz - z
                d = math.hypot(dx, dz)
                if d <= BENCH_PR:
                    if c.fp and d > 0.6 and (dx * fx + dz * fz) / d < 0.78:      # you have to look at the bench
                        continue
                    cands.append((d / BENCH_PR * 1.1, self.bench_prompt(i)))
            near = self.friend_near()
            if near:
                cands.append((near[0] / TALK_R * 0.7, self.friend_prompt(near[1])))
            dog = self.dog_near()
            if dog and not self.petting:
                cands.append((dog[0] / PET_R * 0.9, self.dog_prompt(dog[1])))
        if not cands:
            return None
        cands.sort(key=lambda t: t[0])
        return cands[0][1]

    def dog_prompt(self, d):
        if d["left"] <= 0.05:
            return dict(text=tr("p_pet_done"), act=lambda: self.tip(tr("p_pet_done")), ok=False)
        return dict(text=tr("p_pet"), act=lambda: self.start_petting(d), ok=True)

    def door_prompt(self, k, back=False):
        if self.biking:
            return dict(text=tr("p_bike_in"), act=lambda: self.tip(tr("p_bike_in")), ok=False)
        if door_state(k, self.hour) is False:                  # (XCB: open while its 7-Eleven is - always)
            msg = tr("toast_closed", name=lname(k), t=hours_text(k))
            return dict(text=tr("p_closed", name=lname(k), t=hours_text(k)), act=lambda m=msg: self.tip(m), ok=False)
        return dict(text=tr("p_enter", name=lname(k)), act=lambda: self.enter_building(k, back=back), ok=True)

    def rack_prompt(self):
        if self.biking:
            return dict(text=tr("p_return"), act=self.return_bike, ok=True)
        if self.weather in ("hrain", "typhoon"):
            return dict(text=tr("bike_weather"), act=lambda: self.tip(tr("bike_weather")), ok=False)
        f = tr("p_free") if self.easycard else tr("p_pay", f=FARE)
        return dict(text=tr("p_rent", f=f), act=self.rent_bike, ok=True)

    def stop_prompt(self, k):
        dirs = {"busstop": ["out"], "gate": ["out", "in"], "nanda": ["in"]}[k]
        ts = [t for t in (self.bus_call(k, d, self.hour) for d in dirs) if t is not None]
        if self.typhoon or not ts:
            return dict(text=tr("p_bus_none"), act=lambda: self.open_bus_stop(k), ok=True)
        return dict(text=tr("p_bus", t=fmt(min(ts))), act=lambda: self.open_bus_stop(k), ok=True)

    def bench_occupied(self, i):
        if self.npc_count() < 10:
            return False
        return i in {bi % len(BENCHES) for bi, _ in SEATED}

    def bench_prompt(self, i):
        if self.bench_occupied(i):
            return dict(text=tr("p_occupied"), act=lambda: self.tip(tr("p_occupied")), ok=False)
        return dict(text=tr("p_sit"), act=lambda: self.sit_down(i), ok=True, sit=True)     # (sit=True: Ctrl works too)

    def pew_occupied(self, sx, sz):
        return any(n[6] and abs(n[0] - sx) < 0.4 and abs(n[1] - sz) < 0.5 for n in INTERIOR["church"]["npcs"])

    def pew_seat_near(self, x, z, reach=1.3):
        best = None
        for sx, sz in CHURCH_SEATS:
            d = math.hypot(sx - x, sz - z)
            if d <= reach and (best is None or d < best[0]) and not self.pew_occupied(sx, sz):
                best = (d, sx, sz)
        return best

    def prompt_inside(self):
        key = self.inside
        r = ROOMS[self.room]                                   # (the room of the floor you are on)
        x, z = self.walk_pos
        if isinstance(self.seated, tuple):
            return dict(text=tr("p_stand"), act=self.stand_up, ok=True)
        if key == "church":
            sp = self.pew_seat_near(x, z)
            if sp and not self.biking:
                return dict(text=tr("p_sit_pew"), act=lambda a=sp[1], b=sp[2]: self.sit_pew(a, b), ok=True, sit=True)
        near = self.friend_near(1.6)
        if near:
            return self.friend_prompt(near[1])
        if r["door"] and z > r["d"] / 2 - 2.4 and abs(x) < 1.9:
            return dict(text=tr("p_exit", name=lname(key)), act=self.ask_exit if key in BACK_DOOR else self.leave_building, ok=True)
        if r["stairs"] and math.hypot(x - r["stairs"][0], z - r["stairs"][1]) <= r["stairs"][2]:
            return dict(text=tr("p_stairs"), act=self.open_floors, ok=True)
        best = None
        for sp in r["spots"]:                                  # (x, z, reach, prompt, tags[, the shop it belongs to])
            d = math.hypot(x - sp[0], z - sp[1])
            if d <= sp[2] and (best is None or d / sp[2] < best[0]):
                best = (d / sp[2], sp[3], sp[4], sp[5] if len(sp) > 5 else key)
        if best:
            place = best[3]
            why = self.shut_why(place)                         # (a counter with its shutter down)
            if why:
                msg = tr("p_shut", name=shop_name(place), why=why)
                return dict(text=msg, act=lambda m=msg: self.tip(m), ok=False)
            return dict(text=tr(best[1], name=shop_name(place)), act=lambda t=best[2], p=place: self.use_spot(p, t), ok=True)
        return None

    def use_spot(self, loc, tags):
        """Run the actions of `loc` that belong to this spot: one -> do it, several -> ask which."""
        acts = [a for a in self.actions_ex(loc) if a[4] in tags]
        if not acts:
            return self.tip(tr("t_nothing"))
        if len(acts) == 1:
            label, fn, ok, why, _ = acts[0]
            if ok:
                fn()
            else:
                self.tip(why or tr("t_nothing"))
            return

        def run(f):
            def go():
                self.modal = None
                f()
            return go
        btns = [(label, run(fn), ok) for label, fn, ok, why, _ in acts]
        btns.append((tr("btn_cancel"), self.close, True))
        whys = []
        for _, _, ok, why, _ in acts:
            if not ok and why and why not in whys:                 # (one reason shared by several actions: say it once)
                whys.append(why)
        self.modal = dict(title=shop_name(loc), lines=[tr("t_choose")] + whys, buttons=btns, esc=True, at=loc)

    def open_bus_stop(self, k):
        self.loc = k
        dirs = {"busstop": ["out"], "gate": ["out", "in"], "nanda": ["in"]}[k]
        ts = [t for t in (self.bus_call(k, d, self.hour) for d in dirs) if t is not None]
        nxt = fmt(min(ts)) if ts and not self.typhoon else tr("bus_none")
        lines = [tr("bus_next", t=nxt, e=BUS_EVERY, a=BUS_FIRST, b=BUS_LAST)]
        if self.typhoon:
            lines.append(tr("blocked_typhoon"))
        btns = []
        for q in BUS_ORDER:
            if q == k:
                continue
            p = self.plan(q, "bus")
            ok = (not self.typhoon) and p["bus_ok"] and self.can_pay(p["fare"])
            fare = self.fare_text(p) or tr("p_free")
            btns.append((tr("bus_to", name=lname(q), w=p["wait"], h=f"{p['hours']:g}", fare=fare),
                         lambda q=q: self.do_travel(q, "bus"), ok))
        if not self.easycard:
            lines.append(tr("easy_hint"))
        btns.append((tr("btn_cancel"), self.close, True))
        self.modal = dict(title=tr("bus_title", name=lname(k)), lines=lines, buttons=btns, esc=True)

    def rent_bike(self):
        fare = self.fare_of(1)
        if not self.can_pay(fare):
            return self.tip(tr("w_money"))
        self.money -= fare
        self.biking = True
        self.tip(tr("bike_rent", f=tr("p_free") if self.easycard else tr("p_pay", f=fare)), 4.0)   # (tip() also logs)
        self.check_broke()                                     # (the fare may leave you broke: as every payment)

    def return_bike(self):
        self.biking = False
        self.tip(tr("bike_return"))

    def sit_down(self, i):
        bx, bz, by = BENCHES[i]
        self.seated = i
        self.walk_pos = [bx, bz]
        self.pl_pos = (bx, bz)
        self.yaw_goal = by + math.pi                           # face the water
        self.pl_head = by
        msg = tr("seated_say" if self.bench_today() > 0 else "seated_done", lake=self.lake_name())
        self.tip(msg, 4.0)                                     # (tip() also writes the log)

    def bench_today(self):
        """Stress the lake benches may still take away today (the allowance starts over every day)."""
        if self.bench_day != self.day:
            self.bench_day, self.bench_left = self.day, BENCH_DAILY_STRESS
        return self.bench_left

    def update_bench(self, dt):
        """Sitting on a Cheng Kung Lake bench calms you down - a little, and BENCH_DAILY_STRESS points a day at most."""
        if not isinstance(self.seated, int) or self.modal or self.anim or self.act or self.over or self.fall_t > 0:
            return
        left = self.bench_today()
        if left <= 0 or self.stress <= 0:
            return
        amt = min(BENCH_STRESS * dt, left, self.stress)
        self.bench_left = left - amt
        self.add_stress(-amt)
        if self.bench_left <= 1e-6:
            self.bench_left = 0.0
            self.tip(tr("bench_enough"), 4.5)

    def sit_pew(self, sx, sz):
        self.seated = ("pew", sx, sz)
        self.walk_pos = [sx, sz + 0.06]
        self.pl_pos = (sx, sz + 0.06)
        self.yaw_goal = 0.0                                    # look at the altar
        self.pl_head = math.pi

    def stand_up(self):
        i = self.seated
        self.seated = None
        if i is None:
            return
        if isinstance(i, tuple):                               # leave the pew by the aisle
            _k, sx, sz = i
            self.walk_pos = [0.0, sz]
            for ax in (math.copysign(0.45, sx), 0.0, -math.copysign(0.45, sx)):
                if int_free("church", ax, sz, 0.3):
                    self.walk_pos = [ax, sz]
                    break
            self.pl_pos = tuple(self.walk_pos)
            return
        self.walk_pos = list(bench_exit(i))
        self.pl_pos = tuple(self.walk_pos)

    def interact(self):
        """E key: do whatever the prompt on the screen says."""
        if self.modal or self.anim or self.act or self.over or self.fall_t > 0:
            return
        if self.petting:                                         # E again: stop petting
            self.stop_petting()
            return
        p = self.prompt
        if p:
            p["act"]()
    # (walking and its collisions - walls, furniture, the borders between the areas - are nthu3d/controls.py's step)

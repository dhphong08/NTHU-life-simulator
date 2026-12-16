"""Buses and Ubike riders on the road, collisions and the death screen."""

import math

from .bus import BUS_STOPS_S, BUS_TRIP_END, BUS_V, path_at_cum
from .config import BUS_EVERY, BUS_FIRST, BUS_MPS, BUS_SHOW_EVERY, CLOCK_RATE, HIT_NPC_COST, HIT_NPC_STRESS
from .helpers import fmt
from .i18n import tr
from .paths import path_at
from .ride import BIKE_R, clampf, GEAR, wrap_pi
from .traffic import (
    A_ACC, A_BRAKE, axle_pose, BIKE_BUS, BIKE_CAPS, BIKE_HIT, BIKE_HL,
    BIKE_RUN, BIKE_STOP_LINES, bus_pose, BUS_CAPS, BUS_HIT, BUS_HL, BUS_N,
    BUS_RUN, BUS_RUN_CUM, BUS_RUN_LEN, BUS_RUN_STOPS, BUS_STOP_LINES, BUS_ZONES, cap_speed,
    drive_plan, EKIND, FALL_T, in_any_zone, in_stretch, NEAR, next_crossing, obb_hit,
    on_road, path_person_gap, sig_state, SIGNALS, STILL_V, _nom_to_run,
)

BUS_GAP = 2 * BUS_HL + 1.6                     # from the middle of a bus to the middle of the next one, queueing
PATIENCE = 60.0                                # somebody who has waited this long (real seconds) for another vehicle to clear
#                                                the way goes on regardless: nothing may ever stand still for good


class VehicleMixin:
    def bike_count(self):
        if self.weather == "typhoon":
            return 0
        h = self.shown_t % 24 if self.shown_t is not None else 12
        if h < 6.5 or h >= 23:
            return 0
        if h >= 20 or self.weather == "hrain":
            return min(3, len(self.riders))
        return len(self.riders)

    def bus_init(self, tau):
        """State of a bus tau game-minutes after it left the General stop, as if it had met no red light (None = finished)."""
        if tau <= 0:
            return dict(s=0.0, v=0.0, idx=0, dwell=0.0, started=False)
        s_prev, t_acc = 0.0, 0.0
        for idx, (s_stop, dwell) in enumerate(BUS_STOPS_S):
            t_move = (s_stop - s_prev) / BUS_V
            if tau < t_acc + t_move:
                return dict(s=_nom_to_run(s_prev + (tau - t_acc) * BUS_V), v=BUS_MPS, idx=idx, dwell=0.0, started=True)
            t_acc += t_move
            if tau < t_acc + dwell:
                return dict(s=BUS_RUN_STOPS[idx][0], v=0.0, idx=idx + 1, dwell=max(1.0, (t_acc + dwell - tau) / (CLOCK_RATE or 1.0)), started=True)
            t_acc += dwell
            s_prev = s_stop
        return None

    def update_buses(self, dt, jump):
        """Buses leave the General stop on the timetable (every BUS_SHOW_EVERY-th departure of it), then drive in real
        time and obey the traffic lights."""
        hr = self.hour
        if jump or self._bus_day != self.day:
            self.bus_state.clear()
            self.bus_done.clear()
            self._bus_day = self.day
        if self.weather == "typhoon":
            self.bus_state.clear()
            return
        kmin = max(0, int(math.floor(((hr - BUS_FIRST) * 60.0 - BUS_TRIP_END - 40.0) / BUS_EVERY)))
        kmax = min(BUS_N, int(math.floor(((hr - BUS_FIRST) * 60.0 + 3.0) / BUS_EVERY)))
        for k in range(kmin, kmax + 1):
            if k % BUS_SHOW_EVERY or k in self.bus_state or k in self.bus_done:
                continue                                                 # (not every departure drives on the map)
            tau = (hr - BUS_FIRST) * 60.0 - k * BUS_EVERY
            if tau < -3.0:
                continue
            if jump:                                                     # (the clock jumped: where it would be by now)
                st = self.bus_init(tau)
                if st is None or not self.bus_room(st["s"]):
                    self.bus_done.add(k)                                 # (gone by - or another bus is in its way)
                    continue
            else:                                                        # it comes to the first stop, once that is free
                if not self.bus_room(0.0):
                    continue
                st = dict(s=0.0, v=0.0, idx=0, dwell=0.0, started=False)
            st["hold"], st["wait"], st["for"] = set(), 0.0, None
            self.bus_state[k] = st
            self.bus_holds(st)
        lead, lead_v = None, 0.0                                         # the bus in front (buses queue instead of overlapping)
        people = self.people_points()
        for k in sorted(self.bus_state, key=lambda kk: -self.bus_state[kk]["s"]):
            b = self.bus_state[k]
            if not b["started"]:
                if (hr - BUS_FIRST) * 60.0 - k * BUS_EVERY >= 0:
                    b["started"] = True
                else:
                    lead, lead_v = b["s"], 0.0
                    continue
            self.bus_holds(b)
            if b["dwell"] > 0:                                           # waiting at a stop
                b["dwell"] -= dt
                b["v"] = 0.0
                if b["dwell"] <= 0 and b["idx"] >= len(BUS_RUN_STOPS):
                    del self.bus_state[k]
                    self.bus_done.add(k)
                    continue
                if b["s"] < BUS_RUN_LEN - 1.0:
                    lead, lead_v = b["s"], 0.0
                continue
            s_stop, dwell = BUS_RUN_STOPS[b["idx"]]
            vmax = min(BUS_MPS, math.sqrt(2 * A_BRAKE * 0.8 * max(0.0, s_stop - b["s"])) + 0.5)
            vmax = cap_speed(BUS_CAPS, b["s"], vmax, False)
            nc = next_crossing(BUS_STOP_LINES, b["s"] + BUS_HL, BUS_RUN_LEN, False, 45.0, 2.4 + 2 * BUS_HL + 1.2, self.clock_t,
                               self.crossing_occupied)
            limit = None
            if nc:
                tgt, limit = drive_plan(b["v"], nc[0], vmax, nc[1])
            else:
                tgt = vmax
            pg = (path_person_gap(people, lambda u: path_at_cum(BUS_RUN, BUS_RUN_CUM, min(max(u, 0.0), BUS_RUN_LEN - 1e-6))[0],
                                  b["s"], BUS_HL, BUS_HIT[0], b["v"] ** 2 / (2 * A_BRAKE) + 4.5) if people else None)
            if pg is not None:
                tgt = min(tgt, math.sqrt(2 * A_BRAKE * 0.8 * max(0.0, pg - 1.0)))
                limit = max(0.0, pg - 0.8) if limit is None else min(limit, max(0.0, pg - 0.8))
            if lead is not None:
                gap = max(0.0, lead - BUS_GAP - b["s"])
                tgt = min(tgt, math.sqrt(lead_v * lead_v + 2 * A_BRAKE * 0.8 * gap))
                limit = gap if limit is None else min(limit, gap)
            hold = self.bus_gives_way(b, s_stop, lead)                   # an oncoming bus in the bend, a Ubike in the way
            if hold is None:
                b["wait"] = 0.0
            else:
                tgt = min(tgt, math.sqrt(2 * A_BRAKE * 0.8 * hold))
                limit = hold if limit is None else min(limit, hold)
                if b["v"] < 0.1:
                    b["wait"] += dt
            b["v"] = min(tgt, b["v"] + A_ACC * dt) if b["v"] < tgt else max(tgt, b["v"] - A_BRAKE * 1.3 * dt)
            ds = b["v"] * dt
            if limit is not None:
                ds = min(ds, limit)
                if ds <= 0.0:
                    b["v"] = 0.0
            if b["s"] + ds >= s_stop - 0.02:
                b["s"], b["v"] = s_stop, 0.0
                b["dwell"] = max(2.5, min(4.5, dwell / (CLOCK_RATE or 1.0)))
                b["idx"] += 1
            else:
                b["s"] += ds
            if b["s"] < BUS_RUN_LEN - 1.0:
                lead, lead_v = b["s"], b["v"]

    def bus_room(self, s):
        """Is there room for a bus to appear at arc position s: no other bus and no Ubike there?"""
        if any(abs(o["s"] - s) < BUS_GAP for o in self.bus_state.values()):
            return False
        sides = [(z, i) for z, zone in enumerate(BUS_ZONES) for i, (lo, hi) in enumerate(zone) if lo <= s <= hi]
        if any((z, 1 - i) in o["hold"] for z, i in sides for o in self.bus_state.values()):
            return False
        return not any(self.bike_in(loop, p0, p1) for loop, p0, p1, _c0 in self.bike_stretches(s, 0.0))

    @staticmethod
    def bus_holds(b):
        """The bends (BUS_ZONES) bus b is in, or has been let into: only buses of its direction enter them meanwhile."""
        for z, zone in enumerate(BUS_ZONES):
            for i, (lo, hi) in enumerate(zone):
                if lo <= b["s"] <= hi:
                    b["hold"].add((z, i))
                elif b["s"] > hi:
                    b["hold"].discard((z, i))

    @staticmethod
    def bike_stretches(s, reach):
        """[(loop, from, to, c0)]: the stretches of the Ubike loops that a bus at arc position s is over now (c0 None) or will
        be within `reach` metres, from its position c0 on."""
        out = []
        for loop, stretches in enumerate(BIKE_BUS):
            for p0, p1, ranges in stretches:
                for c0, c1 in ranges:
                    if c0 <= s <= c1:
                        out.append((loop, p0, p1, None))
                    elif s < c0 <= s + reach:
                        out.append((loop, p0, p1, c0))
        return out

    def bike_in(self, loop, p0, p1):
        """Is a Ubike rider on this stretch of the loop?"""
        ln = BIKE_RUN[loop][1]
        return any(r["loop"] == loop and "s" in r and in_stretch(r["s"], p0 + 0.6, p1, ln)
                   for r in self.riders[:self.bike_count()])

    def bus_gives_way(self, b, s_stop, lead):
        """How far bus b may still go before it has to wait - for an oncoming bus in the next bend, or a Ubike in the way
        - or None when nothing is in its way."""
        s, best, b["for"] = b["s"], None, None
        stop_d = b["v"] ** 2 / (2 * A_BRAKE * 0.8) + 3.0                 # (decided when it could just stop in time)
        for z, zone in enumerate(BUS_ZONES):
            for i, (lo, hi) in enumerate(zone):
                if not s < lo <= s + stop_d or s_stop < lo or (z, i) in b["hold"]:
                    continue
                room = lead is None or lead >= hi + BUS_GAP              # (it must be able to leave the bend again)
                busy = any(o is not b and ((z, 1 - i) in o["hold"]       # (who has waited longer goes first)
                                           or (o["for"] == (z, 1 - i) and o["wait"] > b["wait"] + 5.0)) for o in self.bus_state.values())
                if b["wait"] < PATIENCE and (busy or not room):
                    b["for"] = (z, i) if room else None
                    d = max(0.0, lo - s - 0.3)
                    best = d if best is None else min(best, d)
                else:
                    b["hold"].add((z, i))
        for loop, p0, p1, c0 in self.bike_stretches(s, stop_d):
            if c0 is not None and b["wait"] < PATIENCE and self.bike_in(loop, p0, p1):
                d = max(0.0, c0 - s - 0.3)
                best = d if best is None else min(best, d)
        return best

    def bike_gives_way(self, r, ln):
        """How far rider r may still go before a stretch a bus is over (or about to be), or None."""
        stop_d, best = r["v"] ** 2 / (2 * A_BRAKE * 0.8) + 2.0, None
        for p0, p1, ranges in BIKE_BUS[r["loop"]]:
            d = (p0 - r["s"]) % ln
            if d > stop_d or r.get("wait", 0.0) >= PATIENCE:
                continue
            for o in self.bus_state.values():
                early = 10.0 if o["v"] > 0.3 else 1.5                    # (a bus on its way: before it is there)
                if any(c0 - early <= o["s"] <= c1 for c0, c1 in ranges):
                    best = d if best is None else min(best, d)
                    break
        return best

    def player_protected(self):
        """Are you on a zebra crossing while the pedestrian light says walk? Then the drivers give way to you."""
        if self.inside or self.death or self.anim:
            return False
        x, z = self.walk_pos
        for i, sg in enumerate(SIGNALS):
            x0, z0, x1, z1 = sg["zone"]
            if x0 - 0.3 <= x <= x1 + 0.3 and z0 - 0.3 <= z <= z1 + 0.3:
                return sig_state(i, self.clock_t)[1] in ("W", "F")
        return False

    def people_points(self):
        """Positions drivers brake for: the walkers (NPCs) and you while you are crossing legally."""
        pts = [n["pos"] for n in self.npcs[:self.npc_count()]
               if n["hide"] <= 0 and n["fall"] <= 0 and n["s"] > 0.3 and EKIND.get((n["u"], n["v"])) == "cross"]
        if self.player_protected():
            pts.append((self.walk_pos[0], self.walk_pos[1]))
        return pts

    def crossing_occupied(self, si):
        """Is somebody (an NPC or you) standing on crossing si?"""
        x0, z0, x1, z1 = SIGNALS[si]["zone"]
        x0, z0, x1, z1 = x0 - 0.5, z0 - 0.5, x1 + 0.5, z1 + 0.5
        if not self.inside and x0 <= self.walk_pos[0] <= x1 and z0 <= self.walk_pos[1] <= z1:
            return True
        for n in self.npcs[:self.npc_count()]:
            if (n["hide"] <= 0 and n["s"] > 0.3 and EKIND.get((n["u"], n["v"])) == "cross"
                    and x0 <= n["pos"][0] <= x1 and z0 <= n["pos"][1] <= z1):
                return True
        return False

    def crossing_busy(self, si):
        """Is a vehicle (still) standing or driving on crossing si?"""
        sg = SIGNALS[si]
        (cx, cz), (ax, az) = sg["c"], sg["a"]
        for v in self.vehicles:
            if abs(v["x"] - cx) > NEAR + 3.2 or abs(v["z"] - cz) > NEAR + 3.2:      # (+ the crossing's half length)
                continue
            for o in (-3.2, -1.6, 0.0, 1.6, 3.2):
                if obb_hit(v, cx + ax * o, cz + az * o, 0.5):
                    return True
        return False

    def update_vehicles(self, dt):
        gt = self.day * 24 + self.hour
        jump = self._veh_t is None or abs(gt - self._veh_t) > 0.04      # the clock jumped (sleep, an activity...)
        self._veh_t = gt
        if jump:
            self.hit_grace = 2.5                                         # buses re-appear: nobody gets run over by magic
        dt = min(dt, 0.1)
        veh = []
        self.update_buses(dt, jump)
        for k, b in self.bus_state.items():
            x, z, head = bus_pose(b["s"])
            veh.append(dict(kind="bus", x=x, z=z, head=head, hw=BUS_HIT[0], hl=BUS_HIT[1], reach=26.0, speed=b["v"], key=k))
        act = self.riders[:self.bike_count()]
        people = self.people_points()
        for r in act:
            pts, ln = BIKE_RUN[r["loop"]]
            if "s" not in r:
                r["s"], r["v"] = r["off"] % ln, r["speed"]
                for _try in range(60):                                   # do not start in the middle of a crossing
                    (sx_, sz_), _h = path_at(pts, r["s"])
                    if not in_any_zone(sx_, sz_, 1.5):
                        break
                    r["s"] = (r["s"] + 1.7) % ln
            vcap = cap_speed(BIKE_CAPS[r["loop"]], r["s"], r["speed"], True)
            nc = next_crossing(BIKE_STOP_LINES[r["loop"]], r["s"] + BIKE_HL, ln, True, 30.0, 2.4 + 2 * BIKE_HL + 1.0, self.clock_t,
                               self.crossing_occupied)
            limit = None
            if nc:
                tgt, limit = drive_plan(r["v"], nc[0], vcap, nc[1])
            else:
                tgt = vcap
            if people:
                pg = path_person_gap(people, lambda u, pts=pts, ln=ln: path_at(pts, u % ln)[0], r["s"], BIKE_HL, BIKE_HIT[0],
                                     r["v"] ** 2 / (2 * A_BRAKE) + 3.5)
                if pg is not None:
                    tgt = min(tgt, math.sqrt(2 * A_BRAKE * 0.8 * max(0.0, pg - 0.8)))
                    limit = max(0.0, pg - 0.6) if limit is None else min(limit, max(0.0, pg - 0.6))
            ahead = [((o["s"] - r["s"]) % ln, o) for o in act if o is not r and o["loop"] == r["loop"] and "s" in o]
            if ahead:
                gap, o = min(ahead, key=lambda t_: t_[0])
                if gap < 14.0:                                           # keep a distance to the rider in front
                    free = max(0.0, gap - 2 * BIKE_HL - 0.6)
                    tgt = min(tgt, math.sqrt(o["v"] ** 2 + 2 * A_BRAKE * 0.8 * free))
                    limit = free if limit is None else min(limit, free)
            hold = self.bike_gives_way(r, ln)                            # a bus turning over its lane, or standing on it
            if hold is None:
                r["wait"] = max(0.0, r.get("wait", 0.0) - dt) if r["v"] < 1.0 else 0.0
            else:
                tgt = min(tgt, math.sqrt(2 * A_BRAKE * 0.8 * hold))
                limit = hold if limit is None else min(limit, hold)
                r["wait"] = r.get("wait", 0.0) + (dt if r["v"] < 0.1 else 0.0)
            r["v"] = min(tgt, r["v"] + A_ACC * dt) if r["v"] < tgt else max(tgt, r["v"] - A_BRAKE * 1.3 * dt)
            ds = r["v"] * dt
            if limit is not None:
                ds = min(ds, limit)
                if ds <= 0.0:
                    r["v"] = 0.0
            r["s"] = (r["s"] + ds) % ln
            x, z, head = axle_pose(lambda u, pts=pts, ln=ln: path_at(pts, u % ln)[0], r["s"], 1.0, path_at(pts, r["s"])[1])
            r["ang"] = r.get("ang", 0.0) + ds / BIKE_R                   # wheel and crank turn with the distance
            r["cr"] = r.get("cr", r["off"] % 6.28) + ds / BIKE_R / GEAR
            gs = clampf(wrap_pi(head - r.get("h0", head)) / max(dt, 1e-3) * 0.25, -0.5, 0.5)
            r["h0"] = head
            r["steer"] = r.get("steer", 0.0) + (gs - r.get("steer", 0.0)) * min(1.0, dt * 8.0)
            veh.append(dict(kind="bike", x=x, z=z, head=head, hw=BIKE_HIT[0], hl=BIKE_HIT[1], reach=16.0, rider=r, speed=r["v"]))
        self.vehicles = veh
        self.pbike = None
        if self.biking and not self.inside and not self.anim:
            self.pbike = dict(kind="pbike", x=self.walk_pos[0], z=self.walk_pos[1], head=self.pl_head,
                              hw=BIKE_HIT[0], hl=BIKE_HIT[1], reach=14.0)

    def update_hits(self, dt):
        """Buses and bikes knock people over (nobody brakes)."""
        if self.hit_grace > 0:
            self.hit_grace -= dt
            return
        if self.shown_t is None or abs(self.day * 24 + self.hour - self.shown_t) > 0.06:
            return                                              # the clock just jumped: do not run anybody over
        cnt = self.npc_count()
        movers = list(self.vehicles)
        if self.pbike and self.speed_now > 2.0:
            movers.append(self.pbike)
        for n in self.npcs[:cnt]:
            if n["fall"] > 0 or n["rec"] > 0.5 or n["hide"] > 0:
                continue
            px, pz = n["pos"]
            on_cross = EKIND.get((n["u"], n["v"])) == "cross" and on_road(px, pz)
            for v in movers:
                if v["kind"] != "pbike" and not on_cross:               # vehicles only ever meet people who are on the road
                    continue
                if v.get("speed", 9.0) < STILL_V:                       # a standing vehicle does not hit anybody
                    continue
                if abs(v["x"] - px) < NEAR and abs(v["z"] - pz) < NEAR and obb_hit(v, px, pz, 0.26):
                    self.npc_fall(n, v)
                    break
        if (self.inside or self.anim or self.act or self.fall_t > 0 or self.hit_cd > 0 or self.seated is not None
                or self.over or self.modal):
            return
        px, pz = self.walk_pos
        if not on_road(px, pz):                                         # the sidewalks are always safe
            return
        for v in self.vehicles:
            if v.get("speed", 9.0) < STILL_V:                           # (a standing one is solid: controls.py)
                continue
            if abs(v["x"] - px) < NEAR and abs(v["z"] - pz) < NEAR and obb_hit(v, px, pz, 0.3):
                self.hit_player(v)
                break

    def npc_fall(self, n, v):
        n["fall"] = FALL_T
        k = 2.6 if v["kind"] == "bus" else 1.5
        n["kt"] = [math.sin(v["head"]) * k, math.cos(v["head"]) * k]
        n["ko"] = [0.0, 0.0]
        if math.hypot(n["pos"][0] - self.walk_pos[0], n["pos"][1] - self.walk_pos[1]) < 45 and not self.inside:
            if v["kind"] == "pbike":                          # (you pay for what you did)
                msg = tr("hit_npc", s=HIT_NPC_STRESS, c=f"{HIT_NPC_COST:,}")
                self.tip(msg)
                self.say(msg)
                self.add_stress(HIT_NPC_STRESS, calm=False)
                self.money -= HIT_NPC_COST
                self.check_broke()
            elif v["kind"] == "bus":
                self.tip(tr("hit_npc_bus"))

    def hit_player(self, v):
        """Run over on the road.  A bus: you die - GAME OVER, the game starts again from day 1.  A Ubike: you are
        knocked down, and once you have fallen an ambulance takes you to the hospital (HospitalMixin.start_accident)."""
        bus = v["kind"] == "bus"
        self.fall_t, self.hit_cd, self.fall_dir = FALL_T, FALL_T + 2.5, v["head"]
        self.fall_kick = 2.0 if bus else 1.2
        self.shake = 0.6
        self.seated = None
        self.biking = False                                     # (your own Ubike is gone either way)
        if bus:
            self.death = dict(by="bus", t=0.0)
            self.fall_t = 99.0
            self.say(tr("dead_bus", d=self.day, t=fmt(self.hour)))
            return
        self.tip(tr("hit_bike_hosp"), 4.5)                     # (tip() also writes the log)
        self.accident_pending = True                            # (the hospital, as soon as you lie still: idle_events)

    def update_death(self, dt):
        d = self.death
        d["t"] += dt
        self.fall_t = 99.0
        if d["t"] >= 2.4 and not self.over:
            self.over = True
            self.modal = dict(title=tr("dead_title"),
                              lines=[tr("dead_bus", d=self.day, t=fmt(self.hour)), tr("dead_tip"), tr("dead_restart")],
                              buttons=self.end_buttons())

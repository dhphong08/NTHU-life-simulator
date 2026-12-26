"""The people walking on the sidewalks."""

import math

from .config import NPC_RIDERS, NPC_WALKERS
from .traffic import BIKE_LOOPS, DOOR_NODES, EKIND, FALL_T, NEAR, obb_hit, on_road, PASS_GAP, SIG_EDGE, sig_walk_ok
from .util import hexrgb
from .world import blocked_pt, HAIRS, LAMPS, NPC_PANTS, NPC_SHIRTS, PADJ, PEDGES, PN, SIG_POLES, SIG_POLES_SKIP


WALK_PHASE = 2.0 * math.pi / 1.75              # radians of the walk per metre (two steps in 1.75 m: people.STRIDE)
WALK_LAT = (0.27, 0.55)                        # people walk on the right: this far from the middle of a walk
POLE_GAP, POLE_BEND = 0.42, 2.0                # a walker keeps this far from the middle of a pole, bending from this far off
ROOM, SEE = 0.62, 2.8                          # ... and this far from you and from a dog, stepping aside from this far off,
SIDE_V, BACK_V, PUSH_V = 2.6, 0.9, 4.0         #  this fast (m/s; back again; at most), but
SIDE_MAX = 0.8                                 #  no further from the middle of the walk than this (its curb is at 1 m)
ELBOW = 0.5                                    # two walkers keep this far apart


POLES = list(LAMPS) + [p[:2] for k, p in SIG_POLES.items() if k not in SIG_POLES_SKIP]      # street lamps, traffic lights


def _pole_spots():
    """The poles beside every walk, in both directions: {(u, v): [(metres along it, metres to the side)]}.  (One nearer
    than POLE_GAP to the middle line stands behind the end of a door's path: nobody comes by.)"""
    out = {}
    for a, b, _kind in PEDGES:
        for u, v in ((a, b), (b, a)):
            (x0, z0), (x1, z1) = PN[u][:2], PN[v][:2]
            ln = math.hypot(x1 - x0, z1 - z0)
            if ln < 0.01:
                continue
            dx, dz = (x1 - x0) / ln, (z1 - z0) / ln
            spots = []
            for x, z in POLES:
                s, lat = (x - x0) * dx + (z - z0) * dz, (z - z0) * dx - (x - x0) * dz
                if -POLE_BEND < s < ln + POLE_BEND and POLE_GAP < abs(lat) < WALK_LAT[1] + POLE_GAP:
                    spots.append((s, lat))
            if spots:
                out[(u, v)] = spots
    return out


POLES_BY = _pole_spots()


def bend(spots, s, lat):
    """Where a walker who would walk `lat` beside the middle walks s metres along a walk with poles at `spots`."""
    for sp, lp in spots:
        a = abs(s - sp)
        if a < POLE_BEND:
            gap = POLE_GAP * (1.0 if a < 0.25 else 0.5 + 0.5 * math.cos(math.pi * (a - 0.25) / (POLE_BEND - 0.25)))
            lat = min(lat, lp - gap) if lp > 0.0 else max(lat, lp + gap)
    return lat


def _towards(v, gx, gz, k):
    """(x, z) v, moved at most k towards (gx, gz)."""
    dx, dz = gx - v[0], gz - v[1]
    d = math.hypot(dx, dz)
    return (gx, gz) if d <= k else (v[0] + dx * k / d, v[1] + dz * k / d)


class NpcMixin:
    def make_npcs(self):
        rng = self.rng
        self.npcs = []
        walk_edges = [i for i, e in enumerate(PEDGES) if e[2] in ("walk", "foot")]
        for _ in range(NPC_WALKERS):
            u, v, _k = PEDGES[rng.choice(walk_edges)]
            if rng.random() < 0.5:
                u, v = v, u
            ln = math.hypot(PN[v][0] - PN[u][0], PN[v][1] - PN[u][1])
            self.npcs.append(dict(u=u, v=v, s=rng.random() * ln, speed=rng.uniform(2.2, 3.5), lat=rng.uniform(*WALK_LAT),
                                  hide=0.0, fall=0.0, rec=0.0, ko=[0.0, 0.0], kt=[0.0, 0.0], av=[0.0, 0.0], stuck=0.0,
                                  dg=(0.0, 0.0), sp=(0.0, 0.0), out=(0.0, 0.0), side=0, still=False,
                                  shirt=hexrgb(rng.choice(NPC_SHIRTS)), pants=hexrgb(rng.choice(NPC_PANTS)),
                                  hair=hexrgb(rng.choice(HAIRS)), phase=rng.random() * 6, pos=PN[u],
                                  head=math.atan2(PN[v][0] - PN[u][0], PN[v][1] - PN[u][1])))
        self.riders = [dict(loop=i % len(BIKE_LOOPS), off=rng.random() * 400.0, speed=rng.uniform(4.6, 6.4),
                            shirt=hexrgb(rng.choice(NPC_SHIRTS)), hair=hexrgb(rng.choice(HAIRS))) for i in range(NPC_RIDERS)]

    def update_npcs(self, dt):
        rng = self.rng
        for n in self.npcs:
            if n["fall"] > 0:                                      # lying on the ground after being hit
                n["fall"] -= dt
                k = min(1.0, (FALL_T - n["fall"]) / 0.4)
                n["ko"] = [n["kt"][0] * k, n["kt"][1] * k]
                if n["fall"] <= 0:
                    n["rec"] = 1.0
            elif n["hide"] > 0:                                     # inside a building
                n["hide"] -= dt
            else:
                if n["rec"] > 0:                                    # gets up and walks back to the path
                    n["rec"] = max(0.0, n["rec"] - dt)
                    n["ko"] = [n["kt"][0] * n["rec"], n["kt"][1] * n["rec"]]
                pu, pv = PN[n["u"]], PN[n["v"]]
                ln = max(0.01, math.hypot(pv[0] - pu[0], pv[1] - pu[1]))
                kind = EKIND.get((n["u"], n["v"]), "walk")
                wait = False
                if kind == "cross" and n["s"] <= 0.45:              # still on the pavement: wait for the green man
                    si = SIG_EDGE.get((n["u"], n["v"]))
                    wait = si is not None and (not sig_walk_ok(si, self.clock_t, 1.0) or self.crossing_busy(si))
                if not wait and kind == "cross" and n["s"] <= 0.6 and self.vehicles:     # never step in front of a vehicle
                    qx, qz = n["pos"][0] + (pv[0] - pu[0]) / ln * 0.7, n["pos"][1] + (pv[1] - pu[1]) / ln * 0.7
                    for v in self.vehicles:
                        if abs(v["x"] - qx) < NEAR and abs(v["z"] - qz) < NEAR and obb_hit(v, qx, qz, 0.45):
                            wait = True
                            break
                if wait and n["s"] > 0.3:                           # (back onto the pavement: past 0.3 m the drivers wait for
                    n["s"] = max(0.3, n["s"] - 1.2 * dt)            #  you - and you for them, for ever)
                if not wait and n["stuck"] < 8.0 and self.into_vehicle(n, (pv[0] - pu[0]) / ln, (pv[1] - pu[1]) / ln):
                    wait = True                                     # (nor into the side of one - but nobody waits for ever)
                    n["stuck"] += dt
                elif n["stuck"] > 0.0:
                    n["stuck"] = max(0.0, n["stuck"] - 2.0 * dt)
                n["still"] = wait
                if not wait:
                    step = n["speed"] * (1.15 if kind == "cross" else 1.0) * dt
                    n["s"] += step
                    n["phase"] += step * WALK_PHASE
                if n["s"] >= ln:
                    w, old = n["v"], n["u"]
                    left = n["s"] - ln
                    if w in DOOR_NODES and rng.random() < 0.45:   # goes into the building for a while
                        n["u"], n["v"], n["s"] = w, old, 0.0
                        n["hide"] = rng.uniform(4.0, 12.0)
                    else:
                        opts = [a for a, _k in PADJ[w] if a != old] or [old]
                        n["u"], n["v"], n["s"] = w, rng.choice(opts), min(left, 0.3)
            pu, pv = PN[n["u"]], PN[n["v"]]
            dx, dz = pv[0] - pu[0], pv[1] - pu[1]
            ln = max(0.01, math.hypot(dx, dz))
            t = min(1.0, n["s"] / ln)
            fade_ = max(0.0, min(1.0, n["s"] / 1.2, (ln - n["s"]) / 1.2))
            lat = n["lat"] * fade_ if EKIND.get((n["u"], n["v"])) != "foot" else 0.0
            spots = POLES_BY.get((n["u"], n["v"]))
            if spots and lat:
                lat = bend(spots, n["s"], lat)
            x, z = pu[0] + dx * t - dz / ln * lat + n["ko"][0], pu[1] + dz * t + dx / ln * lat + n["ko"][1]
            self.step_aside(n, x, z, dt)
            n["base"], n["way"], n["off"] = (x + n["av"][0], z + n["av"][1]), (dx / ln, dz / ln), lat
        self.make_room(dt)
        iv = self.inviter
        if iv:
            if not self.modal and not iv["leaving"]:
                iv["leaving"] = True                       # the NPC walks away once the question is answered
            if iv["leaving"]:
                if "away" not in iv:
                    iv["away"] = math.atan2(iv["pos"][0] - self.walk_pos[0], iv["pos"][1] - self.walk_pos[1])
                iv["head"] = iv["away"]
                iv["phase"] += dt * 2.4 * WALK_PHASE
                iv["t"] += dt
                nx, nz = iv["pos"][0] + math.sin(iv["away"]) * 2.4 * dt, iv["pos"][1] + math.cos(iv["away"]) * 2.4 * dt
                if not blocked_pt(nx, nz, 0.3, 0.5):
                    iv["pos"] = (nx, nz)
                if iv["t"] > 6:
                    self.inviter = None

    def make_room(self, dt):
        """Where everybody really walks (n["pos"], n["head"]): round you - but nobody sees you coming on a Ubike - and round
        the dogs, and not through each other (at a red light they stand side by side).  n["out"] is their step aside."""
        cnt = self.npc_count()
        act = []
        for i, n in enumerate(self.npcs):
            if i < cnt and n["hide"] <= 0:
                act.append(n)
            else:
                n["dg"], n["sp"], n["out"], n["side"] = (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), 0
                n["pos"], n["head"] = n["base"], math.atan2(*n["way"])
        others = [(d["x"], d["z"]) for d in self.dogs]
        if self.inviter:
            others.append(self.inviter["pos"])
        if not (self.inside or self.biking or self.bus_vis):
            others.append(self.pl_pos)
        at = [(n["base"][0] + n["out"][0], n["base"][1] + n["out"][1]) for n in act]
        near = [[] for _ in act]                                    # (who is close to whom)
        for i, (x, z) in enumerate(at):
            for j in range(i + 1, len(at)):
                if -1.0 < at[j][0] - x < 1.0 and -1.0 < at[j][1] - z < 1.0:
                    near[i].append((at[j], act[j]))
                    near[j].append((at[i], act[i]))
        for i, n in enumerate(act):
            (x, z), (ux, uz), old = n["base"], n["way"], n["pos"]
            if n["fall"] <= 0:
                seen = [o for o in others if -SEE < o[0] - x < SEE and -SEE < o[1] - z < SEE]
                if seen or near[i] or n["out"] != (0.0, 0.0):
                    self._aside(n, seen, near[i] + [(o, None) for o in seen], at[i], dt)
            n["pos"] = (x + n["out"][0], z + n["out"][1])
            if n["fall"] <= 0:                                      # (they face the way they go; standing, the way they
                vx, vz = (n["pos"][0] - old[0]) / max(dt, 1e-6), (n["pos"][1] - old[1]) / max(dt, 1e-6)    # want to go)
                on, off = vx * ux + vz * uz, 0.6 * (vz * ux - vx * uz)
                if not 0.8 < on < 8.0:
                    on, off = 1.0, 0.0
                head = math.atan2(ux * on - uz * off, uz * on + ux * off)
                n["head"] += ((head - n["head"] + math.pi) % (2.0 * math.pi) - math.pi) * min(1.0, dt * 9.0)

    def _aside(self, n, seen, bodies, at, dt):
        """The step aside of walker n in the next moment: for whoever it sees in its way, and off the bodies it touches."""
        (x, z), (ux, uz) = n["base"], n["way"]
        gx, gz = self._round(n, seen)
        n["dg"] = _towards(n["dg"], gx, gz, (SIDE_V if gx or gz else BACK_V) * dt)
        sx, sz = self._apart(n, bodies, at, dt)
        cross = EKIND.get((n["u"], n["v"])) == "cross"
        along = sx * ux + sz * uz - 0.1
        if cross and n["s"] <= 0.6 and along > 0.0:                 # (waiting at the curb: never pushed out on the road, but
            k = math.copysign(along, sz * ux - sx * uz)            #  to the side)
            sx, sz = sx - ux * along - uz * k, sz - uz * along + ux * k
        n["sp"] = (sx, sz)
        gx, gz = n["dg"][0] + sx, n["dg"][1] + sz
        if gx or gz:
            if not cross and on_road(x + gx, z + gz) and not on_road(x, z) or \
                    blocked_pt(x + gx, z + gz, 0.2, 0.0) and not blocked_pt(x, z, 0.2, 0.0):
                gx, gz = gx * 0.3, gz * 0.3                        # (no room there: a wall, the road)
            for px, pz in POLES:
                qx, qz = x + gx - px, z + gz - pz
                if -0.36 < qx < 0.36 and -0.36 < qz < 0.36:
                    d = math.hypot(qx, qz)
                    if 1e-6 < d < 0.36:                            # (nor into a pole)
                        gx, gz = gx + qx * (0.36 / d - 1.0), gz + qz * (0.36 / d - 1.0)
        n["out"] = _towards(n["out"], gx, gz, PUSH_V * dt)

    @staticmethod
    def _round(n, others):
        """How far walker n has to step aside for whoever is in the way (`others`: (x, z)), as (x, z)."""
        (x, z), (ux, uz) = n["base"], n["way"]
        best, side = 0.0, 0
        for ox, oz in others:
            rx, rz = ox - x, oz - z
            ahead, right = abs(rx * ux + rz * uz), rz * ux - rx * uz
            if ahead >= SEE or abs(right) >= ROOM:
                continue
            go = [right + ROOM, right - ROOM]                       # (past it on the right, or on the left)
            cost = [abs(g) + (4.0 if abs(n["off"] + g) > SIDE_MAX else 0.0) for g in go]
            if n["side"]:                                           # (they do not change their mind for nothing)
                cost[n["side"] < 0] -= 0.35
            g = go[cost[1] < cost[0]]
            w = 1.0 if ahead < 0.5 else 0.5 + 0.5 * math.cos(math.pi * (ahead - 0.5) / (SEE - 0.5))
            if abs(g * w) > abs(best):
                best, side = g * w, (1 if g > 0.0 else -1)
        n["side"] = side
        return -uz * best, ux * best

    @staticmethod
    def _apart(n, bodies, at, dt):
        """n["sp"] of the next moment, for walker n who is `at` (x, z): pushed off the `bodies` it touches - ((x, z), walker;
        None: you, a dog) - and back to its own line as soon as there is room.  One who stands stays where he is, one who
        catches up with another passes him on the left, two who meet pass each other on the right."""
        x, z = at
        ux, uz = n["way"]
        sx, sz = n["sp"]
        px = pz = 0.0
        for (ox, oz), o in bodies:
            rx, rz = x - ox, z - oz
            d = math.hypot(rx, rz)
            if d >= ELBOW:
                continue
            share, by = 1.0, 0.35                                   # (its share of the way, how far to the right it slides)
            if o is not None and o["still"] != n["still"]:
                share = 0.0 if n["still"] else 1.0
            elif o is not None and not n["still"] and o["way"][0] * ux + o["way"][1] * uz > 0.7:
                share, by = (1.0 if rx * ux + rz * uz <= 0.0 else 0.0), -0.6
            elif o is not None:
                share = 0.5
            if d < 0.02:                                            # (on the very same spot)
                rx, rz, k = -uz, ux, 1.0
            else:
                k = 1.0 / d
                rx, rz = rx - uz * d * by, rz + ux * d * by
            px, pz = px + rx * k * (ELBOW - d) * share, pz + rz * k * (ELBOW - d) * share
        if px or pz:
            sx, sz = sx + px, sz + pz
            d = math.hypot(sx, sz)
            return (sx * 0.7 / d, sz * 0.7 / d) if d > 0.7 else (sx, sz)
        d = math.hypot(sx, sz)
        if d > 0.0:
            k = max(0.0, 1.0 - BACK_V * dt / d)
            qx, qz = x + sx * (k - 1.0), z + sz * (k - 1.0)
            if all(math.hypot(qx - ox, qz - oz) >= ELBOW for (ox, oz), _o in bodies):
                return sx * k, sz * k
        return sx, sz

    def into_vehicle(self, n, ux, uz):
        """Would the next step of walker n, along (ux, uz), end in a vehicle?"""
        qx, qz = n["pos"][0] + ux * 0.4, n["pos"][1] + uz * 0.4
        return any(abs(v["x"] - qx) < NEAR and abs(v["z"] - qz) < NEAR and (v["x"] - qx) * ux + (v["z"] - qz) * uz > 0.0
                   and obb_hit(v, qx, qz, PASS_GAP) for v in self.vehicles)

    def step_aside(self, n, x, z, dt):
        """The tail or the nose of a long bus swings over the pavement where walker n is (at x, z): n["av"], the step aside,
        is as big as it takes - and taken back once the bus is past."""
        ax, az = n["av"]
        if n["fall"] <= 0 and n["hide"] <= 0:
            for v in self.vehicles:
                if v["kind"] != "bus" or abs(v["x"] - x) > NEAR or abs(v["z"] - z) > NEAR:
                    continue
                sn, cs = math.sin(v["head"]), math.cos(v["head"])
                dx, dz = x - v["x"], z - v["z"]
                along, side = dx * sn + dz * cs, dx * cs - dz * sn
                over_a, over_s = v["hl"] + PASS_GAP - abs(along), v["hw"] + PASS_GAP - abs(side)
                if over_a <= 0.0 or over_s <= 0.0:
                    continue
                if over_s <= over_a:                                # out to its side, or ahead of / behind it
                    k = math.copysign(over_s, side)
                    gx, gz = cs * k, -sn * k
                else:
                    k = math.copysign(over_a, along)
                    gx, gz = sn * k, cs * k
                q = min(1.0, dt * 12.0)
                n["av"] = [ax + (gx - ax) * q, az + (gz - az) * q]
                return
        d = math.hypot(ax, az)
        if d > 0.0:
            k = max(0.0, 1.0 - 1.2 * dt / d)
            n["av"] = [ax * k, az * k]

    def npc_count(self):
        if self.weather == "typhoon":
            return 0
        h = self.shown_t % 24 if self.shown_t is not None else 12
        if h < 5 or h >= 23:
            return 3
        if h >= 20:
            return min(12, len(self.npcs))
        return min(9, len(self.npcs)) if self.weather == "hrain" else len(self.npcs)

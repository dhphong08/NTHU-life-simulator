"""The people walking on the sidewalks."""

import math

from .config import NPC_RIDERS, NPC_WALKERS
from .traffic import BIKE_LOOPS, DOOR_NODES, EKIND, FALL_T, NEAR, obb_hit, PASS_GAP, SIG_EDGE, sig_walk_ok
from .util import hexrgb
from .world import blocked_pt, HAIRS, NPC_PANTS, NPC_SHIRTS, PADJ, PEDGES, PN


WALK_PHASE = 2.0 * math.pi / 1.75              # radians of the walk per metre (two steps in 1.75 m: people.STRIDE)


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
            self.npcs.append(dict(u=u, v=v, s=rng.random() * ln, speed=rng.uniform(2.2, 3.5), lat=rng.uniform(-0.55, 0.55),
                                  hide=0.0, fall=0.0, rec=0.0, ko=[0.0, 0.0], kt=[0.0, 0.0], av=[0.0, 0.0], stuck=0.0,
                                  shirt=hexrgb(rng.choice(NPC_SHIRTS)), pants=hexrgb(rng.choice(NPC_PANTS)),
                                  hair=hexrgb(rng.choice(HAIRS)), phase=rng.random() * 6, head=0.0, pos=PN[u]))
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
            x, z = pu[0] + dx * t - dz / ln * lat + n["ko"][0], pu[1] + dz * t + dx / ln * lat + n["ko"][1]
            self.step_aside(n, x, z, dt)
            n["pos"] = (x + n["av"][0], z + n["av"][1])
            if n["fall"] <= 0 and n["hide"] <= 0:
                n["head"] = math.atan2(dx, dz)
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

"""Bicycle and bus: the rider's pose, the wheels of your Ubike and the bus ride (getting on, riding, getting off).
Everything is drawn by nthu3d (people.py: bikes, riders, passengers; buses.py: the bus and its cabin)."""

import math

from .bus import BUS_DOOR_Z, CAB_DZ, bus_path
from .camera import EYE_H
from .paths import path_at, path_len
from .rig import PEOPLE_K, SEATED_EYE, make_pose
from .traffic import BUS_WB, axle_pose, bus_turns
from .util import smooth
from .world import stop_stand, zone_of


# ====================== BICYCLE AND BUS (rider rig, spinning wheels, the inside of the bus) ======================
BIKE_R = 0.34                                  # wheel radius (m)  (what the Ubike looks like: nthu3d/ubike.py)
BIKE_BB = (0.0, 0.30, -0.10)                   # crank axle (bike-local: x sideways / left, y up, z forward)
BIKE_CL = 0.16                                 # crank length
BIKE_HEADZ = 0.40                              # where the steering axis crosses the frame
BIKE_HIP = (0.0, 0.98, -0.30)                  # the rider's hips (on the saddle)
BIKE_EYE = 1.85                                # ... and eyes
BIKE_RA, BIKE_FA = (0.0, BIKE_R, -0.58), (0.0, BIKE_R, 0.52)
GEAR = 2.3                                     # wheel turns per crank turn


def wrap_pi(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def clampf(v, lo, hi):
    return max(lo, min(hi, v))


def steer_xf(p, st):
    """Turn a bike-local point about the steering axis (fork, bars, front wheel)."""
    if not st:
        return p
    cs, sn = math.cos(st), math.sin(st)
    dx, dz = p[0], p[2] - BIKE_HEADZ
    return (dx * cs + dz * sn, p[1], -dx * sn + dz * cs + BIKE_HEADZ)


def pedal_pos(crank, side):
    """Pedal of the left (+1) or right (-1) foot; crank angle 0 = left pedal at the bottom, then it goes back and up."""
    c = crank if side > 0 else crank + math.pi
    return (side * 0.17, BIKE_BB[1] - BIKE_CL * math.cos(c), BIKE_BB[2] - BIKE_CL * math.sin(c))


def ride_pose(crank, steer, down=False, lean=0.38):
    """The rider's joints: hands on the grips, feet on the pedals (or one foot on the ground when stopped)."""
    gl, gr = steer_xf((0.27, 1.04, 0.30), steer), steer_xf((-0.27, 1.04, 0.30), steer)
    legs = []
    for side in (1, -1):
        pp = pedal_pos(crank, side)
        legs.append(("at", (pp[0], pp[1] + 0.10, pp[2] - 0.12), (0.0, 0.3, 1.0)))
    if down:
        legs[0] = ("at", (0.22, 0.12, -0.22), (0.0, 0.3, 1.0))
    arms = (("at", gl, (0.8, -0.6, -0.3)), ("at", gr, (-0.8, -0.6, -0.3)))
    hip = (0.012 * math.sin(crank), BIKE_HIP[1] - 0.3 * (1.0 - PEOPLE_K), BIKE_HIP[2])   # (people are small: rig.PEOPLE_K)
    return make_pose(hip=hip, lean=lean, nod=-0.2, turn=steer * 0.8, arms=arms, legs=tuple(legs))


# ---- the inside of the bus (cabin-local metres: x sideways / left, y up, z forward; the origin is the middle of the
#      cabin's floor, CAB_DZ ahead of the middle of the bus: the cabin is the front part of the 10.4 m double-decker) ----
CAB_X, CAB_Z = 1.2, 3.5                        # inner half width / half length  (CAB_DZ, BUS_DOOR_Z: nthu/bus.py)
FLOOR_Y, SILL_Y, HEAD_Y, CEIL_Y = 0.62, 1.25, 2.34, 2.66
UPPER_FLOOR = 2.68                             # the upper deck's floor (nthu3d/buses.py builds both decks)
BUS_EYE = FLOOR_Y + EYE_H                      # your eyes standing downstairs, ducking a little upstairs, sitting upstairs
UP_STAND, UP_SIT = UPPER_FLOOR + 1.5, UPPER_FLOOR + 0.335 + SEATED_EYE   # (the red chairs' cushions: 0.335 m high)
BOARD_T, ALIGHT_T = 6.4, 5.4                   # seconds spent getting on / off (added to the ride itself): in, tap your
#                                                card, up the stairs to your seat on the upper deck - and back
DOOR_GAP = (1.55, 2.65)                        # the door opening (z range) on the right-hand wall
SEAT_W = 0.62                                  # one seat each, one person each: the passengers are small (people.PAX_S)
SEAT_X_L, SEAT_X_R = (0.25, 0.88), -0.88       # pairs of seats on the left, single seats on the right (seat middles)
BUS_SEATS_L = [-2.7, -1.8, -0.9, 0.0, 0.9]     # rows of seats on the left (z)
BUS_SEATS_R = [-0.9, 0.0]                      # ... on the right (behind them: the stairs)
STAIRS = (-1.1, -0.35, -1.95, -3.45)           # the stairs to the upper deck (x0, x1, z at the bottom step, z at the top)
STRAP_Z = (-2.7, -1.8, -0.9, 0.0, 0.9, 1.8)    # the straps hang from the two ceiling rails (x = +-0.62) at these z
BUS_PAX = [(0.88, -2.7, "phone", "#d8607a", "#1a1410"), (0.25, -1.8, "idle", "#4f86e0", "#2b2118"),
           (0.88, -0.9, "look", "#59b36b", "#111111"), (0.25, 0.0, "sleep", "#a8a8b0", "#3b2f25"),
           (0.88, -1.8, "phone", "#f0f0f0", "#1a1410"), (-0.88, -0.9, "idle", "#e0a040", "#2b2118"),
           (0.88, 0.9, "idle", "#7a5fc8", "#1a1410")]
BUS_STANDERS = [(0.42, 1.75, "rail", "#3fb5b5", "#2b2118"), (0.62, 2.3, "phone", "#e05a4f", "#111111")]
# the upper deck (bus-local: from the middle of the bus, not of the cabin).  Your seat: the chair just behind the
# stairwell, facing forward.  Other people sit in the chairs by the windows (x, z, facing +1 forward / -1 back).
UP_SEAT = (-0.80, -2.5)
UPPER_PAX = [(0.80, -0.83, 1, "phone", "#e07fb0", "#2b2118"), (0.80, 0.43, -1, "idle", "#3fb5b5", "#111111"),
             (-0.80, 2.07, 1, "look", "#e0b44f", "#3b2a1c"), (0.80, 4.33, -1, "idle", "#4f86e0", "#1a1410")]


def _cab(z):
    return z + CAB_DZ


# your way from the door (inside) up to your seat: (seconds, x, z bus-local, eye height, look at (x, z) or None = ahead)
WAY_UP = [(0.0, -0.95, BUS_DOOR_Z, BUS_EYE, None),
          (0.35, -0.32, _cab(1.3), BUS_EYE, None),                      # into the aisle
          (0.9, -0.32, _cab(-1.45), BUS_EYE, None),                     # down it to the back
          (1.1, -0.72, _cab(-1.8), BUS_EYE - 0.08, None),               # the foot of the stairs
          (2.3, -0.72, _cab(STAIRS[3]), UP_STAND, None),                # up (ducking under the roof)
          (2.7, -0.75, UP_SEAT[1] + 0.35, UP_STAND, None),              # off the stairs, in front of your seat
          (3.3, UP_SEAT[0], UP_SEAT[1], UP_SIT, (UP_SEAT[0], UP_SEAT[1] + 10.0))]   # turn round, sit down
WAY_DOWN = [(0.0, UP_SEAT[0], UP_SEAT[1], UP_SIT, (UP_SEAT[0], UP_SEAT[1] + 10.0)),
            (0.5, -0.75, UP_SEAT[1] + 0.35, UP_STAND, (-0.72, _cab(-1.8))),     # stand up
            (0.8, -0.72, _cab(STAIRS[3]), UP_STAND, None),
            (2.0, -0.72, _cab(-1.8), BUS_EYE - 0.08, None),             # down the stairs
            (2.2, -0.32, _cab(-1.45), BUS_EYE, None),
            (2.75, -0.32, _cab(1.3), BUS_EYE, None),                    # up the aisle
            (3.1, -0.95, BUS_DOOR_Z, BUS_EYE, (-1.8, BUS_DOOR_Z))]       # at the door


def lower_eye(eye, k):
    """The height of the eyes on the bus (made for a man) for somebody k times as big, standing or sitting."""
    up = clampf((eye - BUS_EYE) / (UP_STAND - BUS_EYE), 0.0, 1.0)
    return eye - (1.0 - k) * (EYE_H + (SEATED_EYE - EYE_H) * up)


def way_at(keys, s, W):
    """(position, eye height, a point to look at) s seconds along one of the ways above; W: bus-local -> world."""
    for i in range(len(keys) - 1):
        t0, x0, z0, e0, _a0 = keys[i]
        t1, x1, z1, e1, a1 = keys[i + 1]
        if s <= t1 or i == len(keys) - 2:
            u = clampf((s - t0) / (t1 - t0), 0.0, 1.0)
            if a1 is not None:
                u = smooth(u)
            p = (x0 + (x1 - x0) * u, z0 + (z1 - z0) * u)
            aim = a1 if a1 is not None else (x1 + (x1 - x0) * 4.0, z1 + (z1 - z0) * 4.0)
            return W(*p), e0 + (e1 - e0) * u, W(*aim)
    return W(keys[0][1], keys[0][2]), keys[0][3], W(keys[0][1], keys[0][2] + 10.0)


def trap(u, a=0.15, d=0.22):
    """Distance fraction of a ride that speeds up for the first a, cruises, then brakes for the last d of the time."""
    u = clampf(u, 0.0, 1.0)
    v = 1.0 / (1.0 - 0.5 * (a + d))
    if u < a:
        return v * u * u / (2 * a)
    if u < 1.0 - d:
        return v * (a / 2 + (u - a))
    w = 1.0 - u
    return 1.0 - v * w * w / (2 * d)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp2(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


MIST_W = 10.0                                  # metres of road before / after a map's edge where the bus rides in mist


def map_crossings(pts, step=0.25):
    """Arc positions along a polyline where it leaves one map for another (world.zone_of)."""
    out, s, ln = [], 0.0, path_len(pts)
    last = zone_of(*pts[0])
    while s < ln:
        s = min(ln, s + step)
        zn = zone_of(*path_at(pts, s)[0])
        if zn != last:
            out.append(s - step / 2)
            last = zn
    return out


def bus_mist(leg, s):
    """0 .. 1: how thick the mist outside is at arc position s of a bus leg - thickest where the bus leaves one map for
    the next, gone before it pulls in at a stop."""
    m, ln = 0.0, leg["len"]
    for c in leg["cross"]:
        w = min(MIST_W, max(1.0, 0.8 * c)) if s < c else min(MIST_W, max(1.0, 0.8 * (ln - c)))
        m = max(m, 1.0 - abs(s - c) / w)
    return smooth(clampf(m, 0.0, 1.0))


def bus_leg(p, q, speeds, here):
    """A bus ride from stop p to stop q: the bus itself drives along a rounded copy of the lane, stopping with its door
    beside each shelter.  Where it crosses from one map to another it drives through the mist (bus_mist)."""
    lane = list(bus_path(p, q))
    h0 = math.atan2(lane[1][0] - lane[0][0], lane[1][1] - lane[0][1])
    h1 = math.atan2(lane[-1][0] - lane[-2][0], lane[-1][1] - lane[-2][1])
    start = (lane[0][0] - math.sin(h0) * BUS_DOOR_Z, lane[0][1] - math.cos(h0) * BUS_DOOR_Z)
    end = (lane[-1][0] - math.sin(h1) * BUS_DOOR_Z, lane[-1][1] - math.cos(h1) * BUS_DOOR_Z)
    pts = bus_turns([start] + lane[1:-1] + [end])                 # (the same line through the junctions as the buses)
    ln = path_len(pts)
    return dict(pts=pts, mode="bus", len=ln, dur=ln / speeds["bus"], h0=h0, h1=h1, frm=p, to=q, sp=tuple(here), sq=stop_stand(q),
                cross=map_crossings(pts))


def leg_pose(leg, s):
    """(middle, heading) of the bus at arc position s of a bus leg: its front axle and the middle of its back axles
    follow the lane (traffic.axle_pose), so in a bend the long bus swings like a real one instead of pivoting on its
    middle.  Beyond the ends of the leg the lane goes straight on."""
    pts, ln, h0, h1 = leg["pts"], leg["len"], leg["h0"], leg["h1"]

    def pt(u):
        if u < 0.0:
            return (pts[0][0] + math.sin(h0) * u, pts[0][1] + math.cos(h0) * u)
        if u > ln:
            return (pts[-1][0] + math.sin(h1) * (u - ln), pts[-1][1] + math.cos(h1) * (u - ln))
        return path_at(pts, u)[0]
    x, z, h = axle_pose(pt, s, BUS_WB, path_at(pts, min(max(s, 0.0), ln))[1])
    return (x, z), h


def bus_xf(c, h):
    cs, sn = math.cos(h), math.sin(h)

    def W(lx, lz):
        return (c[0] + lx * cs + lz * sn, c[1] - lx * sn + lz * cs)
    return W


class RideMixin:
    # ================= the bicycle =================
    def track_bike(self, dt, active):
        """Wheel angle, crank angle, speed and steering of the student's own bike, from how far he moved this frame."""
        p = self.pl_pos
        last, self._bike_last = self._bike_last, (p if active else None)
        if not active or last is None or dt <= 0:
            self.bike_v += (0.0 - self.bike_v) * min(1.0, dt * 6.0)
            self.bike_steer *= max(0.0, 1.0 - dt * 6.0)
            self._bike_h = self.pl_head
            return
        d = math.hypot(p[0] - last[0], p[1] - last[1])
        if d > 4.0:
            d = 0.0
        self.bike_cr += d / BIKE_R / GEAR
        self.bike_v += (d / dt - self.bike_v) * min(1.0, dt * 8.0)
        dh = wrap_pi(self.pl_head - self._bike_h)
        self._bike_h = self.pl_head
        goal = clampf(dh / dt * 0.25, -0.5, 0.5) * min(1.0, self.bike_v / 2.0)
        self.bike_steer += (goal - self.bike_steer) * min(1.0, dt * 10.0)

    # ================= the bus =================
    def bus_ride(self, leg, t, dt):
        """Place the bus, the door and the student t seconds into a bus leg: the bus pulls in, the door opens, he walks up
        the step, taps his card, goes up the stairs and sits down on the upper deck; later the same in reverse.
        info["upper"]: his eyes are above the lower deck's ceiling (nthu3d shows the upper deck then, not the cabin)."""
        pre, post, dur, ln = leg["pre"], leg["post"], leg["dur"], leg["len"]
        drive = max(0.5, dur - pre - post)
        pts = leg["pts"]
        h0, h1 = leg["h0"], leg["h1"]
        c0 = pts[0]
        c1 = pts[-1]
        info = dict(door=0.0, inside=False, speed=0.0, tap=None, phase="board", eye=EYE_H, sway=0.0, leg=leg)
        if t < pre:                                              # ----- getting on (seconds) -----
            sig = 0.0
            if t < 1.4:                                          # the bus pulls in
                x = t / 1.4
                sig = -12.0 * (1.0 - x) ** 2
                info["speed"] = 24.0 * (1.0 - x) / 1.4
            c, h = (c0[0] + math.sin(h0) * sig, c0[1] + math.cos(h0) * sig), h0
            W = bus_xf(c, h)
            info["door"] = clampf((t - 1.4) / 0.35, 0.0, 1.0) * (1.0 - clampf((t - 3.1) / 0.35, 0.0, 1.0))
            d_out, d_in = W(-1.80, BUS_DOOR_Z), W(-0.95, BUS_DOOR_Z)
            sp = leg["sp"]
            if t < 1.75:
                pos, eye = sp, EYE_H
                aim = W(0.0, 0.0) if t > 1.2 else (c0[0] - math.sin(h0) * 12.0, c0[1] - math.cos(h0) * 12.0)
            elif t < 2.25:
                u = smooth((t - 1.75) / 0.5)
                pos, eye, aim = lerp2(sp, d_out, u), EYE_H, d_in
            elif t < 2.6:
                u = smooth((t - 2.25) / 0.35)
                pos, eye, aim = lerp2(d_out, d_in, u), lerp(EYE_H, BUS_EYE, u), W(-0.35, 6.0 + CAB_DZ)
            elif t < 3.1:
                pos, eye, aim = d_in, BUS_EYE, W(-0.92, 2.85 + CAB_DZ)          # (the card reader)
                info["tap"] = (t - 2.6) / 0.5
            else:                                                # the aisle, the stairs, your seat
                pos, eye, aim = way_at(WAY_UP, t - 3.1, W)
            info["inside"] = t >= 2.45
            self.pl_head = math.atan2(aim[0] - pos[0], aim[1] - pos[1]) if math.hypot(aim[0] - pos[0], aim[1] - pos[1]) > 0.05 else h
        elif t < dur - post:                                     # ----- riding: sitting upstairs -----
            tau = t - pre
            u = tau / drive
            s_ = ln * trap(u)
            c, h = leg_pose(leg, s_)
            info["phase"] = "ride"
            info["inside"] = True
            info["mist"] = bus_mist(leg, s_)
            info["speed"] = clampf(math.sin(math.pi * clampf(u, 0, 1)) * 1.4, 0.0, 1.0) * 10.0
            W = bus_xf(c, h)
            vf = clampf(info["speed"] / 6.0, 0.0, 1.0)
            sw = 0.02 * math.sin(tau * 2.3) * vf
            pos = W(UP_SEAT[0] + sw, UP_SEAT[1])
            eye = UP_SIT + 0.008 * math.sin(tau * 19.0) * vf
            info["sway"] = sw
            self.pl_head = h
        else:                                                    # ----- getting off (seconds) -----
            tp = t - (dur - post)
            sig = 0.0
            if tp > 4.0:                                         # (the bus drives off)
                sig = 0.5 * 3.5 * (tp - 4.0) ** 2
                info["speed"] = 3.5 * (tp - 4.0)
            c, h = (c1[0] + math.sin(h1) * sig, c1[1] + math.cos(h1) * sig), h1
            W = bus_xf(c, h)
            info["phase"] = "alight"
            info["door"] = clampf((tp - 2.6) / 0.35, 0.0, 1.0) * (1.0 - clampf((tp - 3.7) / 0.35, 0.0, 1.0))
            d_out, d_in = W(-1.80, BUS_DOOR_Z), W(-0.95, BUS_DOOR_Z)
            sq = leg["sq"]
            if tp < 3.1:                                         # up from your seat, down the stairs, to the door
                pos, eye, aim = way_at(WAY_DOWN, tp, W)
            elif tp < 3.5:
                u = smooth((tp - 3.1) / 0.4)
                pos, eye, aim = lerp2(d_in, d_out, u), lerp(BUS_EYE, EYE_H, u), sq
            else:
                u = smooth(clampf((tp - 3.5) / 1.0, 0.0, 1.0))
                pos, eye, aim = lerp2(d_out, sq, u), EYE_H, (sq[0] * 2 - d_out[0], sq[1] * 2 - d_out[1])
            info["inside"] = tp < 3.3
            self.pl_head = math.atan2(aim[0] - pos[0], aim[1] - pos[1]) if math.hypot(aim[0] - pos[0], aim[1] - pos[1]) > 0.05 else h
        info["upper"] = info["inside"] and eye > 2.9
        old = self.bus_vis
        if old and (info["inside"] != old["inside"] or info["upper"] != old.get("upper")):
            self.fade = max(self.fade, 0.5 if info["inside"] != old["inside"] else 0.35)   # a blink at the door / stairs
        info["c"], info["h"], info["eye"] = c, h, lower_eye(eye, self.me_k)
        info["frac"] = clampf((t - pre) / drive, 0.0, 1.0)
        self.bus_vis = info
        self.pl_pos = (pos[0], pos[1])

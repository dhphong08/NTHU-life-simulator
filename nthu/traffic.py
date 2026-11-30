"""Traffic lights, vehicle driving rules and other helpers for the street life."""

import math

from .bus import BUS_CUM, BUS_FULL, BUS_LEN, BUS_STOPS_S, cum_len, path_at_cum
from .config import (BUS_EVERY, BUS_FIRST, BUS_LAST, LIGHT_AMBER, LIGHT_CLEAR, LIGHT_CYCLE, LIGHT_FLASH, LIGHT_GREEN,
                     LIGHT_WALK)
from .paths import lane_path, path_at, path_len
from .world import ARMS, BACK_NODES, CARR, CW, LANE, NODES, PC, PDOOR, PEDGES, PN, ZEBRA


# ====================== TRAFFIC / WALKERS / INTERACTION HELPERS ======================
FALL_T = 2.6                                   # seconds somebody lies on the ground after being knocked over
BUS_N = int(round((BUS_LAST - BUS_FIRST) * 60.0 / BUS_EVERY))          # index of the last departure (first = 0)
DOOR_NODES = set(PDOOR.values()) | set(BACK_NODES)
EKIND = {}                                     # (node, node) -> 'walk' | 'cross' | 'foot'
for _u, _v, _k in PEDGES:
    EKIND[(_u, _v)] = _k
    EKIND[(_v, _u)] = _k
DOOR_R, RACK_R, STOP_R, KIOSK_R, BENCH_PR = 2.7, 3.4, 3.1, 2.7, 3.4      # how close you must be to get a prompt
BUS_HL, BIKE_HL = 5.3, 0.95                    # half length of a bus (the 10.4 m double-decker) / of a Ubike
BUS_HIT, BIKE_HIT = (1.2, 5.05), (0.3, 0.85)   # (half width, half length) used for run-over tests: a little smaller than the model
BUS_WB = 5.2                                   # a bus's wheelbase (front axle to the middle of its two back axles)
NEAR = 7.0                                     # (a vehicle whose middle is farther than this on x or z cannot touch you)
PASS_GAP = 0.35                                # a walker keeps this far from the side of a vehicle (npcs.py)
STILL_V = 0.7                                  # slower than this (m/s) a vehicle stands: it runs nobody over (vehicles.py),
#                                                and you cannot walk through it either (nthu3d/controls.py)


def obb_hit(v, px, pz, r):
    """Does a vehicle (x, z, head, hw, hl) overlap a person of radius r standing at (px, pz)?"""
    dx, dz = px - v["x"], pz - v["z"]
    sn, cs = math.sin(v["head"]), math.cos(v["head"])
    return abs(dx * sn + dz * cs) < v["hl"] + r and abs(dx * cs - dz * sn) < v["hw"] + r


def _shuttle(x0, x1, zc):
    """A bike that rides out on the right-hand lane and comes back on the other one (never shares a lane with the bus)."""
    out, back = zc + LANE, zc - LANE
    pts = [(x0, out), (x1, out), (x1, back), (x0, back)]
    pts = pts + [pts[0]]
    return pts, path_len(pts)


BIKE_LOOPS = []
for _nodes in (["A", "B", "E", "D"], ["G", "Q", "S2", "S1"]):
    _pts = lane_path([NODES[n] for n in _nodes], LANE, closed=True)
    BIKE_LOOPS.append((_pts + [_pts[0]], path_len(_pts + [_pts[0]])))
BIKE_LOOPS.append(_shuttle(-19.5, -2.5, 0.0))               # (turning round before junction F, where the buses turn)
BIKE_LOOPS.append(_shuttle(42.0, 52.5, -32.0))



# ====================== TRAFFIC LIGHTS ======================
# Every zebra crossing has its own signal.  The two roads of a junction take turns: while one road's vehicles have green,
# the pedestrians of the OTHER road's crossings may walk.  Vehicles (buses and Ubike riders) stop at every red - also
# at the crossing of the road they turn into - and drive on when it turns green.
SIGNALS = []
for _ni, (_n, _arms) in enumerate(ARMS.items()):
    _nx, _nz = NODES[_n]
    for _arm, (_dx, _dz) in (("N", (0, -1)), ("S", (0, 1)), ("W", (-1, 0)), ("E", (1, 0))):
        if _arm not in _arms:
            continue
        _cx, _cz = _nx + _dx * PC, _nz + _dz * PC
        _grp = 0 if _arm in ("N", "S") else 1                      # group 0 crosses the north-south roads
        _hx, _hz = (CW / 2 + 0.3, 1.2) if _grp == 0 else (1.2, CW / 2 + 0.3)
        SIGNALS.append(dict(node=_n, arm=_arm, c=(_cx, _cz), r=(_dx, _dz), a=(-_dz, _dx), grp=_grp,
                            off=(_ni * 3.7 + _grp * LIGHT_CYCLE / 2) % LIGHT_CYCLE,
                            zone=(_cx - _hx, _cz - _hz, _cx + _hx, _cz + _hz)))
SIG_EDGE = {}                                                      # pedestrian graph edge (u, v) -> index in SIGNALS
for _u, _v, _k in PEDGES:
    if _k != "cross":
        continue
    _mx, _mz = (PN[_u][0] + PN[_v][0]) / 2, (PN[_u][1] + PN[_v][1]) / 2
    for _i, _sg in enumerate(SIGNALS):
        if math.hypot(_sg["c"][0] - _mx, _sg["c"][1] - _mz) < 0.6:
            SIG_EDGE[(_u, _v)] = SIG_EDGE[(_v, _u)] = _i
for _sg in SIGNALS:                                                # white stop lines in front of every crossing
    (_cx, _cz), (_dx, _dz), (_ax, _az) = _sg["c"], _sg["r"], _sg["a"]
    for _side, _o in ((-1, 1.55), (1, -1.55)):                     # one per lane (vehicles keep to the right)
        _a0, _a1 = (0.1, CW / 2 - 0.1) if _side > 0 else (-CW / 2 + 0.1, -0.1)
        _px, _pz = _cx + _dx * _o, _cz + _dz * _o
        ZEBRA.append(((_px + _ax * _a0 - _dx * 0.15, _pz + _az * _a0 - _dz * 0.15),
                      (_px + _ax * _a1 - _dx * 0.15, _pz + _az * _a1 - _dz * 0.15),
                      (_px + _ax * _a1 + _dx * 0.15, _pz + _az * _a1 + _dz * 0.15),
                      (_px + _ax * _a0 + _dx * 0.15, _pz + _az * _a0 + _dz * 0.15)))


_T_AMBER = LIGHT_GREEN                                             # (seconds into the cycle where each phase starts)
_T_RED = LIGHT_GREEN + LIGHT_AMBER
_T_WALK = _T_RED + LIGHT_CLEAR
_T_FLASH = _T_WALK + LIGHT_WALK
_T_STOP = _T_FLASH + LIGHT_FLASH


def sig_state(i, t):
    """(vehicle light 'G'/'A'/'R', pedestrian signal 'W'alk / 'F'lashing / 'S'top, seconds left in that pedestrian state)."""
    s = (t - SIGNALS[i]["off"]) % LIGHT_CYCLE
    veh = "G" if s < _T_AMBER else ("A" if s < _T_RED else "R")
    if _T_WALK <= s < _T_FLASH:
        return veh, "W", _T_FLASH - s
    if _T_FLASH <= s < _T_STOP:
        return veh, "F", _T_STOP - s
    return veh, "S", (_T_WALK - s) % LIGHT_CYCLE


def sig_walk_ok(i, t, need=1.0):
    """May a pedestrian step onto crossing i now (walk signal with at least `need` seconds to go)?"""
    veh, ped, left = sig_state(i, t)
    return ped == "W" and left > need


def build_stops(pts, hl=3.7, closed=False):
    """[(arc position, signal index, secondary)]: where a polyline enters a crossing zone.  'secondary' marks the second
    crossing of a turn (the arm the vehicle turns into): there the driver gives way to people instead of obeying a light."""
    total = path_len(pts)
    raw, inside, s = [], [False] * len(SIGNALS), 0.0
    while s <= total:
        (x, z), _h = path_at(pts, s)
        for i, sg in enumerate(SIGNALS):
            x0, z0, x1, z1 = sg["zone"]
            ins = x0 <= x <= x1 and z0 <= z <= z1
            if ins and not inside[i]:
                raw.append((s, i))
            inside[i] = ins
        s += 0.4
    out = []
    for k, (s, i) in enumerate(raw):
        sec = False
        if k > 0 or closed:
            s0, i0 = raw[k - 1]
            if k == 0:
                s0 -= total
            sec = (SIGNALS[i0]["node"] == SIGNALS[i]["node"] and SIGNALS[i0]["grp"] != SIGNALS[i]["grp"]
                   and s - s0 < 2.4 + 2 * hl + 4.0)
        out.append((s, i, sec))
    return out


def speed_caps(pts, closed=False):
    """Speed limit (m/s) at every metre of a path: slow in the bends."""
    total = path_len(pts)
    caps = []
    for k in range(int(total) + 2):
        s = float(k)
        if closed:
            h0 = path_at(pts, (s - 2.0) % total)[1]
            h1 = path_at(pts, (s + 2.0) % total)[1]
        else:
            h0, h1 = path_at(pts, max(0.0, s - 2.0))[1], path_at(pts, min(total, s + 2.0))[1]
        dth = abs((h1 - h0 + math.pi) % (2 * math.pi) - math.pi)
        r = 4.0 / dth if dth > 0.02 else 1e9
        caps.append(max(2.3, math.sqrt(3.4 * r)))
    return caps


def cap_speed(caps, s, vmax, closed):
    """Limit vmax so that the vehicle can brake in time for the slowest bend within the next 25 m."""
    k0 = int(s)
    for dk in range(0, 26):
        k = k0 + dk
        if k >= len(caps):
            if closed:
                k %= len(caps)
            else:
                break
        c = caps[k]
        if c < vmax:
            vmax = min(vmax, math.sqrt(c * c + 2 * A_BRAKE * 0.7 * max(0.0, dk - 1.0)))
    return vmax


def smooth_corners(pts, r, steps=7, closed=False):
    """Round the corners of a polyline with quadratic curves (so vehicles turn instead of pivoting on the spot)."""
    n = len(pts)
    if closed and pts[0] == pts[-1]:
        pts = pts[:-1]
        n -= 1
    out = []
    for i in range(n):
        p = pts[i]
        if not closed and i in (0, n - 1):
            out.append(p)
            continue
        a, b = pts[i - 1], pts[(i + 1) % n]
        la, lb = math.hypot(p[0] - a[0], p[1] - a[1]), math.hypot(b[0] - p[0], b[1] - p[1])
        rr = min(r, la / 2.0, lb / 2.0)
        if rr < 0.05:
            out.append(p)
            continue
        p0 = (p[0] + (a[0] - p[0]) / la * rr, p[1] + (a[1] - p[1]) / la * rr)
        p1 = (p[0] + (b[0] - p[0]) / lb * rr, p[1] + (b[1] - p[1]) / lb * rr)
        for k in range(steps + 1):
            t = k / steps
            out.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p[0] + t * t * p1[0],
                        (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p[1] + t * t * p1[1]))
    if closed:
        out.append(out[0])
    return out


BUS_TURN_OUT, BUS_TURN_IN, BUS_TURN_REACH = 1.2, 1.5, 8.0


def bus_turns(pts, r=2.6):
    """The line a long bus drives along a lane polyline: like a bus driver it swings wide into a right turn (the corner
    moved BUS_TURN_OUT m outwards) and cuts a left turn (BUS_TURN_IN m inwards), only within BUS_TURN_REACH m of the
    corner, then the corners are rounded (smooth_corners).  At the narrow square junctions this keeps the 10.4 m bus's
    nose and tail off the sidewalks as far as it can (worst 1.3 m instead of 1.8).  Corners closer together than 6 m
    (the U-turn) stay as they are."""
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p, a0, b0 = pts[i], pts[i - 1], pts[i + 1]
        la, lb = math.hypot(p[0] - a0[0], p[1] - a0[1]), math.hypot(b0[0] - p[0], b0[1] - p[1])
        if la < 1e-6 or lb < 1e-6:
            continue
        a = ((p[0] - a0[0]) / la, (p[1] - a0[1]) / la)
        b = ((b0[0] - p[0]) / lb, (b0[1] - p[1]) / lb)
        cross = a[0] * b[1] - a[1] * b[0]                          # > 0: a right turn (x east, z south)
        if abs(cross) < 0.5 or la < 6.0 or lb < 6.0:
            out.append(p)
            continue
        d = BUS_TURN_OUT if cross > 0 else -BUS_TURN_IN
        ux, uz = a[0] - b[0], a[1] - b[1]                          # (the outside of the corner)
        n = math.hypot(ux, uz)
        e_a, e_b = min(BUS_TURN_REACH, la / 2), min(BUS_TURN_REACH, lb / 2)
        out += [(p[0] - a[0] * e_a, p[1] - a[1] * e_a), (p[0] + ux / n * d, p[1] + uz / n * d),
                (p[0] + b[0] * e_b, p[1] + b[1] * e_b)]
    out.append(pts[-1])
    return smooth_corners(out, r)


BUS_RUN = bus_turns(BUS_FULL)                                     # what the buses really drive along
BUS_RUN_CUM = cum_len(BUS_RUN)
BUS_RUN_LEN = BUS_RUN_CUM[-1]


def _nom_to_run(s_nom):
    """Arc position on BUS_RUN of the point at arc position s_nom of the corner-cutting-free BUS_FULL."""
    (x, z), _h = path_at_cum(BUS_FULL, BUS_CUM, min(s_nom, BUS_LEN - 1e-6))

    def d2(s_):
        (px, pz), _h2 = path_at_cum(BUS_RUN, BUS_RUN_CUM, min(max(s_, 0.0), BUS_RUN_LEN - 1e-6))
        return (px - x) ** 2 + (pz - z) ** 2
    best, s_ = (1e18, 0.0), 0.0
    while s_ <= BUS_RUN_LEN:
        best = min(best, (d2(s_), s_))
        s_ += 0.5
    c = best[1]
    best = (1e18, c)
    s_ = c - 0.5
    while s_ <= c + 0.5:
        best = min(best, (d2(s_), s_))
        s_ += 0.05
    return min(BUS_RUN_LEN, max(0.0, best[1]))


BUS_RUN_STOPS = [(_nom_to_run(_s), _d) for _s, _d in BUS_STOPS_S[:-1]] + [(BUS_RUN_LEN, BUS_STOPS_S[-1][1])]
BUS_STOP_LINES = build_stops(BUS_RUN, BUS_HL)
BUS_CAPS = speed_caps(BUS_RUN)
BIKE_RUN = []
for _pts, _ln in BIKE_LOOPS:
    _sm = smooth_corners(_pts, 1.2, closed=True)
    BIKE_RUN.append((_sm, path_len(_sm)))
BIKE_STOP_LINES = [build_stops(pts, BIKE_HL, True) for pts, _ln in BIKE_RUN]
BIKE_CAPS = [speed_caps(pts, True) for pts, _ln in BIKE_RUN]
CARR_PAD = [(r[0], r[1], r[2], r[3]) for r in CARR]


def on_road(x, z):
    """Is the point on a carriageway (not on a sidewalk)?"""
    for x0, z0, x1, z1 in CARR_PAD:
        if x0 <= x <= x1 and z0 <= z <= z1:
            return True
    return False
A_ACC, A_BRAKE = 2.6, 4.8                                          # vehicle acceleration / braking (m/s^2)


def drive_plan(v, d_front, vmax, signal_state):
    """(target speed, max distance the vehicle may still travel or None) for a vehicle whose front is d_front metres
    before the next crossing and whose light is `signal_state` ('G' / 'A' / 'R')."""
    if d_front is None or signal_state == "G" or d_front < -0.2:
        return vmax, None
    allow = max(0.0, d_front - 0.55)
    if signal_state == "A" and allow < v * v / (2 * A_BRAKE):      # too close to stop: drive through the amber
        return vmax, None
    return min(vmax, math.sqrt(2 * A_BRAKE * 0.85 * allow)), max(0.0, d_front - 0.4)


def next_crossing(stops, s_front, length, closed, look, chain_d, t, occupied):
    """(distance from the front to the entry of the nearest crossing ahead, effective vehicle light) or None.
    Crossings of the same junction that follow so closely that a vehicle waiting at the next one would still stand on
    this one count together (the vehicle only enters when all of them are green).  The second crossing of a turn (the
    arm the vehicle turns into) has its own light: the vehicle waits there until it is green, and even on green it
    gives way while somebody is on the crossing (occupied(signal index))."""
    n = len(stops)
    best = None
    for k, (se, i, sec) in enumerate(stops):
        d = se - s_front
        if closed:
            d = (d + 0.3) % length - 0.3
        if -0.3 <= d <= look and (best is None or d < best[0]):
            best = (d, k)
    if best is None:
        return None
    d, k = best
    se, i, sec = stops[k]
    if sec:                                        # (stopping here keeps the vehicle inside the junction: like a box junction)
        return d, ("R" if occupied(i) else sig_state(i, t)[0])
    states = [sig_state(i, t)[0]]
    for off in range(1, n):
        j = k + off
        if j >= n and not closed:
            break
        sj, ij, secj = stops[j % n]
        dj = sj - se
        if dj < 0:
            dj += length
        if dj > chain_d:
            break
        if secj or SIGNALS[ij]["node"] != SIGNALS[i]["node"] or SIGNALS[ij]["grp"] != SIGNALS[i]["grp"]:
            continue
        states.append(sig_state(ij, t)[0])
    eff = "G" if all(x == "G" for x in states) else ("R" if "R" in states else "A")
    return d, eff


def axle_pose(pt_fn, s, wheelbase, head0):
    """Body position and heading of a vehicle whose axles follow a path: the front axle is wheelbase/2 ahead of arc
    position s and the rear axle wheelbase/2 behind it (so in a bend the tail cuts the corner like a real bus)."""
    (fx, fz), (rx, rz) = pt_fn(s + wheelbase / 2), pt_fn(s - wheelbase / 2)
    if math.hypot(fx - rx, fz - rz) < wheelbase * 0.4:
        return (fx + rx) / 2, (fz + rz) / 2, head0
    return (fx + rx) / 2, (fz + rz) / 2, math.atan2(fx - rx, fz - rz)


def path_person_gap(pts, pt_fn, s, hl, hw, reach):
    """Distance from the front of a vehicle (arc position s, half length hl) to the nearest person standing within
    hw + 0.7 m of its route during the next `reach` metres (None = nobody).  It follows the route, so it also sees
    people in the way while the road bends.  Beside it (between its tail and its front) somebody is only in the way
    when they would be brushed: a walker waits PASS_GAP from its side (npcs.py), and the two would wait for each other
    for ever."""
    x0, z0 = pt_fn(s)
    lim = hl + reach + hw + 1.0
    near = [(px, pz) for px, pz in pts if abs(px - x0) < lim and abs(pz - z0) < lim]
    if not near:
        return None
    ahead, beside = (hw + 0.7) ** 2, (hw + PASS_GAP - 0.1) ** 2
    d = -2 * hl + 0.4                                                # start at the tail, then walk along the route
    while d <= reach + 0.01:
        cx, cz = pt_fn(s + hl + d)
        for px, pz in near:
            if (px - cx) ** 2 + (pz - cz) ** 2 < (beside if d < -0.2 else ahead):
                return max(0.0, d)
        d += 0.7
    return None


def in_any_zone(x, z, pad=0.0):
    for sg in SIGNALS:
        x0, z0, x1, z1 = sg["zone"]
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            return True
    return False


# ====================== WHO GIVES WAY TO WHOM ======================
# The 10.4 m buses need the whole width of the narrow junctions to turn, so two of them cannot meet there: BUS_ZONES are
# the stretches of the line where a bus on its way out and one on its way back would touch.  Only buses of one direction
# are in a zone at a time (VehicleMixin.update_buses); the others wait before it.  In the same way BIKE_BUS are the
# stretches of the Ubike loops that the buses' bodies sweep over: the riders wait before them while a bus is there.
def boxes_meet(a, b):
    """Do two bodies (x, z, heading, half width, half length) overlap?  (Separating axes.)"""
    dx, dz = b[0] - a[0], b[1] - a[1]
    axes = []
    for _x, _z, h, hw, hl in (a, b):
        sn, cs = math.sin(h), math.cos(h)
        axes += [(sn, cs), (cs, -sn)]
    for ux, uz in axes:
        r = 0.0
        for _x, _z, h, hw, hl in (a, b):
            sn, cs = math.sin(h), math.cos(h)
            r += hl * abs(sn * ux + cs * uz) + hw * abs(cs * ux - sn * uz)
        if abs(dx * ux + dz * uz) > r:
            return False
    return True


def bus_pose(s):
    """(x, z, heading) of a bus whose middle is at arc position s of BUS_RUN."""
    def pt(u):
        return path_at_cum(BUS_RUN, BUS_RUN_CUM, min(max(u, 0.0), BUS_RUN_LEN - 1e-6))[0]
    return axle_pose(pt, s, BUS_WB, path_at_cum(BUS_RUN, BUS_RUN_CUM, min(max(s, 0.0), BUS_RUN_LEN - 1e-6))[1])


def _runs(ks, gap):
    """Sorted numbers -> [(first, last)] of the runs without a hole wider than `gap`."""
    out = []
    for k in ks:
        if out and k - out[-1][1] <= gap:
            out[-1][1] = k
        else:
            out.append([k, k])
    return [tuple(r) for r in out]


_POSES = [bus_pose(float(_s)) for _s in range(int(BUS_RUN_LEN) + 1)]      # (every metre of the line)


def _bus_zones():
    n, hit = len(_POSES), {}
    bodies = [p + (1.3, 5.3) for p in _POSES]                             # (a little bigger than a bus)
    for i in range(n):
        xi, zi, _h = _POSES[i]
        for j in range(i + 14, n):
            if abs(_POSES[j][0] - xi) < 10.9 and abs(_POSES[j][1] - zi) < 10.9 and boxes_meet(bodies[i], bodies[j]):
                hit.setdefault(i, set()).add(j)
    out = []
    for a0, a1 in _runs(sorted(hit), 2):
        js = set().union(*(hit[i] for i in range(a0, a1 + 1) if i in hit))
        sides = []
        for lo, hi in ((a0 - 0.5, a1 + 0.5), (min(js) - 0.5, max(js) + 0.5)):
            for stop, _d in BUS_RUN_STOPS:                                # (a bus standing at its stop right at the edge
                if lo - 0.5 < stop < lo + 2.0:                            #  of a zone is not in it yet)
                    lo = stop + 0.3
            sides.append((lo, hi))
        out.append(tuple(sides))
    return out


BUS_ZONES = _bus_zones()                       # [((from, to) on the way out, (from, to) on the way back)]: bus arc positions


def _bike_bus(loop):
    """[(from, to, [(from, to), ...])]: a stretch of Ubike loop `loop` and the bus positions whose bodies reach it."""
    pts, ln = BIKE_RUN[loop]
    hit = {}
    for k in range(int(ln / 0.5)):
        (x, z), h = path_at(pts, k * 0.5)
        for i, (bx, bz, bh) in enumerate(_POSES):
            if abs(bx - x) < 7.0 and abs(bz - z) < 7.0 and boxes_meet((x, z, h, 0.45, 1.05), (bx, bz, bh, 1.25, 5.2)):
                hit.setdefault(k, set()).add(i)
    out = []
    for a, b in _runs(sorted(hit), 3):
        js = sorted(set().union(*(hit[k] for k in range(a, b + 1) if k in hit)))
        p0 = a * 0.5 - 0.5
        for se, _i, _sec in BIKE_STOP_LINES[loop]:                       # (not waiting on a zebra crossing: before it)
            if se - BIKE_HL - 0.6 < p0 < se + 2.4 + 2 * BIKE_HL:
                p0 = min(p0, se - BIKE_HL - 0.5)
        out.append((p0, b * 0.5 + 0.5, [(float(c), float(d)) for c, d in _runs(js, 2)]))
    return out


BIKE_BUS = [_bike_bus(_i) for _i in range(len(BIKE_RUN))]


def in_stretch(s, lo, hi, ln):
    """Is arc position s of a closed loop of length ln between lo and hi (which may be below 0)?"""
    return (s - lo) % ln <= hi - lo

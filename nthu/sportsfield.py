"""The Sports Field (place "grass"), after the NTHU track and field: a six-lane running track - its east straight runs on
past the south bend, for the 100 m start - round a grass pitch with the markings of an 11-a-side football pitch and a
red apron in the south bend; a covered grandstand on the west side, white metal bleachers on the east side and at both
ends, floodlights and a scoreboard.  Two spots where you play (SPOTS): laps of the track, football.

All of it is scaled down like the rest of the campus: the pitch keeps the proportions and the markings of a real one
(105 x 68 m) at PITCH_S; the goals are full size (2.44 m high: taller than the people, rig.HEIGHT).  Coordinates are
the world's (x east, z south); the long side of the pitch runs north-south.  No other module of the game is imported
here (world.py takes everything from this one).
"""

import math

FX, FZ = -104.0, -6.0                         # the centre spot
PITCH_S = 0.4                                 # the pitch: a real one at this scale
PL, PW = 105.0 * PITCH_S, 68.0 * PITCH_S      # 42.0 m long (north-south), 27.2 m wide
LANES, LANE_W = 6, 0.9
R_IN, STRAIGHT = 15.5, 16.0                   # radius of the bends (inside edge of lane 1); half the length of a straight
R_OUT = R_IN + LANES * LANE_W                 # 20.9
END = STRAIGHT + R_OUT                        # 36.9: from the centre spot to the outside of a bend
EXT = 6.0                                     # the east straight runs on this far past the south bend
GAP = 1.2                                     # from the track to the front row of a stand
GOAL_W, GOAL_H, GOAL_D = 6.6, 2.44, 1.8          # (a real goal: 7.32 x 2.44 m - a little narrower, for the scaled pitch)

TRACK_COL, INFIELD_COL, APRON_COL = "#c0603e", "#4f9a4a", "#b85a3c"
GRASS_A, GRASS_B, LINE_COL = "#5aae55", "#4c9c48", "#f4f4f4"
METAL, METAL2, FRAME = "#e2e6ea", "#c8ced4", "#9aa2ac"


def W(x, z):
    """Field coordinates (from the centre spot) -> world."""
    return (FX + x, FZ + z)


def _arc(cx, cz, r, a0, a1, n):
    return [W(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def stadium(r, n=24):
    """The outline at distance r from the track's middle line of bends (two half circles joined by the straights):
    a convex polygon, wound like the lakes' ellipses."""
    return _arc(0.0, STRAIGHT, r, 0.0, math.pi, n) + _arc(0.0, -STRAIGHT, r, math.pi, 2 * math.pi, n)


# ---------- what is painted on the ground: (polygon, colour, layer) - layer 0 lowest ----------
def _ground():
    out = [(stadium(R_OUT), TRACK_COL, 0),
           ([W(R_IN, STRAIGHT), W(R_OUT, STRAIGHT), W(R_OUT, END + EXT), W(R_IN, END + EXT)], TRACK_COL, 0),
           (stadium(R_IN), INFIELD_COL, 1)]
    n = 12                                                     # the pitch, mown in stripes
    for k in range(n):
        z0, z1 = -PL / 2 + PL * k / n, -PL / 2 + PL * (k + 1) / n
        out.append(([W(-PW / 2, z0), W(PW / 2, z0), W(PW / 2, z1), W(-PW / 2, z1)], GRASS_A if k % 2 else GRASS_B, 2))
    z0 = PL / 2 + GOAL_D + 0.4                                 # the red apron in the south bend, behind the goal
    b = math.asin((z0 - STRAIGHT) / R_IN)
    out.append((_arc(0.0, STRAIGHT, R_IN, b, math.pi - b, 20), APRON_COL, 2))
    return out


def _lines():
    """The white lines: [(polyline in world coordinates, width)]."""
    out = []
    hl, hw = PL / 2, PW / 2

    def seg(a, b, w=0.1):
        out.append(([W(*a), W(*b)], w))
    for a, b in (((-hw, -hl), (hw, -hl)), ((-hw, hl), (hw, hl)), ((-hw, -hl), (-hw, hl)), ((hw, -hl), (hw, hl)),
                 ((-hw, 0.0), (hw, 0.0))):
        seg(a, b)                                              # touchlines, goal lines, the halfway line
    r = 9.15 * PITCH_S
    out.append((_arc(0.0, 0.0, r, 0.0, 2 * math.pi, 40), 0.1))   # the centre circle and spot
    seg((-0.13, 0.0), (0.13, 0.0), 0.26)
    pa_d, pa_w, ga_d, ga_w, spot = 16.5 * PITCH_S, 20.16 * PITCH_S, 5.5 * PITCH_S, 9.16 * PITCH_S, 11.0 * PITCH_S
    for s in (-1, 1):
        g = s * hl
        for d, w in ((pa_d, pa_w), (ga_d, ga_w)):              # the penalty area, the goal area
            f = g - s * d
            seg((-w, g), (-w, f))
            seg((w, g), (w, f))
            seg((-w, f), (w, f))
        sp = g - s * spot                                      # the penalty spot, and its arc outside the area
        seg((-0.12, sp), (0.12, sp), 0.24)
        b = math.asin((pa_d - spot) / r)                       # (where the arc meets the front of the area)
        out.append((_arc(0.0, sp, r, -math.pi + b, -b, 14) if s > 0 else _arc(0.0, sp, r, b, math.pi - b, 14), 0.1))
    for sx, sz, a0 in ((1, 1, math.pi), (-1, 1, 1.5 * math.pi), (1, -1, 0.5 * math.pi), (-1, -1, 0.0)):
        out.append((_arc(sx * hw, sz * hl, 1.0 * PITCH_S, a0, a0 + 0.5 * math.pi, 6), 0.08))     # corner arcs
    for i in range(LANES + 1):                                 # the lanes
        rr = R_IN + i * LANE_W
        for sx in (-1, 1):
            seg((sx * rr, -STRAIGHT), (sx * rr, STRAIGHT), 0.07)
        out.append((_arc(0.0, STRAIGHT, rr, 0.0, math.pi, 24), 0.07))
        out.append((_arc(0.0, -STRAIGHT, rr, math.pi, 2 * math.pi, 24), 0.07))
        seg((rr, STRAIGHT), (rr, END + EXT), 0.07)             # (the east straight, on past the bend)
    seg((R_IN, -STRAIGHT), (R_OUT, -STRAIGHT), 0.25)           # the finish line
    seg((R_IN, END + EXT - 0.5), (R_OUT, END + EXT - 0.5), 0.12)   # the start of the 100 m
    seg((R_IN, 0.0), (R_OUT, 0.0), 0.12)                       # where you start your laps (by the way in: SPOTS)
    return out


# ---------- what stands on the field: boxes (x, z, w, d, h, y0, colour) in world coordinates ----------
BOXES, SOLID_R, SOLID_C = [], [], []


def _local_box(f, out, u, v, lu, lv, h, y0, col):
    """A box in a stand's own coordinates: u along it, v away from the pitch (f = (front x, front z, out x, out z))."""
    fx, fz, ox, oz = f
    x, z = fx + u * abs(oz) + v * ox, fz + u * abs(ox) + v * oz
    w, d = (lv, lu) if ox else (lu, lv)
    out.append((x, z, w, d, h, y0, col))


def _bleachers(front, length):
    """A block of white metal bleachers: three rows of seats rising away from the pitch, footboards, a rail at the back."""
    for i in range(3):
        _local_box(front, BOXES, 0.0, 0.35 + 0.7 * i, length, 0.34, 0.06, 0.40 + 0.38 * i, METAL)
        if i:
            _local_box(front, BOXES, 0.0, 0.7 * i, length, 0.3, 0.05, 0.38 * i - 0.12, METAL2)
        for u in (-length / 2 + 0.15, 0.0, length / 2 - 0.15):
            _local_box(front, BOXES, u, 0.35 + 0.7 * i, 0.06, 0.06, 0.40 + 0.38 * i, 0.0, FRAME)
    for u in (-length / 2 + 0.15, length / 2 - 0.15):
        _local_box(front, BOXES, u, 2.15, 0.06, 0.06, 1.65, 0.0, FRAME)
    _local_box(front, BOXES, 0.0, 2.15, length, 0.05, 0.05, 1.6, FRAME)
    _solid(front, length, 2.25)


def _grandstand(front, length):
    """The covered grandstand: four concrete tiers with blue seats, a back wall, a roof on posts."""
    for i in range(4):
        _local_box(front, BOXES, 0.0, i + 0.5, length, 1.0, 0.45 * (i + 1), 0.0, "#a8b0b8")
        _local_box(front, BOXES, 0.0, i + 0.3, length, 0.42, 0.12, 0.45 * (i + 1), "#2f6aa8")
    _local_box(front, BOXES, 0.0, 4.1, length, 0.2, 2.6, 0.0, "#8a929e")
    for k in range(5):
        _local_box(front, BOXES, -length / 2 + k * length / 4, 4.1, 0.22, 0.22, 4.5, 0.0, FRAME)
    _local_box(front, BOXES, 0.0, 1.95, length + 1.0, 4.7, 0.15, 4.5, "#3f6a96")
    _local_box(front, BOXES, 0.0, -0.4, length + 1.02, 0.06, 0.46, 4.2, "#e8ecf0")     # (its edge, a little proud of it)
    _solid(front, length, 4.2)


def _solid(front, length, depth):
    fx, fz, ox, oz = front
    a = (fx + (-length / 2) * abs(oz), fz + (-length / 2) * abs(ox))
    b = (fx + (length / 2) * abs(oz) + depth * ox, fz + (length / 2) * abs(ox) + depth * oz)
    SOLID_R.append((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])))


def _build():
    # the west grandstand, along the west straight
    _grandstand((FX - R_OUT - GAP, FZ, -1, 0), 2 * STRAIGHT)
    # white bleachers: on the east side (with the entrance in the middle), behind the north and the south bends
    for zc in (-12.5, -6.0, 6.0, 12.5):
        x, z = W(R_OUT + GAP, zc)
        _bleachers((x, z, 1, 0), 5.5)
    for xc in (-6.5, 0.0, 6.5):
        x, z = W(xc, -END - GAP)
        _bleachers((x, z, 0, -1), 5.5)
    for xc in (-9.0, -2.5, 4.0):
        x, z = W(xc, END + GAP)
        _bleachers((x, z, 0, 1), 5.5)
    # the goals: white posts and crossbar, the net as a mesh of thin strings (you see through it)
    hl, net, t = PL / 2, "#e6e9ec", 0.025
    nh = GOAL_H * 0.85                                         # (the net's top: a little below the crossbar, at the back)
    for s in (-1, 1):
        for sx in (-1, 1):
            BOXES.append((*W(sx * GOAL_W / 2, s * hl), 0.1, 0.1, GOAL_H, 0.0, LINE_COL))
        BOXES.append((*W(0.0, s * hl), GOAL_W + 0.1, 0.1, 0.1, GOAL_H - 0.1, LINE_COL))
        zb = s * (hl + GOAL_D)                                 # the back of the net
        for k in range(11):                                    # the back: up and across
            BOXES.append((*W(-GOAL_W / 2 + k * GOAL_W / 10, zb), t, t, nh, 0.0, net))
        for k in range(5):
            BOXES.append((*W(0.0, zb), GOAL_W, t, t, k * nh / 4 - (t if k == 4 else 0.0), net))
        for sx in (-1, 1):                                     # the sides
            for k in range(1, 4):
                BOXES.append((*W(sx * GOAL_W / 2, s * (hl + k * GOAL_D / 3)), t, t, nh, 0.0, net))
            for k in range(1, 5):
                BOXES.append((*W(sx * GOAL_W / 2, s * (hl + GOAL_D / 2)), t, GOAL_D, t, k * nh / 4 - (t if k == 4 else 0.0), net))
        for k in range(1, 4):                                  # the roof of the net
            BOXES.append((*W(0.0, s * (hl + k * GOAL_D / 3)), GOAL_W, t, t, nh - t, net))
        for k in range(11):
            BOXES.append((*W(-GOAL_W / 2 + k * GOAL_W / 10, s * (hl + GOAL_D / 2)), t, GOAL_D, t, nh - t, net))
        a, b = W(-GOAL_W / 2 - 0.05, s * hl), W(GOAL_W / 2 + 0.05, s * (hl + GOAL_D))
        SOLID_R.append((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])))
    for sx in (-1, 1):                                         # corner flags
        for sz in (-1, 1):
            BOXES.append((*W(sx * PW / 2, sz * hl), 0.04, 0.04, 1.0, 0.0, LINE_COL))
            BOXES.append((*W(sx * PW / 2, sz * hl + 0.13 * sz), 0.02, 0.26, 0.18, 0.8, "#e0c040"))
    # floodlights at the four corners
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = W(sx * (R_OUT + 3.6), sz * (STRAIGHT + 8.0))
            BOXES.append((x, z, 0.3, 0.3, 10.0, 0.0, FRAME))
            BOXES.append((x, z, 1.0, 1.0, 0.9, 10.0, "#e8ecf0"))
            SOLID_C.append((x, z, 0.3))
    # the scoreboard, behind the north stand
    x, z = W(0.0, -END - GAP - 3.2)
    for sx in (-2.6, 2.6):
        BOXES.append((x + sx, z, 0.2, 0.2, 2.4, 0.0, FRAME))
        SOLID_C.append((x + sx, z, 0.2))
    BOXES.append((x, z, 6.6, 0.3, 2.4, 2.4, "#1c1c24"))
    for sx in (-1.4, 1.4):
        BOXES.append((x + sx, z + 0.17, 1.6, 0.05, 0.9, 3.1, "#e8742a"))


_build()
GROUND, LINES = _ground(), _lines()


def _extent():
    xs = [b[0] - b[2] / 2 for b in BOXES] + [b[0] + b[2] / 2 for b in BOXES]
    zs = [b[1] - b[3] / 2 for b in BOXES] + [b[1] + b[3] / 2 for b in BOXES]
    for poly, _c, _l in GROUND:
        xs += [p[0] for p in poly]
        zs += [p[1] for p in poly]
    return (min(xs), min(zs), max(xs), max(zs))


RECT = _extent()                                              # (x0, z0, x1, z1): all of it, stands and floodlights too
DOOR = (FX + R_OUT + GAP + 2.25 + 1.6, FZ)                   # the way in: the gap in the middle of the east bleachers
PATH = (FX + R_OUT - 0.2, FZ - 1.2, DOOR[0], FZ + 1.2)        # a paved path from there to the track


# where you play (the E key): (x, z, reach, prompt, action tags) - laps at the line across the track by the way in,
# football in the centre circle, penalties at the north goal's penalty spot (the actions: Sim.actions_ex of place
# "grass", data.SPORTS; nthu/penalty.py).  A ball to kick about lies on the pitch too (nthu/fieldball.py).
SPOTS = [(FX + R_IN + 2.7, FZ, 3.0, "sp_run", ("field_run",)),
         (FX, FZ, 9.15 * PITCH_S + 0.4, "sp_ball", ("field_ball",)),
         (FX, FZ - PL / 2 + 11.0 * PITCH_S, 1.8, "sp_pen", ("field_pen",))]
LAP_R = R_IN + 0.45                           # the middle of lane 1
LAP = 4 * STRAIGHT + 2 * math.pi * LAP_R      # one lap of it (~164 m)


def lane_point(s, r=LAP_R):
    """The point s metres round the track at r from the middle line of the bends, run anticlockwise as in a race (from
    the south end of the east straight, northwards), and the way the runner faces: (x, z, heading)."""
    s %= 4 * STRAIGHT + 2 * math.pi * r
    if s < 2 * STRAIGHT:                                       # the east straight, northwards
        return FX + r, FZ + STRAIGHT - s, math.pi
    s -= 2 * STRAIGHT
    if s < math.pi * r:                                        # the north bend
        a = -s / r
        return FX + r * math.cos(a), FZ - STRAIGHT + r * math.sin(a), math.pi - a
    s -= math.pi * r
    if s < 2 * STRAIGHT:                                       # the west straight, southwards
        return FX - r, FZ - STRAIGHT + s, 0.0
    s -= 2 * STRAIGHT
    a = math.pi - s / r                                        # the south bend
    return FX + r * math.cos(a), FZ + STRAIGHT + r * math.sin(a), math.pi - a


def lane_s(x, z, r=LAP_R):
    """Where round the lane (lane_point's s) the nearest point to (x, z) is."""
    n = 240
    return min((i * LAP / n for i in range(n)), key=lambda s: (lane_point(s, r)[0] - x) ** 2 + (lane_point(s, r)[1] - z) ** 2)


def on_track(x, z):
    """Is (x, z) on the running track or inside it (the pitch, the apron) - where running counts for PE?"""
    lx, lz = x - FX, z - FZ
    cz = max(-STRAIGHT, min(STRAIGHT, lz))
    if math.hypot(lx, lz - cz) <= R_OUT + 0.5:
        return True
    return R_IN - 0.5 <= lx <= R_OUT + 0.5 and STRAIGHT <= lz <= END + EXT + 0.5

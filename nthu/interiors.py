"""Building interiors (rooms, furniture, spots where you can act)."""

import math

from .world import HAIRS, NPC_PANTS, NPC_SHIRTS


# ====================== BUILDING INTERIORS ======================
# Every place you can enter is a room in its own local coordinates: x in [-w/2, w/2], z in [-d/2, d/2], the door is in
# the middle of the south wall (z = +d/2).  Furniture = boxes (x, z, w, d, h, colour, y0, solid).
IN_H = 3.4                                   # ceiling height


def _bx(x, z, w, d, h, col, y0=0.0, solid=True):
    return (x, z, w, d, h, col, y0, solid)


STEEL, IRON, RED = "#cdd0d7", "#3c3c42", "#c83732"               # (weights: their bars, collars, plates)


def dumbbell(head=0.12, thick=0.042):
    """A dumbbell as round bars along its own axis [(from, to, how big across, colour)], 0 = the middle of its grip: the
    bar, a collar and a weight (head across, thick) at each end - the bar's free part is just wider than a hand.  The
    one of this size is in your hands in the fitness room (activities.pose_lift)."""
    end = 0.084 + thick
    out = [(-end - 0.004, end + 0.004, 0.028, STEEL)]
    for s in (-1, 1):
        out += [(s * 0.0635, s * 0.084, 0.75 * head, IRON), (s * 0.084, s * end, head, RED)]
    return out


def _table(x, z, w=1.6, d=0.9, top="#9a6a3c", h=0.74):
    return [_bx(x, z, w, d, 0.07, top, h - 0.07), _bx(x, z, 0.26, 0.26, h - 0.07, "#4a4a52", 0.0, False)]


def _stool(x, z, col="#7a5a3a"):
    return [_bx(x, z, 0.42, 0.42, 0.5, col)]


def _counter(x, z, w, d=1.0, h=1.0, body="#b88a56", top="#efe4cf"):
    return [_bx(x, z, w, d, h, body), _bx(x, z, w + 0.06, d + 0.06, 0.06, top, h, False)]


def _shelf(x, z, w, d, h=1.9, body="#6a4b30", goods=("#d9534f", "#4f86e0", "#e0b44f", "#59b36b")):
    out = [_bx(x, z, w, d, h, body)]
    for i in range(4):                                         # coloured bands = goods on the shelves
        out.append(_bx(x, z, w + 0.05, d + 0.05, 0.26, goods[i % len(goods)], 0.28 + i * 0.44, False))
    return out


def _rug(x, z, w, d, col):
    return [_bx(x, z, w, d, 0.015, col, 0.0, False)]


def _computer(x, z, y=1.11):
    """A clerk's computer on a counter top (y high): the screen faces north (the clerk), its back the customers; the
    keyboard in front of it, on the clerk's side."""
    dark = "#2a2c30"
    return [_bx(x, z, 0.24, 0.18, 0.015, dark, y, False), _bx(x, z, 0.06, 0.05, 0.1, dark, y, False),        # foot, neck
            _bx(x, z, 0.58, 0.05, 0.36, dark, y + 0.08, False),                                                # the monitor
            _bx(x, z - 0.03, 0.52, 0.01, 0.3, "#8ec0ea", y + 0.11, False),                                     # its screen
            _bx(x, z - 0.24, 0.46, 0.15, 0.02, "#3a3c42", y, False)]                                           # the keyboard


SEAT_W = 0.56                                   # a waiting chair: the width of one seat, with its arm rest


def _waiting_row(x, z, n, seat="#3f6fae", metal="#a4a9b0"):
    """A row of n linked waiting chairs facing north: moulded seats and backs on a steel beam, a leg at each end, arm
    rests between the seats.  (Lower than the 0.4 m that makes an item solid: the room gets its footprint as a
    block - _mk.)"""
    ln = n * SEAT_W
    it = [_bx(x, z, ln - 0.1, 0.08, 0.05, metal, 0.3, False)]                                  # the beam
    for s in (-1, 1):
        lx = x + s * (ln / 2 - 0.2)
        it += [_bx(lx, z, 0.07, 0.07, 0.3, metal, 0.0, False), _bx(lx, z, 0.08, 0.5, 0.03, metal, 0.0, False)]   # a leg, its foot
    for i in range(n):
        sx = x - ln / 2 + SEAT_W * (i + 0.5)
        it += [_bx(sx, z - 0.03, 0.5, 0.44, 0.05, seat, 0.38, False),                         # the seat (top 0.43 m: people.SEAT_H)
               _bx(sx, z + 0.22, 0.5, 0.05, 0.44, seat, 0.46, False)]                         # its back
    for i in range(n + 1):
        ax = x - ln / 2 + SEAT_W * i
        it += [_bx(ax, z - 0.06, 0.04, 0.36, 0.03, "#2e3034", 0.63, False),                   # an arm rest
               _bx(ax, z - 0.2, 0.03, 0.03, 0.2, metal, 0.43, False)]                          # ... on its post
    return it


def _dining(xs, zs, stool_dz=0.72, top="#9a6a3c", seat="#7a5a3a"):
    """Tables on a grid, two stools beside each.  Returns (items, stool positions)."""
    items, stools = [], []
    for z in zs:
        for x in xs:
            items += _table(x, z, 1.6, 0.9, top)
            for dz in (-stool_dz, stool_dz):
                items += _stool(x, z + dz, seat)
                stools.append((x, z + dz, 0.0 if dz < 0 else math.pi))      # facing the table
    return items, stools


def _long_tables(xs, zs, n=3, top="#e3cfa6", seat="#f08a24", stool_dz=0.72):
    """A food court's long tables on a grid (along x), n stools on each side of each.  Their legs, at the very ends,
    are solid: nobody walks in under one.  Returns (items, stool positions)."""
    items, stools = [], []
    for z in zs:
        for x in xs:
            items.append(_bx(x, z, float(n), 0.9, 0.07, top, 0.67))
            items += [_bx(x + s * (n / 2 - 0.12), z, 0.1, 0.6, 0.67, "#9a9ca4") for s in (-1, 1)]
            for i in range(n):
                sx = x + i - (n - 1) / 2
                for dz in (-stool_dz, stool_dz):
                    items += _stool(sx, z + dz, seat)
                    stools.append((sx, z + dz, 0.0 if dz < 0 else math.pi))
    return items, stools


def _desks(xs, zs, col="#b9966a"):
    """School desks with a stool each (the stool is behind the desk, i.e. towards the door)."""
    items, stools = [], []
    for z in zs:
        for x in xs:
            items += [_bx(x, z, 1.3, 0.6, 0.06, col, 0.69), _bx(x, z, 0.12, 0.12, 0.69, "#55555e", 0.0, False)]
            items += _stool(x, z + 0.75)
            stools.append((x, z + 0.75, math.pi))
    return items, stools


def _npcs(stools, picks):
    out = []
    for n, i in enumerate(picks):
        if i >= len(stools):
            continue
        x, z, head = stools[i]
        out.append((x, z, head, NPC_SHIRTS[(n * 3 + i) % len(NPC_SHIRTS)], NPC_PANTS[(n + i) % len(NPC_PANTS)],
                    HAIRS[(n + 2 * i) % len(HAIRS)], True))
    return out


def _standing(x, z, head, shirt="#e8e8e8", pants="#3b3b3b", hair="#111111"):
    return (x, z, head, shirt, pants, hair, False)


def _mk(w, d, floor, wall, items, spots, npcs=(), panels=(), windows=True, ceil="#f1efe8", trim="#6b5a4a", bed=None,
        door=True, stairs=None, stages=None, signs=(), label=None, shutters=(), owners=None, staff=(), mirrors=(), behind=(),
        beds=(), blocks=(), tiles=None, h=IN_H, gable=None, wins=None, art=(), floor_art=(), glows=(), ceil_art=(), lamps=True, rails=(),
        rods=(), away=None, bed_w=None, bed_y=0.0):
    """spots = [(x, z, reach, prompt, action tags[, place])]: where you press the E key; the actions are those of the
    room's building, or of `place` - a shop inside it (data.SHOPS: the 7-Eleven counter in XCB).
    bed = (x, z) of the bed you lie in (head towards the north wall), if the room has one; beds = [(x, z, colour of the
    blanket)]: all the beds (_bed) - solid, though their frames are lower than the 0.4 m that makes an item solid.
    The floors of a building with several (FLOORS) also have: door = False above the ground floor (no way out but the
    stairs), stairs = (x, z, reach) where you take the stairs, label = the string key of the floor's name.
    stages = {scene kind: (x, z, heading)}: where you stand for that scene (activities.build_stage).
    signs = [(wall, u, y, text, size[, colour[, off[, bold]]])]: words on a wall (u = along the wall, as for the
    posters; off = how far out from the wall, for words on something standing in the room; bold: in the bold font with
    Chinese characters - always so for words with any, which are left out on a computer without one).
    shutters = [(place, boxes)]: drawn only while the counters of that place are shut (Sim.shut_why); owners = the
    place of each of the npcs, who are not there while it is shut (None: always there); staff = rectangles (x0, z0,
    x1, z1) behind the counters, where only the staff go.
    mirrors = [(x, y, z, nx, nz, w, h)]: glass (its middle, the way it faces, its size) that shows the room (nthu3d/mirror.py);
    behind = more items: what a mirror hangs on, which its own camera - looking out of the glass - must not see.
    blocks = more rectangles (x0, z0, x1, z1) nobody walks through: low furniture that the 0.4 m rule leaves out (the
    waiting chairs); tiles = how big the floor tiles are (m), drawn with grout lines (None: big checkered tiles).
    h = how high the walls are; gable = the ridge of a ceiling that rises from them (north - south, as a church's);
    wins = the windows [(wall, u, y0, w, h)] (None: where they fit, if `windows`); art = flat shapes on the walls
    [(wall, [(u, y) ...], colour, off)] and floor_art on the floor [([(x, z) ...], colour, y)] - convex, drawn in turn;
    ceil_art: the same on the ceiling [([(x, z) ...], colour, how far under it)] (the Student Union's coffers);
    lamps = the usual lamps on the ceiling (False: the room has its own, as glows / ceil_art); rails = thin bars from
    point to point [((x, y, z), (x, y, z), thick, colour)] - sloping ones too (a stair's railing), never solid;
    glows = boxes that shine (lamps), as the items but never solid; rods = round bars, as the rails (the weights of the
    fitness room); away = {scene kind: rods} that are not there while that scene plays: you have them in your hands.
    bed_w, bed_y = how wide the beds are (None: BED_W) and how high they stand (a loft bed over a desk: what stands under
    it is solid, the bed itself not)."""
    bw = BED_W if bed_w is None else bed_w
    return dict(w=w, d=d, floor=floor, wall=wall, items=list(items), spots=list(spots), npcs=list(npcs),
                panels=list(panels), windows=windows, ceil=ceil, trim=trim, bed=bed, door=door, stairs=stairs,
                stages=dict(stages or {}), signs=list(signs), label=label, mirrors=list(mirrors), behind=list(behind), beds=list(beds),
                tiles=tiles, h=h, gable=gable, wins=None if wins is None else list(wins), art=list(art),
                floor_art=list(floor_art), glows=list(glows), ceil_art=list(ceil_art), lamps=lamps, rails=list(rails),
                rods=list(rods), away=dict(away or {}),
                bed_w=bw, bed_y=bed_y,
                shutters=[(p, list(b)) for p, b in shutters], owners=list(owners or [None] * len(npcs)),
                solids=[(it[0] - it[2] / 2, it[1] - it[3] / 2, it[0] + it[2] / 2, it[1] + it[3] / 2)
                        for it in list(items) + list(behind) if it[7] and it[4] > 0.4] + list(staff) +
                       [(x - bw / 2, z - 0.3 - BED_L / 2, x + bw / 2, z - 0.3 + BED_L / 2) for x, z, _c in beds if bed_y < 0.5] +
                       list(blocks))


BED_Z = -2.7                                    # the `bed` point of a bed (its middle, 0.3 m down from the mattress's)
BED_W, BED_L = 1.7, 2.5                         # a bed's frame (m)


def _bed(x, frame, sheet, board):
    """A bed with its head at the north wall: frame, mattress, headboard (the pillow and the blanket: nthu3d/bed.py)."""
    return [_bx(x, BED_Z - 0.3, BED_W, BED_L, 0.28, frame), _bx(x, BED_Z - 0.3, BED_W - 0.04, BED_L - 0.04, 0.22, sheet, 0.28),
            _bx(x, -4.2, BED_W + 0.1, 0.14, 1.2, board)]


LOFT_Y, LOFT_W, LOFT_L = 1.45, 1.0, 2.5         # Hsin Dorm's loft beds: how high one stands (its mattress's top 0.5 m higher), how
#                                                 wide and long it is
DORM_W, DORM_D = 5.6, 7.0
DESK_D, SEAT_V = 0.75, 0.8                      # the desk under a loft, along the side wall: how deep; where the chair is (from the end wall)


def _du(s, u):
    """x of a point u metres from a Hsin Dorm room's side wall (s = -1: the west wall, 1: the east one)."""
    return s * (DORM_W / 2 - u)


DORM_BED = (_du(-1, 0.05 + LOFT_W / 2), -DORM_D / 2 + 0.05 + LOFT_L / 2 + 0.3)   # your bed's `bed` point: the loft by the west wall, head north
DORM_KEYS = (_du(-1, 0.05 + DESK_D - 0.12), -DORM_D / 2 + SEAT_V)   # the keyboard on your desk (where your hands go to type:
DORM_KEYS_D = 0.22                              # nthu/activities.py) and how deep it is (your notebook lies beyond it)
DORM_MONITOR = (_du(-1, 0.17), -DORM_D / 2 + SEAT_V, 0.56, 0.82, 0.31, math.pi / 2)   # its screen: the middle of its front,
#                                                 how wide, its bottom, how high, the way it faces (east: nthu3d/people.monitor)


STEP_V = (2.05, 2.5)                    # the steps up to a loft bed: from the wardrobe to the foot post (v, _loft_unit)
STEP_CAB, STEP_RISE, STEP_DEEP = 0.43, 0.33, 0.2


def _loft_steps(x, z, top, wood, wood_d):
    """The steps up to a loft bed, after the photo: a stair cabinet between the wardrobe and the foot post, as deep as
    the wardrobe.  A closed box at the bottom is the first step; above it three open treads - light boards between a
    side panel against the wall and one on the room side whose top runs down from the wardrobe to the foot of the bed
    under the front edges of the treads (in thin slices: a slope out of boxes).  You climb towards the wardrobe.
    x(u), z(v): _loft_unit's metres from the side wall / the end wall -> the room's."""
    v0, v1 = STEP_V
    tread = "#dccfb6"
    out = [_bx(x(0.35), z((v0 + v1) / 2), 0.6, v1 - v0, STEP_CAB - 0.03, wood),                  # the box ...
           _bx(x(0.35), z((v0 + v1) / 2 + 0.015), 0.62, v1 - v0 + 0.03, 0.03, tread, STEP_CAB - 0.03, False),   # ... its top
           _bx(x(0.06), z((v0 + v1) / 2), 0.02, v1 - v0, top - STEP_CAB, wood, STEP_CAB, False)]  # the panel by the wall
    slope = (top - STEP_CAB) / (v1 - v0)                       # (how fast the front edges of the treads rise)

    def nose(y):                                               # (v of the front edge of a tread whose top is at y)
        return v1 - (y - STEP_CAB) / slope
    for i in range(1, 4):                                      # the treads
        y = STEP_CAB + STEP_RISE * i
        f = nose(y)
        b = max(v0, f - STEP_DEEP)
        out.append(_bx(x(0.35), z((f + b) / 2), 0.56, f - b, 0.03, tread, y - 0.03, False))
        out.append(_bx(x(0.35), z(f - 0.012), 0.56, 0.024, 0.05, wood_d, y - 0.08, False))     # (its nosing)
    n = 15                                                     # the panel on the room side, its top 0.12 under the
    for k in range(n):                                         # treads' front edges
        a, b = v1 - (v1 - v0) * k / n, v1 - (v1 - v0) * (k + 1) / n
        h = STEP_CAB + slope * (v1 - (a + b) / 2) - 0.12 - STEP_CAB
        if h > 0.01:
            out.append(_bx(x(0.64), z((a + b) / 2), 0.02, a - b, h, wood, STEP_CAB, False))
    return out


def _loft_unit(s, north, sheet, mine=False):
    """One student's corner of a Hsin Dorm room, after the photos: a loft bed along the side wall (s = -1 west, 1 east)
    over - from the end wall (north or south) on - a desk facing the wall with two shelves over it and a drawer unit
    under it, a wardrobe that opens to the room, and the wooden steps up to the bed (the rail is open over them).
    Light oak, white metal posts and rails.  Returns (items, the rectangle nobody walks into, the chair (x, z, heading))."""
    wood, wood_d, white = "#cbbba3", "#b3a289", "#ecece8"
    D, top = DORM_D / 2, LOFT_Y + 0.22                          # (the underside of the loft)
    f = -1.0 if north else 1.0                                  # (towards the end wall)

    def z(v):                                                   # (z of a point v metres from the end wall)
        return f * (D - v)

    def x(u):
        return _du(s, u)

    it = []
    # the desk: its top, its side by the wardrobe, the drawer unit under it by the end wall
    it += [_bx(x(0.05 + DESK_D / 2), z(0.65), DESK_D, 1.2, 0.05, wood, 0.71), _bx(x(0.05 + DESK_D / 2), z(1.23), DESK_D, 0.04, 0.71, wood_d),
           _bx(x(0.3), z(0.28), 0.5, 0.4, 0.62, "#e2ded3")]
    it += [_bx(x(0.552), z(0.28), 0.004, 0.32, 0.012, "#a9a59a", y, False) for y in (0.2, 0.42)]     # (its drawers)
    # the shelves over it: the back, the sides, two shelves, a divider; books; a lamp under the lower shelf
    it += [_bx(x(0.06), z(0.65), 0.02, 1.2, top - 0.76, wood, 0.76, False)]
    it += [_bx(x(0.2), z(v), 0.3, 0.025, top - 0.76, wood, 0.76, False) for v in (0.07, 1.23)]
    it += [_bx(x(0.2), z(0.65), 0.3, 1.2, 0.025, wood, y, False) for y in (1.2, 1.43)]
    it += [_bx(x(0.2), z(0.75), 0.3, 0.02, top - 1.2, wood, 1.2, False)]
    for i, (col, hb) in enumerate((("#a83a3a", 0.19), ("#3a5aa8", 0.17), ("#c9a43a", 0.18), ("#3a8a5a", 0.15),
                                   ("#6a4a8a", 0.18), ("#e0e0d8", 0.16))):
        it.append(_bx(x(0.2), z(0.12 + 0.05 * i), 0.2, 0.042, hb, col, 1.455 if i > 2 else 1.225, False))
    glow = _bx(x(0.3), z(0.65), 0.06, 0.9, 0.02, "#fbf8ea", 1.18, False)
    # the chair, facing the wall
    cz = z(SEAT_V)
    it += [_bx(x(1.1), cz, 0.42, 0.42, 0.5, "#8aa0b0"), _bx(x(1.3), cz, 0.04, 0.42, 0.42, "#8aa0b0", 0.52, False)]
    if not mine:                                                # (a laptop on a room-mate's desk)
        it += [_bx(x(0.5), cz, 0.24, 0.34, 0.02, "#3a3c42", 0.76, False), _bx(x(0.38), cz, 0.02, 0.34, 0.22, "#2c2e34", 0.78, False)]
    # the wardrobe, its two doors to the room
    it += [_bx(x(0.35), z(1.65), 0.6, 0.8, top - 0.02, wood), _bx(x(0.652), z(1.65), 0.004, 0.012, top - 0.12, "#9a8a72", 0.05, False)]
    it += [_bx(x(0.665), z(1.65 + dv), 0.02, 0.02, 0.18, "#d8d8d4", 0.7, False) for dv in (-0.05, 0.05)]
    it += _loft_steps(x, z, top, wood, wood_d)
    # the loft: its board, the mattress, the side of its frame, the posts and the rails
    mx, bz = x(0.05 + LOFT_W / 2), z(0.05 + LOFT_L / 2)
    it += [_bx(mx, bz, LOFT_W, LOFT_L, 0.06, wood, top, False), _bx(x(1.038), bz, 0.03, LOFT_L + 0.006, 0.2, wood_d, LOFT_Y + 0.1, False)]
    if mine:
        it.append(_bx(mx, bz, LOFT_W - 0.04, LOFT_L - 0.04, 0.22, sheet, LOFT_Y + 0.28, False))   # (the blanket: nthu3d/bed.py)
    else:                                                       # (a made bed: the mattress, a folded quilt, a pillow)
        it += [_bx(mx, bz, LOFT_W - 0.04, LOFT_L - 0.04, 0.2, "#e6e8ee", LOFT_Y + 0.28, False),
               _bx(mx, z(LOFT_L - 0.7), LOFT_W - 0.12, 0.6, 0.12, sheet, LOFT_Y + 0.48, False),
               _bx(mx, z(0.4), 0.55, 0.35, 0.12, "#f4f4f6", LOFT_Y + 0.48, False)]
    for v in (0.08, LOFT_L + 0.02):
        it.append(_bx(x(1.04), z(v), 0.05, 0.05, LOFT_Y + 0.86, white))     # (a little further out than the blanket hangs)
    it += [_bx(x(1.03), z(0.6), 0.04, 1.1, 0.04, white, LOFT_Y + 0.8, False),       # (along the room: open over the steps)
           _bx(x(1.03), z(1.15), 0.04, 0.04, 0.58, white, LOFT_Y + 0.24, False),
           _bx(mx, z(LOFT_L + 0.02), LOFT_W, 0.04, 0.04, white, LOFT_Y + 0.8, False)]   # (across its foot)
    x0, x1 = sorted((x(0.0), x(1.06)))
    z0, z1 = sorted((z(0.0), z(LOFT_L + 0.06)))
    return it, (x0, z0, x1, z1), (x(1.1), cz, s * math.pi / 2), glow


def _interior_dorm():
    """Your room in Hsin Dorm, after the photos: four students, a loft bed in each corner over a desk, a wardrobe and
    the steps up; a white tiled floor, white walls, the window at the far end with its air conditioner over it."""
    w, d = DORM_W, DORM_D
    it, blocks, chairs, glows = [], [], [], []
    for s, north, sheet, mine in ((-1, True, "#dfe4ec", True), (1, True, "#7a9ac4", False), (-1, False, "#c48a7a", False),
                                  (1, False, "#8ab48a", False)):
        a, b, c, g = _loft_unit(s, north, sheet, mine)
        it += a
        blocks.append(b)
        chairs.append(c)
        glows.append(g)
    mx, mz = DORM_MONITOR[0], DORM_MONITOR[1]                   # your computer's screen (facing east) and keyboard
    it += [_bx(mx - 0.06, mz, 0.12, 0.22, 0.012, "#2a2c30", 0.76, False), _bx(mx - 0.06, mz, 0.03, 0.05, 0.1, "#2a2c30", 0.76, False),
           _bx(mx - 0.025, mz, 0.04, 0.6, 0.35, "#1c1c24", 0.80, False),
           _bx(*DORM_KEYS, DORM_KEYS_D, 0.46, 0.03, "#2c2c34", 0.76, False)]
    it += [_bx(0.0, -d / 2 + 0.13, 0.95, 0.24, 0.3, "#f4f4f1", 2.62, False),                  # the air conditioner
           _bx(0.0, -d / 2 + 0.255, 0.85, 0.01, 0.04, "#b9b9b4", 2.66, False)]
    it += [_bx(w / 2 - 0.33, 0.0, 0.55, 0.55, 0.85, "#e8e8e6"),                                # a fridge
           _bx(w / 2 - 0.61, 0.12, 0.02, 0.02, 0.3, "#b9b9b4", 0.45, False)]
    behind = [_bx(-w / 2 + 0.025, 0.0, 0.04, 0.92, 1.97, "#cbbba3", 0.12)]                   # a tall mirror on the west wall
    mirrors = [(-w / 2 + 0.052, 1.08, 0.0, 1, 0, 0.80, 1.85)]
    npcs = _npcs([chairs[1]], [0])                              # (a room-mate at the desk across from yours)
    spots = [(_du(-1, 1.6), DORM_BED[1] + 0.5, 1.1, "sp_bed", ("sleep",)),
             (_du(-1, 1.65), DORM_KEYS[1], 1.1, "sp_desk", ("study", "game", "q1", "q5")),
             (_du(-1, 1.3), 0.0, 1.1, "sp_mirror", ("mirror",))]
    skirt = [(wl, [(u0, 0.0), (u1, 0.0), (u1, 0.12), (u0, 0.12)], "#6a4438", 0.013)       # the dark brown skirting (the
             for wl, u0, u1 in (("n", -w / 2, w / 2), ("e", -d / 2, d / 2), ("w", -d / 2, d / 2),   # other trims are white)
                                ("s", -w / 2, -1.0), ("s", 1.0, w / 2))]
    return _mk(w, d, "#e9e7e1", "#f4f3ef", it, spots, npcs, [], ceil="#f7f7f4", trim="#e4e1d8", tiles=0.45, art=skirt,
               wins=[("n", 0.0, 0.95, 1.9, 1.5)], bed=DORM_BED, mirrors=mirrors, behind=behind, glows=glows,
               beds=[(DORM_BED[0], DORM_BED[1], "#4f74b4")], bed_w=LOFT_W, bed_y=LOFT_Y, blocks=blocks)


def _interior_canteen(floor, wall, counter_col, extra=()):
    w, d = 16.0, 11.0
    it = _counter(0.0, -3.7, 10.0, 1.0, 1.0, counter_col)
    it += [_bx(-4.5, -5.1, 3.2, 0.7, 1.9, "#b8bcc4"), _bx(0.0, -5.15, 2.8, 0.7, 1.0, "#7c8088"),
           _bx(4.5, -5.1, 3.2, 0.7, 1.9, "#b8bcc4"), _bx(0.0, -5.15, 2.6, 0.5, 0.12, "#d98a3a", 1.0, False)]
    items, stools = _dining([-6.0, -2.0, 2.0, 6.0], [0.0, 3.0])
    it += items + list(extra)
    npcs = [_standing(-3.4, -4.5, 0.0, "#f4f4f4", "#3b3b3b", "#2b2118"), _standing(3.6, -4.5, 0.0, "#e8d9a8", "#3b3b3b", "#111111")]
    npcs += _npcs(stools, [1, 4, 8, 11, 14])
    spots = [(0.0, -2.4, 3.4, "sp_order", ("eat", "job"))]
    panels = [("n", -2.5, 2.0, 2.9, 3.4, "#2b3a2f"), ("n", 3.0, 2.0, 2.9, 3.4, "#2b3a2f")]
    return _mk(w, d, floor, wall, it, spots, npcs, panels)


def _shutter(x, z, ln, along_x, h=2.55):
    """A grey roller shutter pulled down to the floor in front of a counter that is shut, its slats across it."""
    w, d = (ln, 0.05) if along_x else (0.05, ln)
    out = [_bx(x, z, w, d, h, "#a4a9b0", 0.0, False)]
    for i in range(1, int(h / 0.3) + 1):
        out.append(_bx(x, z, w + 0.01, d + 0.01, 0.03, "#80858d", i * 0.3 - 0.015, False))
    return out


XCB_FRONT = -5.0                    # (z of the front of the counters of XCB's stalls)
MENU_PICS = ("#d9a066", "#c0603a", "#e8c070", "#8a5a3a", "#d9534f", "#f0d090", "#a8783a")     # food on menu strips
SAEK = ("#f2c14e", "#2e9e5b", "#3a7bd5", "#7b3fa0", "#e94e77", "#f08a24")                    # Korean rainbow stripes
# XCB's own stalls from left to right (data.STALLS), each after a photo of the real one: the colours of its sign board,
# of the menu strip under that and of its cook's shirt; three trays of its food on the counter; the words on its sign
# board (text, u from the middle of the stall, y, size, colour) and plates on the board (u, w, h, y0, colour[, level:
# 1 = on another plate]).
XCB_STALLS = (
    dict(key="haofu", board="#231f1b", menu="#e9dfcc", cook="#2a2a2a", food=("#3a2414", "#e8c070", "#b5651d"),
         words=(("好", -1.42, 2.97, 9, "#2a1e14"), ("富", -0.98, 2.97, 9, "#2a1e14"),
                ("熟成黑咖哩·台式蓋飯", 0.52, 3.1, 5.8, "#d9b47a"),
                ("Aged Black Curry · Taiwanese Rice Bowl", 0.52, 2.8, 3.0, "#d9b47a")),
         plates=((-1.42, 0.44, 0.5, 2.72, "#c9a77a"), (-0.98, 0.44, 0.5, 2.72, "#efe9df"))),
    dict(key="baozi", board="#162c58", menu="#f4f2ec", cook="#1f3a6a", food=("#f3e6c8", "#efe0bf", "#c9a56a"),
         words=(("包子", -0.66, 3.04, 10, "#f7f3ea"), ("商行", 0.66, 3.04, 10, "#f7f3ea"),
                ("BAOZI · STEAMED BUNS", 0.0, 2.75, 3.0, "#cfd6e6")),
         plates=((0.0, 0.42, 0.2, 2.86, "#f3dfb4"), (0.0, 0.32, 0.07, 3.06, "#f3dfb4"),      # (a bun: a dome)
                 (0.0, 0.18, 0.04, 3.13, "#f3dfb4"), (0.0, 0.07, 0.03, 3.17, "#e2c48e"),
                 (-1.45, 0.4, 0.025, 3.03, "#e6e6e6"), (1.45, 0.4, 0.025, 3.03, "#e6e6e6"))),
    dict(key="ichiban", board="#f4f2ed", menu="#f4f2ed", cook="#f4f4f4", food=("#b5651d", "#6a8a3a", "#e8c070"),
         words=(("一番快餐", -1.0, 3.0, 9.5, "#1b1b1b"), ("Ichi-Ban Fast Food", 0.5, 3.19, 3.6, "#1b1b1b"))
         + tuple((ch, u, 2.915, 4.0, "#ffffff") for ch, u in zip("台式風味", (0.02, 0.3, 0.58, 0.86)))
         + (("TAIWANESE STYLE", 1.38, 3.06, 2.0, "#c62828"), ("BENTO", 1.38, 2.9, 4.4, "#c62828")),
         plates=tuple((u, 0.25, 0.25, 2.79, "#c62828") for u in (0.02, 0.3, 0.58, 0.86))),
    dict(key="beef", board="#f1f0ec", menu="#f4f2ec", cook="#8a8a8e", food=("#8a3a1a", "#d9c08a", "#4a7a3a"),
         words=(("蘇", -0.88, 3.11, 4.6, "#fff4ec"), ("記", -0.88, 2.85, 4.6, "#fff4ec"),     # (its red seal)
                ("牛肉麵", 0.12, 3.02, 12, "#161616"), ("Beef Noodle Soup", 1.17, 2.74, 3.0, "#3a3a3a")),
         plates=((-0.88, 0.28, 0.6, 2.68, "#a8191e"),                                          # the seal, 蘇記
                 (-1.45, 0.5, 0.02, 3.06, "#a6a29c"), (-1.6, 0.02, 0.2, 3.06, "#a6a29c"),       # a plum branch
                 (-1.3, 0.02, 0.14, 2.92, "#a6a29c"))                                          # in grey ink,
         + tuple((u, 0.05, 0.05, y, "#c4bfb8", 1) for u, y in ((-1.62, 3.27), (-1.38, 3.1), (-1.22, 3.02), (-1.32, 2.9)))),
    dict(key="seoul", board="#c81e24", menu="#b81c22", cook="#c81e24", food=("#c0392b", "#e8a040", "#3a5a2a"),
         words=(("漢城", -0.75, 3.07, 10, "#ffffff"), ("SEOUL", -0.75, 2.8, 2.8, "#ffffff"),
                ("異國美食", 0.55, 3.07, 7.5, "#ffffff"),
                ("Korea Singapore Indonesia Thailand", 0.72, 2.8, 2.6, "#ffe8c0")),
         plates=((-1.45, 0.4, 0.4, 2.85, "#f2c14e"), (-1.45, 0.26, 0.13, 3.05, "#d92128", 1),
                 (-1.45, 0.26, 0.13, 2.92, "#2b3f91", 1))
         + tuple((-1.625 + 0.25 * i, 0.25, 0.05, 2.63, SAEK[i % len(SAEK)]) for i in range(14))),
    dict(key="bistro", board="#f2a31c", menu="#fbf4e4", cook="#d0281e", food=("#e8c070", "#c87a3a", "#f2c94c"),
         words=(("Bi", -1.38, 3.0, 9, "#3faa3a"), ("Bistro", -1.12, 2.8, 2.4, "#c0392b"),
                ("比司多早午餐", -0.02, 3.03, 6.0, "#4a2a10"), ("Bistro · Brunch", -0.02, 2.76, 2.8, "#5a3a1a")),
         plates=((-1.3, 0.8, 0.5, 2.72, "#fbf4e4"),)
         + tuple((u, 0.24, 0.24, 2.92, "#d32f1e") for u in (0.72, 0.99, 1.26, 1.53))
         + tuple((u, 0.12, 0.08, 3.0, "#ffffff", 1) for u in (0.72, 0.99, 1.26, 1.53))),
)


def _interior_xcb():
    """XCB's ground floor, a food court like the real one: from left to right as you come in, a McDonald's, a
    7-Eleven and the canteen's six stalls (XCB_STALLS) along the back wall, the hall's long tables in front of them.
    The spot in front of each counter opens the menu of its own place (data.SHOPS); a counter that is shut has its
    roller shutter down and its people gone home - the 7-Eleven never shuts."""
    w, d = 36.0, 16.0
    hd = d / 2
    it, spots, signs, shutters, npcs, owners = [], [], [], [], [], []

    def add(people, owner):
        npcs.extend(people)
        owners.extend([owner] * len(people))
    # -- McDonald's (x -18 ... -11.5): its counter, the kitchen behind, menu boards over the cashiers, kiosks, red tables
    mf = -3.5                                                                  # (the front of its counter)
    it += _rug(-14.75, (mf - hd) / 2, 6.43, hd + mf, "#4a4a52") + _rug(-14.75, 1.0, 6.43, 9.0, "#efe3cc")
    it += _counter(-14.75, mf - 0.45, 5.6, 0.9, 1.05, "#c8102e", "#f4f4f4")
    it += [_bx(-16.2, mf - 0.45, 0.4, 0.45, 0.32, "#2c2c34", 1.11, False),
           _bx(-13.3, mf - 0.45, 0.4, 0.45, 0.32, "#2c2c34", 1.11, False),
           _bx(-14.75, mf - 0.45, 0.5, 0.36, 0.03, "#7a1f1c", 1.11, False)]
    it += [_bx(-14.75, -7.6, 6.2, 0.7, 0.95, "#b8bcc4"), _bx(-16.6, -7.6, 1.2, 0.6, 0.25, "#7c8088", 0.95, False),
           _bx(-14.3, -7.6, 1.6, 0.6, 0.12, "#2c2c34", 0.95, False), _bx(-17.5, -5.9, 0.8, 1.0, 2.0, "#d8d8dc"),
           _bx(-14.75, -5.95, 3.4, 0.5, 1.2, "#c9ccd0"), _bx(-14.75, -5.95, 3.2, 0.3, 0.06, "#f6c453", 1.7, False)]
    for u in (-16.5, -14.75, -13.0):                                           # menu boards with pictures
        it.append(_bx(u, mf - 1.1, 1.5, 0.05, 0.55, "#2a2a2e", 1.95, False))
        it += [_bx(u + du, mf - 1.065, 0.36, 0.02, 0.26, c, 2.08, False)
               for du, c in ((-0.45, "#e0b44f"), (0.0, "#d9534f"), (0.45, "#f4f0e0"))]
    for kz in (-2.6, -1.6):                                                    # order kiosks by the wall
        it += [_bx(-17.6, kz, 0.3, 0.55, 1.75, "#2c2c34"), _bx(-17.44, kz, 0.02, 0.45, 0.6, "#9ec3d6", 1.0, False)]
    it.append(_bx(-14.75, mf - 0.15, 6.43, 0.3, 0.85, "#d8282e", 2.55, False))                   # its red fascia
    signs += [("n", -16.6, 2.97, "M", 24, "#ffc72c", hd + mf + 0.06, True),
              ("n", -14.3, 2.98, "McDonald's", 9, "#ffffff", hd + mf + 0.06, True)]
    spots.append((-14.75, mf + 0.75, 1.9, "sp_mcd", ("eat", "job"), "mcd"))
    items, sm = _dining([-16.2, -13.4], [-0.4, 2.4, 5.2], top="#c8102e", seat="#f4c430")
    it += items
    add([_standing(-16.2, mf - 1.35, 0.0, "#c8102e", "#2a2a2e", "#111111"),             # two at the tills, a cook
         _standing(-13.3, mf - 1.35, 0.0, "#2a2a2e", "#2a2a2e", "#2b2118"),
         _standing(-15.0, -6.85, math.pi, "#f4f4f4", "#2a2a2e", "#3b3b3b")] + _npcs(sm, [0, 3, 7, 10]), "mcd")
    shutters.append(("mcd", _shutter(-14.75, mf + 0.08, 6.43, True)))
    # -- the 7-Eleven (x -11.5 ... -6): walls on both sides, fridges along the back, a shelf, the till by the east wall
    sf = -2.0                                                                  # (its open front)
    it += _rug(-8.75, (sf - hd) / 2, 5.36, hd + sf, "#eef0ec")
    it += [_bx(xw, (sf - hd) / 2, 0.14, hd + sf, IN_H, "#f3f1ea") for xw in (-11.5, -6.0)]
    it += [_bx(-8.75, -7.6, 5.2, 0.7, 2.1, "#cfe6f2")]                         # fridges, the goods in them
    it += [_bx(-8.75, -7.23, 5.0, 0.04, 0.28, c, 0.25 + j * 0.5, False)
           for j, c in enumerate(("#4f86e0", "#59b36b", "#d9534f", "#e0b44f"))]
    it += _shelf(-9.8, -4.9, 0.8, 2.8, 1.5)
    it += _counter(-7.3, -4.7, 0.9, 2.4, 1.0, "#3fae6a", "#f4f4f4")           # the till, hot food on it
    it += [_bx(-7.3, -5.3, 0.45, 0.45, 0.35, "#2c2c34", 1.06, False), _bx(-7.3, -4.0, 0.6, 0.7, 0.4, "#f08a24", 1.06, False)]
    it += [_bx(-7.3, -6.75, 0.9, 0.8, 0.95, "#3a3a46"), _bx(-7.3, -6.85, 0.5, 0.45, 0.6, "#b8bcc4", 0.95, False),
           _bx(-7.3, -6.45, 0.4, 0.3, 0.25, "#f4f4f4", 0.95, False)]       # the coffee machine
    it.append(_bx(-8.75, sf - 0.15, 5.36, 0.3, 0.85, "#f7f7f4", 2.55, False))                    # its fascia, striped
    it += [_bx(-8.75, sf + 0.015, 5.36, 0.03, 0.08, c, y, False)
           for c, y in (("#f08a24", 3.22), ("#1f9a4a", 3.11), ("#d9362e", 3.0))]
    signs.append(("n", -8.75, 2.77, "7-ELEVEN", 9, "#0f7a3a", hd + sf + 0.06, True))
    spots.append((-8.45, -4.7, 1.6, "sp_seven", ("eat", "easy", "job"), "seven"))
    add([_standing(-6.42, -4.7, -math.pi / 2, "#1f9a4a", "#2f3a5a", "#2b2118")], "seven")   # its clerk (the only one
    # of its people standing: the job's scene puts you beside the standing people of the job's place)
    # -- the canteen's six stalls (x -6 ... 18, 4 m each): a counter with the food and a till on it, the cook, the
    # worktop and hood on the back wall, the stall's own sign board over its front and a menu strip under that
    fz = XCB_FRONT
    it.append(_bx(6.0, fz - 0.15, 24.0, 0.3, 0.85, "#4e3e30", 2.55, False))                    # the fascia over them
    for xd in (-2.0, 2.0, 6.0, 10.0, 14.0):                                                    # walls between them, posts
        it += [_bx(xd, (fz - hd) / 2, 0.14, hd + fz, IN_H, "#e4d8bf"), _bx(xd, fz - 0.1, 0.42, 0.42, IN_H, "#cdb58e")]
    for i, st in enumerate(XCB_STALLS):
        cx, key = -4.0 + 4.0 * i, st["key"]
        it += _counter(cx, fz - 0.45, 3.5, 0.9, 1.0, "#ece7dd", "#c9ccd2")
        it += [_bx(cx + 1.15, fz - 0.55, 0.42, 0.36, 0.24, "#2c2c34", 1.06, False),           # the till,
               _bx(cx - 0.5, fz - 0.5, 1.4, 0.5, 0.1, "#b8bcc4", 1.06, False),               # a food warmer
               _bx(cx - 0.5, fz - 0.08, 1.4, 0.03, 0.32, "#cfe6ee", 1.06, False)]            # behind a glass guard
        it += [_bx(cx - 0.97 + 0.47 * j, fz - 0.5, 0.4, 0.4, 0.04, c, 1.16, False) for j, c in enumerate(st["food"])]
        it += [_bx(cx, -7.55, 3.5, 0.7, 0.95, "#b8bcc4"), _bx(cx, -7.6, 3.3, 0.6, 0.45, "#9aa0a8", 2.05, False),
               _bx(cx, -7.97, 3.5, 0.04, 1.0, "#e3e8ea", 0.95, False)]
        it.append(_bx(cx, fz - 0.05, 3.3, 0.04, 0.34, st["menu"], 2.12, False))                # the menu strip
        it += [_bx(cx - 1.38 + 0.46 * j, fz - 0.025, 0.36, 0.02, 0.24, MENU_PICS[(i + j) % len(MENU_PICS)], 2.17, False)
               for j in range(7)]
        it.append(_bx(cx, fz + 0.01, 3.5, 0.04, 0.72, st["board"], 2.62, False))               # the sign board
        for p in st["plates"]:
            u, pw, ph, y0, col = p[:5]
            it.append(_bx(cx + u, fz + 0.045 + 0.02 * (p[5] if len(p) > 5 else 0), pw, 0.02, ph, col, y0, False))
        signs += [("n", cx + u, y, text, size, col, hd + fz + 0.1, True) for text, u, y, size, col in st["words"]]
        spots.append((cx, fz + 0.8, 1.8, "sp_stall", ("eat", "job"), key))
        add([_standing(cx, fz - 1.45, 0.0, st["cook"], "#3b3b3b", ("#2b2118", "#111111", "#3b3b3b", "#6b4a2b")[i % 4])],
            key)
        shutters.append((key, _shutter(cx, fz + 0.12, 3.58, True)))
    # -- the hall: long tables with orange chairs (as in the real one), people eating at some - the stalls' customers
    # (gone when the stalls shut), and by the 7-Eleven, its own (there all night)
    items, hall = _long_tables([-3.2, 3.1, 7.3, 11.5, 15.7], [-1.6, 1.4, 4.4])
    it += items
    for n, p in enumerate(_npcs(hall, [1, 4, 9, 14, 19, 22, 27, 33, 38, 45, 51, 58, 64, 71, 77, 84])):
        add([p], XCB_STALLS[n % len(XCB_STALLS)]["key"])
    items, s7 = _long_tables([-8.75], [1.4, 4.4])
    it += items
    add(_npcs(s7, [2, 9]), "seven")
    staff = [(-6.0, -hd, w / 2, fz),                 # behind the stalls' counters,
             (-w / 2, -hd, -11.5, mf),               # McDonald's kitchen,
             (-6.85, -hd, -6.0, -3.5)]               # behind the 7-Eleven's till
    return _mk(w, d, "#c9b48a", "#efe2c2", it, spots, npcs, [], windows=False, trim="#8a6a4a", signs=signs,
               shutters=shutters, owners=owners, staff=staff)


def _interior_sukiya():
    w, d = 12.0, 9.0
    it = _counter(0.0, -0.8, 8.0, 1.2, 1.0, "#9a2b28", "#f0e4d0")
    it += [_bx(-2.5, -3.9, 3.0, 0.7, 1.9, "#b8bcc4"), _bx(2.5, -3.9, 3.0, 0.7, 1.0, "#7c8088"), _bx(2.5, -3.9, 2.6, 0.5, 0.12, "#d98a3a", 1.0, False)]
    stools = []
    for i in range(7):
        x = -3.0 + i
        it += _stool(x, 0.6, "#2c2c34")
        stools.append((x, 0.6, math.pi))
    it += _stool(-5.2, 3.2) + _stool(5.2, 3.2)
    it += _table(-4.2, 3.2, 1.6, 0.9, "#7a5a3a") + _table(4.2, 3.2, 1.6, 0.9, "#7a5a3a")
    npcs = [_standing(0.0, -2.0, 0.0, "#f4f4f4", "#3b3b3b", "#2b2118")] + _npcs(stools, [0, 2, 5])
    spots = [(0.0, 1.9, 3.4, "sp_order", ("eat", "job"))]
    panels = [("n", 0.0, 2.0, 3.0, 0.9, "#d9534f")]
    return _mk(w, d, "#6b5a4a", "#d8c8a8", it, spots, npcs, panels)


def _interior_class(w, d, cols):
    """cols must be even: that leaves an aisle from the door to the board (the walk-in point is in it)."""
    it =[_bx(0.0, -d / 2 + 0.2, 6.5, 0.3, 1.1, "#2f6a48", 1.0, False)]
    it += _table(0.0, -d / 2 + 1.9, 2.4, 0.9, "#8a6a4a", 0.8)
    xs = [(-cols / 2 + 0.5 + i) * 2.4 for i in range(cols)]
    desks, stools = _desks(xs, [-0.6, 1.5, 3.6])
    it += desks
    npcs = [_standing(1.8, -d / 2 + 1.2, 0.0, "#4f86e0", "#2f3a5a", "#2b2118")] + _npcs(stools, [0, 3, 6, 9, 11, 2])
    spots = [(0.0, 0.6, 4.6, "sp_class", ("class",))]
    panels = [("n", 0.0, 0.95, 2.6, 6.6, "#235c3c"), ("e", 1.5, 1.4, 2.4, 1.0, "#e8d9a8")]
    return _mk(w, d, "#a8a2a0", "#e4e2dc", it, spots, npcs, panels)


LIB_STUDY = (-2.2, 2.5)                         # where you press E to study in the library: the free chair nearest it is yours
#                                                 (nthu/activities.py)
LIB_WHITE, LIB_WOOD = "#f0f0ec", "#dcc39c"
BOOKS = ("#a83a3a", "#3a5aa8", "#c9a43a", "#3a8a5a", "#7a3a8a", "#d8d2c0", "#2a2a30", "#c26a3a")


def _lib_stack(x, n, panel, label, ink):
    """A double-sided stack of the library, after the photos: white, five shelves of books, running north - south from
    the north wall, its end to the room a coloured panel (yellow or blue) with its number.  Returns (items, sign)."""
    z0, z1 = -6.1, -1.9
    it = [_bx(x, (z0 + z1) / 2, 0.6, z1 - z0, 2.1, LIB_WHITE)]
    k = int((z1 - z0) / 0.7)
    for lv in range(5):                                         # (the books: runs of colours, three to a bay between
        for j in range(k):                                      #  the white uprights, not all as tall)
            for i in range(3):
                q = n * 3 + lv * 5 + j * 7 + i * 4
                it.append(_bx(x, z0 + 0.13 + 0.7 * j + 0.22 * i, 0.62, 0.2, 0.2 + 0.04 * (q % 3), BOOKS[q % len(BOOKS)],
                              0.1 + 0.4 * lv, False))
    it += [_bx(x, z1 + 0.02, 0.66, 0.04, 2.1, panel), _bx(x, z1 + 0.045, 0.46, 0.01, 0.3, LIB_WHITE if ink != LIB_WHITE else panel, 1.62, False)]
    return it, ("n", x, 1.77, label, 5, ink, 6.5 + z1 + 0.06, True)


def _lib_desk(x, z):
    """A reading desk, after the photos: a light wooden top on a white frame, a frosted screen along its middle under a
    white lamp bar; four white chairs, two on either side.  Deep enough that the notebook of a scene there stays short of
    the screen (props_overlap).  Returns (items, the lamp, the chairs)."""
    W, D = 2.4, 1.4
    it = [_bx(x, z, W, D, 0.04, LIB_WOOD, 0.72)]
    it += [_bx(x + sx * (W / 2 - 0.07), z, 0.05, D - 0.12, 0.72, LIB_WHITE) for sx in (-1, 1)]     # (the frame's ends)
    it += [_bx(x, z, W - 0.2, 0.02, 0.27, "#dfe8ea", 0.76, False)]                               # (low: seen over)
    it += [_bx(x + sx * (W / 2 - 0.1), z, 0.04, 0.04, 0.3, LIB_WHITE, 0.76, False) for sx in (-1, 1)]
    it += [_bx(x, z, W - 0.14, 0.12, 0.04, LIB_WHITE, 1.06, False)]
    lamp = _bx(x, z, W - 0.3, 0.07, 0.008, "#fffbe6", 1.051, False)
    chairs = []
    for dz in (-0.95, 0.95):
        for dx in (-0.6, 0.6):
            cz = z + dz
            it += [_bx(x + dx, cz, 0.42, 0.42, 0.5, "#e6e7eb"),                                  # (find_seat's stool)
                   _bx(x + dx, cz + math.copysign(0.2, dz), 0.42, 0.04, 0.45, "#cfd2d8", 0.52, False)]
            chairs.append((x + dx, cz, math.pi if dz > 0 else 0.0))
    return it, lamp, chairs


def _round_sofa(x, z, r=1.0):
    """The red round sofa of the photos with the white back in its middle - as boxes that round off one another (each a
    little higher than the last, no two tops at one height)."""
    it = []
    for i, (a, b) in enumerate(((2.0, 1.2), (1.2, 2.0), (1.72, 1.72))):
        it.append(_bx(x, z, a * r, b * r, 0.42 + 0.004 * i, "#c4262b"))
    for i, (a, b) in enumerate(((0.9, 0.56), (0.56, 0.9), (0.78, 0.78))):
        it.append(_bx(x, z, a * r, b * r, 0.86 + 0.004 * i, "#f2efe6"))
    return it


def _lounge_chair(x, z, face):
    """A red lounge chair on a steel foot, facing east (face = 1) or west (-1)."""
    red = "#b8252a"
    return [_bx(x, z, 0.08, 0.08, 0.3, "#9a9ca0"), _bx(x, z, 0.72, 0.72, 0.16, red, 0.28),
            _bx(x - face * 0.31, z, 0.12, 0.72, 0.46, red, 0.44), _bx(x, z - 0.32, 0.6, 0.1, 0.2, red, 0.44, False),
            _bx(x, z + 0.32, 0.6, 0.1, 0.2, red, 0.44, False)]


def _interior_library():
    """The Main Library, after the photos: white stacks with yellow and blue ends on grey carpet to the north; light
    wooden reading desks with white lamp bars, tall black-framed windows on the west; the red round sofa and red
    lounge chairs between white pillars to the east; a dark ceiling of wooden slats with strips of light; the counter
    by the door."""
    w, d = 18.0, 13.0
    hw, H = w / 2, IN_H
    it, glows, signs, blocks = [], [], [], []
    for n, x in enumerate((-8.0, -6.3, -4.6, -2.9)):            # the stacks: yellow ends to the west, blue to the east
        a, sg = _lib_stack(x, n, "#e8c22e", "A%d" % (n + 1), "#2a2a30")
        it += a
        signs.append(sg)
    for n, x in enumerate((2.9, 4.6, 6.3, 8.0)):
        a, sg = _lib_stack(x, n + 4, "#2f5fb8", "602%d" % (n + 1), LIB_WHITE)
        it += a
        signs.append(sg)
    chairs = []
    for x, z in ((-6.9, 0.7), (-3.9, 0.7), (-6.9, 4.3), (-3.9, 4.3)):    # the reading desks
        a, lamp, c = _lib_desk(x, z)
        it += a
        glows.append(lamp)
        chairs += c
    for x in (-1.9, 1.9):                                       # white pillars (rounded: two boxes across each other)
        it += [_bx(x, -0.9, 0.7, 0.5, H, "#f4f4f0"), _bx(x, -0.9, 0.5, 0.7, H, "#f4f4f0")]
    it += _round_sofa(6.4, 0.4)                                 # the lounge
    for cz in (-0.25, 1.15):
        it += _lounge_chair(3.4, cz, 1)
        blocks.append((3.04, cz - 0.36, 3.76, cz + 0.36))
    it += [_bx(4.15, 0.45, 0.06, 0.06, 0.5, "#c8c8c8", 0.0, False), _bx(4.15, 0.45, 0.5, 0.5, 0.025, LIB_WHITE, 0.5, False)]
    blocks.append((3.9, 0.2, 4.4, 0.7))
    it += _counter(6.0, 4.4, 3.4, 1.0, 1.0, "#ecebe6", "#cdb38c")    # the counter by the door, its screen
    it += [_bx(7.0, 4.6, 0.8, 0.1, 0.5, "#1c1c24", 1.06, False)]
    npcs = [_standing(6.0, 5.3, math.pi, "#e8e8e8", "#38506b", "#2b2118")] + _npcs(chairs, [0, 2, 5, 10, 15])
    spots = [(LIB_STUDY[0], LIB_STUDY[1], 3.0, "sp_study", ("study",)), (6.0, 3.2, 2.6, "sp_service", ("q1", "q4", "q5"))]
    panels = [("s", 6.0, 2.25, 2.8, 0.55, "#2f4f8a"), ("e", 0.6, 1.2, 2.6, 1.3, "#e8c22e")]
    signs += [("s", 6.0, 2.52, "Circulation 流通櫃台", 6), ("e", 0.6, 1.95, "NTHU Library", 7, "#2a2a30"),
              ("e", 0.6, 1.55, "國立清華大學圖書館", 6, "#2a2a30")]
    wins = [("w", u, 0.3, 1.5, 2.7) for u in (-4.6, -2.6, -0.6, 1.4, 3.4, 5.4)]
    ceil_art = [([(-hw, z - 0.07), (hw, z - 0.07), (hw, z + 0.07), (-hw, z + 0.07)], "#9a6440", 0.1)    # wooden slats
                for z in [-6.3 + 0.42 * i for i in range(31)]]
    for z in (-5.0, -3.0, -1.0, 1.0, 3.0, 5.0):                 # strips of light under them
        for x in (-6.0, 0.0, 6.0):
            glows.append(_bx(x, z, 3.2, 0.07, 0.03, "#fff6dc", H - 0.2, False))
    floor_art = [([(-8.6, -0.7), (-2.4, -0.7), (-2.4, 5.6), (-8.6, 5.6)], "#2c2d31", 0.006),          # dark carpet: the reading
                 ([(-8.6, 2.35), (-2.4, 2.35), (-2.4, 2.65), (-8.6, 2.65)], "#5c5e63", 0.007),        # area (a grey stripe),
                 ([(2.6, -1.3), (8.7, -1.3), (8.7, 2.4), (2.6, 2.4)], "#3a3b40", 0.006)]               # the lounge
    return _mk(w, d, "#64666b", "#ecebe6", it, spots, npcs, panels, ceil="#3d3833", trim="#2a2b2e", tiles=20.0,
               wins=wins, signs=signs, glows=glows, ceil_art=ceil_art, floor_art=floor_art, lamps=False, blocks=blocks)


def _office(quest, accent, n_windows, top="#f1ede4"):
    """What every office with service windows has: n_windows counters along the north wall, a clerk and a computer
    behind each; two rows of waiting chairs on either side of the aisle from the door, facing the windows.
    Returns (items, blocks, npcs, spots, the counters' x)."""
    it, blocks = [], []
    xs = [(i - (n_windows - 1) / 2) * 3.4 for i in range(n_windows)]
    for x in xs:                                               # (deep: you stand at it, 2 m from the clerk)
        it += _counter(x, -3.125, 2.6, 1.25, 1.05, accent, top)
        it += _computer(x + 0.55, -3.42)
    seats = []
    for z in (1.9, 3.1):                                       # waiting chairs, with an aisle from the door to the windows
        for sx in (-1, 1):
            it += _waiting_row(sx * 2.5, z, 6)
            blocks.append((sx * 2.5 - 3 * SEAT_W, z - 0.25, sx * 2.5 + 3 * SEAT_W, z + 0.25))
            seats += [(sx * 2.5 + SEAT_W * (i - 2.5), z - 0.03, math.pi) for i in range(6)]
    npcs = [_standing(x, -4.15, 0.0, "#f4f4f4", "#2f3a5a", HAIRS[i % 5]) for i, x in enumerate(xs)]   # (clear of the wall)
    npcs += [_standing(-1.0, 0.0, math.pi, "#e07fb0", "#3b3b3b", "#111111")]
    npcs += _npcs(seats, [4, 20])                              # two people waiting on the chairs
    spots = [(0.0, -1.9, 3.4, "sp_window", quest if isinstance(quest, tuple) else (quest,))]
    return it, blocks, npcs, spots, xs


def _interior_office(quest, accent, n_windows, floor="#b8b4a8", wall="#e8e6de", size=(12.0, 9.0)):
    """An office with service windows - Chunghwa, the NIA, Service Center 1 (_office), a rug in the aisle, a floor of
    small tiles."""
    w, d = size
    it, blocks, npcs, spots, _xs = _office(quest, accent, n_windows)
    it += _rug(0.0, 0.2, 3.2, 2.0, "#7a8aa8")
    panels = [("n", 0.0, 2.2, 2.7, 4.0, "#d6dad6"), ("s", -3.5, 1.2, 2.0, 1.6, accent)]
    return _mk(w, d, floor, wall, it, spots, npcs, panels, blocks=blocks, tiles=0.6)


POST_GREEN = "#1f8a4c"


def _interior_postbank():
    """The Post Bank, after photos of the real one: white counters (_office) under a green band from the ceiling - the
    blue sign of the life insurance window on it, a red number and a queue display hung from it over each window -, a
    wooden stool and a teal swivel stool; on the west wall the post's lockers and the lit wooden shelves of cards and
    gifts, an ATM on the east wall; white walls, big grey floor tiles."""
    w, d = 12.0, 9.0
    it, blocks, npcs, spots, xs = _office("q4", "#eeefec", 3, "#f7f7f4")
    glows, signs = [], []
    steel = "#c4c8cc"
    for x in xs:                                               # the glass between the windows: its frames
        for sx in (-1, 1):
            it.append(_bx(x + sx * 1.28, -2.56, 0.04, 0.04, 1.25, steel, 1.11, False))
        it.append(_bx(x, -2.56, 2.6, 0.04, 0.04, steel, 2.32, False))
    it.append(_bx(0.0, -2.5, w, 0.06, IN_H - 2.78, POST_GREEN, 2.78, False))     # the band over the windows, from the
    glows.append(_bx(0.0, -2.5, w, 0.06, 0.035, "#fff6dc", 2.745, False))                 # ceiling (thin: no scene's camera looks
    off = d / 2 - 2.455 + 0.01                                 # through it), its light; (words on it: so far from the wall)
    it += [_bx(-3.4, -2.47, 2.5, 0.03, 0.5, "#2a3f9a", 2.87, False)]           # the blue sign of the life insurance window
    for i, col in enumerate(("#d42a2e", "#f4f4f2", "#2a52b4")):
        it.append(_bx(-2.05 + 0.09 * i, -2.462, 0.05, 0.02, 0.5, col, 2.87, False))
    it += [_bx(-4.42, -2.462, 0.26, 0.02, 0.26, "#f4f4f2", 2.99, False)]
    signs += [("n", -3.25, 3.2, "壽險業務櫃檯", 6, "#ffffff", off), ("n", -3.25, 2.98, "Life Insurance Services", 3.4, "#ffffff", off),
              ("n", 3.0, 3.1, "中華郵政  Chunghwa Post", 6, "#ffffff", off - 0.02)]
    for x, num in zip(xs, (9, 8, 7)):                          # the numbers of the windows, the queue displays
        it += [_bx(x - 0.95, -2.47, 0.3, 0.03, 0.3, "#d42a2e", 2.26, False), _bx(x - 0.3, -2.47, 0.56, 0.04, 0.17, "#1a1a1a", 2.34, False)]
        it += [_bx(x + dx, -2.47, 0.02, 0.02, 0.27, steel, 2.51, False) for dx in (-0.95, -0.5, -0.1)]   # (hung from the band)
        glows.append(_bx(x - 0.3, -2.448, 0.46, 0.006, 0.08, "#ff3a30", 2.385, False))
        signs.append(("n", x - 0.95, 2.41, str(num), 7, "#ffffff", off))
    for x, teal in ((xs[0] - 0.85, False), (xs[-1] + 0.85, True)):              # a wooden stool, a teal swivel stool
        z = -2.05
        if teal:
            it += [_bx(x, z, 0.5, 0.5, 0.03, "#2a2c30", 0.0, False), _bx(x, z, 0.07, 0.07, 0.58, "#2a2c30", 0.03, False),
                   _bx(x, z, 0.44, 0.44, 0.08, "#1f8f86", 0.6, False), _bx(x, z + 0.2, 0.4, 0.06, 0.4, "#1f8f86", 0.72, False)]
        else:
            it += [_bx(x, z, 0.4, 0.4, 0.05, "#d29a5a", 0.55, False)] + \
                  [_bx(x + dx, z + dz, 0.05, 0.05, 0.55, "#b8803f", 0.0, False) for dx in (-0.16, 0.16) for dz in (-0.16, 0.16)]
        blocks.append((x - 0.25, z - 0.25, x + 0.25, z + 0.25))
    x0, oak = -w / 2, "#c79a5a"                                # the lit wooden shelves (west wall): a back, shelves,
    it += [_bx(x0 + 0.03, -0.9, 0.06, 2.6, 2.3, oak, 0.0, False), _bx(x0 + 0.2, -0.9, 0.4, 2.6, 0.15, oak, 0.0, False)]   # dividers
    for j in range(6):
        it.append(_bx(x0 + 0.2, -0.9, 0.4, 2.6, 0.04, oak, 0.15 + 0.43 * j - (0.04 if j == 5 else 0.0), False))
    for i in range(6):
        it.append(_bx(x0 + 0.2, -2.2 + 0.52 * i + (0.02 if i == 0 else -0.02 if i == 5 else 0.0), 0.4, 0.04, 2.3, oak, 0.0, False))
    blocks.append((x0, -2.2, x0 + 0.4, 0.4))
    goods = ("#e8d8b0", "#d9534f", "#4f86e0", "#f4f4f2", "#59b36b", "#e0b44f")
    for i in range(5):                                         # ... lit from behind, cards and gifts on them
        for j in range(5):
            zc, y = -2.2 + 0.52 * (i + 0.5), 0.15 + 0.43 * j
            glows.append(_bx(x0 + 0.062, zc, 0.004, 0.48, 0.39, "#fff0c8", y + 0.04, False))
            if (i + j) % 3:
                it.append(_bx(x0 + 0.24, zc + 0.08 * (j % 2) - 0.04, 0.12, 0.22, 0.2 + 0.05 * (i % 2), goods[(i * 2 + j) % len(goods)], y + 0.04, False))
    it += [_bx(x0 + 0.35, 0.6, 0.36, 0.36, 0.45, "#f4f4f2"), _bx(x0 + 0.35, 0.6, 0.55, 0.55, 0.75, "#3f8a4a", 0.45, False)]   # a plant
    it += [_bx(x0 + 0.275, 2.25, 0.55, 2.7, 2.0, "#f1f3ef")]                    # the post's lockers: white and green doors
    for i in range(5):
        for j in range(4):
            col = ("#8cc63f", "#f4f6f2", "#2f8a4f")[(i + 2 * j) % 3]
            it.append(_bx(x0 + 0.56, 0.9 + 0.54 * (i + 0.5), 0.02, 0.5, 0.44, col, 0.06 + 0.48 * j, False))
    it += [_bx(x0 + 0.56, 2.25, 0.03, 2.7, 0.32, POST_GREEN, 2.0, False)]
    signs.append(("w", 2.25, 2.16, "i郵箱", 7, "#ffffff", 0.6))
    x1 = w / 2                                                 # the ATM (east wall, by the door)
    it += [_bx(x1 - 0.28, 3.45, 0.55, 1.0, 1.75, "#b9c0bd"), _bx(x1 - 0.56, 3.45, 0.03, 0.9, 0.42, POST_GREEN, 1.28, False),
           _bx(x1 - 0.565, 3.45, 0.02, 0.42, 0.3, "#20303a", 0.95, False), _bx(x1 - 0.62, 3.45, 0.14, 0.6, 0.04, "#cfd3d0", 0.9, False)]
    signs.append(("e", 3.45, 1.5, "ATM", 5, "#ffffff", 0.6))
    panels = [("s", -3.5, 1.2, 2.0, 1.6, POST_GREEN), ("s", 3.5, 1.3, 1.6, 1.2, "#dfe9e1")]
    signs.append(("s", -3.5, 2.35, "中華郵政", 9, "#ffffff"))
    wins = [("e", -1.875, 1.05, 1.8, 1.25), ("e", 1.2, 1.05, 1.8, 1.25)]
    return _mk(w, d, "#cfcfcb", "#efefeb", it, spots, npcs, panels, wins=wins, blocks=blocks, tiles=0.6, signs=signs,
               glows=glows)


UNIQLO_COLS = ("#f2f2ee", "#27365e", "#c8382f", "#8c9096", "#cdb894", "#4f9a5e", "#4f86e0", "#26262a", "#e59ab8", "#f2c230")


def _hangers(x, z, ln, k, along_x=True):
    """A rail of shirts on hangers: a steel frame, the shirts side by side in the colours of UNIQLO_COLS from the k-th."""
    w, d = (ln, 0.04) if along_x else (0.04, ln)
    it = [_bx(x, z, w, d, 0.04, "#b8bcc4", 1.5, False)]
    for s in (-1, 1):
        ex, ez = (x + s * ln / 2, z) if along_x else (x, z + s * ln / 2)
        it.append(_bx(ex, ez, 0.05, 0.05, 1.52, "#9aa0a8", 0.0, False))
        it.append(_bx(ex, ez, 0.07, 0.5, 0.05, "#9aa0a8", 0.0, False) if along_x else _bx(ex, ez, 0.5, 0.07, 0.05, "#9aa0a8", 0.0, False))
    n = int(ln / 0.13)
    for i in range(n):
        o = -ln / 2 + 0.13 * (i + 0.5)
        c = UNIQLO_COLS[(k + i // 4) % len(UNIQLO_COLS)]
        sx, sz = (x + o, z) if along_x else (x, z + o)
        sw, sd = (0.07, 0.44) if along_x else (0.44, 0.07)
        it.append(_bx(sx, sz, sw, sd, 0.62 + 0.04 * (i % 2), c, 0.83 - 0.04 * (i % 2), False))
    return it


def _folded(x, z, w, d, k, rows=3, cols=5, y0=0.78):
    """Piles of folded clothes on a table."""
    it = []
    for r in range(rows):
        for c in range(cols):
            px, pz = x - w / 2 + w * (c + 0.5) / cols, z - d / 2 + d * (r + 0.5) / rows
            for lv in range(3):
                col = UNIQLO_COLS[(k + c + r * 2) % len(UNIQLO_COLS)]
                it.append(_bx(px, pz, w / cols * 0.78, d / rows * 0.78, 0.05, col, y0 + 0.055 * lv, False))
    return it


def _interior_bigcity():
    """Big City Mall: the hall (shops along the back wall, shelves, the fountain) and, on its east side, a UNIQLO (a shop
    of its own: data.SHOPS) - white walls and light wood floor, its red sign over the open front; tables of folded
    clothes, rails, shelves up the back wall, the till, two fitting rooms with a mirror between the rails."""
    w, d = 34.0, 18.0
    ox = -7.0                                                  # (the hall's furniture, in its western part)
    it, signs, npcs, owners = [], [], [], []
    for i, col in enumerate(("#d9534f", "#4f86e0", "#e0b44f", "#59b36b", "#a65fd0")):
        it += _counter(ox - 8.0 + i * 4.0, -7.8, 3.0, 1.0, 1.1, col, "#f4f4f4")
        it += [_bx(ox - 8.0 + i * 4.0, -8.4, 2.6, 0.4, 1.8, col, 0.0, False)]
    for i, col in enumerate(("#e0b44f", "#d9534f", "#4f86e0")):
        it += _shelf(ox - 6.0 + i * 6.0, -2.4, 4.0, 0.7, 1.7, "#7a5a8a", (col, "#f4f4f4", "#59b36b"))
    it += [_bx(ox, 2.6, 3.0, 3.0, 0.6, "#cfd6dc"), _bx(ox, 2.6, 2.2, 2.2, 0.8, "#4f9ad8", 0.1, False)]         # fountain
    it += _rug(ox - 7.0, 3.5, 4.0, 3.0, "#a85a8a") + _rug(0.0, 6.2, 5.0, 3.2, "#5a8aa8")
    npcs += [_standing(ox - 4.0, 4.5, 0.4, "#e07fb0", "#2f3a5a", "#2b2118"), _standing(ox + 5.0, 1.0, -1.0, "#3fb5b5", "#3b3b3b", "#111111"),
             _standing(ox - 8.6, 1.0, 1.2, "#e0b44f", "#38506b", "#6b4a2b"), _standing(1.5, 4.6, 3.0, "#4f86e0", "#5a4630", "#111111")]
    owners += [None] * len(npcs)
    # -- UNIQLO: x 4.4 ... 17, z -9 ... 2.2, open towards the hall (west); its wall and sign along x = 4.4
    x0, x1, z0, z1 = 4.4, w / 2, -d / 2, 2.2
    it += [_bx((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 0.012, "#d8bd93", 0.0, False)]                  # light wood floor
    it += [_bx((x0 + x1) / 2, z0 + 0.015, x1 - x0, 0.03, IN_H, "#f6f6f4", 0.0, False)]                          # white walls
    it += [_bx((x0 + x1) / 2, z1, x1 - x0, 0.14, IN_H, "#f6f6f4")]                                              # its south wall
    for za, zb in ((z0, -7.6), (0.6, z1)):                                                                     # the front: two
        it.append(_bx(x0, (za + zb) / 2, 0.14, zb - za, IN_H, "#f6f6f4"))                                      # pieces of wall,
    it.append(_bx(x0, -3.5, 0.3, 8.2, 0.85, "#e0161e", 2.55, False))                                            # the red board
    it.append(_bx(x0, (z0 + z1) / 2, 0.16, z1 - z0, 0.05, "#f6f6f4", 2.5, False))
    signs.append(("w", -3.5, 2.98, "UNIQLO", 20, "#ffffff", w / 2 + x0 + 0.02, True))                            # (seen from inside)
    signs.append(("e", -3.5, 2.98, "UNIQLO", 20, "#ffffff", w / 2 - x0 + 0.17, True))                            # (seen from the hall)
    for i in range(5):                                                                                         # shelves up the
        px = 6.1 + 1.75 * i                                                                                    # back wall
        it += [_bx(px, z0 + 0.22, 1.6, 0.42, 2.3, "#f2efe8")]
        for lv in range(4):
            it.append(_bx(px, z0 + 0.45, 1.5, 0.06, 0.03, "#d8bd93", 0.30 + 0.5 * lv, False))
            for c in range(4):
                it += [_bx(px - 0.56 + 0.375 * c, z0 + 0.40, 0.31, 0.12, 0.07, UNIQLO_COLS[(i * 3 + lv + c) % len(UNIQLO_COLS)],
                           0.34 + 0.5 * lv + 0.08 * q, False) for q in range(3)]
    for k, (px, pz) in enumerate(((7.3, -4.9), (7.3, -2.0), (10.6, -2.0))):                                    # tables of folded
        it += [_bx(px, pz, 2.0, 1.1, 0.08, "#e3cfa6", 0.70), _bx(px, pz, 1.8, 0.9, 0.70, "#efe6d4", 0.0)]      # clothes
        it += _folded(px, pz, 1.9, 1.0, k * 3)
    it += _hangers(10.6, -4.9, 2.4, 0) + _hangers(7.3, 1.1, 2.6, 5) + _hangers(10.8, 1.1, 2.6, 2)              # rails
    it += _counter(14.4, 0.9, 3.4, 0.8, 1.0, "#f2efe8", "#ffffff")                                             # the till
    it += [_bx(13.7, 0.9, 0.4, 0.4, 0.32, "#2c2c34", 1.06, False), _bx(15.1, 0.9, 0.4, 0.4, 0.32, "#2c2c34", 1.06, False)]
    for cz in (-8.1, -3.6):                                                                                    # two fitting rooms
        it += [_bx(16.2, cz - 0.85, 1.5, 0.08, 2.2, "#efe9df"), _bx(16.2, cz + 0.85, 1.5, 0.08, 2.2, "#efe9df"),
               _bx(15.5, cz + 0.45, 0.05, 0.8, 2.0, "#6a6e76", 0.1, False), _bx(15.5, cz, 0.06, 1.8, 0.06, "#9aa0a8", 2.1, False)]
    behind = [_bx(x1 - 0.015, (z0 + z1) / 2, 0.03, z1 - z0, IN_H, "#f6f6f4", 0.0, False),
              _bx(16.94, -5.85, 0.05, 2.1, 2.36, "#2c2c34", 0.08, False)]                                       # the mirror between
    mirrors = [(16.905, 1.26, -5.85, -1, 0, 1.96, 2.22)]
    signs.append(("e", -8.1, 2.5, "FITTING ROOM", 6, "#ffffff", 0.04))
    signs.append(("e", -3.6, 2.5, "FITTING ROOM", 6, "#ffffff", 0.04))
    staff = [_standing(14.4, 1.65, math.pi, "#26262a", "#26262a", "#111111")]
    people = [_standing(6.1, -5.0, math.pi / 2, "#e07fb0", "#38506b", "#2b2118"), _standing(9.0, -7.9, math.pi, "#4f86e0", "#3b3b3b", "#111111"),
              _standing(10.6, -3.1, 0.0, "#d9d9d9", "#2f3a5a", "#1c1c28")]
    rails = [(10.6 - 1.25, -5.2, 10.6 + 1.25, -4.6), (6.0, 0.8, 8.6, 1.4), (9.5, 0.8, 12.1, 1.4)]              # (solid)
    npcs += staff + people
    owners += ["uniqlo"] * (len(staff) + len(people))
    spots = [(ox, 0.2, 4.6, "sp_shop", ("big",)), (13.4, -5.85, 2.4, "sp_uniqlo", ("uniqlo",), "uniqlo")]
    panels = [("n", ox - 4.0, 2.0, 2.8, 5.0, "#c070c0"), ("n", ox + 5.0, 2.0, 2.8, 5.0, "#e0b44f")]
    return _mk(w, d, "#e4ded4", "#f0e4f0", it, spots, npcs, panels, windows=False, trim="#a050a0", signs=signs, owners=owners,
               staff=[(12.6, 1.3, 16.9, z1)] + rails, mirrors=mirrors, behind=behind)


CHURCH_ROW_Z = [-4.4 + 2.0 * r for r in range(6)]              # the pews, front (north) to back (south)
CHURCH_SEATS = [(sx * (1.7 + i), z) for z in CHURCH_ROW_Z for sx in (-1, 1) for i in range(4)]    # (x, z) of every seat
CHURCH_MY_SEAT = (-1.7, CHURCH_ROW_Z[3])                       # the aisle seat where you sit during the sermon
CHURCH_PEW_Y = 0.46                                            # height of a pew seat
CHURCH_PICKS = [(0, -1, 2), (0, 1, 0), (1, 1, 2), (1, -1, 3), (2, 1, 1), (2, -1, 2), (3, 1, 3), (3, -1, 1),
                (4, -1, 0), (4, 1, 2), (5, 1, 1), (5, -1, 3)]


CHURCH_H, CHURCH_RIDGE = 5.0, 7.6                              # its walls, the ridge of its ceiling
CHURCH_WINS = (0.0, 3.6, 7.2)                                  # the tall windows, along the east and west walls
CHURCH_PIERS = (-5.4, -1.8, 1.8, 5.4)                          # the pilasters between them


def _poly(cx, cy, rx, ry, n=8, a0=0.0, a1=2 * math.pi):
    """Points round an ellipse (n of them from angle a0 to a1; a whole one without the last)."""
    k = n if a1 - a0 >= 2 * math.pi - 1e-9 else n - 1
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / k), cy + ry * math.sin(a0 + (a1 - a0) * i / k)) for i in range(n)]


def _mosaic():
    """The picture over the altar, in a pointed frame of grey stone (after the real one): a rainbow sky, a row of
    people in robes - Mary in the middle - standing in a dark boat on blue waves."""
    art = []

    def add(pts, col, off):
        art.append(("n", pts, col, off))
    U, Y0, YS, YA = 2.7, 1.2, 4.85, 6.75                       # the picture: its half width, bottom, sides' top, point
    add([(-3.1, 0.95), (3.1, 0.95), (3.1, 4.9), (0.0, 7.1), (-3.1, 4.9)], "#8e908c", 0.016)
    add([(-U, Y0), (U, Y0), (U, YS), (0.0, YA), (-U, YS)], "#f0c24a", 0.02)      # (yellow light round its edges)

    def top(u, t):                                             # t under its top edge
        return YS - t + (YA - YS) * (1.0 - abs(u) / U)
    ue = U - 0.3
    last = 2.0
    add([(-ue, 2.6), (ue, 2.6), (ue, top(ue, last)), (0.0, top(0.0, last)), (-ue, top(ue, last))], "#8cc8b4", 0.025)
    for col, t0, t1 in (("#2f9a8a", 0.12, 0.42), ("#7a4f9a", 0.42, 0.66), ("#e48aa0", 0.66, 0.9), ("#f4ecd0", 0.9, 1.12),
                        ("#5ab06a", 1.12, 1.52), ("#4fa8d8", 1.52, last)):
        add([(-ue, top(ue, t1)), (0.0, top(0.0, t1)), (0.0, top(0.0, t0)), (-ue, top(ue, t0))], col, 0.03)
        add([(0.0, top(0.0, t1)), (ue, top(ue, t1)), (ue, top(ue, t0)), (0.0, top(0.0, t0))], col, 0.03)
    add([(0.0, 6.0), (0.2, 6.2), (0.0, 6.4), (-0.2, 6.2)], "#d8503a", 0.035)       # (the dove at the top)
    add([(-ue + 0.05, 1.3), (ue - 0.05, 1.3), (ue - 0.05, 2.35), (-ue + 0.05, 2.35)], "#2f6fb8", 0.03)    # the sea
    for i, (u, y, rx, ry) in enumerate(((-1.85, 1.45, 0.5, 0.26), (-0.8, 1.7, 0.45, 0.22), (0.4, 1.42, 0.55, 0.28),
                                        (1.6, 1.62, 0.5, 0.24), (-1.5, 2.02, 0.36, 0.18), (1.95, 2.04, 0.3, 0.16),
                                        (0.85, 2.08, 0.32, 0.14))):
        add(_poly(u, y, rx, ry, 9, 0.0, math.pi), "#8fc8f0" if i % 2 else "#f2f6f8", 0.04)
    robes = ("#b83a2e", "#3a5aa0", "#d89a3a", "#e8e4da", "#4a8a4a", "#1c2f66", "#e8e4da", "#8a3a6a", "#c8a040", "#3a7aa0", "#b85a2e")
    for i, col in enumerate(robes):                            # the people, Mary in the middle
        u = -2.25 + 0.45 * i
        add([(u - 0.19, 2.95), (u + 0.19, 2.95), (u + 0.13, 4.0), (u - 0.13, 4.0)], col, 0.045)
        add(_poly(u, 4.14, 0.16, 0.16, 10), "#f6dc6a", 0.05)
        if i == 5:
            add([(u - 0.15, 3.82), (u + 0.15, 3.82), (u + 0.14, 4.2), (u, 4.31), (u - 0.14, 4.2)], "#f4f4f0", 0.055)
        add(_poly(u, 4.12, 0.085, 0.1, 8), "#e2b98e", 0.06)
        if i != 5:
            add([(u - 0.09, 4.16), (u + 0.09, 4.16), (u + 0.06, 4.23), (u - 0.06, 4.23)], "#3a2a1e", 0.065)
    add([(-1.7, 2.15), (1.7, 2.15), (2.5, 3.05), (-2.5, 3.05)], "#4a4448", 0.07)    # the boat
    add([(-2.55, 3.0), (2.55, 3.0), (2.55, 3.1), (-2.55, 3.1)], "#6e666a", 0.075)
    return art


def _chandelier(x, z, y_ceil, y=3.2, brass="#c9b27a"):
    """A brass chandelier on its rod from the ceiling: a cross and a square of arms, eight lamps (items, glows)."""
    it = [_bx(x, z, 0.03, 0.03, y_ceil - y - 0.1, brass, y + 0.1, False), _bx(x, z, 0.1, 0.1, 0.24, brass, y - 0.1, False),
          _bx(x, z, 0.9, 0.03, 0.03, brass, y, False), _bx(x, z, 0.03, 0.9, 0.03, brass, y, False)]
    for sx in (-1, 1):
        it += [_bx(x + sx * 0.32, z, 0.025, 0.64, 0.025, brass, y + 0.005, False),
               _bx(x, z + sx * 0.32, 0.64, 0.025, 0.025, brass, y + 0.005, False)]
    glows = [_bx(x + dx, z + dz, 0.13, 0.13, 0.13, "#fff4dc", y + 0.03, False)
             for dx, dz in ((0.45, 0.0), (-0.45, 0.0), (0.0, 0.45), (0.0, -0.45), (0.32, 0.32), (0.32, -0.32), (-0.32, 0.32), (-0.32, -0.32))]
    return it, glows


def _interior_church():
    """After a photo of the real one: white walls, tall dark windows with curtains between pilasters, a red line along
    the walls; a gable ceiling of white tiles, brass chandeliers; at the front the mosaic in its pointed stone frame,
    the marble altar, two white statues, a low marble rail; a crucifix and a screen on the west wall; honey-coloured
    pews either side of an aisle of black and white diamonds."""
    w, d = 14.0, 18.0
    hw, H, RG = w / 2, CHURCH_H, CHURCH_RIDGE
    wood, dark = "#e6b070", "#c48a4c"
    it = [_bx(0.0, -7.7, 10.4, 2.6, 0.2, "#d8d2c4", 0.0, False)]                                  # the chancel step
    it += [_bx(0.0, -7.45, 2.8, 1.0, 0.012, "#9a2a2a", 0.2, False)]                               # a red rug before the altar
    it += [_bx(0.0, -8.5, 3.4, 0.8, 0.9, "#ebe7de", 0.2), _bx(0.0, -8.5, 3.5, 0.9, 0.06, "#f7f5f0", 1.1, False)]    # the altar
    it += [_bx(0.0, -8.085, 0.6, 0.02, 0.45, "#a82a2c", 0.4, False), _bx(0.0, -8.07, 0.08, 0.02, 0.34, "#d8b850", 0.455, False),
           _bx(0.0, -8.07, 0.26, 0.02, 0.07, "#d8b850", 0.6, False)]                               # (a gold cross on red)
    it += [_bx(sx * 1.3, -8.5, 0.12, 0.12, 0.34, "#f4ecc8", 1.16, False) for sx in (-1, 1)]     # candles
    it += [_bx(0.0, -7.0, 0.9, 0.7, 1.15, "#7a5a3a", 0.2), _bx(0.0, -7.0, 0.55, 0.42, 0.06, "#f1ead6", 1.35, False)]            # lectern
    for sx in (-1, 1):
        x = sx * 2.35                                                                               # the statues
        it += [_bx(x, -8.6, 0.5, 0.5, 0.9, "#d6d2c8", 0.2), _bx(x, -8.6, 0.34, 0.26, 0.92, "#f2f0ea", 1.1, False),
               _bx(x, -8.6, 0.16, 0.16, 0.2, "#f2f0ea", 2.02, False)]
        it += [_bx(sx * 5.4, -6.9, 0.7, 0.7, 0.7, "#6a4b30", 0.2), _bx(sx * 5.4, -6.9, 0.6, 0.6, 0.8, "#3f8a4a", 0.9, False)]  # plants
        it += [_bx(sx * 3.05, -6.35, 3.7, 0.2, 0.66, "#f0eee8"), _bx(sx * 3.05, -6.35, 3.8, 0.28, 0.06, "#fbfaf6", 0.66, False)]   # the rail
    it += [_bx(2.35, -8.46, 0.3, 0.02, 0.08, "#6a9ad8", 1.55, False)]                              # (Mary's blue sash)
    it += [_bx(4.6, -8.7, 0.8, 0.5, 1.0, "#6a4b30", 0.2), _bx(4.6, -8.7, 0.44, 0.36, 0.46, "#c9a040", 1.2, False)]   # the tabernacle
    for z in CHURCH_ROW_Z:
        for sx in (-1, 1):
            x = sx * 3.45
            it += [_bx(x, z, 4.7, 0.5, CHURCH_PEW_Y, wood), _bx(x, z + 0.36, 4.7, 0.1, 0.62, dark, CHURCH_PEW_Y, False)]
            it += [_bx(sx * 1.02, z + 0.08, 0.1, 0.72, 0.95, dark, 0.0, False)]                     # the end panel by the aisle
    it += _table(5.0, 7.3, 2.2, 0.9, "#caa15a")                                                   # free-food table by the entrance
    it += [_bx(5.0 + dx, 7.3 + dz, 0.3, 0.3, 0.12, col, 0.74, False) for dx, dz, col in
           ((-0.6, -0.15, "#e0b44f"), (0.0, 0.15, "#d9534f"), (0.6, -0.1, "#59b36b"))]            # trays of food
    for sx in (-1, 1):                                          # the walls: pilasters, speakers on two of them
        it += [_bx(sx * (hw - 0.125), u, 0.25, 0.5, H, "#f6f5f0", 0.0, False) for u in CHURCH_PIERS]
        it += [_bx(sx * (hw - 0.42), -1.8, 0.34, 0.38, 0.55, "#1e1e22", 2.3, False)]
    it += [_bx(-hw + 0.04, -7.6, 0.06, 0.1, 1.3, "#5a3a22", 2.4, False), _bx(-hw + 0.04, -7.6, 0.06, 0.78, 0.1, "#5a3a22", 3.28, False),
           _bx(-hw + 0.08, -7.6, 0.04, 0.12, 0.62, "#e6d6bc", 2.68, False), _bx(-hw + 0.08, -7.6, 0.04, 0.62, 0.07, "#e6d6bc", 3.25, False)]   # crucifix
    glows = [_bx(hw - 0.2, -7.6, 0.14, 0.14, 0.2, "#e0302a", 2.0, False)]                           # the red sanctuary lamp
    it += [_bx(hw - 0.1, -7.6, 0.2, 0.04, 0.04, "#2a2a2a", 2.2, False)]
    for sx in (-1, 1):                                          # the chandeliers, over the pews
        x = sx * 3.45
        for z in (-3.4, 0.6, 4.6):
            a, g = _chandelier(x, z, H + (RG - H) * (1.0 - abs(x) / hw))
            it += a
            glows += g
    art = _mosaic()
    for wl in ("e", "w"):                                       # the red line, the curtains by the windows
        art.append((wl, [(-d / 2, 2.0), (d / 2, 2.0), (d / 2, 2.05), (-d / 2, 2.05)], "#b8302a", 0.006))
        for u in CHURCH_WINS:
            for a0, a1 in ((u - 0.74, u - 0.46), (u + 0.46, u + 0.74)):
                art.append((wl, [(a0, 1.02), (a1, 1.02), (a1, 4.3), (a0, 4.3)], "#e6dcc2", 0.07))
            art.append((wl, [(u - 0.76, 4.06), (u + 0.76, 4.06), (u + 0.76, 4.32), (u - 0.76, 4.32)], "#d9ceb2", 0.075))
    art.append(("e", _poly(-3.6, 2.9, 0.8, 0.8, 20), "#ebe1c8", 0.01))                              # (a pale round mural, a gold sun)
    art.append(("e", _poly(-3.6, 2.9, 0.2, 0.2, 12), "#d8b040", 0.02))
    floor_art = [([(-0.82, -6.2), (0.82, -6.2), (0.82, 7.85), (-0.82, 7.85)], "#1e2024", 0.011),   # the aisle: dark edges,
                 ([(-0.66, -6.2), (0.66, -6.2), (0.66, 7.85), (-0.66, 7.85)], "#cfd0cb", 0.012)]    # black and white diamonds
    for k in range(8):
        zc = -5.3 + 1.75 * k
        floor_art.append(([(0.0, zc - 0.9), (0.62, zc), (0.0, zc + 0.9), (-0.62, zc)], "#2a2c30", 0.013))
        floor_art.append(([(0.0, zc - 0.62), (0.42, zc), (0.0, zc + 0.62), (-0.42, zc)], "#f2f1ec", 0.014))
    npcs = [(0.0, -7.75, 0.0, "#1c1c22", "#1c1c22", "#e6e6e6", False, "pastor")]                   # the pastor faces the congregation
    for n, (r, sx, i) in enumerate(CHURCH_PICKS):
        x, z = sx * (1.7 + i), CHURCH_ROW_Z[r]
        npcs.append((x, z + 0.06, math.pi, NPC_SHIRTS[(n * 3) % 8], NPC_PANTS[n % 4], HAIRS[n % 5], True, "nobag"))
    spots = [(0.0, -4.6, 2.4, "sp_pray", ("church",)), (5.0, 7.3, 1.8, "sp_churchfood", ("churchfood",))]
    panels = [("w", -3.6, 1.5, 2.0, 1.2, "#f4f4f2")]                                                # the screen
    wins = [(wl, u, 1.1, 1.3, 3.1) for wl in ("e", "w") for u in CHURCH_WINS]
    r = _mk(w, d, "#86918a", "#f0eee8", it, spots, npcs, panels, windows=False, ceil="#f4f3ee", trim="#3e3e44",
            h=H, gable=RG, wins=wins, art=art, floor_art=floor_art, glows=glows)
    r["seats"] = list(CHURCH_SEATS)
    return r


def _interior_nanda():
    w, d = 16.0, 12.0
    it = _counter(0.0, -4.2, 5.0, 1.0, 1.05, "#7a6a9a", "#efeaf4")
    it += [_bx(-6.0, 0.5, 2.2, 0.9, 0.5, "#6a6a9a"), _bx(6.0, 0.5, 2.2, 0.9, 0.5, "#6a6a9a"),
           _bx(-6.0, 3.5, 2.2, 0.9, 0.5, "#6a6a9a"), _bx(6.0, 3.5, 2.2, 0.9, 0.5, "#6a6a9a")]
    it += _rug(0.0, 1.5, 6.0, 4.0, "#8a7aa8")
    npcs = [_standing(0.0, -5.2, 0.0, "#f4f4f4", "#2f3a5a", "#111111"), _standing(2.0, 1.0, 1.0, "#59b36b", "#3b3b3b", "#2b2118")]
    panels = [("n", -5.0, 1.3, 2.6, 2.4, "#c9c0d8"), ("n", 5.0, 1.3, 2.6, 2.4, "#e8d9a8")]
    return _mk(w, d, "#b8b2c4", "#e2dee8", it, [], npcs, panels)


def _ellipse(cu, cy, ru, ry, n=14):
    return [(cu + ru * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _bar2(a, b, t):
    """A strip t wide from a to b (2D points) - as four points for art / floor_art / ceil_art."""
    du, dv = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(du, dv) or 1.0
    nu, nv = -dv / ln * t / 2, du / ln * t / 2
    return [(a[0] + nu, a[1] + nv), (b[0] + nu, b[1] + nv), (b[0] - nu, b[1] - nv), (a[0] - nu, a[1] - nv)]


def _union_mural(u0, u1, off):
    """The wishing wall of the Student Union's lobby (its photo): "梅竹祈福" over a branch of plum blossom, speech
    bubbles of wishes written all over it, a pink band, a panda in a scarf waving, and "NTHU" in the corner.  For the
    west wall: u = z, the left end (as you face it) is u1."""
    art, signs, k = [], [], [0]

    def put(pts, col):
        k[0] += 1
        art.append(("w", pts, col, off + 0.004 * k[0]))
    put([(u0, 0.86), (u1, 0.86), (u1, 1.5), (u0, 1.5)], "#f4cbc5")                     # the pink band
    put([(u0, 0.72), (u1, 0.72), (u1, 0.8), (u0, 0.8)], "#cde6ee")                      # a pale blue line
    put([(u1, 0.47), (u0, 0.6), (u0, 0.7), (u1, 0.57)], "#f6b27c")                       # the orange stripe
    branch = [(u1 - 0.15, 2.05), (u1 - 0.9, 1.86), (u1 - 1.7, 1.98), (u1 - 2.4, 1.8)]
    for a, b in zip(branch, branch[1:]):                                                 # the branch, its blossoms
        put(_bar2(a, b, 0.03), "#6a4a3a")
    put(_bar2((u1 - 0.9, 1.86), (u1 - 1.1, 1.62), 0.022), "#6a4a3a")
    for i, (bu, by) in enumerate(((u1 - 0.5, 1.97), (u1 - 1.25, 1.9), (u1 - 1.05, 1.66), (u1 - 2.0, 1.9), (u1 - 2.3, 1.83))):
        put(_ellipse(bu, by, 0.05, 0.05, 6), ("#e98aa6", "#f2b4c6")[i % 2])
    rnd = 7
    for i in range(34):                                                                  # the wishes, written by hand
        rnd = (rnd * 1103515245 + 12345) % 2147483648
        cu = u0 + 0.25 + (u1 - u0 - 1.2) * ((rnd >> 8) % 1000) / 1000.0
        cy = 0.95 + 1.15 * ((rnd >> 18) % 1000) / 1000.0
        ln = 0.1 + 0.15 * ((rnd >> 4) % 10) / 10.0
        put(_bar2((cu, cy), (cu - ln, cy + 0.01 * (i % 3 - 1)), 0.012), "#77767e")
    bubbles = ((u1 - 1.0, 2.2, "#f2a9c4"), (u1 - 2.1, 2.25, "#f2a9c4"), (u1 - 2.9, 2.05, "#c7b2e6"), (u0 + 0.6, 2.18, "#9fcdf0"),
               (u1 - 1.6, 1.62, "#9fcdf0"), (u1 - 2.6, 1.68, "#f2a9c4"), (u0 + 1.3, 1.82, "#c7b2e6"), (u0 + 0.5, 1.55, "#9fcdf0"),
               (u1 - 1.3, 1.15, "#9fcdf0"), (u1 - 2.2, 1.25, "#c7b2e6"), (u0 + 1.4, 1.2, "#f2a9c4"), (u1 - 3.3, 1.45, "#9fcdf0"))
    for i, (bu, by, col) in enumerate(bubbles):                                          # speech bubbles
        ru, ry = 0.2 + 0.04 * (i % 3), 0.13 + 0.02 * (i % 2)
        tip = -1 if i % 2 else 1
        put([(bu + tip * 0.06, by - ry * 0.7), (bu + tip * 0.2, by - ry - 0.09), (bu + tip * 0.14, by - ry * 0.6)], "#8a8a98")
        put(_ellipse(bu, by, ru + 0.018, ry + 0.018), "#8a8a98")
        put(_ellipse(bu, by, ru, ry), col)
        put(_bar2((bu + ru * 0.55, by + 0.03), (bu - ru * 0.55, by + 0.03), 0.014), "#6a6a76")
        put(_bar2((bu + ru * 0.45, by - 0.03), (bu - ru * 0.35, by - 0.03), 0.014), "#6a6a76")
    pu = u1 - 0.75                                                                       # the panda in a scarf
    put(_ellipse(pu, 0.62, 0.26, 0.37), "#1c1c22")
    put(_ellipse(pu, 0.62, 0.23, 0.34), "#fbfbf8")
    for du in (-0.09, 0.09):
        put(_ellipse(pu + du, 0.3, 0.08, 0.06, 8), "#1c1c22")
    put(_ellipse(pu + 0.24, 0.66, 0.06, 0.16, 8), "#1c1c22")                             # (one arm down, the other
    put(_bar2((pu - 0.17, 0.82), (pu - 0.36, 1.24), 0.09), "#1c1c22")                   # waving)
    put(_ellipse(pu - 0.37, 1.28, 0.06, 0.06, 8), "#1c1c22")
    for du in (-0.14, 0.14):
        put(_ellipse(pu + du, 1.3, 0.065, 0.065, 8), "#1c1c22")
    put(_ellipse(pu, 1.12, 0.21, 0.19), "#1c1c22")
    put(_ellipse(pu, 1.12, 0.19, 0.17), "#fbfbf8")
    for du in (-0.07, 0.07):
        put(_ellipse(pu + du, 1.13, 0.045, 0.06, 8), "#1c1c22")
    put(_ellipse(pu, 1.05, 0.03, 0.02, 6), "#1c1c22")
    put([(pu + 0.22, 0.88), (pu - 0.22, 0.88), (pu - 0.2, 0.98), (pu + 0.2, 0.98)], "#d9a441")   # the scarf
    put([(pu + 0.16, 0.55), (pu + 0.04, 0.55), (pu + 0.06, 0.92), (pu + 0.17, 0.92)], "#c99231")
    signs.append(("w", u1 - 0.8, 2.22, "梅竹祈福", 7, "#2a2224", off + 0.004 * k[0] + 0.01))
    signs.append(("w", u0 + 0.75, 0.58, "梅竹工作會", 3, "#3a3434", off + 0.004 * k[0] + 0.01))
    signs.append(("w", u0 + 0.75, 0.3, "NTHU", 14, "#1a1a1e", off + 0.004 * k[0] + 0.01, True))
    return art, signs


def _interior_club():
    """Student Union, where the clubs meet - its lobby after the photo: a terrazzo floor, a suspended ceiling with
    four sunken pyramid coffers in the middle, a wall of glass in navy frames round the door, the wishing wall
    "梅竹祈福" (_union_mural) by the west wall; the clubs' sign-up counter, meeting tables, a basketball hoop, a guitar
    and the clubs' posters."""
    w, d = 16.0, 11.0
    navy = "#1f2a48"
    it = _counter(-4.5, -4.3, 4.4, 1.0, 1.0, "#2c3a5e", "#f2f2ee")
    it += [_bx(-4.5, -4.75, 0.9, 0.08, 0.5, "#1c1c24", 1.1, False)]
    items, stools = _dining([-5.5, -2.0, 2.0, 5.5], [0.4, 3.0], 0.72, "#b9966a")
    it += items
    it += [_bx(7.55, -2.2, 0.12, 0.12, 3.0, "#555560"), _bx(7.4, -2.2, 0.08, 1.3, 0.9, "#f4f4f4", 2.3, False),
           _bx(7.2, -2.2, 0.4, 0.4, 0.05, "#e8742a", 2.35, False)]                                  # basketball hoop
    it += [_bx(4.6, -4.7, 0.9, 0.5, 0.7, "#5a3e28"), _bx(4.6, -4.7, 0.3, 0.12, 1.0, "#d9a05a", 0.7, False)]   # a guitar on a stand
    it += _shelf(7.4, 2.4, 0.6, 3.2, 1.6, "#5a3e28", ("#4f86e0", "#59b36b", "#d9534f", "#e0b44f"))
    mz0, mz1 = 0.5, 4.7                                        # the wishing wall: a white wall standing by the west wall
    it += [_bx(-w / 2 + 0.2, (mz0 + mz1) / 2, 0.3, mz1 - mz0, 2.5, "#f6f4ee")]
    art, signs = _union_mural(mz0 + 0.05, mz1 - 0.05, 0.352)
    ceil = []                                                  # the coffers: each a square sunk into the ceiling, its
    for cx in (-0.85, 0.85):                                   # four sides sloping up to a flat top (shades of grey)
        for cz in (-1.85, -0.15):
            o, i_ = 0.8, 0.36
            O = [(cx - o, cz - o), (cx + o, cz - o), (cx + o, cz + o), (cx - o, cz + o)]
            I = [(cx - i_, cz - i_), (cx + i_, cz - i_), (cx + i_, cz + i_), (cx - i_, cz + i_)]
            for j, col in enumerate(("#b4b4b0", "#9c9c99", "#a8a8a5", "#c2c2be")):     # north, east, south, west sides
                ceil.append(([O[j], O[(j + 1) % 4], I[(j + 1) % 4], I[j]], col, 0.008))
            ceil.append((I, "#cfcfcb", 0.008))
    ceil.append(([(-1.72, -2.72), (1.72, -2.72), (1.72, 0.72), (-1.72, 0.72)], "#e2e2de", 0.006))   # (their frame)
    for vx, vz in ((-4.2, 3.2), (4.2, -4.55), (4.2, 3.2)):    # air vents
        ceil.append(([(vx - 0.55, vz - 0.28), (vx + 0.55, vz - 0.28), (vx + 0.55, vz + 0.28), (vx - 0.55, vz + 0.28)], "#8e9094", 0.008))
        for j in range(6):
            sx = vx - 0.45 + j * 0.18
            ceil.append(([(sx - 0.03, vz - 0.22), (sx + 0.03, vz - 0.22), (sx + 0.03, vz + 0.22), (sx - 0.03, vz + 0.22)], "#c9cbce", 0.011))
    for lx, lz in ((-3.4, -0.9), (3.4, -0.9), (0.0, 2.6), (0.0, -4.4), (-4.2, -4.4)):   # round downlights
        ceil.append((_ellipse(lx, lz, 0.13, 0.13, 10), "#fff4d8", 0.01))
    wins = [("s", u, 0.12, 2.0, 2.56) for u in (-6.7, -4.5, -2.3, 2.3, 4.5, 6.7)]      # the glass wall, its transoms
    wins += [("s", u, 2.84, 2.0, 0.34) for u in (-6.7, -4.5, -2.3, 2.3, 4.5, 6.7)]
    npcs = [_standing(-4.5, -5.15, 0.0, "#f4f4f4", "#3b3b3b", "#2b2118")] + _npcs(stools, [1, 4, 10, 13])
    spots = [(-4.5, -2.9, 2.4, "sp_clubjoin", ("clubjoin",)),
             (0.0, -1.5, 3.6, "sp_clubmeet", ("club_code", "club_sport", "club_music", "club_intl"))]
    panels = [("n", -4.5, 1.9, 3.4, 0.9, "#2c3a5e"), ("n", 2.4, 1.3, 2.4, 1.6, "#4f86e0"), ("n", 5.4, 1.3, 2.2, 1.6, "#f08a4b"),
              ("w", -1.0, 1.3, 2.6, 1.4, "#a65fd0"), ("e", 2.4, 1.3, 2.6, 1.4, "#59b36b")]
    signs += [("n", -4.5, 2.35, "CLUBS", 12)]
    return _mk(w, d, "#8f8682", "#ebe8da", it, spots, npcs, panels, trim=navy, signs=signs, wins=wins, tiles=0.6,
               ceil="#f2f1ec", art=art, ceil_art=ceil)


# ---------- the Gymnasium: four floors, the same size, joined by the stairs in the south-west corner ----------
GYM_W, GYM_D = 22.0, 16.0
GYM_STAIRS = (-9.3, 2.4, 1.7)                  # where you take the stairs (the same spot on every floor)
GYM_TOP = 3                                    # the top floor (0 = 1F, the ground floor)
GYM_COL = ("#d9534f", "#4f86e0", "#59b36b", "#e0b44f")        # each floor's colour (its sign, the board in the hall)
GYM_NAMES = ("1F  FITNESS", "2F  TABLE TENNIS", "3F  VOLLEYBALL", "4F  BASKETBALL")   # (on the walls)


def _gym_stairs(floor):
    """The stairwell of a floor: the flight up along the west wall (not on the top floor) and, beside it behind a
    railing, the opening of the flight down (not on the ground floor).  The flights take turns at x = -10.2 and -8.6,
    so a floor's opening is right above the flight up of the floor below."""
    it = []
    up_x, down_x = (-10.2, -8.6) if floor % 2 == 0 else (-8.6, -10.2)
    if floor < GYM_TOP:
        for i in range(8):                                     # up: rising towards the south wall
            z0 = 3.4 + i * 0.5
            z1 = GYM_D / 2 if i == 7 else z0 + 0.5
            it.append(_bx(up_x, (z0 + z1) / 2, 1.4, z1 - z0, 0.42 + i * 0.36, "#a4acb6" if i % 2 else "#98a0aa"))
    if floor > 0:                                              # down: the steps below, seen through the opening
        for i in range(8):
            z0 = 3.4 + i * 0.55
            it.append(_bx(down_x, z0 + 0.275, 1.4, 0.55, 0.015, "#3a3e46" if i % 2 else "#5a606a", 0.0, False))
        it.append(_bx(down_x, 3.35, 1.5, 0.07, 1.0, "#3f6a96"))                       # the railing round it
        it.append(_bx(down_x + 0.75, 5.7, 0.07, 4.6, 1.0, "#3f6a96"))
        it.append(_bx(down_x - 0.75, 5.7, 0.07, 4.6, 1.0, "#3f6a96"))
    return it


def _gym_floor(floor, base, wall, it, spots, npcs, panels, stages, mirrors=(), **kw):
    """A floor of the Gymnasium: its sport's room, the stairwell, the floor's sign by the stairs - and on the ground
    floor the entrance hall along the south wall (reception, the board of the floors, a drinks machine, benches)."""
    signs = [("w", 1.6, 1.85, GYM_NAMES[floor], 10)]
    panels = [("w", 1.6, 1.45, 2.6, 0.8, GYM_COL[floor])] + list(panels)
    it, npcs = _gym_stairs(floor) + list(it), list(npcs)
    if floor == 0:
        it += _counter(6.5, 5.4, 3.2, 0.9, 1.05, "#3f6a96", "#eef2f6")                                # reception
        it += [_bx(6.5, 5.75, 0.8, 0.08, 0.45, "#1c1c24", 1.11, False)]
        it += [_bx(10.5, 3.6, 0.8, 1.0, 1.9, "#d9534f"), _bx(10.08, 3.6, 0.04, 0.8, 1.1, "#f4f4f4", 0.6, False)]   # drinks
        it += [_bx(3.0, 7.45, 2.4, 0.5, 0.45, "#6a6a72"), _bx(-4.0, 7.45, 2.4, 0.5, 0.45, "#6a6a72")]   # benches
        npcs.append(_standing(6.5, 6.4, math.pi, "#3f6a96", "#2f3a5a", "#2b2118"))                    # at reception
        panels += [("s", -4.0, 1.0, 2.6, 1.75, "#2f3a4a"), ("s", 6.5, 2.0, 3.2, 0.62, "#3f6a96")]
        panels += [("s", -4.0, 1.12 + 0.4 * i, 2.3, 0.3, GYM_COL[i]) for i in range(4)]
        signs += [("s", -4.0, 1.27 + 0.4 * i, GYM_NAMES[i], 7) for i in range(4)] + [("s", 6.5, 2.31, "GYMNASIUM", 13)]
    return _mk(GYM_W, GYM_D, base, wall, it, spots, npcs, panels, trim="#3f6a96", door=floor == 0,
               stairs=GYM_STAIRS, stages=stages, signs=signs, label=f"gym_fl{floor}", mirrors=mirrors, **kw)


def _dumbbell_rack(x, z0, z1):
    """The rack of dumbbells under the mirror wall, facing west: x its middle, z0 ... z1 its ends.  Two steps of round
    rails, tilted towards you, on three steel frames; on them the dumbbells side by side, in pairs from the lightest
    (above, at the north end) to the heaviest (below, at the south end).  Returns (boxes, rails, rods, the pair in the
    middle of the upper step: the one you lift)."""
    frame, tilt, r, by = "#8d939c", 0.2, 0.016, 0.018          # (r: of a rail; by: between the two of a pair)
    cs, sn = math.cos(tilt), math.sin(tilt)
    boxes, bars, rods, mine = [_bx(x + 0.26, (z0 + z1) / 2, 0.03, z1 - z0, 0.05, frame, 0.17, False)], [], [], []
    steps = [(x - 0.08, 0.36, [(0.148 + 0.005 * i, 0.052 + 0.003 * i) for i in range(9)]),
             (x + 0.10, 0.74, [(0.10 + 0.004 * i, 0.032 + 0.002 * i) for i in range(11)])]
    for k, (cx, cy, sizes) in enumerate(steps):

        def at(a, n, z, cx=cx, cy=cy):                         # a metres up the slope (to the wall), n metres out of it
            return cx + a * cs - n * sn, cy + a * sn + n * cs, z
        rods += [(at(a, 0.0, z0), at(a, 0.0, z1), 2 * r, frame) for a in (-0.104, 0.104)]    # (under the weights)
        gap = (z1 - z0 - 0.12 - sum(2 * h + by for h, _t in sizes)) / (len(sizes) - 1)
        z = z0 + 0.06
        for i, (h, t) in enumerate(sizes):
            pair = mine if k == 1 and i == len(sizes) // 2 else rods
            for zc in (z + h / 2, z + h * 1.5 + by):
                pair += [(at(a, r + h / 2, zc), at(b, r + h / 2, zc), w, col) for a, b, w, col in dumbbell(h, t)]
            z += 2 * h + by + gap
        for zf in (z0 + 0.03, (z0 + z1) / 2, z1 - 0.03):       # the arm of each frame under them, from its post
            bars.append((at((x + 0.26 - cx) / cs, -r - 0.02, zf), at(-0.15, -r - 0.02, zf), 0.04, frame))
    for zf in (z0 + 0.03, (z0 + z1) / 2, z1 - 0.03):           # the frames: a foot, a post, a short leg in front
        boxes += [_bx(x, zf, 0.6, 0.05, 0.04, frame, 0.0, False), _bx(x + 0.26, zf, 0.04, 0.05, 0.74, frame, 0.04, False),
                  _bx(x - 0.2, zf, 0.04, 0.04, 0.26, frame, 0.04, False)]
    return boxes, bars, rods, mine


def _barbell(x, y, z, *plates):
    """A barbell across (along x), its middle at (x, y, z), as rods: the bar; at each end the plates [(from the middle, how
    thick, how big across, colour)] and a collar."""
    out = [((x - 0.95, y, z), (x + 0.95, y, z), 0.03, STEEL)]
    for s in (-1, 1):
        out += [((x + s * u, y, z), (x + s * (u + t), y, z), w, col) for u, t, w, col in plates]
        u = plates[-1][0] + plates[-1][1]
        out.append(((x + s * u, y, z), (x + s * (u + 0.025), y, z), 0.06, STEEL))
    return out


def _gym_fitness(floor):
    """The fitness room - treadmills along the north wall, a mirror wall with the dumbbells, a weight bench, a squat
    rack, exercise bikes, lockers and mats."""
    it = []
    for x in (-6.0, -3.5, -1.0, 1.5, 4.0):                     # treadmills
        it += [_bx(x, -6.4, 0.8, 1.9, 0.06, "#2c2c34"), _bx(x, -6.4, 0.55, 1.7, 0.01, "#4a4a52", 0.06, False),
               _bx(x - 0.35, -7.3, 0.06, 0.06, 1.2, "#555560"), _bx(x + 0.35, -7.3, 0.06, 0.06, 1.2, "#555560"),
               _bx(x, -7.3, 0.8, 0.3, 0.14, "#1c1c24", 1.1, False)]
    boxes, bars, rods, pair = _dumbbell_rack(10.4, -3.0, 1.0)                                        # the dumbbells
    it += boxes
    it += [_bx(4.5, 1.8, 0.45, 1.4, 0.45, "#2c2c34")] + [_bx(4.5 + sx * 0.5, 1.2, 0.08, 0.08, 1.19, "#555560") for sx in (-1, 1)]
    rods += _barbell(4.5, 1.205, 1.2, (0.76, 0.05, 0.40, "#24242a"), (0.81, 0.035, 0.28, IRON))      # weight bench
    for sx in (-1, 1):                                                                               # squat rack: the
        it += [_bx(sx * 0.6, z, 0.08, 0.08, 2.2, "#555560") for z in (0.4, 1.6)]                     # barbell lies on
        bars.append(((sx * 0.6, 1.39, 0.4), (sx * 0.6, 1.39, 1.6), 0.05, "#555560"))                 # its two arms
    rods += _barbell(0.0, 1.43, 1.0, (0.78, 0.05, 0.45, RED), (0.83, 0.035, 0.32, IRON))
    for x in (-5.5, -3.5):                                                                           # exercise bikes
        it += [_bx(x, 5.6, 0.35, 1.1, 0.5, "#3a3a44"), _bx(x, 5.95, 0.3, 0.3, 0.08, "#1c1c24", 0.85, False),
               _bx(x, 5.15, 0.08, 0.08, 1.0, "#555560"), _bx(x, 5.15, 0.5, 0.06, 0.06, "#1c1c24", 1.0, False)]
    it += [_bx(-10.6, -4.0, 0.7, 6.0, 2.0, "#6a7a8a")]                                               # lockers
    it += [_bx(-10.24, -6.6 + 0.75 * i, 0.02, 0.04, 1.9, "#4a5a6a", 0.05, False) for i in range(8)]
    it += [_rug(-2.6 + 1.1 * i, 3.4, 0.8, 1.8, c)[0] for i, c in enumerate(("#59b36b", "#a65fd0", "#4f86e0"))]   # mats
    it += [_bx(9.6, 7.5, 0.4, 0.4, 1.2, "#e8f0f4")]                                                 # water
    npcs = [_standing(-6.0, -6.2, math.pi, "#d9534f", "#2f3a5a", "#111111"), _standing(1.5, -6.2, math.pi, "#59b36b", "#3b3b3b", "#2b2118"),
            _standing(0.0, 2.3, math.pi, "#e0b44f", "#2f3a5a", "#6b4a2b"), _standing(-9.4, -2.5, -math.pi / 2, "#4f86e0", "#38506b", "#111111")]
    spots = [(8.9, -1.0, 1.8, "sp_fit", ("gym_fit",))]
    panels = [("e", -1.0, 0.25, 6.0, 2.5, "#cfe0ea"), ("n", 8.0, 2.0, 2.4, 1.0, "#e0b44f")]          # the mirror wall
    return _gym_floor(floor, "#3a3f48", "#e6e9ee", it, spots, npcs, panels, {"lift": (8.9, -1.0, -math.pi / 2)},
                      mirrors=[(GYM_W / 2 - 0.06, 1.5, -1.0, -1, 0, 5.9, 2.42)], rails=bars, rods=rods, away={"lift": pair},
                      blocks=[(10.1, -3.0, 10.7, 1.0)])


# The basketball hall (4F) is taller than the other floors, its hoops as real ones (rig.HEIGHT: people are 1.83 m): the
# rim 3.05 m up, 0.45 m across, its middle 0.375 m out from the backboard, which hangs 1.2 m inside the baseline; the
# free-throw line 4.6 m out from the board.  The free throws (nthu/freethrow.py) are at the west hoop; the rings and
# the nets are drawn every frame (nthu3d/freethrow.py: they move when the ball goes through).
BB_FLOOR, BB_H = 3, 6.5                        # the floor of the basketball hall, how high it is
BB_CZ = -2.4                                   # the middle of the court (z); it is x -10.7 ... 10.7, z -6.6 ... 1.8
BB_BASE, BB_BOARD = 10.7, 9.5                  # |x| of the baselines, of the backboards' faces
BB_HOOP = BB_BOARD - 0.375                     # |x| of the middle of a rim
BB_RIM_Y, BB_RIM_R = 3.05, 0.234               # the rim: how high, its radius (to the middle of its bar)
BB_BOARD_Y, BB_BOARD_HW, BB_BOARD_H = 2.9, 0.9, 1.05   # the backboard: its bottom edge, half its width, its height
BB_FT = BB_BOARD - 4.6                         # |x| of the free-throw lines


def _bb_arc(cx, cz, r, a0, a1, n, w=0.08, y=0.017, col="#f4f4f4"):
    """A painted arc on the floor, as floor_art quads."""
    out = []
    for i in range(n):
        t0, t1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        pts = [(cx + (r - w / 2) * math.cos(t0), cz + (r - w / 2) * math.sin(t0)), (cx + (r + w / 2) * math.cos(t0), cz + (r + w / 2) * math.sin(t0)),
               (cx + (r + w / 2) * math.cos(t1), cz + (r + w / 2) * math.sin(t1)), (cx + (r - w / 2) * math.cos(t1), cz + (r - w / 2) * math.sin(t1))]
        out.append((pts, col, y))
    return out


def _gym_basketball(floor):
    """The indoor basketball hall: the court with its keys and free-throw lines, a hoop on a bracket from each end wall,
    bleachers, a scoreboard and a rack of balls."""
    cz, line, metal, red = BB_CZ, "#f4f4f4", "#555560", "#d9402e"
    it = [_bx(0.0, z, 2 * BB_BASE + 0.08, 0.08, 0.015, line, 0.0, False) for z in (-6.6, 1.8)]       # sidelines
    it += [_bx(x, cz, 0.08, 8.48, 0.015, line, 0.0, False) for x in (-BB_BASE, 0.0, BB_BASE)]        # baselines, middle
    key_l = BB_BASE - BB_FT
    for sx in (-1, 1):
        it += [_bx(sx * (BB_FT + key_l / 2), cz, key_l, 3.6, 0.012, "#c0603e", 0.0, False),         # the key (under the lines)
               _bx(sx * BB_FT, cz, 0.08, 3.6, 0.018, line, 0.0, False)]                              # the free-throw line
        it += [_bx(sx * (BB_FT + key_l / 2), cz + sz * 1.8, key_l, 0.08, 0.018, line, 0.0, False) for sz in (-1, 1)]
        it += [_bx(sx * (11.0 - 0.05), cz, 0.1, 1.0, 0.85, metal, 3.1, False)]                      # the bracket: a plate on
        back = BB_BOARD + 0.09                                                                       # the wall, its arms to
        for dz in (-0.45, 0.45):                                                                     # the back of the board
            it += [_bx(sx * (back + 11.0) / 2, cz + dz, 11.0 - back, 0.08, 0.1, metal, y, False) for y in (3.2, 3.75)]
        it += [_bx(sx * (BB_BOARD + 0.06), cz, 0.03, 2 * BB_BOARD_HW + 0.06, BB_BOARD_H + 0.06, "#1c1c24", BB_BOARD_Y - 0.03, False),
               _bx(sx * (BB_BOARD + 0.025), cz, 0.05, 2 * BB_BOARD_HW, BB_BOARD_H, "#f4f6f8", BB_BOARD_Y, False)]   # the board
        fx = sx * (BB_BOARD - 0.006)                                                                 # its square, round
        it += [_bx(fx, cz, 0.01, 0.59, 0.05, red, y, False) for y in (BB_RIM_Y, BB_RIM_Y + 0.4)]     # the rim's place
        it += [_bx(fx, cz + dz, 0.01, 0.05, 0.45, red, BB_RIM_Y, False) for dz in (-0.27, 0.27)]
        it += [_bx(sx * (BB_BOARD - 0.07), cz, 0.14, 0.16, 0.06, "#e8742a", BB_RIM_Y - 0.06, False)]   # the rim's bracket
    it += [_bx(0.0, -7.6, 12.0, 0.7, 0.8, "#6a7a90"), _bx(0.0, -7.0, 12.0, 0.5, 0.45, "#8a9ab0")]   # bleachers
    it += [_bx(10.4, 4.0, 0.6, 1.4, 0.7, metal)]                                                     # a rack of balls
    it += [_bx(10.4, 3.6 + 0.4 * i, 0.3, 0.3, 0.3, "#e8742a", 0.7, False) for i in range(3)]
    it += [_bx(3.0, 7.45, 2.4, 0.5, 0.45, "#6a6a72")]
    art = _bb_arc(0.0, cz, 1.8, 0.0, 2 * math.pi, 32)                                                # the centre circle,
    for sx in (-1, 1):                                                                               # the free-throw circles
        art += _bb_arc(sx * BB_FT, cz, 1.8, math.pi / 2, 3 * math.pi / 2, 16) if sx > 0 else _bb_arc(sx * BB_FT, cz, 1.8, -math.pi / 2, math.pi / 2, 16)
    npcs = [_standing(-1.8, -5.6, 2.6, "#d9534f", "#2f3a5a", "#111111"), _standing(1.2, 0.9, -2.2, "#e0b44f", "#3b3b3b", "#6b4a2b"),
            _standing(2.4, -0.2, -2.5, "#4f86e0", "#3b3b3b", "#2b2118"),
            (-2.5, -7.0, 0.0, NPC_SHIRTS[2], NPC_PANTS[1], HAIRS[3], True), (3.5, -7.0, 0.0, NPC_SHIRTS[5], NPC_PANTS[0], HAIRS[1], True)]
    spots = [(4.6, cz, 2.6, "sp_bball", ("gym_bball",)), (-(BB_FT - 0.25), cz, 1.6, "sp_ft", ("gym_ft",))]
    panels = [("n", 0.0, 3.9, 3.2, 1.0, "#1c1c24"), ("n", -0.9, 4.15, 0.8, 0.5, "#e84a3a"), ("n", 0.9, 4.15, 0.8, 0.5, "#e84a3a"),
              ("n", -7.5, 3.9, 2.0, 0.9, "#d9534f"), ("n", 7.5, 3.9, 2.0, 0.9, "#4f86e0")]          # scoreboard, banners
    wins = [(wl, u, 4.3, 1.8, 1.4) for wl in ("e", "w") for u in (-6.3, 1.4, 5.4)]                  # high windows
    return _gym_floor(floor, "#c99a5e", "#e4e8ee", it, spots, npcs, panels, {"exercise": (5.0, cz, math.pi / 2)},
                      h=BB_H, floor_art=art, wins=wins)


def _gym_volleyball(floor):
    """The volleyball court (a net across the middle), the teams' benches, the referee's stand, a ball cart."""
    cz, line = -2.4, "#f4f4f4"                                 # the court: x -8 ... 8, z -6.4 ... 1.6
    it = [_bx(0.0, z, 16.1, 0.1, 0.015, line, 0.0, False) for z in (-6.4, 1.6)]
    it += [_bx(x, cz, 0.1, 7.9, 0.015, line, 0.0, False) for x in (-8.0, -2.7, 0.0, 2.7, 8.0)]
    for x0, x1, col in ((-7.95, -2.75, "#d9803a"), (-2.65, -0.05, "#e8a04a"), (0.05, 2.65, "#e8a04a"), (2.75, 7.95, "#d9803a")):
        it.append(_bx((x0 + x1) / 2, cz, x1 - x0, 7.9, 0.015, col, 0.0, False))
    it += [_bx(0.0, z, 0.14, 0.14, 2.5, "#555560") for z in (-7.0, 2.2)]                              # the net
    it += [_bx(0.0, cz, 0.04, 9.0, 0.82, "#8a929e", 1.48), _bx(0.0, cz, 0.05, 9.0, 0.08, "#f4f4f4", 2.3, False)]
    it += [_bx(0.0, 2.9, 0.7, 0.7, 1.3, "#5a6a80"), _bx(0.0, 2.9, 0.5, 0.5, 0.08, "#2c2c34", 1.3, False)]   # referee
    it += [_bx(sx * 4.5, -7.5, 3.2, 0.5, 0.45, "#6a6a72") for sx in (-1, 1)]                         # benches
    it += [_bx(9.6, 3.6, 1.0, 0.7, 0.7, "#555560")]                                                   # the ball cart
    it += [_bx(9.3 + 0.3 * i, 3.6, 0.28, 0.28, 0.28, ("#f4f4f4", "#e0c040", "#4f86e0")[i], 0.7, False) for i in range(3)]
    npcs = [_standing(-6.5, -4.5, 1.3, "#59b36b", "#2f3a5a", "#111111"), _standing(-6.4, 0.6, 1.9, "#59b36b", "#3b3b3b", "#2b2118"),
            _standing(2.5, -4.0, -1.6, "#d9534f", "#2f3a5a", "#6b4a2b"), _standing(5.5, -1.0, -1.5, "#d9534f", "#3b3b3b", "#111111"),
            _standing(3.0, 0.5, -1.7, "#d9534f", "#38506b", "#2b2118"),
            (4.0, -7.5, 0.0, NPC_SHIRTS[4], NPC_PANTS[2], HAIRS[0], True)]
    spots = [(-4.5, cz, 2.6, "sp_vball", ("gym_vball",))]
    panels = [("n", -4.5, 2.2, 2.0, 0.9, "#59b36b"), ("n", 4.5, 2.2, 2.0, 0.9, "#d9534f"), ("n", 0.0, 1.9, 1.6, 1.0, "#f4f4f4")]
    return _gym_floor(floor, "#4a72a8", "#e8ecf2", it, spots, npcs, panels, {"volley": (-4.5, -1.8, math.pi / 2)})


def _tt_table(x, z):
    """A table tennis table, long east-west: its top, the white middle line, the net, the legs."""
    return [_bx(x, z, 2.7, 1.5, 0.05, "#1f5a8a", 0.71, False), _bx(x, z, 2.7, 0.03, 0.006, "#f4f4f4", 0.76, False),
            _bx(x, z, 0.03, 1.64, 0.14, "#2c2c34", 0.76, False), _bx(x, z, 0.035, 1.64, 0.02, "#f4f4f4", 0.9, False)] + \
           [_bx(x + dx, z, 0.1, 1.2, 0.71, "#2c2c34") for dx in (-1.0, 0.0, 1.0)]


def _gym_table_tennis(floor):
    """Table tennis - six tables in two rows, a bench to wait on."""
    it, npcs = [], []
    for z in (-5.2, -0.6):
        for x in (-4.5, 1.5, 7.5):
            it += _tt_table(x, z)
    it += [_bx(0.0, -7.5, 4.0, 0.5, 0.45, "#6a6a72"), _bx(3.0, 6.4, 3.0, 0.5, 0.45, "#6a6a72")]
    for x, z in ((1.5, -0.6), (-4.5, -5.2), (7.5, -5.2), (7.5, -0.6)):          # people playing at four tables
        npcs += [_standing(x - 1.95, z, math.pi / 2, NPC_SHIRTS[int(x + z) % 8], NPC_PANTS[0], HAIRS[1]),
                 _standing(x + 1.95, z, -math.pi / 2, NPC_SHIRTS[int(x - z) % 8], NPC_PANTS[2], HAIRS[3])]
    npcs += [_standing(-2.55, -0.6, -math.pi / 2, "#e07fb0", "#2f3a5a", "#111111"),   # your opponent (at -4.5, -0.6)
             (-0.5, -7.5, 0.0, NPC_SHIRTS[6], NPC_PANTS[1], HAIRS[2], True)]
    spots = [(-6.45, -0.6, 1.5, "sp_tt", ("gym_tt",))]
    panels = [("n", -4.5, 2.0, 2.4, 1.0, "#59b36b"), ("n", 4.5, 2.0, 2.4, 1.0, "#4f86e0")]
    return _gym_floor(floor, "#a0483e", "#ecebe6", it, spots, npcs, panels, {"pingpong": (-6.45, -0.6, math.pi / 2)})


# buildings with several floors (0 = the ground floor, with the door): the Gymnasium, 1F to 4F (data.SPORTS)
FLOORS = {"gym": [_gym_fitness(0), _gym_table_tennis(1), _gym_volleyball(2), _gym_basketball(3)]}


def _interior_hospital():
    """Hospital: three beds behind curtains (yours is the first), a reception counter, a waiting area."""
    w, d = 18.0, 12.0
    it = []
    for bx in (-6.5, -3.0, 0.5):
        it += _bed(bx, "#b4bec4", "#eef2f4", "#9aa7ae")
    it += [_bx(cx, -3.0, 0.06, 2.9, 1.9, "#a8d4e6", 0.0, False) for cx in (-4.75, -1.25, 2.25)]            # curtains
    it += _counter(5.0, -4.3, 5.0, 1.0, 1.0, "#e8f0f4", "#ffffff")
    it += [_bx(6.6, -4.35, 0.5, 0.4, 0.4, "#3a3a46", 1.06, False)]
    it += [_bx(-5.5, 2.0, 5.0, 0.5, 0.45, "#6a8aa8"), _bx(-5.5, 3.6, 5.0, 0.5, 0.45, "#6a8aa8")]            # waiting chairs
    it += _rug(0.0, 0.2, 4.0, 2.4, "#9fc4d8")
    it += _shelf(8.2, 0.5, 0.6, 3.6, 1.9, "#cfd8dc", ("#e8f4f8", "#d9534f", "#6fb6d9"))
    it += [_bx(7.8, 4.6, 0.7, 0.7, 0.7, "#6a4b30", 0.2), _bx(7.8, 4.6, 0.6, 0.6, 0.8, "#3f8a4a", 0.9, False)]
    npcs = [_standing(5.0, -5.15, 0.0, "#ffffff", "#9ac6d8", "#2b2118"), _standing(2.4, 1.2, 2.6, "#f4f4f4", "#3b3b3b", "#111111")]
    spots = [(5.0, -2.8, 3.0, "sp_clinic", ("doctor", "counsel"))]
    panels = [("n", 5.0, 1.8, 2.0, 1.3, "#f4f4f4"), ("n", 5.0, 1.9, 0.36, 1.1, "#d9534f"), ("n", 5.0, 2.27, 1.1, 0.36, "#d9534f"),
              ("e", -2.0, 1.3, 2.6, 1.4, "#9ad0c0"), ("w", 2.0, 1.3, 2.6, 1.4, "#e8d9a8")]
    return _mk(w, d, "#dfe6ea", "#eef4f6", it, spots, npcs, panels, trim="#9ab0b8", bed=(-6.5, BED_Z), beds=[(bx, BED_Z, "#6fb6d9") for bx in (-6.5, -3.0, 0.5)],
               stages={"doctor": (3.75, -2.5, math.pi / 2), "counsel": (-5.5, 2.0, 0.0)})


SALON_STATIONS = (0.4, 1.8, 3.2)               # Long Ka's three chairs, each before its mirror on the north wall
SALON_SEAT = (SALON_STATIONS[1], -2.5)          # yours: the middle one (you face the mirror)
SALON_GOLD = "#d9a93e"


def _salon_chair(x, z):
    """A barber's chair facing north: a round chrome foot, a black seat with its arms, a high black back."""
    return [_bx(x, z, 0.56, 0.56, 0.04, "#c4c8ce", 0.0, False), _bx(x, z, 0.12, 0.12, 0.32, "#b8bcc4", 0.04, False),
            _bx(x, z, 0.62, 0.6, 0.14, "#1b1b1f", 0.36), _bx(x, z + 0.3, 0.6, 0.12, 0.6, "#1b1b1f", 0.48, False),
            _bx(x, z - 0.42, 0.4, 0.2, 0.05, "#b8bcc4", 0.12, False)] + \
           [_bx(x + s * 0.31, z + 0.03, 0.08, 0.5, 0.22, "#1b1b1f", 0.5, False) for s in (-1, 1)]


def _salon_logo(cu, cy, k, off):
    """The winged gold logo of Long Ka (as on its sign: nthu3d/salon.py) as art for the north wall: a ring, a crown
    on it, five feathers each side.  -> art entries."""
    art, n = [], [0]

    def put(pts):
        n[0] += 1
        art.append(("n", pts, SALON_GOLD, off + 0.002 * n[0]))
    ring = 24
    for i in range(ring):
        a0, a1 = 2 * math.pi * i / ring, 2 * math.pi * (i + 1) / ring
        put([(cu + 0.17 * k * math.cos(a0), cy + 0.17 * k * math.sin(a0)), (cu + 0.205 * k * math.cos(a0), cy + 0.205 * k * math.sin(a0)),
             (cu + 0.205 * k * math.cos(a1), cy + 0.205 * k * math.sin(a1)), (cu + 0.17 * k * math.cos(a1), cy + 0.17 * k * math.sin(a1))])
    cb = cy + 0.215 * k
    put([(cu - 0.12 * k, cb), (cu + 0.12 * k, cb), (cu + 0.12 * k, cb + 0.05 * k), (cu - 0.12 * k, cb + 0.05 * k)])
    for dx, h in ((-0.1, 0.1), (0.0, 0.14), (0.1, 0.1)):
        put([(cu + (dx - 0.035) * k, cb + 0.05 * k), (cu + (dx + 0.035) * k, cb + 0.05 * k), (cu + dx * k, cb + (0.05 + h) * k)])
    for sg in (-1, 1):
        for i in range(5):
            iu, iy = cu + sg * 0.19 * k, cy + (0.12 - 0.05 * i) * k
            ou, oy = cu + sg * (0.75 - 0.08 * i) * k, cy + (0.34 - 0.07 * i) * k
            put([(iu, iy - 0.045 * k), (ou, oy - 0.025 * k), (ou, oy + 0.025 * k), (iu, iy + 0.045 * k)])
    return art


def _salon_stairs(x0, x1, z_front, n, rise, run):
    """The stairs up to the flats, along the west wall: dark grey steps from the front of the room towards the back
    (into the ceiling), a wall under them, and on their open side the wrought-iron railing - balusters, a hand rail,
    a lower rail and a lattice of slanting bars between them.  -> (items, rails, the steps' rectangle)."""
    it, rails = [], []
    cx, w = (x0 + x1) / 2, x1 - x0
    xr = x1 - 0.03                                             # (the railing, on the room's side)
    top = lambda i: rise * (i + 1)                            # noqa: E731  (the top of step i, 0 = the lowest)
    zc = lambda i: z_front - run * (i + 0.5)                  # noqa: E731
    for i in range(n):
        it.append(_bx(cx, zc(i), w, run, top(i), "#45484d"))
        it.append(_bx(cx, zc(i) + run / 2 - 0.015, w, 0.03, 0.02, "#70747a", top(i), False))
    z_back = z_front - run * n
    iron, hi = "#34363a", IN_H - 0.04
    for i in range(n):                                         # balusters, one a step
        y0 = top(i)
        if y0 + 0.2 < hi:
            rails.append(((xr, y0, zc(i)), (xr, min(y0 + 0.92, hi), zc(i)), 0.022, iron))
    a, b = (xr, top(0) + 0.92, zc(0)), (xr, top(n - 1) + 0.92, zc(n - 1))
    k = min(1.0, (hi - a[1]) / (b[1] - a[1]))                  # (the hand rail: up to the ceiling)
    rails.append((a, (xr, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k), 0.045, iron))
    rails.append(((xr, top(0) + 0.12, zc(0)), (xr, top(n - 1) + 0.12, zc(n - 1)), 0.03, iron))
    for i in range(n - 1):                                     # (the curls of the iron: slanting bars between)
        lo, up = top(i) + 0.2, top(i) + 0.78
        if up + rise < hi:
            p, q = ((xr, lo, zc(i)), (xr, up + rise, zc(i + 1))) if i % 2 else ((xr, up, zc(i)), (xr, lo + rise, zc(i + 1)))
            rails.append((p, q, 0.018, iron))
    rails.append(((xr, 0.0, z_front - 0.1), (xr, 1.15, z_front - 0.1), 0.07, iron))     # the newel post
    it.append(_bx(xr, z_front - 0.1, 0.1, 0.1, 0.1, iron, 1.15, False))
    return it, rails, (x0, z_back, x1, z_front)


def _interior_salon():
    """Long Ka, the hair salon, after a photo of the real one: a grey wood floor, a grey-blue ceiling with beams,
    tube lights and round downlights; the dark stairs to the flats along the west wall with their wrought-iron railing,
    a glass cabinet of hair extensions before them, the reception counter (dark wood, a mint band), the gold winged logo
    on the back wall and a hood dryer; three mirrors with black chairs (yours in the middle), an air conditioner and a
    clock; a black leather sofa by the east wall for those who wait; the glass front with the door."""
    w, d = 8.0, 9.0
    hd, hw, H = d / 2, w / 2, IN_H
    it, behind, glows, signs, blocks = [], [], [], [], []
    for x in SALON_STATIONS:                                   # the three places: a shelf, drawers, bottles, a dryer;
        it += _salon_chair(x, SALON_SEAT[1])                   # the mirror's frame (behind: its camera does not see it)
        it += [_bx(x, -hd + 0.2, 0.78, 0.36, 0.04, "#f1f0ec", 0.82, False), _bx(x - 0.24, -hd + 0.2, 0.28, 0.34, 0.8, "#eceae4")]
        it += [_bx(x - 0.24, -hd + 0.375, 0.2, 0.01, 0.012, "#a9a49c", y, False) for y in (0.27, 0.54)]
        for k, c in enumerate(("#f2c230", "#f6f6f4", "#2a2a2e", "#d9534f")):
            it.append(_bx(x + 0.05 + 0.1 * k, -hd + 0.2, 0.06, 0.06, 0.14 + 0.03 * (k % 2), c, 0.86, False))
        it.append(_bx(x - 0.22, -hd + 0.22, 0.2, 0.12, 0.09, "#26262a", 0.86, False))
        behind.append(_bx(x, -hd + 0.03, 0.7, 0.05, 1.44, "#8a8e94", 0.9, False))
    mirrors = [(x, 1.62, -hd + 0.06, 0, 1, 0.6, 1.32) for x in SALON_STATIONS]
    it += [_bx(2.5, -hd + 0.16, 1.0, 0.26, 0.3, "#f3f1ea", 2.62, False),                           # the air conditioner
           _bx(2.5, -hd + 0.295, 0.9, 0.01, 0.03, "#c9c6be", 2.66, False)]
    art = _salon_logo(-1.4, 2.55, 1.1, 0.01)                   # the logo on the back wall, the clock
    art += [("n", [(3.78 + 0.17 * math.cos(t * math.pi / 8), 1.95 + 0.17 * math.sin(t * math.pi / 8)) for t in range(16)], "#2a2a2e", 0.01),
            ("n", [(3.78 + 0.15 * math.cos(t * math.pi / 8), 1.95 + 0.15 * math.sin(t * math.pi / 8)) for t in range(16)], "#f6f6f4", 0.012),
            ("n", [(3.775, 1.95), (3.785, 1.95), (3.785, 2.07), (3.775, 2.07)], "#1a1a1a", 0.014),
            ("n", [(3.78, 1.945), (3.86, 1.945), (3.86, 1.955), (3.78, 1.955)], "#1a1a1a", 0.014)]
    signs += [("n", -1.4, 2.55, "LK", 7, SALON_GOLD, 0.06, True), ("n", -1.4, 1.98, "LONG KA", 11, SALON_GOLD, 0.03, True),
              ("n", -1.4, 1.75, "Hair Salon", 5, SALON_GOLD, 0.03)]
    it += [_bx(-0.2, -3.7, 0.5, 0.5, 0.05, "#2a2a2e", 0.0, False), _bx(-0.2, -3.7, 0.05, 0.05, 1.28, "#9aa0a8", 0.05, False),   # the
           _bx(-0.2, -3.56, 0.5, 0.46, 0.3, "#6a6e76", 1.25, False), _bx(-0.2, -3.6, 0.36, 0.34, 0.12, "#6a6e76", 1.55, False),  # hood
           _bx(-0.2, -3.32, 0.46, 0.02, 0.05, "#9a9ea6", 1.26, False),
           _bx(-0.7, -3.95, 0.4, 0.4, 0.8, "#1c1c20")]                                                           # dryer, a trolley
    wood, mint = "#3b2a22", "#dfe8d6"                          # the reception counter: dark wood, a mint band, its top
    it += [_bx(-1.25, -1.0, 1.7, 0.55, 1.02, wood), _bx(-1.25, -0.715, 1.62, 0.02, 0.3, mint, 0.45, False),
           _bx(-1.25, -1.0, 1.78, 0.62, 0.04, "#2e211b", 1.02, False), _bx(-0.3, -1.6, 0.5, 0.75, 1.02, wood),
           _bx(-0.3, -1.6, 0.56, 0.8, 0.04, "#2e211b", 1.02, False), _bx(-0.9, -1.1, 0.12, 0.12, 0.1, "#e8742a", 1.06, False)]
    cx, cz, oak = -2.35, 0.9, "#e4ddd0"                        # the glass cabinet of hair extensions
    it += [_bx(cx + s * 0.48, cz, 0.04, 0.45, 1.95, oak) for s in (-1, 1)]
    it += [_bx(cx, cz - 0.2, 1.0, 0.04, 1.95, oak, 0.0, False), _bx(cx, cz, 1.0, 0.45, 0.05, oak, 1.9, False),
           _bx(cx, cz, 1.0, 0.45, 0.25, oak, 0.0, False)] + [_bx(cx, cz, 0.92, 0.4, 0.03, oak, y, False) for y in (0.75, 1.3)]
    it += [_bx(cx + dx, cz + 0.215, 0.05, 0.02, 1.65, oak, 0.25, False) for dx in (-0.47, 0.0, 0.47)]
    it += [_bx(cx, cz + 0.215, 0.96, 0.02, 0.05, oak, y, False) for y in (0.25, 1.05, 1.85)]
    it += [_bx(cx + dx, cz + 0.235, 0.02, 0.02, 0.18, "#1a1a1a", 1.0, False) for dx in (-0.06, 0.06)]
    hair = ("#2a1f18", "#8a6a3c", "#d8c08a", "#1a1a1a", "#6a3f2a", "#c8a066")
    for y in (0.78, 1.33):
        it += [_bx(cx - 0.36 + 0.144 * j, cz - 0.08, 0.035, 0.03, 0.42, hair[(j + int(y * 10)) % 6], y + 0.08, False) for j in range(6)]
    blocks.append((cx - 0.5, cz - 0.225, cx + 0.5, cz + 0.225))
    st, rails, rect = _salon_stairs(-hw, -hw + 1.1, hd - 0.55, 12, 0.27, 0.31)   # the stairs, a wall behind their top
    it += st
    it.append(_bx(-hw + 0.55, (-hd + rect[1]) / 2, 1.1, rect[1] + hd, H, "#b4bac2"))
    blocks.append(rect)
    sx, sz, sl = 3.55, 1.75, 2.3                               # the black leather sofa
    it += [_bx(sx, sz, 0.85, sl, 0.42, "#18181b"), _bx(sx + 0.33, sz, 0.2, sl + 0.02, 0.92, "#1d1d21")]
    it += [_bx(sx - 0.005, sz + s * (sl / 2 - 0.08), 0.87, 0.18, 0.62, "#1d1d21") for s in (-1, 1)]
    it += [_bx(sx - 0.06, sz + (k - 1) * 0.68, 0.66, 0.65, 0.08, "#232327", 0.42, False) for k in range(3)]
    beam, H2 = "#aab3bf", H - 0.28                             # the ceiling: beams (under 0.3 m: no scene's camera
    it += [_bx(0.0, z, w, 0.32, 0.28, beam, H2, False) for z in (-1.0, 2.0)]   # minds them), tube lights, downlights
    it.append(_bx(-2.3, 0.0, 0.32, d, 0.28, beam, H2, False))
    for x, z in ((1.0, -3.0), (1.0, 0.45), (2.2, 3.4), (-1.0, 3.3)):
        it.append(_bx(x, z, 1.3, 0.09, 0.04, "#d8dde2", H - 0.05, False))
        glows.append(_bx(x, z, 1.22, 0.05, 0.035, "#f4fbff", H - 0.085, False))
    it += [_bx(1.6, -3.85, 1.8, 0.05, 0.04, "#1a1a1c", H - 0.06, False)]                    # the spotlights' track
    for j in range(4):
        it.append(_bx(0.95 + 0.43 * j, -3.85, 0.08, 0.1, 0.12, "#202024", H - 0.18, False))
        glows.append(_bx(0.95 + 0.43 * j, -3.88, 0.06, 0.03, 0.03, "#ffe9b8", H - 0.2, False))
    ceil = [(_ellipse(x, z, 0.1, 0.1, 10), "#fff3d6", 0.01)
            for x, z in ((-1.4, -3.2), (-0.4, -1.9), (1.0, -1.7), (2.8, -0.3), (0.2, 2.9), (3.0, 3.6), (-1.4, 1.1), (3.3, -3.3))]
    fl = [([(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)], "#aaa49d", 0.005)]   # the floor: grey wooden boards
    rnd = 11
    for i in range(1, int(w / 0.18) + 1):
        x = -hw + 0.18 * i
        if x < hw - 0.05:
            fl.append(([(x - 0.006, -hd), (x + 0.006, -hd), (x + 0.006, hd), (x - 0.006, hd)], "#8f8983", 0.006))
        for _ in range(3):
            rnd = (rnd * 1103515245 + 12345) % 2147483648
            z = -hd + 0.3 + (d - 0.6) * ((rnd >> 8) % 1000) / 1000.0
            fl.append(([(x - 0.18, z - 0.006), (x, z - 0.006), (x, z + 0.006), (x - 0.18, z + 0.006)], "#8f8983", 0.006))
    panels = [("e", 1.75, 1.5, 1.3, 0.85, "#1a1a1c")]             # the price list over the sofa
    signs += [("e", 1.75, 2.12, "價目表", 6, SALON_GOLD), ("e", 1.75, 1.88, "Haircut - Hair dye", 3.2, "#f4ead2"),
              ("e", 1.75, 1.66, "10:00 - 21:00", 3.6, "#f4ead2")]
    art += [("w", [(rect[3], 0.0), (rect[1] - 0.0, 0.0), (rect[1], H), (rect[3], H)], "#a7aeb8", 0.004)]   # (the stairs' wall)
    sxm = SALON_SEAT[0]
    npcs = [_standing(sxm + 0.72, -1.75, math.pi + 0.35, "#26262a", "#26262a", "#b89058"),             # Long Ka
            _standing(-1.25, -1.75, 0.0, "#c8407a", "#2a2a2e", "#6a3f8a"),                            # at the counter
            (SALON_STATIONS[0], SALON_SEAT[1], math.pi, "#f2f2ee", "#38506b", "#17151a", True, "nobag"),
            (3.42, sz, -math.pi / 2, "#4f86e0", "#3b3b3b", "#2b2118", True, "nobag")]
    spots = [(sxm, -1.2, 1.7, "sp_salon", ("salon",))]
    wins = [("s", -2.55, 0.08, 2.3, 2.7), ("s", 2.55, 0.08, 2.3, 2.7)]       # the glass front, both sides of the door
    return _mk(w, d, "#a8a29b", "#f3f4f6", it, spots, npcs, panels, trim="#2c2d31", signs=signs, owners=["salon"] * 4,
               mirrors=mirrors, behind=behind, wins=wins, art=art, floor_art=fl, ceil="#c4ccd6", ceil_art=ceil,
               glows=glows, blocks=blocks, lamps=False, rails=rails)


FM_BLUE, FM_GREEN = "#0b68b2", "#12a04a"         # FamilyMart's colours (its sign: blue over green on white)


def _interior_gen4():
    """Gen IV's ground floor: a FamilyMart (data.SHOPS), open 08:00-23:00 - drink fridges along the back wall under
    its sign, two rows of shelves, the till by the east wall (its clerk, the hot food, the coffee machine, the goods
    and the price board behind him), an ice cream freezer, an ATM and a ticket kiosk, and by the west windows the
    counter where people eat what they bought."""
    w, d = 10.0, 8.0
    it = []
    # -- the fridges, the drinks in them behind glass doors; the shop's sign and its stripes on the wall above
    fx0, fx1 = -4.9, 2.5
    fc, fw = (fx0 + fx1) / 2, fx1 - fx0
    it += [_bx(fc, -3.62, fw, 0.7, 2.1, "#dde6ea")]
    it += [_bx(fc, -3.26, fw - 0.1, 0.03, 0.22, c, 0.22 + j * 0.46, False)
           for j, c in enumerate(("#d9534f", "#4f86e0", "#59b36b", "#e0b44f"))]
    it += [_bx(fx0 + 0.05 + 0.92 * i, -3.254, 0.05, 0.04, 2.0, "#8f9aa2", 0.05, False) for i in range(9)]
    it += [_bx(fc, -3.98, fw, 0.03, 0.1, FM_BLUE, 2.36, False), _bx(fc, -3.98, fw, 0.03, 0.1, FM_GREEN, 2.2, False)]
    signs = [("n", -2.75, 2.8, "全家", 15, FM_GREEN, 0.05, True), ("n", -0.65, 2.78, "FamilyMart", 9, FM_BLUE, 0.05, True)]
    # -- two rows of shelves (packed food, snacks, things for the day): the goods on their long sides, white ends
    for x, goods in ((-1.6, ("#e0b44f", "#d9534f", "#4f86e0")), (0.6, ("#59b36b", "#e8e0c8", "#f08a24"))):
        it += [_bx(x, -1.0, 0.8, 2.6, 1.45, "#eef0ee")]
        it += [_bx(x, -1.0, 0.86, 2.4, 0.26, c, 0.2 + 0.42 * j, False) for j, c in enumerate(goods)]
    # -- the till, the clerk behind it, the goods behind him, the coffee machine at its north end
    it += _counter(3.3, -0.6, 0.9, 2.6, 1.0, "#f2f4f2", "#cfd5d8")
    it += [_bx(3.3, -0.6, 0.94, 2.64, 0.12, FM_BLUE, 0.1, False)]                            # its blue foot
    it += [_bx(3.3, 0.15, 0.45, 0.45, 0.32, "#2c2c34", 1.06, False),                        # the till,
           _bx(3.2, -1.17, 0.6, 0.46, 0.38, "#c9d4da", 1.06, False),                       # steamed buns in a glass case,
           _bx(3.25, -1.66, 0.55, 0.45, 0.12, "#b8bcc4", 1.06, False),                     # the oden pot (both clear of
           _bx(3.25, -1.66, 0.45, 0.35, 0.02, "#d9a066", 1.18, False)]                     #  your hands at the till)
    it += [_bx(4.55, -2.55, 0.8, 1.0, 0.95, "#3a3a46"), _bx(4.6, -2.75, 0.5, 0.45, 0.6, "#b8bcc4", 0.95, False),
           _bx(4.6, -2.3, 0.4, 0.3, 0.25, "#f4f4f4", 0.95, False)]                          # the coffee machine
    it += [_bx(4.8, -0.6, 0.38, 2.5, 1.5, "#eceeec")]                                      # the goods behind the till
    it += [_bx(4.8, -0.6, 0.42, 2.3, 0.16, c, 0.3 + j * 0.34, False)
           for j, c in enumerate(("#d9534f", "#e8e0c8", "#4f86e0", "#e0b44f"))]
    panels = [("e", -0.6, 1.75, 2.5, 0.8, FM_BLUE)]                                         # the price board over them
    signs.append(("e", -0.6, 2.15, "Let's Cafe", 5, "#ffffff"))
    # -- by the door: the ice cream freezer, an ATM and a ticket kiosk
    it += [_bx(-4.45, -1.4, 0.8, 1.6, 0.85, "#e8eef2"), _bx(-4.45, -1.4, 0.72, 1.5, 0.03, "#b9d8e6", 0.85, False)]
    it += [_bx(4.55, 2.95, 0.7, 0.75, 1.6, "#5a6470"), _bx(4.18, 2.95, 0.03, 0.42, 0.32, "#9ec3d6", 1.05, False)]
    it += [_bx(4.6, 1.9, 0.5, 0.6, 1.35, FM_BLUE), _bx(4.33, 1.9, 0.03, 0.4, 0.3, "#9ec3d6", 1.0, False)]
    # -- the counter by the west windows, its stools, two people eating at it
    it += [_bx(-4.55, 1.6, 0.9, 3.0, 0.06, "#d8c4a2", 0.68), _bx(-4.97, 1.6, 0.06, 2.9, 0.68, "#9a9ca4", 0.0, False)]
    stools = [(-3.55, z, -math.pi / 2) for z in (0.55, 1.6, 2.65)]                          # (facing the window)
    for x, z, _h in stools:
        it += _stool(x, z, "#55595e")
    npcs = [_standing(4.25, -0.6, -math.pi / 2, "#5ab4e0", "#2f3a5a", "#2b2118")] + _npcs(stools, [0, 2])
    spots = [(2.3, -0.6, 1.6, "sp_family", ("eat", "easy", "job"), "family")]
    staff = [(3.75, -3.3, w / 2, 0.9)]                                                    # behind the till
    return _mk(w, d, "#e7e9e6", "#f6f7f4", it, spots, npcs, panels, trim=FM_BLUE, signs=signs,
               owners=["family"] * len(npcs), staff=staff)


def _interior_shuimu():
    """Shui Mu's ground floor: the canteen in its west part (its counter, the kitchen behind it, menu boards, tables)
    and at its east end a FamilyMart (data.SHOPS "family_sm", as Gen IV's): drink fridges under its sign along the
    back wall, a row of shelves, the till by the east wall with its clerk, the goods and the price board behind him,
    an ice cream freezer by the door."""
    w, d = 16.0, 11.0
    it = _counter(-3.0, -3.7, 8.0, 1.0, 1.0, "#5a8a5a")
    it += [_bx(-5.8, -5.1, 2.6, 0.7, 1.9, "#b8bcc4"), _bx(-3.0, -5.15, 2.4, 0.7, 1.0, "#7c8088"),
           _bx(-0.3, -5.1, 2.0, 0.7, 1.9, "#b8bcc4"), _bx(-3.0, -5.15, 2.2, 0.5, 0.12, "#d98a3a", 1.0, False)]
    items, stools = _dining([-6.0, -2.4], [0.3, 3.0])
    it += items
    npcs = [_standing(-5.2, -4.5, 0.0, "#f4f4f4", "#3b3b3b", "#2b2118"), _standing(-0.9, -4.5, 0.0, "#e8d9a8", "#3b3b3b", "#111111")]
    panels = [("n", -5.0, 2.0, 2.9, 3.4, "#2b3a2f"), ("n", -1.0, 2.0, 2.9, 3.4, "#2b3a2f")]
    # -- the FamilyMart: the fridges and their drinks, the sign and its stripes over them
    fx0, fx1 = 2.9, 7.7
    fc, fw = (fx0 + fx1) / 2, fx1 - fx0
    it += [_bx(fc, -5.12, fw, 0.7, 2.1, "#dde6ea")]
    it += [_bx(fc, -4.76, fw - 0.1, 0.03, 0.22, c, 0.22 + j * 0.46, False) for j, c in enumerate(("#d9534f", "#4f86e0", "#59b36b", "#e0b44f"))]
    it += [_bx(fx0 + 0.05 + 0.95 * i, -4.754, 0.05, 0.04, 2.0, "#8f9aa2", 0.05, False) for i in range(6)]
    it += [_bx(fc, -5.48, fw, 0.03, 0.1, FM_BLUE, 2.36, False), _bx(fc, -5.48, fw, 0.03, 0.1, FM_GREEN, 2.2, False)]
    signs = [("n", 3.9, 2.8, "全家", 15, FM_GREEN, 0.05, True), ("n", 6.0, 2.78, "FamilyMart", 9, FM_BLUE, 0.05, True)]
    it += [_bx(4.3, -1.6, 0.8, 2.4, 1.45, "#eef0ee")]                                      # a row of shelves
    it += [_bx(4.3, -1.6, 0.86, 2.2, 0.26, c, 0.2 + 0.42 * j, False) for j, c in enumerate(("#e0b44f", "#d9534f", "#59b36b"))]
    # -- the till by the east wall, the clerk behind it, the goods and the price board behind him
    it += _counter(6.6, 0.2, 0.9, 2.6, 1.0, "#f2f4f2", "#cfd5d8")
    it += [_bx(6.6, 0.2, 0.94, 2.64, 0.12, FM_BLUE, 0.1, False)]
    it += [_bx(6.6, 0.95, 0.45, 0.45, 0.32, "#2c2c34", 1.06, False), _bx(6.5, -0.4, 0.6, 0.46, 0.38, "#c9d4da", 1.06, False)]
    it += [_bx(7.78, 0.2, 0.38, 2.5, 1.5, "#eceeec")]
    it += [_bx(7.78, 0.2, 0.42, 2.3, 0.16, c, 0.3 + j * 0.34, False) for j, c in enumerate(("#d9534f", "#e8e0c8", "#4f86e0", "#e0b44f"))]
    panels.append(("e", 0.2, 1.75, 2.5, 0.8, FM_BLUE))
    signs.append(("e", 0.2, 2.15, "Let's Cafe", 5, "#ffffff"))
    it += [_bx(3.6, 3.6, 0.8, 1.5, 0.85, "#e8eef2"), _bx(3.6, 3.6, 0.72, 1.4, 0.03, "#b9d8e6", 0.85, False)]   # (ice cream)
    npcs.append(_standing(7.45, 0.2, -math.pi / 2, "#5ab4e0", "#2f3a5a", "#2b2118"))
    diners = _npcs(stools, [1, 4, 6])
    npcs += diners
    spots = [(-3.0, -2.4, 3.0, "sp_order", ("eat", "job")),
             (5.6, 0.2, 1.6, "sp_family", ("eat", "easy", "job"), "family_sm")]
    staff = [(7.06, -1.6, w / 2, 1.9)]                                                     # behind the till
    return _mk(w, d, "#b8c4a0", "#e8ecd4", it, spots, npcs, panels, signs=signs, staff=staff,
               owners=["shuimu", "shuimu", "family_sm"] + [None] * len(diners))


INTERIOR = {
    "dorm": _interior_dorm(),
    "xcb": _interior_xcb(),                                  # (McDonald's, 7-Eleven and six stalls: data.SHOPS)
    "gen4": _interior_gen4(),                                # (a FamilyMart: data.SHOPS)
    "shuimu": _interior_shuimu(),                            # (the canteen and a FamilyMart: data.SHOPS)
    "fengyun": _interior_canteen("#c4a8a0", "#f0dcd4", "#a84a4a"),
    "sukiya": _interior_sukiya(),
    "delta": _interior_class(16.0, 12.0, 6),
    "general": _interior_class(18.0, 12.0, 6),
    "cs": _interior_class(16.0, 12.0, 6),
    "library": _interior_library(),
    "postbank": _interior_postbank(),
    "chunghwa": _interior_office("q3", "#2f6aa8", 3, "#c4c8cc", "#e8eef4"),
    "nia": _interior_office("q2", "#3f9d62", 4, "#b8bcb0", "#e8ece4", (16.0, 11.0)),
    "service1": _interior_office(("ac", "actop"), "#6a7a8a", 2, "#b8bcc4", "#e6e8ec"),      # the dorm office: AC cards, top-ups
    "bigcity": _interior_bigcity(),
    "church": _interior_church(),
    "nanda": _interior_nanda(),
    "club": _interior_club(),
    "hospital": _interior_hospital(),
    "salon": _interior_salon(),
    "gym": FLOORS["gym"][0],
}


def room_key(key, floor=0):
    """The key in ROOMS of a floor of a building (the ground floor's is the building's own key)."""
    return f"{key}@{floor}" if floor else key


ROOMS = dict(INTERIOR)                         # every room: the buildings' (ground floor) rooms and the upper floors
for _k, _fl in FLOORS.items():
    for _i, _r in enumerate(_fl):
        ROOMS[room_key(_k, _i)] = _r


def int_free(key, x, z, m=0.32):
    """Can the student stand at local point (x, z) inside the room `key` (a key of ROOMS)?"""
    r = ROOMS[key]
    hw, hd = r["w"] / 2 - 0.45, r["d"] / 2 - 0.45
    if abs(x) > hw or z < -hd:
        return False
    if z > hd:
        if not r["door"] or abs(x) > 1.1 or z > r["d"] / 2 - 0.2:     # only the doorway leads out
            return False
    for x0, z0, x1, z1 in r["solids"]:
        if x0 - m <= x <= x1 + m and z0 - m <= z <= z1 + m:
            return False
    return True

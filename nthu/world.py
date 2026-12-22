"""The map: buildings, roads, sidewalks, pedestrian graph, collision, lamps, benches and trees."""

import math

from . import bigcity as BC
from . import chunghwa as CH
from . import church as CU
from . import delta as DL
from . import eecs as EE
from . import fengyun as FY
from . import gen2 as G2
from . import gen3 as G3
from . import gen4 as G4
from . import gym as GY
from . import hospital as HO
from . import hsin as HS
from . import lake as LK
from . import library as LB
from . import nanda as NA
from . import nia as NI
from . import physics as PH
from . import postbank as PB
from . import salon as LC
from . import security as SE
from . import service1 as S1
from . import shuimu as SM
from . import sportsfield as SF
from . import sukiya as SK
from . import union as SU
from . import xcb as XB
from .data import SHOPS
from .trees import TREES as _TREES


# ====================== WORLD DEFINITION ======================
# World units are metres.  x grows to the east, z to the south.  Doors face south unless the place has flip=True
# (north) or face=(dx, dz) and a door spot of its own.
CW, SW, CURB, FW = 5.6, 2.0, 0.12, 2.4      # carriageway (2 lanes), sidewalk, curb height, footpath width
HALF = CW / 2 + SW                          # road centre line -> outer edge of the sidewalk
LANE = CW / 4                               # centre of a lane, measured from the road centre line
PC = CW / 2 + SW / 2                        # centre of a sidewalk, measured from the road centre line
GATE_DZ = HALF + 0.8                        # the Main Gate pillars stand just outside the two sidewalks

# ---------- the three maps ----------
# The world is three separate maps: GF = GuangFu campus (west of the Main Gate), OUT = outside the campus (east of the
# gate, the town) and ND = Nanda (east of the gate, north of the town).  Only the map you are in is drawn - beyond its
# edge the ground fades into mist - and you cannot walk off it (ZONE_WALLS, at the end of this file): the bus takes you
# from one map to another, one stop in each (ZONE_STOP).
ZONE_CUT_X, ZONE_CUT_Z = 17.8, -14.0        # campus | the rest (just outside the Main Gate);  Nanda | town
ZONES_ALL = ("GF", "OUT", "ND")
ZONE_STOP = {"GF": "busstop", "OUT": "gate", "ND": "nanda"}
EDGE_W = 12.0                               # metres past the edge of a map over which it fades into the mist


def zone_of(x, z):
    """The map a point (x, z) belongs to: 'GF', 'OUT' or 'ND'."""
    if x < ZONE_CUT_X:
        return "GF"
    return "ND" if z < ZONE_CUT_Z else "OUT"


def zone_beyond(zone, x, z):
    """How far (metres) the point lies past the edges of map `zone` that face the other maps (0 = on the map)."""
    if zone == "GF":
        return max(0.0, x - ZONE_CUT_X)
    if zone == "OUT":
        return max(0.0, ZONE_CUT_X - x, ZONE_CUT_Z - z)
    return max(0.0, ZONE_CUT_X - x, z - ZONE_CUT_Z)

POS = {                                     # centre of every place (x, z)
    # The campus follows the OpenStreetMap plan of NTHU GuangFu turned ~30 degrees clockwise, so that the main road
    # from the Main Gate (along the north shore of Cheng Kung Lake) runs east-west: north is up and to the right.
    # Far north: Delta (its footpath runs down between the Gymnasium and EECS).  North of the north road: the Gymnasium,
    # EECS (in line with Physics), Kun Ming Lake (KUNMING), Gen III, the Main Library.
    "delta": DL.POS, "gym": GY.POS, "cs": EE.POS, "gen3": G3.POS, "library": LB.POS,
    # between the north road and the main road: the sports field, the Student Union (the clubs meet there: its key is
    # "club"), Physics, Gen II (the bus stop at its door), the Post Bank and, by the Main Gate, the Security Office
    "grass": (SF.FX, SF.FZ), "club": SU.POS, "general": PH.POS, "gen2": G2.POS,
    "busstop": (-32.4, -14.3), "postbank": PB.POS, "security": SE.POS,
    # south of the main road: XCB (the snack bar: a McDonald's, a 7-Eleven and the canteen's six stalls under one
    # roof - data.SHOPS), Cheng Kung Lake and, east of it along the edge of the campus, Gen IV (its front towards the lake)
    "xcb": XB.POS,
    "lake": (-3.0, 20.0), "gen4": G4.POS,
    # south of the south road: Hsin Dorm (yours: nthu/hsin.py), Service Center 1, Shui Mu, Feng Yun
    "dorm": HS.POS, "service1": S1.POS, "shuimu": SM.POS, "fengyun": FY.POS,
    "gate": (17.0, 0.0),
    "chunghwa": CH.POS, "sukiya": SK.POS,
    "bigcity": BC.POS, "church": CU.POS,
    "nanda": NA.POS, "nia": NI.POS,
    "salon": LC.POS,                        # Long Ka, the hair salon: north of the main road, opposite Sukiya
    "hospital": HO.POS,                     # outside the campus, south of the south road (its door opens onto that sidewalk)
}

# door_x = how far east of the middle of its wall the door is
# w, d, h in world units; roof = (colour, height) hip roof; win = (columns, floors); flip = door on the north side;
# face = the way out of the door (dx, dz) when it is on the east or west side, door = where you stand in front of it
BUILD = {
    "dorm":     dict(w=2 * HS.BACK_HW, d=HS.DEPTH, h=HS.TOP, col="#bd8986", flip=True),   # (its middle block; the rest: nthu/hsin.py)
    "service1": dict(w=S1.WIDTH, d=S1.DEPTH, h=S1.TOP, col="#f1f1ee", flip=True, door_x=S1.DOOR_X - S1.POS[0]),   # (nthu/service1.py)
    "xcb":      dict(w=XB.WIDTH, d=XB.DEPTH, h=XB.TOP, col="#f1f0ea", flip=True),   # (nthu/xcb.py; the ground floor
    #             inside, its counters and their signs: interiors._interior_xcb)
    "shuimu":   dict(w=SM.WIDTH, d=SM.DEPTH, h=SM.HEIGHT, col="#f2f2ee", flip=True, door_x=SM.DOOR_X - SM.POS[0]),
    #             (nthu/shuimu.py; inside, the canteen and a FamilyMart: interiors._interior_shuimu)
    "fengyun":  dict(w=FY.WIDTH, d=FY.DEPTH, h=FY.TOP, col="#efeee8", flip=True),      # (its ground floor; the rest: nthu/fengyun.py)
    "busstop":  dict(w=4.8, d=2.2, h=3.3, col="#f2eee6", flip=True),     # (the shelter: SHELTER_W x SHELTER_D)
    "delta":    dict(w=DL.WIDTH, d=DL.DEPTH, h=DL.HEIGHT, col="#dcc0b4"),     # (nthu/delta.py: the steps and planters
    #             before its front are inside this box)
    "general":  dict(w=PH.WIDTH, d=PH.DEPTH, h=PH.HEIGHT, col="#bdbbb4"),     # Physics (nthu/physics.py)
    "cs":       dict(w=EE.WIDTH, d=EE.DEPTH, h=EE.TOP, col="#f1f1ee"),      # (its wings ...: nthu/eecs.py)
    "gen2":     dict(w=G2.WIDTH, d=G2.DEPTH, h=G2.HEIGHT, col="#f0f0eb", flip=True, door=G2.DOOR),   # (nthu/gen2.py:
    #             U-shaped, its court and door towards the bus stop; this is its middle block, the rest: WINGS)
    "gen3":     dict(w=G3.WIDTH, d=G3.DEPTH, h=G3.HEIGHT, col="#f0f0eb", door=G3.DOOR),   # (nthu/gen3.py: its front
    #             towards the road, up steps from a car park; U-shaped at the back: this is its middle block, the rest: WINGS)
    "gen4":     dict(w=G4.WIDTH, d=G4.DEPTH, h=G4.TOP, col="#c9c5ba", face=G4.FACE, door=G4.DOOR),   # (nthu/gen4.py)
    "library":  dict(w=LB.WIDTH, d=LB.DEPTH, h=LB.HEIGHT, col="#eeede8", door=LB.DOOR),   # (nthu/library.py: the
    #             white block and the entrance hall; the round building is WINGS and LB.SOLID_C)
    "grass":    dict(w=2 * max(SF.FX - SF.RECT[0], SF.RECT[2] - SF.FX), d=2 * max(SF.FZ - SF.RECT[1], SF.RECT[3] - SF.FZ),
                     h=0.05, col="#5ab15f"),    # the Sports Field, west of the campus (nthu/sportsfield.py: all of it)
    "club":     dict(w=SU.WIDTH, d=SU.DEPTH, h=SU.HEIGHT, col="#ecece7", door_x=SU.DOOR_X - SU.POS[0]),   # the Student
    #             Union (nthu/union.py)
    "gym":      dict(w=GY.WIDTH, d=GY.DEPTH, h=GY.HEIGHT, col="#e9ebec"),     # 4 floors (nthu/gym.py)
    "lake":     dict(w=22, d=17, h=0.2),
    "gate":     dict(w=1.2, d=2 * GATE_DZ + 1.0, h=4.0),      # (the place over the road; what stands there: GATE_*)
    "security": dict(w=SE.WIDTH, d=SE.DEPTH, h=SE.HEIGHT, col="#f2f2ee", door_x=SE.DOOR_X - SE.POS[0]),   # the gate's
    #             guard house (nthu/security.py)
    "postbank": dict(w=PB.WIDTH, d=PB.DEPTH, h=PB.HEIGHT, col="#b9b9b6"),     # (nthu/postbank.py)
    "chunghwa": dict(w=CH.WIDTH, d=CH.DEPTH, h=CH.HEIGHT, col="#a19d97"),     # (nthu/chunghwa.py)
    "sukiya":   dict(w=SK.WIDTH, d=SK.DEPTH, h=SK.HEIGHT, col="#a24a36", flip=True),     # (nthu/sukiya.py)
    "bigcity":  dict(w=BC.WIDTH, d=BC.DEPTH, h=BC.HEIGHT, col="#e9ecef"),     # (nthu/bigcity.py)
    "church":   dict(w=CU.WIDTH, d=CU.DEPTH, h=CU.HEIGHT, col="#a5a4a0"),     # (nthu/church.py)
    "nanda":    dict(w=NA.WIDTH, d=NA.DEPTH, h=NA.HEIGHT, col="#bdbab3"),     # (nthu/nanda.py: the gate, the building behind)
    "nia":      dict(w=NI.WIDTH, d=NI.DEPTH, h=NI.HEIGHT, col="#a69b8d", door_x=NI.DOOR_X),     # (nthu/nia.py)
    "hospital": dict(w=HO.WIDTH, d=HO.DEPTH, h=HO.HEIGHT, col="#e8e2d6", flip=True),     # (nthu/hospital.py)
    "salon":    dict(w=LC.WIDTH, d=LC.DEPTH, h=LC.HEIGHT, col="#d8b6a2", door=LC.DOOR_SPOT),   # (nthu/salon.py)
}
WINGS = {"dorm": HS.WINGS_ROUGH, "fengyun": FY.BLOCKS, "cs": EE.WINGS, "gen4": G4.WINGS, "gen2": G2.WINGS, "gen3": G3.WINGS, "library": LB.WINGS}            # parts of a building beside its BUILD box (x0, z0, x1, z1): they hide things too
LATE = ("salon",)                           # built after the lamps and trees were placed: they stand where they always stood
AMBULANCE = (54.2, 39.0, 2.2, 4.8)          # (x, z, width, length): parked beside the hospital, facing north
KEYHASH = {k: sum(ord(c) * (i + 3) for i, c in enumerate(k)) for k in BUILD}
LAKE_C, LAKE_R = POS["lake"], (11.0, 8.5)      # Cheng Kung Lake
LAKE_PATH_MARGIN = 2.4                  # people keep this far from the water (benches stand in between)
KUNMING_C, KUNMING_R = (-42.3, -33.0), (3.6, 5.0)     # Kun Ming Lake, between EECS and Gen III (only to look at)

# bus shelters (x, z, flip): flip = the open side faces north (towards the road).  You wait for the bus in front of it.
# They look like the old seaside ones of northern Taiwan: white walls, an orange tiled roof between white gable ends,
# the stop's name over the open front, a map and photos on the back wall, two wooden benches (nthu3d/render_world).
SHELTER = {"busstop": POS["busstop"] + (True,), "gate": (22.5, 5.7, True), "nanda": (28.8, -26.3, True)}
SHELTER_W, SHELTER_D = 4.8, 2.2         # how wide (along the road) and deep a shelter is
SHELTER_FRONT = 0.9                     # from its middle (SHELTER) to its open front, by the sidewalk
SHELTER_SIGN = {"busstop": "GuangFu Campus", "gate": "Outside School", "nanda": "Nanda Campus"}   # (over the front)
# The Nanda shelter stood on the north side of the road, at (31.0, -37.7), until the buses became 10.4 m long: there
# the bus stood in the junction.  Now the bus turns round at the end of the Nanda road first and stops on the south
# side, clear of it.  The lamps and trees were placed around the old spot and stay exactly where they were (see the
# end of this part).
_SHELTER_PLACED = dict(SHELTER, nanda=(31.0, -37.7, False))
KIOSK = (14.5, 5.9)                     # medicine kiosk next to the Main Gate
# The Main Gate (on the campus side of the line between the maps; the road runs through): a tall white pillar with the
# university's name down it, standing in a flower bed; low grey stone walls along the campus edge with a black iron
# gate for walkers; the guard house (the Security Office) on the other side of the road.
GATE_PILLAR = (15.9, 9.2, 1.6, 11.5)    # (x, z, side, height)
GATE_NAME = "國立清華大學"                 # (written down the pillar: National Tsing Hua University)
GATE_BEDS = [(14.3, 7.6, 16.6, 10.6), (15.5, -12.8, 16.6, -5.6)]      # flower beds (x0, z0, x1, z1), 0.35 m high
GATE_WALLS = [(16.7, 7.5, 17.0, 12.6), (16.7, -13.0, 17.0, -5.4)]     # the stone walls, 1.1 m high
GATE_IRON = (16.7, 5.2, 17.0, 7.5)      # the black iron gate (closed), in the line of the south wall
UBIKE_RACKS = {"xcb": (-64.0, 7.2), "delta": (-50.5, -50.4), "busstop": (-43.5, -13.6), "gate": (20.7, -5.7)}
# (the bus stop's lot lies between the raised sidewalk, z < -15.2, and Gen II's corner, z > -12.0: on the sidewalk
#  the back wheels of its bikes would sink into the curb; the Main Gate's lot ends 2.5 m short of the Long Ka salon's
#  pier: the way into the yard behind it - at x 21.8 the gap was 1.4 m, too narrow for the body's 0.75 m on both
#  sides, and the yard was shut)
RACK_W, RACK_D = 3.6, 1.2


def stop_stand(k):
    """Where you wait in front of a bus shelter."""
    x, z, flip = SHELTER[k]
    return (x, z - 1.9 if flip else z + 1.9)


def door(k):
    """Spot in front of a place where the student stands (and where its footpath ends).  (A shop inside a building -
    data.SHOPS - has the door of that building.)"""
    k = SHOPS.get(k, k)
    if k in ("busstop", "gate"):
        return stop_stand(k)
    if k == "grass":                                    # (the way in, on the east side, by the road)
        return SF.DOOR
    x, z = POS[k]
    if k == "lake":                                     # (on its north shore, by the main road)
        return (x, z - LAKE_R[1] - 2.8)
    b = BUILD[k]
    if "door" in b:                                     # (Gen IV: its door faces the lake)
        return b["door"]
    return (x + b.get("door_x", 0.0), z + (-1 if b.get("flip") else 1) * (b["d"] / 2 + 1.4))


def facing(k):
    """(dx, dz): the way out of the door of place k - south, north (flip) or BUILD's face."""
    b = BUILD.get(SHOPS.get(k, k), {})
    return b.get("face") or ((0.0, -1.0) if b.get("flip") else (0.0, 1.0))


# A second door of a building, on its other side: where you stand in front of it (you go in and come out there too).
BACK_DOOR = {"xcb": (-57.0, POS["xcb"][1] + BUILD["xcb"]["d"] / 2 + 1.4),      # (towards Hsin Dorm)
             "dorm": (HS.CX, HS.FRONT + 1.4)}                                  # (its front: the courtyard)

PLACE_ZONE = {k: zone_of(*door(k)) for k in list(POS) + list(SHOPS)}   # the map of every place = where its door is (the
#                                                     Main Gate: its bus stop, outside; a shop: its building's)
SHARED = {"gate": ("GF", "OUT")}                    # drawn on two maps: the Main Gate stands at the edge of both


def place_maps(k):
    """The maps on which place k is drawn (and tagged)."""
    return SHARED.get(k, (PLACE_ZONE[k],))


# ---------- roads ----------
NODES = {
    "A": (-72.0, -20.0), "B": (-22.0, -20.0), "C": (4.0, -20.0),             # H1: north campus road (the bus stop)
    "D": (-72.0, 0.0), "E": (-22.0, 0.0), "F": (4.0, 0.0),                   # H2: the main road, west of the Main Gate
    "S": (-72.0, 30.0), "T": (-22.0, 30.0),                                  # H3: south campus road (canteens, dorms)
    "G": (36.0, 0.0), "Q": (58.0, 0.0),                                      # H2 outside the campus
    "N0": (22.0, -32.0), "N1": (36.0, -32.0), "N2": (58.0, -32.0),           # H4: Nanda road
    "S0": (22.0, 30.0), "S1": (36.0, 30.0), "S2": (58.0, 30.0),              # H5: south road
}
EDGES = [("A", "B"), ("B", "C"), ("D", "E"), ("E", "F"), ("F", "G"), ("G", "Q"),
         ("A", "D"), ("B", "E"), ("C", "F"), ("D", "S"), ("E", "T"), ("S", "T"),
         ("N0", "N1"), ("N1", "N2"), ("G", "N1"), ("S0", "S1"), ("S1", "S2"), ("G", "S1"),
         ("N2", "Q"), ("Q", "S2")]
ARMS = {n: set() for n in NODES}
for _a, _b in EDGES:
    (_ax, _az), (_bx, _bz) = NODES[_a], NODES[_b]
    if _ax == _bx:
        _da, _db = ("S", "N") if _bz > _az else ("N", "S")
    else:
        _da, _db = ("E", "W") if _bx > _ax else ("W", "E")
    ARMS[_a].add(_da)
    ARMS[_b].add(_db)

CARR, SIDE = [], []                         # carriageway / sidewalk rectangles (x0, z0, x1, z1)
for _n, (_nx, _nz) in NODES.items():
    CARR.append((_nx - CW / 2, _nz - CW / 2, _nx + CW / 2, _nz + CW / 2))               # junction square
    for _sx in (-1, 1):
        for _sz in (-1, 1):                                                              # corner blocks
            _x0, _x1 = sorted((_nx + _sx * CW / 2, _nx + _sx * HALF))
            _z0, _z1 = sorted((_nz + _sz * CW / 2, _nz + _sz * HALF))
            SIDE.append((_x0, _z0, _x1, _z1))
    for _arm, _r in (("N", (_nx - CW / 2, _nz - HALF, _nx + CW / 2, _nz - CW / 2)),
                     ("S", (_nx - CW / 2, _nz + CW / 2, _nx + CW / 2, _nz + HALF)),
                     ("W", (_nx - HALF, _nz - CW / 2, _nx - CW / 2, _nz + CW / 2)),
                     ("E", (_nx + CW / 2, _nz - CW / 2, _nx + HALF, _nz + CW / 2))):
        if _arm not in ARMS[_n]:                                                          # no road that way: sidewalk
            SIDE.append(_r)
for _a, _b in EDGES:
    (_ax, _az), (_bx, _bz) = NODES[_a], NODES[_b]
    if _az == _bz:
        _x0, _x1 = sorted((_ax, _bx))
        CARR.append((_x0, _az - CW / 2, _x1, _az + CW / 2))
        SIDE.append((_x0 + HALF, _az - HALF, _x1 - HALF, _az - CW / 2))
        SIDE.append((_x0 + HALF, _az + CW / 2, _x1 - HALF, _az + HALF))
    else:
        _z0, _z1 = sorted((_az, _bz))
        CARR.append((_ax - CW / 2, _z0, _ax + CW / 2, _z1))
        SIDE.append((_ax - HALF, _z0 + HALF, _ax - CW / 2, _z1 - HALF))
        SIDE.append((_ax + CW / 2, _z0 + HALF, _ax + HALF, _z1 - HALF))

# lane markings and zebra crossings (flat polygons drawn on the ground)
DASHES, ZEBRA = [], []
for _a, _b in EDGES:
    (_ax, _az), (_bx, _bz) = NODES[_a], NODES[_b]
    _l = math.hypot(_bx - _ax, _bz - _az)
    _ux, _uz = (_bx - _ax) / _l, (_bz - _az) / _l
    _s = HALF + 0.5
    while _s + 2.0 < _l - HALF - 0.5:                                                # dashed centre line
        DASHES.append(((_ax + _ux * _s, _az + _uz * _s), (_ax + _ux * (_s + 2.0), _az + _uz * (_s + 2.0))))
        _s += 4.0
for _n, _arms in ARMS.items():
    _nx, _nz = NODES[_n]
    for _arm, (_dx, _dz) in (("N", (0, -1)), ("S", (0, 1)), ("W", (-1, 0)), ("E", (1, 0))):
        if _arm not in _arms:
            continue
        _cx, _cz = _nx + _dx * PC, _nz + _dz * PC                                     # centre of the crossing
        _px, _pz = -_dz, _dx                                                          # across the road
        for _k in range(-3, 4):
            _o = _k * 0.78
            ZEBRA.append(tuple((_cx + _px * (_o + _w) + _dx * _h, _cz + _pz * (_o + _w) + _dz * _h)
                               for _w, _h in ((-0.2, -0.9), (0.2, -0.9), (0.2, 0.9), (-0.2, 0.9))))

# traffic-light poles (drawn by nthu3d/render_world.build_signals): one on each sidewalk, SIG_POLE_BACK metres behind
# every zebra crossing (by the stop line), SIG_POLE_OUT from the road centre line (just inside the curb)
SIG_POLE_BACK, SIG_POLE_OUT = 1.45, CW / 2 + 0.45
SIG_POLES = {}                     # (node, arm, side) -> (x, z, dx, dz): dx, dz = along its road, away from the junction
for _n, _arms in ARMS.items():
    _nx, _nz = NODES[_n]
    for _arm, (_dx, _dz) in (("N", (0, -1)), ("S", (0, 1)), ("W", (-1, 0)), ("E", (1, 0))):
        if _arm in _arms:
            for _side in (-1, 1):
                SIG_POLES[(_n, _arm, _side)] = (_nx + _dx * (PC + SIG_POLE_BACK) - _dz * _side * SIG_POLE_OUT,
                                                _nz + _dz * (PC + SIG_POLE_BACK) + _dx * _side * SIG_POLE_OUT, _dx, _dz)


def seg_dist_pt(p, a, b):
    """(distance, t) from point p to segment a-b."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dz * dz
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / l2))
    return math.hypot(p[0] - (a[0] + dx * t), p[1] - (a[1] + dz * t)), t


# ---------- pedestrian graph: people walk on the sidewalks and cross at the zebra crossings ----------
PN = []                                      # node positions
PEDGES = []                                  # [u, v, kind]  kind: 'walk' | 'cross' | 'foot'
_corner = {}
for _n, (_nx, _nz) in NODES.items():
    for _sx in (-1, 1):
        for _sz in (-1, 1):
            _corner[(_n, _sx, _sz)] = len(PN)
            PN.append((_nx + _sx * PC, _nz + _sz * PC))
for _a, _b in EDGES:
    (_ax, _az), (_bx, _bz) = NODES[_a], NODES[_b]
    if _az == _bz:
        if _bx < _ax:
            _a, _b = _b, _a
        PEDGES.append([_corner[(_a, 1, -1)], _corner[(_b, -1, -1)], "walk"])
        PEDGES.append([_corner[(_a, 1, 1)], _corner[(_b, -1, 1)], "walk"])
    else:
        if _bz < _az:
            _a, _b = _b, _a
        PEDGES.append([_corner[(_a, -1, 1)], _corner[(_b, -1, -1)], "walk"])
        PEDGES.append([_corner[(_a, 1, 1)], _corner[(_b, 1, -1)], "walk"])
for _n in NODES:
    for _arm, (_c1, _c2) in (("N", ((1, -1), (-1, -1))), ("S", ((1, 1), (-1, 1))),
                             ("W", ((-1, -1), (-1, 1))), ("E", ((1, -1), (1, 1)))):
        PEDGES.append([_corner[(_n, *_c1)], _corner[(_n, *_c2)], "cross" if _arm in ARMS[_n] else "walk"])

FOOT, PDOOR = [], {}                         # footpath rectangles (door -> sidewalk), pedestrian node of every door
for _k in POS:
    _d = door(_k)
    _best = None
    for _i, (_u, _v, _kind) in enumerate(PEDGES):
        if _kind != "walk":
            continue
        _dd, _t = seg_dist_pt(_d, PN[_u], PN[_v])
        _px, _pz = PN[_u][0] + (PN[_v][0] - PN[_u][0]) * _t, PN[_u][1] + (PN[_v][1] - PN[_u][1]) * _t
        if zone_of(_px, _pz) != zone_of(*_d):                                       # (a sidewalk of the door's own map:
            continue                                                                # the town's was nearer to Gen IV's)
        if _best is None or _dd < _best[0]:
            _best = (_dd, _i, _t)
    _dd, _i, _t = _best
    _u, _v, _kind = PEDGES[_i]
    (_ax, _az), (_bx, _bz) = PN[_u], PN[_v]
    _pt = (_ax + (_bx - _ax) * _t, _az + (_bz - _az) * _t)
    if math.hypot(_pt[0] - _ax, _pt[1] - _az) < 0.6:
        _w = _u
    elif math.hypot(_pt[0] - _bx, _pt[1] - _bz) < 0.6:
        _w = _v
    else:
        _w = len(PN)
        PN.append(_pt)
        PEDGES[_i] = [_u, _w, "walk"]
        PEDGES.append([_w, _v, "walk"])
    _dn = len(PN)
    PN.append(_d)
    PEDGES.append([_w, _dn, "foot"])
    PDOOR[_k] = _dn
    _px, _pz = PN[_w]
    if _dd > 0.3:
        if abs(_d[0] - _px) < 0.01:                                                 # footpath runs north-south
            FOOT.append((_d[0] - FW / 2, min(_d[1], _pz), _d[0] + FW / 2, max(_d[1], _pz)))
        else:
            FOOT.append((min(_d[0], _px), _d[1] - FW / 2, max(_d[0], _px), _d[1] + FW / 2))
    if _k not in ("busstop", "gate", "lake"):                                     # small paved apron at the door
        _ax, _az = (1.0, 2.0) if facing(_k)[0] else (2.0, 1.0)                     # (along the wall it is on)
        FOOT.append((_d[0] - _ax, _d[1] - _az, _d[0] + _ax, _d[1] + _az))
FOOT.append(SF.PATH)                         # the Sports Field: on from its way in to the track
# the brick ways: XCB's back door - the south road, and across to the west road; Hsin Dorm's yard, hall and courtyard
_x = BACK_DOOR["xcb"][0]
BRICK_WAYS = [(_x - 1.8, POS["xcb"][1] + BUILD["xcb"]["d"] / 2, _x + 1.8, NODES["S"][1] - HALF),
              (NODES["S"][0] + HALF, 18.8, _x - 1.8, 21.2)]
FOOT.extend(BRICK_WAYS + [HS.YARD, HS.HALL, HS.COURT] + G4.PAVING + [G2.COURT, G3.COURT, LB.PLAZA] + LK.FOOT)


def _split_walk(x, z):
    """A new node of the pedestrian graph at (x, z), on the sidewalk edge it lies on -> its index."""
    i = next(i for i, (u, v, kind) in enumerate(PEDGES) if kind == "walk" and seg_dist_pt((x, z), PN[u], PN[v])[0] < 0.01)
    u, v, _kind = PEDGES[i]
    w = len(PN)
    PN.append((x, z))
    PEDGES[i] = [u, w, "walk"]
    PEDGES.append([w, v, "walk"])
    return w


_w = [_split_walk(_x, NODES["S"][1] - PC), _split_walk(NODES["S"][0] + PC, 20.0)]
_n = len(PN)
PN.extend([(_x, 20.0), BACK_DOOR["xcb"], BACK_DOOR["dorm"]])
PEDGES.extend([[_w[0], _n, "foot"], [_w[1], _n, "foot"], [_n, _n + 1, "foot"], [PDOOR["dorm"], _n + 2, "foot"]])
BACK_NODES = (_n + 1, _n + 2)                # (walkers go in and out there too: traffic.DOOR_NODES)
PEDGES[:] = [_e for _e in PEDGES if zone_of(*PN[_e[0]]) == zone_of(*PN[_e[1]])]      # walkers stay on their own map
PADJ = {i: [] for i in range(len(PN))}
for _u, _v, _kind in PEDGES:
    PADJ[_u].append((_v, _kind))
    PADJ[_v].append((_u, _kind))

# ---------- solid things (people cannot walk through them) ----------
ISLAND = dict(cx=-34.0, cz=-9.5, w=210.0, d=125.0)               # x -139..71, z -72..53 (the Sports Field: far west)
WORLD_X, WORLD_Z = (-134.0, 68.0), (-69.0, 50.0)
SOLID_R = []                                                      # rectangles (x0, z0, x1, z1)
SOLID_C = []                                                      # circles (x, z, r)


def _shelter_rects(x, z, flip):
    """The solid parts of a bus shelter: the back wall with the benches before it, and the two side walls.  Its open
    front and the floor under the roof are not solid - you can step in out of the rain."""
    s = 1.0 if flip else -1.0                                     # (towards the back)
    back, front = z + s * (SHELTER_D - SHELTER_FRONT), z - s * SHELTER_FRONT
    inner = back - s * 0.95                                       # (the front of the benches)
    hw = SHELTER_W / 2
    out = [(x - hw, min(back, inner), x + hw, max(back, inner))]
    for sx in (-1, 1):
        wx = x + sx * (hw - 0.11)
        out.append((wx - 0.12, min(front, back), wx + 0.12, max(front, back)))
    return out


def _solids():
    for k, b in BUILD.items():
        if k in ("lake", "gate", "busstop", "grass", "dorm") + LATE:
            continue
        x, z = POS[k]
        SOLID_R.append((x - b["w"] / 2, z - b["d"] / 2, x + b["w"] / 2, z + b["d"] / 2))
    SOLID_R.extend(HS.SOLID_R + [HS.HEDGE[:4]])                   # Hsin Dorm: its blocks ... its planter, tree and hedge
    SOLID_C.extend(HS.SOLID_C)
    SOLID_R.extend(FY.SOLID_R)                                    # Feng Yun: its piers, tower, wings, drum, columns
    SOLID_C.extend(FY.SOLID_C)
    SOLID_R.extend(EE.SOLID_R)                                    # EECS: its wings, the ramp, the planter
    SOLID_R.extend(S1.SOLID_R)                                    # Service Center 1: its fins, stair tower
    SOLID_C.extend(S1.SOLID_C)
    SOLID_R.extend(G4.SOLID_R)                                    # Gen IV: its plain block, steps, stair, columns, shrubs
    SOLID_C.extend(G4.SOLID_C)
    SOLID_R.extend(XB.SOLID_R)                                    # XCB: the spiral stair at the back
    SOLID_C.extend(XB.SOLID_C)
    SOLID_C.extend(SM.SOLID_C)                                    # Shui Mu: its round tower
    SOLID_R.extend(G2.SOLID_R)                                    # Gen II: its wings, the planters in its court
    SOLID_R.extend(G3.SOLID_R)                                    # Gen III: its wings, landing, steps, the cars ...
    SOLID_R.extend(PH.SOLID_R)                                    # Physics: the shed at the back, the canopy's columns,
    SOLID_C.extend(PH.SOLID_C)                                    # the cypresses
    SOLID_R.extend(SU.SOLID_R)                                    # the Student Union: the name's block, the planter, the
    SOLID_C.extend(SU.SOLID_C)                                    # tower, the bicycles; the steel cage's posts
    SOLID_R.extend(SE.SOLID_R)                                    # the Security Office: the car park's machines, the
    SOLID_C.extend(SE.SOLID_C)                                    # no-entry sign
    SOLID_C.extend(LB.SOLID_C)                                    # the Main Library: its round building, the flag pole
    SOLID_C.extend(LK.SOLID_C)                                    # Cheng Kung Lake: the pavilion's table, the stone tables
    px, pz, ps, _ph = GATE_PILLAR                                  # the Main Gate: its pillar, beds, walls, iron gate
    SOLID_R.append((px - ps / 2, pz - ps / 2, px + ps / 2, pz + ps / 2))
    SOLID_R.extend(GATE_BEDS + GATE_WALLS + [GATE_IRON])
    SOLID_R.extend(NA.SOLID_R)                                    # Nanda: the lower parts of its gate, its pillars
    SOLID_R.extend(NI.SOLID_R)                                    # the NIA: the piers of its canopy
    for k, s in _SHELTER_PLACED.items():                         # (where they stood when lamps and trees were placed)
        SOLID_R.extend(_shelter_rects(*s))
    SOLID_R.append((KIOSK[0] - 0.8, KIOSK[1] - 0.8, KIOSK[0] + 0.8, KIOSK[1] + 0.8))
    ax_, az_, aw_, al_ = AMBULANCE
    SOLID_R.append((ax_ - aw_ / 2, az_ - al_ / 2, ax_ + aw_ / 2, az_ + al_ / 2))
    for k, (x, z) in UBIKE_RACKS.items():
        SOLID_R.append((x - RACK_W / 2, z - RACK_D / 2, x + RACK_W / 2, z + RACK_D / 2))
    SOLID_C.append((POS["nia"][0] - 5.2, POS["nia"][1] + 3.5, 0.3))     # flag pole
    SOLID_R.extend(SF.SOLID_R)                                    # the Sports Field: stands, goals, the high-jump mat ...
    SOLID_C.extend(SF.SOLID_C)                                    # ... floodlights, the scoreboard's posts


_solids()
_BK, _BS = {}, 4.0


def rebuild_solids():
    _BK.clear()
    for sh in [("r",) + r for r in SOLID_R] + [("c",) + c for c in SOLID_C]:
        if sh[0] == "r":
            x0, z0, x1, z1 = sh[1] - 1.8, sh[2] - 1.8, sh[3] + 1.8, sh[4] + 1.8
        else:
            x0, z0, x1, z1 = sh[1] - sh[3] - 1.8, sh[2] - sh[3] - 1.8, sh[1] + sh[3] + 1.8, sh[2] + sh[3] + 1.8
        for i in range(int(math.floor(x0 / _BS)), int(math.floor(x1 / _BS)) + 1):
            for j in range(int(math.floor(z0 / _BS)), int(math.floor(z1 / _BS)) + 1):
                _BK.setdefault((i, j), []).append(sh)


def blocked_pt(x, z, m=0.6, lake_extra=LAKE_PATH_MARGIN):
    """Is the point (with a body radius m) inside something solid, in the water or off the island?"""
    if not (WORLD_X[0] < x < WORLD_X[1] and WORLD_Z[0] < z < WORLD_Z[1]):
        return True
    for sh in _BK.get((int(math.floor(x / _BS)), int(math.floor(z / _BS))), ()):
        if sh[0] == "r":
            if sh[1] - m <= x <= sh[3] + m and sh[2] - m <= z <= sh[4] + m:
                return True
        elif (x - sh[1]) ** 2 + (z - sh[2]) ** 2 < (sh[3] + m) ** 2:
            return True
    if ((x - KUNMING_C[0]) / (KUNMING_R[0] + lake_extra)) ** 2 + ((z - KUNMING_C[1]) / (KUNMING_R[1] + lake_extra)) ** 2 < 1.0:
        return True
    if ((x - LAKE_C[0]) / (LAKE_R[0] + lake_extra)) ** 2 + ((z - LAKE_C[1]) / (LAKE_R[1] + lake_extra)) ** 2 < 1.0:
        return not LK.on_land(x, z, lake_extra)                   # (Cheng Kung Lake's island and its bridge)
    return False


rebuild_solids()


# ---------- lamps ----------
LAMP_POLE_GAP = 3.0     # a street lamp on the sidewalk of a traffic-light pole stands at least this far from it along the
                        # road: the pole by the curb and the lamp by the lawn any closer together blocked the sidewalk
                        # (1.55 m apart, they left a gap of ~0.2 m; at 3 m there are ~1.6 m to step around the lamp)
LAMP_SOLID_GAP = 2.4    # a lamp by a sidewalk stands this far from buildings and other solid things: the student (0.75 m
                        # from those, 1 m from a lamp) keeps ~0.6 m to walk between them (the lawn behind the Main Gate
                        # bus stop could only be reached through a 0.6 m gap between the Sukiya and a lamp)
LAMP_DOOR_GAP = 1.5     # no lamp this close to the spot in front of a door or to where you come out of the building
_DOOR_SPOTS = [door(_k) for _k in POS if _k not in LATE] + \
    [(door(_k)[0] + facing(_k)[0] * 1.8, door(_k)[1] + facing(_k)[1] * 1.8) for _k in BUILD
     if _k not in ("grass", "lake", "gate", "busstop") + LATE]


def near_pole(x, z):
    """(dx, dz, along) of a traffic-light pole on the same sidewalk as (x, z) and less than LAMP_POLE_GAP from it along
    the road (along = how far, signed, in the pole's direction dx, dz), or None."""
    for px, pz, dx, dz in SIG_POLES.values():
        along = (x - px) * dx + (z - pz) * dz
        if abs(along) < LAMP_POLE_GAP and abs((x - px) * dz - (z - pz) * dx) < SW:
            return dx, dz, along
    return None


def narrows_pole(x, z):
    """Would a lamp at (x, z) - the student keeps 1 m from it - leave less than ~0.7 m to walk past a traffic-light pole
    (the strip 0.52 ... 1.22 m beside it on the lawn side, 0.52 m being how far the eye keeps from the pole)?"""
    for (_n, _arm, side), (px, pz, dx, dz) in SIG_POLES.items():
        ox, oz = -dz * side, dx * side                            # across the sidewalk, away from the road
        along, out = (x - px) * dx + (z - pz) * dz, (x - px) * ox + (z - pz) * oz
        if math.hypot(max(0.0, abs(along) - 0.65), max(0.0, 0.52 - out, out - 1.22)) < 1.0:
            return True
    return False


def build_lamps():
    out = []

    def ok(x, z, gap=5.0, m=1.2):
        if blocked_pt(x, z, m, 1.0) or any(math.hypot(x - o[0], z - o[1]) < gap for o in out):
            return False
        if near_pole(x, z) or narrows_pole(x, z):
            return False
        if any(math.hypot(x - d[0], z - d[1]) < LAMP_DOOR_GAP for d in _DOOR_SPOTS):
            return False
        return not any(c[0] <= x <= c[2] and c[1] <= z <= c[3] for c in CARR)
    for a, b in EDGES:                                           # along both sidewalks of every road
        (ax, az), (bx, bz) = NODES[a], NODES[b]
        ln = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / ln, (bz - az) / ln
        for side in (-1, 1):
            s = HALF + 2.0 + (6.0 if side > 0 else 0.0)
            while s < ln - HALF - 1.5:
                x = ax + ux * s - uz * side * (PC + 0.7)
                z = az + uz * s + ux * side * (PC + 0.7)
                p = near_pole(x, z)                              # too close to a traffic-light pole: move the lamp
                if p:                                            # along the road, away from it
                    dx, dz, along = p
                    sh = math.copysign(LAMP_POLE_GAP, along) - along
                    x, z = x + dx * sh, z + dz * sh
                for sh in (0.0, 1.5, -1.5):                      # (too close to a building: a little along the road)
                    if ok(x + ux * sh, z + uz * sh, 4.5, LAMP_SOLID_GAP):
                        out.append((x + ux * sh, z + uz * sh))
                        break
                s += 9.0
    for k in POS:                                                # a lamp on both sides of every door
        if k in LATE:
            continue
        dx, dz = door(k)
        fx, fz = facing(k)
        for sx in (2.6, -2.6):                                   # (not at Feng Yun's, under its raised block)
            lx, lz = dx + sx * abs(fz), dz + sx * abs(fx)        # (along the wall the door is on)
            if k not in ("busstop", "gate", "grass", "fengyun") and ok(lx, lz, 3.0):
                out.append((lx, lz))
    return out


LAMPS = build_lamps() + HS.LAMPS + S1.LAMPS + PH.LAMPS + NA.LAMPS + NI.LAMPS
for _x, _z in LAMPS:
    SOLID_C.append((_x, _z, 0.25))

# benches around Cheng Kung Lake (the north side, by the main road, is left open for the lake's entrance)
BENCH_R = (LAKE_R[0] + 1.35, LAKE_R[1] + 1.35)
BENCH_SEAT_Y = 0.45                                               # the top of a bench's seat (people sit on it)
BENCHES = []
for _i in range(16):
    _ang = _i * 2 * math.pi / 16
    if 1.35 * math.pi < _ang < 1.65 * math.pi:
        continue
    _x, _z = LAKE_C[0] + math.cos(_ang) * BENCH_R[0], LAKE_C[1] + math.sin(_ang) * BENCH_R[1]
    _yaw = math.atan2(LAKE_C[0] - _x, LAKE_C[1] - _z)                  # (the seat faces the water)
    if blocked_pt(_x - math.sin(_yaw) * 1.3, _z - math.cos(_yaw) * 1.3, 0.75, 0.35):
        continue                                                  # no room behind it (by Gen IV: its wall was 0.4 m away)
    if any(r[0] - 0.85 < _x < r[2] + 0.85 and r[1] - 0.85 < _z < r[3] + 0.85 for r in FOOT):
        continue                                                  # nor on a footpath (by Gen IV it closed the way in)
    BENCHES.append((_x, _z, _yaw))
BENCH_LAKE = ["lake"] * len(BENCHES)                              # the lake of each bench: Cheng Kung ("lake") or Kun Ming


def _km_bench_ok(x, z, yaw):
    """Room for a bench by Kun Ming Lake: nothing solid, no path or road within reach, and you can stand behind it."""
    if any(r[0] - 1.6 <= x <= r[2] + 1.6 and r[1] - 1.6 <= z <= r[3] + 1.6 for r in SOLID_R + FOOT + SIDE + CARR):
        return False
    if any(math.hypot(x - c[0], z - c[1]) < c[2] + 1.6 for c in SOLID_C):
        return False
    bx, bz = x - math.sin(yaw) * 1.3, z - math.cos(yaw) * 1.3      # (behind it, away from the water)
    return not blocked_pt(bx, bz, 0.75, 0.35)


# ... and around Kun Ming Lake, where there is room (EECS and Gen III stand close to its long sides)
KM_BENCH_R = (KUNMING_R[0] + 1.35, KUNMING_R[1] + 1.35)
for _i in range(14):
    _ang = (_i + 0.5) * 2 * math.pi / 14
    _x, _z = KUNMING_C[0] + math.cos(_ang) * KM_BENCH_R[0], KUNMING_C[1] + math.sin(_ang) * KM_BENCH_R[1]
    _yaw = math.atan2(KUNMING_C[0] - _x, KUNMING_C[1] - _z)
    if _km_bench_ok(_x, _z, _yaw):
        BENCHES.append((_x, _z, _yaw))
        BENCH_LAKE.append("kunming")
_KM0 = BENCH_LAKE.index("kunming") if "kunming" in BENCH_LAKE else len(BENCHES)
SEATED = [(i, ["#e05a4f", "#4f86e0", "#59b36b", "#a65fd0"][k % 4]) for k, i in
          enumerate((1, 4, 7, 9) + ((_KM0 + 1,) if _KM0 + 1 < len(BENCHES) else ()))]
for _i in range(len(BENCHES)):                                   # lamps beside some of the benches (every third
    if (_i if _i < _KM0 else _i - _KM0 + 1) % 3:                  # by Cheng Kung Lake, from Kun Ming's third on) - not
        continue                                                  # one close to a building (by the old Gen I it closed the way
    _bx, _bz, _ = BENCHES[_i]                                     # past bench 0: you stood up into a tiny closed
    _cx, _cz = LAKE_C if BENCH_LAKE[_i] == "lake" else KUNMING_C  # pocket)
    _lx, _lz = _bx + (_bx - _cx) * 0.07 + 1.5, _bz + (_bz - _cz) * 0.07
    if blocked_pt(_lx, _lz, 1.2, 0.0):
        continue
    LAMPS.append((_lx, _lz))
    SOLID_C.append((_lx, _lz, 0.25))
for _bx, _bz, _ in BENCHES:
    SOLID_C.append((_bx, _bz, 0.85))

# ---------- trees ----------
ZONE_RECTS = {"gf": (-134.0, -69.0, 14.0, 48.0), "out": (18.0, -12.0, 62.0, 36.0), "nd": (18.0, -52.0, 62.0, -16.0)}
ZONE_COL = {"gf": "#69b068", "out": "#8e8e98", "nd": "#74b394"}
ZONE_LABEL_POS = {"gf": (-92.0, 44.0), "out": (20.0, 38.5), "nd": (20.0, -16.0)}
ZONE_LABEL_IDX = {"gf": 0, "out": 1, "nd": 2}


TREES = list(_TREES)                         # (x, z, size, shape): see trees.py


def tree_solid(t):
    """The trunk of a tree: (x, z, radius you cannot walk into)."""
    return (t[0], t[1], 0.32 * t[2])


for _t in TREES:
    SOLID_C.append(tree_solid(_t))
# lamps and trees are placed (around _SHELTER_PLACED): now the Nanda shelter stands where it is today (SHELTER)
for _old, _new in zip(_shelter_rects(*_SHELTER_PLACED["nanda"]), _shelter_rects(*SHELTER["nanda"])):
    SOLID_R[SOLID_R.index(_old)] = _new

# the late buildings: now they stand there, and the trees and lamps that were in their way do not
for _k in LATE:
    _b, (_x, _z), (_dx, _dz) = BUILD[_k], POS[_k], door(_k)
    _r = (_x - _b["w"] / 2, _z - _b["d"] / 2, _x + _b["w"] / 2, _z + _b["d"] / 2)
    for _t in [t for t in TREES if _r[0] - 1.7 < t[0] < _r[2] + 1.7 and _r[1] - 1.7 < t[1] < _r[3] + 4.6]:
        TREES.remove(_t)
        SOLID_C.remove(tree_solid(_t))
    _fz = max(_dz, _r[3] + 1.4)                                  # (Long Ka's door is under its walk: what is before the walk)
    for _l in [p for p in LAMPS if (_r[0] - 0.8 < p[0] < _r[2] + 0.8 and _r[1] - 0.8 < p[1] < _r[3] + 0.8)
               or math.hypot(p[0] - _dx, p[1] - _dz) < LAMP_DOOR_GAP or (abs(p[0] - _dx) < 1.3 and _fz - 0.5 < p[1] < _fz + 2.2)]:
        LAMPS.remove(_l)
        SOLID_C.remove((_l[0], _l[1], 0.25))
    SOLID_R.extend(LC.SOLID_R if _k == "salon" else [_r])     # (Long Ka: its covered walk is open)

# the edges of the maps: invisible walls along the cuts, wide enough that you stop ~1.5 m before the edge of whichever
# map you are on (solid for people and dogs, and for the way-finding; the buses drive through).  Added last, so that
# the lamps and trees were placed as before.
ZONE_WALLS = [(ZONE_CUT_X - 0.8, WORLD_Z[0] - 1.0, ZONE_CUT_X + 0.8, WORLD_Z[1] + 1.0),
              (ZONE_CUT_X - 0.8, ZONE_CUT_Z - 0.8, WORLD_X[1] + 1.0, ZONE_CUT_Z + 0.8)]
SOLID_R.extend(ZONE_WALLS)
rebuild_solids()

# what each map covers (x0, z0, x1, z1): ZONE_BOUNDS = the walkable map (what the mini-map shows), ZONE_EXT = what is
# drawn of its ground - EDGE_W further across the cuts, where it fades into the mist
_ISL = (ISLAND["cx"] - ISLAND["w"] / 2, ISLAND["cz"] - ISLAND["d"] / 2, ISLAND["cx"] + ISLAND["w"] / 2, ISLAND["cz"] + ISLAND["d"] / 2)
ZONE_BOUNDS = {"GF": (WORLD_X[0], WORLD_Z[0], ZONE_CUT_X, WORLD_Z[1]),
               "OUT": (ZONE_CUT_X, ZONE_CUT_Z, WORLD_X[1], WORLD_Z[1]),
               "ND": (ZONE_CUT_X, WORLD_Z[0], WORLD_X[1], ZONE_CUT_Z)}
ZONE_EXT = {"GF": (_ISL[0], _ISL[1], ZONE_CUT_X + EDGE_W, _ISL[3]),
            "OUT": (ZONE_CUT_X - EDGE_W, ZONE_CUT_Z - EDGE_W, _ISL[2], _ISL[3]),
            "ND": (ZONE_CUT_X - EDGE_W, _ISL[1], _ISL[2], ZONE_CUT_Z + EDGE_W)}
_INF = 1e9
ZONE_PART = {"GF": (-_INF, -_INF, ZONE_CUT_X, _INF),             # the maps themselves, without an outer edge
             "OUT": (ZONE_CUT_X, ZONE_CUT_Z, _INF, _INF),
             "ND": (ZONE_CUT_X, -_INF, _INF, ZONE_CUT_Z)}


def near_zone_wall(x, z, m):
    """Does a body of radius m standing at (x, z) touch the edge of a map?"""
    return any(x0 - m <= x <= x1 + m and z0 - m <= z <= z1 + m for x0, z0, x1, z1 in ZONE_WALLS)


def _pole_in_the_way(key):
    """Would this traffic-light pole close its sidewalk - stand where the student can walk, with less than ~0.7 m left
    beside it (between the 0.52 m the eye keeps from it and something solid or the edge of the map)?"""
    px, pz, dx, dz = SIG_POLES[key]
    ox, oz = -dz * key[2], dx * key[2]                            # across the sidewalk, away from the road

    def free(x, z):
        return not blocked_pt(x, z, 0.75, 0.35) and not near_zone_wall(x, z, 0.75)
    return free(px, pz) and not all(free(px + ox * u + dx * t, pz + oz * u + dz * t)
                                    for u in (0.6, 0.9, 1.2) for t in (-0.65, 0.0, 0.65))


# the poles not built (beside the Main Gate, on the sidewalk the edge of the campus map already makes narrow): the pole
# across the road still shows those lights
SIG_POLES_SKIP = {k for k in SIG_POLES if _pole_in_the_way(k)}


def clip_rect(r, c):
    """The part of rectangle r inside rectangle c (both (x0, z0, x1, z1)), or None."""
    x0, z0, x1, z1 = max(r[0], c[0]), max(r[1], c[1]), min(r[2], c[2]), min(r[3], c[3])
    return (x0, z0, x1, z1) if x1 - x0 > 1e-6 and z1 - z0 > 1e-6 else None

NPC_SHIRTS = ["#e05a4f", "#4f86e0", "#e0b44f", "#59b36b", "#a65fd0", "#e07fb0", "#3fb5b5", "#d9d9d9"]
NPC_PANTS = ["#2f3a5a", "#3b3b3b", "#5a4630", "#38506b"]
HAIRS = ["#2b2118", "#3b2a1c", "#111111", "#6b4a2b", "#1c1c28"]

"""Hsin Dorm (新齋, place "dorm": your room is in it), after photos of the real one: its plan, and what of it is solid
(nthu3d/hsin.py draws it).  A middle block of two towers with the entrance between them, and two wings of two towers
each, splayed out round a courtyard that opens to the south (the front).  Its back faces the south road and, beyond it,
XCB; the hall on its ground floor is open on both sides: you can walk through, from the courtyard to the back.

Scaled down like the rest of the campus.  Local coordinates: lx east, lz south, (0, 0) = the middle of the front wall of
the middle block.  No other module of the game is imported here (world.py takes everything from this one).
"""

import math

CX, FRONT = -73.5, 41.2                       # where local (0, 0) stands in the world
DEPTH, BACK_HW = 2.6, 6.6                     # the middle block: how deep it is, half as wide as its back
TOWER, RECESS, CORNER, BAY = 3.0, 3.2, 0.9, 2.0     # widths: a tower, the entrance recess, the corner to a wing, the
#                                               balconies between the two towers of a wing
ANGLE, WING_T = math.radians(40.0), 2.4       # how far the wings are turned, how thick they are
GROUND, FLOOR, FLOORS, TOP = 2.9, 1.68, 7, 15.6     # heights: the ground floor, each of the 7 floors above, the towers
HALF = RECESS / 2 + TOWER                     # half the front of the middle block
WING_L = 2 * TOWER + BAY
POS = (CX, FRONT - DEPTH / 2)                 # (world.POS: the middle of the middle block)
PASS_HW, PASS_H = 1.35, 2.5                   # the way through the hall: half its width, its height


def W(lx, lz):
    """Local -> world."""
    return (CX + lx, FRONT + lz)


_CA, _SA = math.cos(ANGLE), math.sin(ANGLE)
P0 = (HALF + CORNER, 0.35)                                        # the east wing: the two ends of its inner wall ...
P1 = (P0[0] + WING_L * _CA, P0[1] + WING_L * _SA)
Q0 = (P0[0] + WING_T * _SA, P0[1] - WING_T * _CA)                  # ... and of its outer wall (the west wing: mirrored)
Q1 = (P1[0] + WING_T * _SA, P1[1] - WING_T * _CA)

# the courtyard's planter: a low oval wall round a ring of grass, open in the middle (the way to the door)
OVAL, OVAL_R, OVAL_IN = (0.0, 3.85), (4.1, 1.45), (3.15, 0.75)      # its middle, its radii outside and inside
OVAL_GAP = 2.1                                                    # half as wide as the opening
TREE = (-3.7, 0.42, 0.62)                                         # a small tree by the entrance (lx, lz, size)


def _slices(step):
    """The east wing as rectangles (lx0, lz0, lx1, lz1) side by side, each `step` wide."""
    poly, out = [P0, P1, Q1, Q0], []
    x0, x1 = min(p[0] for p in poly), max(p[0] for p in poly)
    n = int(math.ceil((x1 - x0) / step))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        mid, zs = (a + b) / 2, []
        for (px, pz), (qx, qz) in zip(poly, poly[1:] + poly[:1]):
            if min(px, qx) <= mid <= max(px, qx) and abs(qx - px) > 1e-9:
                zs.append(pz + (qz - pz) * (mid - px) / (qx - px))
        out.append((a, min(zs), b, max(zs)))
    return out


def _world(rects):
    out = []
    for x0, z0, x1, z1 in rects:
        for s in (1, -1):                                          # (both wings)
            a, b = sorted((CX + s * x0, CX + s * x1))
            out.append((a, FRONT + z0, b, FRONT + z1))
    return out


WINGS = _world(_slices(0.5))                                       # the wings, solid (x0, z0, x1, z1)
WINGS_ROUGH = _world(_slices(2.0))                                 # ... as a few boxes: what hides what (ui.py)
MAIN = [(CX - BACK_HW, FRONT - DEPTH, CX - PASS_HW, FRONT), (CX + PASS_HW, FRONT - DEPTH, CX + BACK_HW, FRONT)]   # the middle block
SOLID_R = MAIN + WINGS
SOLID_C = [W(*TREE[:2]) + (0.3,)]
LIGHTS = [W(0.0, 1.3), W(0.0, -1.3)]                 # the light of the entrance and of the hall
LAMPS = [W(-3.7, 6.0), W(3.7, 6.0)]                                # two street lamps before the courtyard
YARD = (CX - 8.0, 34.8, CX + 8.0, FRONT - DEPTH)                   # the paved yard at its back, by the road (x0, z0, x1, z1)
COURT = (CX - 4.9, FRONT, CX + 4.9, FRONT + 6.2)                   # the middle of the courtyard
_RX, _RZ = P0[0] + 4.6 * _CA - 2.05 * _SA, P0[1] + 4.6 * _SA + 2.05 * _CA      # the bike lots, one along each wing:
BIKE_LOTS = [(W(s * _RX, _RZ), s * (math.pi - ANGLE)) for s in (1, -1)]           # (middle, which way the bikes face: the wall)
LOT_W, LOT_D, BIKES, BIKE_GAP = 5.2, 3.2, 6, 0.64


def lot_pt(lot, lx, lz):
    """A point of a bike lot: lx to the left of its middle (as the bikes face), lz forward, towards the stands."""
    (x, z), a = lot
    return x + lx * math.cos(a) + lz * math.sin(a), z - lx * math.sin(a) + lz * math.cos(a)


SOLID_C += [lot_pt(_l, 3.6 * (_i / 6 - 0.5) * 0.75, 0.0) + (0.6,) for _l in BIKE_LOTS for _i in range(7)]
HEDGE = (CX - 15.0, 50.1, CX + 15.0, 50.9, 1.25)                   # a hedge behind the courtyard, at the edge of the map (..., height)
HALL = (CX - PASS_HW, FRONT - DEPTH, CX + PASS_HW, FRONT)          # the way through the hall



def oval(rx, rz, n=44):
    """The two halves (west, east) of an oval round the planter's middle, as lists of local points: the opening between
    them is left out."""
    out = []
    a0 = math.asin(min(1.0, OVAL_GAP / rx))
    for s in (-1, 1):
        half = []
        for i in range(n + 1):
            a = a0 + (math.pi - 2 * a0) * i / n                    # (from the back of the opening round to its front)
            half.append((OVAL[0] + s * rx * math.sin(a), OVAL[1] - rz * math.cos(a)))
        out.append(half)
    return out


for _h in oval((OVAL_R[0] + OVAL_IN[0]) / 2, (OVAL_R[1] + OVAL_IN[1]) / 2, 12):
    SOLID_C += [W(*_p) + (0.42,) for _p in _h]

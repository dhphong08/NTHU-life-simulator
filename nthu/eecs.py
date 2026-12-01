"""The EECS building (資電館, place "cs"), after photos of the real one: its plan, and what of it is solid (nthu3d/eecs.py
draws it).  A white U of eight floors round a court that opens to the south: in the middle of its north side a tower with
two tall screens, folded like an open book, over the entrance - a portico on a terrace, steps and a green ramp up to it -;
the west wing comes down towards the road in steps, the east wing keeps its height.

Scaled down like the rest of the campus; world coordinates (x east, z south).  No other module of the game is imported
here (world.py takes everything from this one).
"""

XW, XE = -60.0, -47.0                         # its west and its east side
WING = 3.2                                    # how wide the wings are
CX = (XW + XE) / 2
CW, CE = XW + WING, XE - WING                 # the court: its west and its east side ...
FRONT, COURT, BACK = -28.0, -36.2, -42.4      # ... the wings' front, the court's north side, the building's back
STEPS = -30.6                                 # where the steps up to the terrace begin (in front of them: the door's spot)
GROUND, FLOOR, FLOORS = 2.2, 1.6, 8           # heights: the ground floor, each of the floors above, how many in all
TOP = GROUND + FLOOR * (FLOORS - 1)
TERRACE = 0.75                                # the terrace before the entrance, its edge by the steps
TERRACE_Z = -31.9
TOWER_HW, TOWER_Z = 1.75, COURT + 0.9         # the tower: half its width, its front
WEST = [(COURT, -34.2, 8), (-34.2, -32.2, 7), (-32.2, -30.2, 6), (-30.2, FRONT, 5)]    # the west wing's steps: (from, to, floors)
NOTCH, NOTCH_Z = (XW, XW + 2.2, 7), -38.4     # the top floor is missing over this end of the back (x0, x1, floors), as far as
PORTICO = (CX - 2.3, TERRACE_Z - 1.4, CX + 2.3, 3.2, 3.65)      # the roof over the entrance: x0, its front, x1, from ... to
RAMP = (CE - 1.15, -31.4, CE, -28.4)          # the ramp along the east wing (x0, z0, x1, z1)
PLANTER = (CW, -30.5, CW + 1.1, -28.6)        # the planter with benches along the west wing

POS = (CX, (BACK + STEPS) / 2)                # (world.POS, BUILD: everything behind the foot of the steps)
WIDTH, DEPTH = XE - XW, STEPS - BACK
WINGS = [(XW, STEPS, CW, FRONT), (CE, STEPS, XE, FRONT)]
SOLID_R = WINGS + [RAMP, PLANTER]
LIGHTS = [(CX, -33.4)]                        # the light over the entrance


def level(k):
    """The height of floor k (0 = the ground floor)."""
    return GROUND + (k - 1) * FLOOR if k else 0.0

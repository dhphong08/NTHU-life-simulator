"""Gen III (place "gen3"), after photos of the real one, 綜合三館: its plan, and what of it is solid (nthu3d/gen3.py draws
it).  Built like Gen II across the road - nine storeys of a deep white grid of windows - but the other way round: its
front, towards the north road, is the long side, with the way in in the middle: a tall wall of dark glass, three
storeys high in a deep white frame, at the top of a broad flight of steps; before the steps a car park down to the
sidewalk, cars parked either side of the way up.  At the back it is U-shaped round a paved court: at the back of the
court another entrance hall of dark glass under the floors above, the wings' ends tall blank white towers with an open
square frame on top (as on Gen II), in the court a tall box of green glass (the basement's skylight) and planters.

Scaled down like the rest of the campus; world coordinates (x east, z south).  Only gen2 (the same storeys, towers and
frames) is imported here; world.py takes everything else from this module.
"""

from . import gen2 as G2

MID_X = -28.5                                 # the middle of the front, the way in (the steps) and the court
X0, X1 = -36.5, -20.5                         # (the west end where the old one's was, by Kun Ming Lake)
Z1 = -34.5                                    # the front (south, towards the road)
BACK = -39.0                                  # the back of the middle block = the south side of the court
Z0 = -43.0                                    # the wings' ends (north)
COURT_W = 8.0
WING_W = (X1 - X0 - COURT_W) / 2
CX0, CX1 = MID_X - COURT_W / 2, MID_X + COURT_W / 2
LEVELS, LEVEL, TOP = G2.LEVELS, G2.LEVEL, G2.TOP
TOWER = G2.TOWER                              # the wings' ends: blank towers this deep (and G2.TOWER_UP taller)
HALL_IN = 0.6                                 # the court's entrance hall: its glass this far under the floors above
ENT = (MID_X - 2.6, MID_X + 2.6)              # the front entrance: the glass between the sides of its white frame
ENT_UP = 3                                    # storeys of glass
JAMB = 0.45                                   # the frame: how wide its sides are, and how far it stands out
LANDING = (ENT[0] - 1.6, ENT[1] + 1.6)        # the landing before the glass (x), railed at its ends and front
PLAT, PLAT_D = 0.6, 1.2                       # its height and depth
STEPS, STEP_D = 4, 0.3                        # the steps down from it, as wide as the glass
STAIR_Z = Z1 + PLAT_D + STEPS * STEP_D        # the foot of the steps
DOOR = (MID_X, STAIR_Z + 0.95)                # where you stand before it (world.door)
WALK_Z = -24.8                                # the north road's sidewalk: its outer edge (world: NODES["B"] z + HALF)
LOT = (X0 + 0.7, STAIR_Z, X1 - 0.7, WALK_Z)   # the car park (asphalt), up to the sidewalk
AISLE = (MID_X - 2.7, MID_X + 2.7)            # the way through it to the steps; the cars park either side
CAR_L, CAR_W, SPACE = 4.3, 1.85, 2.5          # a car; a parking space (how wide)
SPACES_Z = [STAIR_Z + SPACE * (i + 0.5) for i in range(2)]   # the spaces of each row (their middles, z)
# (x0, x1, z, colour) of the parked cars, their noses to the aisle (the west space next to the steps stays empty)
CARS = [(AISLE[0] - CAR_L, AISLE[0], SPACES_Z[1], "#d2452e"),
        (AISLE[1], AISLE[1] + CAR_L, SPACES_Z[0], "#ececea"), (AISLE[1], AISLE[1] + CAR_L, SPACES_Z[1], "#b6b9be")]
SKYLIGHT = (MID_X + 1.9, Z0 + 1.7, 1.5, 0.9, 2.1)        # the green glass box in the court (x, z, width, depth, height)
PLANTERS = [(CX0 + 0.4, BACK - 1.3, CX0 + 2.4, BACK - 0.45), (CX1 - 2.4, BACK - 1.3, CX1 - 0.4, BACK - 0.45)]

POS = (MID_X, (BACK + Z1) / 2)                # the middle block (world.BUILD "gen3": the wings are WINGS)
WIDTH, DEPTH = X1 - X0, Z1 - BACK
HEIGHT = TOP + G2.TOWER_UP + G2.FRAME
WINGS = [(X0, Z0, CX0, BACK), (CX1, Z0, X1, BACK)]
SOLID_R = WINGS + PLANTERS + [(LANDING[0], Z1, LANDING[1], Z1 + PLAT_D), (ENT[0], Z1 + PLAT_D, ENT[1], STAIR_Z),
                              (SKYLIGHT[0] - SKYLIGHT[2] / 2, SKYLIGHT[1] - SKYLIGHT[3] / 2,
                               SKYLIGHT[0] + SKYLIGHT[2] / 2, SKYLIGHT[1] + SKYLIGHT[3] / 2)]
SOLID_R += [(x0, z - CAR_W / 2, x1, z + CAR_W / 2) for x0, x1, z, _c in CARS]
COURT = (CX0, Z0, CX1, BACK)                  # paved
NO_BRANCHES = [(X0 - 0.4, Z0 - 0.4, X1 + 0.4, STAIR_Z + 0.2)]
LIGHTS = [(MID_X, Z1 + 0.5), (MID_X, BACK - 0.5)]       # over the front landing; out of the court's hall

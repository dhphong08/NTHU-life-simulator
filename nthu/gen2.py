"""Gen II (place "gen2": the campus bus stop stands before it), after photos of the real one, 綜合二館: its plan, and what
of it is solid (nthu3d/gen2.py draws it).  A tall white block of nine storeys, U-shaped round a paved court that
opens north towards the bus stop: at the back of the court the entrance hall, two storeys of dark glass under the
floors above, held up by a row of columns; two wings either side of the court.  All of it a deep grid of windows
with sunshades - but for the wings' ends, towards the road: tall blank white towers with a strip of small windows up
the middle and an open square frame on top.  A big exhibition banner hangs at the foot of one of them.

Scaled down like the rest of the campus; world coordinates (x east, z south).  No other module of the game is imported
here (world.py takes everything from this one).
"""

MID_X = -36.6                                 # the middle of the court (the door: where it was before, by the bus stop)
COURT_W, WING_W = 7.0, 3.0
Z0, Z1 = -12.0, -5.5                          # the wings' ends (north, towards the road) .. the back (south)
COURT_Z1 = -9.0                               # the back of the court: the front of the middle block
X0, X1 = MID_X - COURT_W / 2 - WING_W, MID_X + COURT_W / 2 + WING_W
CX0, CX1 = MID_X - COURT_W / 2, MID_X + COURT_W / 2          # the court
LEVELS, LEVEL = 9, 1.52                       # storeys, each this high
TOP = LEVELS * LEVEL
HALL_IN = 0.6                                 # the entrance hall's glass, set back under the floors above
TOWER = 1.2                                   # the wings' north ends: blank towers this deep, TOWER_UP taller
TOWER_UP = 0.7
FRAME = 1.5                                   # the open square frame on top of each tower (its side)
DOOR = (MID_X, COURT_Z1 - 1.4)                # where you stand before it (world.door)

POS = (MID_X, (COURT_Z1 + Z1) / 2)            # the middle block (world.BUILD "gen2": the rest are WINGS)
WIDTH, DEPTH = COURT_W, Z1 - COURT_Z1
HEIGHT = TOP + TOWER_UP + FRAME
WINGS = [(X0, Z0, CX0, Z1), (CX1, Z0, X1, Z1)]
SOLID_R = list(WINGS)
COLUMNS = [CX0 + COURT_W / 8 + COURT_W / 4 * i for i in range(4)]     # before the entrance hall (x)
PLANTERS = [(CX0, Z0 + 0.4, CX0 + 0.7, COURT_Z1 - 0.5), (CX1 - 0.7, Z0 + 0.4, CX1, COURT_Z1 - 0.5)]   # along the court
SOLID_R += PLANTERS
COURT = (CX0, Z0, CX1, COURT_Z1)              # paved, as the way in
NO_BRANCHES = [(X0 - 0.4, Z0 - 0.4, X1 + 0.4, Z1 + 0.4)]
LIGHTS = [(MID_X, COURT_Z1 - 0.6)]            # the hall's lights, out over its doors

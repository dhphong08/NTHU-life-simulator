"""Delta (place "delta": the Delta Building, 台達館), after photos of the real one: its plan, and what of it is solid
(nthu3d/delta.py draws it).  A tall block of ten storeys: the lowest three of red brick, the rest tiled a pale pink
with a white band at every floor and rows of windows, two strips of dark red brick louvres up the front; its ends
grey, with a stack of balconies behind glass railings at the front corner.  The way in, in the middle of the front
(towards the footpath down to the north road, between the Gymnasium and EECS): a wall of glass in a tall red brick
frame with the name, 台達館, down its east side, up a broad flight of steps between two planters.

Scaled down like the rest of the campus; world coordinates (x east, z south).  No other module of the game is imported
here (world.py takes everything from this one).
"""

MID_X = -61.5                                 # the middle of the front: the footpath comes up to it
X0, X1 = MID_X - 6.0, MID_X + 6.0
Z0, Z1 = -53.0, -45.0                         # the back (north) .. the foot of the steps (south)
WALL_Z = Z1 - 1.3                             # the front wall: the steps and the planters lie before it
LEVELS, LEVEL = 10, 1.45
TOP = LEVELS * LEVEL
PODIUM = 3                                    # storeys of red brick
ENT = (MID_X - 2.3, MID_X + 2.3)              # the glass of the way in, between the brick frame's sides
FRAME_W = 0.6                                 # how wide the frame's sides are
FLOOR = 0.6                                   # the entrance's floor, up the steps
STEPS = 4                                     # (each 0.3 deep)
PLANTERS = [(X0, ENT[0] - 0.05), (ENT[1] + 0.05, X1)]     # either side of the steps (x), from WALL_Z to Z1
STRIPS = [X0 + 3.0, X1 - 3.0]                 # the dark red louvres up the front (x of their middles)
BALC, BALC_OUT = 1.6, 0.75                    # the balconies: along each end from its front corner; how far out

POS = ((X0 + X1) / 2, (Z0 + Z1) / 2)
WIDTH, DEPTH = X1 - X0, Z1 - Z0
HEIGHT = TOP + 0.9                            # (the white frame round the roof)
NO_BRANCHES = [(X0 - BALC_OUT - 0.3, Z0 - 0.4, X1 + BALC_OUT + 0.3, Z1 + 0.3)]
LIGHTS = [(MID_X, Z1 - 0.4)]                  # over the steps

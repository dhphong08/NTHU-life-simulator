"""The Gymnasium (place "gym", 體育館: a sport on each of its four floors - nthu/data.py SPORTS), after photos of the real
one: its plan (nthu3d/gym.py draws it).  A white block faced with small tiles, its storeys tall: big windows of dark
glass in deep frames that stand out from the wall and narrow towards the glass - three across the front over the way
in, a row along each side - massive piers at the corners, a railing round the flat roof.  The way in, in the middle of
the front (towards the north road): glass doors under a deep box of a canopy, a glass notice board with a little roof
either side of it.

Scaled down like the rest of the campus; world coordinates (x east, z south).  No other module of the game is imported
here (world.py takes everything from this one).
"""

X0, X1 = -75.5, -63.5                         # (where the old one stood: between the Sports Field and Delta's footpath)
Z0, Z1 = -37.0, -27.0                         # the back (north) .. the front (south, towards the north road)
DOOR_X = (X0 + X1) / 2
LEVELS, LEVEL = 4, 3.0                        # (its four floors: fitness, table tennis, volleyball, basketball)
TOP = LEVELS * LEVEL
PARAPET = 0.9                                 # the low wall round the roof (a railing on it)
BIG = [(X0 + 2.2, 3.0), (DOOR_X, 3.0), (X1 - 2.2, 3.0)]   # the big windows of the front: (x of the middle, width)
CANOPY = (DOOR_X - 2.0, DOOR_X + 2.0, 1.2, 2.5)           # the canopy over the way in: from x, to x, how far out, how high
BOARDS = [(X0 + 1.0, X0 + 3.4), (X1 - 3.4, X1 - 1.0)]     # the notice boards either side (x)

POS = ((X0 + X1) / 2, (Z0 + Z1) / 2)
WIDTH, DEPTH = X1 - X0, Z1 - Z0
HEIGHT = TOP + PARAPET
NO_BRANCHES = [(X0 - 0.5, Z0 - 0.5, X1 + 0.5, Z1 + CANOPY[2] + 0.3)]
LIGHTS = [(DOOR_X, Z1 + 0.7)]                 # under the canopy

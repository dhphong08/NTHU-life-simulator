"""Service Center 1 (place "service1": AC cards, top-ups), after photos of the real one, the Dormitory Service Center in the
west end of 義齋: its plan, and what of it is solid (nthu3d/service1.py draws it).  A white block of four floors along the
road; its west end, towards Hsin Dorm, is a wall wider than the block - with a curved bay of windows and the yellow sign
- whose ends fold back to the block's sides (the fins); the entrance is on the north side, beside one of them, a round
stair tower on the south side.

Scaled down like the rest of the campus; world coordinates (x east, z south).  No other module of the game is imported
here (world.py takes everything from this one).
"""

X0, X1, Z0, Z1 = -57.0, -48.6, 37.7, 43.5     # the block
FIN, FOLD, WALL_T = 1.2, 2.0, 0.22            # how far the west wall runs on past the block, how far back its ends fold,
#                                               how thick it is there
GROUND, FLOOR, FLOORS, TOP = 2.9, 1.95, 3, 9.3     # heights: the ground floor, each of the 3 floors above, the roof's edge
BAY_R = 1.85                                  # the bay: its radius
DOOR_X = -54.0                                # the middle of the entrance
TOWER = (-53.6, Z1 + 0.15, 0.9)               # the stair tower (x, z, radius)
SHRUBS = [(-51.6, Z0 - 0.85, 2.9), (-50.5, Z0 - 0.75, 3.4), (-49.4, Z0 - 0.85, 2.6)]     # conifers on the lawn (x, z, height)

POS = ((X0 + X1) / 2, (Z0 + Z1) / 2)
WIDTH, DEPTH = X1 - X0, Z1 - Z0
SOLID_R = []
for _i in range(5):                           # the two fins: triangles, as strips across
    _a, _b = FOLD * _i / 5, FOLD * (_i + 1) / 5
    _h = FIN * (1.0 - (_a + _b) / 2 / FOLD)
    SOLID_R += [(X0 + _a, Z0 - _h, X0 + _b, Z0), (X0 + _a, Z1, X0 + _b, Z1 + _h)]
SOLID_C = [TOWER] + [(_x, _z, 0.45) for _x, _z, _h in SHRUBS]
LAMPS = [(-50.2, 34.5)]                       # the street lamp in front of it, on the sidewalk
LIGHTS = [(DOOR_X, Z0 - 0.9)]                 # the light over the entrance

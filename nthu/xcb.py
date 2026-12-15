"""XCB (place "xcb", 小吃部: McDonald's, 7-Eleven and the canteen's stalls inside), after photos of the real one: its plan,
and what of it is solid (nthu3d/xcb.py draws it).  A long, low white hall under a flat roof with a deep white edge; it
stands a little above the street.  Its front, towards the main road: the entrance in the middle up a flight of steps,
under a slatted white canopy with the welcome sign over it (歡迎蒞臨國立清華大學小吃部 in rainbow lights); left of it the
name in gold (清華 小吃部) and a terrace with tables behind a glass railing, right of it a ramp along the wall.  On the
roof a round water tower and pipes.  The back, towards Hsin Dorm: a covered way on white posts, the back door, an ATM;
a spiral stair up to the roof at its east end.

Scaled down like the rest of the campus; world coordinates (x east, z south).  No other module of the game is imported
here (world.py takes everything from this one).
"""

X0, X1, Z0, Z1 = -59.5, -42.5, 8.0, 14.0      # the footprint (world.BUILD "xcb": 17 x 6, its front on the north)
DOOR_X = -51.0                                # the middle of the entrance (and of the front)
FLOOR = 0.45                                  # the hall's floor over the street: three steps
SET = 1.3                                     # the walls stand this far back from the front: the terrace, the landing
#                                               and the ramp lie in front of them
WALL_Z = Z0 + SET
EDGE = (3.45, 4.25)                           # the roof slab: its deep white edge (from, to); the walls stand under it
TOP = EDGE[1]
ENT = (DOOR_X - 2.0, DOOR_X + 2.0)            # the entrance: three bays of glass doors between four white pillars
TERRACE = (ENT[1] + 0.15, X1)                 # seen from the road, left of it (east): the name in gold, the terrace
RAMP = (X0 + 0.4, ENT[0] - 0.15)              # right of it (west): the ramp, down from the landing at the door
STEPS = 3                                     # the steps up to the landing (each FLOOR / STEPS high, 0.2 deep)
TOWER = (DOOR_X - 2.6, (Z0 + Z1) / 2 + 0.6, 0.7)    # the water tower on the roof (x, z, radius)
WALK = 1.7                                    # the covered way along the back: how deep
POSTS = [-54.0, -50.6, -47.2, -43.6]          # its posts (x), clear of the brick way to the back door
ATM = -58.75                                  # the ATM in the back wall (x), left of the back door
SPIRAL = (X1 - 0.2, Z1 + 1.15, 0.85)          # the spiral stair at the east end of the back (x, z, radius)

POS = ((X0 + X1) / 2, (Z0 + Z1) / 2)
WIDTH, DEPTH = X1 - X0, Z1 - Z0
SOLID_R = []
SOLID_C = [SPIRAL]
NO_BRANCHES = [(X0 - 0.4, Z0 - 0.4, X1 + 0.4, Z1 + WALK + 0.2)]      # the roof's edge, the covered way
LIGHTS = [(DOOR_X, Z0 - 0.5), (-57.0, Z1 + 1.0)]   # under the canopy; by the back door

"""The Student Union (place "club": 學生活動中心, where the clubs meet), after photos of the real one: its plan, and what
of it is solid (nthu3d/union.py draws it).  A block of small white tiles, five storeys, a grid of deep-set windows; in
the middle of the front the way in: a wall of glass set back behind a cage of light blue steel - orange beams round
its top storey - up a few steps; on its left the name on a yellow board between two orange posts, on a block of
concrete; on its right a stair tower a storey taller, two long purple banners down its front (the school's motto, a
panda at the bottom), a red-brick planter and a tall pole of spotlights before it.  Behind it the students' bicycles
in a row.

The front faces south (the main road).  Scaled down like the rest of the campus; world coordinates (x east, z south).
No other module of the game is imported here (world.py takes everything from this one).
"""

X0, X1 = -67.0, -59.0                         # (where the old one stood: between the west road and Physics)
Z0, Z1 = -13.0, -7.4                          # the back (towards the north road) .. the front (south, the main road)
GROUND, LEVEL, LEVELS = 3.0, 1.5, 4           # the ground floor's height; the storeys above it
ROOF = GROUND + LEVEL * LEVELS
TOP = ROOF + 0.35                             # (with the parapet)
BAY = (3.0, 6.2)                              # the way in: from .. to, metres along the front from its west end
RECESS = 0.7                                  # how far its glass is set back
DOOR = (3.85, 5.35)                           # the glass doors (along the front)
FRAME_S = (3.06, 3.78, 5.42, 6.14)            # the posts of the steel cage before the glass (along the front) ...
FRAME_OUT = 0.25                              # ... and how far out of the front they stand
TOWER = (6.2, 8.0)                            # the stair tower: along the front; how far it stands out; its top
TOWER_OUT, TOWER_TOP = 0.35, ROOF + 1.6
BANNERS = (("厚德載物", 6.33, 6.95), ("自強不息", 7.25, 7.87))   # down the tower: the words, from .. to (along)
BANNER_Y = (2.2, ROOF + 1.1)
STEPS, STEP_H, STEP_D = 3, 0.12, 0.3          # up to the doors, as wide as the bay
PEDESTAL = (1.55, 2.85, 0.45, 1.25, 0.6)      # the name's block: from .. to along, from .. to out, how high
POSTS = (1.75, 2.65)                          # the two orange posts on it (along)
NAME = "學生活動中心"
PLANTER = (6.3, 7.9, 0.5, 1.3, 0.5)           # the red-brick planter: along, out, how high
POLE = (7.55, 0.9, 7.2)                       # the spotlights' pole in it: along, out, how high
BIKE_Z0 = -15.0                               # the bicycles behind it stand between here and the back wall
BIKES, BIKE_GAP = 11, 0.68

POS = ((X0 + X1) / 2, (Z0 + Z1) / 2)
WIDTH, DEPTH, HEIGHT = X1 - X0, Z1 - Z0, TOWER_TOP
DOOR_X = X0 + (DOOR[0] + DOOR[1]) / 2
SOLID_R = [(X0 + PEDESTAL[0], Z1 + PEDESTAL[2], X0 + PEDESTAL[1], Z1 + PEDESTAL[3]),
           (X0 + PLANTER[0], Z1 + PLANTER[2], X0 + PLANTER[1], Z1 + PLANTER[3]),
           (X0 + TOWER[0], Z1, X0 + TOWER[1], Z1 + TOWER_OUT),
           (X0 + 0.25, BIKE_Z0, X1 - 0.25, Z0)]
SOLID_C = [(X0 + s, Z1 + FRAME_OUT, 0.1) for s in FRAME_S]
LIGHTS = [(DOOR_X, Z1 + 0.5)]                 # over the doors, under the cage's first beam

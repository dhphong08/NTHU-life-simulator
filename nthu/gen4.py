"""Gen IV (place "gen4"), after photos of the real one: its plan, and what of it is solid (nthu3d/gen4.py draws it).

A long block of two floors east of Cheng Kung Lake, along the edge of the campus, its front towards the lake (west).
Seen from the lake, from left (north, by the main road) to right (south): a plain block that stands out, the FamilyMart
up a few steps under a balcony, a stair along the wall up to a landing on the first floor - a roof of glass on steel
over both, the way in under the landing -, then the classrooms behind wide windows, a fluted pillar between them.  The
back and the two ends: dark grey below - windows behind pale grilles, air conditioners on the ground -, light grey
above - windows behind black railings, small vents over them.

Scaled down like the rest of the campus; world coordinates (x east, z south).  No other module of the game is imported
here (world.py takes everything from this one).
"""

XF, XB = 11.8, 16.4                 # the front (the wall the other parts stand out from) and the back
ZN, ZS = 13.4, 34.0                 # the north end (towards the main road) and the south end
GROUND, UPPER = 3.0, 2.6            # heights: the ground floor, the first floor
TOP = GROUND + UPPER                # the roof's edge
# the parts of the front, from north to south: (from, to) in z
LEFT, OUT = (ZN, 16.8), 1.0         # the plain block, OUT metres out of the front
SHOP, SHOP_Y = (16.8, 19.8), 0.6    # the FamilyMart, its floor SHOP_Y up four steps ...
STEPS_OUT = 1.0                     # ... that come STEPS_OUT out
STAIR, STAIR_W = (20.0, 24.0), 1.1  # the stair: its foot and its top (at the landing), how wide it is
PLANTER = 0.25                      # the planter before it, this much wider than the stair
LANDING, LAND_OUT = (24.0, 26.6), 2.2       # the landing on the first floor, how far out it comes; the way in under it
GLASS = (21.8, LANDING[1])          # the glass roof over the top of the stair and the landing
BLOCK, BAYS = (LANDING[1], ZS), 4   # the classrooms, in BAYS bays
PORCH_STEP = 0.6                    # the step before the door under the landing: how far it comes out

DOOR = (XF - STEPS_OUT - 1.2, (SHOP[0] + SHOP[1]) / 2)     # where you stand to go in: before the FamilyMart's steps
FACE = (-1.0, 0.0)                  # (the door faces west)

POS = ((XF + XB) / 2, (ZN + ZS) / 2)
WIDTH, DEPTH = XB - XF, ZS - ZN
WINGS = [(XF - OUT, LEFT[0], XF, LEFT[1])]
# the two columns under the landing: thin, solid only for the student (nthu3d/gen4.py: the camera guard); they stand
# on corners of the 1 m cells of the way-finding (paths.py), so that they close none of them - the walk along the front
COLUMNS = [(XF - 1.8, LANDING[0]), (XF - 1.8, LANDING[0] + 2.0)]
DOOR_S = ((LANDING[0] + LANDING[1]) / 2 - 0.55, (LANDING[0] + LANDING[1]) / 2 + 0.65)             # the door under it
SOLID_R = WINGS + [(XF - STEPS_OUT, SHOP[0], XF, SHOP[1]),                                  # the FamilyMart's steps
                   (XF - STAIR_W - PLANTER, STAIR[0], XF, STAIR[1]),                        # the stair, its planter
                   (XF - PORCH_STEP, DOOR_S[0] - 0.1, XF, DOOR_S[1] + 0.1)]                 # the step under the landing
BUSHES = [(XF - 0.55, BLOCK[0] + 2.3, 0.5, 1), (XF - 0.55, ZS - 1.0, 0.45, 1)]      # (x, z, size, copper?): by the
#                                                                  classrooms' wall (soft: the camera guard, as the columns)
SOLID_C = []
PAVING = [(8.4, SHOP[0], XF, LANDING[1])]      # paved: before the FamilyMart and the stair, under the landing
#                                                 (world.FOOT: the way along the front, where you arrive)
NO_BRANCHES = [(XF - LAND_OUT - 0.1, GLASS[0], XF, GLASS[1])]          # (the glass roof: no tree grows into it)
LIGHTS = [(XF - 0.6, (SHOP[0] + SHOP[1]) / 2), (XF - 1.1, (LANDING[0] + LANDING[1]) / 2)]   # under the balcony, the landing

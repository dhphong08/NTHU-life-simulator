"""Shui Mu (place "shuimu": the canteen, and a FamilyMart inside - data.SHOPS "family_sm"), after photos of the real one,
水木生活中心: its plan, and what of it is solid (nthu3d/shuimu.py draws it).  A white two-storey block; its front, towards
the south road.  Seen from the road, on the left a round white tower taller than the block with 水木生活中心 down it in
purple; beside it the entrance, set back, up a few steps, a red sign over the glass doors and a balcony above; on the
right the wing with the shops - purple awnings over them, a white wavy railing before them - under the half-round
windows of the floor above.  The east side (the FamilyMart: its sign over its shop front) has the same windows; a
tall stair tower stands at the back.

Scaled down like the rest of the campus; world coordinates (x east, z south).  No other module of the game is imported
here (world.py takes everything from this one).
"""

X0, X1, Z0, Z1 = -46.0, -37.0, 37.5, 44.0     # the block (its front on the north, towards the road)
FLOOR, TOP = 3.2, 6.4                         # the upper floor; the roof
PARAPET = 0.4                                 # the low wall round the roof
DRUM = (X1 - 1.4, Z0 + 0.5, 1.4, 7.4)         # the round tower (x, z, radius, height): seen from the road, left of the door
ENT = (DRUM[0] - DRUM[2] - 2.0, DRUM[0] - DRUM[2])    # the entrance (x from, to), set back IN
IN = 0.8
DOOR_X = (ENT[0] + ENT[1]) / 2
STEP_H, STEPS = 0.15, 3                       # the steps up to it (outside: 0.2 m deep each)
WING = (X0, ENT[0])                           # right of it: the shops (their fronts set back SHOP_IN, a terrace before)
SHOP_IN, TERRACE_H = 1.0, 0.35
STAIR = (X0, Z1 - 1.8, X0 + 1.8, Z1, 9.4)     # the stair tower at the back (x0, z0, x1, z1, height)

POS = ((X0 + X1) / 2, (Z0 + Z1) / 2)
WIDTH, DEPTH, HEIGHT = X1 - X0, Z1 - Z0, TOP + PARAPET
SOLID_C = [DRUM[:3]]
NO_BRANCHES = [(X0 - 0.3, Z0 - 1.0, X1 + 0.5, Z1 + 0.3)]
LIGHTS = [(DOOR_X, Z0 - 0.4)]                 # over the steps

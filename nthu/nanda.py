"""Nanda Campus (place "nanda", the campus of the former Hsinchu University of Education), after photos of the real
one: its plan (nthu3d/nanda.py draws it).  The gate on the street - two tall pillars of grey stone with a stone lintel
between them that bears the name 國立清華大學 in gold, a lower part on either side with a black iron gate - in front
of a pale grey building of four storeys over a ground floor of glass, its windows set deep in thick frames.

The front faces south (the road, the bus stop).  Scaled down like the rest of the map; world coordinates (x east,
z south).  The BUILD box and the two side parts stay where the old block and its wings stood (the door, the ways
round it); new and solid: the two pillars, which stand out of the front.  No other module of the game is imported here.
"""

POS = (28.0, -42.0)
X0, X1 = 23.5, 32.5
ZB, ZF = -45.0, -39.0                         # the back (north), the front (south: the gate)
GROUND, LEVEL, LEVELS = 2.4, 1.6, 4           # the building behind the gate: a glass ground floor, four storeys
TOP = GROUND + LEVEL * LEVELS
SIDE_DX, SIDE_W, SIDE_D, SIDE_DZ, SIDE_H = 5.8, 3.4, 4.0, 1.2, 4.5     # the lower parts of the gate (the old wings)
PILLAR_DX, PILLAR_W, PILLAR_H = 3.35, 1.5, 6.4                         # the two big pillars: from POS's x, square
PILLAR_Z = (ZF - 0.6, ZF + 0.9)               # (they stand out of the front)
LINTEL = (3.7, 5.5)                           # the lintel between them: from .. to (its plaque: the name)
NAME, NAME_SMALL = "國立清華大學", "南大校區"

WIDTH, DEPTH, HEIGHT = X1 - X0, ZF - ZB, TOP + 0.3
PILLARS = [(POS[0] + g * PILLAR_DX - PILLAR_W / 2, PILLAR_Z[0], POS[0] + g * PILLAR_DX + PILLAR_W / 2, PILLAR_Z[1])
           for g in (-1, 1)]
SIDES = [(POS[0] + g * SIDE_DX - SIDE_W / 2, POS[1] + SIDE_DZ - SIDE_D / 2, POS[0] + g * SIDE_DX + SIDE_W / 2,
          POS[1] + SIDE_DZ + SIDE_D / 2) for g in (-1, 1)]
SOLID_R = SIDES + PILLARS
LIGHTS = [(POS[0], PILLAR_Z[1] - 0.6)]        # under the lintel
LAMPS = [(22.0, -36.35)]                      # a street lamp in front of the west part (the door's lamps of before
#                                               would stand in the pillars; world.build_lamps keeps 2.4 m from the gate)

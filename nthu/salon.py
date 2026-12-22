"""Long Ka, the hair salon (place "salon", outside school), after photos of the real one: its plan, and what of it is
solid (nthu3d/salon.py draws it).  A narrow four-storey house of pink-beige brick tiles, as in a street of Hsinchu: the
ground floor set back under the upper ones (a covered walk, 騎樓) with the salon's glass front and, beside it, the
doorway of the stairs to the flats; over the walk the big black sign - the gold winged logo, five flags, "LONG KA HAIR
SALON" and 龍哥美髮店; a tall black sign standing out from the right corner; two aluminium windows on each floor above.

The front faces south (the main road).  World coordinates (x east, z south).  It is built late (world.LATE): the lamps
and trees stand where they always stood.  No other module of the game is imported here.
"""

X0, X1 = 25.0, 31.0                           # its width (as the old salon)
Z0, Z1 = -12.4, -7.0                          # the back .. the front of the floors above (the old front)
WALK = 1.7                                    # the covered walk: the ground floor is set back this far
ZG = Z1 - WALK                                # the salon's glass front
GROUND = 3.1                                  # the walk's ceiling
SIGN = (3.18, 4.86, 0.22)                     # the big sign: from, to (m up), how far it stands out
ROWS = ((5.0, 6.35), (7.05, 8.9), (9.85, 11.7))   # the windows of the floors above (2F - 4F)
LEDGES = (6.5, 9.4)                           # the bands between them
TOP = 12.2                                    # the roof (its parapet goes on 0.55 m higher)
PIER = (0.42, 0.45)                           # the piers at the front corners of the walk (along, deep)
SHOP = (0.15, 4.15)                           # along the front from its west end: the glass of the salon
DOOR = (1.8, 2.8)                             # its glass door
STAIRS = (4.5, 5.6)                           # the doorway of the stairs to the flats above
BLADE = (0.25, 1.1, 5.0, 11.3)                # the tall sign at the east corner: thick, wide (out), from, to (m up)
NAME_EN, NAME_ZH = "LONG KA HAIR SALON", "龍哥美髮店"
ADDRESS = "地址:新竹市東區民族路3號"

POS = ((X0 + X1) / 2, (Z0 + Z1) / 2)
WIDTH, DEPTH, HEIGHT = X1 - X0, Z1 - Z0, TOP + 0.55
DOOR_X = X0 + (DOOR[0] + DOOR[1]) / 2
DOOR_SPOT = (DOOR_X, ZG + 1.2)                # where you stand to go in: under the walk, before the glass door
SOLID_R = [(X0, Z0, X1, ZG),                                       # the house, its piers (the walk between them is open)
           (X0, Z1 - PIER[1], X0 + PIER[0], Z1), (X1 - PIER[0], Z1 - PIER[1], X1, Z1)]
LIGHTS = [(DOOR_X, Z1 - 0.8)]                 # the lights in the walk's ceiling

"""The Post Bank (place "postbank", the campus post office by the Main Gate), after photos of the real one: its plan
(nthu3d/postbank.py draws it).  The ground floor of a light grey building with white pilasters, two storeys above:
in the middle the glass doors up three dark steps under a thin dark canopy, the post's blue ring and red characters
on the glass; on the left (seen from the street) a window, the "POST" sign on its pole and the plaques by the door;
on the right the "Banking Services" window under its little awnings, a green and a red post box before it.

The front faces south.  Scaled down like the rest of the map; world coordinates (x east, z south).  Inside the BUILD
box of before: the door and everything solid stay as they were.  No other module of the game is imported here.
"""

X0, X1 = -6.5, -1.5
Z0, Z1 = -12.0, -8.0                          # the back (north) .. the front (south, the street)
SHOP, LEVEL, LEVELS = 3.2, 1.8, 2             # the ground floor up to; the storeys above
TOP = SHOP + LEVEL * LEVELS + 0.3             # (with the parapet)
DOOR = (1.6, 3.4)                             # the glass doors: from .. to, metres along the front from its west end
STEPS, STEP_H, STEP_D = 3, 0.15, 0.2          # up to the doors
PIERS = ((0.0, 0.25), (1.4, 1.6), (3.4, 3.6), (4.75, 5.0))    # the white pilasters (from .. to along the front)
NAME, NAME_EN = "中華郵政", "POST"
DOOR_CH = ("郵", "局")                         # on the two glass doors
BANKING = "Banking Services"

POS = ((X0 + X1) / 2, (Z0 + Z1) / 2)
WIDTH, DEPTH, HEIGHT = X1 - X0, Z1 - Z0, TOP
LIGHTS = [(X0 + (DOOR[0] + DOOR[1]) / 2, Z1 + 0.6)]          # under the canopy

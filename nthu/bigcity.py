"""Big City (place "bigcity", the shopping mall outside the Main Gate), after photos of the real one: its plan (nthu3d/
bigcity.py draws it).  A long glass front that curves round into its west end - shop windows at the street, a deep blue
band over them, silver louvres up to a thick white edge round the roof, the name in red letters along it - and at its
east end a white tower block, taller, a red banner down it and a blue band round its top.

Scaled down like the rest of the map; world coordinates (x east, z south).  Inside the BUILD box of before: the door
and everything solid stay as they were.  No other module of the game is imported here.
"""

import math

X0, X1 = 18.0, 30.0                           # the whole of it (x) ...
Z0, Z1 = 15.0, 23.0                           # ... (z): the back (north) .. the front (south, the street)
TX0 = 27.2                                    # the tower block: from here to X1, the whole depth
H, TOWER_H = 10.0, 12.6                       # the mall's roof / the tower's
ZC = 19.5                                     # where the front begins to curve round into the west end
CURVE_N = 3.0                                 # (its shape: a superellipse; 2 = an ellipse, more = squarer)
SHOP, BAND, CAP = 3.0, 4.1, 8.7               # the shop windows up to, the blue band up to, the white edge from
CANOPY = (22.2, 25.8, 1.3, 3.25)              # over the doors: from x, to x, out, height
LETTERS = "Big City"                          # (along the front, red)

POS = ((X0 + X1) / 2, (Z0 + Z1) / 2)
WIDTH, DEPTH, HEIGHT = X1 - X0, Z1 - Z0, TOWER_H
LIGHTS = [((CANOPY[0] + CANOPY[1]) / 2, Z1 + 0.6)]        # under the canopy


def front(n=24):
    """The curved front, from the west end (X0, ZC) to the tower (TX0, Z1): n + 1 points."""
    a, r, e = TX0 - X0, Z1 - ZC, 2.0 / CURVE_N
    return [(TX0 - a * math.cos(t) ** e, ZC + r * math.sin(t) ** e) for t in (math.pi / 2 * i / n for i in range(n + 1))]

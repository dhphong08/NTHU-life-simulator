"""Sukiya (place "sukiya", the beef bowl shop outside the Main Gate), after a photo of the real one: its plan
(nthu3d/sukiya.py draws it).  A shop front of red brick and glass: on the left (seen from the street) the counter
window for take-away under its sign, in the middle the glass doors under the red sign with the name, on a brick pier
beside them the lit menu, then a big window; a dark band over it all.

The front faces north.  Scaled down like the rest of the map; world coordinates (x east, z south).  Inside the BUILD
box of before: the door and everything solid stay as they were.  No other module of the game is imported here.
"""

X0, X1 = 25.5, 30.5
ZF, ZB = 7.0, 11.0                            # the front (north, the street) .. the back
SHOP, BAND, TOP = 2.8, 3.6, 4.0               # the glass up to, the dark band up to, the cornice up to
DOOR = (1.9, 3.1)                             # the doors: from .. to, metres along the front from its east end
NAME, NAME_EN, TAKEAWAY = "すき家", "SUKIYA", "點餐 取餐"

POS = ((X0 + X1) / 2, (ZF + ZB) / 2)
WIDTH, DEPTH, HEIGHT = X1 - X0, ZB - ZF, TOP
LIGHTS = [(X1 - (DOOR[0] + DOOR[1]) / 2, ZF - 0.3)]       # before the doors

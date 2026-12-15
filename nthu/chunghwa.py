"""Chunghwa Telecom (place "chunghwa", the phone shop outside the Main Gate), after a photo of the real one: its plan
(nthu3d/chunghwa.py draws it).  The ground floor of a grey stone building: a shop front of glass, set back, up a few
steps from the street between steel railings; a white band over it with stripes in the colours of the rainbow and the
name in blue; two storeys of windows above.

The front faces south.  Scaled down like the rest of the map; world coordinates (x east, z south).  Inside the BUILD
box of before: the door and everything solid stay as they were.  No other module of the game is imported here.
"""

X0, X1 = 43.0, 49.0
Z0, Z1 = -11.0, -7.0                          # the back (north) .. the front (south, the street)
RECESS, FLOOR, STEPS = 0.8, 0.45, 3           # the shop front stands back; its floor up STEPS steps
SHOP, BAND = 3.0, 0.95                        # the shop up to, the band of stripes over it
LEVEL, LEVELS = 1.55, 2                       # the storeys above
TOP = SHOP + BAND + LEVEL * LEVELS
NAME, NAME_EN = "中華電信", "Chunghwa Telecom"

POS = ((X0 + X1) / 2, (Z0 + Z1) / 2)
WIDTH, DEPTH, HEIGHT = X1 - X0, Z1 - Z0, TOP + 0.3
LIGHTS = [(POS[0], Z1 - 0.3)]                 # over the shop's doors

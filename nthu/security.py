"""The Security Office (place "security": the guard house by the Main Gate), after a photo of the real one: its plan,
and what of it is solid (nthu3d/security.py draws it).  A low white house under a flat white roof that reaches out
over it - further on the right, as a carport; along its front a window, the door (glass over grey), a blue notice
board and another window; before its left end the car park's machines on a yellow-edged island, yellow bollards; a
red no-entry sign on its pole.

The front faces south (the main road).  Scaled down like the rest of the campus; world coordinates (x east, z south).
No other module of the game is imported here (world.py takes everything from this one).
"""

X0, X1 = 9.3, 14.3                            # (between the west road's sidewalk and the Main Gate's bed)
Z0, Z1 = -10.6, -8.0                          # the back .. the front (south)
WALL = 2.6                                    # how high its walls are
SLAB = (-0.4, 1.0, 0.4, 0.4, 0.24)            # the roof: how far it reaches out west, east, back, front; how thick
WINDOWS = ((0.3, 1.2), (3.7, 4.7))            # along the front, from its west end
DOOR = (1.45, 2.3)
BOARD = (2.6, 3.4)                            # the blue notice board
ISLAND = (8.95, -7.9, 9.75, -5.7)             # the car park's machines on their island (x0, z0, x1, z1)
SIGN = (13.95, -7.0)                          # the no-entry sign's pole

POS = ((X0 + X1) / 2, (Z0 + Z1) / 2)
WIDTH, DEPTH, HEIGHT = X1 - X0, Z1 - Z0, WALL + SLAB[4]
DOOR_X = X0 + (DOOR[0] + DOOR[1]) / 2
SOLID_R = [ISLAND]
SOLID_C = [(SIGN[0], SIGN[1], 0.1)]
LIGHTS = [(DOOR_X, Z1 + 0.25)]                # a lamp under the roof, over the door (the machines and the sign stand
                                              # where the door's two lamps would go)

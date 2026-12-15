"""The Main Library (place "library", 旺宏館 - the E.SUN Bank is inside it too), after photos of the real one: its plan,
and what of it is solid (nthu3d/library.py draws it).  Three parts side by side along the north road: west, a big
white block over a dark ground floor that stands back under it behind round columns, a wooden ceiling over them -
ribbons of windows, a corner of deep fins, wooden boxes of rooms standing out from its west side, a wall of blue glass
at the back; in the middle the entrance hall, three storeys of glass; east, a round building faced in brown with a
band of glass at its foot.  Before the way in, a paved square; before the white block, the lawn with the flag pole.

Scaled down like the rest of the campus; world coordinates (x east, z south).  No other module of the game is imported
here (world.py takes everything from this one).
"""

X0, X1 = -17.0, -3.0                          # the white block (x) ...
Z0, Z1 = -43.0, -31.0                         # ... and all of it: the back (north) .. the front (south, the north road)
ATRIUM = (X1, 1.0)                            # the entrance hall (x), between the white block and the round one
ATRIUM_Z0 = -41.0                             # (its back)
LEVELS, LEVEL = 6, 1.6
TOP = LEVELS * LEVEL
UNDER = 2                                     # storeys of the dark ground floor that stand back under the white
UNDER_IN = 1.6                                # how far back
COLUMNS = [X0 + 1.6 + 3.6 * i for i in range(4)]   # the round columns under the front (x), at COL_Z
COL_Z, COL_R = Z1 - 0.5, 0.32
FINS = (X0, X0 + 5.2, 3)                      # the corner of deep fins: from x, to x, from storey (up to the top)
ATRIUM_UP = 3                                 # storeys of the entrance hall
DRUM = (6.5, -36.0, 5.5, 8.4)                 # the round building: x, z, radius, height
DRUM_FOOT = 2.3                               # the band of glass at its foot
FLAG = (-9.5, -27.6)                          # the flag pole on the lawn
DOOR = ((ATRIUM[0] + ATRIUM[1]) / 2, Z1 + 1.4)        # where you stand before the glass doors (world.door)
PLAZA = (ATRIUM[0] - 1.5, Z1, DRUM[0] - 0.5, -24.8)   # the paved square before it, down to the sidewalk

POS = ((X0 + ATRIUM[1]) / 2, (Z0 + Z1) / 2)   # (world.BUILD "library": the white block and the hall; the round
WIDTH, DEPTH = ATRIUM[1] - X0, Z1 - Z0        #  building is WINGS and SOLID_C)
HEIGHT = TOP + 0.5
WINGS = [(DRUM[0] - DRUM[2], DRUM[1] - DRUM[2], DRUM[0] + DRUM[2], DRUM[1] + DRUM[2])]
SOLID_C = [DRUM[:3], (FLAG[0], FLAG[1], 1.45)]      # (the flag pole: with the white posts round it)
NO_BRANCHES = [(X0 - 1.3, Z0 - 0.5, ATRIUM[1] + 0.3, Z1 + 0.3)] + WINGS
LIGHTS = [(DOOR[0], Z1 - 0.6)]                # inside the glass, over the doors

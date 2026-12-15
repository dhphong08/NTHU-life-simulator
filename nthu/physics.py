"""Physics (place "general": the Physics Building, 物理館), after photos of the real one: its plan, and what of it is
solid (nthu3d/physics.py draws it).  A long block of grey concrete, seven storeys: every bay of its grid holds a window
under a round arch, an air conditioner here and there.  At both ends a tower one storey taller, crowned by an open
cage of concrete posts and beams, a band of teal glass across its front.  The way in, in the middle of the front
(towards the main road): a heavy curved canopy of weathered concrete on four round columns, slim cypresses either
side.  A side door at the east end; a shed of corrugated metal at the back.

Scaled down like the rest of the campus; world coordinates (x east, z south).  No other module of the game is
imported here (world.py takes everything from this one).
"""

X0, X1 = -57.5, -46.5                         # (where the old one stood: between the Student Union and Gen II)
Z0, Z1 = -13.0, -7.0                          # the back (towards the north road) .. the front (south, the main road)
DOOR_X = -52.0                                # the middle of the front: the way in
LEVELS, LEVEL = 7, 1.4
TOP = LEVELS * LEVEL
BAYS, END_BAYS = 8, 4                         # bays along the front and back / across the ends
TOWER_BAYS = 2                                # the towers: the two bays at each end, front to back
TOWER_UP = LEVEL                              # a storey more
CAGE = 1.7                                    # the open cage on top of a tower: how high
TEAL = 3                                      # the storey with the band of teal glass (the towers' fronts)
CANOPY = (DOOR_X - 3.1, DOOR_X + 3.1, 1.75, 3.1)   # the curved canopy: from x, to x, how far out, how high (at the wall)
COL_Z, COL_R = Z1 + 1.35, 0.17                # its columns (z, radius) ...
COLUMNS = [DOOR_X - 2.55, DOOR_X - 1.25, DOOR_X + 1.25, DOOR_X + 2.55]      # ... and where they stand (x)
CYPRESS = [(X0 + 0.6, Z1 + 0.75), (DOOR_X - 3.75, Z1 + 0.75), (DOOR_X + 3.75, Z1 + 0.75), (X1 - 0.6, Z1 + 0.75)]
CYP_R, CYP_H = 0.42, 3.4
SIDE_DOOR_Z = Z0 + 2.2                        # the side door in the east end (z of its middle)
SHED = (X0 + 0.3, Z0 - 1.2, X0 + 2.5, Z0)     # the metal shed at the back (x0, z0, x1, z1), 2.3 high
SHED_H = 2.3

POS = ((X0 + X1) / 2, (Z0 + Z1) / 2)
WIDTH, DEPTH = X1 - X0, Z1 - Z0
HEIGHT = TOP + TOWER_UP + CAGE
SOLID_R = [SHED]
SOLID_C = [(x, COL_Z, COL_R) for x in COLUMNS] + [(x, z, 0.3) for x, z in CYPRESS]
NO_BRANCHES = [(X0 - 0.4, SHED[1] - 0.2, X1 + 0.4, Z1 + CANOPY[2] + 0.3)]
LIGHTS = [(DOOR_X, Z1 + 0.8)]                 # under the canopy
LAMPS = [(-56.2, -4.5), (-47.2, -4.5)]        # the main road's street lamps before it, where they stood before the
#                                               cypresses (world.build_lamps keeps 2.4 m from anything solid)

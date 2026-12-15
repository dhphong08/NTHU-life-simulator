"""Cheng Kung Lake (place "lake"), after photos of the real one: its plan (nthu3d/lake.py draws it).  Greenish water
with a stone edge; an island in it - lawn, trees, a paved middle with a hexagonal pavilion - that a wooden bridge
joins to the north shore, where the lake's footpath comes from the main road; along the west shore a boardwalk of
planks with railings of light gold metal; round stone tables with stone stools on circles of pebbles on the lawn; a
little landing stage on white floats by the east shore, rocks along it, black bollard lamps at the water.

World coordinates (x east, z south).  The lake itself (world.LAKE_C, LAKE_R) stays as it was; you may walk on the
island and the bridge (world.blocked_pt asks on_land), routes may too (paths: PAVED is paved ground).  No other module
of the game is imported here.
"""

import math

C, R = (-3.0, 20.0), (11.0, 8.5)              # (world.LAKE_C, LAKE_R: the water)
WATER, EDGE = "#4b8a7a", "#aba597"
EDGE_W = 0.3                                  # the stone edge round the water

ISLE_C, ISLE_R = (-3.0, 17.0), (3.6, 2.9)     # the island
PAVED_R = (2.35, 2.05)                        # its paved middle (round the pavilion)
GAZEBO = (-3.0, 17.6, 1.3, 2.45)              # the pavilion: its middle, where its six posts stand, how high they are
TABLE = 0.45                                  # the stone table in it (solid: you look in, you walk round it)
ISLE_TREES = [(-5.95, 17.2, 1.0), (-0.05, 17.8, 0.95), (-1.6, 19.15, 0.85)]     # (x, z, size of the crown)
BRIDGE = (-3.9, 10.9, -2.1, 15.0)             # where you walk on the bridge (x0, z0, x1, z1: from the shore to the island)
BRIDGE_DECK = (11.25, 14.75)                  # its deck over the water, from .. to (z)
LANDING = (-4.2, 8.7, -1.8, 11.4)             # the lake's footpath (world.FOOT), on from where it ended to the water

BOARDWALK = (0.68 * math.pi, 1.32 * math.pi, 1.1)    # along the west shore: from, to (angle, 0 = east, pi/2 = south),
#                                                      how far it reaches out of the water's edge
TABLES = [(-15.0, 27.5), (1.5, 32.5)]         # stone tables on pebbles
DOCK = (-0.3 * math.pi, 1.6, 2.6, 1.2)        # the landing stage: off which point of the edge (angle), how far in,
#                                               its length, width
ROCKS = [(-0.2 + 0.038 * i) * math.pi for i in range(11)]
BOLLARDS = [a * math.pi for a in (0.31, 0.44, 0.56, 1.36, 1.42, 1.58, 1.64, 1.82, 1.94)]

FOOT = [LANDING]
PAVED = [BRIDGE, (ISLE_C[0] - ISLE_R[0], ISLE_C[1] - ISLE_R[1], ISLE_C[0] + ISLE_R[0], ISLE_C[1] + ISLE_R[1])]
SOLID_C = [(GAZEBO[0], GAZEBO[1], TABLE)] + [(x, z, 0.6) for x, z in TABLES]


def edge_pt(a, out=0.0):
    """The point of the water's edge at angle a, `out` metres out of it (roughly: along the radius)."""
    return C[0] + (R[0] + out) * math.cos(a), C[1] + (R[1] + out) * math.sin(a)


def on_land(x, z, e):
    """Is (x, z) on the island or on its bridge, at least e from the water?  (world.blocked_pt: inside the lake)"""
    ax, az = ISLE_R[0] - e, ISLE_R[1] - e
    if ax > 0.0 and az > 0.0 and ((x - ISLE_C[0]) / ax) ** 2 + ((z - ISLE_C[1]) / az) ** 2 < 1.0:
        return True
    x0, z0, x1, z1 = BRIDGE
    return x0 + e <= x <= x1 - e and z0 <= z <= z1

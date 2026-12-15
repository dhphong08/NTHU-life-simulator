"""The National Immigration Agency's Hsinchu City Service Center (place "nia"), after photos of the real one: its plan
(nthu3d/nia.py draws it).  The foot of a building of grey-brown granite: on the left, the name 新竹市服務站 cut in the
stone in gold over a big curtained window between two cream columns, a steel shutter under it; on the right, the way
in - glass doors, an arched window over them - under a curved canopy in cream that rests on two piers; cream wall
over the canopy, up to a curved gable with a round window.

The front faces south (the road).  Scaled down like the rest of the map; world coordinates (x east, z south).  The BUILD
box stays where it was; the door moves under the canopy; new and solid: the two piers, which stand out of the front.
No other module of the game is imported here.
"""

POS = (46.0, -42.0)
X0, X1 = 42.0, 50.0
ZB, ZF = -45.0, -39.0                         # the back (north), the front (south, the road)
SPLIT = 4.6                                   # metres from the west end: the name and the window | the way in
DOOR_S = 6.25                                 # (the middle of the way in)
RECESS = 0.6                                  # its doors stand back
PIER = ((4.6, 5.05), (7.45, 7.9))             # the canopy's piers, along the front
PIER_OUT, PIER_H = 0.9, 3.9                   # they stand out of the front, up to the canopy
CANOPY = (4.75, 7.75, 3.9, 0.75, 1.05)        # from, to (along the front), its foot, rise, how far out
BASE, LEVEL = 2.7, 1.6                        # the ground floor, the storeys over it
NAME_Y = (4.75, 5.65)                         # the band with the name
TOP = 8.2
GABLE = 0.75                                  # (the curved gable over the way in: how high over TOP)
NAME, NAME_SMALL, NAME_EN = "新竹市服務站", ("內政部移民署", "中區事務大隊"), "Hsinchu City Service Center, National Immigration Agency"

WIDTH, DEPTH, HEIGHT = X1 - X0, ZF - ZB, TOP + 0.3
DOOR_X = X0 + DOOR_S - POS[0]                 # (BUILD's door_x)
SOLID_R = [(X0 + a, ZF, X0 + b, ZF + PIER_OUT) for a, b in PIER]
LIGHTS = [(X0 + DOOR_S, ZF + 0.5)]            # under the canopy
LAMPS = [(44.25, -36.5)]                      # the street lamp in front of it (world.build_lamps would leave it out:
#                                               nearer than 2.4 m to a pier's corner along x and z - 2.8 m away)

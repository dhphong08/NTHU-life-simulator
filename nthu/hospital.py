"""The hospital (place "hospital", MacKay Memorial), after photos of the real one: its plan (nthu3d/hospital.py draws it).
Two storeys of red brick - arched windows at the street - and a pale tower over them with its name in red along the
top and a white cross on the roof; at the way in, a little red brick hall with a gable and a steeple under a tall
white arch; further east the emergency entrance.

The front faces north, onto the sidewalk of the south road.  Scaled down like the rest of the map; world coordinates
(x east, z south).  Inside the BUILD box of before: the door and everything solid stay as they were.  No other
module of the game is imported here.
"""

X0, X1 = 37.0, 51.0                           # the whole of it (x)
ZF, ZB = 37.0, 42.0                           # the front of the box (the arch's feet stand on it) .. the back
ZP, ZW = 37.5, 38.5                           # the front of the little hall / of the rest
BASE, LEVEL, LEVELS = 3.6, 1.6, 5             # the brick, the storeys of the tower over it
TOP = BASE + LEVEL * LEVELS
PARAPET = 1.0                                 # (the name is written on it, at the front)
HALL = (42.0, 46.0, 4.2, 5.9, 8.0)            # the little hall: from x, to x, its eaves, its ridge, its steeple's top
ARCH = (39.6, 48.4, 8.6, 0.42)                # the white arch: its feet (x), its top, how thick
ARCH_Z = ZF + 0.25
EMERGENCY = (48.8, 50.7)                      # the way in for the ambulances (x), east of the arch
NAME = "馬偕紀念醫院"

POS = ((X0 + X1) / 2, (ZF + ZB) / 2)
WIDTH, DEPTH, HEIGHT = X1 - X0, ZB - ZF, TOP + PARAPET
LIGHTS = [((HALL[0] + HALL[1]) / 2, ZF + 0.2)]          # over the hall's doors

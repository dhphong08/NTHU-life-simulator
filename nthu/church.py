"""The Church (place "church", outside the Main Gate), after photos of the real one: its plan (nthu3d/church.py draws
it).  A narrow, tall front of grey stone: a gable with a white edge and a red cross on it, three pointed windows of
stained glass in it, a band, three more under it; before it, a porch - a pediment with a round window over a beam on
four square columns, a dark hall behind them, a grey iron fence between them with the gate and its white cross in the
middle.  The hall behind: grey walls with tall pointed windows, a gable roof.

The front faces south.  Scaled down like the rest of the map; world coordinates (x east, z south).  Inside the BUILD
box of before: the door and everything solid stay as they were (the bell tower beside it is gone - the real church has
none).  No other module of the game is imported here.
"""

X0, X1 = 45.5, 50.5
Z0, Z1 = 15.0, 23.0                           # the back (north) .. the front of the porch (south, the street)
PORCH = 1.5                                   # how deep the porch is: the front wall stands back so far
ZF = Z1 - PORCH
COL_TOP, BEAM_TOP, PED_TOP = 3.7, 4.2, 5.6    # the porch: its columns up to, the beam over them, its pediment's peak
COLS = (0.3, 1.65, 3.35, 4.7)                 # the columns' middles, along the front from its west end
BAND = (7.6, 7.85)                            # the band across the front
EAVE, PEAK = 9.3, 10.6                        # the gable of the front: from its corners up to
CROSS = 1.0                                   # (the cross on top of it)
HALL_EAVE, HALL_RIDGE = 7.6, 9.6              # the hall behind it, its gable roof (ridge north - south)

POS = ((X0 + X1) / 2, (Z0 + Z1) / 2)
WIDTH, DEPTH, HEIGHT = X1 - X0, Z1 - Z0, PEAK + CROSS
LIGHTS = [(POS[0], Z1 - 0.7)]                 # in the porch, over the gate

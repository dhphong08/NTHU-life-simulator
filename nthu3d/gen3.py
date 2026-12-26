"""Gen III in 3D, after photos of the real one, 綜合三館 (its plan: nthu/gen3.py).

Gen II's deep white grid (gen2.grid) on every side.  The front, towards the road: in the middle a wall of dark glass
three storeys high, set back in a deep white frame with a coffered underside, its top row lit warm, the glass doors
at its foot; before it a landing with white railings, up a broad flight of grey steps with handrails; below, a car
park with three cars, down to the sidewalk.  The back: a paved court between the wings - at its back the entrance
hall, dark glass under the floors above; planters with shrubs; a tall box of green glass - and the wings' ends blank
towers with an open frame on top (gen2.tower, gen2.frame).
"""

from nthu import gen2 as G2
from nthu import gen3 as G3

from .gen2 import frame, grid, SHADE, tower, WHITE
from .util import f4, hexrgb, mix
from .walls import railing, roof, tile, Wall, wbar, wbox

X0, X1, Z0, Z1, BACK = G3.X0, G3.X1, G3.Z0, G3.Z1, G3.BACK
CX0, CX1, MX = G3.CX0, G3.CX1, G3.MID_X
LV, TOP, T = G3.LEVEL, G3.TOP, G3.TOWER
HALL = 2 * LV                                                       # the court's entrance hall: two storeys
PLAT = G3.PLAT
GLASS_TOP = PLAT + G3.ENT_UP * LV                                   # the front's glass: from the landing up to here
BEAM = (G3.ENT_UP + 1) * LV                                         # the frame's top (the grid goes on over it)
RECESS = 0.7                                                        # the glass: this far behind the front
DARK = (0.17, 0.18, 0.2, 1.0)
MULLION = f4(hexrgb("#2b2b2d"))
STONE, STONE_TOP = f4(hexrgb("#9d9a93")), f4(hexrgb("#bdbab2"))
RAIL = hexrgb("#e4e6e6")


def build_gen3(app):
    ch = app._chunks
    W = G3.WING_W
    e0, e1 = G3.ENT[0] - X0, G3.ENT[1] - X0                         # the front glass along the front (s from its west end)
    J = G3.JAMB
    # ---- the grid on every side but the towers' faces
    front = Wall(ch, (X0, Z1), (0.0, 1.0), 71)
    grid(front, 0.0, e0 - J, 0, 4)
    grid(front, e1 + J, X1 - X0, 0, 4)
    grid(front, e0 - J, e1 + J, G3.ENT_UP + 1, 5)                   # (over the frame)
    _entrance(ch, front, e0, e1)
    grid(Wall(ch, (X0, Z0), (-1.0, 0.0), 72), T, Z1 - Z0, 0, 6)                   # the west side (from its north end)
    grid(Wall(ch, (X1, Z1), (1.0, 0.0), 73), 0.0, Z1 - Z0 - T, 0, 6)              # the east side (from its south end)
    grid(Wall(ch, (CX0, BACK), (1.0, 0.0), 74), 0.0, BACK - Z0 - T, 0, 2)          # the court's west side
    grid(Wall(ch, (CX1, Z0), (-1.0, 0.0), 75), T, BACK - Z0, 0, 2)                 # the court's east side
    back = Wall(ch, (CX1, BACK), (0.0, -1.0), 76)                                   # the court's back: over the hall
    grid(back, 0.0, CX1 - CX0, 2, 5)
    _hall(ch, back)
    # ---- the towers at the wings' ends (as on Gen II): their faces, their blank sides, the frames on top
    tower(app, Wall(ch, (CX0, Z0), (0.0, -1.0), 77), False, W)
    tower(app, Wall(ch, (X1, Z0), (0.0, -1.0), 78), False, W)
    for o, n, s0, s1 in (((X0, Z0), (-1.0, 0.0), 0.0, T), ((X1, Z1), (1.0, 0.0), Z1 - Z0 - T, Z1 - Z0),
                         ((CX0, BACK), (1.0, 0.0), BACK - Z0 - T, BACK - Z0), ((CX1, Z0), (-1.0, 0.0), 0.0, T)):
        Wall(ch, o, n).quad(s0, s1, 0.0, TOP, 0.0, WHITE, "tile")
    for x0, x1 in ((X0, CX0), (CX1, X1)):
        wbox(ch, x0, x1, TOP, TOP + G2.TOWER_UP, Z0, Z0 + T, WHITE, "tile")
        frame(ch, (x0 + x1) / 2, Z0)
    # ---- the roof and its low wall
    c = f4(hexrgb("#b7b6b0"))
    for x0, z0, x1, z1 in G3.WINGS + [(X0, BACK, X1, Z1)]:
        roof(ch, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], TOP, c)
    for x0, z0, x1, z1 in ((X0, Z1 - 0.15, X1, Z1), (X0, Z0 + T, X0 + 0.15, Z1), (X1 - 0.15, Z0 + T, X1, Z1),
                           (CX0, BACK, CX1, BACK + 0.15), (CX0 - 0.15, Z0 + T, CX0, BACK), (CX1, Z0 + T, CX1 + 0.15, BACK)):
        wbox(ch, x0, x1, TOP, TOP + 0.45, z0, z1, WHITE, "tile")
    _court(ch)
    _car_park(ch)
    # ---- what the camera keeps out of
    for x0, z0, x1, z1 in G3.WINGS:
        app.guard.box([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0.0, TOP + G2.TOWER_UP)
    hz, rz, (gx0, gx1) = BACK + G3.HALL_IN, Z1 - RECESS, G3.ENT                     # (the middle block, but for the
    for r, y0, y1 in (((X0, hz, X1, rz), 0.0, TOP), ((X0, BACK, CX0, hz), 0.0, TOP),   #  hall's and the glass's recesses)
                      ((CX1, BACK, X1, hz), 0.0, TOP), ((CX0, BACK, CX1, hz), HALL, TOP), ((X0, rz, gx0, Z1), 0.0, TOP),
                      ((gx1, rz, X1, Z1), 0.0, TOP), ((gx0, rz, gx1, Z1), GLASS_TOP, TOP)):
        _guard(app, r, y0, y1)
    for r in G3.SOLID_R[len(G3.WINGS) + len(G3.PLANTERS):]:                         # the landing, steps, skylight, cars
        _guard(app, r, 0.0, 1.4)


def _guard(app, r, y0, y1):
    x0, z0, x1, z1 = r
    app.guard.box([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1)


def _entrance(ch, w, e0, e1):
    """The front's way in (w: the front, s from its west end): the dark glass set back in its deep white frame, the
    landing before it with its railings, the steps down to the car park."""
    J, L = G3.JAMB, e1 - e0
    for s0, s1, sd, s, right in ((e0 - J, e0, "ftl", e0, True), (e1, e1 + J, "ftr", e1, False)):   # the frame's sides
        w.box(s0, s1, 0.0, BEAM, 0.0, J, WHITE, "tile", sides=sd)
        w.side(s, 0.0, GLASS_TOP, -RECESS, J, WHITE, right)
    w.box(e0, e1, GLASS_TOP, BEAM, 0.0, J, WHITE, "tile", sides="f")              # its top, and the underside: coffers
    w.flat(e0 - J, e1 + J, 0.0, J, BEAM, WHITE, layer="tile")
    w.flat(e0, e1, -RECESS, J, GLASS_TOP, SHADE, up=False, layer="tile")
    for i in range(4):
        a = e0 + 0.2 + (L - 0.4) * i / 4
        w.flat(a + 0.12, a + (L - 0.4) / 4 - 0.12, -RECESS + 0.15, J - 0.15, GLASS_TOP - 0.004, f4(hexrgb("#c6c6bf")), up=False)
    w.flat(e0, e1, -RECESS, 0.0, PLAT, STONE_TOP)                                  # (the floor before the glass)
    g = Wall(ch, (X0, Z1 - RECESS), (0.0, 1.0), 79)                                # the glass
    g.quad(e0, e1, PLAT, GLASS_TOP, 0.0, DARK, "win_on")
    g.quad(e0, e1, GLASS_TOP - 0.8, GLASS_TOP - 0.06, 0.004, (0.98, 0.82, 0.5, 1.0), "win_on")    # (lit warm at the top)
    n = 9
    for i in range(n + 1):
        s = e0 + L * i / n
        g.quad(max(e0, s - 0.035), min(e1, s + 0.035), PLAT, GLASS_TOP, 0.01, MULLION)
    for y in [PLAT + 2.1] + [PLAT + LV * k for k in range(1, G3.ENT_UP)] + [GLASS_TOP - 0.8]:
        g.quad(e0, e1, y - 0.035, y + 0.035, 0.012, MULLION)
    m = (e0 + e1) / 2                                                               # the glass doors, lit inside
    g.quad(m - 1.2, m + 1.2, PLAT, PLAT + 2.06, 0.008, (0.58, 0.56, 0.5, 1.0), "win_on")
    for s in (m - 1.2, m - 0.6, m, m + 0.6, m + 1.2):
        g.quad(s - 0.03, s + 0.03, PLAT, PLAT + 2.06, 0.016, MULLION)
    # ---- the landing, the steps, the railings and handrails
    lz0, lz1 = Z1, Z1 + G3.PLAT_D
    x0, x1 = G3.LANDING
    st = Wall(ch, (x0, lz0), (0.0, 1.0))
    st.box(0.0, x1 - x0, 0.0, PLAT, 0.0, G3.PLAT_D, STONE, sides="ftlr", tcol=STONE_TOP)
    ex0, ex1 = G3.ENT
    h = PLAT / (G3.STEPS + 1)
    st = Wall(ch, (ex0, lz1), (0.0, 1.0))
    for j in range(G3.STEPS):
        st.box(0.0, ex1 - ex0, j * h, (j + 1) * h, 0.0, (G3.STEPS - j) * G3.STEP_D, STONE, sides="ftlr", tcol=STONE_TOP)
    y = PLAT
    railing(ch, [(ex0 - 0.05, lz1 - 0.05), (x0 + 0.05, lz1 - 0.05), (x0 + 0.05, lz0 + 0.05)], y, 0.95, f4(RAIL), step=0.5)
    railing(ch, [(ex1 + 0.05, lz1 - 0.05), (x1 - 0.05, lz1 - 0.05), (x1 - 0.05, lz0 + 0.05)], y, 0.95, f4(RAIL), step=0.5)
    foot = G3.STAIR_Z - 0.15
    for x in (ex0 + 0.12, MX - 1.25, MX + 1.25, ex1 - 0.12):                      # the handrails down the steps
        wbar(ch, (x, PLAT + 0.9, lz1), (x, h + 0.9, foot), 0.04, RAIL)
        for z, yb in ((lz1 + 0.1, PLAT), (foot, h)):
            wbar(ch, (x, yb, z), (x, yb + 0.92, z), 0.045, RAIL)


def _hall(ch, w):
    """The court's entrance hall under the floors above (w: the court's back, s from its east end): dark glass set
    back, its frames, the doors in the middle, a step up to them."""
    L, d = CX1 - CX0, G3.HALL_IN
    w.quad(0.0, L, HALL, HALL + 0.12, 0.31, SHADE, "tile")                        # (the floor's edge over it)
    g = Wall(ch, (CX1, BACK + d), (0.0, -1.0), 80)
    g.quad(0.0, L, 0.0, HALL, 0.0, DARK, "win_on")
    n = 10
    for i in range(n + 1):
        s = L * i / n
        g.quad(max(0.0, s - 0.03), min(L, s + 0.03), 0.0, HALL, 0.01, MULLION)
    for y in (2.1, HALL - 0.05):
        g.quad(0.0, L, y - 0.03, y + 0.03, 0.012, MULLION)
    m = L / 2
    g.quad(m - 0.8, m + 0.8, 0.15, 2.1, 0.015, (0.6, 0.57, 0.5, 1.0), "win_on")
    for s in (m - 0.8, m, m + 0.8):
        g.quad(s - 0.03, s + 0.03, 0.15, 2.1, 0.02, MULLION)
    for s0, s1, y0, y1 in ((1.2, 1.9, 1.0, 1.7), (5.6, 6.3, 1.3, 1.9), (2.8, 3.2, 2.4, 2.9)):
        g.quad(s0, s1, y0, y1, 0.005, (0.72, 0.64, 0.5, 1.0), "win_on")              # (lights and boards inside)
    for s, right in ((0.0, True), (L, False)):
        w.side(s, 0.0, HALL, 0.0, -d, SHADE, right)
    w.flat(0.0, L, 0.0, -d, HALL - 0.001, WHITE, up=False, layer="tile")
    w.box(0.0, L, 0.0, 0.15, -d, -0.05, STONE, sides="ft", tcol=STONE_TOP)       # the step


def _court(ch):
    """The court's paving, its planters with shrubs and the green glass box (the basement's skylight)."""
    x0, z0, x1, z1 = G3.COURT
    ch.at((x0 + x1) / 2, (z0 + z1) / 2, "paving").face([(x0, 0.045, z0 - 0.6), (x1, 0.045, z0 - 0.6), (x1, 0.045, z1),
                                                        (x0, 0.045, z1)], tile(hexrgb("#aaaba6"), "paving"), (0.0, 1.0, 0.0))
    for px0, pz0, px1, pz1 in G3.PLANTERS:
        wbox(ch, px0, px1, 0.0, 0.45, pz0, pz1, hexrgb("#9c9d98"))
        wbox(ch, px0 + 0.06, px1 - 0.06, 0.45, 0.48, pz0 + 0.06, pz1 - 0.06, hexrgb("#5a4632"))
        n = max(1, int((px1 - px0) / 0.65))
        for i in range(n):
            x = px0 + (px1 - px0) * (i + 0.5) / n
            ch.at(x, (pz0 + pz1) / 2, "solid").blob(x, 0.75, (pz0 + pz1) / 2, 0.36,
                                                    f4(mix(hexrgb("#4f7a3a"), (40, 70, 30), 0.15 * (i % 3))), ry=0.3)
    sx, sz, sw, sd, sh = G3.SKYLIGHT
    a, b, c, e = sx - sw / 2, sx + sw / 2, sz - sd / 2, sz + sd / 2
    green = (0.27, 0.55, 0.46, 1.0)
    steel = hexrgb("#7d8486")
    wbox(ch, a + 0.02, b - 0.02, 0.0, sh - 0.01, c + 0.02, e - 0.02, green)
    for x in (a, sx, b):
        for z in (c, e):
            wbox(ch, x - 0.035, x + 0.035, 0.0, sh, z - 0.035, z + 0.035, steel)
    for z in (c + 0.3, e - 0.3):
        wbox(ch, a - 0.035, a + 0.035, 0.0, sh, z - 0.035, z + 0.035, steel)
        wbox(ch, b - 0.035, b + 0.035, 0.0, sh, z - 0.035, z + 0.035, steel)
    for y in (0.05, sh * 0.55, sh - 0.04):
        wbox(ch, a - 0.035, b + 0.035, y - 0.035, y + 0.035, c - 0.035, c + 0.035, steel)
        wbox(ch, a - 0.035, b + 0.035, y - 0.035, y + 0.035, e - 0.035, e + 0.035, steel)
        wbox(ch, a - 0.035, a + 0.035, y - 0.035, y + 0.035, c, e, steel)
        wbox(ch, b - 0.035, b + 0.035, y - 0.035, y + 0.035, c, e, steel)


def _car_park(ch):
    """The asphalt from the steps to the sidewalk, its white lines, the parked cars."""
    x0, z0, x1, z1 = G3.LOT
    g = ch.at((x0 + x1) / 2, (z0 + z1) / 2, "ground")
    g.rect(G3.LOT, 0.047, f4(hexrgb("#5a5c61")))
    white = f4((236, 236, 232))
    for a0, a1 in ((G3.AISLE[0] - G3.CAR_L - 0.2, G3.AISLE[0]), (G3.AISLE[1], G3.AISLE[1] + G3.CAR_L + 0.2)):
        for i in range(len(G3.SPACES_Z) + 1):
            z = z0 + G3.SPACE * i + 0.06
            g.strip((a0, z), (a1, z), 0.1, 0.052, white)
        back = a0 if a0 < G3.AISLE[0] else a1                                      # (the line at the spaces' back)
        g.strip((back, z0), (back, z0 + G3.SPACE * len(G3.SPACES_Z) + 0.06), 0.1, 0.052, white)
    for cx0, cx1, z, col in G3.CARS:
        _car(ch, cx0, cx1, z, hexrgb(col), nose=cx1 if cx1 <= G3.AISLE[0] + 0.01 else cx0)


def _car(ch, x0, x1, z, col, nose):
    """A parked car along x, from x0 to x1, its middle at z, its nose at x = nose."""
    hw = G3.CAR_W / 2 - 0.03
    f = 1.0 if nose > (x0 + x1) / 2 else -1.0                                      # (towards the nose)
    tail = x0 if f > 0 else x1
    wbox(ch, x0, x1, 0.3, 0.82, z - hw, z + hw, col)                                # the body
    dark = hexrgb("#2a2c30")
    wbox(ch, x0 - 0.03, x1 + 0.03, 0.25, 0.42, z - hw - 0.02, z + hw + 0.02, dark)  # (bumpers, the sills)
    c0, c1 = sorted((nose - f * 1.25, tail + f * 0.75))
    wbox(ch, c0, c1, 0.82, 1.34, z - hw + 0.1, z + hw - 0.1, (0.2, 0.24, 0.29, 1.0))   # the cabin's glass
    wbox(ch, c0 + 0.12, c1 - 0.12, 1.34, 1.4, z - hw + 0.14, z + hw - 0.14, col)       # its roof
    for x in (c0 + 0.045, (c0 + c1) / 2, c1 - 0.045):                                   # (the pillars)
        for sz in (-1, 1):
            wbox(ch, x - 0.05, x + 0.05, 0.82, 1.345, z + sz * (hw - 0.1) - 0.012, z + sz * (hw - 0.1) + 0.012, col)
    for x in (nose - f * 0.85, tail + f * 0.8):                                         # the wheels
        for sz in (-1, 1):
            ch.at(x, z, "solid").wheel((x, 0.3, z + sz * (hw - 0.1)), (1.0, 0.0), 0.3, 0.17, f4(hexrgb("#1c1c1e")))
    for sz in (-1, 1):                                                                  # head- and tail-lights
        wbox(ch, nose - 0.02 if f > 0 else nose - 0.01, nose + 0.01 if f > 0 else nose + 0.02, 0.6, 0.72,
             z + sz * (hw - 0.35) - 0.17, z + sz * (hw - 0.35) + 0.17, hexrgb("#f2f0e6"))
        wbox(ch, tail - 0.02, tail + 0.02, 0.58, 0.72, z + sz * (hw - 0.3) - 0.15, z + sz * (hw - 0.3) + 0.15,
             hexrgb("#b8262a"))

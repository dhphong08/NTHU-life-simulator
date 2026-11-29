"""The buses: a few ready-made bus models that drive around, and the inside of the bus you ride (step 3).

A bus body is rigid, so unlike the people (batch.py) it is a model built once - a red double-decker sightseeing
bus with a flat roof, in bus-local coordinates (x to the side, z forward; -x is the right-hand side, with the
door) - and every bus on the road just moves an Entity:
    position   = U(x, 0, z)
    rotation_y = -degrees(heading)       (game heading h turns local +z towards (sin h, cos h); see coords.py)
The cabin (port of draw_cabin) is a model in the same coordinates, shown only while you ride, with its lights on.
"""

import math

from ursina import Color, Entity

from panda3d.core import TransparencyAttrib

from nthu.ride import (BUS_DOOR_Z, BUS_SEATS_L, BUS_SEATS_R, CAB_DZ, CAB_X, CAB_Z, CEIL_Y, DOOR_GAP, FLOOR_Y, HEAD_Y,
                       SEAT_W, SEAT_X_L, SEAT_X_R, SILL_Y, STAIRS, UPPER_FLOOR)
from nthu.world import EDGE_W, KEYHASH, zone_beyond

from .coords import U
from .meshes import MeshBuilder, SHADOW_MASK
from .shaders import world_shader
from .util import f4, hexrgb, mix

CABIN_GLOW = 0.45                               # the inside of the bus is lit (the pygame version used indoor light)
UPPER_GLOW = 0.5                                # the upper deck seen through its glass at night: its lights are on

# The double-decker, in bus-local metres: 10.4 m long (its footprint: BUS_HL, BUS_HIT of nthu/traffic.py).  The
# cabin you ride in (nthu/ride.py) is the front part of its lower deck: CAB_DZ ahead of the middle.
HW, HD = 1.275, CAB_Z + 0.1 + CAB_DZ            # half width / half length
Y_BOT, Y_DECK, Y_ROOF = 0.38, UPPER_FLOOR, 4.45   # body bottom, upper floor (above the door's sign), flat roof: you
#                                                  can sit upstairs; under the Main Gate's 4.7 m
AXLES, WHEEL_Y = (BUS_DOOR_Z - 1.1, -2.1, -3.1), 0.46    # one axle just behind the door, two at the back
RED, TRIM = (238, 48, 52), (26, 26, 30)
Y_W0, Y_W1, WALL_T = 2.98, 4.32, 0.06            # the upper deck's band of glass (all round) and its wall thickness
CARPET, CHAIR, CHAIR_RED, TABLE = (54, 56, 64), (34, 34, 38), (200, 44, 48), (70, 104, 134)
TINT, TINT_A, WARM = (64, 84, 100), 0.30, (255, 150, 90)        # the glass: smoky, 30 % opaque; the warm light strips
TYRE, HUB, HUB_MID = (30, 30, 34), (205, 208, 214), (110, 112, 120)
CREAM, TEMPLE, TILE, GOLD = (250, 236, 200), (176, 36, 30), (236, 146, 40), (242, 196, 64)
TEAL, TEAL_L, YELLOW, BLUE, CLOUD = (40, 158, 150), (130, 212, 200), (250, 204, 72), (52, 104, 192), (176, 218, 246)
GLASS = (255, 255, 255)                         # (window panes are white: their Entity's colour tints them)


def _col(rgb255):
    return Color(rgb255[0] / 255.0, rgb255[1] / 255.0, rgb255[2] / 255.0, 1.0)


def place(ent, x, z, head):
    ent.position = U(x, 0.0, z)
    ent.rotation_y = -math.degrees(head)


# ---- flat shapes painted on the body, pushed `off` metres out of it (more = drawn over the shapes below) ----
def _side(b, s, pts, col, off=0.016):
    """On the side s (+1: left, -1: right, the door side); pts are (z, y)."""
    x = s * (HW + off)
    b.face([(x, y, z) for z, y in pts], f4(col), (float(s), 0.0, 0.0))


def _side_rect(b, s, z0, z1, y0, y1, col, off=0.016):
    _side(b, s, ((z0, y0), (z1, y0), (z1, y1), (z0, y1)), col, off)


def _side_trap(b, s, z0, z1, y0, y1, inset, col, off=0.016):
    """A roof: wide at the bottom, `inset` narrower at each end of its top."""
    _side(b, s, ((z0, y0), (z1, y0), (z1 - inset, y1), (z0 + inset, y1)), col, off)


def _side_disc(b, s, z, y, r, col, off=0.016, n=10, half=False):
    k = n if not half else n - 1
    span = math.pi if half else 2.0 * math.pi
    _side(b, s, [(z + r * math.cos(i * span / k), y + r * math.sin(i * span / k)) for i in range(n)], col, off)


def _cloud(b, s, z, y):
    for dz, dy, r in ((-0.09, 0.0, 0.065), (0.0, 0.03, 0.085), (0.09, 0.0, 0.065)):
        _side_disc(b, s, z + dz, y + dy, r, CLOUD, 0.02)


def _end(b, z, e, x0, x1, y0, y1, col):
    """On the front (e = +1) or the back (e = -1) of something whose face is at z (already pushed out)."""
    b.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], f4(col), (0.0, 0.0, float(e)))


def build_upper_deck(b, glow):
    """What you see of the upper deck through its glass: black chairs with red cushions in facing pairs by the windows,
    a little glass-topped table with a rose between each pair, the stairwell with its railing, warm light strips."""
    F2 = Y_DECK

    def box(x, z, w, d, h, col, y0):
        b.box(x, z, w, d, h, f4(col), y0=F2 + y0)

    def chair(x, z, face):                                          # face +1: it looks forward (+z)
        box(x, z, 0.56, 0.44, 0.22, CHAIR, 0.0)
        box(x, z + face * 0.02, 0.62, 0.48, 0.12, CHAIR_RED, 0.22)
        box(x, z - face * 0.27, 0.68, 0.1, 0.78, CHAIR, 0.22)
        box(x, z - face * 0.21, 0.52, 0.03, 0.6, CHAIR_RED, 0.32)
        for ax in (-0.33, 0.33):
            box(x + ax, z, 0.06, 0.44, 0.06, CHAIR, 0.48)

    def pair(s, z0):                                                # chair, table, chair: 1.9 m by the window
        chair(s * 0.80, z0 + 0.32, 1)
        x, z = s * 0.85, z0 + 0.95
        box(x, z, 0.06, 0.06, 0.68, CHAIR, 0.0)
        box(x, z, 0.62, 0.6, 0.04, TABLE, 0.68)
        box(x, z, 0.03, 0.03, 0.14, (70, 140, 70), 0.72)
        box(x, z, 0.07, 0.07, 0.06, (210, 30, 50), 0.86)
        chair(s * 0.80, z0 + 1.58, -1)
    for z0 in (-5.05, -3.1, -1.15, 0.8, 2.75):
        pair(1, z0)
    for z0 in (-5.05, -0.2, 1.75):                                  # (right: the stairwell is in between)
        pair(-1, z0)
    chair(-0.80, -2.6, 1)
    chair(-0.80, 4.05, 1)
    x0, x1, zb, zt = STAIRS                                         # the stairwell (the stairs come up backwards)
    z0, z1 = zt + CAB_DZ - 0.05, zb + CAB_DZ
    b.face([(x0, F2 + 0.004, z0), (x1, F2 + 0.004, z0), (x1, F2 + 0.004, z1), (x0, F2 + 0.004, z1)], f4((30, 30, 34)),
           (0.0, 1.0, 0.0))
    steel = f4((186, 190, 198))
    for p in ((x1 + 0.02, z0), (x1 + 0.02, (z0 + z1) / 2), (x1 + 0.02, z1), (x0, z1)):
        b.obox((p[0], F2, p[1]), (p[0], F2 + 0.9, p[1]), 0.04, 0.04, steel)
    b.obox((x1 + 0.02, F2 + 0.9, z0), (x1 + 0.02, F2 + 0.9, z1), 0.04, 0.04, steel)
    b.obox((x1 + 0.02, F2 + 0.9, z1), (x0, F2 + 0.9, z1), 0.04, 0.04, steel)
    for s in (-1, 1):                                               # warm light strips along the top of the glass
        glow.box(s * (HW - WALL_T - 0.02), 0.0, 0.03, 2 * HD - 0.5, 0.025, f4(WARM), y0=Y_W1 - 0.04)


def build_bus(solid, on, off, glow, upper, glass_b):
    """The double-decker into six builders: solid (lit by the sun), the lower deck's window panes on / off at night,
    lights, the upper deck's seats (lit up at night) and its see-through glass."""
    kh = KEYHASH.get("bus", 7)
    n_pane = [0]

    def glass():
        n_pane[0] += 1
        return on if ((kh + n_pane[0] * 7) * 2654435761) % 100 < 55 else off

    # body: the lower deck (its top is the upper deck's floor) ...
    solid.box(0.0, 0.0, 2 * HW, 2 * HD, Y_DECK - Y_BOT, f4(RED), y0=Y_BOT, tcol=f4(CARPET))

    def tube(a, b_, w, col, wb=None):
        solid.obox(a, b_, w, wb or w, f4(col))

    # ... and the upper deck: red below and above a band of smoky glass all round, black frames, a glass roof
    T = WALL_T
    for y0, y1, col in ((Y_DECK, Y_W0 - 0.06, RED), (Y_W0 - 0.06, Y_W0, TRIM), (Y_W1, Y_W1 + 0.06, TRIM), (Y_W1 + 0.06, Y_ROOF, RED)):
        for s in (-1, 1):
            solid.box(s * (HW - T / 2), 0.0, T, 2 * HD, y1 - y0, f4(col), y0=y0)
            solid.box(0.0, s * (HD - T / 2), 2 * HW - 2 * T, T, y1 - y0, f4(col), y0=y0)
    n, a0, a1 = 9, -HD + 0.15, HD - 0.15                                            # pillars between the panes
    zs = [-HD + 0.075, HD - 0.075] + [a0 + k * (a1 - a0 + 0.1) / n - 0.05 for k in range(1, n)]
    for z in zs:
        for s in (-1, 1):
            solid.box(s * (HW - T / 2 + 0.01), z, T + 0.04, 0.1 if abs(z) < HD - 0.1 else 0.15, Y_W1 - Y_W0, f4(TRIM), y0=Y_W0)
        solid.box(0.0, z, 2 * HW - 2 * T, 0.08, 0.05, f4(TRIM), y0=Y_ROOF - 0.05)  # (and across the glass roof)
    for e in (-1, 1):
        for sx in (-1, 1):
            solid.box(sx * (HW - 0.075), e * (HD - T / 2 + 0.01), 0.15, T + 0.04, Y_W1 - Y_W0, f4(TRIM), y0=Y_W0)
    solid.box(0.0, 0.0, 0.08, 2 * HD - 2 * T, 0.05, f4(TRIM), y0=Y_ROOF - 0.05)
    glass_col = f4(TINT, TINT_A)
    for s in (-1, 1):
        x = s * (HW - T / 2)
        glass_b.face([(x, Y_W0, -HD + T), (x, Y_W0, HD - T), (x, Y_W1, HD - T), (x, Y_W1, -HD + T)], glass_col, (float(s), 0.0, 0.0))
        z = s * (HD - T / 2)
        glass_b.face([(-HW + T, Y_W0, z), (HW - T, Y_W0, z), (HW - T, Y_W1, z), (-HW + T, Y_W1, z)], glass_col, (0.0, 0.0, float(s)))
    yr = Y_ROOF - 0.02
    glass_b.face([(-HW + T, yr, -HD + T), (HW - T, yr, -HD + T), (HW - T, yr, HD - T), (-HW + T, yr, HD - T)], glass_col, (0.0, 1.0, 0.0))
    build_upper_deck(upper, glow)

    def row(s, z0, z1, n, y0, y1):
        """n window panes side by side from z0 to z1, with 10 cm of black frame between them."""
        w = (z1 - z0 - 0.1 * (n - 1)) / n
        for k in range(n):
            a = z0 + k * (w + 0.1)
            _side_rect(glass(), s, a, a + w, y0, y1, GLASS, 0.025)

    # the lower deck's windows: black frames, then the panes (lit or not at night)
    D = BUS_DOOR_Z
    for s in (-1, 1):
        _side_rect(solid, s, -1.57, HD - 0.08, 1.26, 2.48, TRIM)                    # (the front part: the cabin)
    row(1, -1.5, HD - 0.15, 5, 1.32, 2.42)
    _side_rect(solid, -1, D - 0.63, D + 0.63, 0.44, 1.26, TRIM)                     # (right: the door)
    row(-1, -1.5, D - 0.7, 4, 1.32, 2.42)
    row(-1, D + 0.7, HD - 0.15, 1, 1.32, 2.42)
    for z0, z1 in ((D - 0.54, D - 0.02), (D + 0.02, D + 0.54)):
        _side_rect(off, -1, z0, z1, 0.5, 2.42, GLASS, 0.025)
    _end(solid, HD + 0.015, 1, -1.2, 1.2, 1.2, Y_DECK, TRIM)                        # front: windscreen, route sign
    _end(off, HD + 0.025, 1, -1.13, 1.13, 1.27, 2.42, GLASS)
    glow.box(0.0, HD + 0.035, 1.5, 0.07, 0.15, f4(hexrgb("#ffb21e")), y0=2.47)
    _end(solid, -HD - 0.015, -1, -0.95, 0.95, 1.55, 2.42, TRIM)                     # back: window, engine grille
    _end(glass(), -HD - 0.025, -1, -0.89, 0.89, 1.61, 2.36, GLASS)
    _end(solid, -HD - 0.015, -1, -0.7, 0.7, 0.62, 1.02, (62, 64, 72))

    # lights, bumpers and the two red "rabbit ear" mirrors
    for sx in (-1, 1):
        glow.box(sx * 0.92, HD + 0.03, 0.34, 0.06, 0.16, f4(hexrgb("#fff2b0")), y0=0.7)
        glow.box(sx * 1.0, -HD - 0.03, 0.2, 0.06, 0.36, f4((236, 52, 44)), y0=0.62)
        a, b_, c = (sx * 1.15, 2.52, HD - 0.02), (sx * 1.34, 2.64, HD + 0.26), (sx * 1.36, 2.2, HD + 0.32)
        tube(a, b_, 0.07, RED)
        tube(b_, c, 0.07, RED)
        tube((sx * 1.36, 1.86, HD + 0.33), (sx * 1.36, 2.22, HD + 0.33), 0.2, TRIM, 0.06)
    for e in (-1, 1):
        solid.box(0.0, e * (HD + 0.03), 2 * HW - 0.05, 0.08, 0.22, f4(TRIM), y0=Y_BOT - 0.02)

    # wheels: a dark arch, the tyre (a ring, seen from the front) and its face with a silver hub
    for z in AXLES:
        for s in (-1, 1):
            _side_disc(solid, s, z, Y_BOT + 0.02, 0.54, (20, 20, 24), 0.01, n=10, half=True)
            solid.wheel((s * 1.13, WHEEL_Y, z), (0.0, 1.0), 0.34, 0.24, f4(TYRE), n=14)
            solid.vdisc(s * (HW + 0.018), WHEEL_Y, z, 0.46, s, 0.0, f4(TYRE), n=14)
            solid.vdisc(s * (HW + 0.024), WHEEL_Y, z, 0.28, s, 0.0, f4(HUB), n=12)
            solid.vdisc(s * (HW + 0.03), WHEEL_Y, z, 0.09, s, 0.0, f4(HUB_MID), n=8)

    # the pictures along the sides: a temple, a pagoda, a tower, little houses and clouds (no lettering)
    def house(s, z0, z1, y1, window=True):
        _side_rect(solid, s, z0, z1, 0.45, y1, YELLOW)
        if window:
            _side_rect(solid, s, (z0 + z1) / 2 - 0.09, (z0 + z1) / 2 + 0.09, 0.5, 0.7, (250, 250, 250), 0.022)
        _side(solid, s, ((z0 - 0.08, y1), (z1 + 0.08, y1), ((z0 + z1) / 2, y1 + 0.3 * (z1 - z0 + 0.16) / 0.86)), BLUE)

    for s in (-1, 1):
        _side_rect(solid, s, -1.2, 0.0, 0.45, 0.78, CREAM)                          # between the wheels: a temple,
        for zd in (-0.9, -0.6, -0.3):
            _side_rect(solid, s, zd - 0.07, zd + 0.07, 0.48, 0.70, TEMPLE, 0.022)
        _side_trap(solid, s, -1.37, 0.17, 0.78, 0.92, 0.2, TILE)
        _side_rect(solid, s, -0.95, -0.25, 0.92, 1.04, CREAM)
        _side_trap(solid, s, -1.1, -0.1, 1.04, 1.16, 0.17, TILE)
        _side_rect(solid, s, -0.65, -0.55, 1.16, 1.22, GOLD)
        for z0, z1, y0, y1, col in ((0.42, 0.78, 0.45, 0.7, TEAL), (0.46, 0.74, 0.7, 0.92, TEAL_L),   # a tower,
                                    (0.5, 0.7, 0.92, 1.1, TEAL), (0.55, 0.65, 1.1, 1.22, TEAL_L), (0.59, 0.61, 1.22, 1.28, TEAL)):
            _side_rect(solid, s, z0, z1, y0, y1, col)
        house(s, 1.0, 1.7, 0.82)                                                    # a house
        _cloud(solid, s, -1.3, 1.16)
        _cloud(solid, s, 0.15, 1.12)
        _cloud(solid, s, 1.9, 1.12)
        _side_rect(solid, s, -3.85, -2.85, 1.05, 1.35, CREAM)                       # a pagoda over the back wheels
        _side_rect(solid, s, -3.45, -3.25, 1.05, 1.28, TEMPLE, 0.022)
        _side_trap(solid, s, -4.05, -2.65, 1.35, 1.5, 0.2, TILE)
        _side_rect(solid, s, -3.7, -3.0, 1.5, 1.68, CREAM)
        _side_trap(solid, s, -3.85, -2.85, 1.68, 1.82, 0.15, TILE)
        _side_rect(solid, s, -3.57, -3.13, 1.82, 1.98, CREAM)
        _side_trap(solid, s, -3.7, -3.0, 1.98, 2.1, 0.15, TILE)
        _side_rect(solid, s, -3.37, -3.33, 2.1, 2.3, GOLD)
        _side_disc(solid, s, -3.35, 2.32, 0.035, GOLD, n=8)
        _cloud(solid, s, -4.6, 2.18)
        _cloud(solid, s, -2.2, 1.95)
        house(s, -4.95, -4.3, 0.75, False)                                          # a little house at the back
    house(1, D - 0.2, D + 0.6, 0.82)                                                # left, under the front windows
    _cloud(solid, 1, HD - 0.45, 1.12)
    _cloud(solid, -1, HD - 0.45, 1.0)                                               # (right: the door is there)


class BusMixin:
    def setup_buses(self):
        self._bus_parts = None
        self.bus_pool = []
        self.cabin = None

    # ================= the models =================
    def _bus_builders(self):
        """The double-decker (build_bus), built once: every bus on the road shares its meshes."""
        if self._bus_parts is None:
            self._bus_parts = tuple(MeshBuilder() for _ in range(6))
            build_bus(*self._bus_parts)
        return self._bus_parts

    def make_bus(self):
        solid, on, off, glow, upper, glass = self._bus_builders()
        root = Entity(parent=self.island_root, name="bus")
        parts = dict(root=root,
                     solid=solid.entity(root, world_shader, name="bus_body"),
                     win_on=on.entity(root, world_shader, emissive=True, shadows=False, name="bus_win_on"),
                     win_off=off.entity(root, world_shader, emissive=True, shadows=False, name="bus_win_off"),
                     glow=glow.entity(root, world_shader, emissive=True, shadows=False, name="bus_lights"),
                     upper=upper.entity(root, world_shader, name="bus_upper_deck"),
                     glass=glass.entity(root, world_shader, shadows=False, name="bus_glass"))
        g = parts["glass"]                                       # (see-through: drawn after the rest, not hiding it)
        g.model.setTransparency(TransparencyAttrib.M_alpha)
        g.setBin("transparent", 10)
        g.setDepthWrite(False)
        return parts

    def make_cabin(self):
        """Port of draw_cabin's fixed parts: floor, ceiling and its lights, the walls around the windows and the
        door, window pillars, seats, handrails, the dashboard with the steering wheel, the card reader."""
        solid, glow = MeshBuilder(), MeshBuilder()
        X, Z = CAB_X, CAB_Z
        F, S_, H_, C_ = FLOOR_Y, SILL_Y, HEAD_Y, CEIL_Y

        def quad(b, pts, col, nrm):
            b.face(pts, f4(col), nrm)
        sx0, sx1, sz0, sz1 = STAIRS                               # (the stairs up, at the back on the right)
        well = sz1 + 1.4                                          # the ceiling is open over the stairs behind this
        quad(solid, [(-X, F, -Z), (X, F, -Z), (X, F, Z), (-X, F, Z)], (112, 116, 124), (0, 1, 0))
        quad(solid, [(-0.32, F + 0.004, -Z), (0.32, F + 0.004, -Z), (0.32, F + 0.004, Z), (-0.32, F + 0.004, Z)], (128, 132, 140), (0, 1, 0))
        ceil = (238, 240, 244)
        quad(solid, [(-X, C_, well), (X, C_, well), (X, C_, Z), (-X, C_, Z)], ceil, (0, -1, 0))
        quad(solid, [(sx1 + 0.05, C_, -Z), (X, C_, -Z), (X, C_, well), (sx1 + 0.05, C_, well)], ceil, (0, -1, 0))
        top, dark = C_ + 0.5, (66, 68, 76)                        # the stairwell above the opening
        quad(solid, [(-X, top, -Z), (sx1 + 0.05, top, -Z), (sx1 + 0.05, top, well), (-X, top, well)], dark, (0, -1, 0))
        quad(solid, [(sx1 + 0.05, C_, -Z), (sx1 + 0.05, C_, well), (sx1 + 0.05, top, well), (sx1 + 0.05, top, -Z)], dark, (-1, 0, 0))
        quad(solid, [(-X, C_, well), (sx1 + 0.05, C_, well), (sx1 + 0.05, top, well), (-X, top, well)], dark, (0, 0, -1))
        quad(solid, [(-X, C_, -Z), (sx1 + 0.05, C_, -Z), (sx1 + 0.05, top, -Z), (-X, top, -Z)], dark, (0, 0, 1))
        quad(solid, [(-X, C_, -Z), (-X, C_, well), (-X, top, well), (-X, top, -Z)], dark, (1, 0, 0))
        for lx, z0 in ((-0.55, well + 0.15), (0.55, -3.0)):       # ceiling lights
            quad(glow, [(lx - 0.07, C_ - 0.004, z0), (lx + 0.07, C_ - 0.004, z0), (lx + 0.07, C_ - 0.004, 3.0),
                        (lx - 0.07, C_ - 0.004, 3.0)], (250, 252, 255), (0, -1, 0))
        for az in (-1.2, 1.4):                                    # air-conditioning vents down the middle
            solid.box(0.0, az, 0.56, 0.9, 0.06, f4((176, 180, 188)), y0=C_ - 0.06)
            for k in range(5):
                quad(solid, [(-0.2, C_ - 0.062, az - 0.36 + k * 0.17), (0.2, C_ - 0.062, az - 0.36 + k * 0.17),
                             (0.2, C_ - 0.062, az - 0.30 + k * 0.17), (-0.2, C_ - 0.062, az - 0.30 + k * 0.17)],
                     (70, 74, 82), (0, -1, 0))
        wall, trim = (208, 210, 216), (150, 154, 164)
        quad(solid, [(X, F, -Z), (X, F, Z), (X, S_, Z), (X, S_, -Z)], wall, (-1, 0, 0))          # left wall below the windows
        quad(solid, [(X, H_, -Z), (X, H_, Z), (X, C_, Z), (X, C_, -Z)], wall, (-1, 0, 0))
        g0, g1 = DOOR_GAP
        for za, zb in ((-Z, g0), (g1, Z)):                                                   # right wall, around the door
            quad(solid, [(-X, F, za), (-X, F, zb), (-X, S_, zb), (-X, S_, za)], wall, (1, 0, 0))
        quad(solid, [(-X, F, g0), (-X, F, g1), (-X, 0.78, g1), (-X, 0.78, g0)], (170, 172, 180), (1, 0, 0))   # the step
        quad(solid, [(-X, H_, -Z), (-X, H_, Z), (-X, C_, Z), (-X, C_, -Z)], wall, (1, 0, 0))
        quad(solid, [(-X, F, -Z), (X, F, -Z), (X, C_, -Z), (-X, C_, -Z)], wall, (0, 0, 1))         # rear wall (the
        quad(solid, [(0.25, 1.35, -Z + 0.004), (1.0, 1.35, -Z + 0.004), (1.0, 2.15, -Z + 0.004),     # rest of the bus
                     (0.25, 2.15, -Z + 0.004)], (64, 120, 190), (0, 0, 1))                         # is behind it),
        quad(solid, [(0.31, 1.41, -Z + 0.006), (0.94, 1.41, -Z + 0.006), (0.94, 2.09, -Z + 0.006),   # a map of the line
                     (0.31, 2.09, -Z + 0.006)], (236, 240, 246), (0, 0, 1))
        for y, c in ((1.85, (220, 60, 50)), (1.68, (60, 150, 80)), (1.52, (60, 110, 200))):
            quad(solid, [(0.38, y, -Z + 0.008), (0.87, y, -Z + 0.008), (0.87, y + 0.035, -Z + 0.008), (0.38, y + 0.035, -Z + 0.008)],
                 c, (0, 0, 1))
        quad(solid, [(-X, H_, Z), (X, H_, Z), (X, C_, Z), (-X, C_, Z)], wall, (0, 0, -1))         # above the windscreen
        quad(solid, [(-X, F, Z), (X, F, Z), (X, 1.30, Z), (-X, 1.30, Z)], (70, 72, 82), (0, 0, -1))   # below it

        def tube(a, b, w, col, wb=None):
            solid.obox(a, b, w, wb or w, f4(col))
        for zz in (-3.45, -2.4, -1.35, -0.3, 0.75, 1.8, 2.85, 3.45):                       # window pillars
            tube((X - 0.03, S_, zz), (X - 0.03, H_, zz), 0.11, trim)
        for zz in (-3.45, -2.4, -1.35, -0.3, 0.75, g0, g1, 3.45):
            tube((-X + 0.03, S_, zz), (-X + 0.03, H_, zz), 0.11, trim)
        for xx in (-X + 0.03, X - 0.03):
            tube((xx, S_, 3.45), (xx, H_, 3.45), 0.11, trim)
        shell, navy, base, grip = (200, 204, 210), (44, 58, 104), (74, 78, 88), (44, 46, 54)

        def seat(x, z, w):                                        # one seat for one (small) passenger: light grey
            tube((x, F, z + 0.02), (x, F + 0.22, z + 0.02), w * 0.7, base, 0.36)          # shell, navy cushion and
            tube((x, F + 0.275, z - 0.22), (x, F + 0.275, z + 0.24), w, navy, 0.11)       # head rest (cushion top at
            tube((x, F + 0.30, z - 0.26), (x, F + 0.84, z - 0.26), w, shell, 0.10)        # the sitting hip, people.pax)
            tube((x, F + 0.84, z - 0.26), (x, F + 1.08, z - 0.26), w, navy, 0.11)
            tube((x - w * 0.4, F + 1.12, z - 0.28), (x + w * 0.4, F + 1.12, z - 0.28), 0.05, grip)    # grab bar
        for zz in BUS_SEATS_L:
            for xx in SEAT_X_L:
                seat(xx, zz, SEAT_W - 0.03)
        for zz in BUS_SEATS_R:
            seat(SEAT_X_R, zz, SEAT_W - 0.03)
        steel, yel = (186, 190, 198), (236, 196, 40)                                       # stainless handrails,
        for px_, pz_ in ((-0.80, 1.40), (-0.80, 2.70), (-0.03, 0.45), (-0.03, -1.35), (-0.62, 3.0), (sx1 + 0.02, sz0)):
            tube((px_, F, pz_), (px_, 2.56, pz_), 0.04, steel)
            solid.box(px_, pz_, 0.075, 0.075, 0.1, f4(yel), y0=1.38)                     # yellow stop buttons
        tube((0.62, 2.52, -3.2), (0.62, 2.52, 3.0), 0.035, steel)
        tube((-0.62, 2.52, well + 0.1), (-0.62, 2.52, 3.0), 0.035, steel)
        n, rise, run = 10, (Y_DECK - F) / 10, (sz0 - sz1) / 10                           # the stairs: grey steps with
        for i in range(n):                                                                # yellow edges, a rail
            zf, h = sz0 - run * i, rise * (i + 1)
            solid.box((sx0 + sx1) / 2, zf - run / 2, sx1 - sx0, run, h, f4((150, 154, 162)), y0=F, tcol=f4((92, 96, 106)))
            quad(solid, [(sx0, F + h + 0.003, zf - 0.05), (sx1, F + h + 0.003, zf - 0.05), (sx1, F + h + 0.003, zf),
                         (sx0, F + h + 0.003, zf)], yel, (0, 1, 0))
        y_a, y_b = F + 0.95, top - 0.05
        tube((sx1 + 0.03, y_a, sz0 + 0.05), (sx1 + 0.03, y_b, sz0 + 0.05 - (y_b - y_a) * run / rise), 0.04, steel)
        solid.obox((-1.15, 1.05, 3.38), (1.15, 1.05, 3.38), 0.30, 0.36, f4((58, 60, 70)), (0.0, 1.0, 0.0))   # dashboard
        solid.obox((-0.7, 2.50, 3.42), (0.7, 2.50, 3.42), 0.17, 0.08, f4((20, 20, 26)), (0.0, 0.0, 1.0))    # LED sign
        for k, lit in enumerate((1, 1, 0, 1, 1, 1, 0, 1, 0, 1, 1, 1)):
            if lit:
                x0 = -0.62 + k * 0.1
                glow.face([(x0, 2.475, 3.375), (x0 + 0.075, 2.475, 3.375), (x0 + 0.075, 2.53, 3.375), (x0, 2.53, 3.375)],
                          f4((70, 235, 120)), (0, 0, -1))
        wc = (0.62, 1.40, 3.16)                                                            # steering wheel
        ring = [(wc[0] + 0.21 * math.cos(a), wc[1] + 0.21 * math.sin(a) * 0.87, wc[2] + 0.21 * math.sin(a) * 0.5)
                for a in [i * 6.2832 / 14 for i in range(14)]]
        for i in range(14):
            solid.obox(ring[i], ring[(i + 1) % 14], 0.035, 0.035, f4((24, 24, 30)))
        tube((-0.92, F, 2.90), (-0.92, 1.20, 2.90), 0.14, (52, 56, 66))                    # card reader
        tube((-0.92, 1.20, 2.90), (-0.92, 1.34, 2.88), 0.22, (40, 44, 52), 0.12)
        root = Entity(parent=self.island_root, name="cabin", enabled=False)
        s = solid.entity(root, world_shader, shadows=False, name="cabin_solid")
        s.set_shader_input("emissive", CABIN_GLOW)
        glow.entity(root, world_shader, emissive=True, shadows=False, name="cabin_lights")
        root.hide(SHADOW_MASK)
        return root

    # ================= every frame =================
    def update_bus_models(self):
        """Put a model on every bus of the timetable (VehicleMixin.update_vehicles) and on the one you ride."""
        outdoors = not self.inside
        bv = self.bus_vis if self.anim else None
        ride = None
        if outdoors and bv:
            ride = (bv["c"][0], bv["c"][1], bv["h"])
        buses = []
        if outdoors:
            for v in self.vehicles:
                if v["kind"] != "bus":
                    continue
                if ride and math.hypot(v["x"] - ride[0], v["z"] - ride[1]) < 16.0:
                    continue                                   # (the timetable bus standing where your ride's bus is)
                if zone_beyond(self.map_zone, v["x"], v["z"]) >= EDGE_W:
                    continue                                   # (on another map: gone into the mist)
                buses.append((v["x"], v["z"], v["head"]))
        inside_bus = bool(ride) and bv["inside"] and self.cam.fp and not bv.get("upper")   # (upstairs: the bus itself)
        if ride and not inside_bus:
            buses.append(ride)
        while len(self.bus_pool) < len(buses):
            self.bus_pool.append(self.make_bus())
        on = self._world_cols.get("win_on", (255, 226, 150))
        off = self._world_cols.get("win_off", (36, 44, 66))
        night = on != off
        if not night:                                          # by day: the bus has tinted glass
            on = off = mix(on, (14, 16, 22), 0.62)
        for i, b in enumerate(self.bus_pool):
            if i < len(buses):
                x, z, h = buses[i]
                b["root"].enabled = True
                place(b["root"], x, z, h)
                if b.get("cols") != (on, off):
                    b["cols"] = (on, off)
                    for key, col in (("win_on", on), ("win_off", off)):
                        if b[key] is not None:
                            b[key].color = _col(col)
                    b["upper"].set_shader_input("emissive", UPPER_GLOW if night else 0.0)   # (its lights are on)
            elif b["root"].enabled:
                b["root"].enabled = False
        if inside_bus:
            if self.cabin is None:
                self.cabin = self.make_cabin()
            self.cabin.enabled = True
            x, z, h = ride
            place(self.cabin, x + math.sin(h) * CAB_DZ, z + math.cos(h) * CAB_DZ, h)     # (the front of the lower deck)
        elif self.cabin is not None and self.cabin.enabled:
            self.cabin.enabled = False

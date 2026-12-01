"""The outdoor world in 3D (port of render_world.py and the ground part of render_base.py of the pygame version).

Everything is built ONCE at start-up from the map data of nthu/world.py into a few dozen merged meshes
(see meshes.py).  Per frame only a handful of things change: window / lamp colours at dusk, the traffic lights,
the ambulance light bar and the ripples on the lake.

The world is three separate maps (campus, outside the campus, Nanda - nthu/world.py zone_of): each has its own root
node and its own piece of the island, and only the map you are on is shown (show_zone).  Its ground and roads go on
EDGE_W metres past its edges, where the world shader fades them into the mist.
"""

import math
from array import array

from ursina import Color, Entity, Mesh, Text, Vec2, Vec4
from ursina.shaders import unlit_shader
from panda3d.core import GeomVertexWriter, SamplerState, Texture

from nthu import eecs as EE
from nthu import fengyun as FY
from nthu import hsin as HS
from nthu import service1 as S1
from nthu import sportsfield as SF
from nthu.ride import BIKE_R
from nthu.traffic import SIGNALS, sig_state           # (importing traffic also adds the stop lines to ZEBRA)
from nthu.world import (
    AMBULANCE, BACK_DOOR, BENCHES, BUILD, CARR, CHURCH_TOWER, clip_rect, CURB, DASHES, FOOT, GATE_BEDS, GATE_IRON, GATE_NAME,
    GATE_PILLAR, GATE_WALLS, KEYHASH, KIOSK, KUNMING_C, KUNMING_R, LAKE_C, LAKE_R, LAMPS, LEAF_TONES, POS, SHARED,
    SHELTER, SHELTER_D, SHELTER_FRONT, SHELTER_SIGN, SHELTER_W, SIDE, SIG_POLE_BACK, SIG_POLE_OUT, SIG_POLES_SKIP,
    TREES, UBIKE_RACKS, ZEBRA, ZONE_COL, ZONE_CUT_X, ZONE_CUT_Z, ZONE_EXT, ZONE_PART, ZONE_RECTS, zone_of, ZONES_ALL,
)

from .blossom import blossom_tree
from .camguard import CamGuard
from .coords import U
from .eecs import build_eecs
from .fengyun import build_fengyun
from .fonts import cjk_font
from .hsin import build_hsin
from .meshes import Chunks, MeshBuilder
from .service1 import build_service1
from .shaders import LAMP_REACH, tile_shader, world_shader
from .ubike import dock_parts, PAL as UB, parts as ubike_parts, SIT, TYRE_W, round_tube
from .util import f4, hexrgb, mix

# Heights of the painted / flat layers above the island top (y = 0), at least 1 cm apart so they never flicker.
Y_ZONE, Y_ROAD, Y_FOOT, Y_RING, Y_LOT, Y_LAKE, Y_LOT2, Y_DASH, Y_ZEBRA = 0.01, 0.025, 0.04, 0.05, 0.055, 0.065, 0.07, 0.08, 0.09
Y_FIELD = 0.03                                         # the Sports Field: track, infield, pitch (+0.006 a layer), lines
WHITE = f4((255, 255, 255))
DOOR_W, DOOR_H = 1.9, 2.35                       # a building's front door (m): as the doorway you leave the room by
WIN_GAP = 0.15                                 # metres of wall left free between a window and the door, a sign ...
WIN_REACH = 0.25                                 # a box this close in front of a wall counts as standing against it
RACK_DOCKS, DOCK_GAP = 5, 0.72                   # docks of a Ubike lot and the metres between them (a bike's bars: 0.66)
LAYERS = {                                       # how each kind of merged mesh is drawn
    "solid": {},                                 #   lit, casts shadows
    "trim": dict(shadows=False),                     #   lit, thin things (slats, rails, twigs) whose shadow nobody would see
    "ground": dict(shadows=False),               #   lit, flat on the ground: receives shadows, casts none
    "win_on": dict(emissive=True, shadows=False),    # windows that light up at night
    "win_off": dict(emissive=True, shadows=False),   # windows that stay dark at night
    "lamp": dict(emissive=True, shadows=False),      # street-lamp heads
    "tile": dict(shader=tile_shader),                # tiled walls (Hsin Dorm)
    "paving": dict(shader=tile_shader, shadows=False),   # ... and brick paving
}
VEH_COL = {"R": (255, 64, 52), "A": (255, 190, 44), "G": (64, 232, 112)}
PED_COL = {"S": (255, 70, 56), "W": (70, 236, 120)}
_DISC_N = 10                                     # vertices of one lamp disc (MeshBuilder.vdisc's default n)
# the edges of each map that face the other maps, for the world shader's mist: (nx, nz, c, 1) in Ursina coordinates
# (z = -game z), so that dot((nx, nz), (x, z)) - c = metres past the edge
ZONE_EDGES = {"GF": [(1.0, 0.0, ZONE_CUT_X, 1.0)],
              "OUT": [(-1.0, 0.0, -ZONE_CUT_X, 1.0), (0.0, 1.0, -ZONE_CUT_Z, 1.0)],
              "ND": [(-1.0, 0.0, -ZONE_CUT_X, 1.0), (0.0, -1.0, ZONE_CUT_Z, 1.0)]}
LAMPS_ON = {zn: [l for l in LAMPS + HS.LIGHTS + S1.LIGHTS + FY.LIGHTS + EE.LIGHTS if zone_of(*l) == zn] for zn in ZONES_ALL}     # the lamps of each map


def lamp_map(lamps, ext):
    """The street lamps of a map (its ground: ext = (x0, z0, x1, z1)) by where their light falls: a texture with two texels
    per square metre - where the up to four lamps that reach it stand, the nearest first: x z x z in the lower half of
    the texture, x z x z in the upper half - and the corner it starts at, all in Ursina coordinates.  So the world
    shader only works out the lamps that light a point, not all of them."""
    x0, z0, x1, z1 = ext
    nx, nz = int(math.ceil(x1 - x0)), int(math.ceil(z1 - z0))
    none = -9999.0
    data = array("f", [none]) * (nx * nz * 2 * 4)
    cells = {}
    for lx, lz in lamps:
        lz = -lz                                                 # (Ursina's z = - the game's)
        for i in range(max(0, int(lx - LAMP_REACH - x0) - 1), min(nx, int(lx + LAMP_REACH - x0) + 2)):
            for j in range(max(0, int(lz - LAMP_REACH + z1) - 1), min(nz, int(lz + LAMP_REACH + z1) + 2)):
                cx, cz = x0 + i + 0.5, -z1 + j + 0.5
                if max(abs(lx - cx) - 0.5, 0.0) ** 2 + max(abs(lz - cz) - 0.5, 0.0) ** 2 < LAMP_REACH ** 2:
                    cells.setdefault((i, j), []).append((math.hypot(lx - cx, lz - cz), lx, lz))
    for (i, j), near in cells.items():
        for n, (_d, lx, lz) in enumerate(sorted(near)[:4]):
            at = ((j + (nz if n >= 2 else 0)) * nx + i) * 4
            data[at + (2, 0)[n % 2]], data[at + (1, 3)[n % 2]] = lx, lz      # (Panda3D stores blue, green, red, alpha)
    tex = Texture("lamp_map")
    tex.setup_2d_texture(nx, nz * 2, Texture.T_float, Texture.F_rgba32)
    tex.set_minfilter(SamplerState.FT_nearest)
    tex.set_magfilter(SamplerState.FT_nearest)
    tex.set_wrap_u(SamplerState.WM_clamp)
    tex.set_wrap_v(SamplerState.WM_clamp)
    tex.set_ram_image(data)
    return tex, (x0, -z1)


def _col(rgb255):
    return Color(rgb255[0] / 255.0, rgb255[1] / 255.0, rgb255[2] / 255.0, 1.0)


def _off(rgb255):
    """A traffic-light lamp that is not lit: its colour, almost black (as the pygame version drew it)."""
    return mix(rgb255, (14, 14, 18), 0.82)


class WorldMixin:
    # ================= build (once) =================
    def build_world(self):
        self.zone_roots = {zn: Entity(parent=self.island_root, name=f"map_{zn}") for zn in ZONES_ALL}
        self._chunks = Chunks(zone_of)
        self.guard = CamGuard()                       # everything at head height is recorded here (see camguard.py)
        self._boxes, self._walls = [], []             # every box that stands, and the walls waiting for their windows
        self.build_ground()
        for key in BUILD:
            self._chunks.only = SHARED.get(key)       # (the Main Gate: on the campus map and on the town's)
            self.build_building(key)
            self._chunks.only = None
        self.build_props()
        self.build_windows()
        self.layer_ents = self._chunks.build(self.zone_roots, world_shader, LAYERS)
        self._chunks = None
        self.build_signals()
        self.guard.freeze()
        self.build_dynamic()
        self._shadow_pts = {zn: self.shadow_corners(r) for zn, r in self.zone_roots.items()}   # (while all are shown)
        self._shown_zone = None
        self._world_cols = {}
        self._lamp_maps = {zn: lamp_map(LAMPS_ON[zn], ZONE_EXT[zn]) for zn in ZONES_ALL}

    def show_zone(self):
        """Show only the map you are on (self.map_zone), and tell the shader where its edges are (none indoors)."""
        key = (self.map_zone, bool(self.inside))
        if key == self._shown_zone:
            return
        self._shown_zone = key
        for zn, root in self.zone_roots.items():
            root.enabled = zn == self.map_zone
        edges = [] if self.inside else ZONE_EDGES[self.map_zone]
        for name, i in (("edge_a", 0), ("edge_b", 1)):
            self.world_root.set_shader_input(name, Vec4(*(edges[i] if i < len(edges) else (0.0, 0.0, 0.0, 0.0))))
        self._sun_t = -1.0                            # (the shadow box and the lamps of this map, at once)
        self.update_lamps()

    def _box(self, cx, cz, w, d, h, col, y0=0.0, yaw=0.0, roof=None, win=None, glass=False, key="",
             door_on=False, tcol=None, layer="solid"):
        """Port of RenderBaseMixin.draw_box: walls, flat top or hip roof, windows and the door."""
        b = self._chunks.at(cx, cz, layer)
        col = tuple(col)
        t4 = f4(tuple(tcol)) if tcol else f4(mix(col, (110, 110, 118), 0.5))
        # (always closed: the pygame version skipped tops it thought you could not see - a depth buffer needs them)
        cor = b.box(cx, cz, w, d, h, f4(col), y0=y0, yaw=yaw, top=not roof, tcol=t4)
        self.guard.box(cor, y0, y0 + h)
        mine = None
        if layer != "ground":                                    # (what a window must keep clear of: see _covered)
            xs, zs = [c[0] for c in cor], [c[1] for c in cor]
            mine = (min(xs), max(xs), min(zs), max(zs), y0, y0 + h)
            self._boxes.append(mine)
        if roof:
            b.roof(cor, y0 + h, f4(hexrgb(roof[0])), roof[1], w, d, cx, cz)
        if win or door_on:
            cs, sn = math.cos(yaw), math.sin(yaw)
            door = None                                          # (from, to along its wall; its top - in fractions)
            if door_on and h > 2.0:                              # wider on a long wall, narrower on a short one
                dw = min(max(DOOR_W, 0.16 * w), 0.34 * w) / w
                door = (0.5 - dw / 2, 0.5 + dw / 2, min(0.7, DOOR_H / h))
            for i, (lx, lz) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
                p, q = cor[i], cor[(i + 1) % 4]
                nrm = (lx * cs + lz * sn, 0.0, -lx * sn + lz * cs)
                if win:                                          # (put in at the end, by build_windows)
                    self._walls.append((cx, cz, p, q, y0, h, win, glass, key, i, nrm, door if i == 2 else None, mine))
                if door and i == 2:
                    b.wall_quad(p, q, y0, h, door[0], door[1], 0.0, door[2], f4((70, 46, 34)), nrm, off=0.02)
        return cor

    def build_windows(self):
        """The windows come last, when everything stands: none is put where something else is on its wall."""
        for cx, cz, p, q, y0, h, win, glass, key, face, nrm, door, mine in self._walls:
            self._windows(cx, cz, p, q, y0, h, win, glass, key, face, nrm, self._covered(p, q, y0, h, nrm, door, mine))
        self._boxes = self._walls = None

    def _covered(self, p, q, y0, h, nrm, door, mine):
        """The parts of the wall p-q where no window may be, as (u0, u1, v0, v1) in fractions of the wall with WIN_GAP m
        around each: the door, and every other box that stands against the wall or runs into it (a sign, a canopy,
        a tower, a wing).  (The walls with windows all run along x or z.)"""
        ax = 0 if abs(q[0] - p[0]) > abs(q[1] - p[1]) else 1     # the wall runs along x (0) or along z (1)
        ln = q[ax] - p[ax]
        gu, gv = WIN_GAP / abs(ln), WIN_GAP / h
        out = [(door[0] - gu, door[1] + gu, -1.0, door[2] + gv)] if door else []
        at, outward = p[1 - ax], (nrm[2] if ax == 0 else nrm[0])
        lo, hi = (at - 0.01, at + WIN_REACH) if outward > 0 else (at - WIN_REACH, at + 0.01)
        for bx in self._boxes:
            if bx is mine or bx[3 - 2 * ax] <= lo or bx[2 - 2 * ax] >= hi or bx[5] <= y0 or bx[4] >= y0 + h:
                continue
            u0, u1 = sorted(((bx[2 * ax] - p[ax]) / ln, (bx[2 * ax + 1] - p[ax]) / ln))
            if u1 > 0.0 and u0 < 1.0:
                out.append((u0 - gu, u1 + gu, (bx[4] - y0) / h - gv, (bx[5] - y0) / h + gv))
        return out

    def _windows(self, cx, cz, p, q, y0, h, win, glass, key, face, nrm, covered=()):
        """Port of draw_windows: the same grid and the same lights-on pattern at night.  No window lies on a
        `covered` part of the wall: one beside it is cut short there, one in the middle of it is left out."""
        nx_, ny_ = win
        kh = KEYHASH.get(key, 7)
        on_b, off_b = self._chunks.at(cx, cz, "win_on"), self._chunks.at(cx, cz, "win_off")
        for j in range(ny_):
            if glass:
                v0, v1 = 0.12 + (j + 0.1) * (0.82 / ny_), 0.12 + (j + 0.9) * (0.82 / ny_)
            else:
                v0, v1 = 0.12 + (j + 0.2) * (0.80 / ny_), 0.12 + (j + 0.8) * (0.80 / ny_)
            for i in range(nx_):
                u0, u1 = ((i + 0.08) / nx_, (i + 0.92) / nx_) if glass else ((i + 0.2) / nx_, (i + 0.8) / nx_)
                full, mid = u1 - u0, (u0 + u1) / 2
                for c0, c1, cv0, cv1 in covered:
                    if u0 < c1 and u1 > c0 and v0 < cv1 and v1 > cv0:    # this window would lie on it
                        if mid < c0:
                            u1 = c0
                        elif mid > c1:
                            u0 = c1
                        else:
                            u1 = u0
                if u1 - u0 < 0.6 * full:
                    continue
                on = ((kh + i * 7 + j * 13 + face * 17) * 2654435761) % 100 < 55
                on = on or key == "xcb"                       # (XCB is open all night, for its 7-Eleven: all lit)
                (on_b if on else off_b).wall_quad(p, q, y0, h, u0, u1, v0, v1, WHITE, nrm, off=0.03)

    def _bl(self, key, lx, lz):
        """Building-local (lx, lz) -> world; local +z is the side with the door."""
        x, z = POS[key]
        return (x - lx, z - lz) if BUILD[key].get("flip") else (x + lx, z + lz)

    # ---------- the ground ----------
    def build_ground(self):
        sea = MeshBuilder()                                   # (its own mesh: it must not stretch the shadow box)
        sea.ground(((-420, -420), (420, -420), (420, 420), (-420, 420)), -3.02, f4((38, 96, 150)))
        self.sea = sea.entity(self.world_root, world_shader, shadows=False, name="sea")
        for zn in ZONES_ALL:                                  # every map stands on its own piece of the island
            x0, z0, x1, z1 = ZONE_EXT[zn]
            isl = MeshBuilder()
            isl.box((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 3.0, f4("#7a5a3a"), y0=-3.0, tcol=f4("#4e9a52"))
            isl.entity(self.zone_roots[zn], world_shader, shadows=False, name="island")
        ch = self._chunks

        def flat(r, y, col):
            ch.at((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, "ground").rect(r, y, f4(col))
        def inside(p, r):
            return r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3]
        for zn in ZONES_ALL:                                  # the streets of each map run on past its edges, into the
            ext = ZONE_EXT[zn]                                # mist (a map's painted area stays on that map)
            ch.only = (zn,)
            for zk, r in ZONE_RECTS.items():
                c = clip_rect(r, ext)
                if c and clip_rect(r, ZONE_PART[zn]):
                    flat(c, Y_ZONE, hexrgb(ZONE_COL[zk]))
            for r in CARR:
                c = clip_rect(r, ext)
                if c:
                    flat(c, Y_ROAD, (76, 78, 86))
            for a, b in DASHES:
                if inside(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), ext):
                    ch.at(a[0], a[1], "ground").strip(a, b, 0.16, Y_DASH, f4((234, 226, 178)))
            for zb in ZEBRA:
                if inside(zb[0], ext):
                    ch.at(zb[0][0], zb[0][1], "ground").ground(list(zb), Y_ZEBRA, f4((240, 240, 240)))
            for r in SIDE:                                   # raised sidewalks with a curb
                c = clip_rect(r, ext)
                if c:
                    self._box((c[0] + c[2]) / 2, (c[1] + c[3]) / 2, c[2] - c[0], c[3] - c[1], CURB, (150, 146, 138),
                              tcol=(200, 196, 186), layer="ground")
        ch.only = None
        for r in FOOT:                                       # (footpaths and lots: only on the map they are on)
            flat(r, Y_FOOT, (208, 200, 184))
        for rx, rz in UBIKE_RACKS.values():                 # the painted yellow Ubike lots
            flat((rx - 2.6, rz - 1.6, rx + 2.6, rz + 1.6), Y_LOT, (232, 190, 52))
            flat((rx - 2.4, rz - 1.4, rx + 2.4, rz + 1.4), Y_LOT2, (110, 112, 120))
        for c, r in ((LAKE_C, LAKE_R), (KUNMING_C, KUNMING_R)):     # Cheng Kung Lake and Kun Ming Lake
            g = ch.at(c[0], c[1], "ground")
            g.ellipse(c, r[0] + 0.7, r[1] + 0.7, Y_RING, f4("#d8cba0"), n=40)
            g.ellipse(c, r[0], r[1], Y_LAKE, f4("#3f86c6"), n=40)

    # ---------- buildings (port of draw_building, case by case) ----------
    def build_building(self, key):
        b = BUILD[key]
        x, z = POS[key]
        if key in ("lake", "busstop"):
            return
        box, bl = self._box, self._bl
        col = hexrgb(b["col"]) if "col" in b else (200, 200, 200)
        if key == "gate":                                      # the pillar with the name, beds, walls: build_gate
            self.build_gate()
            return
        yaw = math.pi if b.get("flip") else 0.0
        roof = (b["roof"][0], b["roof"][1]) if "roof" in b else None
        kw = dict(yaw=yaw, win=b.get("win"), glass=b.get("glass", False), key=key, door_on=True)
        if key == "church":
            box(x, z, b["w"], b["d"], b["h"], col, roof=roof, **kw)
            tx, tz, ts = CHURCH_TOWER
            box(tx, tz, ts, ts, 7.0, hexrgb("#e6dfcc"), key=key, roof=("#4a4a5a", 3.6))
            box(tx, tz, 0.18, 0.18, 1.6, hexrgb("#d8c060"), y0=10.6)
            box(tx, tz, 0.9, 0.18, 0.18, hexrgb("#d8c060"), y0=11.4)
        elif key == "library":
            box(x, z, b["w"], b["d"], b["h"], col, roof=roof, **kw)
            for cxo in (-3.0, -1.175, 1.175, 3.0):              # (columns on the wall: beside the door, between the windows)
                px, pz = bl(key, cxo, b["d"] / 2 + 0.15)
                box(px, pz, 0.4, 0.3, 5.0, hexrgb("#efe6d0"), key=key)
        elif key == "bigcity":
            box(x, z, b["w"], b["d"], b["h"], col, **kw)
            box(x, z + b["d"] / 2 - 0.3, b["w"] * 0.7, 0.6, 1.8, hexrgb("#f4f0e8"), y0=b["h"], key=key)
        elif key == "salon":                                    # Long ca: a purple board over the front, a striped awning,
            box(x, z, b["w"], b["d"], b["h"], col, **kw)         # and the barber's pole by the door
            fz = z + b["d"] / 2
            box(x, fz + 0.12, b["w"] + 0.1, 0.24, 1.0, hexrgb("#4a2a66"), y0=b["h"] - 0.9)
            box(x, fz + 0.14, b["w"] - 0.2, 0.24, 0.06, hexrgb("#e6b94a"), y0=b["h"] - 0.86)
            for i in range(10):
                box(x - 2.7 + 0.6 * i, fz + 0.55, 0.6, 1.1, 0.08, hexrgb("#c8407a" if i % 2 else "#f6f2f4"), y0=2.75)
            px, pz = x + 1.45, fz + 0.28
            box(px, pz, 0.34, 0.34, 0.12, hexrgb("#c8ccd2"), y0=0.95)
            for i in range(8):
                box(px, pz, 0.26, 0.26, 0.14, hexrgb(("#d9362e", "#f6f6f6", "#2f5aa8", "#f6f6f6")[i % 4]), y0=1.07 + 0.14 * i, yaw=0.2 * i)
            box(px, pz, 0.34, 0.34, 0.12, hexrgb("#c8ccd2"), y0=2.19)
            self.world_text("Long ca", x - 0.2, b["h"] - 0.4, fz + 0.27, 0, 17, "#ffffff", ("OUT",))
            self.world_text("HAIR SALON", x + 1.9, b["h"] - 0.52, fz + 0.27, 0, 5, "#f0d890", ("OUT",))
        elif key == "nia":
            box(x, z, b["w"], b["d"], b["h"], col, **kw)
            box(x - 5.2, z + 3.5, 0.2, 0.2, 6.4, hexrgb("#c8c8c8"))
            box(x - 4.4, z + 3.5, 1.4, 0.08, 0.9, hexrgb("#d9362e"), y0=5.3)
        elif key == "nanda":
            for ox in (-5.8, 5.8):
                box(x + ox, z + 1.2, 3.4, 4.0, 4.5, mix(col, (255, 255, 255), 0.18), win=(2, 2), key=key)
            box(x, z, b["w"], b["d"], b["h"], col, **kw)
        elif key == "hospital":                                 # white block, red cross, blue entrance canopy, helipad
            box(x, z, b["w"], b["d"], b["h"], col, **kw)
            red, post = hexrgb("#d9362e"), hexrgb("#c8ccd2")
            px, pz = bl(key, 0.0, b["d"] / 2 + 0.06)
            box(px, pz, 0.7, 0.1, 2.6, red, y0=5.2, yaw=yaw)
            box(px, pz, 2.6, 0.1, 0.7, red, y0=6.15, yaw=yaw)
            px, pz = bl(key, 0.0, b["d"] / 2 + 0.9)
            box(px, pz, 4.8, 1.8, 0.18, hexrgb("#3d86c6"), y0=3.2, yaw=yaw)      # (above the ground-floor windows)
            for sx_ in (-2.2, 2.2):
                px, pz = bl(key, sx_, b["d"] / 2 + 1.7)
                box(px, pz, 0.14, 0.14, 3.2, post)
            box(x, z, 4.2, 4.2, 0.12, hexrgb("#4a4f5a"), y0=b["h"])
            box(x, z, 0.4, 2.0, 0.14, hexrgb("#f4f4f4"), y0=b["h"] + 0.1)
        elif key == "xcb":                                      # XCB: McDonald's, 7-Eleven and the canteen's stalls
            box(x, z, b["w"], b["d"], b["h"], col, roof=roof, **kw)
            self.build_xcb()
        elif key == "dorm":                                      # Hsin Dorm (nthu/hsin.py, hsin.py)
            build_hsin(self)
        elif key == "service1":                                  # Service Center 1 (nthu/service1.py, service1.py)
            build_service1(self)
        elif key == "cs":                                        # EECS (nthu/eecs.py, eecs.py)
            build_eecs(self)
        elif key == "fengyun":                                   # Feng Yun (nthu/fengyun.py, fengyun.py)
            build_fengyun(self)
        elif key == "grass":                                     # the Sports Field (nthu/sportsfield.py)
            self.build_sports_field()
        elif key == "security":                                  # the guard house by the Main Gate: white, a wide
            box(x, z, b["w"], b["d"], b["h"], col, **kw)         # flat canopy over it with a thin grey edge
            box(x, z, b["w"] + 1.6, b["d"] + 1.4, 0.24, hexrgb("#f7f7f4"), y0=b["h"], tcol=hexrgb("#f2f2ee"))
            box(x, z, b["w"] + 1.64, b["d"] + 1.44, 0.05, hexrgb("#9aa0a8"), y0=b["h"] - 0.03)
            px, pz = bl(key, 0.0, b["d"] / 2 + 0.06)
            box(px, pz, 1.6, 0.06, 0.32, hexrgb("#2f5a8a"), y0=b["h"] - 0.55)   # (its sign over the door)
        else:
            box(x, z, b["w"], b["d"], b["h"], col, roof=roof, **kw)

    def build_sports_field(self):
        """The track, the pitch and its lines painted on the ground (in layers just above the lawn), then the stands,
        the goals, the floodlights and the rest as boxes."""
        ch = self._chunks
        for poly, col, layer in SF.GROUND:
            cx, cz = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
            ch.at(cx, cz, "ground").ground(poly, Y_FIELD + 0.006 * layer, f4(hexrgb(col)))
        white = f4(hexrgb(SF.LINE_COL))
        for pts, w in SF.LINES:
            for a, b in zip(pts, pts[1:]):
                ch.at(a[0], a[1], "ground").strip(a, b, w, Y_FIELD + 0.02, white)
        for x, z, w, d, h, y0, col in SF.BOXES:
            self._box(x, z, w, d, h, hexrgb(col), y0=y0)

    # ---------- props ----------
    def build_props(self):
        ch = self._chunks
        trees = []
        for x, z, s, kind, tone in TREES:                        # port of draw_tree, now real 3D shapes
            if kind in ("pink", "green"):
                trees.append((zone_of(x, z), blossom_tree(self, x, z, s, tone, kind == "green")))
                continue
            b = ch.at(x, z)
            th = 1.3 * s
            b.prism(x, z, 0.17 * s, 0.0, th + 0.3 * s, f4((92, 64, 40)), n=6, top=False)
            self.guard.circle(x, z, 0.17 * s, 0.0, th + 0.3 * s)
            if kind == "pine":
                b.cone(x, z, 1.2 * s, th, 3.4 * s, f4((44, 110, 72)), n=9)
                self.guard.cone(x, z, 1.2 * s, th, 3.4 * s)
            else:
                b.blob(x, th + 1.2 * s, z, 1.25 * s, f4(LEAF_TONES[tone]), ry=1.1 * s)
                self.guard.ellipsoid(x, th + 1.2 * s, z, 1.25 * s, 1.1 * s)
        for zn, cards in trees:
            cards.entity(self.zone_roots[zn])
        for x, z in LAMPS:                                       # port of draw_lamp
            self._box(x, z, 0.13, 0.13, 3.4, (70, 72, 80))
            ch.at(x, z, "lamp").blob(x, 3.45, z, 0.26, WHITE)
        for x, z, yaw in BENCHES:                                # port of draw_bench
            sn, cs = math.sin(yaw), math.cos(yaw)
            wood, dark = hexrgb("#9a6a3c"), hexrgb("#3c3c44")
            for side in (-0.7, 0.7):
                self._box(x + side * cs, z - side * sn, 0.12, 0.5, 0.42, dark, yaw=yaw)
            self._box(x, z, 1.8, 0.55, 0.09, wood, y0=0.42, yaw=yaw)
            self._box(x - sn * 0.27, z - cs * 0.27, 1.8, 0.09, 0.5, wood, y0=0.52, yaw=yaw)
        for k in SHELTER:
            self.build_shelter(k)
        for n_rack, (rx, rz) in enumerate(UBIKE_RACKS.values()):    # the Ubike lots: docks with their parked bikes
            yel, dark = hexrgb("#f2c230"), hexrgb("#2a2a30")
            b = ch.at(rx, rz)
            free = (2 * n_rack + 2) % RACK_DOCKS                 # (one free dock - not the same one at every lot)
            for i in range(RACK_DOCKS):                         # (all standing on the painted lot, Y_LOT2 up)
                dx = rx + (i - (RACK_DOCKS - 1) / 2) * DOCK_GAP
                self.ubike_shapes(b, dock_parts(), dx, rz + 0.55, 0.0, Y_LOT2)
                if i != free:                                    # a bike with its front wheel at the dock
                    self.parked_bike(b, dx, rz - 0.35, 0.0, steer=(-0.12, 0.08, 0.15, -0.06, 0.1)[(i + n_rack) % 5])
            self._box(rx - 1.95, rz + 0.45, 0.14, 0.14, 4.4, dark)
            self._box(rx - 1.95, rz + 0.45, 1.5, 0.1, 0.95, yel, y0=3.5)
            self._box(rx - 1.95, rz + 0.52, 1.0, 0.06, 0.25, dark, y0=3.85)
        x, z = KIOSK                                             # port of draw_kiosk
        self._box(x, z, 1.6, 1.6, 2.4, hexrgb("#f1f4ef"))
        self._box(x, z, 2.1, 2.1, 0.16, hexrgb("#2f9d5a"), y0=2.4)
        self._box(x, z - 0.82, 0.8, 0.06, 0.22, hexrgb("#2f9d5a"), y0=1.59)     # (the green cross, above the hatch)
        self._box(x, z - 0.82, 0.22, 0.06, 0.8, hexrgb("#2f9d5a"), y0=1.3)
        self._box(x, z - 0.84, 1.0, 0.06, 0.5, hexrgb("#9cc4e0"), y0=0.7)
        self.build_ambulance()

    @staticmethod
    def ubike_shapes(b, shapes, x, z, head, lift=0.0):
        """Static geometry of nthu3d/ubike.py's parts (a bike or a dock), placed at (x, z) facing `head` (0 = +z),
        lifted by `lift`."""
        cs, sn = math.cos(head), math.sin(head)

        def W(p):                                                # local (x left, y up, z forward) -> world
            return (x + p[0] * cs + p[2] * sn, lift + p[1], z - p[0] * sn + p[2] * cs)
        for part in shapes:
            if part[0] == "tube":
                _k, p, q, w, wb, col = part
                if round_tube(w, wb):
                    b.rod(W(p), W(q), w, wb, f4(col))
                else:
                    b.obox(W(p), W(q), w, wb, f4(col))
            elif part[0] == "flat":
                _k, p, q, w, wb, col = part
                b.obox(W(p), W(q), w, wb, f4(col))
            elif part[0] == "box":
                _k, (bx, bz), w, d, h, y0, yaw, col = part
                c = W((bx, 0.0, bz))
                b.box(c[0], c[2], w, d, h, f4(col), y0=lift + y0, yaw=head + yaw)
            else:                                                # a wheel: a round tyre, thin spokes
                _k, hub, yaw = part
                b.tyre(W(hub), (math.sin(head + yaw), math.cos(head + yaw)), BIKE_R, TYRE_W, f4(UB["tire"]), spokes=f4(UB["spoke"]))

    def parked_bike(self, b, x, z, head, steer=0.0, crank=0.7):
        """A Ubike standing in its dock on the painted lot (the bike of nthu3d/ubike.py, as people ride it), its bars
        turned by steer."""
        self.ubike_shapes(b, ubike_parts(steer, crank), x, z, head, Y_LOT2 + SIT)

    def world_text(self, text, x, y, z, rot, size, col, zones, font=None):
        """Words standing in the world (a sign): one Text on each of the maps `zones`.  rot: which way they face, as
        the rotation_y of the signs in rooms (180: towards -z, 0: towards +z, -90: towards +x, 90: towards -x)."""
        for zn in zones:
            kw = dict(font=font) if font else {}
            t = Text(parent=self.zone_roots[zn], text=text, position=U(x, y, z), origin=(0, 0), scale=size,
                     rotation_y=rot, color=_col(hexrgb(col)), ignore=True, **kw)
            t.setLightOff()

    def build_shelter(self, k):
        """A bus shelter after the old seaside ones of northern Taiwan: a raised tiled floor; white walls (red brick
        below, outside the ends) with windows; an orange tiled roof between stepped white gable ends; the stop's
        name over the open front; inside, a map and photos on the back wall and two wooden benches.  (Everything over
        the open front is higher than the camera's keep-out band, camguard.EYE_BAND: you can step in.)"""
        x, z, flip = SHELTER[k]
        yaw = math.pi if flip else 0.0
        sg = -1.0 if flip else 1.0                                 # (local -> world: +lz is the open front)
        W, F = SHELTER_W, SHELTER_FRONT
        Bk = F - SHELTER_D                                         # the back (local z)
        H, RISE = 2.8, 0.7                                         # the walls; the roof's ridge over its eaves
        white, wood = "#f5f1e8", "#9a6a3c"

        def at(lx, lz):
            return (x + sg * lx, z + sg * lz)

        def bx(lx, lz, w, d, h, col, y0=0.0):                      # a box in the shelter's axes (w along the road)
            px, pz = at(lx, lz)
            self._box(px, pz, w, d, h, hexrgb(col), y0=y0, yaw=yaw)
        mid = (F + Bk) / 2
        bx(0.0, mid, W + 0.3, SHELTER_D, 0.14, "#b8805c")          # the floor: terracotta tiles
        for i in range(1, 10):
            bx(-W / 2 + i * W / 10, mid, 0.025, SHELTER_D, 0.004, "#8a5a40", y0=0.14)
        for i in range(1, 5):
            bx(0.0, Bk + i * SHELTER_D / 5, W + 0.3, 0.025, 0.004, "#8a5a40", y0=0.14)
        bx(0.0, Bk + 0.12, W, 0.24, H, white)                      # the back wall, the ends, the front pillars
        for s in (-1, 1):
            bx(s * (W / 2 - 0.12), mid, 0.24, SHELTER_D, H, white)
            bx(s * (W / 2 - 0.15), F - 0.15, 0.3, 0.3, H, white)
            bx(s * (W / 2 + 0.005), mid + 0.05, 0.03, SHELTER_D - 0.5, 0.85, "#a34e37", y0=0.18)   # red brick
            bx(s * (W / 2 - 0.12), mid + 0.1, 0.27, 0.82, 0.8, "#e6cf7a", y0=1.08)               # side windows
            bx(s * (W / 2 - 0.12), mid + 0.1, 0.28, 0.66, 0.64, "#9ec3d6", y0=1.16)
            bx(s * (W / 2 - 0.62), Bk + 0.12, 0.72, 0.27, 0.82, "#e6cf7a", y0=1.05)               # back windows
            bx(s * (W / 2 - 0.62), Bk + 0.12, 0.56, 0.28, 0.66, "#9ec3d6", y0=1.13)
        bx(0.0, F - 0.15, W, 0.3, H - 2.45, white, y0=2.45)        # the beam over the front, the name board on it
        bx(0.0, F + 0.005, 2.7, 0.03, 0.31, "#6a5a48", y0=2.475)
        bx(0.0, F + 0.02, 2.6, 0.03, 0.25, "#fbf7ea", y0=2.505)
        bx(-1.12, F + 0.04, 0.17, 0.02, 0.17, "#a65fd0", y0=2.545)
        nx, nz = at(0.08, F + 0.05)
        self.world_text(SHELTER_SIGN[k], nx, 2.63, nz, 180 if flip else 0, 6.5, "#2a2a2a", (zone_of(x, z),))
        wi = Bk + 0.25                                             # inside, on the back wall: a map, photos
        bx(0.0, wi, 1.8, 0.024, 1.0, "#6e5238", y0=1.0)
        bx(0.0, wi + 0.012, 1.66, 0.02, 0.86, "#e9e1c6", y0=1.07)
        for lx, w_, h_, y_ in ((0.04, 0.24, 0.46, 1.22), (0.1, 0.14, 0.16, 1.66), (-0.02, 0.12, 0.12, 1.12)):
            bx(lx, wi + 0.024, w_, 0.012, h_, "#5f9e5f", y0=y_)   # (an island)
        tones = ("#4f86c6", "#6aa86a", "#d8b878", "#9cc4e0", "#e07a5a", "#7a9ac8")
        for s in (-1, 1):
            for c in range(2):
                for r in range(3):
                    bx(s * (1.03 + 0.26 * c), wi + 0.01, 0.24, 0.02, 0.2, tones[(c + 2 * r + (s > 0)) % 6], y0=1.12 + 0.27 * r)
            bx(s * 1.1, Bk + 0.49, 1.6, 0.42, 0.06, wood, y0=0.52)     # the benches
            for lx in (-0.65, 0.65):
                bx(s * 1.1 + lx, Bk + 0.49, 0.07, 0.36, 0.38, "#5a3a28", y0=0.14)
        # the roof: a white band over the walls, the tiled slopes (ribs of round tiles, courses across), the ridge,
        # and the white gable ends, stepped like the old ones
        bx(0.0, mid, W + 0.4, SHELTER_D + 0.4, 0.22, white, y0=H)
        base, le, lr, lb = H + 0.22, F + 0.2, Bk + 0.65, Bk - 0.2   # (eave height; front eave, ridge, back eave)
        hw = W / 2 - 0.09
        b = self._chunks.at(x, z)

        def slope_y(lz):
            return base + RISE * ((le - lz) / (le - lr) if lz >= lr else (lz - lb) / (lr - lb))

        def P(lx, y, lz):
            px, pz = at(lx, lz)
            return (px, y, pz)
        tile, rib, course = f4(hexrgb("#c1552a")), f4(hexrgb("#e07238")), f4(hexrgb("#a84a24"))

        def up_face(pts, col):                                     # (lit as it slopes, seen from above)
            (ax, ay, az), (bx_, by_, bz_), (cx_, cy_, cz_) = pts[0], pts[1], pts[2]
            ux, uy, uz, vx, vy, vz = bx_ - ax, by_ - ay, bz_ - az, cx_ - ax, cy_ - ay, cz_ - az
            n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
            ln = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1.0
            s_ = 1.0 if n[1] >= 0 else -1.0
            b.face(pts, col, (s_ * n[0] / ln, s_ * n[1] / ln, s_ * n[2] / ln))
        for z0, z1 in ((le, lr), (lr, lb)):                        # front slope, back slope
            up_face([P(-hw, slope_y(z0), z0), P(hw, slope_y(z0), z0), P(hw, slope_y(z1), z1), P(-hw, slope_y(z1), z1)], tile)
            n_rib = int(round(2 * hw / 0.2))
            for i in range(n_rib):                                 # the ribs: a row of round tiles each
                cx = -hw + (i + 0.5) * 2 * hw / n_rib
                for e0, e1 in ((-0.065, 0.0), (0.0, 0.065)):
                    y0a, y1a = (0.004, 0.055) if e0 < 0 else (0.055, 0.004)
                    up_face([P(cx + e0, slope_y(z0) + y0a, z0), P(cx + e1, slope_y(z0) + y1a, z0),
                             P(cx + e1, slope_y(z1) + y1a, z1), P(cx + e0, slope_y(z1) + y0a, z1)], rib)
            steps = max(2, int(abs(z0 - z1) / 0.3))
            for j in range(1, steps):                              # the courses across
                c0 = z0 + (z1 - z0) * j / steps
                c1 = c0 + (0.035 if z1 > z0 else -0.035)
                up_face([P(-hw, slope_y(c0) + 0.006, c0), P(hw, slope_y(c0) + 0.006, c0),
                         P(hw, slope_y(c1) + 0.006, c1), P(-hw, slope_y(c1) + 0.006, c1)], course)
        bx(0.0, lr, 2 * hw, 0.22, 0.14, "#b2481e", y0=base + RISE - 0.06)
        zs = F - 0.75                                              # (where the gable ends step up)
        for s in (-1, 1):
            gx = s * (W / 2 + 0.04)
            bx(gx, (le + zs) / 2, 0.26, le - zs, slope_y(zs) + 0.16 - H, white, y0=H)
            bx(gx, (zs + lb) / 2, 0.26, zs - lb, base + RISE + 0.16 - H, white, y0=H)
        px, pz = at(W / 2 + 0.5, F - 0.1)                          # the bus-stop sign on its post
        self._box(px, pz, 0.1, 0.1, 2.9, hexrgb("#4a4f5a"))
        bx(W / 2 + 0.5, F - 0.1, 0.72, 0.08, 0.5, "#2d6fb3", y0=2.35)
        bx(W / 2 + 0.5, F - 0.06, 0.42, 0.08, 0.22, "#f4f4f4", y0=2.49)

    def build_xcb(self):
        """XCB's front, towards the main road: only its name board, over the door (小吃部, "snack bar") - the signs of
        the counters inside (McDonald's, 7-Eleven, the stalls) are over the counters themselves (interiors._interior_xcb)."""
        key = "xcb"
        b = BUILD[key]
        x, z = POS[key]
        flip = bool(b.get("flip"))
        yaw, rot = (math.pi, 180) if flip else (0.0, 0)            # (rot: the words face out of the front)
        fz = b["d"] / 2                                            # (local z of the front wall)
        zones = (zone_of(x, z),)

        def bx(lx, lz, w, d, h, col, y0=0.0):                      # a box in the building's axes (w along the front)
            px, pz = self._bl(key, lx, lz)
            self._box(px, pz, w, d, h, hexrgb(col), y0=y0, yaw=yaw)

        def words(text, lx, y, size, col, font=None):
            px, pz = self._bl(key, lx, fz + 0.15)
            self.world_text(text, px, y, pz, rot, size, col, zones, font)
        bx(0.0, fz + 0.06, 3.8, 0.12, 1.0, "#5a2418", y0=2.55)    # the name board, over the door
        bx(0.0, fz + 0.1, 3.6, 0.04, 0.84, "#7a2e1e", y0=2.63)
        font = cjk_font()
        if font:
            words("小吃部", 0.0, 3.17, 15, "#ffe9b0", font)
            words("XCB", 0.0, 2.8, 8, "#ffe9b0", font)
        else:                                                      # (no Chinese font on this computer)
            words("XCB", 0.0, 3.05, 15, "#ffe9b0")
        self.build_back_door("xcb", "小吃部" if font else "XCB", font)

    def build_back_door(self, key, name, font):
        """The back door of a building (world.BACK_DOOR): the door, a step, an awning, a small name board."""
        x, z = POS[key]
        bx_, bz_ = BACK_DOOR[key]
        s = 1.0 if bz_ > z else -1.0                               # (towards the outside)
        wz = z + s * BUILD[key]["d"] / 2
        box = self._box
        box(bx_, wz + s * 0.02, DOOR_W + 0.24, 0.06, DOOR_H + 0.12, hexrgb("#d8cdb0"))
        box(bx_, wz + s * 0.05, DOOR_W, 0.06, DOOR_H, (70, 46, 34))
        for sx in (-1, 1):                                         # (its glass, lit at night)
            self._chunks.at(bx_, wz, "win_on").face(
                [(bx_ + sx * 0.12, 0.5, wz + s * 0.09), (bx_ + sx * 0.8, 0.5, wz + s * 0.09), (bx_ + sx * 0.8, 2.1, wz + s * 0.09),
                 (bx_ + sx * 0.12, 2.1, wz + s * 0.09)], WHITE, (0.0, 0.0, s))
        box(bx_, wz + s * 0.45, DOOR_W + 0.8, 0.9, 0.06, hexrgb("#b9b3a6"))
        box(bx_, wz + s * 0.5, DOOR_W + 1.0, 1.0, 0.1, hexrgb("#c8742a"), y0=DOOR_H + 0.2)
        box(bx_, wz + s * 0.05, 1.9, 0.1, 0.5, hexrgb("#5a2418"), y0=DOOR_H + 0.36)
        kw = (font,) if font else ()
        self.world_text(name, bx_, DOOR_H + 0.61, wz + s * 0.12, 0 if s > 0 else 180, 9, "#ffe9b0", (zone_of(x, z),), *kw)

    def build_gate(self):
        """The Main Gate, after the real one (world.GATE_*): a tall white pillar with grooves round it and the
        university's name down two of its faces, standing in a flower bed; low grey stone walls along the campus edge
        with a black iron gate for walkers; a second bed by the guard house across the road.  (Built while the
        chunks go to both maps the gate stands between: world.SHARED.)"""
        box = self._box
        px, pz, ps, ph = GATE_PILLAR
        box(px, pz, ps, ps, ph, hexrgb("#f4f2ec"))
        for f in (0.31, 0.63, 0.94):                               # the grooves round it
            box(px, pz, ps + 0.03, ps + 0.03, 0.06, hexrgb("#b9b6ae"), y0=ph * f)
        box(px, pz, ps + 0.24, ps + 0.24, 0.3, hexrgb("#d8d4cc"))
        font, name = cjk_font(), GATE_NAME
        if not font:                                               # (no Chinese font on this computer)
            name = "NTHU"
        text = "\n".join(name)
        zones = SHARED["gate"]
        self.world_text(text, px, ph * 0.48, pz - ps / 2 - 0.03, 180, 15, "#1c1c1c", zones, font)   # towards the road
        self.world_text(text, px + ps / 2 + 0.03, ph * 0.48, pz, -90, 15, "#1c1c1c", zones, font)   # towards the town
        reds = ("#d9362e", "#f08a24", "#e05a8a", "#c8282e", "#f4b43a")
        ch = self._chunks
        for n_bed, (x0, z0, x1, z1) in enumerate(GATE_BEDS):       # flower beds: a stone edge, soil, flowers, shrubs
            cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
            box(cx, cz, x1 - x0, z1 - z0, 0.35, hexrgb("#8c8a84"))
            box(cx, cz, x1 - x0 - 0.2, z1 - z0 - 0.2, 0.03, hexrgb("#4a3a2a"), y0=0.35)
            i = 0
            fz = z0 + 0.3
            while fz < z1 - 0.2:
                fx = x0 + 0.3
                while fx < x1 - 0.2:
                    near_pillar = abs(fx - px) < ps / 2 + 0.2 and abs(fz - pz) < ps / 2 + 0.2
                    if not near_pillar and fx < x1 - 0.75:
                        box(fx, fz, 0.22, 0.22, 0.16, hexrgb(reds[(i * 7 + n_bed) % len(reds)]), y0=0.38)
                    i += 1
                    fx += 0.34
                fz += 0.34
            sx = x1 - 0.42                                         # round shrubs along the wall
            sz = z0 + 0.45
            while sz < z1 - 0.3:
                if not (abs(sx - px) < ps / 2 + 0.45 and abs(sz - pz) < ps / 2 + 0.45):
                    ch.at(sx, sz).blob(sx, 0.78, sz, 0.42, f4(hexrgb("#9cc43a" if int(sz * 3) % 2 else "#7aa83a")), ry=0.38)
                sz += 0.85
        for x0, z0, x1, z1 in GATE_WALLS:                          # the stone walls: joints, a lighter coping
            cx, cz, w, d = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
            box(cx, cz, w, d, 1.1, hexrgb("#5c6068"))
            for y in (0.36, 0.73):
                box(cx, cz, w + 0.02, d + 0.02, 0.03, hexrgb("#474b52"), y0=y)
            box(cx, cz, w + 0.1, d + 0.06, 0.1, hexrgb("#8a8e96"), y0=1.1)
        x0, z0, x1, z1 = GATE_IRON                                 # the black iron gate (closed)
        cx, dark = (x0 + x1) / 2, hexrgb("#26262a")
        for zz in (z0 + 0.1, z1 - 0.1):
            box(cx, zz, 0.2, 0.2, 1.6, dark)
        for y in (0.12, 1.35):
            box(cx, (z0 + z1) / 2, 0.06, z1 - z0 - 0.2, 0.06, dark, y0=y)
        zz = z0 + 0.3
        while zz < z1 - 0.2:
            box(cx, zz, 0.04, 0.04, 1.3, dark, y0=0.1)
            zz += 0.15

    def build_ambulance(self):
        """Port of draw_ambulance; its flashing light bar is a separate little mesh (see build_dynamic)."""
        x, z, _w, _ln = AMBULANCE
        yaw = math.pi

        def at(lx, lz):
            return (x - lx, z - lz)
        white, dark, red = (240, 242, 246), (30, 30, 34), (214, 48, 48)
        for sx in (-1.0, 1.0):
            for lz in (-1.4, 1.4):
                px, pz = at(sx, lz)
                self._box(px, pz, 0.3, 0.85, 0.85, dark, yaw=yaw)
        px, pz = at(0.0, -0.7)
        self._box(px, pz, 2.2, 3.2, 1.9, white, y0=0.5, yaw=yaw)
        px, pz = at(0.0, 1.55)
        self._box(px, pz, 2.1, 1.7, 1.35, white, y0=0.5, yaw=yaw)
        px, pz = at(0.0, 2.42)
        self._box(px, pz, 1.8, 0.06, 0.6, (110, 160, 200), y0=1.2, yaw=yaw)
        for sx in (-1.12, 1.12):
            px, pz = at(sx, -0.7)
            self._box(px, pz, 0.05, 3.0, 0.3, red, y0=1.0, yaw=yaw)
            self._box(px, pz, 0.05, 0.28, 1.0, red, y0=1.0, yaw=yaw)

    # ---------- traffic lights: poles and heads are static; the lamps of a map are one mesh whose colours change ----------
    def build_signals(self):
        statics = {zn: MeshBuilder() for zn in ZONES_ALL}
        lampss = {zn: MeshBuilder() for zn in ZONES_ALL}
        self.sig_heads = []
        g = self.guard
        for i, sg in enumerate(SIGNALS):
            zn = zone_of(*sg["c"])
            static, lamps = statics[zn], lampss[zn]

            def lamp(x, y, z, r, fx, fz, col, lamps=lamps):      # -> index of its first vertex in the lamps mesh
                k = len(lamps)
                lamps.vdisc(x, y, z, r, fx, fz, f4(col))
                return k
            (cx, cz), (rx, rz), (ax, az) = sg["c"], sg["r"], sg["a"]
            for side in (-1, 1):
                if (sg["node"], sg["arm"], side) in SIG_POLES_SKIP:      # (it would close a narrow sidewalk)
                    continue
                px = cx + rx * SIG_POLE_BACK + ax * side * SIG_POLE_OUT      # (= nthu.world.SIG_POLES)
                pz = cz + rz * SIG_POLE_BACK + az * side * SIG_POLE_OUT
                g.box(static.box(px, pz, 0.14, 0.14, 3.75, f4((78, 82, 92))), 0.0, 3.75)   # (poles were never solid)
                fx, fz = (rx, rz) if side < 0 else (-rx, -rz)          # the driver head faces the approaching cars
                hw, hd = (0.3, 0.42) if abs(fx) > 0.5 else (0.42, 0.3)
                hx, hz = px + fx * 0.2, pz + fz * 0.2
                static.box(hx, hz, hw, hd, 1.15, f4((36, 38, 44)), y0=2.62)
                veh = {}
                for y, st in ((3.5, "R"), (3.2, "A"), (2.9, "G")):
                    veh[st] = lamp(hx + fx * 0.17, y, hz + fz * 0.17, 0.11, fx, fz, _off(VEH_COL[st]))
                ax_, az_ = (ax, az) if side < 0 else (-ax, -az)         # the walker head faces across the road
                qx, qz = px + ax_ * 0.14, pz + az_ * 0.14
                if abs(ax_) > 0.5:
                    g.box(static.box(qx, qz, 0.28, 0.4, 0.55, f4((36, 38, 44)), y0=1.8), 1.8, 2.35)
                else:
                    g.box(static.box(qx, qz, 0.4, 0.28, 0.55, f4((36, 38, 44)), y0=1.8), 1.8, 2.35)
                fc = (qx + ax_ * 0.15, qz + az_ * 0.15)
                ped = {}
                for y, st in ((2.19, "S"), (1.95, "W")):
                    ped[st] = lamp(fc[0], y, fc[1], 0.075, ax_, az_, _off(PED_COL[st]))
                self.sig_heads.append(dict(i=i, zn=zn, veh=veh, ped=ped, last=(None, None)))
        self._sig_vdata = {}
        for zn in ZONES_ALL:
            statics[zn].entity(self.zone_roots[zn], world_shader, name="signals")
            e = lampss[zn].entity(self.zone_roots[zn], world_shader, emissive=True, shadows=False, name="signal_lamps",
                                  static=False)
            if e is not None:
                self._sig_vdata[zn] = e.model.geomNode.modifyGeom(0).modifyVertexData()

    def _paint_lamp(self, zn, first, col):
        """Recolour one lamp disc (10 vertices) straight in the vertex data of its map's lamps - no mesh rebuild."""
        w = GeomVertexWriter(self._sig_vdata[zn], "color")
        w.setRow(first)
        r, g, b, a = f4(col)
        for _ in range(_DISC_N):
            w.setData4f(r, g, b, a)

    def build_dynamic(self):
        bar = MeshBuilder()                                      # the ambulance's light bar
        x, z, _w, _ln = AMBULANCE
        bar.box(x, z - 0.9, 1.6, 0.35, 0.18, WHITE, y0=2.4)
        self.amb_bar = bar.entity(self.zone_roots[zone_of(x, z)], world_shader, emissive=True, shadows=False, name="ambulance_bar")
        self.ripples = []                                        # rings spreading on the lake
        n = 40
        ring = []
        for i in range(n + 1):
            p = U(math.cos(i * 2 * math.pi / n) * LAKE_R[0], 0.0, math.sin(i * 2 * math.pi / n) * LAKE_R[1])
            ring.append(p)
        for r_ in (0.35, 0.62, 0.85):
            e = Entity(parent=self.zone_roots[zone_of(*LAKE_C)], model=Mesh(vertices=list(ring), mode="line", thickness=1.5),
                       shader=unlit_shader, position=U(LAKE_C[0], 0.075, LAKE_C[1]), name="ripple", ignore=True)
            e.hide(0b0001)
            self.ripples.append((r_, e))

    # ================= per frame =================
    def update_world(self, dt):
        t = self.clock_t
        night = self.night
        b = self.bright
        cols = dict(
            win_on=(255, 226, 150) if night else self.win_day,
            win_off=(36, 44, 66) if night else self.win_day,
            lamp=(255, 240, 190) if night else (int(230 * b * 0.9), int(230 * b * 0.9), int(220 * b * 0.9)),
        )
        for layer, c in cols.items():
            if self._world_cols.get(layer) != c:
                self._world_cols[layer] = c
                for e in self.layer_ents.get(layer, ()):
                    e.color = _col(c)
        self.amb_bar.color = _col((230, 40, 40) if int(t * 3.0) % 2 else (50, 100, 230))
        blink = int(t * 3.0) % 2 == 0
        states = {}
        for h in self.sig_heads:                                 # traffic lights: recolour only the lamps that change
            if h["zn"] != self.map_zone:                         # (on the map you are on: the others catch up when shown)
                continue
            i, zn = h["i"], h["zn"]
            if i not in states:
                states[i] = sig_state(i, t)
            veh, ped, _left = states[i]
            pst = "S" if (ped == "S" or (ped == "F" and blink)) else ("W" if ped == "W" else None)
            old_veh, old_pst = h["last"]
            if old_veh != veh:
                if old_veh:
                    self._paint_lamp(zn, h["veh"][old_veh], _off(VEH_COL[old_veh]))
                self._paint_lamp(zn, h["veh"][veh], VEH_COL[veh])
            if old_pst != pst:
                if old_pst:
                    self._paint_lamp(zn, h["ped"][old_pst], _off(PED_COL[old_pst]))
                if pst:
                    self._paint_lamp(zn, h["ped"][pst], PED_COL[pst])
            h["last"] = (veh, pst)
        rc = _col((int(150 * b), int(200 * b), int(240 * b)))
        for r_, e in self.ripples:
            ph = (t * 0.25 + r_) % 1.0
            rr = 0.25 + 0.7 * ph
            e.scale = (rr, 1.0, rr)
            e.color = Color(rc[0], rc[1], rc[2], 1.0 - ph)

    def update_lamps(self):
        """The street lamps of the map you are on, for the world shader: which ones light what."""
        tex, org = self._lamp_maps[self.map_zone]
        self.world_root.set_shader_input("lamp_map", tex)
        self.world_root.set_shader_input("lamp_org", Vec2(*org))

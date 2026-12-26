"""The map (port of UiMixin.draw_minimap): small in the top right corner, full-size with Tab.

It shows the map you are on (campus, outside the campus or Nanda: the world is three separate maps), fitted into the
frame.  The ground of each map (its area, roads, the bus route, the lake) is one mesh in world metres, scaled into the frame;
the marks (Ubike lots, bus stops, buses and bikes, dogs, friends, you) keep their pixel size and are moved every
frame.  The buildings are 7 px squares on the small map; on the big map they have their real footprint (at least
MARK_MIN px) and a name beside them.  Point at a building square (or its name) to see how far it is; click it and
the way there is drawn on both maps (self.nav) - you walk there yourself, the line shortens as you go and goes
away when you arrive (or when you click the same place again).
"""

import math

from ursina import Entity, Mesh, Text, camera, color

from nthu import hsin as HS
from nthu import lake as LK
from nthu import sportsfield as SF
from nthu.bus import BUS_OUT
from nthu.data import KUNMING_NAME, LOC, ZONE_NAMES
from nthu.friends3d import TIER_COL
from nthu.helpers import door_state, lname
from nthu.i18n import tr
from nthu.interact import bench_exit
from nthu.paths import find_path, path_len
from nthu.social import FRIEND_ORDER, friend_loc
from nthu.world import (
    BRICK_WAYS, BUILD, CARR, clip_rect, KUNMING_C, KUNMING_R, LAKE_C, LAKE_R, PLACE_ZONE, POS, SHELTER, stop_stand, UBIKE_RACKS, zone_of,
    ZONE_BOUNDS, ZONE_COL, ZONE_RECTS, ZONE_STOP, ZONES_ALL,
)

from .ui import FL, FS, NAV_COL, PX, Box, Pill, ShadowText, _c, en
from .util import hexrgb, mix

MARK_S = 7                    # building square on the small map (px)
MARK_MIN = 12                 # the smallest building on the big map (px)
LABEL_S = 0.7                 # the building names on the big map (~12.5 px)
LABEL_COL = (235, 240, 250)
RACK_COL = (242, 194, 48)     # a Ubike lot (the yellow mark) - and, on the big map, the word "Ubike" beside it
NAV_DONE = 3.5                # metres from the spot in front of the door: you have arrived
NAV_OFF = 7.0                 # metres away from the line: a new way is found from where you are
QUEST_S = 18                  # the quest mark ("!" in a gold disc, left of a building) on the big map (px) ...
QUEST_SMALL = 0.67            # ... and how much smaller it is on the small map


def _overlap(a, b):
    """Area shared by two rectangles (left, bottom, right, top)."""
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


def _closest(a, b, p):
    """The point of segment a-b nearest to p (all (x, z))."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    ll = dx * dx + dz * dz
    u = 0.0 if ll < 1e-12 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / ll))
    return (a[0] + dx * u, a[1] + dz * u)


def _band_mesh(pts, wid):
    """A polyline (world x, z) as a band `wid` metres wide with round joints, in the map's (x, -z) plane."""
    v, t = [], []
    h = wid / 2
    for a, b in zip(pts, pts[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz)
        if ln < 1e-6:
            continue
        nx, nz = -dz / ln * h, dx / ln * h
        k = len(v)
        v += [(a[0] + nx, -(a[1] + nz), 0), (b[0] + nx, -(b[1] + nz), 0), (b[0] - nx, -(b[1] - nz), 0), (a[0] - nx, -(a[1] - nz), 0)]
        t += [k, k + 1, k + 2, k, k + 2, k + 3]
    for p in pts:                                                # (the joints and both ends: little discs)
        k = len(v)
        v.append((p[0], -p[1], 0))
        v += [(p[0] + math.cos(i * math.pi / 4) * h, -(p[1] + math.sin(i * math.pi / 4) * h), 0) for i in range(8)]
        for i in range(8):
            t += [k, k + 1 + i, k + 1 + (i + 1) % 8]
    return Mesh(vertices=v, triangles=t)


def _clip_seg(a, b, r):
    """The part of segment a-b inside rectangle r = (x0, z0, x1, z1), or None (Liang-Barsky)."""
    t0, t1 = 0.0, 1.0
    dx, dz = b[0] - a[0], b[1] - a[1]
    for p, q in ((-dx, a[0] - r[0]), (dx, r[2] - a[0]), (-dz, a[1] - r[1]), (dz, r[3] - a[1])):
        if abs(p) < 1e-12:
            if q < 0:
                return None
            continue
        t = q / p
        if p < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 >= t1:
            return None
    return (a[0] + dx * t0, a[1] + dz * t0), (a[0] + dx * t1, a[1] + dz * t1)


def _ground_mesh(zone):
    """One map's painted area, roads, bus route and lake, in metres: (x, -z) so that north is up."""
    v, t, c = [], [], []
    bounds = ZONE_BOUNDS[zone]

    def poly(pts, col, z):
        b = len(v)
        cc = _c(col)
        for x, zz in pts:
            v.append((x, -zz, z))
            c.append(cc)
        for i in range(1, len(pts) - 1):
            t.extend((b, b + i, b + i + 1))

    def rect(r, col, z):
        r = clip_rect(r, bounds)
        if r:
            poly([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])], col, z)
    for zk, r in ZONE_RECTS.items():
        rect(r, mix(hexrgb(ZONE_COL[zk]), (0, 0, 0), 0.45), 0.0)
    for r in CARR:
        rect(r, (112, 114, 124), -0.001)
    for r in BRICK_WAYS:                                         # (the brick paths between Hsin Dorm and XCB)
        rect(r, (150, 104, 92), -0.0012)
    for a, b in zip(BUS_OUT, BUS_OUT[1:]):
        seg = _clip_seg(a, b, bounds)
        if not seg:
            continue
        a, b = seg
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / ln * 0.55, dx / ln * 0.55
        poly([(a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz), (a[0] - nx, a[1] - nz)], (242, 194, 48), -0.002)
    for lc, lr in ((LAKE_C, LAKE_R), (KUNMING_C, KUNMING_R)):          # Cheng Kung Lake, Kun Ming Lake
        if zone_of(*lc) == zone:
            poly([(lc[0] + math.cos(i * math.pi / 16) * lr[0], lc[1] + math.sin(i * math.pi / 16) * lr[1])
                  for i in range(32)], (64, 134, 198), -0.003)
    if zone_of(*LK.ISLE_C) == zone:                                  # Cheng Kung Lake's island, the bridge to it
        (ix, iz), (irx, irz) = LK.ISLE_C, LK.ISLE_R
        poly([(ix + math.cos(i * math.pi / 12) * irx, iz + math.sin(i * math.pi / 12) * irz) for i in range(24)],
             mix(hexrgb(ZONE_COL["gf"]), (0, 0, 0), 0.45), -0.0032)
        rect((LK.BRIDGE[0], LK.BRIDGE_DECK[0] - 0.3, LK.BRIDGE[2], LK.BRIDGE_DECK[1] + 0.3), (150, 112, 80), -0.0034)
    if zone_of(SF.FX, SF.FZ) == zone:                                 # the Sports Field: its track and pitch
        for pts, col, layer in SF.GROUND:
            poly(pts, mix(hexrgb(col), (0, 0, 0), 0.15), -0.003 - 0.0004 * layer)
    return Mesh(vertices=v, triangles=t, colors=c)


class MapMixin:
    def make_map(self):
        ui = camera.ui
        self.map_root = Entity(parent=ui, z=-0.3, ignore=True)
        self.map_box = Box(self.map_root, edge=True, z=0.0, radius=4)
        self.map_grounds = {zn: Entity(parent=self.map_root, model=_ground_mesh(zn), z=-0.005, double_sided=True, enabled=False,
                                       ignore=True) for zn in ZONES_ALL}
        self.map_ground = self.map_grounds["GF"]
        self.map_hov = Entity(parent=self.map_root, model="quad", z=-0.01, scale=11 * PX, color=color.white, enabled=False, ignore=True)
        # (the Sports Field on the big map has no square - its track shows there - so the mouse over it gets a white
        # frame, not the white square behind a place's own square that would hide the whole field)
        self.map_hov_frame = [Entity(parent=self.map_root, model="quad", z=-0.0119, color=color.white, enabled=False,
                                     ignore=True) for _ in range(4)]
        self.map_marks, self.map_edges = {}, {}
        places = [k for k in LOC if k in POS]   # (not the shops inside XCB: data.SHOPS - XCB's square is theirs)
        for key in places:
            if key != "lake":
                self.map_edges[key] = Entity(parent=self.map_root, model="quad", z=-0.011, color=color.rgb32(16, 18, 26),
                                             enabled=False, ignore=True)
                self.map_marks[key] = Entity(parent=self.map_root, model="quad", z=-0.0115, scale=MARK_S * PX, ignore=True)
        self.map_wings = []                      # the splayed wings of Hsin Dorm (nthu/hsin.py), on the big map
        for s in (1, -1):
            self.map_wings.append((s, Entity(parent=self.map_root, model="quad", rotation_z=s * math.degrees(HS.ANGLE), enabled=False,
                                             color=color.rgb32(16, 18, 26), ignore=True),
                                   Entity(parent=self.map_root, model="quad", rotation_z=s * math.degrees(HS.ANGLE), enabled=False,
                                          ignore=True)))
        self.map_labels = {}                     # the names on the big map (the lake too: it has no square)
        for key in places + ["kunming"]:        # (Kun Ming Lake: a name on its water, not a place)
            lab = self.map_labels[key] = ShadowText(self.map_root, LABEL_S, col=LABEL_COL, z=-0.0132)
            lab.set(KUNMING_NAME if key == "kunming" else lname(key), 0.0, 0.0)
            lab.show(False)
        self._map_sz = {}                        # key -> (width, height) of its square, UI units
        self._map_lab = {}                       # key -> its name's rectangle (left, bottom, right, top) on the big map
        self._map_lab_col = {}
        self.map_racks = []
        for _ in UBIKE_RACKS:
            self.map_racks.append((Entity(parent=self.map_root, model="quad", z=-0.012, scale=(9 * PX, 7 * PX),
                                          color=color.rgb32(30, 30, 36), ignore=True),
                                   Entity(parent=self.map_root, model="quad", z=-0.013, scale=(7 * PX, 5 * PX),
                                          color=_c(RACK_COL), ignore=True)))
        self.map_rack_labels = []                # what the yellow marks are: "Ubike" beside each (big map only)
        for _ in UBIKE_RACKS:
            lab = ShadowText(self.map_root, LABEL_S, col=RACK_COL, z=-0.0132)
            lab.set(tr("ubike_tag"), 0.0, 0.0)
            lab.show(False)
            self.map_rack_labels.append(lab)
        self.map_stops = [Entity(parent=self.map_root, model="quad", z=-0.012, scale=5 * PX, color=color.rgb32(80, 140, 235),
                                 ignore=True) for _ in SHELTER]
        self.map_quests = {}                     # place -> its quest mark (made the first time it is needed)
        # the way to the place you clicked: a pink line on a dark band (in metres, like the ground), a pink frame
        # around the place, and "name · metres" under the small map
        self.map_route = [Entity(parent=self.map_root, z=z, color=_c(col), enabled=False, ignore=True)
                          for z, col in ((-0.0078, (24, 14, 30)), (-0.008, NAV_COL))]
        self.map_goal = [Entity(parent=self.map_root, model="quad", z=-0.0118, color=_c(NAV_COL), enabled=False, ignore=True)
                         for _ in range(4)]
        self.nav_pill = Pill(self.map_root, FS, edge=True, dot=True, z=-0.02, radius=8, pad=(10, 4))
        self._nav_drawn = None
        self.map_dots = []                       # buses, bikes, dogs, friends: pooled circles
        self.map_arrow = Entity(parent=self.map_root, z=-0.02, color=color.rgb32(255, 90, 70), double_sided=True, ignore=True)
        self.map_arrow.model = Mesh(vertices=[(0, 8, 0), (-4, -3, 0), (4, -3, 0)], triangles=[(0, 1, 2)])
        self.map_title = Text(parent=self.map_root, text=tr("minimap"), origin=(-0.5, 0.5), z=-0.02, scale=FL,
                              color=color.rgb32(230, 236, 248))
        self.map_hint = Text(parent=self.map_root, text=tr("map_close_hint"), origin=(0.5, 0.5), z=-0.02, scale=FS,
                             color=color.rgb32(190, 198, 214))
        self.map_small = Text(parent=self.map_root, text=tr("minimap"), origin=(-0.5, -0.5), z=-0.02, scale=FS,
                              color=color.rgb32(200, 208, 224))
        for e in (self.map_title, self.map_hint, self.map_small):
            e.ignore = True
        self._map_layout = None
        self._map_m = None

    # ---------- where it is ----------
    def map_rect(self):
        """(left, top, width, height) of the map frame in UI units."""
        if self.show_map:                                        # Tab: the small corner map opens up full-size
            m = 36 * PX
            return (self.L + m, self.T - m, self.hud_r - self.L - 2 * m, 1.0 - 2 * m)
        return (self.hud_r - (214 + 8) * PX, self.T - 34 * PX, 214 * PX, 150 * PX)

    def in_map(self, pos):
        x0, y0, w, h = self.map_rect()
        return x0 <= pos[0] <= x0 + w and y0 - h <= pos[1] <= y0

    def map_pt(self, x, z):
        mx0, my0, sc, bx, bz = self._map_m
        return (mx0 + (x - bx) * sc, my0 - (z - bz) * sc)

    def layout_map(self):
        self.edges()
        zone = self.map_zone
        x0, y0, w, h = self.map_rect()
        bx0, bz0, bx1, bz1 = ZONE_BOUNDS[zone]
        sc = min((w - 10 * PX) / (bx1 - bx0), (h - 10 * PX) / (bz1 - bz0))
        mx0 = x0 + (w - (bx1 - bx0) * sc) / 2                    # the map sits in the middle of the frame
        my0 = y0 - (h - (bz1 - bz0) * sc) / 2
        self._map_m = (mx0, my0, sc, bx0, bz0)
        self.map_box.set(x0 + w / 2, y0 - h / 2, w, h, (14, 18, 26, 190), (120, 130, 160))
        for zn, g in self.map_grounds.items():
            en(g, zn == zone)
        self.map_ground = self.map_grounds[zone]
        self.map_ground.position = (mx0 - bx0 * sc, my0 + bz0 * sc, -0.005)
        self.map_ground.scale = (sc, sc, 1.0)
        full = self.show_map
        self._map_sz = {}
        for key, e in self.map_marks.items():
            if PLACE_ZONE[key] != zone:                          # (a place of another map)
                en(e, False)
                en(self.map_edges[key], False)
                continue
            en(e, not (full and key == "grass"))                 # (the big map shows the Sports Field's track instead)
            p = self.map_pt(*POS[key])
            if full:                                             # the big map: the building's own footprint
                b = BUILD.get(key, {})
                mw, mh = max(b.get("w", 0) * sc, MARK_MIN * PX), max(b.get("d", 0) * sc, MARK_MIN * PX)
            else:
                mw = mh = MARK_S * PX
            self._map_sz[key] = (mw, mh)
            e.position, e.scale = (p[0], p[1], -0.0115), (mw, mh)
            ed = self.map_edges[key]
            ed.position, ed.scale = (p[0], p[1], -0.011), (mw + 3 * PX, mh + 3 * PX)
            en(ed, full and key != "grass")
        for s, ed, e in self.map_wings:
            p = self.map_pt(*HS.W(s * (HS.P0[0] + HS.Q1[0]) / 2, (HS.P0[1] + HS.Q1[1]) / 2))
            mw, mh = HS.WING_L * sc, HS.WING_T * sc
            ed.position, ed.scale = (p[0], p[1], -0.011), (mw + 3 * PX, mh + 3 * PX)
            e.position, e.scale = (p[0], p[1], -0.0115), (mw, mh)
            en(ed, full and zone == "GF")
            en(e, full and zone == "GF")
        for (a, b), (rx, rz) in zip(self.map_racks, UBIKE_RACKS.values()):
            p = self.map_pt(rx, rz)
            a.position, b.position = (p[0], p[1], -0.012), (p[0], p[1], -0.013)
            en(a, zone_of(rx, rz) == zone)
            en(b, zone_of(rx, rz) == zone)
        for e, (sx, sz, _f) in zip(self.map_stops, SHELTER.values()):
            e.position = (*self.map_pt(sx, sz), -0.012)
            en(e, zone_of(sx, sz) == zone)
        self.map_title.text = tr("map_title", zone=ZONE_NAMES[zone])
        self.map_small.text = ZONE_NAMES[zone]
        self.map_title.position = (x0 + 10 * PX, y0 - 8 * PX, -0.02)
        self.map_hint.position = (x0 + w - 10 * PX, y0 - 12 * PX, -0.02)
        self.map_small.position = (x0 + 6 * PX, y0 - h + 4 * PX if full else self.small_name_y(x0 + 6 * PX, y0, h), -0.02)
        self.map_title.enabled = self.map_hint.enabled = full
        self.map_small.enabled = not full
        self._map_lab = self.place_map_labels() if full else {}
        for key, lab in self.map_labels.items():
            lab.show(full and key in self._map_lab)
        if not full:
            for lab in self.map_rack_labels:
                lab.show(False)
        self._map_lab_col = {}
        self._nav_drawn = None                                   # (the way: drawn again at this size)

    def small_name_y(self, x, y0, h):
        """The height of the name of the small map (its lower edge): at the bottom left - or at the top left when places
        or their quest marks lie there."""
        w, th, q = self.text_w(ZONE_NAMES[self.map_zone], FS), 0.025 * FS, QUEST_S * QUEST_SMALL * PX
        marks = [(self.map_pt(*POS[k]), mw / 2 + q + PX, max(mh, q) / 2 + 1.5 * PX) for k, (mw, mh) in self._map_sz.items()]
        marks += [(self.map_pt(rx, rz), 5 * PX, 4 * PX) for rx, rz in UBIKE_RACKS.values() if zone_of(rx, rz) == self.map_zone]
        for y in (y0 - h + 4 * PX, y0 - 4 * PX - th):
            if not any(p[0] - left < x + w and p[0] + 5 * PX > x and p[1] - up < y + th and p[1] + up > y for p, left, up in marks):
                return y
        return y0 - h + 4 * PX

    def map_quest_mark(self, key):
        """The quest mark of a place on the map - "!" in a gold disc, as over its name tag in the world."""
        m = self.map_quests.get(key)
        if m is None:
            m = self.map_quests[key] = Entity(parent=self.map_root, z=-0.0136, ignore=True)
            Entity(parent=m, model="circle", scale=QUEST_S * PX, color=color.rgb32(120, 80, 0), ignore=True)
            Entity(parent=m, model="circle", scale=(QUEST_S - 4) * PX, color=color.rgb32(255, 214, 60), z=-0.001,
                   ignore=True)
            Text(parent=m, text="!", origin=(0, 0), scale=FS, color=color.rgb32(90, 50, 0), z=-0.002).ignore = True
        return m

    def draw_map_quests(self):
        """A quest mark left of every place of this map where your next quest can be done (the places whose name tag
        has one: UiMixin.quest_targets) - and left of this map's bus stop when one of them is on another map; it bobs
        a little, like the one over the name tag."""
        spots = {key: (POS[key], self._map_sz[key][0]) for key in self.quest_targets() if key in self._map_sz}
        stop = self.quest_stop()
        if stop:                                                 # (its blue square - or the GuangFu Campus stop's own square)
            spots["stop_" + stop] = (SHELTER[stop][:2], self._map_sz.get(stop, (5 * PX,))[0])
        k = 1.0 if self.show_map else QUEST_SMALL
        r = QUEST_S * PX * k / 2
        bob = 1.5 * PX * math.sin(self.clock_t * 5.0)
        for key in set(spots) | set(self.map_quests):
            m = self.map_quest_mark(key) if key in spots else self.map_quests[key]
            en(m, key in spots)
            if key in spots:
                (x, z), mw = spots[key]
                cx, cy = self.map_pt(x, z)
                m.position, m.scale = (cx - mw / 2 - r - PX, cy + bob, -0.0136), k

    def place_map_labels(self):
        """Put every name next to its building where it covers no other square, name, Ubike lot or bus stop:
        below, above, right, left, then the corners; when nothing is free, where it covers the least.  The longest
        names are placed first; then the word "Ubike" beside every Ubike lot, the same way.  Returns key -> the name's
        rectangle (the buildings' names: pointing at one points at its building)."""
        x0, y0, w, h = self.map_rect()
        frame = (x0 + 4 * PX, y0 - h + 4 * PX, x0 + w - 4 * PX, y0 - 4 * PX)
        g = 2 * PX                                               # between a square and its name
        obst = []                                                # (owner key, rectangle)
        for key, (mw, mh) in self._map_sz.items():
            cx, cy = self.map_pt(*POS[key])
            obst.append((key, (cx - mw / 2 - PX, cy - mh / 2 - PX, cx + mw / 2 + PX, cy + mh / 2 + PX)))
        for e in [a for a, _b in self.map_racks] + self.map_stops:
            if e.enabled:                                        # (the lots and stops of this map)
                obst.append((None, (e.x - e.scale_x / 2, e.y - e.scale_y / 2, e.x + e.scale_x / 2, e.y + e.scale_y / 2)))
        for t, ox in ((self.map_title, 0.0), (self.map_hint, -1.0)):  # (the two texts in the top corners)
            tw = t.width * t.scale_x
            obst.append((None, (t.x + ox * tw, t.y - t.size * t.scale_y * 1.4, t.x + (ox + 1.0) * tw, t.y)))
        sizes = {}
        for key, lab in self.map_labels.items():
            sizes[key] = (lab.tx.width * lab.tx.scale_x, lab.tx.size * lab.tx.scale_y)
        rects = {}
        for key, lc in (("lake", LAKE_C), ("kunming", KUNMING_C)):
            if zone_of(*lc) == self.map_zone:
                lx, ly = self.map_pt(*lc)                        # the lakes' names sit on the water
                tw, th = sizes[key]
                rects[key] = (lx - tw / 2, ly - th / 2, lx + tw / 2, ly + th / 2)
                obst.append((key, rects[key]))
        def spot(key, cx, cy, mw, mh, tw, th, first=(), last=()):
            """The best rectangle for a text tw x th beside a mark mw x mh centred at (cx, cy); it is then in the way."""
            below, above = cy - mh / 2 - g - th / 2, cy + mh / 2 + g + th / 2
            left_al, right_al = cx - mw / 2 + tw / 2, cx + mw / 2 - tw / 2
            cands = list(first) + [(cx, below), (cx, above), (cx + mw / 2 + g + tw / 2, cy), (cx - mw / 2 - g - tw / 2, cy),
                                   (left_al, below), (right_al, below), (left_al, above), (right_al, above)] + list(last)
            best = None
            for px, py in cands:
                r = (px - tw / 2, py - th / 2, px + tw / 2, py + th / 2)
                inside = frame[0] <= r[0] and r[2] <= frame[2] and frame[1] <= r[1] and r[3] <= frame[3]
                out = 0.0 if inside else 1.0 - _overlap(r, frame) / max(tw * th, 1e-9)   # (out of the frame: worst)
                cost = out + sum(_overlap(r, o) for k, o in obst if k != key)
                if best is None or cost < best[0]:
                    best = (cost, r)
                if cost <= 0.0:
                    break
            r = best[1]
            obst.append((key, (r[0] - 8 * PX, r[1] - PX, r[2] + 8 * PX, r[3] + PX)))   # (a little space between names)
            return r

        for key in sorted(self._map_sz, key=lambda k: -sizes[k][0]):
            mw, mh = self._map_sz[key]
            cx, cy = self.map_pt(*POS[key])
            tw, th = sizes[key]
            first, last = [], []
            if key == "grass":
                first = [(cx, cy)]                               # the Sports Field: its name on the pitch
            elif tw <= mw - 6 * PX and th <= mh - 4 * PX:
                last = [(cx, cy)]                                # a big square with no room around it: the name inside
            rects[key] = spot(key, cx, cy, mw, mh, tw, th, first, last)
        for key, r in rects.items():
            self.map_labels[key].set(KUNMING_NAME if key == "kunming" else lname(key), (r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
        for i, (lab, (mark, _y)) in enumerate(zip(self.map_rack_labels, self.map_racks)):
            lab.show(mark.enabled)                               # "Ubike" beside the lots of this map
            if mark.enabled:
                tw, th = lab.tx.width * lab.tx.scale_x, lab.tx.size * lab.tx.scale_y
                r = spot(("rack", i), mark.x, mark.y, mark.scale_x, mark.scale_y, tw, th)
                lab.set(lab.text, (r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
        return rects

    def map_hover(self, pos):
        if not self.in_map(pos) or self._map_m is None:
            return None
        best = None
        pad = PX if self.show_map else 0.0
        for key in self._map_sz:                                 # (the places of this map)
            p = self.map_pt(*POS[key])
            mw, mh = self._map_sz.get(key, (MARK_S * PX, MARK_S * PX))
            hw, hh = (mw / 2 + pad, mh / 2 + pad) if self.show_map else (7.5 * PX, 7.5 * PX)
            dx, dy = abs(p[0] - pos[0]), abs(p[1] - pos[1])
            if dx <= hw and dy <= hh:
                d = max(dx - hw, dy - hh)                        # (the deeper inside, the better)
                if best is None or d < best[0]:
                    best = (d, key)
        if best is None and self.show_map:                       # pointing at a building's name
            for key, r in self._map_lab.items():
                if key in self.map_marks and r[0] - PX <= pos[0] <= r[2] + PX and r[1] - PX <= pos[1] <= r[3] + PX:
                    return key
        return best[1] if best else None

    # ---------- the way to a place (a click on the map) ----------
    def nav_here(self):
        """Where your walk starts: where you stand, or in front of the door of the building you are in (on a bench:
        where you stand when you get up - the seat is inside the bench, no way leads out of it)."""
        if self.inside:
            return self.arrival_spot(self.inside)
        if isinstance(self.seated, int):
            return bench_exit(self.seated)
        return (float(self.walk_pos[0]), float(self.walk_pos[1]))

    def nav_bus_stop(self, key):
        """None when `key` is on the map you are on; else the bus stop of your map (the way there goes by bus: you
        cannot walk from one map to another)."""
        here = zone_of(*self.nav_here())
        return None if PLACE_ZONE[key] == here else ZONE_STOP[here]

    def nav_blocked(self, key):
        """Why there is no way there now, or None.  (Typhoon: no buses, so no way into another area.)"""
        if self.typhoon and self.nav_bus_stop(key):
            return tr("t_typhoon_nobus", zone=ZONE_NAMES[PLACE_ZONE[key]])
        return None

    def nav_estimate(self, key):
        """About how many metres it is on foot (for the tooltip: the straight line and a quarter, in tens)."""
        a, b = self.nav_here(), self.arrival_spot(key)
        return max(10, int(round(1.25 * math.hypot(a[0] - b[0], a[1] - b[1]) / 10.0)) * 10)

    def nav_hint(self, key):
        """The tooltip's line about the way to a place."""
        stop = self.nav_bus_stop(key)
        if stop:
            return tr("tt_nav_bus", zone=ZONE_NAMES[PLACE_ZONE[key]], stop=tr("stop_" + stop))
        return tr("tt_nav", m=self.nav_estimate(key))

    def nav_arrived(self, key):
        if self.inside:
            return self.inside == key
        if self.nav_bus_stop(key):                               # (still in another area: the bus first)
            return False
        a, b = self.nav_here(), self.arrival_spot(key)
        return math.hypot(a[0] - b[0], a[1] - b[1]) < NAV_DONE

    def set_nav(self, key):
        """A click on a place (on the map, or the building itself): draw the way there (clicking the same place
        again takes it away)."""
        if self.nav and self.nav["key"] == key:
            self.nav = None
            self.tip(tr("nav_off"))
            return
        why = self.nav_blocked(key)
        if why:
            self.tip(why)
            return
        if self.nav_arrived(key):
            self.tip(tr("nav_here", name=lname(key)))
            return
        self.nav = dict(key=key)
        self.nav_route()
        stop = self.nav["stop"]
        if stop:
            self.tip(tr("nav_bus", name=lname(key), zone=ZONE_NAMES[PLACE_ZONE[key]], stop=tr("stop_" + stop)), 5.0)
        else:
            self.tip(tr("nav_set", name=lname(key)))

    def show_way(self, key):
        """The way to a place asked for outside the map (the friends list's "Find", an invitation to the Church):
        as a click on it, but a way already drawn stays."""
        if not (self.nav and self.nav["key"] == key):
            self.set_nav(key)

    def nav_route(self):
        """A new way from where you are (on a Ubike: the cycling way, on the roads): to the place itself, or - when it
        is in another area of the map - to the bus stop of yours."""
        n = self.nav
        n["stop"] = self.nav_bus_stop(n["key"])
        n["goal"] = stop_stand(n["stop"]) if n["stop"] else self.arrival_spot(n["key"])
        n["pts"] = list(find_path(self.nav_here(), n["goal"], "bike" if self.biking else "walk"))
        n["i"], n["t"], n["bike"] = 0, self.clock_t, bool(self.biking)

    def update_nav(self):
        """Every frame: arrived?  Off the way?  What is left of it (n["rest"], n["left"] metres)."""
        n = self.nav
        if n is None or self.anim or self.act:
            return
        key = n["key"]
        if self.nav_arrived(key):
            self.nav = None
            self.tip(tr("nav_done", name=lname(key)))
            return
        here = self.nav_here()
        if n["stop"] != self.nav_bus_stop(key):                  # the bus took you to another area: on from its stop
            self.nav_route()
        if n["stop"] and self.typhoon:                           # (a typhoon day: no buses, no way there)
            self.nav = None
            self.tip(tr("t_typhoon_nobus", zone=ZONE_NAMES[PLACE_ZONE[key]]))
            return
        if n["bike"] != bool(self.biking):                       # got on / off a Ubike: walkers and riders go differently
            self.nav_route()
        pts = n["pts"]
        best = None                                              # (metres off the way, segment, nearest point on it)
        for j in range(n["i"], len(pts) - 1):
            q = _closest(pts[j], pts[j + 1], here)
            d = math.hypot(q[0] - here[0], q[1] - here[1])
            if best is None or d < best[0] - 1e-6:
                best = (d, j, q)
        if best is None or (best[0] > NAV_OFF and self.clock_t - n["t"] > 1.0):
            self.nav_route()                                     # (at most once a second: finding a way takes a moment)
            pts, best = n["pts"], (0.0, 0, n["pts"][0])
        n["i"] = best[1]
        rest = [here] + pts[best[1] + 1:]
        n["rest"], n["left"] = rest, path_len(rest)

    def draw_nav(self):
        """The way on the map, the frame around the place and the "name · metres" box."""
        n = self.nav
        rest = n.get("rest") if n else None
        on = bool(rest) and len(rest) >= 2
        line = on and zone_of(*rest[0]) == self.map_zone         # (on the bus to another map: only the box)
        key = (n["stop"] or n["key"]) if on else None            # the place framed: the bus stop when it is on another map
        sc = self._map_m[2]
        if key in self._map_sz:
            (cx, cy), (mw, mh) = self.map_pt(*POS[key]), self._map_sz[key]
        elif key == "lake" and zone_of(*LAKE_C) == self.map_zone:  # (the lake: its water)
            (cx, cy), (mw, mh) = self.map_pt(*LAKE_C), (2 * LAKE_R[0] * sc, 2 * LAKE_R[1] * sc)
        else:
            key = None
        for e in self.map_route:
            en(e, line)
        for e in self.map_goal:
            en(e, line and key is not None)
        self.nav_pill.show(on)
        if not on:
            self._nav_drawn = None
            return
        big = self.show_map
        drawn = (n["key"], key, line, tuple((round(x * 2), round(z * 2)) for x, z in rest))   # (drawn again every half metre)
        if line and drawn != self._nav_drawn:
            self._nav_drawn = drawn
            gp = self.map_ground.position
            for e, wpx in zip(self.map_route, (7.0, 4.0) if big else (4.5, 2.5)):
                e.model = _band_mesh(rest, wpx * PX / sc)
                e.double_sided = True
                e.position, e.scale = (gp[0], gp[1], e.z), (sc, sc, 1.0)
            if key is not None:
                g, th = (3 * PX, 2 * PX) if big else (2 * PX, 1.5 * PX)
                hw, hh = mw / 2 + g + th / 2, mh / 2 + g + th / 2
                for e, (x, y, sx, sy) in zip(self.map_goal, ((cx, cy + hh, 2 * hw + th, th), (cx, cy - hh, 2 * hw + th, th),
                                                             (cx - hw, cy, th, 2 * hh), (cx + hw, cy, th, 2 * hh))):
                    e.position, e.scale = (x, y, e.z), (sx, sy)
        a = 0.55 + 0.45 * math.sin(self.clock_t * 5.0)           # (the frame blinks)
        for e in self.map_goal:
            e.color = _c(NAV_COL, int(255 * a))
        left = n["left"]
        m = int(left) if left < 50 else int(round(left / 5.0)) * 5
        p = self.nav_pill
        if not n["stop"]:
            text = tr("nav_pill", name=lname(n["key"]), m=m)
        elif left < NAV_DONE:                                    # at the bus stop of your area
            text = tr("nav_pill_board", name=lname(n["key"]))
        else:
            text = tr("nav_pill_bus", name=lname(n["key"]), stop=tr("stop_" + n["stop"]), m=m)
        p.set(self, text, (14, 16, 24, 220), NAV_COL, (255, 255, 255), NAV_COL)
        x0, y0, w, h = self.map_rect()
        if big:                                                  # bottom left corner of the big map
            p.place(x0 + 10 * PX + p.w / 2, y0 - h + 10 * PX + p.h / 2)
        else:                                                    # under the small map
            p.place(x0 + w - p.w / 2, y0 - h - 8 * PX - p.h / 2)

    # ---------- every frame ----------
    def update_map(self):
        on = not self.act and not self.pen and not self.ft        # (a scene, penalties, free throws: their own HUD)
        en(self.map_root, on)
        self.update_nav()
        if not on:
            return
        self._map_tick = getattr(self, "_map_tick", 0) + 1
        lay = (self.show_map, round(self.hud_r, 4), round(self.L, 4), self.map_zone)
        if lay != self._map_layout:
            self._map_layout = lay
            self.layout_map()
        self.draw_nav()
        hov = self.hover
        for key in self._map_sz:                                  # (the places of this map)
            e = self.map_marks[key]
            here = key == self.loc
            closed = door_state(key, self.hour) is False         # (XCB: open while its 7-Eleven is)
            col = (255, 224, 90) if here else hexrgb(LOC[key][3])
            if closed:
                col = mix(col, (40, 40, 48), 0.55)
            if getattr(e, "_col", None) != col:
                e._col = col
                e.color = _c(col)
                if key == "dorm":
                    for _s, _ed, wing in self.map_wings:
                        wing.color = _c(col)
            if self.show_map:                                     # the name: yellow where you are, grey when closed
                lc = (255, 224, 90) if here else ((172, 178, 190) if closed else LABEL_COL)
                if self._map_lab_col.get(key) != lc:
                    self._map_lab_col[key] = lc
                    lab = self.map_labels[key]
                    lab.set(lab.text, lab.tx.x, lab.tx.y, lc)
        self.draw_map_quests()
        self.draw_admin_names()
        frame = hov in self._map_sz and self.show_map and hov == "grass"
        if hov in self._map_sz:
            mw, mh = self._map_sz[hov]
            ring = (6 if self.show_map else 4) * PX
            cx, cy = self.map_pt(*POS[hov])
            if frame:
                th = 2 * PX
                hw, hh = mw / 2 + th, mh / 2 + th
                for e, (x, y, sx, sy) in zip(self.map_hov_frame, ((cx, cy + hh, 2 * hw + th, th), (cx, cy - hh, 2 * hw + th, th),
                                                                  (cx - hw, cy, th, 2 * hh), (cx + hw, cy, th, 2 * hh))):
                    e.position, e.scale = (x, y, e.z), (sx, sy)
            else:
                self.map_hov.position = (cx, cy, -0.01)
                self.map_hov.scale = (mw + ring, mh + ring)
        en(self.map_hov, hov in self._map_sz and not frame)
        for e in self.map_hov_frame:
            en(e, frame)
        if self._map_tick % 3 and not self.show_map:
            return                                               # (the small map's dots move 20 times a second)
        dots = []                                                 # (x, z, diameter px, colour, edge colour)
        zone = self.map_zone                                      # (only what is on this map)
        for v in self.vehicles:
            if zone_of(v["x"], v["z"]) != zone:
                continue
            if v["kind"] == "bus":
                dots.append((v["x"], v["z"], 6, (235, 70, 50), None))
            else:
                dots.append((v["x"], v["z"], 2.5, (90, 220, 255), None))
        if self.weather != "typhoon":
            for dg in self.dogs:
                if zone_of(dg["x"], dg["z"]) == zone:
                    dots.append((dg["x"], dg["z"], 4, (240, 150, 60), None))
        if 3 in self.done or self.admin_friends:                  # with a Taiwanese phone number you see your friends (admin: always)
            n_at = {}
            for fid in FRIEND_ORDER:
                loc = friend_loc(fid, self.day, self.hour, self.typhoon) if fid in self.met or self.admin_friends else None
                if loc and PLACE_ZONE.get(loc) == zone:
                    k = n_at[loc] = n_at.get(loc, 0) + 1
                    x, z = POS[loc]
                    sc = self._map_m[2]
                    up = self._map_sz[loc][1] / 2 if self.show_map and loc in self._map_sz else 7 * PX   # (on the top edge)
                    big = self.admin_friends                      # (admin: bigger, with a white edge - easy to see)
                    dots.append((x + (-5 + 5 * k) * PX / sc, z - up / sc, 9 if big else 6, TIER_COL[self.friend_level(fid)],
                                 (255, 255, 255) if big else (20, 20, 26)))
        while len(self.map_dots) < len(dots):
            self.map_dots.append((Entity(parent=self.map_root, model="circle", z=-0.014, ignore=True),
                                  Entity(parent=self.map_root, model="circle", z=-0.015, ignore=True)))
        for i, (edge, dot) in enumerate(self.map_dots):
            if i < len(dots):
                x, z, d, col, ec = dots[i]
                p = self.map_pt(x, z)
                dot.position = (p[0], p[1], -0.015)
                if getattr(dot, "_col", None) != (col, d):
                    dot._col = (col, d)
                    dot.color, dot.scale = _c(col), d * PX
                en(dot, True)
                if ec:
                    edge.position, edge.scale = (p[0], p[1], -0.014), (d + 2) * PX
                    edge.color = _c(ec)
                en(edge, bool(ec))
            else:
                en(dot, False)
                en(edge, False)
        ppos = POS[self.inside] if self.inside else self.pl_pos           # you: a red arrow
        p = self.map_pt(*ppos)
        yaw = self.cam.fyaw
        fx, fy = -math.sin(yaw), math.cos(yaw)                             # (map: north is up)
        rx, ry = fy, -fx
        k = PX

        def pt(a, b):
            return (fx * a * k + rx * b * k, fy * a * k + ry * b * k, 0.0)
        self.map_arrow.model.vertices = [pt(8, 0), pt(-3, -4), pt(-3, 4)]
        self.map_arrow.model.generate()
        self.map_arrow.position = (p[0], p[1], -0.02)

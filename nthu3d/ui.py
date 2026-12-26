"""On-screen UI (port of nthu/ui.py, and of the HUD parts of activities.py and ride.py).

    dialogs        draw_modal: every Sim dialog (intro, actions, quiz, exam, hospital, settings, friends ...)
    prompt, toast  "[E] Press E to ..." and the short messages
    HUD            status line, help lines, crosshair, compass, petting / crossing / travel / bus / scene boxes
    labels         building name tags (click one to see the way there), quest marks, Ubike / kiosk / bus tags, zone names,
                   friend name tags and the words floating over a scene - things of the 3D world, projected
    tooltip        where a click would take you and how (walk / Ubike / bus)
    fx             red flash when knocked over, the black fade of the death screen and GAME OVER
The map (Tab, and the small one in the corner) is in uimap.py, the menu panel (M) in panel.py, the computer game of
your dorm room in arcade.py.

Layout numbers are the pygame ones, in pixels of the 1200 x 720 layout; PX turns them into Ursina UI units
(1 unit = the window height, x from -aspect/2 to +aspect/2).  Text entities are only rebuilt when their text
changes - everything else just moves.
"""

import math

from panda3d.core import Point2, Point3, TextNode
from ursina import Button, Color, Entity, Mesh, Quad, Text, camera, color, destroy, mouse, window

from nthu.config import FARE, STRESS_WARN
from nthu.data import LOC, OPEN_HOURS, SHOPS_IN, STALLS, WEATHER, ZONES
from nthu.friends3d import TIER_COL
from nthu.helpers import day_text, fmt, hours_text, lname, open_state, shop_name, slot_name
from nthu.i18n import KEYS, tr
from nthu.rig import HEIGHT, SIZE
from nthu.social import FRIENDS
from nthu.traffic import sig_state, SIGNALS
from nthu.world import (BUILD, KIOSK, LAKE_R, PLACE_ZONE, place_maps, POS, SHELTER, UBIKE_RACKS, WINGS, zone_of, ZONE_LABEL_IDX,
                        ZONE_LABEL_POS, ZONE_STOP)

from . import fonts
from .people import FRIEND_LOOKS
from .util import hexrgb

PX = 1.0 / 720.0
FRIEND_TAG_Y = {f: HEIGHT * SIZE[lk[0]] - 0.09 for f, lk in FRIEND_LOOKS.items()}   # a friend's name tag, just over the head
FS, FM, FL, FXL, FT = 0.72, 0.82, 1.0, 1.5, 0.70       # the pygame fonts (13, 15, 19, 28 px, tags 12 px bold)
TITLE_S, LINE_S, BTN_S = 1.0, 0.82, 0.78
PANEL_W = 383                                           # the menu panel covers the right 383 px of the layout
STATS_W, STATS_H = 270, 140                             # the stats box in the top left corner
BAR_X, BAR_W = 76, 140                                  # where its stamina / stress bars start, and how long they are
NAV_COL = (255, 84, 200)                                # the way to a place clicked on the map (uimap.py), and its tag


# ---------- line of sight: a tag is shown only when you can see its building ----------
def _occluders():
    """The boxes that hide what is behind them: (key, x0, x1, z0, z1, top).  Not the flat lake and grass, the
    see-through Main Gate or the glass bus shelter; half of a roof counts (it is a hip roof, thinner at the top)."""
    out = []
    for key, b in BUILD.items():
        if key in ("lake", "grass", "busstop", "gate"):
            continue
        x, z = POS[key]
        top = b["h"] + (b["roof"][1] * 0.5 if "roof" in b else 0.0)
        out.append((key, x - b["w"] / 2, x + b["w"] / 2, z - b["d"] / 2, z + b["d"] / 2, top))
        out += [(key, x0, x1, z0, z1, top) for x0, z0, x1, z1 in WINGS.get(key, ())]
    return out


def _sight_pts():
    """The points of every building you may see: the top of its roof, then the corners at the eaves and at half height
    (the lake: its middle and four points on the water)."""
    out = {}
    for key, b in BUILD.items():
        x, z = POS[key]
        if key == "lake":
            rx, rz = LAKE_R
            out[key] = [(x, 0.3, z)] + [(x + sx * rx * 0.7, 0.3, z + sz * rz * 0.7) for sx, sz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            continue
        hw, hd, h = max(b["w"] / 2 - 0.3, 0.1), max(b["d"] / 2 - 0.3, 0.1), max(b["h"], 0.3)
        pts = [(x, h + (b["roof"][1] if "roof" in b else 0.0), z)]
        for y in (h, h * 0.5):
            pts += [(x + sx * hw, y, z + sz * hd) for sx in (-1, 1) for sz in (-1, 1)]
        out[key] = pts
    return out


OCCLUDERS, SIGHT_PTS = _occluders(), _sight_pts()
ON_MAPS = {key: place_maps(key) for key in BUILD}       # (a building on another map is not there: it hides nothing)


def _blocked(ex, ey, ez, tx, ty, tz, skip, zone):
    """Is the line from the eye to the point (game coordinates) cut by a building of map `zone` other than `skip`?"""
    dx, dy, dz = tx - ex, ty - ey, tz - ez
    sx0, sx1, sz0, sz1 = min(ex, tx), max(ex, tx), min(ez, tz), max(ez, tz)
    for key, x0, x1, z0, z1, top in OCCLUDERS:
        if key == skip or x1 < sx0 or x0 > sx1 or z1 < sz0 or z0 > sz1 or (ey > top and ty > top) or zone not in ON_MAPS[key]:
            continue
        if x0 <= ex <= x1 and z0 <= ez <= z1:
            continue                                     # (the eye is in that box: it cannot hide anything)
        t0, t1 = 0.0, 0.999
        for o, d, lo, hi in ((ex, dx, x0, x1), (ey, dy, 0.0, top), (ez, dz, z0, z1)):
            if abs(d) < 1e-9:
                if o < lo or o > hi:
                    t0, t1 = 1.0, 0.0
                    break
                continue
            a, b = (lo - o) / d, (hi - o) / d
            if a > b:
                a, b = b, a
            t0, t1 = max(t0, a), min(t1, b)
            if t0 > t1:
                break
        if t0 <= t1:
            return True
    return False


def _c(rgb, a=255):
    if len(rgb) == 4:
        a = rgb[3]
    return Color(rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0, a / 255.0)


def en(e, on):
    """Show / hide an entity (Ursina's `enabled` costs time even when nothing changes)."""
    if e.enabled != on:
        e.enabled = on


_TRI = None


def tri_model():
    """A small triangle pointing down (the pointer under a name tag)."""
    global _TRI
    if _TRI is None:
        _TRI = Mesh(vertices=[(-0.5, 0, 0), (0.5, 0, 0), (0, -1, 0)], triangles=[(0, 1, 2), (0, 2, 1)])
    return _TRI


class Box:
    """A rounded box (with an optional 2 px coloured edge) whose size changes only when asked."""

    def __init__(self, parent, edge=False, z=0.0, radius=6):
        self.edge = Entity(parent=parent, z=z, ignore=True) if edge else None
        self.bg = Entity(parent=parent, z=z - 0.001, ignore=True)
        self.radius, self.size, self.cols = radius, None, None

    def set(self, x, y, w, h, fill, edge=None):
        """(x, y) = centre in the parent's units."""
        size = (round(w, 4), round(h, 4))
        if size != self.size:
            self.size = size
            r = min(0.5, self.radius * PX / max(h, 1e-6))
            self.bg.model = Quad(radius=r, aspect=w / max(h, 1e-6))
            self.bg.scale = (w, h)
            if self.edge:
                r2 = min(0.5, (self.radius + 2) * PX / (h + 4 * PX))
                self.edge.model = Quad(radius=r2, aspect=(w + 4 * PX) / (h + 4 * PX))
                self.edge.scale = (w + 4 * PX, h + 4 * PX)
            self.cols = None
        if (fill, edge) != self.cols:
            self.cols = (fill, edge)
            self.bg.color = _c(fill)
            if self.edge:
                self.edge.color = _c(edge or fill)
        self.bg.x, self.bg.y = x, y
        if self.edge:
            self.edge.x, self.edge.y = x, y

    def show(self, on):
        self.bg.enabled = on
        if self.edge:
            self.edge.enabled = on


class Pill:
    """A one-line tag: a Box with a text in it, optionally a coloured dot before the text and a pointer below."""

    def __init__(self, parent, scale=FM, edge=False, dot=False, ptr=False, z=0.0, radius=6, pad=(10, 4)):
        self.root = Entity(parent=parent, z=z, enabled=False, ignore=True)
        self.box = Box(self.root, edge, 0.0, radius)
        self.txt = Text(parent=self.root, text="", origin=(0, 0), scale=scale, z=-0.003)
        self.txt.ignore = True
        self.dot = Entity(parent=self.root, model="circle", z=-0.003, enabled=dot, ignore=True) if dot else None
        self.ptr = Entity(parent=self.root, model=tri_model(), z=-0.001, enabled=ptr, ignore=True) if ptr else None
        self.scale, self.pad, self.key, self.w, self.h = scale, pad, None, 0.0, 0.0

    def set(self, ui, text, fill, edge=None, text_col=(255, 255, 255), dot_col=None):
        key = (text, fill, edge, text_col, dot_col)
        if key == self.key:
            return
        if self.key is None or self.key[0] != text:
            self.txt.text = text
        self.key = key
        tw = ui.text_w(text, self.scale)
        dw = 26 * PX if self.dot else 0.0
        self.w = tw + 2 * self.pad[0] * PX + dw
        self.h = 0.025 * self.scale + 2 * self.pad[1] * PX + 4 * PX
        self.box.set(0.0, 0.0, self.w, self.h, fill, edge)
        self.txt.color = _c(text_col)
        self.txt.x = dw / 2
        if self.dot:
            self.dot.scale = 16 * PX
            self.dot.x = -self.w / 2 + 18 * PX
            self.dot.color = _c(dot_col or (255, 255, 255))
        if self.ptr:
            self.ptr.scale = (10 * PX, 8 * PX)
            self.ptr.y = -self.h / 2 - (2 * PX if edge else 0.0)
            self.ptr.color = _c(edge or fill)

    def place(self, x, y):
        """(x, y) = centre."""
        self.root.x, self.root.y = x, y

    def rect(self):
        """(left, bottom, right, top)"""
        x, y = self.root.x, self.root.y
        return x - self.w / 2, y - self.h / 2, x + self.w / 2, y + self.h / 2

    def show(self, on):
        if self.root.enabled != on:
            self.root.enabled = on


class ShadowText:
    """A text with a black copy one pixel behind it (the pygame txt(..., shadow=True))."""

    def __init__(self, parent, scale, origin=(0, 0), col=(255, 255, 255), z=0.0):
        self.sh = Text(parent=parent, text="", origin=origin, scale=scale, z=z, color=color.black)
        self.tx = Text(parent=parent, text="", origin=origin, scale=scale, z=z - 0.001, color=_c(col))
        self.sh.ignore = self.tx.ignore = True
        self.text, self.col = "", col

    def set(self, text, x, y, col=None):
        if text != self.text:
            self.text = self.sh.text = self.tx.text = text
        if col is not None and col != self.col:
            self.col = col
            self.tx.color = _c(col)
        self.tx.x, self.tx.y = x, y
        self.sh.x, self.sh.y = x + PX, y - PX

    def show(self, on):
        if self.tx.enabled != on:
            self.tx.enabled = self.sh.enabled = on


class UiMixin:
    def make_ui(self):
        ui = camera.ui
        self.make_stats()
        self._tn = TextNode("measure")
        self.style_pill = Pill(ui, FT, edge=True)
        self.compass = [ShadowText(ui, FM) for _ in range(4)]
        cross = color.rgb32(0, 255, 170)
        self.cross = [Entity(parent=ui, model="quad", scale=(0.014, 0.002), color=cross, ignore=True),
                      Entity(parent=ui, model="quad", scale=(0.002, 0.014), color=cross, ignore=True)]
        # the "[E] Press E to ..." prompt
        self.prompt_root = Entity(parent=ui, enabled=False, ignore=True)
        self.prompt_box = Box(self.prompt_root, edge=True, radius=10)
        self.prompt_key = Entity(parent=self.prompt_root, model=Quad(radius=0.2), scale=(30 * PX, 30 * PX), z=-0.002,
                                 color=color.rgb32(245, 245, 250), ignore=True)
        self.prompt_keytext = Text(parent=self.prompt_root, text="E", origin=(0, 0), color=color.rgb32(30, 30, 40), scale=1.05, z=-0.003)
        self.prompt_text = Text(parent=self.prompt_root, text="", origin=(-0.5, 0), scale=FM, z=-0.003)
        self._prompt_shown = None
        # toast, hints
        self.toast_root = Entity(parent=ui, z=-0.1, enabled=False, ignore=True)     # (in front of floating words and tags)
        self.toast_box = Box(self.toast_root, edge=True, radius=10)
        self.toast_text = Text(parent=self.toast_root, text="", origin=(-0.5, 0.5), scale=FM, z=-0.003, color=color.rgb32(255, 240, 220))
        self.toast_text._line_height = 22 * PX / (Text.size * FM)      # (its lines 22 px apart, as its box counts them)
        self._toast_shown = None
        self.pet_pill = Pill(ui, FM, edge=True, radius=10, pad=(15, 6))
        self.cross_pill = Pill(ui, FM, dot=True, radius=8, pad=(10, 5))
        self.tap_pill = Pill(ui, FL, dot=True, radius=10, pad=(14, 8))
        self.ride_pill = Pill(ui, FM, edge=True, radius=8, pad=(20, 5))
        self.ride_bar = [Entity(parent=ui, model="quad", color=color.rgb32(60, 56, 50), ignore=True, enabled=False),
                         Entity(parent=ui, model="quad", color=color.rgb32(255, 150, 30), ignore=True, enabled=False, z=-0.001)]
        self.trip_text = ShadowText(ui, FL)
        self.trip_hint = ShadowText(ui, FS)
        # the staged scenes
        self.act_dark = Entity(parent=ui, model="quad", scale=(4, 2), color=Color(0, 0, 0, 0), z=0.05, ignore=True)
        self.act_title = ShadowText(ui, FL)
        self.act_bar = [Entity(parent=ui, model="quad", color=color.rgb32(40, 44, 56), ignore=True, enabled=False),
                        Entity(parent=ui, model="quad", color=color.rgb32(120, 210, 150), ignore=True, enabled=False, z=-0.001)]
        self.act_time = ShadowText(ui, FM, col=(255, 224, 120))
        self.act_day = ShadowText(ui, FL)
        self.act_skip = ShadowText(ui, FS, col=(225, 230, 240))
        # labels of the 3D world
        self.make_labels()
        self.word_texts = [(ShadowText(ui, FL), ShadowText(ui, FXL)) for _ in range(3)]
        self.zone_texts = {zk: ShadowText(ui, FM, (-0.5, 0.5), (236, 240, 232)) for zk in ZONE_LABEL_POS}
        self.friend_tags = []
        self.tip_root = Entity(parent=ui, z=-0.4, enabled=False, ignore=True)
        self.tip_box = Box(self.tip_root, edge=True, radius=6)
        self.tip_lines = [Text(parent=self.tip_root, text="", origin=(-0.5, 0.5), scale=FS, z=-0.004) for _ in range(9)]
        self._tip_key = None
        # fx: door fade (black), red flash, death, GAME OVER
        self.red_quad = Entity(parent=ui, model="quad", scale=(4, 2), color=Color(170 / 255, 16 / 255, 16 / 255, 0), z=-0.45, ignore=True)
        self.fade_quad = Entity(parent=ui, model="quad", scale=(4, 2), color=Color(0, 0, 0, 0), z=-0.5, ignore=True)
        self.gameover = ShadowText(ui, 4.0, col=(255, 40, 40), z=-2.5)      # (over everything, even the dialog)
        for e in [self.prompt_root, self.prompt_key, self.prompt_keytext, self.prompt_text, self.toast_text] + self.cross:
            e.ignore = True
        self._modal_ui, self._modal_key = None, None
        self._aspect = None
        self.picks, self.hover = [], None
        self.make_map()
        self.make_panel()
        self.make_arcade()                             # (the computer game: arcade.py)
        self.make_penalty()                            # (penalties: penalty.py)
        self.make_freethrow()                          # (free throws: freethrow.py)
        self.make_fieldball()                          # (the ball on the Sports Field: fieldball.py)

    # ---------- text helpers ----------
    def text_w(self, s, scale):
        f = fonts.font_for(s)
        if f is not getattr(self, "_tn_font", None):
            self._tn_font = f
            self._tn.setFont(f)
        return self._tn.calcWidth(s) * Text.size * scale

    def wrap(self, text, width, scale):
        out = []
        for para in text.split("\n"):
            line = ""
            for w in para.split(" "):
                t = (line + " " + w).strip()
                if self.text_w(t, scale) <= width or not line:
                    line = t
                else:
                    out.append(line)
                    line = w
            out.append(line)
        return out

    # ---------- layout ----------
    def edges(self):
        a = window.aspect_ratio
        self.L, self.R, self.T, self.B_ = -a / 2, a / 2, 0.5, -0.5
        self.hud_r = self.R - (PANEL_W * PX if self.show_panel else 0.0)
        self.hud_cx = (self.L + self.hud_r) / 2

    def corner_boxes(self):
        """The boxes in the two corners at the top of the screen: the stats (with your play style under them) and the small
        map (with the way under it): (left, bottom, right, top)."""
        out = []
        if self.stats_root.enabled:
            out.append((self.L, self.T - (10 + STATS_H) * PX, self.L + (10 + STATS_W) * PX, self.T))
            if self.style_pill.root.enabled:
                out.append(self.style_pill.rect())
        if self.map_root.enabled:
            x0, y0, w, h = self.map_rect()
            out.append((x0, y0 - h, x0 + w, y0))
            if self.nav_pill.root.enabled:
                out.append(self.nav_pill.rect())
        return out

    def mid_x(self, w):
        """The middle of a thing w wide at the top of the view, between the boxes of the corners.  None: too wide."""
        x0 = self.L + ((10 + STATS_W) if self.stats_root.enabled else 0) * PX + 8 * PX
        x1 = (self.map_rect()[0] if self.map_root.enabled and not self.show_map else self.hud_r) - 8 * PX
        return max(x0 + w / 2, min(x1 - w / 2, self.hud_cx)) if w <= x1 - x0 else None

    def mid_spot(self, w, top):
        """Where a message w wide goes (its middle, its upper edge): `top` px under the edge of the screen between the
        boxes of the corners, or - too wide for that: the menu panel is open, a narrow window - under these."""
        y, cx = self.T - top * PX, self.mid_x(w)
        if cx is None:
            return self.hud_cx, min([y] + [b[1] - 8 * PX for b in ([] if self.show_map else self.corner_boxes())])
        return cx, y

    def proj(self, x, y, z):
        """Game point -> (ui x, ui y, depth in metres) or None when it is behind the eye."""
        p = camera.getRelativePoint(render, Point3(x, y, -z))
        if p[2] < 0.3:
            return None
        p2 = Point2()
        camera.lens.project(p, p2)
        return (p2[0] * window.aspect_ratio * 0.5, p2[1] * 0.5, p[2])

    def ui_mouse(self):
        """Where the pointer is: the mouse when it is free, else the crosshair in the middle of the screen."""
        if mouse.locked or not self.onscreen:
            return (0.0, 0.0)
        return (mouse.x, mouse.y)

    # ================= every frame =================
    def update_ui(self, dt):
        self.edges()
        if self._aspect != window.aspect_ratio:
            self._aspect = window.aspect_ratio
            self.layout_map()
        self.update_stats()
        if self.popular and not self.act and not self.show_map:          # the play style you have grown into
            self.style_pill.set(self, tr("ui_style", s=self.style_name()), (255, 206, 80), (160, 110, 10), (60, 40, 0))
            self.style_pill.place(self.L + 10 * PX + self.style_pill.w / 2, self.T - (10 + STATS_H + 8) * PX - self.style_pill.h / 2)
            self.style_pill.show(True)
        else:
            self.style_pill.show(False)
        if self.toast:
            self.toast[1] -= dt
            if self.toast[1] <= 0:
                self.toast = None
        self.fade = max(0.0, self.fade - dt * 1.6)
        playing = not self.act and not self.pen and not self.ft
        self.update_compass(playing)
        for e in self.cross:
            en(e, self.cam.fp and not self.act and not self.pen and not self.ft and not self.show_map)
        self.update_map()
        self.update_panel()
        self.update_hints()
        self.update_prompt()
        self.update_toast()
        self.update_labels(playing and not self.show_map)                # (after the boxes it keeps clear of)
        self.update_act_hud()
        self.update_fx()
        self.update_tooltip()
        self.update_arcade()
        self.update_penalty()
        self.update_freethrow()
        self.update_fieldball()
        self.update_dialog()
        self.sync_mouse()

    # ================= the basic stats in the top left corner =================
    def make_stats(self):
        """Time (big), part of the day, day, weather; stamina and stress bars; money, where you are and your next
        class (the timetable)."""
        r = self.stats_root = Entity(parent=camera.ui, z=-0.05, ignore=True)
        self.stats_box = Box(r, edge=True, radius=10)
        self.stats_box.set(STATS_W * PX / 2, -STATS_H * PX / 2, STATS_W * PX, STATS_H * PX, (14, 16, 24, 205), (70, 78, 104))

        def T(x, y, scale, col, origin=(-0.5, 0.5)):
            t = Text(parent=r, text="", origin=origin, scale=scale, position=(x * PX, -y * PX, -0.004), color=_c(col))
            t.ignore = True
            return t
        self.st_time = T(12, 6, FXL, (255, 255, 255))
        self.st_slot = T(96, 9, FM, (255, 220, 120))
        self.st_day = T(96, 29, FS, (200, 208, 224))
        self.st_wdot = Entity(parent=r, model="circle", scale=11 * PX, position=(181 * PX, -17 * PX, -0.004), ignore=True)
        self.st_weather = T(191, 10, FS, (225, 230, 240))
        self.st_bars = {}
        for i, name in enumerate(("stam", "stress")):
            y = 52 + i * 18
            lab = T(12, y - 3, FS, (225, 230, 240))
            Entity(parent=r, model="quad", color=_c((55, 58, 70)), scale=(BAR_W * PX, 10 * PX),
                   position=((BAR_X + BAR_W / 2) * PX, -(y + 5) * PX, -0.004), ignore=True)
            fill = Entity(parent=r, model="quad", position=(BAR_X * PX, -(y + 5) * PX, -0.005), ignore=True)
            val = T(STATS_W - 12, y - 3, FS, (235, 235, 240), origin=(0.5, 0.5))
            self.st_bars[name] = (lab, fill, val)
        self.st_money = T(12, 88, FS, (255, 235, 150))
        self.st_tags = T(STATS_W - 12, 88, FS, (255, 100, 100), origin=(0.5, 0.5))
        self.st_loc = T(12, 104, FS, (190, 215, 255))
        self.st_class = T(12, 121, FS, (200, 208, 224))
        self._st = {}

    def _put(self, key, ent, text, col=None):
        if self._st.get(key) != (text, col):
            self._st[key] = (text, col)
            ent.text = text
            if col is not None:
                ent.color = _c(col)

    def shown_day(self):
        """The day that goes with the clock on the screen.  While a scene plays, that clock runs from the scene's start
        to its end - over a night, or the days of a hospital stay - and the day runs with it (a day starts at 05:00)."""
        if self.act and self.shown_t is not None:
            return min(self.day, int(math.floor((self.shown_t - 5.0) / 24.0 + 1e-6)))
        return self.day

    def update_stats(self):
        en(self.stats_root, not self.show_map)
        if self.show_map:
            return
        self.stats_root.position = (self.L + 10 * PX, self.T - 10 * PX, -0.05)
        hour = self.shown_t % 24 if (self.act and self.shown_t is not None) else self.hour   # (a scene: the clock runs)
        put = self._put
        put("time", self.st_time, fmt(hour))
        put("slot", self.st_slot, slot_name(hour))
        put("day", self.st_day, day_text(self.shown_day()))
        wname, wcol, _wdesc = WEATHER[self.weather]
        if self._st.get("wcol") != wcol:
            self._st["wcol"] = wcol
            self.st_wdot.color = _c(hexrgb(wcol))
        put("weather", self.st_weather, wname.split(" - ")[0])           # ("TYPHOON - day off" is too long for this box)
        stam, stress = self.dv("stamina"), self.dv("stress")
        red = (230, 80, 80)
        for name, v, label, col in (("stam", stam, tr("ui_stam"), red if stam < 20 else (90, 200, 110)),
                                    ("stress", stress, tr("ui_stress"),
                                     red if (self.burnout or stress >= STRESS_WARN) else (230, 170, 70))):
            lab, fill, val = self.st_bars[name]
            put(name + "_l", lab, label)
            iv = int(v)
            put(name + "_v", val, str(iv), (255, 120, 120) if col == red else (235, 235, 240))
            if self._st.get(name + "_b") != (iv, col):                   # (the bar only changes with the number)
                self._st[name + "_b"] = (iv, col)
                fw = BAR_W * PX * max(0.0, min(100.0, v)) / 100.0
                fill.scale = (max(fw, 1e-4), 10 * PX)
                fill.x = BAR_X * PX + fw / 2
                fill.color = _c(col)
                en(fill, fw > 0)
        money = int(self.dv("money"))
        put("money", self.st_money, f"{money:,} NTD", (255, 235, 150) if money >= 0 else (255, 110, 110))
        tags = ([tr("ui_sick")] if self.sick else []) + ([tr("ui_burnout")] if self.burnout else [])
        put("tags", self.st_tags, " · ".join(tags))
        loc = self.where_line()
        if self._st.get("loc_src") != loc:                               # (too long: smaller, then cut with ...)
            self._st["loc_src"] = loc
            put("loc", self.st_loc, self.fit_line(self.st_loc, loc))
        cls, kind = self.class_status()                                  # your next class (sim_timetable.py)
        if self._st.get("cls_src") != (cls, kind):
            self._st["cls_src"] = (cls, kind)
            put("cls", self.st_class, self.fit_line(self.st_class, cls),
                {"now": (120, 230, 140), "next": (255, 220, 120)}.get(kind, (160, 168, 184)))

    def fit_line(self, ent, text):
        """A line of the stats box: a long one is written a little smaller (ent.scale), and cut only if that is not enough."""
        width = (STATS_W - 24) * PX
        s = max(FS * 0.8, min(FS, FS * width / max(1e-6, self.text_w(text, FS))))
        if abs(ent.scale_x - s) > 1e-6:
            ent.scale = s
        return self.fit_text(text, width + 1e-6, s)

    def fit_text(self, text, width, scale):
        """The text, cut with ... where it is wider than `width`."""
        short = text
        while len(short) > 4 and self.text_w(short, scale) > width:
            short = short[:-2].rstrip() + "…"
            short = short[:-1] if short.endswith("……") else short
        return short

    def update_compass(self, on):
        c = self.cam
        show = on and c.fp and not self.anim and not self.inside and not self.show_map
        for st, (ang, nm) in zip(self.compass, ((0.0, "N"), (math.pi / 2, "W"), (math.pi, "S"), (-math.pi / 2, "E"))):
            d = (ang - c.fyaw + math.pi) % (2 * math.pi) - math.pi
            x = self.hud_cx - d * 260 * PX
            if show and abs(d) < 0.9 and x > self.L + (10 + STATS_W + 10) * PX:   # (not behind the stats box)
                st.set(nm, x, self.T - 18 * PX)
                st.show(True)
            else:
                st.show(False)

    def update_hints(self):
        """Petting, the pedestrian light, the trip text and the bus boxes (port of draw_view_hud's middle part)."""
        cx = self.hud_cx
        on = not self.act and not self.show_map and not self.over
        if on and self.petting:
            self.pet_pill.set(self, tr("ui_petting"), (60, 20, 36, 215), (255, 120, 160), (255, 226, 230))
            self.pet_pill.place(cx, self.B_ + 110 * PX + self.pet_pill.h / 2)
            self.pet_pill.show(True)
        elif on and isinstance(self.seated, int) and not self.modal:      # on a lake bench: how much calm is left today
            left = self.bench_today()
            if left > 0:
                self.pet_pill.set(self, tr("ui_bench", lake=self.lake_name(), l=f"{left:.1f}"), (16, 36, 56, 215),
                                  (110, 180, 240), (220, 236, 255))
            else:
                self.pet_pill.set(self, tr("ui_bench_done"), (36, 38, 46, 215), (140, 146, 160), (205, 210, 222))
            self.pet_pill.place(cx, self.B_ + 110 * PX + self.pet_pill.h / 2)
            self.pet_pill.show(True)
        else:
            self.pet_pill.show(False)
        h = self.crossing_hint() if on else None
        if h:
            ped, left = h
            if ped == "W":
                txt, col = tr("sig_walk", s=int(left + 0.99)), (70, 220, 120)
            elif ped == "F":
                txt, col = tr("sig_flash"), (255, 170, 50)
            else:
                txt, col = tr("sig_stop", s=int(left + 0.99)), (255, 80, 70)
            self.cross_pill.set(self, txt, (14, 16, 24, 205), None, (255, 255, 255), col)
            wide = max(self.text_w(t, FM) for t in (tr("sig_walk", s=10), tr("sig_flash"), tr("sig_stop", s=10))) + 46 * PX
            x, y = self.mid_spot(wide, 36)                       # (one place for all three: it does not jump about)
            self.cross_pill.place(x, y - self.cross_pill.h / 2)
            self.cross_pill.show(True)
        else:
            self.cross_pill.show(False)
        bv = self.bus_vis if (self.anim and on) else None
        if bv and bv.get("tap") is not None:
            ok = self.easycard
            self.tap_pill.set(self, tr("bus_tap_ok") if ok else tr("bus_tap_pay", f=FARE), (14, 16, 24, 215), None, (255, 255, 255),
                              (90, 230, 130) if ok else (255, 190, 80))
            self.tap_pill.place(cx, self.B_ + 170 * PX - self.tap_pill.h / 2)
            self.tap_pill.show(True)
        else:
            self.tap_pill.show(False)
        if bv and bv["phase"] == "ride":
            name = lname(bv["leg"]["to"])
            txt = tr("ride_arriving", s=name) if bv["frac"] > 0.72 else tr("ride_next", s=name)
            self.ride_pill.set(self, txt, (30, 20, 8, 225), (255, 150, 30), (255, 232, 160))
            wide = max(self.text_w(tr(k, s=name), FM) for k in ("ride_arriving", "ride_next")) + 40 * PX
            x, y = self.mid_spot(wide, 36)
            y -= self.ride_pill.h / 2
            self.ride_pill.place(x, y)
            self.ride_pill.show(True)
            by = y - self.ride_pill.h / 2 - 8 * PX
            self.ride_bar[0].scale, self.ride_bar[0].position = (160 * PX, 4 * PX), (x, by)
            fw = 160 * PX * bv["frac"]
            self.ride_bar[1].scale, self.ride_bar[1].position = (max(fw, 1e-4), 4 * PX), (x - 80 * PX + fw / 2, by)
            for e in self.ride_bar:
                en(e, True)
        else:
            self.ride_pill.show(False)
            for e in self.ride_bar:
                en(e, False)
        if self.anim and on and not bv:
            self.trip_text.set(tr("ui_traveling"), cx, self.B_ + 100 * PX)
            self.trip_text.show(True)
        else:
            self.trip_text.show(False)
        if self.anim and on:
            self.trip_hint.set(tr("ui_skip_trip"), cx, self.B_ + 82 * PX, (220, 226, 240))
            self.trip_hint.show(True)
        else:
            self.trip_hint.show(False)

    def crossing_hint(self):
        """(pedestrian state, seconds left) of the crossing you are standing near, or None."""
        if self.inside or self.anim or self.seated is not None or self.death:
            return None
        x, z = self.walk_pos
        best = None
        for i, sg in enumerate(SIGNALS):
            d = math.hypot(sg["c"][0] - x, sg["c"][1] - z)
            if d < 9.0 and (best is None or d < best[0]):
                best = (d, i)
        if best is None:
            return None
        veh, ped, left = sig_state(best[1], self.clock_t)
        return ped, left

    def update_prompt(self):
        p = self.prompt
        show = bool(p) and not self.modal and not self.over and not self.anim and not self.show_map
        en(self.prompt_root, show)
        if not show:
            return
        self.prompt_root.position = (self.hud_cx, self.B_ + 83 * PX)
        key = (p["text"], p["ok"])
        if key == self._prompt_shown:
            return
        self._prompt_shown = key
        kl = KEYS["k_interact"]                                  # the key cap shows the key bound to "interact"
        ks = 1.05 if len(kl) == 1 else 0.8
        kw = max(30 * PX, self.text_w(kl, ks) + 14 * PX)
        if getattr(self, "_prompt_kl", None) != kl:
            self._prompt_kl = kl
            self.prompt_keytext.text, self.prompt_keytext.scale = kl, ks
            self.prompt_key.model = Quad(radius=0.2, aspect=kw / (30 * PX))
            self.prompt_key.scale = (kw, 30 * PX)
        tw = self.text_w(p["text"], FM)
        w, h = (12 + 12 + 12) * PX + kw + tw, 42 * PX
        self.prompt_box.set(0.0, 0.0, w, h, (14, 16, 24, 220) if p["ok"] else (40, 30, 20, 220),
                            (255, 226, 120) if p["ok"] else (150, 150, 160))
        x0 = -w / 2
        self.prompt_key.x = self.prompt_keytext.x = x0 + 12 * PX + kw / 2
        self.prompt_text.x = x0 + 12 * PX + kw + 12 * PX
        self.prompt_text.text = p["text"]
        self.prompt_text.color = color.rgb32(255, 255, 255) if p["ok"] else color.rgb32(255, 196, 110)

    def update_toast(self):
        if not self.toast or self.over:
            en(self.toast_root, False)
            return
        wide = min(560 * PX, self.hud_r - self.L - 46 * PX)       # (a 4:3 screen with the menu panel open has less room)
        if self._toast_shown != (self.toast[0], wide):
            self._toast_shown = (self.toast[0], wide)
            lines = self.wrap(self.toast[0], wide, FM)[:3]
            self.toast_text.text = "\n".join(lines)
            w = max(self.text_w(l, FM) for l in lines) + 30 * PX
            h = (14 + 22 * len(lines)) * PX
            self._toast_size = (w, h)
            self.toast_box.set(0.0, 0.0, w, h, (16, 18, 28, 225), (255, 170, 90))
            self.toast_text.position = (-w / 2 + 15 * PX, h / 2 - 7 * PX)
        w, h = self._toast_size
        top = 46
        if self.act:                                             # (below a scene's title, bar, clock and day)
            top = 122 + self.act_spot()[1] / PX
        elif self.pen or self.ft:                                # (below the penalties' / the free throws' lines)
            top = 104
        x, y = self.mid_spot(w, top)
        for p in (self.cross_pill, self.ride_pill):              # (the pedestrian light, the bus: below their line)
            if p.root.enabled and p.rect()[1] - 20 * PX < y and p.rect()[3] > y - h:
                y = p.rect()[3] - 50 * PX
        self.toast_root.position = (x, y - h / 2, -0.35 if self.show_map else -0.1)   # (the big map: in front of it)
        en(self.toast_root, True)

    def act_spot(self):
        """Where a scene's title, bar, clock and day go: their middle - beside the stats box when the menu panel is open -
        and how far they move down (under that box, in a narrow window)."""
        x = self.mid_x(max(self.text_w(self.act["title"], FL), 320 * PX))
        return (self.hud_cx, STATS_H * PX) if x is None else (x, 0.0)

    def update_act_hud(self):
        a = self.act
        if not a:
            if self.act_dark.enabled:
                self.act_dark.color = Color(0, 0, 0, 0)
                en(self.act_dark, False)
            for e in (self.act_title, self.act_time, self.act_day, self.act_skip):
                e.show(False)
            for e in self.act_bar:
                en(e, False)
            return
        en(self.act_dark, True)
        u = min(1.0, a["t"] / a["dur"])
        self.act_dark.color = Color(0, 0, 0, (150 / 255.0) * math.sin(math.pi * u) if a["stage"]["kind"] == "sleep" else 0.0)
        cx, down = self.act_spot()
        top = self.T - down
        self.act_title.set(a["title"], cx, top - 26 * PX)
        self.act_title.show(True)
        y = top - 53 * PX
        self.act_bar[0].scale, self.act_bar[0].position = (320 * PX, 10 * PX), (cx, y)
        fw = max(1e-4, 320 * PX * u)
        self.act_bar[1].scale, self.act_bar[1].position = (fw, 10 * PX), (cx - 160 * PX + fw / 2, y)
        for e in self.act_bar:
            en(e, True)
        hh = self.shown_t % 24 if self.shown_t is not None else self.hour
        self.act_time.set(fmt(hh), cx, top - 72 * PX)
        self.act_time.show(True)
        d0, d1 = a["days"]
        if d1 > d0 and a["stage"]["kind"] == "sleep":            # a stay of several days: the calendar runs
            self.act_day.set(day_text(self.shown_day()), cx, top - 98 * PX)
            self.act_day.show(True)
        else:
            self.act_day.show(False)
        self.act_skip.set(tr("act_skip"), self.hud_cx, self.B_ + 24 * PX)
        self.act_skip.show(True)

    def update_fx(self):
        """Red flash while lying on the ground, the black fade of a door or of the death screen, GAME OVER."""
        a = 150 / 255.0 * min(1.0, self.fall_t / 1.2) if (self.fall_t > 0 and not self.death) else 0.0
        if a > 0 or self.red_quad.enabled:
            self.red_quad.color = Color(170 / 255, 16 / 255, 16 / 255, a)
        en(self.red_quad, a > 0)
        k = min(1.0, self.fade)
        if self.death:
            k = max(k, max(0.0, min(1.0, (self.death["t"] - 0.7) / 1.3)))
        if k > 0 or self.fade_quad.enabled:
            self.fade_quad.color = Color(0, 0, 0, k)
        en(self.fade_quad, k > 0)
        if self.death and self.death["t"] > 1.6:
            g = min(1.0, (self.death["t"] - 1.6) / 0.6)
            self.gameover.set("GAME OVER", self.hud_cx, self.T - 120 * PX, (255, int(40 + 30 * g), int(40 + 30 * g)))
            self.gameover.show(True)
        else:
            self.gameover.show(False)

    def sync_mouse(self):
        """Look around with a hidden, locked cursor; free it for dialogs, the map, the menu panel and the scenes."""
        if not self.onscreen:
            return
        want = self.cam.fp and not self.modal and not self.over and not self.show_map and not self.show_panel
        if (self.pen and self.pen_on()) or (self.ft and self.ft_on()):   # (penalties, free throws: the hidden cursor aims)
            want = not self.show_panel
        if mouse.locked != want:
            mouse.locked = want

    # ================= labels of the 3D world (port of draw_labels / draw_friend_tags) =================
    def make_labels(self):
        ui = camera.ui
        self.labels = {}
        for key in BUILD:
            p = Pill(ui, FT, edge=True, ptr=True, radius=6, pad=(6, 3))
            self.labels[key] = dict(pill=p, mark=self.quest_mark(p))
        self.extra_pills = [Pill(ui, FT, edge=True, radius=6, pad=(6, 3)) for _ in self.extra_tags()]
        self.extra_marks = [self.quest_mark(p) for p in self.extra_pills]   # (the bus shelters' tags use theirs)
        self._sight_eye, self._sight = None, {}
        self._tag_moved, self._tag_was = {}, {}                          # tag -> 1 / -1: moved over / under what was in its
        #                                                                  way, None: no room for it (now, a frame ago)

    @staticmethod
    def quest_mark(pill):
        """The quest mark over a tag: "!" in a gold disc (update_labels shows it and makes it bob)."""
        mark = Entity(parent=pill.root, z=-0.004, enabled=False, ignore=True)
        Entity(parent=mark, model="circle", scale=24 * PX, color=color.rgb32(120, 80, 0), ignore=True)
        Entity(parent=mark, model="circle", scale=20 * PX, color=color.rgb32(255, 214, 60), z=-0.001, ignore=True)
        Text(parent=mark, text="!", origin=(0, 0), scale=FM, color=color.rgb32(90, 50, 0), z=-0.002).ignore = True
        return mark

    def in_sight(self, key, pts):
        """Can you see any of these points (no building in between)?  The answers are kept until you have moved
        a quarter of a metre."""
        eye = (self.pl_pos[0], self.eye_now, self.pl_pos[1])
        last = self._sight_eye
        if (last is None or abs(eye[0] - last[0]) + abs(eye[1] - last[1]) + abs(eye[2] - last[2]) > 0.25
                or self._sight.get("_map") != self.map_zone):
            self._sight_eye, self._sight = eye, {"_map": self.map_zone}
        v = self._sight.get(key)
        if v is None:
            ex, ey, ez = self._sight_eye
            v = self._sight[key] = any(not _blocked(ex, ey, ez, x, y, z, key, self.map_zone) for x, y, z in pts)
        return v

    def extra_tags(self):
        """Floating tags that are not buildings: Ubike lots, the medicine kiosk, the bus shelters (x, z, height, text,
        colour, the shelter's key or None).  The GuangFu Campus stop has a name tag of its own (BUILD["busstop"])."""
        out = [(rx, rz, 5.0, tr("ubike_tag"), (242, 194, 48), None) for rx, rz in UBIKE_RACKS.values()]
        out.append((KIOSK[0], KIOSK[1], 3.1, tr("ptag_kiosk"), (90, 210, 140), None))
        for k in ("gate", "nanda"):
            sx, sz, _ = SHELTER[k]
            out.append((sx, sz, 3.9, tr("ptag_bus"), (110, 170, 255), k))
        return out

    def quest_stop(self):
        """The bus stop of the map you are on when a place of your next quest is on another map (you need the bus
        first) - its tag and its square on the map get the quest mark too - else None."""
        if any(PLACE_ZONE[k] != self.map_zone for k in self.quest_targets()):
            return ZONE_STOP[self.map_zone]
        return None

    def quest_targets(self):
        d, t = self.done, set()
        if not self.power_ok():                                  # no power in your room: buy / top up the AC card
            t.add("service1")
        if 1 not in d:
            t |= {"dorm", "library"}
        if 2 not in d and 1 in d:
            t.add("nia")
        if 3 not in d and 2 in d:
            t.add("chunghwa")
        if 4 not in d and {2, 3} <= d:
            t |= {"library", "postbank"}
        if 5 not in d and {1, 2} <= d:
            t |= {"dorm", "library"}
        if not self.power_ok():                                  # (the dorm computer cannot do them without power)
            t.discard("dorm")
        return t

    def screen_boxes(self):
        """What the tags of the world must not touch: (left, bottom, right, top) of every box on the screen now."""
        out = self.corner_boxes() + [p.rect() for p in (self.cross_pill, self.ride_pill, self.tap_pill, self.pet_pill)
                                     if p.root.enabled]
        mid = []
        if self.ride_bar[0].enabled:
            mid.append((self.ride_bar[0], self.ride_bar[0].scale_x, self.ride_bar[0].scale_y))
        if self.toast_root.enabled:
            mid.append((self.toast_root, *self._toast_size))
        if self.prompt_root.enabled:
            mid.append((self.prompt_root, *self.prompt_box.size))
        if self.fb_hint_box.bg.enabled and self.fb_hint_box.size:
            mid.append((self.fb_hint_box.bg, *self.fb_hint_box.size))
        return out + [(e.x - w / 2, e.y - h / 2, e.x + w / 2, e.y + h / 2) for e, w, h in mid]

    def tag_spot(self, key, x, y, w, h, up, low, taken):
        """The height for the middle of a tag (w x h, `up` more over it for its quest mark) at which it is clear of the
        rectangles `taken`: its own place y, else over what is in its way, else - at the top of the screen - under it,
        as long as its building is still there (`low`: the foot of it).  None: no such place, the tag is not shown."""
        def hit(at, gap):
            return next((o for o in taken if x - w / 2 < o[2] + gap and x + w / 2 > o[0] - gap
                         and at - h / 2 < o[3] + gap and at + h / 2 + up > o[1] - gap), None)
        # a tag that was moved or not shown goes back only where there is room to spare: your steps make the view bob,
        # and it would jump to and fro
        was = self._tag_was.get(key, 0)
        far, more = (2 if was == 0 else 8) * PX, (6 * PX if was is None else 0.0)
        top = self.T - 30 * PX - h / 2 - up                      # (over that: the letters of the compass)
        y = min(y, top)
        first = hit(y, far)
        if first is None:
            return y
        for way in ((-1, 1) if was == -1 else (1, -1)):
            o = first
            for _ in range(12):
                at = o[3] + h / 2 + 3 * PX if way > 0 else o[1] - h / 2 - up - 3 * PX
                if not low + more <= at <= top - more:
                    break
                o = hit(at, 2 * PX + more)
                if o is None:
                    self._tag_moved[key] = way
                    return at
        self._tag_moved[key] = None
        return None

    def update_labels(self, on):
        """The name tags of the buildings, the small tags (extra_tags) and your friends' names, the nearest first: each
        finds a place clear of the screen's boxes and of the tags before it."""
        self.picks = []
        outdoors = on and not self.inside and self.cam.fp
        px, pz = self.pl_pos
        taken = self.screen_boxes() if on else []
        self._tag_was, self._tag_moved = self._tag_moved, {}
        self.update_friend_tags(on and self.cam.fp, taken)
        order = []
        navk = self.nav["key"] if self.nav else None                     # (where you are going: tagged however far)
        x0, x1 = self.L - 20 * PX, self.hud_r + 20 * PX
        if outdoors:
            for key in BUILD:
                if self.map_zone not in ON_MAPS[key]:                    # (a building of another map)
                    continue
                x, z = POS[key]
                b = BUILD[key]
                if math.hypot(x - px, z - pz) > 70 and key != navk:
                    continue
                h = b["h"] + (b["roof"][1] if "roof" in b else 0) + 1.0
                if key == "lake":
                    h = 1.0
                p = self.proj(x, h, z)
                up = 10 * PX if self.labels[key]["pill"].root.enabled else -10 * PX   # (no flicker as your steps bob the view)
                if not p or not (x0 <= p[0] <= x1 and self.B_ - 40 * PX <= p[1] <= self.T + up):
                    continue
                if key != navk and not self.in_sight(key, SIGHT_PTS[key]):   # hidden behind another building
                    continue
                order.append((p, key, None, self.proj(x, 0.0, z)))
            for i, tag in enumerate(self.extra_tags()):
                x, z, h = tag[:3]
                p = self.proj(x, h, z) if (math.hypot(x - px, z - pz) <= 70 and zone_of(x, z) == self.map_zone) else None
                if p and x0 <= p[0] <= x1 and self.B_ <= p[1] <= self.T - 10 * PX \
                        and self.in_sight(("tag", i), ((x, 1.0, z), (x, min(h, 2.5), z))):
                    order.append((p, i, tag, self.proj(x, 0.0, z)))
        order.sort(key=lambda o: o[0][2])                                # nearest first gets the best spot
        shown = set()
        quests = self.quest_targets() if order else set()
        stop = self.quest_stop() if outdoors else None
        if stop == "busstop":                                            # (the GuangFu Campus stop: its own name tag)
            quests = quests | {stop}
        bob = 2 * PX * math.sin(self.clock_t * 5.0)
        hov = self.hover
        for p, key, tag, foot in order:
            if tag is None:
                pill, mark = self.labels[key]["pill"], self.labels[key]["mark"]
                col = (255, 224, 90) if key == self.loc else hexrgb(LOC[key][3])
                fill = (60, 70, 110) if key == hov else (24, 26, 36)
                if key == navk:
                    col, fill = NAV_COL, ((90, 40, 96) if key == hov else (64, 20, 58))
                pill.set(self, lname(key), fill, col)
                quest, y = key in quests, max(self.B_ + 4 * PX, p[1] + 26 * PX) + pill.h / 2
            else:
                pill, mark = self.extra_pills[key], self.extra_marks[key]
                text, col, at = tag[3:]
                yellow = col == (242, 194, 48)
                pill.set(self, text, col if yellow else (24, 26, 36), (30, 30, 36) if yellow else col,
                         (20, 20, 24) if yellow else (255, 255, 255))
                quest, y = at is not None and at == stop, p[1]           # (the bus to the next quest leaves here)
            w, h, up = pill.w, pill.h, (28 * PX if quest else 0.0)
            lx = max(self.L + 4 * PX + w / 2, min(self.hud_r - 4 * PX - w / 2, p[0]))
            ly = self.tag_spot(key, lx, y, w, h, up, foot[1] if foot else self.B_, taken)
            if ly is None:
                continue
            taken.append((lx - w / 2, ly - h / 2, lx + w / 2, ly + h / 2 + up))
            pill.place(lx, ly)
            pill.root.z = 0.01 * min(p[2] / 100.0, 0.9)
            pill.show(True)
            en(mark, quest)
            if quest:
                mark.y = h / 2 + 14 * PX + bob
            shown.add(key)
            if tag is None:
                self.picks.append((p[2], (lx - w / 2, ly - h / 2, lx + w / 2, ly + h / 2), key))
        for key, lab in self.labels.items():
            if key not in shown:
                lab["pill"].show(False)
        for i, pill in enumerate(self.extra_pills):
            if i not in shown:
                pill.show(False)
        for zk, st in self.zone_texts.items():                           # the name of the map, on its ground
            zp = ZONE_LABEL_POS[zk]
            p = (self.proj(zp[0], 0.2, zp[1]) if (outdoors and zk.upper() == self.map_zone
                                                 and math.hypot(zp[0] - px, zp[1] - pz) <= 36) else None)
            if p and self.L < p[0] < self.R and self.B_ < p[1] < self.T:
                st.set(ZONES[ZONE_LABEL_IDX[zk]][0], p[0], p[1])
                st.show(True)
            else:
                st.show(False)
        self.update_words()

    def update_friend_tags(self, on, taken):
        people = self.people_now if on else []
        while len(self.friend_tags) < len(people):
            self.friend_tags.append(Pill(camera.ui, FT, edge=True, ptr=True, radius=6, pad=(7, 3)))
        near = []
        for f in people:
            p = self.proj(f["x"], FRIEND_TAG_Y[f["fid"]], f["z"])
            if p and p[2] <= 15 and self.L <= p[0] <= self.hud_r and self.B_ <= p[1] <= self.T - 12 * PX:
                near.append((p, f))
        near.sort(key=lambda o: o[0][2])
        n = 0
        for p, f in near:
            fid = f["fid"]
            lv = self.friend_level(fid)
            met = fid in self.met
            pill = self.friend_tags[n]
            pill.set(self, tr("tag_lv", name=FRIENDS[fid]["name"], lv=lv) if met else "???", (22, 24, 34),
                     TIER_COL[lv] if met else TIER_COL[0])
            w, h = pill.w, pill.h
            lx = max(self.L + 4 * PX + w / 2, min(self.hud_r - 4 * PX - w / 2, p[0]))
            chest = self.proj(f["x"], 1.2, f["z"])
            ly = self.tag_spot(("friend", fid), lx, p[1] + h / 2 + 8 * PX, w, h, 0.0, chest[1] if chest else self.B_, taken)
            if ly is None:
                continue
            taken.append((lx - w / 2, ly - h / 2, lx + w / 2, ly + h / 2))
            pill.place(lx, ly)
            pill.show(True)
            n += 1
        for pill in self.friend_tags[n:]:
            pill.show(False)

    def update_words(self):
        """The words floating up over a scene ("burn!", "ping" ...).  One that rises into the scene's title, bar and clock
        at the top of the screen (update_act_hud) goes out of sight there instead of being written over them."""
        words = self.act_words if self.act else []
        hud_x, down = self.act_spot() if self.act else (0.0, 0.0)
        hud_y = self.T - down - (112 if self.act_day.tx.enabled else 86) * PX    # (the bottom of that block)
        hud_w = max(self.text_w(self.act["title"], FL) / 2, 160 * PX) if self.act else 0.0
        for i, (small, big) in enumerate(self.word_texts):
            p = self.proj(*words[i][1]) if i < len(words) else None
            if p:
                text, _q, col, is_big = words[i]
                half_w = self.text_w(text, FXL if is_big else FL) / 2
                if p[1] + (16 if is_big else 11) * PX > hud_y and abs(p[0] - hud_x) < hud_w + half_w + 8 * PX:
                    p = None
            if p:
                st = big if is_big else small
                st.set(text, p[0], p[1], col)
                st.show(True)
                (small if is_big else big).show(False)
            else:
                small.show(False)
                big.show(False)

    # ================= picking: what is under the pointer =================
    def ray_building(self, pos):
        """The building the pointer is on (the 3D buildings themselves, not only their tags), within 70 m."""
        a = window.aspect_ratio
        near, far = Point3(), Point3()
        if not camera.lens.extrude(Point2(pos[0] / (a * 0.5), pos[1] / 0.5), near, far):
            return None
        o = render.getRelativePoint(camera, near)
        e = render.getRelativePoint(camera, far)
        ox, oy, oz = o[0], o[1], -o[2]
        dx, dy, dz = e[0] - o[0], e[1] - o[1], -(e[2] - o[2])
        ln = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
        dx, dy, dz = dx / ln, dy / ln, dz / ln
        best = None
        for key, b in BUILD.items():
            if key in ("lake", "grass", "busstop") or self.map_zone not in ON_MAPS[key]:
                continue
            x, z = POS[key]
            h = b["h"] + (b["roof"][1] if "roof" in b else 0)
            lo, hi = (x - b["w"] / 2, 0.0, z - b["d"] / 2), (x + b["w"] / 2, h, z + b["d"] / 2)
            if lo[0] <= ox <= hi[0] and lo[2] <= oz <= hi[2]:             # (you stand in the hall of Hsin Dorm)
                continue
            t0, t1 = 0.0, 70.0
            for o_, d_, a_, b_ in ((ox, dx, lo[0], hi[0]), (oy, dy, lo[1], hi[1]), (oz, dz, lo[2], hi[2])):
                if abs(d_) < 1e-9:
                    if not (a_ <= o_ <= b_):
                        t0, t1 = 1.0, 0.0
                        break
                    continue
                ta, tb = (a_ - o_) / d_, (b_ - o_) / d_
                if ta > tb:
                    ta, tb = tb, ta
                t0, t1 = max(t0, ta), min(t1, tb)
                if t0 > t1:
                    break
            if t0 <= t1 and (best is None or t0 < best[0]):
                best = (t0, key)
        return best[1] if best else None

    def pick_at(self, pos):
        best = None
        for depth, (x0, y0, x1, y1), key in self.picks:
            if x0 <= pos[0] <= x1 and y0 <= pos[1] <= y1 and (best is None or depth < best[0]):
                best = (depth, key)
        if best:
            return best[1]
        if self.inside or self.act or not self.cam.fp or self.in_map(pos):
            return None
        return self.ray_building(pos)

    # ================= tooltip (port of draw_tooltip) =================
    def update_tooltip(self):
        pos = self.ui_mouse()
        hov = None
        on_map = self.in_map(pos)
        if not (self.modal or self.anim or self.act or self.over) and pos[0] <= self.hud_r:
            hov = self.map_hover(pos) if on_map else (None if self.show_map else self.pick_at(pos))
        self.hover = hov
        if not hov or hov == self.loc:
            en(self.tip_root, False)
            self._tip_key = None
            return
        navk = self.nav["key"] if self.nav else None
        key = (hov, int(self.hour * 60), self.money, self.biking, self.loc, on_map, navk)
        if key != self._tip_key:
            self._tip_key = key
            why = self.nav_blocked(hov)
            lines = [(lname(hov), (235, 240, 250))]
            shops = SHOPS_IN.get(hov, ())                                  # (XCB: McDonald's, 7-Eleven, its stalls)
            stalls = [k for k in shops if k in STALLS]
            joint = len({OPEN_HOURS.get(k) for k in stalls}) == 1           # (the stalls keep the same hours: one line)
            for k in (hov,) + shops:
                if k not in OPEN_HOURS or (joint and k in stalls[1:]):
                    continue
                closed = not open_state(k, self.hour)
                t = tr("tt_open" if not closed else "tt_closed", t=hours_text(k))
                if shops:                                                  # (one line per counter, by its name)
                    t = tr("tt_shop", name=tr("tt_stalls") if joint and k in stalls else shop_name(k), t=t)
                lines.append((t, (255, 120, 120) if closed else (235, 240, 250)))
            if why:
                lines += [(l, (255, 120, 120)) for l in self.wrap(why, 290 * PX, FS)]
            else:                                                          # no travel by clicking: it shows you the way
                t = tr("tt_nav_off") if hov == navk else self.nav_hint(hov)
                lines += [(l, (255, 170, 230)) for l in self.wrap(t, 290 * PX, FS)]
            lines = lines[:len(self.tip_lines)]
            self._tip_h = (10 + 18 * len(lines)) * PX
            for i, tl in enumerate(self.tip_lines):
                if i < len(lines):
                    tl.text, tl.color = lines[i][0], _c(lines[i][1])
                    tl.position = (8 * PX, -6 * PX - 18 * PX * i)
                    tl.enabled = True
                else:
                    tl.enabled = False
            w = 310 * PX
            self.tip_box.set(w / 2, -self._tip_h / 2, w, self._tip_h, (20, 22, 30), (140, 150, 190))
        w, h = 310 * PX, self._tip_h
        x = min(pos[0] + 16 * PX, self.hud_r - w - 4 * PX)
        y = max(pos[1] - 18 * PX, self.B_ + h + 4 * PX)
        self.tip_root.position = (x, y)
        en(self.tip_root, True)

    def click_world(self, pos):
        """A left click that no button took: a building or its tag in the 3D world, or a place on the map -> the way
        there is drawn (you walk there yourself; the same place again hides it).  A click never moves you."""
        if self.modal or self.over or self.anim or self.act or pos[0] > self.hud_r:
            return
        if self.in_map(pos):
            k = self.map_hover(pos)
        else:
            k = None if self.show_map else self.pick_at(pos)
        if k:
            self.set_nav(k)

    # ================= dialogs (port of draw_modal) =================
    def update_dialog(self):
        m = self.modal
        if m is None or m.get("kind") in ("mainmenu", "arcade", "penalty", "freethrow"):     # (the main menu, the computer
        #                                                                      game, penalties, free throws: their own screens)
            if self._modal_ui is not None:
                destroy(self._modal_ui)
                self._modal_ui, self._modal_key = None, None
            return
        key = (id(m), m.get("title"), tuple(m.get("lines", ())), tuple((b[0], b[2]) for b in m["buttons"]),
               tuple((s[0], s[2], len(s[1])) for s in m.get("sections") or ()),
               repr(m.get("btn_colors")), repr(m.get("corner_btn") and (m["corner_btn"][0], m["corner_btn"][2])))
        if key != self._modal_key:
            self._modal_key = key
            if self._modal_ui is not None:
                destroy(self._modal_ui)
            self._modal_ui = self.build_dialog(m)
            m.setdefault("since", self.clock_t)                      # (on the screen since then: controls.any_key)

    def dialog_lines(self, texts):
        """The lines of text a dialog shows for these sentences (wrapped to its width)."""
        return [l for t in texts for l in self.wrap(t, 592 * PX, LINE_S)]

    def build_dialog(self, m):
        """m: title, lines, buttons [(label, fn, enabled)] in `cols` columns - or `sections` [(heading or None,
        buttons, cols)]: groups of buttons, each with its own heading and number of columns (the Settings).
        min_lines: room for at least that many lines of text (the pages of How to play keep one size).  foot: a line under
        the buttons (the intro of a new game: how to go on).  A dialog taller than the screen (the longest pages of How to
        play) is shrunk to fit: its top lines and its bottom buttons used to be off the screen, out of reach of the mouse."""
        outer = Entity(parent=camera.ui, z=-2)
        dock = m.get("dock") == "right"                              # (beside what it is about - the mirror: a narrower
        if not dock:                                                 #  dialog at the right edge, the world not dimmed)
            dim = Entity(parent=outer, model="quad", scale=(4, 2), color=Color(0, 0, 0, 160 / 255))  # dim the world
            dim.ignore = True
        bw = (500 if dock else 640) * PX
        lines = [l for t in m["lines"] for l in self.wrap(t, bw - 48 * PX, LINE_S)]
        secs = m.get("sections") or [(None, m["buttons"], m.get("cols", 1))]
        rows = sum(math.ceil(len(b) / c) for _h, b, c in secs)
        heads = sum(1 for h, _b, _c in secs if h)
        n_lines = max(len(lines), m.get("min_lines", 0))
        bh = (74 + 22 * n_lines + 42 * rows + 26 * heads + 14 + (30 if m.get("foot") else 0)) * PX
        root = Entity(parent=outer, scale=min(1.0, (1.0 - 16 * PX) / bh))    # (the screen is 1 unit high)
        if dock:
            root.x = window.aspect_ratio / 2 - bw * root.scale_x / 2 - 18 * PX
        top, left = bh / 2, -bw / 2
        Entity(parent=root, model=Quad(radius=0.03, aspect=bw / bh), scale=(bw + 4 * PX, bh + 4 * PX), z=-0.01,
               color=color.rgb32(120, 130, 170))
        Entity(parent=root, model=Quad(radius=0.03, aspect=bw / bh), scale=(bw, bh), z=-0.02, color=color.rgb32(38, 42, 56))
        Text(parent=root, text=m["title"], position=(left + 24 * PX, top - 18 * PX), origin=(-0.5, 0.5), z=-0.03,
             scale=TITLE_S, color=color.rgb32(255, 230, 140))
        if m.get("corner_btn"):
            label, fn, ok = m["corner_btn"]
            self._button(root, label, fn, ok, (left + bw - 24 * PX - 62 * PX, top - 25 * PX), (124 * PX, 26 * PX),
                         None if ok else (70, 50, 20))
        y = top - 58 * PX
        for l in lines:
            Text(parent=root, text=l, position=(left + 24 * PX, y), origin=(-0.5, 0.5), z=-0.03, scale=LINE_S,
                 color=color.rgb32(225, 230, 240))
            y -= 22 * PX
        y -= 22 * PX * (n_lines - len(lines)) + 12 * PX
        btn_colors = m.get("btn_colors") or {}
        i0 = 0
        for head, bts, cols in secs:
            if head:
                Text(parent=root, text=head, position=(left + 24 * PX, y), origin=(-0.5, 0.5), z=-0.03, scale=LINE_S,
                     color=color.rgb32(150, 185, 240))
                y -= 26 * PX
            cw = (bw - 48 * PX - (cols - 1) * 10 * PX) / cols
            for i, (label, fn, ok) in enumerate(bts):
                cx = left + 24 * PX + (i % cols) * (cw + 10 * PX) + cw / 2
                cy = y - (i // cols) * 42 * PX - 17 * PX
                self._button(root, label, fn, ok, (cx, cy), (cw, 34 * PX), btn_colors.get(i0 + i))
            y -= math.ceil(len(bts) / cols) * 42 * PX
            i0 += len(bts)
        if m.get("foot"):
            Text(parent=root, text=m["foot"], position=(0, y - 6 * PX), origin=(0, 0.5), z=-0.03, scale=LINE_S,
                 color=color.rgb32(255, 230, 140))
        for e in root.children:
            if not isinstance(e, Button):
                e.ignore = True
        return outer

    def _button(self, root, label, fn, ok, pos, size, col):
        base = col if col is not None else ((55, 75, 120) if ok else (45, 47, 55))
        room = (size[0] - 10 * PX) * root.scale_x                # (a long label is written smaller; on a dialog shrunk to fit the
        ts = BTN_S * min(1.0, room / max(1e-6, self.text_w(label, BTN_S)))     #  screen the buttons' words keep their size)
        b = Button(parent=root, text=label, position=(pos[0], pos[1], -0.04), scale=size, color=color.rgb32(*base),
                   text_size=ts, radius=0.15, disabled=not ok)
        b.text_entity.color = color.rgb32(240, 240, 245) if (ok or col is not None) else color.rgb32(120, 122, 130)
        if col is not None and 0.3 * col[0] + 0.59 * col[1] + 0.11 * col[2] > 150:
            b.text_entity.color = color.rgb32(28, 30, 36)            # (dark words on a light button)
        if ok:
            b.highlight_color = color.rgb32(80, 120, 205) if col is None else b.color.tint(0.15)
            b.on_click = fn
        return b

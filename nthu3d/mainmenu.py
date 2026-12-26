"""The main menu: what you see when the game opens - the title, Start and Load a saved game.

Behind it is the game's own campus, seen from above XCB (Shui Mu on the left, Hsin Dorm, the Sports Field): a sunset with a
few drops of rain; people, dogs and Ubikes go about their ways, the clock stands still.  Start makes a new game
(App3D.reset), whose first dialog tells you what it is about.

The title, the buttons and the words are made of square dots and drawn here, dot by dot (there are no picture files).
A dot is k x k pixels of the screen, k a whole number: they are sharp in a small window and on a big screen.
"""

import math
import random

from panda3d.core import SamplerState, Texture, TransparencyAttrib
from ursina import application, camera, Entity, mouse, window

from nthu.i18n import tr

from .coords import U, cam_rotation, hfov

# ---------- the view ----------
EYE, YAW, PITCH, VFOV = (-30.0, 16.0, 10.0), 2.0555, 0.13, 62.0         # where you look from, which way, how wide (degrees)
HOUR = 18.08                                    # the sun stands over Hsin Dorm; but the light on the campus comes from the
LIGHT_HOUR = 10.6                               #  side, as in the late morning (from so low a sun it would lie in the dark)
WEATHER = "menu"                                # its own weather (sky.SKY, weather.RAIN ...): a shower while the sun shines
CLOUDS = 0.7606                                 # how far the clouds have drifted when it opens

# ---------- the letters: 5 x 7 dots, as on an old display (the tails of g, p, q, y hang a dot lower) ----------
# Two digits for each column of dots, from the left; the lowest bit is the top dot.
FONT = {
    "!": "5f", '"': "070007", "#": "147f147f14", "$": "242a7f2a12", "%": "2313086462", "&": "3649552250", "'": "0503",
    "(": "1c2241", ")": "41221c", "*": "082a1c2a08", "+": "08083e0808", ",": "5030", "-": "0808080808", ".": "6060",
    "/": "2010080402", "0": "3e5149453e", "1": "427f40", "2": "4261514946", "3": "2141454b31", "4": "1814127f10",
    "5": "2745454539", "6": "3c4a494930", "7": "0171090503", "8": "3649494936", "9": "064949291e", ":": "3636",
    ";": "5636", "=": "1414141414", "?": "0201510906", "@": "324979413e", "A": "7e1111117e", "B": "7f49494936",
    "C": "3e41414122", "D": "7f4141221c", "E": "7f49494941", "F": "7f09090901", "G": "3e4149497a", "H": "7f0808087f",
    "I": "417f41", "J": "2040413f01", "K": "7f08142241", "L": "7f40404040", "M": "7f020c027f", "N": "7f0408107f",
    "O": "3e4141413e", "P": "7f09090906", "Q": "3e4151215e", "R": "7f09192946", "S": "4649494931", "T": "01017f0101",
    "U": "3f4040403f", "V": "1f2040201f", "W": "3f4038403f", "X": "6314081463", "Y": "0708700807", "Z": "6151494543",
    "_": "4040404040", "a": "2054545478", "b": "7f48444438", "c": "3844444420", "d": "384444487f", "e": "3854545418",
    "f": "087e090102", "g": "18a4a4a47c", "h": "7f08040478", "i": "447d40", "j": "4080847d", "k": "7f102844",
    "l": "417f40", "m": "7c04180478", "n": "7c08040478", "o": "3844444438", "p": "fc24242418", "q": "18242424fc",
    "r": "7c08040408", "s": "4854545420", "t": "043f444020", "u": "3c4040207c", "v": "1c2040201c", "w": "3c4030403c",
    "x": "4428102844", "y": "1ca0a0a07c", "z": "4464544c44", "\u2013": "0808080808",
}
SPACE = 3                                       # the columns of a space
NTHU = ("##...##.#######.##...##.##...##",      # the big letters of the title: 7 x 8 blocks each
        "###..##.#######.##...##.##...##",
        "####.##...###...##...##.##...##",
        "#######...###...#######.##...##",
        "##.####...###...#######.##...##",
        "##..###...###...##...##.##...##",
        "##...##...###...##...##.#######",
        "##...##...###...##...##..#####.")
PURPLE, PURPLE_D = (150, 62, 168), (74, 26, 88)            # NTHU: its face, the thickness below it
STONE, STONE_D = (223, 217, 205), (111, 105, 101)          # LIFE SIMULATOR 3D
LINE = (12, 6, 16)                                         # the outline of both
WHITE, YELLOW, SPLASH = (255, 255, 255), (255, 255, 160), (255, 240, 60)
BTN_W, BTN_H = 200, 20                                     # a button, in dots
GREY, BLUE, DARK = (112, 112, 112), (120, 130, 172), (46, 46, 48)      # it: as it lies there / pointed at / nothing to load
# where they are: dots from the middle of the screen (y down)
NTHU_Y, LIFE_Y, BTN_Y, BTN_STEP, SPLASH_AT, SPLASH_TURN = -102, -53, 4, 24, (132.5, -71.5), 16.0
ROOM_W, ROOM_H = 376, 240                                  # the dots all of it needs across and down the screen


def columns(words):
    """The columns of dots of a line of words, a dot apart from letter to letter."""
    out = []
    for ch in words:
        g = FONT.get(ch, FONT["?"])
        out += [0] * SPACE if ch == " " else [int(g[i:i + 2], 16) for i in range(0, len(g), 2)]
        out.append(0)
    return out[:-1]


def grain(w, h, amp, rng):
    """h rows of w numbers from -amp to amp, in short runs: the grain of the stone."""
    rows = []
    for _ in range(h):
        row = []
        while len(row) < w:
            row += [rng.randint(-amp, amp)] * rng.randint(1, 5)
        rows.append(row[:w])
    return rows


class Sheet:
    """A picture made of dots; (0, 0) is its upper left one."""

    def __init__(self, w, h):
        self.w, self.h, self.data = w, h, bytearray(4 * w * h)

    def dot(self, x, y, col, k=0):
        """col, k lighter (or darker)."""
        i = 4 * (y * self.w + x)
        self.data[i:i + 4] = bytes((*(max(0, min(255, c + k)) for c in col), 255))

    def words(self, x, y, words, col):
        """A line of words with its shadow, a dot down and to the right."""
        cols = columns(words)
        for d, c in ((1, tuple(v // 4 for v in col)), (0, col)):
            for i, bits in enumerate(cols):
                for j in range(8):
                    if bits >> j & 1:
                        self.dot(x + i + d, y + j + d, c)
        return self

    def texture(self, name, smooth=0):
        """For the screen: every dot with sharp edges - or (smooth: how many times it is drawn bigger first) with edges
        that stay clean when it is turned and changes its size."""
        n, w, data = max(1, smooth), self.w, self.data
        rows = [data[4 * w * y:4 * w * (y + 1)] for y in range(self.h - 1, -1, -1)]              # (Panda's start at the bottom)
        if n > 1:
            rows = [b"".join(bytes(r[4 * x:4 * x + 4]) * n for x in range(w)) for r in rows for _ in range(n)]
        t = Texture(name)
        t.setup_2d_texture(w * n, self.h * n, Texture.T_unsigned_byte, Texture.F_rgba)
        t.set_ram_image_as(b"".join(bytes(r) for r in rows), "RGBA")
        t.set_magfilter(SamplerState.FT_linear if smooth else SamplerState.FT_nearest)
        t.set_minfilter(SamplerState.FT_linear_mipmap_linear if smooth else SamplerState.FT_nearest)
        t.set_wrap_u(SamplerState.WM_clamp)
        t.set_wrap_v(SamplerState.WM_clamp)
        return t


def words_sheet(words, col):
    return Sheet(len(columns(words)) + 1, 9).words(0, 0, words, col)


def carved(rows, block, depth, face, side, rng):
    """Letters of stone: rows of blocks (#), each `block` dots wide and high, `depth` dots thick below their face; light on
    their upper and left edges, dark on the right ones, with a black line round them."""
    front = {(1 + block * c + i, 1 + block * r + j) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == "#"
             for i in range(block) for j in range(block)}
    below = {(x, y + d) for x, y in front for d in range(1, depth + 1)} - front
    s = Sheet(block * len(rows[0]) + 2, block * len(rows) + depth + 2)
    for x, y in front | below:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                s.dot(x + dx, y + dy, LINE)
    g = grain(s.w, s.h, 9, rng)
    for x, y in below:
        s.dot(x, y, side, g[y][x] * 7 // 9)
    for x, y in front:
        edge = 51 if (x, y - 1) not in front else 24 if (x - 1, y) not in front else -34 if (x + 1, y) not in front else 0
        s.dot(x, y, face, edge + g[y][x])
    return s


def slab(label, col, line, ink, stone, flat=False):
    """A button: a slab of stone (its grain: `stone`), lit from above, with its label."""
    s = Sheet(BTN_W, BTN_H)
    for y in range(BTN_H):
        for x in range(BTN_W):
            if x in (0, BTN_W - 1) or y in (0, BTN_H - 1):
                s.dot(x, y, line)
                continue
            edge = 58 if y == 1 else -46 if y >= BTN_H - 3 else 42 if x == 1 else -30 if x == BTN_W - 2 else 0
            s.dot(x, y, col, stone[y][x] // (2 if flat else 1) + (0 if flat else edge))
    return s.words(round((BTN_W - len(columns(label))) / 2), 6, label, ink)


class MainMenuMixin:
    main_menu = False                           # is it on the screen?

    # ---------- its things on the screen ----------
    def make_main_menu(self):
        rng = random.Random(9)
        root = self.mm_root = Entity(parent=camera.ui, z=-0.05, enabled=False, ignore=True)
        life = columns("LIFE SIMULATOR 3D")
        life = ["".join("#" if c >> r & 1 else "." for c in life) for r in range(7)]
        self.mm_parts = []                      # (entity, dots across, dots down, its name: _mm_lay knows its place)

        def part(name, sheet, smooth=0, z=0.0, **kw):
            e = Entity(parent=root, model="quad", z=z, name=name, **kw)
            e.model.set_texture(sheet.texture(name, smooth), 1)
            e.set_transparency(TransparencyAttrib.M_premultiplied_alpha)
            self.mm_parts.append((e, sheet.w, sheet.h, name))
            return e
        for name, sheet in (("nthu", carved(NTHU, 5, 6, PURPLE, PURPLE_D, rng)), ("life", carved(life, 3, 4, STONE, STONE_D, rng)),
                            ("left", words_sheet(tr("intro_title"), WHITE)), ("right", words_sheet(tr("mm_group"), WHITE))):
            part(name, sheet).ignore = True
        self.mm_splash = part("splash", words_sheet(tr("mm_splash"), SPLASH), smooth=8, z=-0.002)
        self.mm_splash.ignore = True
        self.mm_splash.rotation_z = -SPLASH_TURN
        stone = grain(BTN_W, BTN_H, 8, rng)
        self.mm_btns = []                       # (entity, its look: at rest, pointed at, switched off)
        for i, label in enumerate((tr("btn_start"), tr("btn_load_game"))):
            looks = [slab(label, GREY, (0, 0, 0), WHITE, stone), slab(label, BLUE, WHITE, YELLOW, stone),
                     slab(label, DARK, (0, 0, 0), (160, 160, 160), stone, flat=True)]
            e = part(f"button{i}", looks[0], z=-0.001, collider="box")
            e.on_click = lambda i=i: self.press_main_menu(i)
            self.mm_btns.append((e, [s.texture(f"button{i}_{n}") for n, s in enumerate(looks)]))
        self._mm_size, self._mm_looks = None, [None] * len(self.mm_btns)
        self.mm_at, self._mm_under = None, None                 # the button you are at: with the pointer (_mm_under), or
        #                                                         with the arrow keys

    def _mm_lay(self):
        """Put everything in its place (a new size of the window): on whole pixels, or the dots would not be square."""
        w, h = application.base.win.get_x_size(), application.base.win.get_y_size()
        if (w, h) == self._mm_size:
            return
        self._mm_size = (w, h)
        k = max(1, int(min(w / ROOM_W, h / ROOM_H)))
        for e, dw, dh, name in self.mm_parts:
            x, y = w // 2 - k * (dw // 2), h // 2                         # (its upper left corner, in pixels)
            if name == "splash":
                x, y = w // 2 + k * (SPLASH_AT[0] - dw / 2), y + k * (SPLASH_AT[1] - dh / 2)
            elif name in ("left", "right"):
                x, y = (2 * k if name == "left" else w - k * (dw + 2)), h - 10 * k
            else:
                y += k * {"nthu": NTHU_Y, "life": LIFE_Y, "button0": BTN_Y, "button1": BTN_Y + BTN_STEP}[name]
            e.scale = (k * dw / h, k * dh / h)
            e.position = ((x + k * dw / 2 - w / 2) / h, (h / 2 - y - k * dh / 2) / h, e.z)
        self._mm_splash_s = tuple(self.mm_splash.scale)

    # ---------- open, close ----------
    def open_main_menu(self):
        """The game opens: up over the campus, and everything of the game itself is off the screen."""
        self.main_menu = True
        self.inside, self.floor, self.seated = None, 0, None
        self.weather, self.typhoon, self.hour, self.shown_t = WEATHER, False, HOUR, self.day * 24 + HOUR
        self._clouds, self._drift, self._drift_h, self._sun_t = None, CLOUDS, None, -1.0
        self.rain_n = 0.0                                                 # (0: the rain of the new weather is there at once)
        self.place_menu_eye()
        self._mm_hud = [e for e in camera.ui.children if e.enabled and e is not self.mm_root and e is not self._modal_ui]
        for e in self._mm_hud:
            e.enabled = False
        self.fade = 1.0
        self.show_main_menu()

    def show_main_menu(self):
        """Its buttons (also back from the saved games)."""
        def load():
            self.open_saves("load", back=self.show_main_menu, confirm=False)
        self.mm_at = self._mm_under = None
        self.modal = dict(title=tr("intro_title"), lines=[], kind="mainmenu",
                          buttons=[(tr("btn_start"), self.reset, True), (tr("btn_load_game"), load, self.any_save())])

    def close_main_menu(self):
        """A game begins - a new one or a saved one (App3D.reset)."""
        if not self.main_menu:
            return
        self.main_menu = False
        self.mm_root.enabled = False
        for e in self._mm_hud:                                            # (from the next frame on the game shows and hides them)
            e.enabled = True
        self._clouds, self.rain_n, self.fade = None, 0.0, 0.9             # (nothing is left of the menu's weather)

    # ---------- every frame ----------
    def place_menu_eye(self):
        """You are where the camera is: who is drawn, and how finely, goes by how far from your eyes they are."""
        x, y, z = EYE
        self.walk_pos, self.pl_pos, self.eye_now = [x, z], (x, z), y
        self.cam.fyaw, self.cam.fpitch = YAW, PITCH

    def place_menu_camera(self):
        self.place_menu_eye()
        camera.position = U(*EYE)
        camera.rotation = cam_rotation(YAW, PITCH)
        camera.fov = hfov(VFOV, window.aspect_ratio)

    def place_sun(self, h, d):
        super().place_sun(*((LIGHT_HOUR, 1.0) if self.main_menu else (h, d)))

    def update_ui(self, dt):
        if not self.main_menu:
            return super().update_ui(dt)
        self.edges()
        self.fade = max(0.0, self.fade - dt * 1.6)
        self.update_main_menu()
        self.update_fx()
        self.update_dialog()
        self.sync_mouse()

    def update_main_menu(self):
        on = self.modal is not None and self.modal.get("kind") == "mainmenu"     # (not while the saved games are open)
        if self.mm_root.enabled != on:
            self.mm_root.enabled = on
        if not on:
            return
        self._mm_lay()
        under = next((i for i, (e, _t) in enumerate(self.mm_btns) if mouse.hovered_entity is e), None)
        if under != self._mm_under:                                       # (the pointer moved on to one or off it: from then on
            self._mm_under = self.mm_at = under                           #  it counts, not the arrow keys)
        for i, (e, looks) in enumerate(self.mm_btns):
            look = 2 if not self.modal["buttons"][i][2] else 1 if i == self.mm_at else 0
            if look != self._mm_looks[i]:
                self._mm_looks[i] = look
                e.model.set_texture(looks[look], 1)
        s, k = self._mm_splash_s, 1.0 + 0.045 * abs(math.sin(self.clock_t * 3.2))
        self.mm_splash.scale = (s[0] * k, s[1] * k)

    # ---------- keys, clicks ----------
    def press_main_menu(self, i):
        m = self.modal
        if m and m.get("kind") == "mainmenu" and m["buttons"][i][2]:
            m["buttons"][i][1]()

    def main_menu_key(self, key):
        """The arrow keys (or W, S, Tab) and Enter or Space; Esc: out of the game?  (The mouse: the buttons' on_click.)"""
        ok = [i for i, b in enumerate(self.modal["buttons"]) if b[2]]
        if key in ("up arrow", "w", "down arrow", "s", "tab"):
            step = -1 if key in ("up arrow", "w") else 1
            self.mm_at = ok[(ok.index(self.mm_at) + step) % len(ok)] if self.mm_at in ok else ok[0 if step > 0 else -1]
        elif key in ("enter", "space"):
            self.press_main_menu(self.mm_at if self.mm_at in ok else 0)
        elif key == "escape":
            self.modal = dict(title=tr("set_quit_title"), lines=[tr("mm_quit_q")], esc=True, back=self.show_main_menu,
                              buttons=[(tr("set_yes"), self.quit, True), (tr("set_no"), self.show_main_menu, True)])

    def do_load(self, slot):
        super().do_load(slot)
        if self.main_menu:                                                # (that save cannot be read: say so, back to the menu)
            self.info(tr("sv_title_load"), [tr("sv_bad")], then=self.show_main_menu)

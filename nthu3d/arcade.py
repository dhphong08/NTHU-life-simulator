"""The computer game on the screen: Blue Magpie (its rules are in nthu/sim_arcade.py).

A monitor in the middle of the window, over the dimmed world: the dusk sky, mountains and the city far away (the city
scrolls slowly), the stacks of textbooks, the brick path and the magpie, with the score; the try and your record are
under the monitor, beside the keys.
Each stack is one mesh (its books merged, made when the stack appears); the field is clipped to the screen (a scissor),
so the stacks slide in and out of it.  Keys (controls.on_input hands them over while a try is on screen): the jump key,
W, Up or a click flap; Esc stops playing.
"""

import math
import random

from panda3d.core import Point3
from ursina import Color, Entity, Mesh, camera

from nthu.config import GAME_TRIES
from nthu.i18n import tr
from nthu.sim_arcade import BIRD_X, FIELD_W, GAP, STACK_W

from .ui import Box, FL, FM, FS, PX, ShadowText, _c, en

SCR_W, SCR_H, GROUND_H = 700, 460, 60          # the screen, in pixels of the 1200 x 720 layout (the sky: SCR_H - GROUND_H)
BEZEL = 18
SCR_Y = 14                                     # (the screen sits a little above the middle: the hint goes below it)
UNIT = (SCR_H - GROUND_H) * PX                 # one field unit (the height of the sky) in UI units
GROUND = GROUND_H / (SCR_H - GROUND_H)         # how deep the ground is, in field units
SKY_TOP, SKY_MID, SKY_LOW = (30, 32, 80), (98, 66, 136), (250, 158, 112)
BOOK_COLS = [(196, 64, 58), (52, 110, 190), (58, 150, 96), (232, 170, 48), (124, 82, 164), (44, 56, 78), (214, 118, 58)]
BOOK_T = 0.07                                  # how thick a book is (field units)
CITY_P = 2.0                                   # the city repeats every CITY_P units (it moves at a quarter of the speed)
TILE = 0.1                                     # the stripes of the brick path
POOL = 5                                       # stacks on the screen at once (there are never more than 4)
WING_COL, BODY_COL = (24, 66, 156), (34, 98, 206)


def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _mesh(quads):
    """One mesh of many four-cornered shapes: [(corners, colour or 4 colours - one per corner)]."""
    verts, tris, cols = [], [], []
    for pts, col in quads:
        i = len(verts)
        verts += [(x, y, 0) for x, y in pts]
        cols += [_c(c) for c in col] if isinstance(col, list) else [_c(col)] * 4
        tris += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    return Mesh(vertices=verts, triangles=tris, colors=cols)


def _stack_mesh(sid, gap):
    """A pair of stacks of books (left edge at x = 0), with the gap between them around `gap`."""
    rng = random.Random(sid * 7919 + 17)
    lo, hi = gap - GAP / 2, gap + GAP / 2
    quads = []
    for y0, y1, at_gap in ((-0.04, lo, "top"), (hi, 1.04, "bottom")):
        n = max(1, round((y1 - y0) / BOOK_T))
        th = (y1 - y0) / n
        for i in range(n):
            by0, by1 = y0 + i * th + 0.002, y0 + (i + 1) * th - 0.002
            edge = (at_gap == "top" and i == n - 1) or (at_gap == "bottom" and i == 0)
            w = STACK_W if edge else STACK_W * rng.uniform(0.88, 1.0)      # (the book at the gap: the full width)
            cx = STACK_W / 2 + (0.0 if edge else rng.uniform(-1.0, 1.0) * (STACK_W - w) / 2)
            col = rng.choice(BOOK_COLS)
            x0, x1 = cx - w / 2, cx + w / 2
            quads.append((_rect(x0, by0, x1, by1), col))                                   # the spine
            quads.append((_rect(x1 - 0.014, by0, x1, by1), tuple(int(c * 0.7) for c in col)))   # its shady end
            quads.append((_rect(x0, by1 - 0.006, x1, by1), tuple(min(255, int(c * 1.25)) for c in col)))
            bx = x0 + w * rng.uniform(0.18, 0.42)
            quads.append((_rect(bx, by0 + th * 0.3, bx + w * 0.34, by1 - th * 0.3), (246, 234, 204)))   # the label
    return _mesh(quads)


def _sky_mesh():
    m = 0.45
    return _mesh([(_rect(0, -GROUND, FIELD_W, m), [SKY_LOW, SKY_LOW, SKY_MID, SKY_MID]),
                  (_rect(0, m, FIELD_W, 1.0), [SKY_MID, SKY_MID, SKY_TOP, SKY_TOP])])


def _far_mesh():
    """The stars and the mountains (they stay where they are)."""
    rng = random.Random(11)
    quads = []
    for _ in range(46):
        x, y, s = rng.uniform(0, FIELD_W), rng.uniform(0.55, 0.99), rng.uniform(0.003, 0.007)
        quads.append((_rect(x - s, y - s, x + s, y + s), (255, 250, 236, rng.randint(120, 230))))
    pts, x = [], -0.05
    while x < FIELD_W + 0.1:
        pts.append((x, 0.16 + 0.1 * math.sin(x * 3.1 + 1.0) + 0.05 * math.sin(x * 8.3) + rng.uniform(-0.01, 0.01)))
        x += 0.05
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        quads.append(([(xa, 0.0), (xb, 0.0), (xb, yb), (xa, ya)], (150, 92, 150)))
    return _mesh(quads)


def _city_mesh():
    """Two copies of the same city, side by side (the field scrolls over the first one, then starts again)."""
    quads = []
    for off in (0.0, CITY_P):
        rng = random.Random(4)
        x = 0.0
        while x < CITY_P - 0.03:
            w, h = min(rng.uniform(0.06, 0.15), CITY_P - x), rng.uniform(0.08, 0.34)
            quads.append((_rect(off + x, 0.0, off + x + w, h), (60, 44, 98)))
            wy = 0.03
            while wy < h - 0.03:
                wx = 0.015
                while wx < w - 0.02:
                    if rng.random() < 0.28:
                        quads.append((_rect(off + x + wx, wy, off + x + wx + 0.01, wy + 0.014), (255, 214, 120)))
                    wx += 0.024
                wy += 0.034
            x += w + rng.uniform(0.0, 0.03)
    return _mesh(quads)


def _ground_mesh():
    W = FIELD_W + 2 * TILE
    quads = [(_rect(0, -GROUND - 0.02, W, -0.028), (170, 86, 64)),
             (_rect(0, -0.028, W, 0.0), (86, 158, 80)),
             (_rect(0, -0.009, W, 0.0), (132, 198, 104))]
    x = 0.0
    while x < W:
        quads.append(([(x, -GROUND - 0.02), (x + 0.04, -GROUND - 0.02), (x + 0.075, -0.028), (x + 0.035, -0.028)], (144, 68, 50)))
        x += TILE
    return _mesh(quads)


def _beak():
    return Mesh(vertices=[(0, 0.5, 0), (0, -0.5, 0), (1, 0, 0)], triangles=[(0, 1, 2)])


class ArcadeUiMixin:
    def make_arcade(self):
        r = self.arc_root = Entity(parent=camera.ui, z=-1.5, enabled=False, ignore=True)
        Entity(parent=r, model="quad", scale=(4, 2), color=Color(0.02, 0.02, 0.05, 0.82), z=0.01, ignore=True)
        sw, sh = SCR_W * PX, SCR_H * PX
        cy = SCR_Y * PX
        self.arc_bezel = Box(r, edge=True, z=0.0, radius=16)
        self.arc_bezel.set(0.0, cy, sw + 2 * BEZEL * PX, sh + 2 * BEZEL * PX, (24, 26, 34), (96, 102, 128))
        Entity(parent=r, model="circle", scale=6 * PX, color=_c((90, 230, 130)), ignore=True,
               position=(sw / 2 + BEZEL * PX / 2 - 2 * PX, cy - sh / 2 - BEZEL * PX / 2, -0.005))     # the power light
        self.arc_top, self.arc_bot = cy + sh / 2, cy - sh / 2
        # the field: 1 unit = the height of the sky, (0, 0) = the left end of the ground's top
        f = Entity(parent=r, position=(-sw / 2, self.arc_bot + GROUND_H * PX, -0.01), scale=(UNIT, UNIT, 1), ignore=True)
        f.set_scissor(Point3(0, -GROUND, 0), Point3(FIELD_W, 1.0, 0))
        Entity(parent=f, model=_sky_mesh(), z=0.0, double_sided=True, ignore=True)
        Entity(parent=f, model="circle", position=(1.42, 0.8, -0.0005), scale=0.17, color=Color(1, 0.94, 0.8, 0.16), ignore=True)
        Entity(parent=f, model="circle", position=(1.42, 0.8, -0.0006), scale=0.09, color=_c((255, 242, 212)), ignore=True)
        Entity(parent=f, model=_far_mesh(), z=-0.001, double_sided=True, ignore=True)
        self.arc_city = Entity(parent=f, model=_city_mesh(), z=-0.002, double_sided=True, ignore=True)
        self.arc_stacks = [Entity(parent=f, z=-0.003, double_sided=True, enabled=False, ignore=True) for _ in range(POOL)]
        self.arc_ground = Entity(parent=f, model=_ground_mesh(), z=-0.004, double_sided=True, ignore=True)
        self.make_magpie(f)
        # the words on the screen
        self.arc_score = ShadowText(r, 3.2, z=-0.03)
        self.arc_try = ShadowText(r, FM, origin=(-0.5, 0), col=(235, 238, 250), z=-0.03)
        self.arc_rec = ShadowText(r, FM, origin=(0.5, 0), col=(255, 222, 120), z=-0.03)
        self.arc_title = ShadowText(r, 2.6, col=(150, 205, 255), z=-0.03)
        self.arc_sub = ShadowText(r, FM, col=(240, 236, 250), z=-0.03)
        self.arc_ready = ShadowText(r, FL, col=(255, 236, 150), z=-0.03)
        self.arc_hint = ShadowText(r, FS, col=(200, 206, 222), z=-0.03)
        self._arc_game, self._arc_slot = None, {}

    def make_magpie(self, f):
        """A Taiwan blue magpie, looking right: blue body, black head, red beak, a long tail with a white tip."""
        b = self.arc_bird = Entity(parent=f, x=BIRD_X, z=-0.006, ignore=True)
        tail = Entity(parent=b, position=(-0.028, -0.004, 0.002), rotation_z=10, ignore=True)
        for x, w, col in ((-0.045, 0.09, BODY_COL), (-0.084, 0.012, (20, 22, 30)), (-0.095, 0.012, (250, 250, 252))):
            Entity(parent=tail, model="quad", x=x, scale=(w, 0.02), color=_c(col), ignore=True)

        def part(model, pos, scale, col, z):
            return Entity(parent=b, model=model, position=(pos[0], pos[1], z), scale=scale, color=_c(col), ignore=True,
                          double_sided=True)
        part("circle", (0.0, 0.0), (0.08, 0.062), BODY_COL, 0.0)
        part("circle", (0.006, -0.014), (0.052, 0.026), (112, 162, 236), -0.001)
        part("circle", (0.03, 0.014), 0.047, (22, 24, 34), -0.0015)
        part("circle", (0.038, 0.02), 0.017, (250, 214, 70), -0.002)
        part("circle", (0.041, 0.02), 0.008, (10, 10, 14), -0.0025)
        part(_beak(), (0.05, 0.01), (0.032, 0.018), (226, 50, 40), -0.0015)
        self.arc_wing = Entity(parent=b, position=(-0.004, 0.006, -0.003), ignore=True)
        Entity(parent=self.arc_wing, model="circle", x=-0.02, scale=(0.056, 0.026), color=_c(WING_COL), ignore=True)

    def arcade_key(self, key):
        """A key or click while a try is on screen."""
        if key == "escape":
            return self.arcade_stop()
        if key in ("left mouse down", "up arrow") or self.action_of(key) in ("jump", "forward"):
            self.arcade_flap()

    def update_arcade(self):
        a = self.arcade
        en(self.arc_root, a is not None)
        if a is None:
            self._arc_game = None
            return
        g = a["game"]
        if g is not self._arc_game:                       # a new try: new stacks
            self._arc_game, self._arc_slot = g, {}
        live = {s["id"] for s in g.stacks}
        for sid in [k for k in self._arc_slot if k not in live]:
            del self._arc_slot[sid]
        used = set(self._arc_slot.values())
        for s in g.stacks:
            k = self._arc_slot.get(s["id"])
            if k is None:
                free = [i for i in range(POOL) if i not in used]
                if not free:
                    continue
                k = self._arc_slot[s["id"]] = free[0]
                used.add(k)
                self.arc_stacks[k].model = _stack_mesh(s["id"], s["gap"])
            self.arc_stacks[k].x = s["x"]
        for i, e in enumerate(self.arc_stacks):
            en(e, i in used)
        self.arc_city.x = -((g.scroll * 0.25) % CITY_P)
        self.arc_ground.x = -(g.scroll % TILE)
        # the magpie: nose up after a flap, diving as it falls; the wing beats after a flap (and while it waits)
        b = self.arc_bird
        b.y = g.y
        tilt = 0.0 if g.state == "ready" else (-1.35 if g.state in ("fall", "over") else max(-1.35, min(0.45, g.vy * 0.85)))
        b.rotation_z = -math.degrees(tilt)
        since = g.t - g.flap_t
        if g.state == "ready":
            wing = 30.0 * math.sin(g.t * 9.0)
        elif g.state == "play" and since < 0.32:
            wing = 45.0 * math.sin(since * math.pi / 0.16)
        else:
            wing = -12.0 if g.state == "play" else 20.0
        self.arc_wing.rotation_z = -wing
        # the words
        top, bot = self.arc_top, self.arc_bot
        ready = g.state == "ready"
        self.arc_score.set(str(g.score), 0.0, top - 52 * PX)
        self.arc_score.show(not ready)
        # the try and your record go under the monitor, on the line of the keys (inside it the stacks ran under them)
        foot, edge = bot - (BEZEL + 18) * PX, (SCR_W / 2 + BEZEL) * PX
        self.arc_try.set(tr("arc_try", i=a["i"], n=GAME_TRIES), -edge, foot)
        self.arc_rec.set(tr("arc_best", b=self.arcade_best), edge, foot)
        for st in (self.arc_try, self.arc_rec):
            st.show(True)
        self.arc_title.set(tr("arc_name"), 0.0, top - 78 * PX)
        self.arc_sub.set(tr("arc_sub"), 0.0, top - 122 * PX)
        self.arc_ready.set(tr("arc_ready"), 0.0, bot + (GROUND_H + 46) * PX)
        for st in (self.arc_title, self.arc_sub):
            st.show(ready)
        self.arc_ready.show(ready and int(g.t * 2.2) % 3 != 2)
        self.arc_hint.set(tr("arc_hint"), 0.0, foot)
        self.arc_hint.show(True)

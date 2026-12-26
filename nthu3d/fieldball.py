"""The ball on the Sports Field on the screen (its rules: nthu/fieldball.py): the ball itself - white, its black
patches turning as it rolls -, a line at the bottom when it is at your feet, the power bar while you load a kick,
and GOAL! when one goes in.  The left mouse button kicks while the ball is near (otherwise it does what it always
does: picks a building to show the way to)."""

import math

from ursina import Entity, camera

from nthu.fieldball import R
from nthu.i18n import tr

from .humans import q_axis, q_mul, q_rot
from .penalty import PATCHES
from .ui import Box, FS, FXL, PX, ShadowText, en

BAR_W, BAR_H = 240, 12
GOAL_SHOW = 1.8                                 # seconds GOAL! stays up


class FieldBallUiMixin:
    def make_fieldball(self):
        r = self.fb_root = Entity(parent=camera.ui, z=-0.55, enabled=True, ignore=True)
        self.fb_hint_box = Box(r, edge=True, z=-0.004, radius=8)
        self.fb_hint = ShadowText(r, FS, origin=(-0.5, 0), col=(235, 238, 250), z=-0.01)
        self.fb_bar = Box(r, edge=True, z=-0.005, radius=4)
        self.fb_fill = Box(r, z=-0.008, radius=4)
        self.fb_big = ShadowText(r, FXL * 2.0, z=-0.01)
        self._fb_q = (0.0, 0.0, 0.0, 1.0)
        self._fb_last = None                    # (where the ball was last frame: it turns as it goes)
        self._fb_me = None                      # (where you were: how fast you walk into it)

    def fb_can(self):
        """May you play with the ball now (on foot, on the field, nothing else on)?"""
        return (self.loc == "grass" and not self.inside and not self.biking and not self.modal and not self.act and
                not self.anim and not self.pen and not self.ft and not self.over and self.seated is None and
                not self.ground_sit and self.fall_t <= 0 and self.cam.fp and not self.show_map and not self.show_panel)

    # ---------- every frame (the world is not waiting: app.update) ----------
    def fb_frame(self, dt):
        frozen = self.modal or self.act or self.anim or self.pen or self.ft or self.over
        x, z = self.pl_pos
        me = self._fb_me
        self._fb_me = (x, z)
        if frozen or dt <= 0.0:
            self.fb_charge = None
            return
        vx, vz = ((x - me[0]) / dt, (z - me[1]) / dt) if me else (0.0, 0.0)
        if math.hypot(vx, vz) > 12.0:                           # (a jump across the map: no speed)
            vx = vz = 0.0
        here = self.fb_can()
        if not here:
            self.fb_charge = None
        self.fb_tick(dt, x, z, vx, vz, here)

    def fb_mouse(self, key):
        """The left button: load a kick / kick (True), or leave it to the rest of the controls (False)."""
        x, z = self.pl_pos
        if key == "left mouse down":
            return self.fb_can() and self.fb_press(x, z)
        if key == "left mouse up" and self.fb_charge is not None:
            c = self.cam
            return self.fb_release(x, z, c.fyaw, c.fpitch)
        return False

    # ---------- the screen ----------
    def update_fieldball(self):
        cx, bot, top = self.hud_cx, self.B_, self.T
        near = self.fb_can() and not self.petting and self.fb_near(*self.pl_pos) and not self.fb.net   # (a dog: its own line)
        loading = self.fb_charge is not None
        y = bot + 132 * PX
        if near and not loading:
            t = tr("fb_hint")
            w = self.text_w(t, FS) + 24 * PX
            self.fb_hint_box.set(cx, y, w, 28 * PX, (14, 16, 24, 210), (120, 200, 255))
            self.fb_hint.set(t, cx - w / 2 + 12 * PX, y)
        self.fb_hint_box.show(near and not loading)
        self.fb_hint.show(near and not loading)
        p = self.fb_power()
        self.fb_bar.set(cx, y, BAR_W * PX, BAR_H * PX, (24, 26, 34), (96, 102, 128))
        fw = max(1e-4, BAR_W * PX * p)
        col = (90, 220, 120) if p < 0.55 else ((250, 210, 70) if p < 0.85 else (240, 90, 70))
        self.fb_fill.set(cx - BAR_W * PX / 2 + fw / 2, y, fw, (BAR_H - 4) * PX, col)
        self.fb_bar.show(loading)
        self.fb_fill.show(loading and p > 0.0)
        gt = self.fb_goal_t
        if 0.0 <= gt < GOAL_SHOW and not self.modal and not self.act:
            pop = min(1.0, gt / 0.18)
            self.fb_big.tx.scale = self.fb_big.sh.scale = FXL * (1.3 + 0.7 * pop)
            self.fb_big.set(tr("fb_goal"), cx, top - 200 * PX, (110, 230, 120))
            self.fb_big.show(True)
        else:
            self.fb_big.show(False)
        en(self.fb_root, not self.show_map)

    # ---------- the ball ----------
    def fb_draw(self):
        if self.inside or self.pen or self.act:
            return
        b = self.fb.pos
        last = self._fb_last
        self._fb_last = (b[0], b[1], b[2])
        if last is not None:                                    # it rolls: it turns about the level line across its way
            dx, dz = b[0] - last[0], b[2] - last[2]
            d = math.hypot(dx, dz)
            if 1e-5 < d < 3.0:
                self._fb_q = q_mul(q_axis(dz / d, 0.0, -dx / d, d / R), self._fb_q)
        if self.seen(b[0], b[2], 90.0) is None:
            return
        c = (b[0], b[1], b[2])
        self.round.ball(c, 2 * R, (246, 246, 246))
        q = self._fb_q
        for p in PATCHES:
            n = math.sqrt(p[0] * p[0] + p[1] * p[1] + p[2] * p[2])
            d = q_rot(q, (p[0] / n, p[1] / n, p[2] / n))
            self.round.ball((c[0] + d[0] * 0.075, c[1] + d[1] * 0.075, c[2] + d[2] * 0.075), 0.08, (30, 30, 34))

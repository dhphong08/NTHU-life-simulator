"""Penalties at the Sports Field on the screen (the rules: nthu/penalty.py).

The camera stands behind you at the penalty spot of the north goal; the keeper waits on his line.  A yellow ring on
the goal is where you aim - the mouse moves it (the cursor is hidden and held, as when you look around), so do the
walking keys; hold the left button or Space to load the kick (the bar at the bottom), let go to shoot.  You run up and
strike, the keeper dives (the whole body turned over at his feet: Humans.pose's `change`), the ball spins on its way;
GOAL / SAVED / POST / MISSED, then the next kick.  The row of balls at the top: the kicks so far.  Esc stops.
"""

import math

from ursina import Entity, camera

from nthu.config import PEN_KICKS
from nthu.i18n import tr
from nthu.penalty import GOAL_X, GOAL_Z, R, SPOT_W
from nthu.rig import FOOT_Y, PEOPLE_K, STAND_HIP, make_pose

from .batch import RING_T
from .humans import q_axis, q_mul, q_rot
from .ui import Box, FL, FS, FXL, PX, ShadowText, en

K = PEOPLE_K
AIM_MOUSE = 6.0                                 # metres of the goal per screen height the mouse moves
AIM_KEYS = 2.4                                  # ... per second a walking key is held
CAM = dict(target=(0.0, 1.0, SPOT_W - 1.4), yaw=0.15, pitch=0.22, dist=6.0)   # (goal coordinates; the orbit camera,
#                                                                                     a little to your right)
RESULT_COL = {"goal": (110, 230, 120), "saved": (255, 120, 90), "post": (255, 200, 80), "wide": (255, 120, 90),
              "over": (255, 120, 90)}
KEEPER_LOOK = ("pen_keeper", (56, 178, 74), (28, 28, 34), (20, 20, 20), ("m_tee",))   # green jersey, black shorts
PATCHES = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (.6, .6, .5), (-.6, .6, -.5), (.6, -.6, -.5),
           (-.6, -.6, .5))
BAR_W, BAR_H = 300, 14


def W(u, w):
    """Goal coordinates -> the world's (x, z)."""
    return GOAL_X + u, GOAL_Z + w


def mixv(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def ease(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3.0 - 2.0 * k)


def kicker_pose(k, t, result):
    """You, facing the goal (local x = your left, z = forward): standing to aim (k = 0), the run-up (0..1), the
    strike - the right foot back, through the ball at k = 1, the follow-through - and standing again (2); then glad or
    not, by the result."""
    stand_l, stand_r = (0.17 * 0.55, FOOT_Y * K, 0.0), (-0.17 * 0.55, FOOT_Y * K, 0.0)
    if k <= 0.0:                                                # waiting, the weight on the toes
        b = 0.012 * math.sin(t * 2.2)
        return make_pose(hip=(0.0, STAND_HIP - 0.03 + b, 0.0), lean=0.1, nod=0.05,
                         arms=(("fk", 0.12, 0.28, 0.35), ("fk", 0.12, 0.28, 0.35)),
                         legs=(("ik", stand_l, (0.0, 0.3, 1.0)), ("ik", stand_r, (0.0, 0.3, 1.0))))
    plant_l = (0.26, FOOT_Y * K, 0.0)                         # (the ball: 0.3 to your right, 0.15 ahead)
    if k < 0.8:                                                 # running up: strides, arms swinging
        ph = k / 0.8 * 2.0 * math.pi
        s = math.sin(ph)
        fl = (0.12, 0.04 + 0.28 * max(0.0, s), 0.35 * s)
        fr = (-0.12, 0.04 + 0.28 * max(0.0, -s), -0.35 * s)
        return make_pose(hip=(0.0, STAND_HIP - 0.06, 0.0), lean=0.18, nod=0.25, mouth=0.4,
                         arms=(("fk", 0.25 - 0.7 * s, 0.15, 1.3), ("fk", 0.25 + 0.7 * s, 0.15, 1.3)),
                         legs=(("ik", fl, (0.0, 0.3, 1.0)), ("ik", fr, (0.0, 0.3, 1.0))))
    back, hit, follow, down = (-0.22, 0.42, -0.5), (-0.30, 0.13, 0.12), (-0.24, 0.6, 0.62), (-0.18, FOOT_Y * K, 0.35)
    if k < 1.0:
        fr = mixv(back, hit, ease((k - 0.8) / 0.2))
    elif k < 1.45:
        fr = mixv(hit, follow, ease((k - 1.0) / 0.45))
    else:
        fr = mixv(follow, down, ease((k - 1.45) / 0.55))
    lean = 0.05 - 0.14 * max(0.0, 1.0 - abs(k - 1.05) / 0.35)  # (leaning back a little as the foot goes through)
    arms = (("fk", 0.5, 1.0, 0.4), ("fk", 0.1 + 0.6 * ease((k - 0.9) / 0.3), 0.5, 0.5))
    nod = 0.55 if k < 1.15 else 0.15                            # (eyes on the ball, then up after it)
    if result and k >= 2.0:
        if result == "goal":                                    # both fists up
            pump = 0.25 * math.sin(t * 9.0)
            arms = (("fk", 2.7 + pump, 0.35, 0.5), ("fk", 2.7 - pump, 0.35, 0.5))
            return make_pose(hip=(0.0, STAND_HIP - 0.02, 0.0), lean=-0.05, nod=-0.15, mouth=0.8, arms=arms,
                             legs=(("ik", plant_l, (0.0, 0.3, 1.0)), ("ik", down, (0.0, 0.3, 1.0))))
        arms = (("ik", (0.1, 1.72 * K / 0.893, 0.02), (1.0, 0.3, 0.0)), ("ik", (-0.1, 1.72 * K / 0.893, 0.02), (-1.0, 0.3, 0.0)))
        return make_pose(hip=(0.0, STAND_HIP - 0.03, 0.0), lean=0.12, nod=0.3, arms=arms,      # (hands on the head)
                         legs=(("ik", plant_l, (0.0, 0.3, 1.0)), ("ik", down, (0.0, 0.3, 1.0))))
    return make_pose(hip=(0.0, STAND_HIP - 0.07, 0.0), lean=lean, nod=nod, arms=arms,
                     legs=(("ik", plant_l, (0.0, 0.3, 1.0)), ("ik", fr, (0.0, 0.3, 1.0))))


def keeper_pose(p, side, t):
    """The keeper facing you (local x = his left = east): ready - knees bent, hands out - or diving (arms up beside
    the head, the body straight: the roll comes from keeper_change), or in the middle (a jump, arms out)."""
    if p <= 0.0:
        b = 0.015 * math.sin(t * 4.6)
        return make_pose(hip=(0.0, STAND_HIP - 0.2 + b, -0.04), lean=0.32, nod=-0.2,
                         arms=(("fk", 0.75, 0.75, 0.5), ("fk", 0.75, 0.75, 0.5)),
                         legs=(("ik", (0.3, FOOT_Y * K, 0.05), (0.3, 0.3, 1.0)), ("ik", (-0.3, FOOT_Y * K, 0.05), (-0.3, 0.3, 1.0))))
    if side == 0:
        k = ease(p * 2.0)
        return make_pose(hip=(0.0, STAND_HIP - 0.2 * (1.0 - k), 0.0), lean=0.32 * (1.0 - k), nod=-0.2,
                         arms=(("fk", 0.75 + 0.6 * k, 0.75 + 0.8 * k, 0.5 - 0.4 * k), ("fk", 0.75 + 0.6 * k, 0.75 + 0.8 * k, 0.5 - 0.4 * k)),
                         legs=(("ik", (0.3, FOOT_Y * K, 0.0), (0.3, 0.3, 1.0)), ("ik", (-0.3, FOOT_Y * K, 0.0), (-0.3, 0.3, 1.0))))
    k = ease(p * 2.5)
    lead = (("fk", 0.75 + 2.25 * k, 0.75 - 0.55 * k, 0.5 - 0.45 * k))      # (both arms up beside the head)
    return make_pose(hip=(0.0, STAND_HIP - 0.2 * (1.0 - k), 0.0), lean=0.32 * (1.0 - k), nod=-0.2 * (1.0 - k),
                     arms=(lead, lead),
                     legs=(("ik", (0.3 - 0.12 * k, FOOT_Y * K, 0.0), (0.3, 0.3, 1.0)),
                           ("ik", (-0.3 + 0.12 * k, FOOT_Y * K, 0.0), (-0.3, 0.3, 1.0))))


def keeper_change(lean):
    """Humans.pose's change: the whole body turned over at the feet, towards his left (lean > 0) or right."""
    q = q_axis(0.0, 0.0, 1.0, -lean)

    def change(bones, _sk):
        for i, (qb, p) in enumerate(bones):
            bones[i] = (q_mul(q, qb), q_rot(q, p))
    return change


class PenaltyUiMixin:
    # ---------- the heads-up display ----------
    def make_penalty(self):
        r = self.pen_root = Entity(parent=camera.ui, z=-0.6, enabled=False, ignore=True)
        self.pen_title = ShadowText(r, FL, col=(150, 205, 255), z=-0.01)
        self.pen_goals = ShadowText(r, FL, col=(255, 236, 150), z=-0.01)
        self.pen_balls = [Box(r, edge=True, z=-0.005, radius=9) for _ in range(PEN_KICKS)]
        self.pen_bar = Box(r, edge=True, z=-0.005, radius=4)
        self.pen_fill = Box(r, z=-0.008, radius=4)
        self.pen_bar_lab = ShadowText(r, FS, col=(235, 238, 250), z=-0.01)
        self.pen_hint = ShadowText(r, FS, col=(210, 214, 228), z=-0.01)
        self.pen_big = ShadowText(r, FXL * 2.0, z=-0.01)
        self._pen_cam = None

    def update_penalty(self):
        g = self.pen
        on = bool(g) and self.pen_on()
        en(self.pen_root, on)
        if not on:
            return
        k = g.kick
        cx, top, bot = self.hud_cx, self.T, self.B_
        self.pen_title.set(tr("pen_title", i=min(len(g.results) + 1, PEN_KICKS), n=PEN_KICKS), cx, top - 24 * PX)
        self.pen_title.show(True)
        for i, b in enumerate(self.pen_balls):                 # the kicks so far: green a goal, red not
            res = g.results[i] if i < len(g.results) else None
            fill = (60, 64, 80) if res is None else ((70, 200, 90) if res == "goal" else (215, 70, 60))
            edge = (255, 236, 150) if i == len(g.results) else (20, 22, 30)
            b.set(cx + (i - (PEN_KICKS - 1) / 2) * 30 * PX, top - 54 * PX, 18 * PX, 18 * PX, fill, edge)
            b.show(True)
        self.pen_goals.set(tr("pen_goals", g=g.goals, b=self.pen_best), cx, top - 82 * PX)
        self.pen_goals.show(True)
        aiming = k.state == "aim"
        y = bot + 74 * PX
        self.pen_bar.set(cx, y, BAR_W * PX, BAR_H * PX, (24, 26, 34), (96, 102, 128))
        p = k.power
        fw = max(1e-4, BAR_W * PX * p)
        col = (90, 220, 120) if p < 0.55 else ((250, 210, 70) if p < 0.82 else (240, 90, 70))
        self.pen_fill.set(cx - BAR_W * PX / 2 + fw / 2, y, fw, BAR_H * PX, col)
        self.pen_bar.show(aiming or k.state == "run")
        self.pen_fill.show((aiming or k.state == "run") and p > 0.0)
        self.pen_bar_lab.set(tr("pen_power"), cx - BAR_W * PX / 2 - 40 * PX, y)
        self.pen_bar_lab.show(aiming or k.state == "run")
        self.pen_hint.set(tr("pen_hint"), cx, bot + 44 * PX)
        self.pen_hint.show(aiming)
        if k.state == "result" and k.result:
            pop = min(1.0, k.t / 0.18)
            self.pen_big.tx.scale = self.pen_big.sh.scale = FXL * (1.3 + 0.7 * pop)
            self.pen_big.set(tr("pen_" + k.result), cx, top - 220 * PX, RESULT_COL[k.result])
            self.pen_big.show(True)
        else:
            self.pen_big.show(False)

    # ---------- the camera (place_camera puts it where the orbit camera says) ----------
    def pen_camera(self):
        c = self.cam
        if self.pen and self._pen_cam is None:                 # (the kicks begin: keep the view to go back to)
            self._pen_cam = (c.fp, c.fyaw, c.fpitch, c.yaw, c.pitch, c.dist, list(c.target), c.follow, c.dist_min, self.show_panel)
            self.prompt, self.show_panel, self.show_map = None, False, False    # (the panel would keep the cursor free)
        elif not self.pen and self._pen_cam is not None:       # (they are over: back to your eyes, at the spot)
            c.fp, c.fyaw, c.fpitch, c.yaw, c.pitch, c.dist, tgt, c.follow, c.dist_min, self.show_panel = self._pen_cam
            c.target = list(tgt)
            self._pen_cam = None
            x, z = W(*self.pen_stand)
            self.walk_pos = [x, z]
            self.pl_pos = (x, z)
            c.fyaw, self.yaw_goal = 0.0, None                   # (looking at the goal)
            return
        if not self.pen:
            return
        tu, ty, tw = CAM["target"]
        x, z = W(tu, tw)
        c.fp, c.follow, c.dist_min = False, False, 1.0
        c.target = [x, ty, z]
        c.yaw, c.pitch, c.dist = CAM["yaw"], CAM["pitch"], CAM["dist"]
        (u, w), _k = self.pen.kick.you()
        self.pen_stand = (u, w)
        self.pl_pos = W(u, w)
        self.pl_head = math.pi

    # ---------- the mouse and the keys ----------
    def pen_key(self, key):
        if key == "escape":
            return self.pen_stop()
        k = self.pen.kick
        if key in ("left mouse down", "space") or self.action_of(key) == "jump":
            k.press()
        elif key in ("left mouse up", "space up") or (key.endswith(" up") and self.action_of(key[:-3]) == "jump"):
            k.release()

    def pen_look(self, v):
        """The mouse moved (screen heights): the aim moves over the goal."""
        k = self.pen.kick
        k.move_aim(v[0] * AIM_MOUSE * self.sens, v[1] * AIM_MOUSE * self.sens)

    def pen_keys(self, dt):
        k = self.pen.kick
        du = self.held("right") - self.held("left")
        dy = self.held("forward") - self.held("back")
        if du or dy:
            k.move_aim(du * AIM_KEYS * dt, dy * AIM_KEYS * dt)

    # ---------- you, the keeper, the ball, the aim ----------
    def pen_draw(self):
        g = self.pen
        if not g:
            return
        k = g.kick
        t = k.clock
        (u, w), kk = k.you()
        x, z = W(u, w)
        lk = self.my_look(self.outfit, self.me)
        self.rig(kicker_pose(kk, t, k.result), lk, x, z, math.pi, near=True)
        fu, fy, lean, p = k.keeper()
        kx, kz = W(fu, 0.3)
        klk = self.look_for(*KEEPER_LOOK, False)
        row = self.humans.pose(klk.sex, keeper_pose(p, k.side if k.dive > 0 else 0, t), keeper_change(lean) if lean else None)
        self.human(klk, kx, kz, 0.0, row, y=fy, near=True, smile=0.0, mouth=0.5 if p > 0.3 else 0.0)
        bu, by, bw = k.ball                                    # the ball, its black patches turning as it rolls / flies
        bx, bz = W(bu, bw)
        self.round.ball((bx, by, bz), 2 * R, (246, 246, 246))
        cs, sn = math.cos(-k.spin), math.sin(-k.spin)
        for px, py, pz in PATCHES:
            qy, qz = py * cs - pz * sn, py * sn + pz * cs
            self.round.ball((bx + px * 0.085, by + qy * 0.085, bz + qz * 0.085), 0.075, (30, 30, 34))
        if k.state in ("aim", "run"):                          # the ring you aim with, on the goal
            ax, az = W(k.aim[0], 0.02)
            ay = max(0.26, k.aim[1])
            r0, tw = 0.24, 0.035
            kr = tw * 0.5 / (RING_T * r0)
            col = (255, 214, 60) if k.state == "aim" else (255, 240, 170)
            self.round.rings.raw(ax, ay, az, 0.0, 0.0, r0 * kr, r0, 0.0, 0.0, 0.0, r0, 0.0, col[0] / 255.0, col[1] / 255.0,
                                 col[2] / 255.0, 1.0)
            self.round.ball((ax, ay, az), 0.06, col, 1.0)

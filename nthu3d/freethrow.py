"""Free throws in the Gymnasium's basketball hall on the screen (the rules: nthu/freethrow.py) - and the hall's two
rims with their nets, drawn every frame while you are in it (they are not boxes: a ring, strings that swing).

The camera stands behind you at the free-throw line of the west hoop.  A yellow mark over the rim is where you aim -
it starts off the middle and wavers; the mouse (the cursor is hidden and held) or the walking keys bring it back.
Hold the left button or Space: the knees bend and the bar at the bottom fills (and empties again, held on); let go
in its green.  You rise and shoot, the ball spins back on its way; SWISH / BANK SHOT / IN / OFF THE RIM / MISSED /
AIRBALL, then the next shot.  The row of balls at the top: the shots so far.  Esc stops.
"""

import math

from ursina import Entity, camera

from nthu.config import FT_SHOTS
from nthu.freethrow import GREEN, HEAD, NET_L, R, RIM, RIM_T, ROOM, STAND
from nthu.i18n import tr
from nthu.interiors import BB_CZ, BB_HOOP, BB_RIM_R, BB_RIM_Y
from nthu.rig import FOOT_Y, PEOPLE_K, STAND_HIP, make_pose

from .batch import RING_T
from .ui import Box, FL, FS, FXL, PX, ShadowText, en

K = PEOPLE_K
AIM_MOUSE = 1.0                                 # metres across the rim per screen height the mouse moves
AIM_KEYS = 0.5                                  # ... per second a walking key is held
CAM = dict(ahead=2.3, y=2.05, yaw=0.13, pitch=0.24, dist=7.0)   # (the orbit camera: its target this far in front of
#                                                                   you at this height; a little to your right)
RESULT_COL = {"swish": (110, 230, 120), "bank": (110, 230, 120), "in": (110, 230, 120), "rim": (255, 160, 90),
              "board": (255, 160, 90), "air": (255, 120, 90)}
BALL_COL, SEAM_COL, RIM_COL, NET_COL = (222, 108, 40), (34, 24, 20), (236, 104, 30), (244, 244, 244)
HOLD, SET, REL = (-0.02, 1.12, 0.32), (-0.04, 1.55, 0.24), (-0.04, 2.10, 0.30)   # the ball: at the chest, on the way
#                                                                                     up, as it leaves the hands (local)
BAR_W, BAR_H = 300, 14
NET_N = 12                                      # strings round a net
NET_LEVELS = ((BB_RIM_R - 0.01, 0.0), (0.19, 0.15), (0.16, 0.29), (0.14, NET_L))   # (radius, depth below the rim)


def mixv(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def ease(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3.0 - 2.0 * k)


def ball_local(s):
    """Where the ball is in your hands (local metres), or None once it has left them."""
    k = s.arms()
    if k >= 1.0:
        return None
    dip = s.dip() * 0.12
    if k <= 0.0:
        return (HOLD[0], HOLD[1] - dip, HOLD[2])
    if k < 0.5:
        p = mixv(HOLD, SET, ease(k / 0.5))
    else:
        p = mixv(SET, REL, ease((k - 0.5) / 0.5))
    return (p[0], p[1] - dip, p[2])


def shooter_pose(s, t, result):
    """You at the line, facing the hoop (local x = your left, z = forward): the ball at the chest, the knees bending
    while you load the shot, up on the toes and the arms up as it goes, the wrist left hanging (the follow-through);
    then glad or not."""
    dip = s.dip()
    k = s.arms()
    legs = (("ik", (0.17, FOOT_Y * K, -0.02), (0.15, 0.3, 1.0)), ("ik", (-0.15, FOOT_Y * K, 0.06), (-0.15, 0.3, 1.0)))
    hip = (0.0, STAND_HIP - 0.015 - 0.12 * dip, 0.0)
    b = ball_local(s)
    if b is not None:
        arms = (("ik", (b[0] + 0.12, b[1] - 0.02, b[2] - 0.03), (1.0, -0.3, -0.3)),
                ("ik", (b[0] - 0.02, b[1] - 0.11, b[2] - 0.07), (-1.0, -0.6, -0.2)))
        rise = 0.04 * ease((k - 0.6) / 0.4) if k > 0.6 else 0.0
        return make_pose(hip=(0.0, hip[1] + rise, 0.0), lean=0.05 + 0.06 * dip, nod=-0.12 if k < 0.5 else -0.2,
                         arms=arms, legs=legs, feet=(0.6 * rise / 0.04, 0.6 * rise / 0.04))
    if result and k >= 2.0:
        if result in ("swish", "bank", "in"):                  # both fists up
            pump = 0.25 * math.sin(t * 9.0)
            arms = (("fk", 2.7 + pump, 0.35, 0.5), ("fk", 2.7 - pump, 0.35, 0.5))
            return make_pose(hip=(0.0, STAND_HIP - 0.02, 0.0), lean=-0.05, nod=-0.15, mouth=0.8, arms=arms, legs=legs)
        arms = (("ik", (0.1, 1.72 * K / 0.893, 0.02), (1.0, 0.3, 0.0)), ("ik", (-0.1, 1.72 * K / 0.893, 0.02), (-1.0, 0.3, 0.0)))
        return make_pose(hip=(0.0, STAND_HIP - 0.03, 0.0), lean=0.12, nod=0.3, arms=arms, legs=legs)   # (hands on the head)
    down = ease((k - 1.55) / 0.45)                              # the follow-through: held, then the arms come down
    r_hand = mixv((-0.05, 2.0, 0.42), (-0.2, 1.0, 0.25), down)
    l_hand = mixv((0.12, 1.86, 0.3), (0.2, 1.0, 0.2), down)
    rise = 0.04 * (1.0 - ease((k - 1.0) / 0.25))
    return make_pose(hip=(0.0, STAND_HIP - 0.015 + rise, 0.0), lean=0.03, nod=-0.2, arms=(("ik", l_hand, (1.0, -0.3, -0.3)),
                     ("ik", r_hand, (-1.0, -0.6, -0.2))), legs=legs, feet=(rise / 0.04 * 0.6, rise / 0.04 * 0.6))


def LW(p):
    """Local metres at the line -> the room's coordinates."""
    cs, sn = math.cos(HEAD), math.sin(HEAD)
    return (STAND[0] + p[0] * cs + p[2] * sn, p[1], STAND[1] - p[0] * sn + p[2] * cs)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


class FreeThrowUiMixin:
    # ---------- the heads-up display ----------
    def make_freethrow(self):
        r = self.ft_root = Entity(parent=camera.ui, z=-0.6, enabled=False, ignore=True)
        self.ft_title = ShadowText(r, FL, col=(150, 205, 255), z=-0.01)
        self.ft_score = ShadowText(r, FL, col=(255, 236, 150), z=-0.01)
        self.ft_balls = [Box(r, edge=True, z=-0.005, radius=7) for _ in range(FT_SHOTS)]
        self.ft_bar = Box(r, edge=True, z=-0.005, radius=4)
        self.ft_green = Box(r, z=-0.006, radius=2)
        self.ft_fill = Box(r, z=-0.008, radius=4)
        self.ft_bar_lab = ShadowText(r, FS, col=(235, 238, 250), z=-0.01)
        self.ft_hint = ShadowText(r, FS, col=(210, 214, 228), z=-0.01)
        self.ft_big = ShadowText(r, FXL * 2.0, z=-0.01)
        self._ft_cam = None

    def update_freethrow(self):
        g = self.ft
        on = bool(g) and self.ft_on()
        en(self.ft_root, on)
        if not on:
            return
        s = g.shot
        cx, top, bot = self.hud_cx, self.T, self.B_
        self.ft_title.set(tr("ft_title", i=min(len(g.results) + 1, FT_SHOTS), n=FT_SHOTS), cx, top - 24 * PX)
        self.ft_title.show(True)
        for i, b in enumerate(self.ft_balls):                  # the shots so far: green a basket, red not
            res = g.results[i] if i < len(g.results) else None
            fill = (60, 64, 80) if res is None else ((70, 200, 90) if res in ("swish", "bank", "in") else (215, 70, 60))
            edge = (255, 236, 150) if i == len(g.results) else (20, 22, 30)
            b.set(cx + (i - (FT_SHOTS - 1) / 2) * 24 * PX, top - 54 * PX, 15 * PX, 15 * PX, fill, edge)
            b.show(True)
        self.ft_score.set(tr("ft_score", g=g.baskets, b=self.ft_best), cx, top - 82 * PX)
        self.ft_score.show(True)
        bar = s.state in ("aim", "shoot")
        y = bot + 74 * PX
        x0 = cx - BAR_W * PX / 2
        self.ft_bar.set(cx, y, BAR_W * PX, BAR_H * PX, (24, 26, 34), (96, 102, 128))
        g0, g1 = GREEN
        self.ft_green.set(x0 + BAR_W * PX * (g0 + g1) / 2, y, BAR_W * PX * (g1 - g0), (BAR_H - 4) * PX, (40, 120, 60))
        p = s.power
        fw = max(1e-4, BAR_W * PX * p)
        col = (120, 235, 140) if g0 <= p <= g1 else (250, 210, 70)
        self.ft_fill.set(x0 + fw / 2, y, fw, (BAR_H - 6) * PX, col)
        self.ft_bar.show(bar)
        self.ft_green.show(bar)
        self.ft_fill.show(bar and p > 0.0)
        self.ft_bar_lab.set(tr("pen_power"), x0 - 40 * PX, y)
        self.ft_bar_lab.show(bar)
        self.ft_hint.set(tr("ft_hint"), cx, bot + 44 * PX)
        self.ft_hint.show(s.state == "aim")
        if s.state == "result" and s.result:
            pop = min(1.0, s.t / 0.18)
            self.ft_big.tx.scale = self.ft_big.sh.scale = FXL * (1.3 + 0.7 * pop)
            self.ft_big.set(tr("ft_" + s.result), cx, top - 220 * PX, RESULT_COL[s.result])
            self.ft_big.show(True)
        else:
            self.ft_big.show(False)

    # ---------- the camera (place_camera puts it where the orbit camera says) ----------
    def ft_camera(self):
        c = self.cam
        if self.ft and self._ft_cam is None:                   # (the shots begin: keep the view to go back to)
            self._ft_cam = (c.fp, c.fyaw, c.fpitch, c.yaw, c.pitch, c.dist, list(c.target), c.follow, c.dist_min, self.show_panel)
            self.prompt, self.show_panel, self.show_map = None, False, False    # (the panel would keep the cursor free)
        elif not self.ft and self._ft_cam is not None:         # (they are over: back to your eyes, at the line)
            c.fp, c.fyaw, c.fpitch, c.yaw, c.pitch, c.dist, tgt, c.follow, c.dist_min, self.show_panel = self._ft_cam
            c.target = list(tgt)
            self._ft_cam = None
            self.walk_pos = [STAND[0], STAND[1]]
            self.pl_pos = STAND
            c.fyaw, c.fpitch, self.yaw_goal = HEAD + math.pi, 0.04, None    # (looking at the hoop)
            return
        if not self.ft:
            return
        fx, fz = math.sin(HEAD), math.cos(HEAD)
        c.fp, c.follow, c.dist_min = False, False, 1.0
        c.target = [STAND[0] + fx * CAM["ahead"], CAM["y"], STAND[1] + fz * CAM["ahead"]]
        c.yaw, c.pitch, c.dist = HEAD + math.pi + CAM["yaw"], CAM["pitch"], CAM["dist"]
        self.pl_pos = STAND
        self.pl_head = HEAD

    # ---------- the mouse and the keys ----------
    def ft_key(self, key):
        if key == "escape":
            return self.ft_stop()
        s = self.ft.shot
        if key in ("left mouse down", "space") or self.action_of(key) == "jump":
            s.press()
        elif key in ("left mouse up", "space up") or (key.endswith(" up") and self.action_of(key[:-3]) == "jump"):
            s.release()

    def ft_look(self, v):
        """The mouse moved (screen heights): the mark moves across the rim."""
        self.ft.shot.move_aim(v[0] * AIM_MOUSE * self.sens)

    def ft_keys(self, dt):
        du = self.held("right") - self.held("left")
        if du:
            self.ft.shot.move_aim(du * AIM_KEYS * dt)

    # ---------- the ball ----------
    def basketball(self, c, spin, axis=(0.0, 0.0, -1.0)):
        """An orange ball with its black seams, turned by `spin` about `axis` (a unit vector across its flight)."""
        R_ = self.round
        R_.ball(c, 2 * R, BALL_COL)
        a = axis
        p0 = (0.0, 1.0, 0.0) if abs(a[1]) < 0.9 else (1.0, 0.0, 0.0)
        e1 = _cross(a, p0)
        n1 = math.sqrt(sum(x * x for x in e1))
        e1 = tuple(x / n1 for x in e1)
        e2 = _cross(a, e1)
        r = R * 1.01
        kk = 0.006 * 0.5 / (RING_T * r)
        rings = []
        for th in (spin, spin + math.pi / 2):                 # two seams through the axis, turning with the ball
            d = tuple(e1[i] * math.cos(th) + e2[i] * math.sin(th) for i in range(3))
            rings.append((_cross(a, d), d, a))
        rings.append((a, e1, e2))                              # and one round its middle
        for n, p, q in rings:
            qq = _cross(n, p)
            R_.rings.raw(c[0], c[1], c[2], n[0] * r * kk, n[1] * r * kk, n[2] * r * kk, p[0] * r, p[1] * r, p[2] * r,
                         qq[0] * r, qq[1] * r, qq[2] * r, SEAM_COL[0] / 255.0, SEAM_COL[1] / 255.0, SEAM_COL[2] / 255.0, 0.0)

    # ---------- the hall's rims and nets ----------
    def hoops_draw(self):
        if self.room != ROOM:
            return
        R_ = self.round
        s = self.ft.shot if self.ft else None
        for sx in (-1, 1):
            cx, cy, cz = sx * BB_HOOP, BB_RIM_Y, BB_CZ
            r = BB_RIM_R
            kk = RIM_T * 2.0 * 0.5 / (RING_T * r)
            R_.rings.raw(cx, cy, cz, 0.0, r * kk, 0.0, r, 0.0, 0.0, 0.0, 0.0, -r, RIM_COL[0] / 255.0, RIM_COL[1] / 255.0,
                         RIM_COL[2] / 255.0, 0.0)
            swish = 0.0
            if sx < 0 and s is not None and 0.0 <= s.net_t < 0.7:
                swish = math.sin(s.net_t / 0.7 * math.pi) * (1.0 - s.net_t / 0.7)
            pts = []
            for li, (rad, dep) in enumerate(NET_LEVELS):
                f = li / (len(NET_LEVELS) - 1)
                rad += 0.05 * swish * f
                dep += 0.07 * swish * f
                row = []
                for i in range(NET_N):
                    a = (i + 0.5 * (li % 2)) * 2 * math.pi / NET_N + 0.25 * swish * f
                    row.append((cx + rad * math.cos(a), cy - 0.012 - dep, cz + rad * math.sin(a)))
                pts.append(row)
            for li in range(len(pts) - 1):                     # strings: a diamond mesh, each knot to its two below
                for i in range(NET_N):
                    p = pts[li][i]
                    j0, j1 = (i - 1 + li % 2) % NET_N, (i + li % 2) % NET_N
                    R_.rod(p, pts[li + 1][j0], 0.007, 0.007, NET_COL)
                    R_.rod(p, pts[li + 1][j1], 0.007, 0.007, NET_COL)

    # ---------- you and the ball ----------
    def ft_draw(self):
        g = self.ft
        if not g:
            return
        s = g.shot
        t = s.clock
        lk = self.my_look(self.outfit, self.me)
        self.rig(shooter_pose(s, t, s.result), lk, STAND[0], STAND[1], HEAD, near=True)
        b = ball_local(s)
        c = LW(b) if b is not None else tuple(s.ball)
        self.basketball(c, s.spin)
        if s.state == "aim":                                   # the mark: where the shot will go, over the rim
            u = s.mark()
            ax, ay, az = RIM[0], RIM[1] + 0.16, RIM[2] - u
            col = (255, 214, 60) if abs(u) < 0.06 else (255, 150, 60)
            self.round.ball((ax, ay, az), 0.07, col, 1.0)
            self.round.rod((ax, ay - 0.05, az), (ax, RIM[1] + 0.03, az), 0.012, 0.012, col, glow=1.0)

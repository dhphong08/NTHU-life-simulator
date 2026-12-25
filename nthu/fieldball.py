"""The ball on the Sports Field (place "grass") - kick it about as you like; nthu3d/fieldball.py draws it and takes
the mouse.

A football lies on the centre spot every morning.  Walk into it and you dribble it (it runs on a little ahead of
you); near it, hold the left mouse button to load a kick - the power goes up and, held on, down again - and let go:
it flies where you look (look up for a high ball, down for one along the grass).  It bounces and rolls, rings off
the posts and the crossbar, and a ball into either goal is a goal: it stays in the net for a moment, then lies on
that goal's penalty spot for the next one.  Off the pitch it rolls over the track and comes back off the front of the
stands.  The first FB_GOALS_DAY goals of a day each take a little stress away; the clock goes on as you play.

Coordinates are the world's (x east, z south, y up).  The goals: sportsfield.GOAL_W x GOAL_H, GOAL_D deep, their
posts and crossbar 0.1 thick; the net's roof is a little lower than the crossbar.
"""

import math
import random

from .config import FB_GOALS_DAY, FB_RELIEF
from .i18n import tr
from .sportsfield import FX, FZ, GAP, GOAL_D, GOAL_H, GOAL_W, PITCH_S, PL, R_OUT, STRAIGHT

R = 0.11                                     # the ball's radius
G = 9.81
POST = 0.05                                  # half the thickness of the posts and the crossbar
NET_TOP = GOAL_H * 0.85                      # the roof of the net (sportsfield: flat, at the back's height)
CENTRE = (FX, FZ)
PEN_SPOT = {-1: (FX, FZ - PL / 2 + 11.0 * PITCH_S), 1: (FX, FZ + PL / 2 - 11.0 * PITCH_S)}   # (by goal: -1 north)
WALL_R = R_OUT + GAP - 0.35                  # the front of the stands (from the middle line of the bends)
FOOT = 0.42                                  # walking into the ball: it is touched this far from you (your middle)
BODY = 0.28                                  # a ball in the air bounces off you within this
KICK_REACH = 1.7                             # you may load a kick with the ball this near
CHARGE_T = 1.0                               # seconds from no power to full (then down again)
KICK_V = (5.0, 23.0)                         # m/s: a soft kick .. full power
LIFT = (0.03, 0.8)                           # the angle a kick goes up at (radians): the least, the most
ERR = 0.035                                  # radians a full-power kick may go off where you look
ROLL = 1.7                                   # m/s each second a rolling ball loses on the grass
GOAL_WAIT = 2.4                              # seconds a goal stays in the net before the ball goes to the spot
STEP = 1 / 240


def _seg_closest(p, a, b):
    """The point of the segment a-b (3D) nearest to p."""
    d = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    ln2 = d[0] * d[0] + d[1] * d[1] + d[2] * d[2]
    k = 0.0 if ln2 < 1e-12 else max(0.0, min(1.0, ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1] + (p[2] - a[2]) * d[2]) / ln2))
    return (a[0] + d[0] * k, a[1] + d[1] * k, a[2] + d[2] * k)


def _frame(s):
    """The posts and the crossbar of goal s (-1 north, 1 south) as segments."""
    z = FZ + s * PL / 2
    l, r = (FX - GOAL_W / 2, z), (FX + GOAL_W / 2, z)
    return [((l[0], 0.0, z), (l[0], GOAL_H, z)), ((r[0], 0.0, z), (r[0], GOAL_H, z)), ((l[0], GOAL_H, z), (r[0], GOAL_H, z))]


FRAMES = {s: _frame(s) for s in (-1, 1)}


class FieldBall:
    def __init__(self):
        self.reset()

    def reset(self, at=CENTRE):
        self.pos = [at[0], R, at[1]]
        self.vel = [0.0, 0.0, 0.0]
        self.net = 0                         # the goal it is in (-1 north, 1 south; 0 none)
        self.net_t = 0.0                     # (seconds in the net)
        self.moved = 0.0                     # (how far it has rolled / flown: the patches turn with it)

    @property
    def still(self):
        v = self.vel
        return self.pos[1] <= R + 1e-3 and v[0] * v[0] + v[1] * v[1] + v[2] * v[2] < 1e-4

    def kick(self, dx, dz, lift, speed):
        """Off it goes: (dx, dz) the way across the ground (a unit vector), lift the angle up."""
        c, s = math.cos(lift), math.sin(lift)
        self.vel = [dx * speed * c, speed * s, dz * speed * c]
        self.pos[1] = max(self.pos[1], R + 0.002)

    def step(self, h):
        """One small step; -> the goal scored in it (-1 / 1), or 0."""
        b, v = self.pos, self.vel
        ob = list(b)
        v[1] -= G * h
        for i in range(3):
            b[i] += v[i] * h
        scored = 0
        for s, frame in FRAMES.items():
            zg = FZ + s * PL / 2
            for a, c in frame:                                     # the posts, the crossbar
                q = _seg_closest(b, a, c)
                n = (b[0] - q[0], b[1] - q[1], b[2] - q[2])
                d = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
                if 1e-6 < d < R + POST:
                    n = (n[0] / d, n[1] / d, n[2] / d)
                    for i in range(3):
                        b[i] += n[i] * (R + POST - d)
                    vn = v[0] * n[0] + v[1] * n[1] + v[2] * n[2]
                    if vn < 0.0:
                        for i in range(3):
                            v[i] -= 1.6 * vn * n[i]
            w0, w1 = s * (ob[2] - zg), s * (b[2] - zg)            # (out of the goal line, into the net: + )
            u0, u = ob[0] - FX, b[0] - FX
            if self.net == s:                                      # in the net: it gives, and holds the ball
                lim_u, lim_w = GOAL_W / 2 - POST - R, GOAL_D - R
                if abs(u) > lim_u:
                    b[0], v[0] = FX + math.copysign(lim_u, u), -v[0] * 0.15
                if w1 > lim_w:
                    b[2], v[2] = zg + s * lim_w, -v[2] * 0.12
                    v[0] *= 0.5
                elif w1 < R:                                       # (its front: back over the line it does not go)
                    b[2], v[2] = zg + s * R, -v[2] * 0.3
                if b[1] > NET_TOP - R and w1 > 0.1:
                    b[1], v[1] = NET_TOP - R, -abs(v[1]) * 0.2
                continue
            if not self.net and w0 <= 0.0 < w1 and abs(u) < GOAL_W / 2 - POST and b[1] < GOAL_H - POST:
                self.net, self.net_t, scored = s, 0.0, s           # in!
                continue
            if not (-R < w1 < GOAL_D + R and abs(u) < GOAL_W / 2 + R and b[1] < NET_TOP + R):
                continue
            if w1 <= 0.0 and abs(u) < GOAL_W / 2:                  # (in front of its open mouth)
                continue
            if abs(u0) >= GOAL_W / 2 + R - 1e-6:                   # the outside of the net - soft, the ball drops off
                side = "side"                                      # it: came at a side ...
            elif w0 >= GOAL_D + R - 1e-6:
                side = "back"                                      # ... the back ...
            elif ob[1] >= NET_TOP + R - 1e-6:
                side = "roof"                                      # ... the roof
            else:
                pen = {"side": GOAL_W / 2 + R - abs(u), "back": GOAL_D + R - w1, "roof": NET_TOP + R - b[1]}
                side = min(pen, key=pen.get)
            if side == "side":
                b[0] = FX + math.copysign(GOAL_W / 2 + R, u)
                v[0], v[2] = -v[0] * 0.2, v[2] * 0.6
            elif side == "back":
                b[2] = zg + s * (GOAL_D + R)
                v[2], v[0] = -v[2] * 0.2, v[0] * 0.6
            else:
                b[1] = NET_TOP + R
                v[1] = abs(v[1]) * 0.15
                v[0] *= 0.7
                v[2] *= 0.7
        if b[1] < R:                                               # the grass
            b[1] = R
            if v[1] < -0.8:
                v[1] = -v[1] * 0.5
                v[0] *= 0.82
                v[2] *= 0.82
            else:
                v[1] = 0.0
                sp = math.hypot(v[0], v[2])
                if sp > 1e-6:
                    k = max(0.0, sp - ROLL * h) / sp
                    v[0] *= k
                    v[2] *= k
        else:
            k = 1.0 - 0.012 * h                                    # (the air slows it a little)
            for i in range(3):
                v[i] *= k
        fx, fz = b[0] - FX, b[2] - FZ                               # the front of the stands: it comes back off it
        cz = max(-STRAIGHT, min(STRAIGHT, fz))
        d = math.hypot(fx, fz - cz)
        if d > WALL_R - R:
            nx, nz = fx / d, (fz - cz) / d
            b[0], b[2] = FX + nx * (WALL_R - R), FZ + cz + nz * (WALL_R - R)
            vn = v[0] * nx + v[2] * nz
            if vn > 0.0:
                v[0] -= 1.45 * vn * nx
                v[2] -= 1.45 * vn * nz
        self.moved += math.sqrt((b[0] - ob[0]) ** 2 + (b[2] - ob[2]) ** 2 + (b[1] - ob[1]) ** 2)
        return scored

    def touch(self, px, pz, vx, vz):
        """You are at (px, pz), moving at (vx, vz) m/s: walking into the ball pushes it on ahead of you; one in the
        air bounces off you."""
        b, v = self.pos, self.vel
        dx, dz = b[0] - px, b[2] - pz
        d = math.hypot(dx, dz)
        if d < 1e-6:
            dx, dz, d = 0.0, 1.0, 1.0
        nx, nz = dx / d, dz / d
        if b[1] < 0.45 and d < FOOT + R:
            sp = math.hypot(vx, vz)
            b[0], b[2] = px + nx * (FOOT + R), pz + nz * (FOOT + R)
            if sp > 0.3:                                           # a touch: on ahead, a little faster than you
                ux, uz = vx / sp, vz / sp
                ahead = v[0] * ux + v[2] * uz
                want = sp * 1.45 + 0.4
                if ahead < want:
                    v[0] += ux * (want - ahead) * 0.8 + nx * 0.3
                    v[2] += uz * (want - ahead) * 0.8 + nz * 0.3
            else:
                vn = v[0] * nx + v[2] * nz
                if vn < 0.15:
                    v[0] += nx * (0.15 - vn)
                    v[2] += nz * (0.15 - vn)
            return True
        if 0.45 <= b[1] < 1.85 and d < BODY + R:                  # (chest, head: it drops off you)
            vn = v[0] * nx + v[2] * nz
            b[0], b[2] = px + nx * (BODY + R), pz + nz * (BODY + R)
            if vn < 0.0:
                v[0] -= 1.3 * vn * nx
                v[2] -= 1.3 * vn * nz
                v[1] *= 0.5
            return True
        return False


class FieldBallMixin:
    def fieldball_reset(self):
        self.fb = FieldBall()                  # the ball on the Sports Field
        self.fb_charge = None                  # seconds the kick button has been held (None: not loading a kick)
        self.fb_goals_today = 0                # goals today (the first FB_GOALS_DAY take stress away)
        self.fb_goal_t = -1.0                  # (seconds since the last goal: the UI's GOAL!)
        self.fb_day = None
        self.fb_rng = random.Random()

    def fb_near(self, x, z, reach=KICK_REACH):
        b = self.fb.pos
        return math.hypot(b[0] - x, b[2] - z) < reach

    def fb_power(self):
        if self.fb_charge is None:
            return 0.0
        ph = (self.fb_charge / CHARGE_T) % 2.0
        return ph if ph <= 1.0 else 2.0 - ph

    def fb_press(self, x, z):
        """The kick button went down (you at (x, z)): load a kick if the ball is near enough."""
        if self.fb_charge is None and self.fb_near(x, z) and not self.fb.net:
            self.fb_charge = 0.0
            return True
        return False

    def fb_release(self, x, z, yaw, pitch):
        """The kick button came up: kick the ball (if it is still near) where you look - yaw / pitch of your eyes
        (pitch > 0: looking down) - as hard as the bar says."""
        if self.fb_charge is None:
            return False
        p = self.fb_power()
        self.fb_charge = None
        if not self.fb_near(x, z, KICK_REACH + 0.4) or self.fb.net:
            return True
        dx, dz = -math.sin(yaw), -math.cos(yaw)
        a = self.fb_rng.gauss(0.0, ERR * p)
        dx, dz = dx * math.cos(a) - dz * math.sin(a), dx * math.sin(a) + dz * math.cos(a)
        lift = max(LIFT[0], min(LIFT[1], 0.1 - pitch * 0.95 + self.fb_rng.gauss(0.0, ERR * 0.5 * p)))
        self.fb.kick(dx, dz, lift, KICK_V[0] + (KICK_V[1] - KICK_V[0]) * p)
        return True

    def fb_tick(self, dt, x, z, vx, vz, here):
        """The ball's time (the world is not waiting); you at (x, z) moving at (vx, vz), on the field (`here`)."""
        if self.fb_day != self.day:                                # every morning it lies on the centre spot again
            self.fb_day = self.day
            self.fb.reset()
            self.fb_goals_today = 0
        if self.fb_charge is not None:
            self.fb_charge += dt
        if self.fb_goal_t >= 0.0:
            self.fb_goal_t += dt
        b = self.fb
        if b.net:
            b.net_t += dt
            if b.net_t > GOAL_WAIT:
                b.reset(PEN_SPOT[b.net])
        if b.still and not here:
            return
        n = max(1, int(math.ceil(dt / STEP)))
        for _ in range(n):
            if here:
                b.touch(x, z, vx, vz)
            if b.step(dt / n):
                self.fb_goal()

    def fb_goal(self):
        self.fb_goal_t = 0.0
        self.fb_goals_today += 1
        if self.fb_goals_today <= FB_GOALS_DAY:
            self.add_stress(-FB_RELIEF)
        self.say(tr("fb_say", n=self.fb_goals_today))

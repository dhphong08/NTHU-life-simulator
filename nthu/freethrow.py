"""Free throws in the Gymnasium's basketball hall (4F) - the rules; nthu3d/freethrow.py draws them and takes the mouse
and the keys.

You stand behind the free-throw line of the west hoop and take FT_SHOTS shots.  For each one a mark on the rim shows
where you aim - it starts a little off and wavers; the mouse (or the walking keys) brings it back to the middle - and
you hold the button to load the shot: the power goes up and, held on, down again.  Let go when it is in the green of
the bar: the ball flies on a fixed arc, so the power alone sets how far it goes - short hits the front of the rim,
long the back of it or the board.  It bounces off the rim and the board as a real ball does (it may still drop in).

Coordinates are the room's (nthu/interiors.py: x east, z south, y up - the hall is room "gym@3").  Like the penalties
(penalty.py) the shots are played while self.modal is a marker (kind="freethrow"): the world and the clock wait.
After the last one the hour passes and the baskets take the stress away.
"""

import math
import random

from .config import FT_HOURS, FT_RELIEF, FT_SHOTS, FT_STAM
from .i18n import tr
from .interiors import (BB_BOARD, BB_BOARD_H, BB_BOARD_HW, BB_BOARD_Y, BB_CZ, BB_FLOOR, BB_FT, BB_H, BB_HOOP, BB_RIM_R,
                        BB_RIM_Y, GYM_D, GYM_W)

ROOM = f"gym@{BB_FLOOR}"
RIM = (-BB_HOOP, BB_RIM_Y, BB_CZ)            # the middle of the west hoop's rim
BOARD_X = -BB_BOARD                          # the face of its backboard (it faces east, +x)
STAND = (-(BB_FT - 0.25), BB_CZ)             # where you stand: your toes just behind the line, facing west
HEAD = -math.pi / 2                          # (facing west)
R = 0.12                                     # the ball's radius
RIM_T = 0.009                                # the rim's bar: half as thick
G = 9.81
BOARD_E, BOARD_VY = 0.8, 0.5                # how much of its speed a ball keeps off the board: straight back, down
REL = (0.30, 2.10, 0.04)                     # where the ball leaves your hands: this far in front, up, to your right
ARC = math.radians(52.0)                     # the shot's angle up from level
AIM_U = 0.45                                 # how far the mark may go off the middle of the rim (m, across)
START_OFF = (0.12, 0.28)                     # how far off it starts (m: at least, at most)
WAVER = 0.05                                 # m: how much it wavers while you aim
CHARGE_T = 1.5                               # seconds from no power to full while the button is held (then down again)
DIP_T = 0.25                                 # the knees bend while the button goes down
SHOT_T = 0.30                                # the shot itself: from letting go to the ball leaving the hands
SPEED_SPAN = (0.85, 0.85)                    # the bar: this much slower .. faster (m/s) than the perfect shot
DEEP, CLEAN = 0.055, 0.062                   # the perfect shot drops this far past the middle of the rim (it must clear
#                                              the front of it); the green of the bar: this far either way of that
ERR_V, ERR_U = 0.025, 0.025                  # a shot is never quite what you meant: speed (m/s), across (m)
RESULT_T = 1.7                               # seconds the result is shown before the next shot
STEP = 1 / 480                               # (the ball's steps)
NET_L = 0.42                                 # how far the net hangs below the rim


def smooth(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3.0 - 2.0 * k)


def release_point():
    """Where the ball leaves your hands (the room's coordinates)."""
    fx, fz = math.sin(HEAD), math.cos(HEAD)               # (forward)
    lx, lz = math.cos(HEAD), -math.sin(HEAD)             # (your left)
    f, y, r = REL
    return (STAND[0] + fx * f - lx * r, y, STAND[1] + fz * f - lz * r)


def perfect_speed_at(d):
    """The speed at ARC that carries the ball d (m, level) from the release point, down to the rim's height."""
    p = release_point()
    h = RIM[1] - p[1]
    c = math.cos(ARC)
    return math.sqrt(G * d * d / (2.0 * c * c * (d * math.tan(ARC) - h)))


def rim_dist():
    p = release_point()
    return math.hypot(RIM[0] - p[0], RIM[2] - p[2])


V_PERFECT = perfect_speed_at(rim_dist() + DEEP)
V0, V1 = V_PERFECT - SPEED_SPAN[0], V_PERFECT + SPEED_SPAN[1]
P_PERFECT = SPEED_SPAN[0] / (SPEED_SPAN[0] + SPEED_SPAN[1])   # where on the bar the perfect shot is


def green_band():
    """(from, to) on the power bar: the shots that drop clean through the rim (aimed at its middle)."""
    d = rim_dist() + DEEP
    lo, hi = perfect_speed_at(d - CLEAN), perfect_speed_at(d + CLEAN)
    return (lo - V0) / (V1 - V0), (hi - V0) / (V1 - V0)


GREEN = green_band()


class Shot:
    """One free throw.  state: "aim" (power loads while `charging`), "shoot" (the arms go up), "fly", "result" (what
    happened, for RESULT_T; the ball still bounces), "done"."""

    def __init__(self, rng):
        self.rng = rng
        self.state = "aim"
        self.t = 0.0
        self.clock = 0.0
        off = rng.uniform(*START_OFF) * rng.choice((-1, 1))
        self.aim = off                       # where the mark is, across the rim (+ = to your right: north)
        self.phase = rng.uniform(0.0, 2 * math.pi)
        self.charging, self.charge_t, self.power = False, 0.0, 0.0
        self.ball = list(release_point())
        self.vel = [0.0, 0.0, 0.0]
        self.spin = 0.0                      # (backspin: how far it has turned)
        self.result = None                   # "swish", "bank" (off the board), "in" (off the rim), "rim", "board", "air"
        self.u_shot = 0.0                    # (where the mark was when you let go)
        self.touched_rim = self.touched_board = self.made = False
        self.net_t = -1.0                    # (seconds since the ball went through the net)

    # ---------- you ----------
    def mark(self):
        """Where the mark is across the rim now (m, + = your right), wavering."""
        w = WAVER * (math.sin(self.clock * 1.7 + self.phase) * 0.7 + math.sin(self.clock * 3.1 + self.phase * 2.0) * 0.3)
        return max(-AIM_U, min(AIM_U, self.aim + w))

    def move_aim(self, du):
        if self.state == "aim":
            self.aim = max(-AIM_U, min(AIM_U, self.aim + du))

    def press(self):
        if self.state == "aim" and not self.charging:
            self.charging, self.charge_t = True, 0.0

    def release(self):
        if self.state == "aim" and self.charging:
            self.charging = False
            self.u_shot = self.mark()
            self.state, self.t = "shoot", 0.0

    def dip(self):
        """How far the knees are bent (0 .. 1): down while you load the shot, up again as you shoot."""
        if self.state == "aim":
            return smooth(self.charge_t / DIP_T) if self.charging else 0.0
        if self.state == "shoot":
            return 1.0 - smooth(self.t / (SHOT_T * 0.8))
        return 0.0

    def arms(self):
        """How far through the shot (0 holding the ball ... 1 it leaves the hands ... 2 after the follow-through)."""
        if self.state == "aim":
            return 0.0
        if self.state == "shoot":
            return self.t / SHOT_T
        return 1.0 + min(1.0, (self.t if self.state == "fly" else 9.0) / 0.8)

    # ---------- the ball ----------
    def launch(self):
        p = release_point()
        u = self.u_shot + self.rng.gauss(0.0, ERR_U)
        tx, tz = RIM[0], RIM[2] - u                           # (your right is north: -z)
        v = V0 + (V1 - V0) * self.power + self.rng.gauss(0.0, ERR_V)
        dx, dz = tx - p[0], tz - p[2]
        d = math.hypot(dx, dz)
        c, s = math.cos(ARC), math.sin(ARC)
        self.ball = list(p)
        self.vel = [dx / d * v * c, v * s, dz / d * v * c]
        self.state, self.t = "fly", 0.0

    def finish(self, result):
        if self.result is None:
            self.result = result
            self.state, self.t = "result", 0.0

    def _rim_hit(self):
        b, v = self.ball, self.vel
        dx, dz = b[0] - RIM[0], b[2] - RIM[2]
        rh = math.hypot(dx, dz)
        if rh < 1e-6:
            return False
        qx, qz = RIM[0] + dx / rh * BB_RIM_R, RIM[2] + dz / rh * BB_RIM_R     # (the nearest point of the rim's bar)
        nx, ny, nz = b[0] - qx, b[1] - RIM[1], b[2] - qz
        dist = math.sqrt(nx * nx + ny * ny + nz * nz)
        if dist >= R + RIM_T or dist < 1e-6:
            return False
        nx, ny, nz = nx / dist, ny / dist, nz / dist
        push = R + RIM_T - dist
        b[0] += nx * push
        b[1] += ny * push
        b[2] += nz * push
        vn = v[0] * nx + v[1] * ny + v[2] * nz
        if vn < 0.0:
            e = 0.55
            for i, n in enumerate((nx, ny, nz)):
                v[i] -= (1.0 + e) * vn * n
            for i in range(3):
                v[i] *= 0.92
        return True

    def _ball_step(self, h):
        b, v = self.ball, self.vel
        oy = b[1]
        v[1] -= G * h
        for i in range(3):
            b[i] += v[i] * h
        self.spin += 12.0 * h * (1.0 if not (self.touched_rim or self.touched_board) else 0.4)
        # the backboard (it faces east): only its face, the ball coming from the court
        if (b[0] - R < BOARD_X < b[0] - R - v[0] * h and BB_BOARD_Y < b[1] < BB_BOARD_Y + BB_BOARD_H and
                abs(b[2] - BB_CZ) < BB_BOARD_HW):
            b[0] = BOARD_X + R
            v[0] = abs(v[0]) * BOARD_E
            v[1] *= BOARD_VY
            v[2] *= 0.85
            if self.result is None:
                self.touched_board = True
        if self._rim_hit() and self.result is None:
            self.touched_rim = True
        # through the hoop: down past the rim inside it
        if not self.made and oy >= RIM[1] > b[1] and v[1] < 0.0:
            if math.hypot(b[0] - RIM[0], b[2] - RIM[2]) < BB_RIM_R - RIM_T - R * 0.35:
                self.made = True
                self.net_t = 0.0
                if self.result is None:
                    self.finish("in" if self.touched_rim else ("bank" if self.touched_board else "swish"))
        if self.made and RIM[1] - NET_L < b[1] < RIM[1]:       # the net slows it and keeps it in the middle
            v[0] += (RIM[0] - b[0]) * 30.0 * h
            v[2] += (RIM[2] - b[2]) * 30.0 * h
            k = 1.0 - 6.0 * h
            v[0] *= k
            v[2] *= k
            v[1] *= 1.0 - 2.0 * h
        if b[1] < R:                                           # the floor (a basketball bounces well)
            b[1] = R
            if v[1] < -0.5:
                v[1] = -v[1] * 0.72
                v[0] *= 0.88
                v[2] *= 0.88
            else:
                v[1] = 0.0
                sp = math.hypot(v[0], v[2])
                if sp > 1e-6:
                    k = max(0.0, sp - 1.2 * h) / sp
                    v[0] *= k
                    v[2] *= k
        hw, hd = GYM_W / 2 - R, GYM_D / 2 - R                  # the walls and the ceiling
        if abs(b[0]) > hw:
            b[0], v[0] = math.copysign(hw, b[0]), -v[0] * 0.6
        if abs(b[2]) > hd:
            b[2], v[2] = math.copysign(hd, b[2]), -v[2] * 0.6
        if b[1] > BB_H - R:
            b[1], v[1] = BB_H - R, -abs(v[1]) * 0.5
        if self.result is None and self.state == "fly":       # missed: it is below the rim, outside it, falling
            if b[1] < RIM[1] - 0.35 and v[1] < 0.0:
                if self.touched_rim:
                    self.finish("rim")
                elif self.touched_board:
                    self.finish("board")
                else:
                    self.finish("air")

    # ---------- time ----------
    def update(self, dt):
        self.clock += dt
        self.t += dt
        if self.net_t >= 0.0:
            self.net_t += dt
        if self.state == "aim" and self.charging:
            self.charge_t += dt
            ph = (self.charge_t / CHARGE_T) % 2.0
            self.power = ph if ph <= 1.0 else 2.0 - ph
        if self.state == "shoot" and self.t >= SHOT_T:
            self.launch()
        if self.state in ("fly", "result"):
            n = max(1, int(math.ceil(dt / STEP)))
            for _ in range(n):
                self._ball_step(dt / n)
            if self.state == "fly" and self.t > 4.0:
                self.finish("rim" if self.touched_rim else "air")
        if self.state == "result" and self.t >= RESULT_T:
            self.state = "done"


MADE = ("swish", "bank", "in")


class FreeThrowGame:
    """FT_SHOTS shots; results = what each one was."""

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.results = []
        self.shot = Shot(self.rng)

    @property
    def baskets(self):
        return sum(1 for r in self.results if r in MADE)

    @property
    def over(self):
        return len(self.results) >= FT_SHOTS

    def update(self, dt):
        if self.over:
            return
        s = self.shot
        s.update(dt)
        if s.state == "done":
            self.results.append(s.result)
            if not self.over:
                self.shot = Shot(self.rng)


class FreeThrowMixin:
    def freethrow_reset(self):
        self.ft = None                         # the shots being taken (None: not at the free-throw line)
        self.ft_best = 0                       # your record: most baskets of FT_SHOTS (kept in the save)

    def act_freethrow(self):
        """Take free throws: nothing is spent until they are over (Esc before the first one: nothing happened)."""
        self.ft = FreeThrowGame()
        self.modal = dict(kind="freethrow", title=tr("ft_name"), lines=[], buttons=[])

    def ft_on(self):
        """Are the shots on screen (not the dialog after them)?"""
        return bool(self.ft and self.modal and self.modal.get("kind") == "freethrow")

    def ft_tick(self, dt):
        if self.ft and not self.modal:                         # (the screen was taken away - not by Esc / OK: nothing spent)
            self.ft = None
        if not self.ft_on():
            return
        g = self.ft
        g.update(dt)
        if g.over:
            self.ft_over()

    def ft_relief(self, baskets):
        return FT_RELIEF[0] + FT_RELIEF[1] * baskets

    def ft_over(self):
        g = self.ft
        n = g.baskets
        record = n > self.ft_best
        self.ft_best = max(self.ft_best, n)
        lines = [tr("ft_over_l1", g=n, n=FT_SHOTS, r=self.ft_best)]
        if record:
            lines.append(tr("ft_record"))
        lines.append(tr("ft_over_l2", x=f"{self.ft_relief(n):.0f}", h=FT_HOURS, s=FT_STAM))
        self.modal = dict(title=tr("ft_over_title"), lines=lines, buttons=[(tr("ft_done"), self.ft_done, True)],
                          esc=True, back=self.ft_done)

    def ft_stop(self):
        """Esc during the shots: stop.  Before the first shot is taken nothing has happened yet."""
        g = self.ft
        if not g:
            return
        if not g.results and g.shot.state == "aim":
            self.ft, self.modal = None, None
            return
        if g.shot.result:                                      # (the one in the air counts as it went)
            g.results.append(g.shot.result)
        while not g.over:                                      # (the shots not taken count as missed)
            g.results.append("air")
        self.ft_over()

    def ft_done(self):
        """The shots are over: the hour passes, the baskets take the stress away; it counts as a sport of today."""
        n = self.ft.baskets if self.ft else 0
        self.ft, self.modal = None, None
        self.sports_today.add("gym_ft")
        self.say(tr("ft_say", g=n, n=FT_SHOTS))
        self.pe_attend()                               # (only when PE class is on)
        self.do(FT_HOURS, -FT_STAM, -self.ft_relief(n))

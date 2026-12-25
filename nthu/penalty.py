"""Penalties at the Sports Field (the rules; nthu3d/penalty.py draws them and takes the mouse and the keys).

From the penalty spot of the north goal you take PEN_KICKS kicks against a goalkeeper.  For each one you aim at a
point of the goal (the mouse, or the walking keys), hold the button to load the kick - the power goes up and, held too
long, down again - and let go: you run up and strike.  A harder kick is faster (the keeper has less time to get
there) but less sure (it goes further off the aim: wide, over the bar, onto a post).  The keeper picks a side - or
stays in the middle - before every kick, and while you aim he often leans the way he will dive (but not always).

Coordinates of the kicks are the goal's: u across (+ = east, your right as you face the goal), w out of the goal line
(the spot at SPOT_W), y up; world x = GOAL_X + u, z = GOAL_Z + w.  Like the computer game (sim_arcade.py), the kicks
are played while self.modal is a marker (kind="penalty"): the world and the clock wait.  After the last kick the hour
passes and the goals take the stress away.
"""

import math
import random

from .config import PEN_HOURS, PEN_KICKS, PEN_RELIEF, PEN_STAM
from .i18n import tr
from .sportsfield import FX, FZ, GOAL_D, GOAL_H, GOAL_W, PITCH_S, PL

GOAL_X, GOAL_Z = FX, FZ - PL / 2             # the north goal: the middle of its line
SPOT_W = 11.0 * PITCH_S                      # the penalty spot, this far out (as painted: sportsfield._lines)
SPOT = (GOAL_X, GOAL_Z + SPOT_W)
R = 0.11                                     # the ball's radius
G = 9.81
POST = 0.05                                  # half the thickness of the posts and the bar (sportsfield: 0.1)
NET_TOP = GOAL_H * 0.85                      # the roof of the net at its back (sportsfield)
AIM_U, AIM_Y = GOAL_W / 2 + 0.7, GOAL_H + 0.7    # how far off the goal you may aim
AIM0 = (1.4, 0.9)                            # where the aim starts
CHARGE_T = 0.9                               # seconds from no power to full while the button is held (then down again)
RUN_T = 0.55                                 # the run-up: from the start to the foot meeting the ball
RUN_FROM, PLANT = (-1.0, SPOT_W + 1.4), (-0.3, SPOT_W + 0.15)    # where you stand to aim, where your left foot lands
SPEED = (9.0, 17.0)                          # m/s: a soft kick .. full power
ERR = (0.10, 0.62)                           # metres a kick may go off the aim at the goal (a soft one .. full power)
SOFT = 0.12                                  # below this much power the ball only rolls
KEEPER_W = 0.3                               # the keeper's line, this far out of the goal line
DIVE_T = 0.38                                # seconds to the end of his dive (he goes as you strike)
BODY = 2.3                                   # from his feet to his fingertips, arms up
REACH = 0.22                                 # half as thick as he is: the ball touching him is a save
SIDES = ((-1, 0.38), (0, 0.24), (1, 0.38))   # where he goes (-1: west, your left) and how often
TELL = 0.6                                   # how often his lean while you aim shows the side he will go to
RESULT_T = 1.9                               # seconds the result is shown before the next kick
STEP = 1 / 240                               # (the ball's steps)


def smooth(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3.0 - 2.0 * k)


def seg_dist(p, a, b):
    """Distance from point p to the segment a-b (2D)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln2 = dx * dx + dy * dy
    k = 0.0 if ln2 < 1e-9 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ln2))
    return math.hypot(p[0] - a[0] - dx * k, p[1] - a[1] - dy * k)


class Kick:
    """One penalty.  state: "aim" (power loads while `charging`), "run" (the run-up), "fly" (the ball is on its way),
    "result" (what happened, for RESULT_T; the ball still rolls), "done"."""

    def __init__(self, rng, aim=AIM0):
        self.rng = rng
        self.state = "aim"
        self.t = 0.0                          # seconds in this state
        self.clock = 0.0                      # seconds since this kick began
        self.aim = list(aim)
        self.charging, self.charge_t, self.power = False, 0.0, 0.0
        r, acc = rng.random(), 0.0
        self.side = 0
        for s, p in SIDES:
            acc += p
            if r < acc:
                self.side = s
                break
        self.high = rng.random() < 0.4
        self.tell = (self.side or rng.choice((-1, 1))) * (1 if rng.random() < TELL else -1)
        self.ball = [0.0, R, SPOT_W]
        self.vel = [0.0, 0.0, 0.0]
        self.spin = 0.0                       # (how far the ball has turned: for its patches)
        self.result = None                    # "goal", "saved", "post", "wide", "over"
        self.crossed = self.at_keeper = False
        self.dive = 0.0                       # (seconds since the keeper went)
        self.sway0 = 0.0                      # (where the keeper was when he went)

    # ---------- you ----------
    def move_aim(self, du, dy):
        if self.state == "aim":
            self.aim[0] = max(-AIM_U, min(AIM_U, self.aim[0] + du))
            self.aim[1] = max(0.0, min(AIM_Y, self.aim[1] + dy))

    def press(self):
        if self.state == "aim" and not self.charging:
            self.charging, self.charge_t = True, 0.0

    def release(self):
        if self.state == "aim" and self.charging:
            self.charging = False
            self.state, self.t = "run", 0.0

    def you(self):
        """Where you are (u, w) and how far through the kick (0 aiming ... 1 the foot meets the ball ... 2 after)."""
        if self.state == "aim":
            return RUN_FROM, 0.0
        if self.state == "run":
            k = smooth(self.t / RUN_T)
            return (RUN_FROM[0] + (PLANT[0] - RUN_FROM[0]) * k, RUN_FROM[1] + (PLANT[1] - RUN_FROM[1]) * k), self.t / RUN_T
        after = self.t if self.state == "fly" else 9.0
        return PLANT, 1.0 + min(1.0, after / 0.45)

    # ---------- the keeper ----------
    def sway(self):
        """Where the keeper stands while you aim: rocking from foot to foot, leaning his tell's way."""
        return 0.14 * math.sin(self.clock * 2.3) + 0.16 * self.tell * smooth(self.clock / 1.5)

    def keeper(self):
        """(feet u, feet y, lean from upright towards u+, how far into the dive 0..1)."""
        if self.dive <= 0.0:
            return self.sway(), 0.0, 0.0, 0.0
        p = smooth(self.dive / DIVE_T)
        s = self.side
        if s == 0:                                            # (in the middle: a jump, arms out)
            return self.sway0, 0.25 * math.sin(min(1.0, self.dive / DIVE_T) * math.pi), 0.0, p
        lean = s * p * (0.85 if self.high else 1.3)
        lift = (0.45 if self.high else 0.12) * math.sin(min(1.0, self.dive / (DIVE_T * 1.4)) * math.pi)
        return self.sway0 + s * 1.1 * p, lift, lean, p

    def keeper_hits(self, u, y):
        fu, fy, lean, p = self.keeper()
        top = (fu + BODY * math.sin(lean), fy + BODY * math.cos(lean))
        if seg_dist((u, y), (fu, fy), top) < R + REACH:
            return True
        if self.side == 0:                                    # (arms out at the shoulders)
            sy = fy + 1.45
            return seg_dist((u, y), (fu - 0.85 * p - 0.15, sy), (fu + 0.85 * p + 0.15, sy)) < R + 0.1
        return False

    # ---------- the ball ----------
    def strike(self):
        p = self.power
        tu, ty = self.aim
        if p < SOFT:                                           # (a scuffed kick: along the ground)
            ty = R
        err = ERR[0] + (ERR[1] - ERR[0]) * p * p
        tu += self.rng.gauss(0.0, err)
        ty = max(R, ty + self.rng.gauss(0.0, err * 0.6))
        v = SPEED[0] + (SPEED[1] - SPEED[0]) * p
        dist = math.hypot(tu, SPOT_W)
        T = dist / v
        vy = (ty - R + 0.5 * G * T * T) / T if p >= SOFT else 0.0
        self.vel = [tu / dist * v, vy, -SPOT_W / dist * v]
        self.sway0 = self.sway()
        if self.side and (tu > 0) == (self.side > 0):           # (the right way: he sees how high it comes)
            self.high = ty > 1.1
        self.state, self.t = "fly", 0.0

    def finish(self, result):
        if self.result is None:
            self.result = result
            self.state, self.t = "result", 0.0

    def _ball_step(self, h):
        b, v = self.ball, self.vel
        ow = b[2]
        v[1] -= G * h
        for i in range(3):
            b[i] += v[i] * h
        self.spin += math.sqrt(v[0] * v[0] + v[2] * v[2]) * h / R
        if not self.at_keeper and ow >= KEEPER_W > b[2]:       # past the keeper's line: did he get to it?
            self.at_keeper = True
            if self.result is None and self.keeper_hits(b[0], b[1]):
                v[2] = abs(v[2]) * 0.35                        # (punched back out, up and away from him)
                v[0] = v[0] * 0.4 + (1.6 if b[0] >= self.keeper()[0] else -1.6)
                v[1] = abs(v[1]) * 0.5 + 2.2
                self.finish("saved")
        if not self.crossed and ow >= 0.0 > b[2]:              # the goal line
            self.crossed = True
            au, inside_y = abs(b[0]), b[1] < GOAL_H - R
            post = abs(au - GOAL_W / 2) < R + POST and b[1] < GOAL_H + POST
            bar = abs(b[1] - GOAL_H) < R + POST and au < GOAL_W / 2 + POST
            if self.result is None and (post or bar):
                b[2] = 0.01
                v[2] = abs(v[2]) * 0.55
                if post:
                    v[0] = -v[0] * 0.5 + math.copysign(0.8, b[0])
                if bar:
                    v[1] = -abs(v[1]) * 0.4 if b[1] < GOAL_H else abs(v[1]) * 0.4
                self.finish("post")
            elif au < GOAL_W / 2 - R and inside_y:
                self.finish("goal")
            elif self.result is None:
                self.finish("over" if au < GOAL_W / 2 and not inside_y else "wide")
        if self.crossed and self.result == "goal":             # in the net: it gives
            if b[2] < -GOAL_D + R:
                b[2], v[2] = -GOAL_D + R, abs(v[2]) * 0.1
                v[0] *= 0.4
            if abs(b[0]) > GOAL_W / 2 - R:
                b[0], v[0] = math.copysign(GOAL_W / 2 - R, b[0]), -v[0] * 0.2
            if b[1] > NET_TOP - R:
                b[1], v[1] = NET_TOP - R, -abs(v[1]) * 0.2
        if b[1] < R:                                           # the ground
            b[1] = R
            if v[1] < -0.6:
                v[1] = -v[1] * 0.45
                v[0] *= 0.85
                v[2] *= 0.85
            else:
                v[1] = 0.0
                sp = math.hypot(v[0], v[2])
                if sp > 1e-6:
                    k = max(0.0, sp - 2.5 * h) / sp            # (rolling: it slows down)
                    v[0] *= k
                    v[2] *= k

    # ---------- time ----------
    def update(self, dt):
        self.clock += dt
        self.t += dt
        if self.state == "aim" and self.charging:
            self.charge_t += dt
            ph = (self.charge_t / CHARGE_T) % 2.0
            self.power = ph if ph <= 1.0 else 2.0 - ph
        if self.state == "run" and self.t >= RUN_T:
            self.strike()
        if self.state in ("fly", "result"):
            self.dive += dt
            n = max(1, int(math.ceil(dt / STEP)))
            for _ in range(n):
                self._ball_step(dt / n)
            if self.state == "fly" and (self.t > 2.5 or self.ball[2] < -GOAL_D - 2.0):
                self.finish("wide")                            # (it never got there: rolled to a stop)
        if self.state == "result" and self.t >= RESULT_T:
            self.state = "done"


class PenaltyGame:
    """PEN_KICKS kicks; results = what each one was."""

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.results = []
        self.kick = Kick(self.rng)

    @property
    def goals(self):
        return sum(1 for r in self.results if r == "goal")

    @property
    def over(self):
        return len(self.results) >= PEN_KICKS

    def update(self, dt):
        if self.over:
            return
        k = self.kick
        k.update(dt)
        if k.state == "done":
            self.results.append(k.result)
            if not self.over:
                self.kick = Kick(self.rng, k.aim)


class PenaltyMixin:
    def penalty_reset(self):
        self.pen = None                        # the kicks being taken (None: not at the penalty spot)
        self.pen_best = 0                      # your record: most goals of PEN_KICKS (kept in the save)

    def act_penalty(self):
        """Take penalties: nothing is spent until the kicks are over (Esc before the first one: nothing happened)."""
        self.pen = PenaltyGame()
        self.modal = dict(kind="penalty", title=tr("pen_name"), lines=[], buttons=[])

    def pen_on(self):
        """Are the kicks on screen (not the dialog after them)?"""
        return bool(self.pen and self.modal and self.modal.get("kind") == "penalty")

    def pen_tick(self, dt):
        if self.pen and not self.modal:                        # (the screen was taken away - not by Esc / OK: nothing spent)
            self.pen = None
        if not self.pen_on():
            return
        g = self.pen
        g.update(dt)
        if g.over:
            self.pen_over()

    def pen_relief(self, goals):
        return PEN_RELIEF[0] + PEN_RELIEF[1] * goals

    def pen_over(self):
        g = self.pen
        n = g.goals
        record = n > self.pen_best
        self.pen_best = max(self.pen_best, n)
        lines = [tr("pen_over_l1", g=n, n=PEN_KICKS, r=self.pen_best)]
        if record:
            lines.append(tr("pen_record"))
        lines.append(tr("pen_over_l2", x=f"{self.pen_relief(n):.0f}", h=PEN_HOURS, s=PEN_STAM))
        self.modal = dict(title=tr("pen_over_title"), lines=lines, buttons=[(tr("pen_done"), self.pen_done, True)],
                          esc=True, back=self.pen_done)

    def pen_stop(self):
        """Esc during the kicks: stop.  Before the first kick is taken nothing has happened yet."""
        g = self.pen
        if not g:
            return
        if not g.results and g.kick.state == "aim":
            self.pen, self.modal = None, None
            return
        if g.kick.result:                                      # (the one on its way counts as it went)
            g.results.append(g.kick.result)
        while not g.over:                                      # (the kicks not taken count as missed)
            g.results.append("wide")
        self.pen_over()

    def pen_done(self):
        """The kicks are over: the hour passes, the goals take the stress away; it counts as a sport of today."""
        n = self.pen.goals if self.pen else 0
        self.pen, self.modal = None, None
        self.sports_today.add("field_pen")
        self.say(tr("pen_say", g=n, n=PEN_KICKS))
        self.pe_attend()                               # (only when PE class is on)
        self.do(PEN_HOURS, -PEN_STAM, -self.pen_relief(n))

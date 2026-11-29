"""The computer game on your dorm-room desk: "Blue Magpie" (the rules; nthu3d/arcade.py draws it).

You fly a Taiwan blue magpie between stacks of textbooks: every press of the jump key (or a click) is a flap, gravity
does the rest.  Each pair of stacks you get through is a point; touching a stack or the ground ends the try.  One
session of "Play games" is up to GAME_TRIES tries and costs its 2 hours; the best try decides how much stress it takes
away (as the quiz does for studying: the full relief from GAME_FULL points on, 60 % of it for a poor game).

While a try is on screen self.modal is a marker dialog (kind="arcade"), so the world, the clock and the walking keys
stop as they do for any dialog; self.arcade holds the session, and its game stays on screen (frozen) behind the
dialog between two tries.  The scene of you at the computer plays after the last try, while the 2 hours pass.
"""

import math
import random

from .config import GAME_FULL, GAME_RELIEF, GAME_TRIES, STAM_COST
from .i18n import tr

# the field: 1 unit = the height of the sky (the ground is below y = 0), FIELD_W units wide
FIELD_W = 1.75
BIRD_X, BIRD_R = 0.42, 0.034
GRAVITY, FLAP_V, FALL_MAX = 3.1, 0.98, -1.55        # (units per second^2 / per second)
STACK_W, GAP = 0.17, 0.30                           # a stack of books, the gap between the upper and the lower one
GAP_LO, GAP_HI, GAP_JUMP = 0.22, 0.78, 0.40         # where the middle of a gap may be, how far from the last one
SPACING = 0.86                                      # from one pair of stacks to the next
SPEED0, SPEED_UP, SPEED_MAX = 0.48, 0.008, 0.66     # how fast the stacks come (units a second): faster with every point
HIT_K = 0.8                                         # the hit circle is a little smaller than the bird: near misses count
SPAWN_X = FIELD_W + 0.25                            # (new stacks appear just off the right edge)
READY_Y = 0.55
LAND_T = 0.6                                        # seconds on the ground before the try is over
STEP = 1 / 120                                      # (physics steps: the same game at any frame rate)
GAME_HOURS, GAME_STAM = 2, -STAM_COST["game"]


class FlapGame:
    """One try.  state: "ready" (the bird hovers until the first flap), "play", "fall" (it hit something and drops
    to the ground), "over"."""

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.state = "ready"
        self.t = 0.0                            # seconds since this try started
        self.y, self.vy = READY_Y, 0.0
        self.score = 0
        self.stacks = []                        # dict(id, x = left edge, gap = middle of the gap, passed)
        self.next_id = 0
        self.scroll = 0.0                       # how far the ground has moved (for drawing)
        self.flap_t = -9.0                      # when the last flap was (for the wing)
        self.land_t = 0.0

    @property
    def speed(self):
        return min(SPEED_MAX, SPEED0 + SPEED_UP * self.score)

    def flap(self):
        if self.state == "ready":
            self.state = "play"
            self.spawn(SPAWN_X)
        if self.state == "play":
            self.vy = FLAP_V
            self.flap_t = self.t

    def spawn(self, x):
        last = self.stacks[-1]["gap"] if self.stacks else READY_Y
        gap = max(GAP_LO, min(GAP_HI, last + self.rng.uniform(-GAP_JUMP, GAP_JUMP)))
        self.stacks.append(dict(id=self.next_id, x=x, gap=gap, passed=False))
        self.next_id += 1

    def update(self, dt):
        while dt > 1e-9:
            h = min(dt, STEP)
            dt -= h
            self._step(h)

    def _step(self, h):
        self.t += h
        if self.state == "over":
            return
        if self.state == "ready":
            self.y = READY_Y + 0.025 * math.sin(self.t * 5.0)
            self.scroll += SPEED0 * h
            return
        if self.state == "play":
            v = self.speed
            self.scroll += v * h
            for s in self.stacks:
                s["x"] -= v * h
                if not s["passed"] and s["x"] + STACK_W / 2 < BIRD_X:
                    s["passed"] = True
                    self.score += 1
            self.stacks = [s for s in self.stacks if s["x"] + STACK_W > -0.05]
            if not self.stacks or self.stacks[-1]["x"] <= SPAWN_X - SPACING:
                self.spawn(self.stacks[-1]["x"] + SPACING if self.stacks else SPAWN_X)
        self.vy = max(FALL_MAX, self.vy - GRAVITY * h)
        self.y += self.vy * h
        if self.y > 1.0 - BIRD_R:                       # the top of the sky is a ceiling, not a wall
            self.y, self.vy = 1.0 - BIRD_R, min(0.0, self.vy)
        if self.state == "play" and self.hit():
            self.state, self.vy = "fall", min(self.vy, 0.0)
        if self.y <= BIRD_R:                            # the ground
            self.y, self.vy = BIRD_R, 0.0
            self.state = "fall"
            self.land_t += h
            if self.land_t >= LAND_T:
                self.state = "over"

    def hit(self):
        """Does the bird touch a stack?  (A circle against the two boxes of each pair.)"""
        r = BIRD_R * HIT_K
        for s in self.stacks:
            x0, x1 = s["x"], s["x"] + STACK_W
            if BIRD_X + r < x0 or BIRD_X - r > x1:
                continue
            lo, hi = s["gap"] - GAP / 2, s["gap"] + GAP / 2
            for y0, y1 in ((-1.0, lo), (hi, 2.0)):
                nx, ny = max(x0, min(BIRD_X, x1)), max(y0, min(self.y, y1))
                if (BIRD_X - nx) ** 2 + (self.y - ny) ** 2 < r * r:
                    return True
        return False


class ArcadeMixin:
    def arcade_reset(self):
        self.arcade = None                      # the session being played (None = not at the computer)
        self.arcade_best = 0                    # your record (kept in the save)

    def act_game(self):
        """Play games to relax: Blue Magpie starts on your computer (nothing is spent until you have played)."""
        self.arcade = dict(game=FlapGame(), i=1, best=0)
        self._arcade_screen()

    def _arcade_screen(self):
        self.modal = dict(kind="arcade", title=tr("arc_name"), lines=[], buttons=[])

    def arcade_on(self):
        """Is a try on screen (not the dialog between two tries)?"""
        return bool(self.arcade and self.modal and self.modal.get("kind") == "arcade")

    def arcade_tick(self, dt):
        if not self.arcade_on():
            return
        g = self.arcade["game"]
        g.update(dt)
        if g.state == "over":
            self.arcade_try_over()

    def arcade_flap(self):
        if self.arcade_on():
            self.arcade["game"].flap()

    def arcade_relief(self, best):
        return GAME_RELIEF * (0.6 + 0.4 * min(1.0, best / GAME_FULL))

    def arcade_try_over(self):
        a = self.arcade
        s = a["game"].score
        a["best"] = max(a["best"], s)
        record = s > self.arcade_best
        self.arcade_best = max(self.arcade_best, s)
        left = GAME_TRIES - a["i"]
        lines = [tr("arc_over_l1", s=s, b=a["best"], r=self.arcade_best)]
        if record:
            lines.append(tr("arc_record"))
        lines.append(tr("arc_over_l2", x=f"{self.arcade_relief(a['best']):.0f}", m=f"{GAME_RELIEF:.0f}", f=GAME_FULL))
        btns = ([(tr("arc_again", n=left), self.arcade_again, True)] if left > 0 else []) + [(tr("arc_done"), self.arcade_done, True)]
        self.modal = dict(title=tr("arc_over_title", i=a["i"], n=GAME_TRIES), lines=lines, buttons=btns, cols=len(btns),
                          esc=True, back=self.arcade_done)

    def arcade_again(self):
        a = self.arcade
        a["i"] += 1
        a["game"] = FlapGame()
        self._arcade_screen()

    def arcade_stop(self):
        """Esc during a try: stop playing.  Before the first flap of the first try nothing has happened yet."""
        a = self.arcade
        if not a:
            return
        g = a["game"]
        if a["i"] == 1 and g.state == "ready":
            self.arcade, self.modal = None, None
            return
        a["best"] = max(a["best"], g.score)
        self.arcade_best = max(self.arcade_best, g.score)
        self.arcade_done()

    def arcade_done(self):
        """The session is over: you sit at the computer while the 2 hours pass (the scene), then the stress is gone."""
        best = self.arcade["best"] if self.arcade else 0
        self.arcade, self.modal = None, None
        self.scene("game", lambda: self.game_effects(best))

    def game_effects(self, best):
        self.power_use()                                       # (only in your dorm room, on your computer)
        r = self.arcade_relief(best)
        self.say(tr("game_say") + " " + tr("arc_say", b=best, r=self.arcade_best, x=f"{r:.0f}"))
        self.do(GAME_HOURS, GAME_STAM, -r)

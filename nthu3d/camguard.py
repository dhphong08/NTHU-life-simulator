"""Keeping the camera out of things - why you could see through walls and things vanished up close.

The eye is a point with a near clipping plane 0.2 m in front of it: whatever comes closer than that is cut away,
and from inside a closed shape you see nothing of it (all its faces point away from you).  The game's collision
(nthu.world.blocked_pt) keeps the BODY 0.75 m from buildings, lamps, benches and tree trunks, but some props were
never solid (traffic-light poles, sign posts, the hospital canopy posts) and the crowns of
small trees hang down to head height.

So while the world is built, every shape that reaches the band of heights the eye can be at (sitting ... top of a
jump) is recorded here too, and the student may not step where the eye would come closer than CLEAR to one of
them.  The collision data of nthu/world.py stays as it is (the NPCs, the dogs and the trips use it unchanged).
"""

import math

EYE_BAND = (0.6, 2.4)      # lowest eye (sitting 0.85, minus the near plane) .. highest (1.65 + 0.5 jump, plus margin)
CLEAR = 0.45               # outdoors: > distance from the eye to the corners of its near plane (0.2 m ahead: ~0.31-0.37 m)
CLEAR_IN = 0.25            # indoors the near plane is 0.1 m (corners ~0.16-0.19 m), rooms are tight
_CELL = 4.0
PAD_MAX = 0.5              # blocked(x, z, pad) may grow the shapes by at most this much (the routes' room: nthu/paths.py)


class CamGuard:
    def __init__(self, clear=CLEAR):
        self.clear = clear
        self.shapes = []                 # ("r", x0, z0, x1, z1) or ("c", x, z, r), already grown by the clearance
        self._grid = {}

    def _in_band(self, y0, y1):
        return y1 > EYE_BAND[0] and y0 < EYE_BAND[1]

    def box(self, cor, y0, y1):
        """A box with corners cor = [(x, z) * 4] from height y0 to y1 (its bounding rectangle is kept out)."""
        if self._in_band(y0, y1):
            xs, zs = [c[0] for c in cor], [c[1] for c in cor]
            self.shapes.append(("r", min(xs) - self.clear, min(zs) - self.clear, max(xs) + self.clear, max(zs) + self.clear))

    def circle(self, x, z, r, y0, y1):
        if self._in_band(y0, y1):
            self.shapes.append(("c", x, z, r + self.clear))

    def ellipsoid(self, x, cy, z, rx, ry):
        """A leafy tree crown: its widest cross-section inside the eye band."""
        lo, hi = EYE_BAND
        y = min(max(cy, lo), hi)
        k = 1.0 - ((y - cy) / ry) ** 2
        if k > 0:
            self.shapes.append(("c", x, z, rx * math.sqrt(k) + self.clear))

    def cone(self, x, z, r, y0, h):
        """A pine: its widest cross-section inside the eye band."""
        lo, hi = EYE_BAND
        if y0 >= hi or y0 + h <= lo:
            return
        y = max(y0, lo)
        self.shapes.append(("c", x, z, r * (1.0 - (y - y0) / h) + self.clear))

    def freeze(self):
        """Sort the shapes into a grid of _CELL metre cells so that blocked() only looks at a few of them."""
        self._grid = {}
        for sh in self.shapes:
            if sh[0] == "r":
                x0, z0, x1, z1 = sh[1], sh[2], sh[3], sh[4]
            else:
                x0, z0, x1, z1 = sh[1] - sh[3], sh[2] - sh[3], sh[1] + sh[3], sh[2] + sh[3]
            x0, z0, x1, z1 = x0 - PAD_MAX, z0 - PAD_MAX, x1 + PAD_MAX, z1 + PAD_MAX
            for i in range(int(math.floor(x0 / _CELL)), int(math.floor(x1 / _CELL)) + 1):
                for j in range(int(math.floor(z0 / _CELL)), int(math.floor(z1 / _CELL)) + 1):
                    self._grid.setdefault((i, j), []).append(sh)

    def blocked(self, x, z, pad=0.0):
        """Would the eye standing at (x, z) be too close to something?  (pad: with that much more room round each
        shape - the routes keep it, so that one who cuts a corner of the way does not walk into a pole's guard.)"""
        for sh in self._grid.get((int(math.floor(x / _CELL)), int(math.floor(z / _CELL))), ()):
            if sh[0] == "r":
                if sh[1] - pad <= x <= sh[3] + pad and sh[2] - pad <= z <= sh[4] + pad:
                    return True
            elif (x - sh[1]) ** 2 + (z - sh[2]) ** 2 < (sh[3] + pad) ** 2:
                return True
        return False

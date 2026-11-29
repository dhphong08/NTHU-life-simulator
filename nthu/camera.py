"""The camera state the game works with: your eyes (first person) and the orbit camera of the short scenes.
(nthu3d/app.py puts the real Ursina camera where this says.)"""

import math

from .rig import EYE
from .world import WORLD_X, WORLD_Z

EYE_H = EYE                                   # eye height of the student (1.70 m: he is 1.83 m tall - rig.HEIGHT)


class Camera:
    """Two modes: first-person (the eyes of the student - the only view you play in) and an orbit camera
    that only the staged activity scenes use (activities.py switches to it and back)."""

    def __init__(self):
        self.fp = True
        self.dist_min = 8.0
        self.reset()

    def reset(self):
        self.yaw, self.pitch, self.dist = 0.0, 0.92, 125.0       # orbit camera
        self.target = [3.0, 0.0, -6.0]
        self.follow = False
        self.fyaw, self.fpitch, self.fov_k = 0.0, 0.04, 1.0       # first-person camera (pitch > 0 = looking down)
        self.eye = [0.0, EYE_H, 0.0]
        self.update()

    def update(self):
        """Clamp the angles, then work out where the eye is (px, py, pz)."""
        if self.fp:
            self.fpitch = max(-1.25, min(1.25, self.fpitch))
            self.fov_k = max(0.75, min(2.2, self.fov_k))
            yaw, pitch = self.fyaw, self.fpitch
        else:
            self.pitch = max(0.22, min(1.5, self.pitch))
            self.dist = max(self.dist_min, min(160.0, self.dist))
            self.target[0] = max(WORLD_X[0], min(WORLD_X[1], self.target[0]))     # (on the island)
            self.target[2] = max(WORLD_Z[0], min(WORLD_Z[1], self.target[2]))
            yaw, pitch = self.yaw, self.pitch
        cp, sp, cy, sy = math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw)
        if self.fp:
            self.px, self.py, self.pz = self.eye
        else:
            tx, ty, tz = self.target
            self.px, self.py, self.pz = tx + self.dist * sy * cp, ty + self.dist * sp, tz + self.dist * cy * cp

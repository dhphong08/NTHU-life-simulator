"""TRAP 1 - the one place where game coordinates become Ursina coordinates.

The game (package nthu) works in metres with
    x = east, y = up, z = SOUTH, angles in radians,
    first-person yaw: the eye looks along (-sin yaw, -cos yaw) on the ground; pitch > 0 looks down.
That is a RIGHT-handed system.  Ursina runs Panda3D as 'y-up-left': LEFT-handed, y up, z forward,
angles in degrees, and a positive rotation_y turns to the right.  Mirroring z turns one into the other:

        ursina (x, y, z)  =  game (x, y, -z)

The mirror also turns every triangle inside out; MeshBuilder.face() (meshes.py) takes care of that, and it is
the only other place that flips z (inline, because it runs for every vertex).  Everywhere else in nthu3d:
compute in game coordinates exactly like the pygame code did, and convert with these helpers.
"""

import math

from ursina import Vec3


def U(x, y, z):
    """Game point -> Ursina point."""
    return Vec3(x, y, -z)


def cam_rotation(yaw, pitch):
    """Game first-person yaw / pitch (radians) -> Ursina rotation (degrees).

    yaw 0 looks north in both worlds (game -z = Ursina +z).  Turning to face east is yaw -pi/2 in the game
    and rotation_y +90 in Ursina, hence the minus sign.  pitch > 0 looks down in both."""
    return Vec3(math.degrees(pitch), -math.degrees(yaw), 0.0)


def ground_axes(yaw):
    """(forward, right) unit vectors on the ground, in game coordinates, for a first-person yaw."""
    return (-math.sin(yaw), -math.cos(yaw)), (math.cos(yaw), -math.sin(yaw))


def hfov(vfov_deg, aspect):
    """Ursina's camera.fov is the HORIZONTAL angle; the game thinks in vertical angles (62 degrees)."""
    return math.degrees(2.0 * math.atan(math.tan(math.radians(vfov_deg) / 2.0) * aspect))

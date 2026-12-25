"""Mirrors.

Looking in one (nthu/wardrobe.py): the camera looks at you as the mirror does, the dialog stands beside you, and you turn
round (the left / right keys, or drag) - in your dorm room (also when a new game starts: who are you?), in UNIQLO's
fitting room and in the chair at Long Ka.

And the glass itself (the rooms' mirrors: interiors._mk) shows the room, and you in it: a second camera, the player's
eyes mirrored at the glass, draws what it sees into a texture - only while you are near a mirror and before it.  Your
own body is drawn for that camera alone; what a mirror hangs on is hidden from it (meshes.MIRROR_MASK).
"""

import math

from panda3d.core import (BitMask32, Camera as PandaCamera, CullFaceAttrib, Plane, Point3, RenderState, Texture, Vec3 as PVec3)
from ursina import application, camera, held_keys, mouse, window

from nthu.interiors import ROOMS, SALON_SEAT
from nthu.rig import SIZE as BODY_SIZE
from nthu.wardrobe import BARE_LEGS, HAT_COLORS, rgb, split

from .coords import U, cam_rotation, hfov
from .humans import Look
from .meshes import MAIN_MASK, MIRROR_MASK, MeshBuilder
from .shaders import glass_shader

VIEW_FAR, VIEW_NEAR = 3.1, 1.15                # metres from the camera to you: all of you / your face
_DM = ROOMS["dorm"]["mirrors"][0]              # (Hsin Dorm's tall mirror on the wall: you stand facing it, as far off as the
_DD = VIEW_FAR + 0.02                          #  camera goes - that stays in front of the glass and of what it hangs on)
# place -> (room, where you stand, the way you face = towards the mirror)
MIRRORS = {"dorm": ("dorm", _DM[0] + _DM[3] * _DD, _DM[2] + _DM[4] * _DD, math.atan2(-_DM[3], -_DM[4])),
           "uniqlo": ("bigcity", 13.1, -6.0, math.pi / 2), "salon": ("salon", SALON_SEAT[0], SALON_SEAT[1], math.pi)}
MIRRORS["create"] = MIRRORS["dorm"]
SEE = 9.0                                      # how near a mirror you must be for it to show anything
SIZE = (1280, 720)                             # of the picture in the glass


def _same_plane(a, b):
    """Do the glasses of two mirrors (interiors._mk) lie in one plane?  Then one camera serves both."""
    return abs(a[3] - b[3]) < 1e-3 and abs(a[4] - b[4]) < 1e-3 and abs((a[0] - b[0]) * b[3] + (a[2] - b[2]) * b[4]) < 0.01


class MirrorMixin:
    def my_look(self, outfit, me):
        """You in these clothes (a Look of humans.py: the top with the arms, and the other pieces on it)."""
        key = ("me",) + tuple(sorted(outfit.items())) + tuple(sorted(me.items()))
        lk = self._looks.get(key)
        if lk is None:
            pre = f"me_{me['sex']}_"
            top, tcol = split(outfit["top"])
            bot, bcol = split(outfit["trousers"])
            extra = [f"{pre}face_{me['face']}_{me['skin']}", f"{pre}hair_{me['hair']}"]
            if outfit["shoes"]:                        # (none in bed)
                extra.append(f"{pre}shoe_{outfit['shoes']}")
            if top == "overalls":                      # (they are the trousers too, in the colour of the top)
                bcol = tcol
            else:
                extra.append(f"{pre}bot_{bot}")
                if bot in BARE_LEGS:
                    extra.append(pre + "socks")
                elif me["sex"] == "f" and bot in ("jeans", "leggings") and outfit["shoes"]:   # (they end above the ankle)
                    extra.append(pre + "anklets")
            if outfit["hat"]:
                extra.append(pre + "hat")
            if outfit["glasses"]:
                extra.append(pre + "glasses")
            lk = Look(f"{pre}top_{top}", self.humans.skins[f"{me['sex']}_{me['skin']}"], rgb(tcol), rgb(bcol), rgb(me["hair_col"]), None, 5)
            lk.extra, lk.hat = tuple(extra), bool(outfit["hat"])
            lk.accent = rgb(HAT_COLORS[outfit["hat"]]) if outfit["hat"] else (0, 0, 0)
            self._looks[key] = lk
        return lk

    # ================= looking in a mirror =================
    def on_mirror(self, opened):
        c = self.cam
        if opened:
            self._mirror_cam = (c.fp, c.fyaw, c.fpitch, c.fov_k)
            c.fp = False
            self.fade = max(self.fade, 0.6)
        elif getattr(self, "_mirror_cam", None):
            c.fp, c.fyaw, c.fpitch, c.fov_k = self._mirror_cam
            self._mirror_cam = None
            self.fade = max(self.fade, 0.6)

    def update_mirror(self, dt):
        m = self.mirror
        if not m:
            return
        if not (self.modal and self.modal.get("kind") == "mirror"):    # (another dialog came up, a game was loaded ...)
            return self.close_mirror()
        k = (self.held("right") or held_keys["right arrow"]) - (self.held("left") or held_keys["left arrow"])
        m["spin"] += 2.4 * dt * k
        if self.onscreen and held_keys["left mouse"] and mouse.x < 0.05 and not mouse.hovered_entity:
            m["spin"] += mouse.velocity[0] * 6.0
        if m["place"] == "salon":                                      # (the chair turns only so far)
            m["spin"] = max(-1.3, min(1.3, m["spin"]))

    def mirror_scroll(self, d):
        self.mirror["zoom"] = max(0.0, min(1.0, self.mirror["zoom"] + 0.2 * d))

    def place_mirror_camera(self):
        """The camera where the mirror hangs; you stand left of the middle of the screen (the dialog is on the right)."""
        m, c = self.mirror, self.cam
        _room, x, z, head = MIRRORS[m["place"]]
        k = m["zoom"]
        k = k * k * (3.0 - 2.0 * k)
        sit = m["place"] == "salon"
        far = 1.78 if sit else VIEW_FAR
        dist = far + (VIEW_NEAR - far) * k
        sz = BODY_SIZE[m["look"]["sex"]]
        y, pitch = (1.12 + 0.22 * k - 0.8 * (1.0 - sz), 0.05 * (1.0 - k)) if sit else ((1.22 + 0.42 * k) * sz, 0.085 * (1.0 - k))
        fx, fz = math.sin(head), math.cos(head)
        vfov = 40.0
        half = math.tan(math.radians(vfov / 2)) * dist * window.aspect_ratio       # (half the screen's width, at you)
        shift = 0.30 * half                                                         # (you: 30% left of the middle)
        c.px, c.py, c.pz = x + fx * dist, y, z + fz * dist
        c.yaw = math.atan2(fx, fz)                                                  # (looking back along -f)
        c.pitch = pitch
        right = (math.cos(c.yaw), -math.sin(c.yaw))
        c.px, c.pz = c.px + right[0] * shift, c.pz + right[1] * shift
        camera.position = U(c.px, c.py, c.pz)
        camera.rotation = cam_rotation(c.yaw, pitch)
        camera.fov = hfov(vfov, window.aspect_ratio)

    def draw_mirror(self):
        from .people import IDLE, pose_seated
        m = self.mirror
        _room, x, z, head = MIRRORS[m["place"]]
        lk = self.my_look(m["try_on"], m["look"])
        if m["place"] == "salon":
            key = ("sit", 0.5, 0)
            loop = self.looped(key, lk, 32, pose_seated(0.5, 0), 6.0, key)
        else:
            loop = self.looped("idle", lk, 40, IDLE[lk.sex], 5.0)
        self.human(lk, x, z, head + m["spin"], *loop, smile=0.55, near=True)

    # ================= the glass =================
    def build_glass(self, root, m):
        """The glass of one mirror of a room (it is drawn with whatever the mirror camera last saw)."""
        x, y, z, nx, nz, w, h = m
        sx, sz = nz, -nx                                            # (along the glass)
        b = MeshBuilder()
        b.face([(x + sx * a * w / 2, y + c * h / 2, z + sz * a * w / 2) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))], (1, 1, 1, 1), (nx, 0.0, nz))
        e = b.entity(root, None, shadows=False, name="glass")
        e.setShader(glass_shader)
        e.set_shader_input("reflection", self.mirror_texture())
        e.set_shader_input("refl_on", 0.0)
        e.hide(BitMask32(MIRROR_MASK))
        return e

    def mirror_texture(self):
        if getattr(self, "_mirror_tex", None) is None:
            self._mirror_tex = Texture("mirror")
            self._mirror_buf, self._mirror_np, self._mirror_now = None, None, None
            # (the player's camera does not see what only the mirrors show, nor the other way round)
            application.base.cam.node().set_camera_mask(BitMask32(MAIN_MASK))
        return self._mirror_tex

    def _mirror_on(self):
        """The mirror's camera and the buffer it draws into, made the first time a mirror is near."""
        base = application.base
        buf = self._mirror_buf = base.win.make_texture_buffer("mirror", SIZE[0], SIZE[1], self._mirror_tex)
        if buf is None:
            return False
        buf.set_sort(-50)
        cam = PandaCamera("mirror")
        cam.set_lens(base.cam.node().get_lens())
        cam.set_camera_mask(BitMask32(MIRROR_MASK))
        cam.set_initial_state(RenderState.make(CullFaceAttrib.make_reverse()))
        self._mirror_np = base.render.attach_new_node(cam)
        buf.make_display_region().set_camera(self._mirror_np)
        return True

    def mirror_seen(self):
        """(its number in the room, the mirror) that you can see now: near, before it, looking its way - the nearest."""
        if not self.inside or self.mirror or self.anim:
            return None
        c = self.cam
        (px, pz), yaw = (self.pl_pos, c.fyaw) if c.fp else ((c.px, c.pz), c.yaw)      # (the camera of a scene sees it too)
        vx, vz = -math.sin(yaw), -math.cos(yaw)
        best = None
        for i, m in enumerate(ROOMS[self.room]["mirrors"]):
            x, _y, z, nx, nz, w, _h = m
            off = (px - x) * nx + (pz - z) * nz
            side = abs((px - x) * nz - (pz - z) * nx)
            d = math.hypot(px - x, pz - z)
            if off < 0.12 or off > SEE or side > w / 2 + SEE or vx * nx + vz * nz > 0.75:
                continue
            if best is None or d < best[0]:
                best = (d, i, m)
        return best and best[1:]

    def update_reflection(self):
        """Point the mirror's camera (the player's eyes, mirrored at the glass) - or switch it off."""
        seen = self.mirror_seen()
        room = self.rooms.get(self.room) if self.inside else None
        glass = room["glass"] if room else []
        if seen and self._mirror_buf is None and not self._mirror_on():
            seen = None
        if getattr(self, "_mirror_buf", None) is not None:
            self._mirror_buf.set_active(bool(seen))
        ms = ROOMS[self.room]["mirrors"] if room else []
        for i, e in enumerate(glass):                      # (the mirrors in the same plane - Long Ka's three - show it too)
            on = 1.0 if seen and (seen[0] == i or _same_plane(ms[i], seen[1])) else 0.0
            if getattr(e, "refl", None) != on:
                e.refl = on
                e.set_shader_input("refl_on", on)
        self._mirror_now = seen
        if seen:
            x, y, z, nx, nz, _w, _h = seen[1]
            p, n = U(x, y, z), U(nx, 0.0, nz)
            plane = Plane(PVec3(n[0], n[1], n[2]), Point3(p[0], p[1], p[2]))
            base = application.base
            self._mirror_np.set_mat(base.cam.get_mat(base.render) * plane.get_reflection_mat())
            self._mirror_np.node().set_lens(base.cam.node().get_lens())

    def draw_reflected(self):
        """You, for the mirror to show."""
        if not getattr(self, "_mirror_now", None) or not self.cam.fp:
            return
        from .people import IDLE, WALK, walk_round
        lk = self.my_look(self.outfit, self.me)
        x, z = self.pl_pos
        head = self.cam.fyaw + math.pi
        if self.moving and self.seated is None:
            loop = (self.frame_of("walk", lk, 48, WALK[lk.sex], walk_round(lk.sex, self.pl_phase * 0.5)),)
        else:
            loop = self.looped("idle", lk, 40, IDLE[lk.sex], 5.0)
        self.human(lk, x, z, head, *loop, smile=0.3, near=True, gaze=(0.0, max(-0.5, min(0.6, self.cam.fpitch))), y=self.jump_y)

"""Keyboard and mouse (port of nthu/controls.py).  The default keys - players change them in Settings -> Controls
(settings.py), so the code asks self.held(action) / self.action_of(key) instead of naming keys:

    W A S D ... walk (Shift = run; on a Ubike you ride)     mouse ... look around       wheel ... zoom (field of view)
    E ......... interact                                     F ....... friends list      M ....... menu panel
    T ......... your timetable
    Space ..... jump (on a trip: skip it)                    Ctrl .... sit down / stand up
    Tab ....... map                                          Esc ..... settings / close  0-9 ..... quiz cheat code (fixed)
    In the main menu (mainmenu.py): the mouse, or the arrow keys / W / S / Tab and Enter / Space; Esc: quit the game?
    In the computer game (Blue Magpie, arcade.py): Space (the jump key) / W / Up / a click flap, Esc stops playing.
    At penalties (penalty.py): the mouse / the walking keys aim, hold the click or the jump key and let go to shoot.
    Free throws (freethrow.py): the same.  The ball on the Sports Field (fieldball.py): walk into it to dribble;
                near it, hold the left button and let go to kick it where you look.
    Left click  a building, its name tag or a place on the map: show the way there (you walk it yourself; click
                it again to hide it); any key or click skips a scene

The first-person angles live in self.cam (an nthu.camera.Camera: fyaw / fpitch / fov_k, and the orbit camera of
the scenes), because the game's own code (place.py, interact.py, activities.py) reads and turns self.cam too.
While the cursor is free (map, menu panel) you look around by dragging with the left button, as before.
"""

import math

from ursina import held_keys, mouse

from nthu.config import BIKE_SPEED, JUMP_V, RUN_SPEED, WALK_SPEED
from nthu.data import ZONE_NAMES
from nthu.i18n import tr
from nthu.interiors import int_free
from nthu.traffic import BIKE_HL, NEAR, STILL_V
from nthu.world import blocked_pt, near_zone_wall, zone_of, ZONE_STOP

from .buses import HD as BUS_HD, HW as BUS_HW
from .camguard import CLEAR
from .coords import ground_axes

MOUSE_YAW, MOUSE_PITCH = 3.6, 2.88       # radians per screen height = 0.005 / 0.004 rad per pixel at 720 px, as before
DRAG = 6.0 / 720.0                       # a press that moves further than 6 px is a drag (look), not a click
ANY_KEY_AFTER = 0.6                      # a dialog that any key closes listens this long after it came up (seconds)
NO_KEYS = ("shift", "control", "alt", "lwin", "rwin", "lmeta", "rmeta", "print_screen", "caps_lock", "num_lock", "scroll_lock")
VEH_BODY = {"bus": (BUS_HW, BUS_HD), "bike": (0.35, BIKE_HL)}   # (half width, half length) of the models, metres


def veh_gap(v, x, z):
    """How far the point (x, z) is outside a vehicle's body (negative: inside it), along its length or across it."""
    hw, hl = VEH_BODY.get(v["kind"], (v["hw"], v["hl"]))
    dx, dz = x - v["x"], z - v["z"]
    sn, cs = math.sin(v["head"]), math.cos(v["head"])
    return max(abs(dx * sn + dz * cs) - hl, abs(dx * cs - dz * sn) - hw)


class ControlsMixin:
    def on_input(self, key):
        if key.endswith(" hold"):                                  # (the key repeat of a held key)
            return
        if self.modal and self.modal.get("kind") == "keycap":      # Settings -> Controls waits for a new key
            return self.capture_key(key)
        if self.modal and self.modal.get("kind") == "mainmenu":    # the main menu: the arrow keys, Enter, Esc
            return self.main_menu_key(key)
        if self.modal and self.modal.get("any_key"):               # the intro of a new game: any key or click goes on
            return self.any_key(key)
        if self.modal and self.modal.get("kind") == "arcade":      # the computer game: flap, or Esc to stop
            return self.arcade_key(key)
        if self.modal and self.modal.get("kind") == "penalty":     # penalties: load the kick, shoot, or Esc to stop
            return self.pen_key(key)
        if self.modal and self.modal.get("kind") == "freethrow":   # free throws: the same
            return self.ft_key(key)
        if self.mirror and key in ("scroll up", "scroll down"):    # the mirror: closer / further away
            return self.mirror_scroll(1 if key == "scroll up" else -1)
        act = self.action_of(key)
        if act == "dup":
            return
        if act == "menu" and not self.modal:
            self.show_panel = not self.show_panel                  # (also while a scene plays: watch your stats change)
            return
        if self.act and (key in ("left mouse down", "right mouse down") or
                         (not key.endswith(" up") and "mouse" not in key and "scroll" not in key)):
            self.skip_act()                                        # any click or key ends the scene
            return
        if key in ("left mouse down", "left mouse up") and self.fb_mouse(key):
            self._down, self._dragging = None, False                # (the ball on the field: a kick)
            return
        if key == "left mouse down":
            self._down = None if (mouse.hovered_entity or not self.onscreen) else self.ui_mouse()
            self._dragging = False
            return
        if key == "left mouse up":
            down = getattr(self, "_down", None)
            if down is not None and not getattr(self, "_dragging", False):
                self.click_world(down)
            self._down, self._dragging = None, False
            return
        if key == "escape":
            if self.show_map:
                self.show_map = False
            elif self.modal is None:
                if not self.over and not self.anim:
                    self.open_settings()
            elif self.modal.get("esc"):
                back = self.modal.get("back")                    # (a sub-page of the settings: back to them)
                self.modal = None
                if back:
                    back()
        elif self.modal:                                         # (a dialog takes the mouse; keys wait)
            if len(key) == 1 and key.isdigit():                  # quiz cheat code (2203)
                self.quiz_key(key)
            elif act == "friends" and self.modal.get("kind") == "friends":
                self.toggle_friends()                            # the friends key again: close the list
            elif act == "timetable" and self.modal.get("kind") == "timetable":
                self.toggle_timetable()                          # (the same for the timetable)
            elif act == "admin" and self.modal.get("kind") == "admin":
                self.toggle_admin()                              # (and for the admin powers)
        elif act == "map" and not self.over:
            self.show_map = not self.show_map
        elif act == "jump":
            if self.anim:
                self.anim["i"] = len(self.anim["legs"])          # skip the trip: you are there
            else:
                self.jump()
        elif act == "sit":
            self.toggle_sit()
        elif act == "interact" and not self.show_map:
            self.interact()
        elif act == "friends" and not self.anim and not self.show_map:
            self.toggle_friends()
        elif act == "timetable" and not self.anim and not self.show_map:
            self.toggle_timetable()
        elif act == "admin" and not self.show_map:
            self.toggle_admin()
        elif key == "scroll up":
            self.cam.fov_k = min(2.2, self.cam.fov_k * 1.1)      # narrower field of view = zoom in
        elif key == "scroll down":
            self.cam.fov_k = max(0.75, self.cam.fov_k / 1.1)

    def any_key(self, key):
        """A dialog that any key or click closes (m["any_key"]: what comes then).  Not one that was meant for what was
        there before it (the double click on Start), a click on one of its buttons, the wheel, a key let go, nor the
        keys of Windows (Alt + Tab, a picture of the screen)."""
        m = self.modal
        if (self.clock_t - m.get("since", self.clock_t) < ANY_KEY_AFTER or key.endswith(" up") or "scroll" in key
                or key == "double click" or key.split(" ")[-1] in NO_KEYS or ("mouse" in key and mouse.hovered_entity)):
            return
        self.modal = None
        m["any_key"]()

    def _busy(self):
        return self.modal or self.show_map or self.anim or self.act or self.over or self.fall_t > 0

    def jump(self):
        """Space: a little hop on the spot (sitting: stand up instead)."""
        if self._busy() or self.biking or self.petting:
            return
        if self.seated is not None:
            return self.stand_up()
        if self.ground_sit:
            self.ground_sit = False
            return
        if self.jump_y <= 0.0:
            self.jump_v = JUMP_V

    def toggle_sit(self):
        """Ctrl: sit down - on the bench / pew in front of you if there is one, else on the ground - or stand up."""
        if self._busy() or self.biking:
            return
        if self.seated is not None:
            return self.stand_up()
        if self.ground_sit:
            self.ground_sit = False
            return
        p = self.prompt
        if p and p.get("sit"):                                   # a free lake bench / church pew right here
            return p["act"]()
        if self.jump_y <= 0.0:
            self.ground_sit = True
            self.tip(tr("t_ground_sit"))

    def look(self, dyaw, dpitch):
        c = self.cam
        if not c.fp or self.modal:                               # (the scenes steer their own camera)
            return
        c.fyaw -= dyaw
        c.fpitch = max(-1.25, min(1.25, c.fpitch - dpitch))
        c.fyaw = (c.fyaw + math.pi) % (2 * math.pi) - math.pi
        self.look_t, self.yaw_goal, self.pitch_goal = self.clock_t, None, None

    def look_update(self):
        if not self.onscreen:
            return
        v = mouse.velocity                                       # (screen heights moved since the last frame)
        k = self.sens                                            # (Settings: mouse sensitivity)
        if mouse.locked:
            if self.pen and self.pen_on():                       # (penalties: the mouse moves the aim)
                if v[0] or v[1]:
                    self.pen_look(v)
                return
            if self.ft and self.ft_on():                         # (free throws: the mark over the rim)
                if v[0]:
                    self.ft_look(v)
                return
            if v[0] or v[1]:
                self.look(v[0] * MOUSE_YAW * k, v[1] * MOUSE_PITCH * k)
            return
        down = getattr(self, "_down", None)                      # cursor free: drag with the left button to look
        if down is not None and held_keys["left mouse"]:
            if not self._dragging and math.hypot(mouse.x - down[0], mouse.y - down[1]) > DRAG:
                self._dragging = True
            if self._dragging and (v[0] or v[1]):
                self.look(v[0] * MOUSE_YAW * k, v[1] * MOUSE_PITCH * k)

    def keys_update(self, dt):
        self.moving, self.speed_now = False, 0.0
        if self.modal or self.show_map or self.anim or self.act or self.over or self.fall_t > 0:
            return
        mf = self.held("forward") - self.held("back")
        ms = self.held("right") - self.held("left")
        if not (mf or ms):
            return
        if self.seated is not None:
            self.stand_up()
        self.ground_sit = False                                  # walking off = standing up
        run = bool(self.held("run")) and not self.biking
        speed = BIKE_SPEED if self.biking else (RUN_SPEED if run else WALK_SPEED)
        (fx, fz), (rx, rz) = ground_axes(self.cam.fyaw)
        n = math.hypot(mf, ms)
        dx = (fx * mf + rx * ms) / n * speed * dt
        dz = (fz * mf + rz * ms) / n * speed * dt
        moved = self.step(dx, dz)
        if moved > 0:
            self.moving, self.speed_now = True, moved / max(dt, 1e-6)
            self.yaw_goal = None
            self.pl_phase += dt * (14 if self.biking else (11 if run else 8))
            if not self.inside:
                self.move_cost(moved, "bike" if self.biking else ("run" if run else "walk"))

    # ---------- walking with collisions (walls, furniture, the camera guard and the borders between the areas) ----------
    def can_stand(self, nx, nz, ox, oz):
        if self.inside:
            return int_free(self.room, nx, nz, 0.30) and not self.room_guard_blocked(nx, nz)
        if zone_of(nx, nz) != zone_of(ox, oz) or near_zone_wall(nx, nz, 0.75):
            self._at_border = True                               # (the edge of the area: only the bus goes on)
            return False
        if blocked_pt(nx, nz, 0.75, 0.35) or self.vehicle_in_way(nx, nz, ox, oz):
            return False
        guard = getattr(self, "guard", None)                     # (props at head height: see camguard.py)
        return guard is None or not guard.blocked(nx, nz)

    def vehicle_in_way(self, nx, nz, ox, oz):
        """A bus or a Ubike that stands still (at its stop, at a red light) is solid: you walk round it - you used to
        walk straight through it (only a moving one runs you over: VehicleMixin.update_hits).  The eye keeps CLEAR
        from its body, as from everything else (camguard.py); a step that takes you further away is always allowed
        (a bus that stopped right next to you)."""
        for v in self.vehicles:
            if v.get("speed", 9.0) >= STILL_V or abs(v["x"] - nx) > NEAR or abs(v["z"] - nz) > NEAR:
                continue
            g = veh_gap(v, nx, nz)
            if g < CLEAR and g < veh_gap(v, ox, oz) - 1e-4:
                return True
        return False

    def step(self, dx, dz):
        """Move the student (with sliding along walls); returns the distance really walked."""
        x, z = self.walk_pos
        if not self.inside and not self.can_stand(x, z, x, z):   # stuck inside something: let him walk out
            if zone_of(x + dx, z + dz) != zone_of(x, z):         # (but never into another area)
                return 0.0
            self.walk_pos = [x + dx, z + dz]
            return math.hypot(dx, dz)
        tries = [(dx, dz), (dx, 0.0), (0.0, dz)]
        for ang in (0.6, -0.6, 1.2, -1.2):                       # then a little to the side: round things (a tree, a
            c, s = math.cos(ang), math.sin(ang)                  # pole) are walked round instead of stopping you dead
            tries.append(((dx * c - dz * s) * c, (dx * s + dz * c) * c))
        best, best_p = None, 0.0                                 # (the way you want to go is not free: of the others,
        for i, (ax, az) in enumerate(tries):                     #  the one that gets you furthest - the first free one
            self._at_border = False                              #  was taken before, and walking almost straight at a
            if (ax or az) and self.can_stand(x + ax, z + az, x, z):   #  pole, the slide along an axis moved you a
                if i == 0:                                       #  millimetre a step: you never got round it)
                    self.walk_pos = [x + ax, z + az]
                    return math.hypot(ax, az)
                p = ax * dx + az * dz                            # (how far along the way you want to go)
                if p > best_p:
                    best, best_p = (ax, az), p
            if i == 0 and self._at_border:                       # walked into the border (sliding along it or not)
                self.border_hint(zone_of(x, z))
        if best:
            self.walk_pos = [x + best[0], z + best[1]]
            return math.hypot(*best)
        return 0.0

    def border_hint(self, zone):
        """At the edge of an area: say how to get across (not again and again while you keep pushing)."""
        if self.toast or self.clock_t - getattr(self, "_border_t", -99.0) < 6.0:
            return
        self._border_t = self.clock_t
        if self.typhoon:
            msg = tr("t_border_typhoon", zone=ZONE_NAMES[zone])
        else:
            msg = tr("t_border", zone=ZONE_NAMES[zone], stop=tr("stop_" + ZONE_STOP[zone]))
        self.toast = [msg, 4.5]                                  # (only on screen: a hint, not news for the log)

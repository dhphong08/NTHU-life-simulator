"""The Ursina window and the main loop (it replaced the game's first, pygame App).

The game's own code runs unchanged underneath, as mixins of App3D:
    nthu.sim.Sim ................ rules, clock, dialogs          nthu.interact.InteractMixin .. the E key, sitting
    nthu.place.LocationMixin .... trips, doors, waking up       nthu.npcs.NpcMixin ........... the walkers
    nthu.vehicles.VehicleMixin .. buses, Ubike riders, hits     nthu.dogs.DogMixin ........... the stray dogs
    nthu.friends3d.FriendViewMixin  where friends stand          nthu.activities.ActMixin ..... the short scenes
    nthu.ride.RideMixin ......... the bus ride, your Ubike's wheels
and the nthu3d mixins draw it all and read the keyboard and mouse:
    render_world / render_interior / render_base / sky (the world, rooms, light)   people / buses / weather (what moves)
    ui / uimap / panel (HUD, map, menu)                                    controls (keys and mouse)
    mainmenu (what the game opens with: Start, Load a saved game)
    arcade (the computer game of your dorm room - its rules: nthu.sim_arcade)
    penalty (penalties at the Sports Field - their rules: nthu.penalty)   fieldball (the ball on the field: nthu.fieldball)
    freethrow (free throws in the Gymnasium's basketball hall, its rims and nets - the rules: nthu.freethrow)
    mirror (looking at yourself, changing and trying on clothes - its rules: nthu.wardrobe)
    settings (display mode, mouse sensitivity, key bindings - saved per computer)
"""

import math
import random
import time as _time                                   # (Ursina stores the frame time in time.dt)

import pygame
from panda3d.core import AntialiasAttrib, loadPrcFileData
from ursina import Entity, Ursina, application, camera, window

from nthu.activities import ActMixin
from nthu.camera import Camera, EYE_H
from nthu.config import GRAVITY, SIT_EYE
from nthu.dogs import DogMixin
from nthu.friends3d import FriendViewMixin
from nthu.interact import InteractMixin
from nthu.interiors import CHURCH_PEW_Y, int_free
from nthu.npcs import NpcMixin
from nthu.paths import add_blocker, path_at
from nthu.place import LocationMixin
from nthu.ride import BIKE_EYE, RideMixin
from nthu.rig import SEATED_EYE
from nthu.savegame import SaveMixin
from nthu.sim import Sim
from nthu.traffic import FALL_T
from nthu.vehicles import VehicleMixin
from nthu.world import BENCH_SEAT_Y, blocked_pt, door, PLACE_ZONE, zone_of

from .arcade import ArcadeUiMixin
from .buses import BusMixin
from .controls import ControlsMixin
from .coords import U, cam_rotation, hfov
from .fieldball import FieldBallUiMixin
from . import fonts                                    # noqa: F401  (how Ursina's Text loads fonts - before the first text)
from .freethrow import FreeThrowUiMixin
from .mainmenu import MainMenuMixin
from .mirror import MirrorMixin
from .panel import PanelMixin
from .penalty import PenaltyUiMixin
from .people import PeopleMixin
from .render_base import LightingMixin
from .render_interior import InteriorMixin
from .render_world import WorldMixin
from .settings import SettingsMixin
from .sky import SkyMixin
from .ui import UiMixin
from .uimap import MapMixin
from .weather import WeatherMixin
from .admin import AdminMixin

VFOV, VFOV_ORBIT = 62.0, 45.0                          # vertical field of view: your eyes / the scene camera (degrees)
FPS = 60                                               # frame-rate cap (frames per second)


def _refresh_hz():
    """The refresh rate of the main monitor (Windows; None elsewhere or when unknown)."""
    try:
        import ctypes
        dc = ctypes.windll.user32.GetDC(0)
        hz = ctypes.windll.gdi32.GetDeviceCaps(dc, 116)          # (116 = VREFRESH)
        ctypes.windll.user32.ReleaseDC(0, dc)
        return hz if hz > 1 else None
    except Exception:
        return None


def _vsync_ok():
    """Vsync together with the cap only on a 60 / 120 / 240 Hz screen: on a 144 Hz one it would make the frames
    judder (some shown for 2 refreshes, some for 3), so there the cap alone paces the frames."""
    hz = _refresh_hz()
    if hz is None:
        return True
    k = hz / FPS
    return round(k) >= 1 and abs(k - round(k)) < 0.05


class App3D(AdminMixin, MainMenuMixin, SettingsMixin, ControlsMixin, UiMixin, MapMixin, PanelMixin, ArcadeUiMixin, PenaltyUiMixin,
            FreeThrowUiMixin, FieldBallUiMixin, MirrorMixin, PeopleMixin, BusMixin, WeatherMixin, InteriorMixin, WorldMixin,
            LightingMixin, SkyMixin, NpcMixin, VehicleMixin, DogMixin, FriendViewMixin, ActMixin, RideMixin, InteractMixin,
            LocationMixin, SaveMixin, Sim):
    def __init__(self, window_type="onscreen", size=(1200, 720)):
        # (development_mode=False would force fullscreen behind Settings' back: keep it on and switch its tools off
        #  below; the game goes fullscreen below through set_display_mode, so Settings -> Window can undo it)
        loadPrcFileData("", "framebuffer-multisample 1\nmultisamples 2")        # (smooth edges: 2 samples a pixel)
        self.ursina = Ursina(title="NTHU Life Simulator 3D", borderless=False, size=size, vsync=_vsync_ok(),
                             window_type=window_type, development_mode=True)
        self.onscreen = window_type == "onscreen"
        application.base.render.set_antialias(AntialiasAttrib.M_multisample)
        self.clock_t = 0.0
        self.setup_settings()                          # (mouse sensitivity and keys: before any sentence is written)
        if application.hot_reloader:
            application.hot_reloader.enabled = False   # (its F5 / F6 keys would reload the code mid-game)
        for name in ("cog_button", "entity_counter", "collider_counter", "exit_button", "fps_counter", "editor_ui"):
            if getattr(window, name, None) is not None:  # (Ursina's developer overlay: the fps counter covered the map)
                getattr(window, name).enabled = False
        if getattr(window, "input_entity", None) is not None:
            window.input_entity.enabled = False        # (its F10 wireframe / F11 fullscreen behind Settings' back / F12 overlay)
        if not self.onscreen:                          # (no window events offscreen: size the UI lens ourselves)
            camera.ui_lens.set_film_size(camera.ui_size * 0.5 * window.aspect_ratio, camera.ui_size * 0.5)
        camera.clip_plane_near, camera.clip_plane_far = 0.2, 2500.0
        self.map_zone, self._mist = "GF", 0.0          # the map you are on (only that one is drawn), the bus's mist
        # the app state the game's mixins (nthu/) read and write
        self.cam = Camera()
        self.clock_t, self.dt, self.display_mode = 0.0, 1 / 60, "window"
        self.set_display_mode("fullscreen")            # the game starts fullscreen (Settings -> Window: back to 1200 x 720)
        self.walk_pos, self.pl_pos, self.pl_head, self.pl_phase = [0.0, 0.0], door("dorm"), 0.0, 0.0
        self.eye_h, self.eye_now, self.moving, self.speed_now = EYE_H, EYE_H, False, 0.0
        self.look_t, self.yaw_goal, self.pitch_goal = -9.0, None, None
        self.jump_y, self.jump_v, self.ground_sit = 0.0, 0.0, False
        self.anim, self.arrive_cb, self.act, self.death = None, None, None, None
        self.shown_t, self.wf_s = None, 0.0
        self.toast, self.prompt, self.fade = None, None, 0.0
        self.fall_t, self.hit_cd, self.fall_dir, self.fall_kick, self.shake = 0.0, 0.0, 0.0, 0.0, 0.0
        self.vehicles, self.pbike, self.bus_vis = [], None, None
        self.bus_state, self.bus_done, self._bus_day, self._veh_t = {}, set(), -1, None
        self.hit_grace, self._starting, self._arriving = 0.0, False, False
        self.invite_timer, self.inviter = 90.0, None
        self.rng = random.Random(5)
        self.npcs, self.riders = [], []
        self.bike_cr, self.bike_steer, self.bike_v = 0.0, 0.0, 0.0
        self._bike_last, self._bike_h = None, 0.0
        self.dogs, self.petting = [], None
        self._room_spots, self._lake_spots = {}, None
        self.show_map, self.show_panel = False, False
        self.people_now = []
        self.make_npcs()
        self.setup_lighting()
        self.setup_interiors()
        self.build_world()
        add_blocker(self.guard.blocked)                # (the pink way and the trips keep out of tree crowns and posts)
        self.build_rooms()
        self.setup_people()
        self.setup_buses()
        self.setup_weather()
        Sim.__init__(self)                             # -> reset(): a new game is ready behind the main menu
        self.edges()
        self.make_ui()
        self.make_main_menu()
        self.open_main_menu()                          # (Start: reset() again - the intro dialog, in your dorm room)
        self.driver = Entity(name="driver", update=self.frame, input=self.on_input)

    def run(self):
        """The main loop: pygame's clock holds it at FPS frames a second, Ursina draws one frame per step."""
        application.load_settings()                    # (what Ursina.run() does before its own loop)
        clock = pygame.time.Clock()
        while True:
            clock.tick(FPS)
            self.ursina.step()

    # ---------- game hooks (as nthu/app.py) ----------
    def reset(self):
        self.close_main_menu()                         # (you come from there: Start, or a saved game)
        self.anim, self.arrive_cb, self.inviter = None, None, None
        self.bus_vis, self._bike_last = None, None
        self.death, self.act = None, None
        self.nav = None                                # (no way drawn on the map: see uimap.set_nav)
        self.fall_t, self.hit_cd, self.toast, self.prompt = 0.0, 0.0, None, None
        self.jump_y, self.jump_v, self.ground_sit = 0.0, 0.0, False
        self.bus_state.clear()
        self.bus_done.clear()
        self._veh_t = None
        self.cam.fp = True
        Sim.reset(self)
        self.spawn_dogs()
        self.enter_building("dorm", fade=False)        # the game starts in your room
        self.shown_t = self.day * 24 + self.hour       # lighting starts exactly at the in-game time
        self._autosave_day = self.day                  # (the autosave: from the next morning on)
        self.offer_guide()                             # (the intro dialog: How to play)

    def tip(self, text, secs=3.2):
        if self.main_menu:                             # (what happens in the street behind it is no news)
            return
        Sim.tip(self, text, secs)
        self.toast = [text, secs]

    def quit(self):
        application.quit()

    def set_display_mode(self, mode):
        """Settings -> display mode: "window" or "fullscreen" (Ursina's is a borderless window covering the screen)."""
        if mode == self.display_mode or not self.onscreen:
            self.display_mode = mode
            return
        self.display_mode = mode
        if mode == "window":
            window.fullscreen = False
            window.borderless = False
        else:
            window.borderless = True
            window.fullscreen = True

    def free_at(self, x, z):
        """May the student stand here?  (can_stand without its rules that depend on the step: the border of the area,
        a bus standing next to you)"""
        if self.inside:
            return int_free(self.room, x, z, 0.30) and not self.room_guard_blocked(x, z)
        return not blocked_pt(x, z, 0.75, 0.35) and not self.guard.blocked(x, z)

    def unstick(self):
        """Standing somewhere you may not stand (a camera keep-out zone after standing up, say): move to the
        nearest free spot (in the same area of the map) with room around it - the very nearest free spot can be a
        tiny pocket closed all round, where you could not move any more - or else to the nearest free spot."""
        x, z = self.walk_pos
        if self.free_at(x, z):
            return
        zn = None if self.inside else zone_of(x, z)
        first, room = None, ((0.25, 0.0), (-0.25, 0.0), (0.0, 0.25), (0.0, -0.25))     # (room: free 0.25 m around too)
        for i in range(1, 91):                         # (up to 9 m: a saved game from before a building stood there)
            r = 0.1 * i
            for j in range(24):
                a = j * math.pi / 12
                nx, nz = x + math.cos(a) * r, z + math.sin(a) * r
                if (zn is None or zone_of(nx, nz) == zn) and self.free_at(nx, nz):
                    if all(self.free_at(nx + ox, nz + oz) for ox, oz in room):
                        self.walk_pos = [nx, nz]
                        return
                    first = first or [nx, nz]
        if first:
            self.walk_pos = first

    # ================= every frame (port of App.update, then the drawing) =================
    def frame(self):
        dt = min(0.05, getattr(_time, "dt", 1 / 60) or 1 / 60)
        self.dt = dt
        self.look_update()
        self.keys_update(dt)
        self.update(dt)
        self.map_zone = self.zone_now()
        self.show_room()
        self.show_zone()
        self.update_mist()
        self.place_camera(dt)
        self.update_reflection()
        self.update_light(dt)
        self.update_world(dt)
        self.update_room(dt)
        self.update_weather(dt)
        self.update_bus_models()
        self.update_shadows()
        self.draw_movers()
        self.update_ui(dt)

    def update(self, dt):
        self.clock_t += dt
        target = self.day * 24 + self.hour
        if self.shown_t is None:
            self.shown_t = target
        self.shown_t += (target - self.shown_t) * min(1.0, dt * 3.0)
        if abs(target - self.shown_t) < 0.01:
            self.shown_t = target
        if self.death:
            self.update_death(dt)
        self.hit_cd = max(0.0, self.hit_cd - dt)
        self.shake = max(0.0, self.shake - dt)
        if not (self.modal or self.anim or self.over or self.act or self.show_map):
            self.tick(dt)                                       # the clock runs while you roam
        mode = "walk"
        if self.fall_t > 0:
            self.fall_t = max(0.0, self.fall_t - dt)
            if self.fall_t > FALL_T - 0.35 and not self.inside:  # knocked a little way along
                st = self.fall_kick * dt / 0.35
                nx, nz = self.walk_pos[0] + math.sin(self.fall_dir) * st, self.walk_pos[1] + math.cos(self.fall_dir) * st
                if not blocked_pt(nx, nz, 0.75, 0.35):
                    self.walk_pos = [nx, nz]
        if self.anim:                                           # a trip: walk / ride along its legs
            self.show_map = False                               # (a trip chosen on the big map: watch it, not the map)
            a = self.anim
            a["t"] += dt
            while a["i"] < len(a["legs"]) and a["t"] >= a["legs"][a["i"]]["dur"]:
                a["t"] -= a["legs"][a["i"]]["dur"]
                a["i"] += 1
            if a["i"] >= len(a["legs"]):
                cb, self.anim, self.arrive_cb = self.arrive_cb, None, None
                self.bus_vis = None
                self._arriving = True
                try:
                    cb()
                finally:
                    self._arriving = False
                if not self.inside and not self.inviter:
                    self.arrive()
                self.pl_pos = (self.walk_pos[0], self.walk_pos[1])
            else:
                leg = a["legs"][a["i"]]
                mode = leg["mode"]
                if mode == "bus":
                    self.bus_ride(leg, a["t"], dt)               # the bus, its door and the student on it
                else:
                    self.bus_vis = None
                    u = a["t"] / leg["dur"] if leg["dur"] > 0 else 1.0
                    self.pl_pos, self.pl_head = path_at(leg["pts"], leg["len"] * u)
                self.pl_phase += dt * (9 if mode == "walk" else 14)
        else:
            self.bus_vis = None
            if self.seated is None and not self.act and self.fall_t <= 0 and not self.main_menu:     # (its eye is in the air)
                self.unstick()
            self.pl_pos = (self.walk_pos[0], self.walk_pos[1])
        if self.act:
            self.update_act(dt)
        if self.arcade:
            self.arcade_tick(dt)                                # the computer game (it stops while its dialog is up)
        if self.pen and self.pen_on():                          # penalties: the aim (the walking keys), the kicks
            self.pen_keys(dt)
        self.pen_tick(dt)
        self.pen_camera()                                       # (behind you at the spot; afterwards back to your eyes)
        if self.ft and self.ft_on():                            # free throws: the aim, the shots
            self.ft_keys(dt)
        self.ft_tick(dt)
        self.ft_camera()
        if self.ground_sit and (self.anim or self.act or self.fall_t > 0 or self.biking or self.seated is not None or self.over):
            self.ground_sit = False
        if self.jump_y > 0.0 or self.jump_v > 0.0:              # Space: up and back down again
            self.jump_v -= GRAVITY * dt
            self.jump_y += self.jump_v * dt
            if self.jump_y <= 0.0:
                self.jump_y, self.jump_v = 0.0, 0.0
        c = self.cam
        if c.fp and not self.anim:
            self.pl_head = c.fyaw + math.pi
        bike_on = (bool(self.anim) and mode == "ubike") or (self.biking and not self.anim and not self.inside and not self.act)
        self.track_bike(dt, bike_on)
        k = self.me_k                                           # (a woman's eyes are lower)
        if self.bus_vis:
            base = self.bus_vis["eye"]
        elif self.anim:
            base = BIKE_EYE - SEATED_EYE * (1.0 - k) if mode == "ubike" else EYE_H * k
        elif self.fall_t > 0:
            base = 0.42
        elif self.seated is not None:                           # (on a pew or a lake bench: as big as everybody)
            base = (CHURCH_PEW_Y if isinstance(self.seated, tuple) else BENCH_SEAT_Y) + SEATED_EYE * k
        elif self.ground_sit:
            base = SIT_EYE * k
        elif self.biking:
            base = BIKE_EYE - SEATED_EYE * (1.0 - k)
        else:
            base = EYE_H * k
        if self.bus_vis:
            self.eye_h = base
        else:
            self.eye_h += (base - self.eye_h) * min(1.0, dt * (14.0 if self.fall_t > 0 else 8.0))
        if c.fp:
            walking = (self.anim and mode == "walk") or (self.moving and not self.anim and not self.biking)
            bob = math.sin(self.pl_phase) * 0.05 if walking and self.jump_y <= 0.0 else 0.0
            if bike_on:                                          # every pedal stroke jolts the head a little
                bob = math.sin(self.bike_cr * 2.0) * 0.022 * min(1.0, self.bike_v / 3.0)
            self.eye_now = self.eye_h + bob + self.jump_y
            goal = None
            if self.anim and self.clock_t - self.look_t > 1.2:   # on a trip you look where you are going
                goal = self.pl_head + math.pi
                c.fpitch += (0.04 - c.fpitch) * min(1.0, dt * 2.0)
            elif self.yaw_goal is not None:
                goal = self.yaw_goal
            if self.fall_t > 0:                                  # lying on the back, looking at the sky
                c.fpitch += ((-0.85 if self.fall_t > 0.8 else 0.04) - c.fpitch) * min(1.0, dt * 5.0)
            elif self.pitch_goal is not None:                    # e.g. looking down at a dog you are petting
                c.fpitch += (self.pitch_goal - c.fpitch) * min(1.0, dt * 4.0)
                if abs(self.pitch_goal - c.fpitch) < 0.01 and not self.petting:
                    self.pitch_goal = None
            if goal is not None:
                diff = (goal - c.fyaw + math.pi) % (2 * math.pi) - math.pi
                c.fyaw += diff * min(1.0, dt * 4.0)
                if self.yaw_goal is not None and not self.anim and abs(diff) < 0.02:
                    self.yaw_goal = None
            c.fyaw = (c.fyaw + math.pi) % (2 * math.pi) - math.pi
            c.fpitch = max(-1.25, min(1.25, c.fpitch))
        self.sync_loc()
        self.update_vehicles(dt)
        self.update_npcs(dt)
        self.fb_frame(dt)                                       # (the ball on the Sports Field)
        self.update_hits(dt)
        self.update_mirror(dt)
        self.update_dogs(dt)
        self.update_bench(dt)                                   # a lake bench calms you down a little
        if not (self.anim or self.act or self.fall_t > 0 or self.death or self.show_map):
            self.idle_events()                                  # a stress breakdown or an announcement, once things are quiet
            if not self.modal:
                self.autosave_tick()                            # (a new day: into the autosave)
        paused = bool(self.modal or self.anim or self.over or self.fall_t > 0 or self.act or self.show_map)
        self.people_now = self.friends_here()
        self.prompt = None if paused else self.find_prompt()
        if not paused and not self.inside and not self.biking and self.seated is None:
            self.invite_timer -= dt                             # now and then somebody stops you in the street
            if self.invite_timer <= 0:
                self.invite_timer = random.uniform(60.0, 120.0)
                self.maybe_invite()

    def zone_now(self):
        """The map you are on: that of the building you are in, of the bus while it drives you (it carries you from
        one map to the next), else of where you stand (also while the bus pulls in or leaves the stop)."""
        if self.inside:
            return PLACE_ZONE[self.inside]
        if self.bus_vis and self.anim and self.bus_vis["phase"] == "ride":
            return zone_of(*self.bus_vis["c"])
        return zone_of(*self.pl_pos)

    def update_mist(self):
        """The mist outside the windows while the bus crosses from one map to another (ride.bus_ride works it out)."""
        m = self.bus_vis.get("mist", 0.0) if (self.bus_vis and self.anim and not self.inside) else 0.0
        if abs(m - self._mist) > 1e-4:
            self._mist = m
            self.world_root.set_shader_input("mist", m)

    def place_camera(self, dt):
        """Your eyes (first person), the orbit camera of a scene, the mirror you look into - or the main menu's view."""
        c = self.cam
        if self.main_menu:
            return self.place_menu_camera()
        if self.mirror:
            return self.place_mirror_camera()
        if c.fp:
            x, z = self.pl_pos
            y = self.eye_now
            if self.shake > 0:                                  # knocked over: the view shakes
                x += random.uniform(-0.05, 0.05) * self.shake * 2
                y += random.uniform(-0.05, 0.05) * self.shake * 2
            camera.position = U(x, y, z)
            camera.rotation = cam_rotation(c.fyaw, c.fpitch)
            vfov = math.degrees(2.0 * math.atan(math.tan(math.radians(VFOV / 2.0)) / c.fov_k))
        else:
            c.update()                                          # (orbit: yaw / pitch / dist around the target)
            camera.position = U(c.px, c.py, c.pz)
            camera.rotation = cam_rotation(c.yaw, c.pitch)
            vfov = VFOV_ORBIT
        camera.fov = hfov(vfov, window.aspect_ratio)

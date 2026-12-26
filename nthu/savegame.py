"""Saving and loading a game: three save slots and an autosave (made every morning), as JSON files on this computer.

A save keeps the game rules' state (the STATE_KEYS of Sim and its mixins), where you are (outdoors or in which
building, which way you look, and the bench, pew or ground you sit on) and the day's stray dogs.  Everything else -
the walkers, the buses on the road, the traffic lights - starts afresh when a game is loaded.  The app tells where
the files go (self.save_dir; None = no saving, as in the offscreen tests).
"""

import json
import math
import os
import time

from .data import LOC, SHOPS
from .dogs import DOG_COATS
from .helpers import fmt, lname
from .i18n import tr
from .interiors import FLOORS, int_free, INTERIOR, ROOMS
from .social import FRIENDS
from .world import BENCHES

SAVE_VERSION = 3                        # (2: every course has its own study points and scores; 3: the 21-day semester -
#                                         a save from the 30-day one, its exams on other days, is not read)
AUTO, SLOTS = "auto", ("1", "2", "3")
STATE_KEYS = (
    # the clock, the weather, you
    "day", "hour", "loc", "weather", "typhoon", "stamina", "stress", "money", "sick_days", "biking", "late", "stam_acc",
    # quests, courses, studies, exams
    "arc_deadline", "done", "courses", "pending", "cstudy", "cattend", "scores", "curve",
    # today's counters
    "meals", "job_today", "church_today", "church_food_today", "invite_day", "bench_day", "bench_left", "sports_today",
    # Physical Education: its classes held and attended, the metres run in the one that is on
    "pe_log", "pe_run",
    # cards
    "easycard", "accard", "ac_balance", "ac_day",
    # for the end-of-game titles
    "lib_night_hours", "sleep_hours_sum", "sleep_nights", "clarity_sum", "clarity_days", "off_campus_trips", "study_total",
    "study_cram", "delta_classes", "seven_meals", "burnout_count",
    # the hospital
    "collapse_pending", "accident_pending", "in_hospital", "stress_warned", "counsel_today", "exam_hosp", "visitors",
    "notices", "stay",
    # friends, loans, clubs
    "fpts", "met", "intro", "fdaily", "debts", "popular_seen", "broke_warned", "clubs", "club_att", "club_today",
    # your records in the computer game (Blue Magpie) and at penalties
    "arcade_best", "pen_best", "ft_best",
    # the day's goals on the Sports Field (only the first ones take stress away)
    "fb_goals_today", "fb_day",
    # your clothes
    "me", "outfit", "wardrobe",
    # the log of the menu panel
    "logs",
)


def _plain(v):
    """A value as JSON can hold it (sets and tuples become lists)."""
    if isinstance(v, (set, frozenset)):
        return sorted((_plain(x) for x in v), key=str)
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    return v


def _like(default, v):
    """A loaded value, given back the type the game uses for it (a set, a tuple ...)."""
    if isinstance(default, set):
        return set(v)
    if isinstance(default, tuple):
        return tuple(v)
    return v


class SaveMixin:
    # ---------- files ----------
    def save_path(self, slot):
        return os.path.join(self.save_dir, f"save_{slot}.json") if self.save_dir else None

    def read_save(self, slot):
        """The whole save of a slot, or None (empty, unreadable, or from an unknown version)."""
        path = self.save_path(slot)
        if not path or not os.path.exists(path):
            return None
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            if d.get("version") != SAVE_VERSION or not isinstance(d.get("state"), dict):
                return None
            return d
        except (OSError, ValueError, AttributeError):
            return None

    def any_save(self):
        return any(self.read_save(s) for s in (AUTO,) + SLOTS)

    def write_save(self, slot):
        """Write the game into a slot; True when it worked.  (Written to a new file first, then swapped in: a crash
        half way never leaves a broken save.)"""
        path = self.save_path(slot)
        if not path:
            return False
        here = self.inside or self.loc
        d = dict(version=SAVE_VERSION,
                 meta=dict(day=self.day, hour=self.hour, money=self.money, place=here, saved=time.time()),
                 state={k: _plain(getattr(self, k)) for k in STATE_KEYS},
                 pos=dict(inside=self.inside, floor=self.floor, x=float(self.walk_pos[0]), z=float(self.walk_pos[1]),
                          yaw=float(self.cam.fyaw), pitch=float(self.cam.fpitch), seat=self.seat_now()),
                 dogs=[dict(x=g["x"], z=g["z"], hx=g["hx"], hz=g["hz"], head=g["head"], left=g["left"], shy=g["shy"],
                            coat=DOG_COATS.index(g["coat"]) if g["coat"] in DOG_COATS else 0) for g in self.dogs])
        try:
            os.makedirs(self.save_dir, exist_ok=True)
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False, indent=1)
            os.replace(path + ".tmp", path)
            return True
        except OSError:
            return False

    def load_save(self, slot):
        """Start afresh, then put the saved game back in place.  False when the slot cannot be read."""
        d = self.read_save(slot)
        if d is None:
            return False
        self.reset()                                        # (a clean slate: no scene, no trip, no dialog, no death)
        st = d["state"]
        for k in STATE_KEYS:
            if k not in st:                                 # (a save from before this was kept: the new game's value)
                continue
            if k == "fpts":
                self.fpts = {fid: float(st[k].get(fid, 0.0)) for fid in FRIENDS}
            else:
                setattr(self, k, _like(getattr(self, k), st[k]))
        if self.loc not in LOC:                             # (a save from a place since removed: the second dorm, Gen I)
            self.loc = "dorm"
        self.check_outfit()
        self.dogs = [dict(x=g["x"], z=g["z"], hx=g["hx"], hz=g["hz"], head=g["head"], st="idle", t=1.0, tx=g["x"], tz=g["z"],
                          ph=0.0, wag=0.0, coat=DOG_COATS[g["coat"] % len(DOG_COATS)], left=g["left"], shy=g["shy"],
                          hearts=[], heart_t=0.0) for g in d.get("dogs", [])]
        self.place_saved(d.get("pos") or {})
        self.modal = None
        self._autosave_day = self.day
        return True

    def place_saved(self, pos):
        """Put the student back where the save says: in a building (at that spot of the room) or outdoors."""
        inside = pos.get("inside")
        shop = inside if inside in SHOPS else None              # (a save from when the 7-Eleven had a building of its
        if shop:                                                #  own: you are at its counter in XCB now)
            inside = SHOPS[shop]
        if inside in INTERIOR:
            self.enter_building(inside, fade=True)
            fl = pos.get("floor", 0)
            if isinstance(fl, int) and 0 < fl < len(FLOORS.get(inside, ())):    # (upstairs in the Gymnasium)
                self.floor = fl
        else:
            self.inside, self.floor, self.fade = None, 0, 0.9
            if inside:                                          # (a building since removed - the second dorm: the x, z
                x, z = self.arrival_spot(self.loc)              #  of its room mean nothing outdoors; in front of the
                pos = dict(pos, x=x, z=z, seat=None)            #  place load_save put you at)
        self.seated, self.ground_sit = None, False
        self.walk_pos = [pos.get("x", self.walk_pos[0]), pos.get("z", self.walk_pos[1])]
        if shop:
            self.walk_pos = list(next((sp[:2] for sp in INTERIOR[inside]["spots"] if sp[5:] == (shop,)), self.walk_pos))
        elif self.inside and not int_free(self.room, self.walk_pos[0], self.walk_pos[1]):   # (a save from before the
            self.walk_pos = [0.0, ROOMS[self.room]["d"] / 2 - 1.5]                          #  room was changed: in
        self.pl_pos = (self.walk_pos[0], self.walk_pos[1])                                  #  its doorway)
        self.cam.fyaw = pos.get("yaw", self.cam.fyaw)
        self.cam.fpitch = max(-1.25, min(1.25, pos.get("pitch", 0.04)))
        self.pl_head = self.cam.fyaw + math.pi
        self.yaw_goal = self.pitch_goal = None
        self.sit_saved(pos.get("seat"), pos.get("x"), pos.get("z"))
        self.pl_pos = (self.walk_pos[0], self.walk_pos[1])
        self.shown_t = self.day * 24 + self.hour            # (the light of the saved hour at once, no long dusk)

    def seat_now(self):
        """Where you sit, for a save: ["bench", i] (a lake bench), ["pew", x, z] (in the Church), ["ground"] or None."""
        if isinstance(self.seated, int):
            return ["bench", self.seated]
        if isinstance(self.seated, tuple):
            return list(self.seated)
        return ["ground"] if self.ground_sit else None

    def sit_saved(self, seat, x, z):
        """Sit down again as the save says (you used to stand up beside the bench).  A seat that is not there any more
        - the bench moved, the pew taken - and you stand."""
        kind = seat[0] if isinstance(seat, list) and seat else None
        if kind == "bench" and not self.inside and len(seat) == 2 and isinstance(seat[1], int) and 0 <= seat[1] < len(BENCHES):
            bx, bz, by = BENCHES[seat[1]]
            if isinstance(x, (int, float)) and isinstance(z, (int, float)) and math.hypot(bx - x, bz - z) < 0.5:
                self.seated, self.walk_pos, self.pl_head = seat[1], [bx, bz], by
        elif kind == "pew" and self.inside == "church" and len(seat) == 3:
            sp = self.pew_seat_near(seat[1], seat[2], 0.3)
            if sp:
                self.sit_pew(sp[1], sp[2])
                self.yaw_goal = None                            # (the way you looked, as saved)
        elif kind == "ground" and self.free_at(*self.walk_pos):
            self.ground_sit = True

    def autosave_tick(self):
        """Called when nothing is going on: the first quiet moment of a new day goes into the autosave."""
        if self.day != getattr(self, "_autosave_day", self.day) and not self.over:
            self._autosave_day = self.day
            if self.write_save(AUTO):
                self.say(tr("sv_autosaved", d=self.day))

    # ---------- dialogs ----------
    def save_info(self, d):
        m = d["meta"]
        when = time.strftime("%d/%m %H:%M", time.localtime(m.get("saved", 0)))
        return tr("sv_info", d=m["day"], t=fmt(m["hour"]), m=f"{int(m['money']):,}", place=lname(self.saved_place(d)),
                  when=when)

    def saved_place(self, d):
        """The place a save was made in or near.  One since removed (Gen I) used to show as "?": the place that loading
        the save puts you near - the nearest door to where you stood outdoors, else your dorm."""
        place = d["meta"].get("place")
        if place in LOC:
            return place
        pos = d.get("pos") or {}
        x, z = pos.get("x"), pos.get("z")
        if not pos.get("inside") and isinstance(x, (int, float)) and isinstance(z, (int, float)):
            return self.nearest_place(x, z)[0] or "dorm"
        return "dorm"

    def slot_name(self, slot):
        return tr("sv_auto_name") if slot == AUTO else tr("sv_slot_name", n=slot)

    def open_saves(self, mode, back=None, confirm=True):
        """The slots: mode 'save' (the three slots) or 'load' (the autosave and the three slots).  back = what Back and
        Esc return to; confirm = ask before a load throws the game in progress away."""
        slots = SLOTS if mode == "save" else (AUTO,) + SLOTS
        btns = []
        for s in slots:
            d = self.read_save(s)
            label = tr("sv_row", slot=self.slot_name(s), info=self.save_info(d) if d else tr("sv_empty"))
            if mode == "save":
                fn = (lambda s=s, d=d: self.ask_overwrite(s, d, back)) if d else (lambda s=s: self.do_save(s))
                ok = bool(self.save_dir)
            else:
                fn = (lambda s=s: self.ask_load(s, back)) if confirm else (lambda s=s: self.do_load(s))
                ok = d is not None
            btns.append((label, fn, ok))
        btns.append((tr("sv_back"), back or self.close, True))
        lines = [tr("sv_l_save" if mode == "save" else "sv_l_load")]
        if not self.save_dir:
            lines.append(tr("sv_off"))
        self.modal = dict(title=tr("sv_title_" + mode), lines=lines, buttons=btns, esc=True, back=back, kind="saves")

    def ask_overwrite(self, slot, d, back):
        self.modal = dict(title=tr("sv_over_title", slot=self.slot_name(slot)), lines=[tr("sv_over_l1", info=self.save_info(d))],
                          buttons=[(tr("sv_over_yes"), lambda: self.do_save(slot), True),
                                   (tr("sv_back"), lambda: self.open_saves("save", back), True)],
                          esc=True, back=lambda: self.open_saves("save", back))

    def ask_load(self, slot, back):
        d = self.read_save(slot)
        if d is None:
            return self.open_saves("load", back)
        self.modal = dict(title=tr("sv_load_title", slot=self.slot_name(slot)),
                          lines=[self.save_info(d), tr("sv_load_l1")],
                          buttons=[(tr("sv_load_yes"), lambda: self.do_load(slot), True),
                                   (tr("sv_back"), lambda: self.open_saves("load", back), True)],
                          esc=True, back=lambda: self.open_saves("load", back))

    def do_save(self, slot):
        self.modal = None
        if self.write_save(slot):
            self.tip(tr("sv_saved", slot=self.slot_name(slot)), 3.5)
        else:
            self.tip(tr("sv_failed"), 5.0)

    def do_load(self, slot):
        if self.load_save(slot):
            self.tip(tr("sv_loaded", slot=self.slot_name(slot), d=self.day, t=fmt(self.hour)), 4.0)
        else:
            self.modal = None
            self.tip(tr("sv_bad"), 5.0)

    # ---------- where the game offers a load ----------
    def offer_load(self):
        """The intro dialog of a new game: a button to continue a saved game instead (greyed out while there is none)."""
        m = self.modal
        if m:
            m["buttons"].append((tr("btn_load_game"),
                                 lambda: self.open_saves("load", back=lambda: setattr(self, "modal", m), confirm=False),
                                 self.any_save()))

    def end_buttons(self):
        """GAME OVER, deported or the end of the semester: Play again, Load a saved game, Quit."""
        btns = list(super().end_buttons())
        if self.any_save():
            def go():
                m = self.modal
                self.open_saves("load", back=lambda: setattr(self, "modal", m), confirm=False)
            btns.insert(1, (tr("btn_load_game"), go, True))
        return btns

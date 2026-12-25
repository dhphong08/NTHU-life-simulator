"""Settings (Esc / the gear button of the menu): How to play (the guide), save / load the game, display mode, mouse
sensitivity and the key of every action.

How to play is a guide of GUIDE pages (their texts are the "gd_<page>" sentences of nthu/strings_extra.py, and they
name keys as {k_...}, so they always show the keys the player has bound): a tab per page, Previous / Next, Esc goes
back to the Settings.

Mouse sensitivity and the keys are saved in %APPDATA%/NTHU Life Simulator/settings.json - outside the game folder,
so that every player of a computer keeps their own.  Keys have Ursina's names ('w', 'space', 'up arrow', 'f5' ...);
the left and right Shift / Ctrl / Alt keys count as one key ('shift', 'control', 'alt').  Esc, the mouse buttons and
the wheel cannot be bound (Esc opens these settings, the mouse travels and zooms).
"""

import json
import os

from ursina import held_keys

from nthu.config import DEFAULT_KEYS, MOUSE_SENS, MOUSE_SENS_RANGE
from nthu.i18n import key_label, set_keys, tr

ACTIONS = list(DEFAULT_KEYS)                   # (in the order of the Controls page)
MODS = ("shift", "control", "alt")
PREFS_PATH = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "NTHU Life Simulator", "settings.json")
SAVE_DIR = os.path.join(os.path.dirname(PREFS_PATH), "saves")      # the saved games (nthu/savegame.py), next to it
GUIDE = ("basics", "controls", "places", "travel", "quests", "study", "timetable", "grades", "food", "stress", "money",
         "friends", "fun", "weather")                              # the pages of How to play, in order
GUIDE_COLS = 4                                                     # (its tabs: 4 rows of 4 at most; keep every page to
                                                                   #  18 lines or the dialog outgrows the screen)
TAB_ON = (150, 105, 25)                                            # the tab of the page you are reading


def norm_key(key):
    """Ursina key name -> binding name: 'left shift' / 'right shift' -> 'shift' (also 'left shift up' -> 'shift up')."""
    for side in ("left ", "right "):
        if key.startswith(side) and key[len(side):].split(" ")[0] in MODS:
            return key[len(side):]
    return key


def bindable(key):
    """May this key event become the key of an action?"""
    return not (key == "escape" or key.endswith(" up") or key.endswith(" hold") or "mouse" in key or "scroll" in key)


class SettingsMixin:
    def setup_settings(self):
        self.prefs_path = PREFS_PATH if self.onscreen else None     # (the offscreen tests never touch the player's files)
        self.save_dir = SAVE_DIR if self.onscreen else None
        self.binds, self.sens = dict(DEFAULT_KEYS), MOUSE_SENS
        self._mod_seen = {}
        self.load_prefs()
        self.apply_keys()

    # ---------- the file ----------
    def load_prefs(self):
        if not self.prefs_path or not os.path.exists(self.prefs_path):
            return
        try:
            with open(self.prefs_path, encoding="utf-8") as f:
                d = json.load(f)
            lo, hi = MOUSE_SENS_RANGE
            self.sens = min(hi, max(lo, round(float(d.get("mouse_sens", MOUSE_SENS)), 1)))
            b = dict(DEFAULT_KEYS)
            for a, k in (d.get("keys") or {}).items():
                if a in b and isinstance(k, str) and bindable(k):
                    b[a] = norm_key(k)
            if len(set(b.values())) == len(b):                       # (one key for two actions: keep the defaults)
                self.binds = b
        except (OSError, ValueError, TypeError, AttributeError):
            pass                                                     # (a broken file: the defaults)

    def save_prefs(self):
        if not self.prefs_path:
            return
        try:
            os.makedirs(os.path.dirname(self.prefs_path), exist_ok=True)
            with open(self.prefs_path, "w", encoding="utf-8") as f:
                json.dump({"mouse_sens": self.sens, "keys": self.binds}, f, indent=2)
        except OSError:
            pass

    # ---------- keys ----------
    def apply_keys(self):
        self.key_act = {k: a for a, k in self.binds.items()}
        set_keys(self.binds)                                         # (the {k_...} of the sentences)
        if hasattr(self, "map_hint"):                                # texts that are written only once
            self.map_hint.text = tr("map_close_hint")
        self._prompt_shown = None

    def action_of(self, key):
        """The action whose key this event is, or None.  Panda sends 'shift' AND 'left shift' for one press: the
        second one (same frame) is dropped."""
        k = norm_key(key)
        if k in MODS:
            if self._mod_seen.get(k) == self.clock_t:
                return "dup"
            self._mod_seen[k] = self.clock_t
        return self.key_act.get(k)

    def held(self, action):
        """1 while the key of `action` is held down, else 0."""
        k = self.binds[action]
        if k in MODS:
            return 1 if (held_keys[k] or held_keys["left " + k] or held_keys["right " + k]) else 0
        return 1 if held_keys[k] else 0

    # ---------- the dialogs ----------
    def open_settings(self):
        def setd(mode):
            def f():
                self.set_display_mode(mode)
                self.open_settings()
            return f
        disp = [(("[x] " if self.display_mode == mode else "[  ] ") + tr(key), setd(mode), True)
                for mode, key in (("window", "set_display_window"), ("fullscreen", "set_display_fullscreen"))]
        lo, hi = MOUSE_SENS_RANGE
        v = f"{self.sens:.1f}"
        mouse_ = [(tr("set_slower"), lambda: self.set_sens(self.sens - 0.1), self.sens > lo + 1e-6),
                  (tr("set_sens_def" if abs(self.sens - MOUSE_SENS) < 1e-6 else "set_sens", v=v),
                   lambda: self.set_sens(MOUSE_SENS), True),
                  (tr("set_faster"), lambda: self.set_sens(self.sens + 0.1), self.sens < hi - 1e-6)]
        keys = [(tr("set_keys_btn"), self.open_controls, True)]
        admin = [(tr("set_admin_btn"), self.open_admin, True)]
        help_ = [(tr("set_guide_btn"), self.open_guide, True)]
        busy = bool(self.anim or self.act or self.over or self.death or self.fall_t > 0)
        game = [(tr("set_save"), lambda: self.open_saves("save", back=self.open_settings), not busy),
                (tr("set_load"), lambda: self.open_saves("load", back=self.open_settings), True)]
        end = [(tr("set_resume"), self.close, True), (tr("set_quit"), self.confirm_quit, True)]
        secs = [(tr("set_help"), help_, 1), (tr("set_game"), game, 2), (tr("set_display"), disp, 2),
                (tr("set_mouse"), mouse_, 3), (tr("set_controls"), keys, 1), (tr("set_admin"), admin, 1), (None, end, 2)]
        lines = [tr("set_saved")] + ([tr("sv_busy")] if busy else [])
        self.modal = dict(title=tr("set_title"), lines=lines, sections=secs,
                          buttons=help_ + game + disp + mouse_ + keys + admin + end, esc=True, kind="settings")

    def open_guide(self, page=0, back=None):
        """How to play: one page of the guide, the tabs of all of them, Previous / Next / Back.  Back (and Esc) go to
        the Settings - or to `back`: the intro dialog of a new game opens the guide too (offer_guide)."""
        n = len(GUIDE)
        tabs = [(tr("gd_tab_" + g), self._guide_fn(i, back), i != page) for i, g in enumerate(GUIDE)]
        foot = [(tr("gd_prev"), self._guide_fn(page - 1, back), page > 0),
                (tr("gd_next"), self._guide_fn(page + 1, back), page < n - 1),
                (tr("gd_back_start" if back else "gd_back"), back or self.open_settings, True)]
        most = max(len(self.dialog_lines([tr("gd_" + g)])) for g in GUIDE)     # (every page as tall as the longest)
        self.modal = dict(title=tr("gd_title", i=page + 1, n=n, name=tr("gd_tab_" + GUIDE[page])),
                          lines=[tr("gd_" + GUIDE[page])], sections=[(None, tabs, GUIDE_COLS), (None, foot, 3)],
                          buttons=tabs + foot, btn_colors={page: TAB_ON}, min_lines=most, esc=True,
                          back=back or self.open_settings, kind="guide")

    def _guide_fn(self, i, back=None):
        return lambda: self.open_guide(i, back)

    def offer_guide(self):
        """The intro dialog of a new game: a How to play button right under Start; its Back returns to the intro."""
        m = self.modal
        if m:
            m["buttons"].append((tr("btn_guide"), lambda: self.open_guide(back=lambda: setattr(self, "modal", m)), True))

    def set_sens(self, v):
        lo, hi = MOUSE_SENS_RANGE
        self.sens = round(min(hi, max(lo, v)), 1)
        self.save_prefs()
        self.open_settings()

    def open_controls(self, note=None):
        rows = [(tr("keys_row", a=tr("act_" + a), k=key_label(self.binds[a])), self._capture_fn(a), True) for a in ACTIONS]
        foot = [(tr("keys_reset"), self.reset_keys, self.binds != DEFAULT_KEYS), (tr("keys_back"), self.open_settings, True)]
        lines = [tr("keys_l1"), tr("keys_l2")] + ([note] if note else [])
        self.modal = dict(title=tr("keys_title"), lines=lines, sections=[(None, rows, 2), (None, foot, 2)],
                          buttons=rows + foot, esc=True, back=self.open_settings, kind="controls")

    def _capture_fn(self, a):
        return lambda: self.start_capture(a)

    def start_capture(self, a):
        self.modal = dict(title=tr("cap_title"), lines=[tr("cap_l1", a=tr("act_" + a)), tr("cap_l2", k=key_label(self.binds[a]))],
                          buttons=[(tr("cap_cancel"), self.open_controls, True)], kind="keycap", action=a)

    def capture_key(self, key):
        """Every key event while 'Change key' waits comes here: Esc cancels, the first bindable key is taken."""
        if key == "escape":
            return self.open_controls()
        if not bindable(key):
            return
        k = norm_key(key)
        a = self.modal["action"]
        old, other = self.binds[a], self.key_act.get(k)
        if other == a:
            return self.open_controls()
        self.binds[a] = k
        if other:                                                    # that key was in use: the two actions swap
            self.binds[other] = old
        self.apply_keys()
        self.save_prefs()
        if other:
            note = tr("cap_swap", a=tr("act_" + a), k=key_label(k), b=tr("act_" + other), o=key_label(old))
        else:
            note = tr("cap_set", a=tr("act_" + a), k=key_label(k))
        self.open_controls(note)

    def reset_keys(self):
        self.binds = dict(DEFAULT_KEYS)
        self.apply_keys()
        self.save_prefs()
        self.open_controls(tr("keys_reset_done"))

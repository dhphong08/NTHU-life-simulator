"""Admin powers (the "admin" branch only - not in the game on main): a dialog (the admin key, F1 at first, or Settings
-> Admin) that sets the weather (sunny ... a typhoon), makes you sick or well, and shows where the friends you have met
are - on both maps (their dots, as with a Taiwanese phone number, and on the big map their names) and in the friends
list (where they are, a way there), with or without the phone."""

from nthu.data import WEATHER
from nthu.helpers import lname
from nthu.i18n import tr
from nthu.social import FRIEND_ORDER, FRIENDS, friend_loc
from nthu.world import POS

from .ui import PX, ShadowText
from .util import hexrgb

WEATHER_ORDER = ("sunny", "cloudy", "lrain", "hrain", "wind", "typhoon")
SICK_DAYS = 2                                  # how long the admin makes you sick (as Sim.get_sick)
NAME_S, NAME_COL = 0.7, (255, 170, 214)        # the friends' names on the big map (as big as the places')


class AdminMixin:
    admin_friends = True                       # friends on the maps and in the list, phone or not

    # ---------- the dialog ----------
    def toggle_admin(self):
        if self.modal and self.modal.get("kind") == "admin":
            self.modal = None
        elif self.modal is None and not (self.over or self.anim or self.act):
            self.open_admin()

    def friend_places(self):
        """[(friend key, where they are now - a building key - or None)] of the friends you have met."""
        return [(fid, friend_loc(fid, self.day, self.hour, self.typhoon)) for fid in FRIEND_ORDER if fid in self.met]

    def open_admin(self):
        lines = [tr("adm_intro"), tr("adm_weather_now", w=WEATHER[self.weather][0]),
                 tr("adm_health_sick", d=self.sick_days) if self.sick else tr("adm_health_ok")]
        weather = [(WEATHER[w][0], (lambda w=w: self.admin_weather(w)), True) for w in WEATHER_ORDER]
        health = [(tr("adm_sick", d=SICK_DAYS), lambda: self.admin_sick(True), True),
                  (tr("adm_well"), lambda: self.admin_sick(False), self.sick)]
        friends = [(tr("adm_friends_on" if self.admin_friends else "adm_friends_off"), self.admin_toggle_friends, True)]
        places = self.friend_places()
        away = [FRIENDS[fid]["name"] for fid, loc in places if not loc]
        for fid, loc in places:
            if loc == self.loc:
                lines.append(tr("adm_friend_here", name=FRIENDS[fid]["name"], place=lname(loc)))
            elif loc:
                friends.append((tr("adm_find", name=FRIENDS[fid]["name"], place=lname(loc)),
                                (lambda p=loc: (self.close(), self.show_way(p))), True))
        if away:
            lines.append(tr("adm_away", names=", ".join(away)))
        if not places:
            lines.append(tr("adm_no_friends"))
        end = [(tr("adm_close"), self.close, True)]
        secs = [(tr("adm_sec_weather"), weather, 3), (tr("adm_sec_health"), health, 2), (tr("adm_sec_friends"), friends, 2),
                (None, end, 1)]
        now = WEATHER_ORDER.index(self.weather)
        self.modal = dict(title=tr("adm_title"), lines=lines, sections=secs, buttons=weather + health + friends + end,
                          btn_colors={now: hexrgb(WEATHER[self.weather][1])}, esc=True, kind="admin")

    def admin_weather(self, w):
        """The weather of the rest of the day (the next day rolls its own): a typhoon is a typhoon day - no classes,
        buses or Ubikes, the places of TYPHOON_SHUT closed - from now on."""
        self.weather, self.typhoon = w, w == "typhoon"
        self.say(tr("adm_set_weather", w=WEATHER[w][0]))
        if self.typhoon:
            self.say(tr("typhoon_say"))
        self.open_admin()

    def admin_sick(self, on):
        self.sick_days = max(self.sick_days, SICK_DAYS) if on else 0
        self.say(tr("adm_set_sick", d=self.sick_days) if on else tr("adm_set_well"))
        self.open_admin()

    def admin_toggle_friends(self):
        self.admin_friends = not self.admin_friends
        self.open_admin()

    # ---------- the friends' names on the big map (their dots: MapMixin.update_map) ----------
    def draw_admin_names(self):
        labs = self.__dict__.setdefault("_adm_labs", [])
        want = []
        if self.admin_friends and self.show_map:
            n_at = {}
            for fid, loc in self.friend_places():
                if loc in self._map_sz:                      # (a place of this map)
                    k = n_at[loc] = n_at.get(loc, 0) + 1
                    cx, cy = self.map_pt(*POS[loc])
                    mw, mh = self._map_sz[loc]
                    want.append((FRIENDS[fid]["name"], cx + mw / 2 + 3 * PX, cy + mh / 2 + 5 * PX + (k - 1) * 14 * PX))
        while len(labs) < len(want):
            labs.append(ShadowText(self.map_root, NAME_S, origin=(-0.5, 0), col=NAME_COL, z=-0.0139))
        for i, lab in enumerate(labs):
            if i < len(want):
                lab.set(*want[i])
            lab.show(i < len(want))

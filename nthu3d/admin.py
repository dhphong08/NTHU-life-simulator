"""Admin powers (the "admin" branch only - not in the game on main): a dialog (the admin key, F1 at first, or Settings
-> Admin) that sets the weather (sunny ... a typhoon), makes you sick or well, and shows where everybody you can
befriend is - from the start of the game, met or not - on both maps (their dots, as with a Taiwanese phone number, and
on the big map their names) and in the friends list (where they are, a way there), with or without the phone.  The big
map also lists them all in its corner: the building or place each one is in now, or - nobody is about at night or in a
typhoon, and everybody has hours off - when they are back."""

import math

from nthu.data import WEATHER
from nthu.helpers import lname
from nthu.i18n import tr
from nthu.social import FRIEND_ORDER, FRIENDS, friend_loc
from nthu.world import PLACE_ZONE, POS

from .ui import Box, FS, PX, ShadowText
from .util import hexrgb

WEATHER_ORDER = ("sunny", "cloudy", "lrain", "hrain", "wind", "typhoon")
SICK_DAYS = 2                                  # how long the admin makes you sick (as Sim.get_sick)
NAME_S, NAME_COL = 0.7, (255, 170, 214)        # the friends' names on the big map (as big as the places')
AWAY_COL, LIST_PAD, LIST_LINE = (176, 182, 198), 8, 17   # the list in the big map's corner: not around; its margins, lines (px)
HERE_COL, UNMET_COL = (240, 242, 250), (250, 226, 150)   # ... somebody you have met / not met yet, who is about


class AdminMixin:
    admin_friends = True                       # friends on the maps and in the list, phone or not

    # ---------- the dialog ----------
    def toggle_admin(self):
        if self.modal and self.modal.get("kind") == "admin":
            self.modal = None
        elif self.modal is None and not (self.over or self.anim or self.act):
            self.open_admin()

    def friend_places(self):
        """[(friend key, where they are now - a building key - or None)] of everybody you can befriend, met or not."""
        return [(fid, friend_loc(fid, self.day, self.hour, self.typhoon)) for fid in FRIEND_ORDER]

    def open_admin(self):
        lines = [tr("adm_intro"), tr("adm_weather_now", w=WEATHER[self.weather][0]),
                 tr("adm_health_sick", d=self.sick_days) if self.sick else tr("adm_health_ok")]
        weather = [(WEATHER[w][0], (lambda w=w: self.admin_weather(w)), True) for w in WEATHER_ORDER]
        health = [(tr("adm_sick", d=SICK_DAYS), lambda: self.admin_sick(True), True),
                  (tr("adm_well"), lambda: self.admin_sick(False), self.sick)]
        friends = [(tr("adm_friends_on" if self.admin_friends else "adm_friends_off"), self.admin_toggle_friends, True)]
        places = self.friend_places()
        away = ["%s (%s)" % (FRIENDS[fid]["name"], self.friend_status(fid)[1]) for fid, loc in places if not loc]
        for fid, loc in places:
            if loc == self.loc:
                lines.append(tr("adm_friend_here", name=FRIENDS[fid]["name"], place=lname(loc)))
            elif loc:
                friends.append((tr("adm_find", name=FRIENDS[fid]["name"], place=lname(loc)),
                                (lambda p=loc: (self.close(), self.show_way(p))), True))
        if away:
            lines.append(tr("adm_away", names=", ".join(away)))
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

    def open_friends(self):
        """The friends list (SocialMixin) - with the admin powers also who you have not met yet: where they are, a way
        there (in place of the "??? - n more people" line)."""
        super().open_friends()
        m = self.modal
        unmet = [fid for fid in FRIEND_ORDER if fid not in self.met]
        if not (self.admin_friends and unmet and m and m.get("kind") == "friends"):
            return
        rows, finds = [], []
        for fid in unmet:
            f = FRIENDS[fid]
            loc, txt = self.friend_status(fid)
            rows.append(tr("adm_unmet_row", name=f["name"], role=tr("fr_role_" + f["role"]), where=txt))
            if loc and loc != self.loc:
                finds.append((tr("fr_find", name=f["name"], place=lname(loc)), (lambda p=loc: (self.close(), self.show_way(p))), True))
        head = tr("fr_unmet", n=len(unmet))
        i = m["lines"].index(head) if head in m["lines"] else len(m["lines"])
        m["lines"][i:i + 1] = rows
        m["buttons"] = m["buttons"][:-1] + finds + m["buttons"][-1:]      # (Close stays last)

    def friend_status(self, fid):
        """(where somebody is now - a building key - or None, and what to say about it: the place, or when they are
        back - friend_loc is the same dice all day long, so the hours ahead can be asked)."""
        loc = friend_loc(fid, self.day, self.hour, self.typhoon)
        if loc:
            return loc, lname(loc)
        if self.typhoon:
            return None, tr("adm_st_typhoon")
        h = math.floor(self.hour * 2.0 + 1.0) / 2.0
        while h < 24.0:
            if friend_loc(fid, self.day, h, False):
                return None, tr("adm_st_back", t="%02d:%02d" % (int(h), int(round(h % 1.0 * 60))))
            h += 0.5
        return None, tr("adm_st_tomorrow")

    def draw_admin_list(self):
        """Everybody you can befriend, in the top left corner of the big map: the building or place they are in now /
        when they are back; who you have not met yet in yellow."""
        rows = []
        if self.admin_friends and self.show_map:
            rows.append((tr("adm_list_head"), NAME_COL))
            for fid in FRIEND_ORDER:
                loc, txt = self.friend_status(fid)
                met = fid in self.met
                rows.append((tr("adm_list_row", name=FRIENDS[fid]["name"], where=txt if met else tr("adm_st_unmet", where=txt)),
                             (HERE_COL if met else UNMET_COL) if loc else AWAY_COL))
        d = self.__dict__
        if "_adm_box" not in d:
            d["_adm_box"] = Box(self.map_root, edge=True, z=-0.021, radius=6)
            d["_adm_rows"] = []
        box, labs = d["_adm_box"], d["_adm_rows"]
        while len(labs) < len(rows):
            labs.append(ShadowText(self.map_root, FS, origin=(-0.5, 0), z=-0.023))
        if rows:
            x0, y0, _w, _h = self.map_rect()
            w = max(self.text_w(t, FS) for t, _c in rows) + 2 * LIST_PAD * PX
            h = (len(rows) * LIST_LINE + 2 * LIST_PAD - 4) * PX
            left, top = x0 + 10 * PX, y0 - 34 * PX
            box.set(left + w / 2, top - h / 2, w, h, (14, 18, 26, 225), (150, 96, 130))
            for i, (t, col) in enumerate(rows):
                labs[i].set(t, left + LIST_PAD * PX, top - (LIST_PAD + 6 + i * LIST_LINE) * PX, col)
        box.show(bool(rows))
        for i, lab in enumerate(labs):
            lab.show(i < len(rows))

    # ---------- the friends' names on the big map (their dots: MapMixin.update_map) ----------
    def draw_admin_names(self):
        self.draw_admin_list()
        labs = self.__dict__.setdefault("_adm_labs", [])
        want = []
        if self.admin_friends and self.show_map:
            n_at = {}
            for fid, loc in self.friend_places():
                if loc and PLACE_ZONE.get(loc) == self.map_zone:   # (a place of this map - a building, or a lake: no box)
                    k = n_at[loc] = n_at.get(loc, 0) + 1
                    cx, cy = self.map_pt(*POS[loc])
                    mw, mh = self._map_sz.get(loc, (8 * PX, 14 * PX))   # (no box: by the dot, 7 px above the middle)
                    want.append((FRIENDS[fid]["name"], cx + mw / 2 + 3 * PX, cy + mh / 2 + 5 * PX + (k - 1) * 14 * PX))
        while len(labs) < len(want):
            labs.append(ShadowText(self.map_root, NAME_S, origin=(-0.5, 0), col=NAME_COL, z=-0.0139))
        for i, lab in enumerate(labs):
            if i < len(want):
                lab.set(*want[i])
            lab.show(i < len(want))

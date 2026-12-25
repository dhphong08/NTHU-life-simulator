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
from .uimap import _overlap, QUEST_S
from .util import hexrgb

WEATHER_ORDER = ("sunny", "cloudy", "lrain", "hrain", "wind", "typhoon")
SICK_DAYS = 2                                  # how long the admin makes you sick (as Sim.get_sick)
NAME_S, NAME_COL = 0.7, (255, 170, 214)        # the friends' names on the big map (as big as the places')
AWAY_COL, LIST_PAD, LIST_LINE = (176, 182, 198), 8, 17   # the list in the big map's corner: not around; its margins, lines (px)
HERE_COL, UNMET_COL = (240, 242, 250), (250, 226, 150)   # ... somebody you have met / not met yet, who is about
NAME_LINE, NAME_GAP = 14, 3                    # the names on the big map: their lines (px), from the square of their place
TEXT_SPACE = (7, 1)                            # ... and from any other words there (px: before and after, above and below)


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
        d["_adm_list_rect"] = (left, top - h, left + w, top) if rows else None      # (the names on the map keep out of it)
        box.show(bool(rows))
        for i, lab in enumerate(labs):
            lab.show(i < len(rows))

    # ---------- the friends' names on the big map (their dots: MapMixin.update_map) ----------
    def draw_admin_names(self):
        """Their names beside the place each one is in - a few at one place one under another - placed again only
        when somebody moves or the map changes (place_admin_names)."""
        self.draw_admin_list()
        d = self.__dict__
        labs = d.setdefault("_adm_labs", [])
        want = []
        if self.admin_friends and self.show_map:
            groups = {}
            for fid, loc in self.friend_places():
                if loc and PLACE_ZONE.get(loc) == self.map_zone:   # (a place of this map - a building, or a lake)
                    groups.setdefault(loc, []).append(FRIENDS[fid]["name"])
            quests = tuple(sorted(k for k, m in self.map_quests.items() if m.enabled))
            key = (tuple((loc, tuple(n)) for loc, n in groups.items()), self._map_layout, quests, d.get("_adm_list_rect"))
            if d.get("_adm_names_key") != key:
                d["_adm_names_key"], d["_adm_names"] = key, self.place_admin_names(groups)
            want = d["_adm_names"]
        while len(labs) < len(want):
            labs.append(ShadowText(self.map_root, NAME_S, origin=(-0.5, 0), col=NAME_COL, z=-0.0139))
        for i, lab in enumerate(labs):
            if i < len(want):
                lab.set(*want[i])
            lab.show(i < len(want))

    def place_admin_names(self, groups):
        """[(name, left x, middle y)] of the names of groups (place -> the names of who is there): beside the square of
        their place - right, left, under or above it, slid along its edge or a little farther out - where they cover no
        square (nor the dots on its top edge), place name, "Ubike", Ubike lot, bus stop, quest mark, the map's title or
        the list in its corner, nor each other (as MapMixin.place_map_labels): the nearest such spot, as one under
        another or in one line "A, B"; when nothing is free, where they cover the least.  At a lake: beside its name, on
        the water."""
        x0, y0, w, h = self.map_rect()
        frame = (x0 + 4 * PX, y0 - h + 4 * PX, x0 + w - 4 * PX, y0 - 4 * PX)
        obst = []
        for key, (mw, mh) in self._map_sz.items():
            cx, cy = self.map_pt(*POS[key])
            obst.append((cx - mw / 2 - PX, cy - mh / 2 - PX, cx + mw / 2 + PX, cy + mh / 2 + 6 * PX))
        sx, sy = TEXT_SPACE[0] * PX, TEXT_SPACE[1] * PX                         # (words: a space before and after)
        obst += [(r[0] - sx, r[1] - sy, r[2] + sx, r[3] + sy) for r in self._map_lab.values()]
        for lab in self.map_rack_labels:
            if lab.tx.enabled:
                tw, th = lab.tx.width * lab.tx.scale_x, lab.tx.size * lab.tx.scale_y
                obst.append((lab.tx.x - tw / 2 - sx, lab.tx.y - th / 2 - sy, lab.tx.x + tw / 2 + sx, lab.tx.y + th / 2 + sy))
        for e in [a for a, _b in self.map_racks] + self.map_stops:
            if e.enabled:
                obst.append((e.x - e.scale_x / 2, e.y - e.scale_y / 2, e.x + e.scale_x / 2, e.y + e.scale_y / 2))
        q = (QUEST_S / 2 + 2) * PX
        obst += [(m.x - q, m.y - q, m.x + q, m.y + q) for m in self.map_quests.values() if m.enabled]
        for t, ox in ((self.map_title, 0.0), (self.map_hint, -1.0)):
            tw = t.width * t.scale_x
            obst.append((t.x + ox * tw, t.y - t.size * t.scale_y * 1.4, t.x + (ox + 1.0) * tw, t.y))
        if self.__dict__.get("_adm_list_rect"):
            obst.append(self.__dict__["_adm_list_rect"])
        line, g, st = NAME_LINE * PX, NAME_GAP * PX, 4 * PX
        out = []
        for loc, names in sorted(groups.items(), key=lambda it: -len(it[1])):       # (the biggest groups first)
            cx, cy = self.map_pt(*POS[loc])
            up = 6 * PX                                                             # (the dots on the top edge)
            if loc in self._map_sz:
                mw, mh = self._map_sz[loc]
            elif loc in self._map_lab:
                r = self._map_lab[loc]
                cx, cy, mw, mh, up = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2, r[2] - r[0], r[3] - r[1], 0.0
            else:
                mw, mh = 8 * PX, 14 * PX
            sq = (cx - mw / 2, cy - mh / 2, cx + mw / 2, cy + mh / 2 + up)
            cands = []                                                              # (how far, which way, rectangle, lines)
            forms = [(lines, max(self.text_w(n, NAME_S) for n in lines), len(lines) * line)
                     for lines in ((names, [", ".join(names)]) if len(names) > 1 else (names,))]
            mx = max(tw for _l, tw, _h in forms) + 16 * PX + g                     # (how far from the square they may reach)
            my = max(th for _l, _w, th in forms) + 2 * line + 16 * PX + g
            near = [o for o in obst if o[0] < sq[2] + mx and o[2] > sq[0] - mx and o[1] < sq[3] + my and o[3] > sq[1] - my]
            for form, (lines, tw, th) in enumerate(forms):
                for far in range(3):                                                # (a little farther out each time)
                    o = g + far * 4 * PX
                    ys = [sq[1] - th / 2 - 2 * line + k * st for k in range(int((sq[3] - sq[1] + th + 4 * line) / st) + 1)]
                    xs = [sq[0] - tw / 2 + k * st for k in range(int((sq[2] - sq[0] + tw) / st) + 1)]
                    pts = [(sq[2] + o + tw / 2, y) for y in ys] + [(sq[0] - o - tw / 2, y) for y in ys]
                    pts += [(x, sq[1] - o - th / 2) for x in xs] + [(x, sq[3] + o + th / 2) for x in xs]
                    for px, py in pts:
                        r = (px - tw / 2, py - th / 2, px + tw / 2, py + th / 2)
                        dx, dy = max(sq[0] - r[2], r[0] - sq[2], 0.0), max(sq[1] - r[3], r[1] - sq[3], 0.0)
                        cands.append((round((dx * dx + dy * dy) ** 0.5 / st), form, abs(px - cx) + abs(py - cy), r, lines))
            best = None
            for _d, _f, _c, r, lines in sorted(cands, key=lambda c: c[:3]):         # (the nearest first)
                r0, r1, r2, r3 = r
                if frame[0] <= r0 and r2 <= frame[2] and frame[1] <= r1 and r3 <= frame[3]:
                    cost = 0.0
                else:                                                               # (out of the frame: worst)
                    cost = 1.0 - _overlap(r, frame) / max((r2 - r0) * (r3 - r1), 1e-9)
                for o in near:
                    if o[0] < r2 and o[2] > r0 and o[1] < r3 and o[3] > r1:
                        cost += (min(r2, o[2]) - max(r0, o[0])) * (min(r3, o[3]) - max(r1, o[1]))
                        if best is not None and cost >= best[0]:
                            break
                if best is None or cost < best[0]:
                    best = (cost, r, lines)
                if cost <= 0.0:
                    break
            _cost, r, lines = best
            obst.append((r[0] - sx, r[1] - sy, r[2] + sx, r[3] + sy))                # (a little space between names)
            out += [(n, r[0], r[3] - line / 2 - i * line) for i, n in enumerate(lines)]
        return out

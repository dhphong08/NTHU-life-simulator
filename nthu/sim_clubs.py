"""Game rules for the student clubs (joined at the club desk in the Student Union)."""

from .config import CLUB_MAX
from .i18n import tr
from .social import club_day, CLUBS, next_club_day


class ClubMixin:
    def club_ready(self, ck):
        """(can you attend this club's meeting now, why not)"""
        c = CLUBS[ck]
        hh = self.hour % 24
        name = c["name"]
        if self.sick:
            return False, tr("w_class_sick")
        if not club_day(ck, self.day):
            return False, tr("w_club_day", name=name, n=next_club_day(ck, self.day), p=c["period"])
        if not c["window"][0] <= hh < c["window"][1]:
            return False, tr("w_club_time", name=name, a=c["window"][0], b=c["window"][1])
        if ck in self.club_today:
            return False, tr("w_club_done")
        return True, ""

    def open_clubs(self):
        lines = [tr("club_pick", m=CLUB_MAX, fee=min(c["fee"] for c in CLUBS.values()))]
        btns = []
        for ck, c in CLUBS.items():
            lines.append(f"{c['name']}: {c['desc']}")
            joined = ck in self.clubs
            ok = not joined and len(self.clubs) < CLUB_MAX and self.money >= c["fee"]
            label = tr("club_btn_in", name=c["name"]) if joined else tr("club_btn", name=c["name"], fee=c["fee"])
            btns.append((label, (lambda k=ck: self.join_club(k)), ok))
        btns.append((tr("btn_cancel"), self.close, True))
        self.modal = dict(title=tr("club_title"), lines=lines, buttons=btns, cols=2, esc=True)

    def join_club(self, ck):
        c = CLUBS[ck]
        self.modal = None
        self.clubs.append(ck)
        self.club_att[ck] = 0
        for m in c["members"]:                       # the members introduce themselves
            if m not in self.met:
                self.met.add(m)
                self.intro.add(m)
        self.say(tr("club_joined", name=c["name"], p=c["period"], n=next_club_day(ck, self.day)))
        self.do(0.5, -1, 0, -c["fee"])
        if not self.modal:
            self.info(c["name"], [tr("club_joined", name=c["name"], p=c["period"], n=next_club_day(ck, self.day))],
                      tr("btn_continue"))

    def act_club(self, ck):
        c = CLUBS[ck]
        gain = c["study"] * self.eff()
        if not self.add_study(gain, c.get("courses", ())):     # (study points only for the courses it is about)
            gain = 0.0
        self.club_today.add(ck)
        self.club_att[ck] = self.club_att.get(ck, 0) + 1
        self.say(tr("club_say_" + ck, g=f"{gain:.1f}"))
        for m in c["members"]:                       # a meeting is the quickest way to get close to its members
            self.met.add(m)
            self.intro.discard(m)
            self.add_friend_pts(m, c["pts"])
        self.do(c["hours"], c["stam"], c["stress"])

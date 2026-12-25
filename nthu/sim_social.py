"""Game rules for friends and teachers: friend levels, chatting, group study, loans and the "Popular One" play style."""

import random

from .config import (
    BROKE_LIMIT, CHAT_RELIEF, FRIEND_MAX, FRIEND_PTS, GIFT_COST, GROUP_CAP,
    LOAN_BY_LEVEL, LOAN_DUE_DAYS, LOAN_LATE_PENALTY, POPULAR_COUNT, POPULAR_DUE, POPULAR_LEVEL,
    POPULAR_LOAN, POPULAR_STUDY, PTS_CHAT, PTS_GIFT, PTS_INTRO, PTS_REPAY,
    PTS_STUDY, STAM_COST, STUDY_PER_HOUR,
)
from .data import COURSES
from .helpers import lname
from .i18n import tr
from .social import club_day, CLUBS, friend_loc, FRIEND_ORDER, FRIENDS, group_bonus, level_of
from .strings_extra import TALK


STUDY_PLACES = {"library", "delta", "general", "cs", "xcb", "shuimu", "fengyun", "club"}   # where studying together makes sense


class SocialMixin:
    # ---------- state ----------
    def social_reset(self):
        self.fpts = {fid: 0.0 for fid in FRIENDS}      # friendship points per person
        self.met = set()                               # people you have talked to (the others are "???" in the list)
        self.intro = set()                             # met, but not yet introduced by a first chat
        self.fdaily = {}                               # per person and day: how often you chatted / studied / treated them
        self.debts = {}                                # person -> dict(amount, day, late): money you still owe
        self.popular_seen = False
        self.broke_warned = False
        self.clubs, self.club_att, self.club_today = [], {}, set()

    def social_new_day(self):
        self.fdaily = {}
        self.club_today = set()
        due = self.loan_due()
        for fid, debt in list(self.debts.items()):
            if self.day - debt["day"] > due and not debt["late"]:
                debt["late"] = True
                self.say(tr("loan_late", name=FRIENDS[fid]["name"], g=LOAN_LATE_PENALTY))
                self.add_friend_pts(fid, -LOAN_LATE_PENALTY)
        for ck in self.clubs:
            c = CLUBS[ck]
            if club_day(ck, self.day):
                self.say(tr("club_today", name=c["name"], a=c["window"][0], b=c["window"][1]))

    def _fday(self, fid):
        return self.fdaily.setdefault(fid, {"chat": 0, "study": 0, "gift": 0, "office": 0})

    # ---------- levels ----------
    def friend_level(self, fid):
        return level_of(self.fpts[fid])

    def popular_count(self):
        return sum(1 for fid in FRIENDS if self.friend_level(fid) >= POPULAR_LEVEL)

    @property
    def popular(self):
        return self.popular_count() >= POPULAR_COUNT

    @property
    def style(self):
        """The play style your social life has shaped (None until you have one)."""
        return "popular" if self.popular else None

    def style_name(self):
        return tr("style_pop") if self.popular else tr("fr_style_none")

    def add_friend_pts(self, fid, v):
        old = self.friend_level(fid)
        self.fpts[fid] = max(0.0, min(float(FRIEND_MAX), self.fpts[fid] + v))
        new = self.friend_level(fid)
        if new > old:
            msg = tr("lvl_up", name=FRIENDS[fid]["name"], lname=tr("fr_lvl_%d" % new), lv=new)
            self.tip(msg, 4.0)                                 # (tip() also writes the log)
        if self.popular and not self.popular_seen:
            self.popular_seen = True
            self.queue_notice(tr("pop_title"), [
                tr("pop_l1", n=self.popular_count(), l=POPULAR_LEVEL),
                tr("pop_l2", s=int(round((POPULAR_STUDY - 1) * 100)), m=POPULAR_LOAN, d=POPULAR_DUE),
                tr("pop_l3")])

    # ---------- who is where ----------
    def friends_at(self, loc):
        return [fid for fid in FRIEND_ORDER if friend_loc(fid, self.day, self.hour, self.typhoon) == loc]

    def talk_line(self, fid):
        f = FRIENDS[fid]
        lv = self.friend_level(fid)
        tier = 0 if lv <= 1 else (1 if lv <= 3 else 2)
        return random.choice(TALK[(f["role"], tier)])

    # ---------- group study ----------
    def study_ok(self, place):
        if place not in STUDY_PLACES:
            return False, tr("fm_no_study")
        if self.sick or self.typhoon:
            return False, tr("fm_no_study_state")
        if not self.desk_courses():
            return False, tr("w_no_courses")
        return True, ""

    def teacher_courses(self, fid):
        """Your courses that this teacher teaches (what office hours count for)."""
        return [c for c in FRIENDS[fid].get("courses", ()) if c in self.courses]

    def group_mult(self, group):
        """How much more (or less) efficient studying with these people is than studying alone."""
        m = min(GROUP_CAP, 1.0 + sum(group_bonus(x, self.friend_level(x)) for x in group))
        return max(0.5, m * (POPULAR_STUDY if self.popular else 1.0))

    def scene_group(self, group):
        self.scene("group", lambda: self.act_group_study(group))

    def act_group_study(self, group):
        h = 2
        m = self.group_mult(group)
        gain = h * m * STUDY_PER_HOUR * self.eff()
        self.add_study(gain, self.desk_courses())     # (together you go over all your courses: shared out evenly)
        avg = sum(self.friend_level(x) for x in group) / len(group)
        names = ", ".join(FRIENDS[x]["name"] for x in group)
        self.say(tr("study_group_say", names=names, g=f"{gain:.1f}", m=f"{m:.2f}"))
        for x in group:
            d = self._fday(x)
            self.met.add(x)
            if d["study"] < 2:
                self.add_friend_pts(x, PTS_STUDY)
            d["study"] += 1
        self.do(h, -STAM_COST["group"] / 2 * h, max(0.5, 3.0 - 0.5 * avg) * h)

    def act_office(self, fid):
        """A teacher's office hours: a short, very efficient lesson."""
        lv = self.friend_level(fid)
        gain = 1.5 * STUDY_PER_HOUR * (1 + 0.25 * lv) * self.eff()
        got = self.add_study(gain, self.teacher_courses(fid))
        self.say(tr("office_say", name=FRIENDS[fid]["name"], g=f"{gain:.1f}",
                    c=", ".join(COURSES[c][1] for c in got)))
        d = self._fday(fid)
        if d["office"] == 0:
            self.add_friend_pts(fid, 3)
        d["office"] += 1
        self.do(1, -STAM_COST["office"], 1)

    # ---------- chatting and presents ----------
    def act_chat(self, fid):
        d = self._fday(fid)
        name = FRIENDS[fid]["name"]
        g = PTS_CHAT if d["chat"] == 0 else (1 if d["chat"] == 1 else 0)
        if g and self.popular:
            g += 1
        if fid in self.intro:
            self.intro.discard(fid)
            g += PTS_INTRO
            self.say(tr("chat_first", name=name, g=g))
        else:
            self.say(tr("chat_say", name=name, g=g))
        d["chat"] += 1
        self.add_friend_pts(fid, g)
        self.do(0.5, -1, -CHAT_RELIEF * (2 if self.popular else 1))

    def act_gift(self, fid):
        g = PTS_GIFT if FRIENDS[fid]["role"] == "student" else PTS_GIFT - 2
        self._fday(fid)["gift"] += 1
        self.say(tr("gift_say", name=FRIENDS[fid]["name"], g=g))
        self.add_friend_pts(fid, g)
        self.do(0.25, 0, -1, -GIFT_COST)

    # ---------- loans ----------
    def loan_due(self):
        return POPULAR_DUE if self.popular else LOAN_DUE_DAYS

    def loan_limit(self, fid):
        base = LOAN_BY_LEVEL.get(self.friend_level(fid), 0)
        return int(round(base * (POPULAR_LOAN if self.popular else 1.0) / 50.0) * 50)

    def loan_check(self, fid):
        """(amount they would lend you, why not) - a friend lends only when you are really broke."""
        name = FRIENDS[fid]["name"]
        if FRIENDS[fid]["role"] == "teacher":
            return 0, tr("fm_loan_teacher")
        if fid in self.debts:
            return 0, tr("fm_loan_debt")
        amt = self.loan_limit(fid)
        if not amt:
            return 0, tr("fm_loan_lvl", name=name)
        if self.money >= BROKE_LIMIT:
            return 0, tr("fm_loan_rich", a=BROKE_LIMIT)
        return amt, ""

    def act_borrow(self, fid):
        amt, _why = self.loan_check(fid)
        if not amt:
            return
        name, due = FRIENDS[fid]["name"], self.loan_due()
        self.money += amt
        self.debts[fid] = dict(amount=amt, day=self.day, late=False)
        self.broke_warned = False
        self.say(tr("loan_say", name=name, a=amt, d=due))
        self.do(0.25, 0, -2)
        if not self.modal:
            self.info(tr("loan_title"), [tr("loan_l1", a=amt), tr("loan_l2", name=name, d=due)], tr("btn_continue"))

    def act_repay(self, fid):
        debt = self.debts.get(fid)
        if not debt or self.money < debt["amount"]:
            return
        self.money -= debt["amount"]
        del self.debts[fid]
        self.say(tr("repay_say", name=FRIENDS[fid]["name"], a=debt["amount"], g=PTS_REPAY))
        self.add_friend_pts(fid, PTS_REPAY)
        self.do(0.1)

    def check_broke(self):
        if self.over:
            return
        if self.money < BROKE_LIMIT:
            if not self.broke_warned:
                self.broke_warned = True
                self.say(tr("broke_hint"))
        elif self.money >= BROKE_LIMIT * 2:
            self.broke_warned = False

    # ---------- menus ----------
    def open_friend_menu(self, fid):
        f = FRIENDS[fid]
        name, lv, teacher = f["name"], self.friend_level(fid), f["role"] == "teacher"
        if fid not in self.met:
            self.met.add(fid)
            self.intro.add(fid)
        place = friend_loc(fid, self.day, self.hour, self.typhoon) or self.loc
        group = [x for x in FRIEND_ORDER if friend_loc(x, self.day, self.hour, self.typhoon) == place] or [fid]
        d = self._fday(fid)
        nxt = FRIEND_PTS[lv + 1] if lv < 5 else tr("fr_max")
        lines = [f"{name}: \"{self.talk_line(fid)}\"",
                 tr("fm_progress", p=int(self.fpts[fid]), n=nxt, bio=f["bio"])]
        debt = self.debts.get(fid)
        if debt:
            lines.append(tr("fm_owe", name=name, a=debt["amount"], d=debt["day"] + self.loan_due()))

        def go(fn, *args):
            def run():
                self.modal = None
                fn(*args)
            return run
        btns = [(tr("fm_chat"), go(self.act_chat, fid), True)]
        ok, why = self.study_ok(place)
        btns.append((tr("fm_study", m=f"{self.group_mult(group):.2f}"),
                     go(self.tired_wrap(STAM_COST["group"], lambda: self.scene_group(group))), ok))
        if not ok:
            lines.append(why)
        elif len(group) > 1:                        # (the names go in the text: on the button they did not fit)
            lines.append(tr("fm_group", who=", ".join(FRIENDS[x]["name"] for x in group)))
        if teacher:
            mine = self.teacher_courses(fid)
            can = not (self.sick or self.typhoon) and d["office"] == 0 and bool(mine)
            btns.append((tr("fm_office", name=name),
                         go(self.tired_wrap(STAM_COST["office"], lambda: self.scene("office", lambda: self.act_office(fid)))),
                         can))
            if d["office"]:
                lines.append(tr("fm_no_office"))
            elif not mine:
                lines.append(tr("fm_office_none", name=name,
                                c=", ".join(COURSES[c][0] for c in FRIENDS[fid]["courses"])))
        btns.append((tr("fm_gift_t" if teacher else "fm_gift", name=name, c=GIFT_COST), go(self.act_gift, fid),
                     self.money >= GIFT_COST and d["gift"] == 0))
        if d["gift"]:
            lines.append(tr("fm_no_gift"))
        if not teacher:
            amt, why = self.loan_check(fid)
            btns.append((tr("fm_borrow", a=self.loan_limit(fid)) if self.loan_limit(fid) else tr("fm_borrow_any"),
                         go(self.act_borrow, fid), bool(amt)))
            if not amt and (self.money < BROKE_LIMIT * 2 or fid in self.debts):
                lines.append(why)
        if debt:
            btns.append((tr("fm_repay", a=debt["amount"]), go(self.act_repay, fid), self.money >= debt["amount"]))
        btns.append((tr("fm_bye"), self.close, True))
        self.modal = dict(title=tr("fm_title", name=name, lname=tr("fr_lvl_%d" % lv), lv=lv), lines=lines, buttons=btns,
                          cols=2, esc=True, kind="friend", who=fid)

    def open_friends(self):
        phone = 3 in self.done or getattr(self, "admin_friends", False)     # (admin powers: where they are, phone or not)
        lines = [tr("fr_head", l=POPULAR_LEVEL, n=self.popular_count(), m=POPULAR_COUNT, s=self.style_name())]
        btns = []
        for fid in FRIEND_ORDER:
            f = FRIENDS[fid]
            if fid not in self.met:
                continue
            lv = self.friend_level(fid)
            where, loc = "", friend_loc(fid, self.day, self.hour, self.typhoon)
            if phone:
                where = tr("fr_where", place=lname(loc)) if loc else tr("fr_away")
            debt = self.debts.get(fid)
            lines.append(tr("fr_row", name=f["name"], role=tr("fr_role_" + f["role"]), lv=lv, lname=tr("fr_lvl_%d" % lv),
                            p=int(self.fpts[fid]), n=FRIEND_PTS[lv + 1] if lv < 5 else tr("fr_max"), where=where,
                            debt=tr("fr_debt", a=debt["amount"], d=debt["day"] + self.loan_due()) if debt else ""))
            if phone and loc and loc != self.loc:
                btns.append((tr("fr_find", name=f["name"], place=lname(loc)), (lambda p=loc: (self.close(), self.show_way(p))), True))
        if len(self.met) < len(FRIENDS):
            lines.append(tr("fr_unmet", n=len(FRIENDS) - len(self.met)))
        lines.append(tr("fr_hint", l=POPULAR_LEVEL, m=POPULAR_COUNT, s=POPULAR_STUDY, ln=POPULAR_LOAN, d=POPULAR_DUE))
        if not phone:
            lines.append(tr("fr_nophone_hint"))
        btns.append((tr("fr_close"), self.close, True))
        self.modal = dict(title=tr("fr_title"), lines=lines, buttons=btns, cols=2, esc=True, kind="friends")

    def toggle_friends(self):
        if self.modal and self.modal.get("kind") == "friends":
            self.modal = None
        elif self.modal is None and not self.over:
            self.open_friends()

"""Game rules for the weekly timetable (data.TIMETABLE): when your courses meet, whether you can take your seat in a
class now, when PE is on (running only trains you then), the reminders before a class, the line of the HUD and the
timetable dialog (the timetable key, the menu panel's button, and right after Quest 1)."""

from .config import CLASS_EARLY, CLASS_LATE, PASS_SCORE
from .data import COURSES, TIMETABLE, WEEKDAYS
from .helpers import fmt, lname, week_of, weekday
from .i18n import course_when, tr

# the timetable dialog: a grid of buttons that are only labels (time, then Monday ... Friday)
TB_BG, TB_EMPTY, TB_TODAY, TB_NOW = (38, 42, 56), (50, 54, 68), (150, 105, 25), (46, 160, 90)
TB_COL = {"general": (112, 82, 164), "cs": (52, 96, 158), "delta": (30, 122, 116), None: (168, 92, 44)}   # by building (None: PE)


def _noop():
    pass


def course_sessions(c, day):
    """The classes of course c on that day: [(from, to)] (none at the weekend)."""
    wd = weekday(day)
    return [(a, b) for d, a, b in TIMETABLE[c] if d == wd]


def when_text(c):
    """When a course meets: 'Mon, Wed, Fri 08:00-09:00' or 'Tue, Thu 08:00-09:00 · Mon 15:00-16:00'."""
    return course_when(c)


def where_text(c):
    """Where a course meets: its building, or outdoors for PE."""
    return lname(COURSES[c][2]) if COURSES[c][2] else tr("tb_outdoors")


class TimetableMixin:
    def timetable_reset(self):
        self.pe_hint_day = -1                  # (the day the "running only counts in PE class" tip was shown)
        self.pe_where_day = -1                 # (... and the "only on the Sports Field" one)
        self.pe_log = {}                       # PE classes held since you took PE: "day:hour" -> attended (pe_attend)
        self.pe_run = 0.0                      # metres run on the Sports Field's track in the PE class that is on

    # ---------- Physical Education: you pass it by attending every one of its classes ----------
    def pe_attend(self):
        """You did a sport (or ran PE_RUN_M metres on the track) while PE class is on: it counts as attended.  True
        the first time for this class."""
        pe = self.pe_now()
        if not pe:
            return False
        key = f"{self.day}:{pe[0]}"
        if self.pe_log.get(key):
            return False
        self.pe_log[key] = True
        att, held = self.pe_record()
        self.tip(tr("pe_attended", a=att, h=held), 5.0)
        return True

    def pe_record(self, lo=0, hi=None):
        """(attended, held) of the PE classes held on days lo <= day < hi (default: all of them so far).  (An exam is
        written in the morning: the one of day D covers the classes from the day of the exam before up to day D - 1.)"""
        hi = self.day + 1 if hi is None else hi
        got = [v for k, v in self.pe_log.items() if lo <= int(k.split(":")[0]) < hi]
        return sum(1 for v in got if v), len(got)

    def pe_missed(self):
        """PE classes held so far that you did not attend (one is enough to fail PE)."""
        att, held = self.pe_record()
        return held - att

    def pe_pass_line(self, att, held):
        """PE's score: 100 when every class was attended, else below the passing grade."""
        if att >= held:
            return 100
        return min(PASS_SCORE - 1, int(round(100.0 * att / held)))

    def pe_hold(self, day, a):
        """A PE class starts (or would have, while you slept): it is held - not attended yet."""
        if "pe" in self.courses and not self.typhoon:
            self.pe_log.setdefault(f"{day}:{a}", False)

    def pe_sleep_through(self, t):
        """You went to bed at hour t: the PE classes of today that had not started yet were missed."""
        if "pe" not in self.courses or self.typhoon:
            return
        for a, _b in course_sessions("pe", self.day):
            if t < a:
                self.pe_hold(self.day, a)

    def sessions_today(self, day=None):
        """[(from, to, course)] of your courses on a day (default: today), by time."""
        day = self.day if day is None else day
        return sorted((a, b, c) for c in self.courses for a, b in course_sessions(c, day))

    def class_state(self, c):
        """('open', from, to): you can take your seat in a class of c now (from CLASS_EARLY before it starts until
        CLASS_LATE after); ('late', from, to): it is on, but too late to count; (None, None, None): no class now."""
        h = self.hour
        for a, b in course_sessions(c, self.day):
            if a - CLASS_EARLY <= h < a + CLASS_LATE:
                return "open", a, b
            if a + CLASS_LATE <= h < b:
                return "late", a, b
        return None, None, None

    def next_class(self, c):
        """(day, from) of the next class of c you can still take your seat in (today's included), or None."""
        for k in range(8):
            for a, _b in course_sessions(c, self.day + k):
                if k or self.hour < a + CLASS_LATE:
                    return self.day + k, a
        return None

    def when_next(self, day, a):
        """'today 13:00' / 'tomorrow 08:00' / 'Mon 08:00'."""
        if day == self.day:
            return tr("when_today", t=fmt(a))
        if day == self.day + 1:
            return tr("when_tomorrow", t=fmt(a))
        return tr("when_day", w=WEEKDAYS[weekday(day)], t=fmt(a))

    def class_ready(self, c):
        """(can you attend a class of c now, why not)."""
        if self.typhoon:
            return False, tr("w_class_typhoon")
        if self.sick:
            return False, tr("w_class_sick")
        st, a, _b = self.class_state(c)
        if st == "open":
            return True, ""
        name = self.course_name(c)
        if st == "late":
            return False, tr("w_class_late", c=name, t=fmt(a), m=round(CLASS_LATE * 60))
        nx = self.next_class(c)
        return False, tr("w_class_next", c=name, n=self.when_next(*nx), e=round(CLASS_EARLY * 60))

    def class_label(self, c):
        """The button of a class: its hours when you can take your seat now, else when its next class is."""
        st, a, b = self.class_state(c)
        if st == "open":
            return tr("a_class", c=self.course_name(c), a=fmt(a), b=fmt(b))
        nx = self.next_class(c)
        return tr("a_class_off", c=self.course_name(c), n=self.when_next(*nx))

    def pe_now(self):
        """(from, to) of the PE class that is on now, or None (not your course, not now, or a typhoon day)."""
        if "pe" not in self.courses or self.typhoon:
            return None
        for a, b in course_sessions("pe", self.day):
            if a <= self.hour < b:
                return a, b
        return None

    def class_reminders(self, old):
        """The clock went from `old` to now: a toast when one of your classes is about to start (its seat is free from
        CLASS_EARLY before) and when PE begins.  (After a long action that went past the start, it is too late.)"""
        if self.typhoon or self.over or self.in_hospital or not self.courses:
            return
        new = self.hour
        for a, b, c in self.sessions_today():
            if c == "pe":
                if old < a <= new:                     # (PE class has begun: it is held, you must attend it)
                    self.pe_hold(self.day, a)
                    self.pe_run = 0.0
                    if new < b:
                        self.tip(tr("rem_pe", a=fmt(a), b=fmt(b)), 5.0)
            elif not self.sick and old < a - CLASS_EARLY <= new < a + CLASS_LATE:
                self.tip(tr("rem_class", c=self.course_name(c), t=fmt(a), w=where_text(c)), 5.0)

    def class_status(self):
        """(text, kind) of the HUD's timetable line - kind 'now' (go to class / run now), 'next' or 'off'."""
        if not self.courses:
            return tr("ui_cls_none"), "off"
        if self.typhoon:
            return tr("ui_cls_typhoon"), "off"
        pe = self.pe_now()
        if pe:
            if self.pe_log.get(f"{self.day}:{pe[0]}"):
                return tr("ui_cls_pe_done", b=fmt(pe[1])), "off"
            return tr("ui_cls_pe", b=fmt(pe[1])), "now"
        h = self.hour
        for a, b, c in self.sessions_today():
            short = COURSES[c][1]
            if c == "pe":
                if h < a:
                    return tr("ui_cls_next", c=short, t=fmt(a), w=where_text(c)), "next"
            elif h < a - CLASS_EARLY:
                return tr("ui_cls_next", c=short, t=fmt(a), w=where_text(c)), "next"
            elif h < a + CLASS_LATE:
                return tr("ui_cls_now", c=short, t=fmt(a), w=where_text(c)), "now"
        if weekday(self.day) >= 5:
            return tr("ui_cls_weekend"), "off"
        return tr("ui_cls_done"), "off"

    # ---------- the timetable dialog ----------
    def toggle_timetable(self):
        if self.modal and self.modal.get("kind") == "timetable":
            self.modal = None
        elif self.modal is None and not self.over:
            self.open_timetable()

    def open_timetable(self):
        """Your week as a grid: a row per hour you have a class in, a column per weekday (today's is gold, the class
        you can take your seat in now - or PE while it is on - green); above it what the short names mean and the
        rules."""
        wd = weekday(self.day)
        title = tr("tb_title", n=week_of(self.day), w=WEEKDAYS[wd], d=self.day)
        close = [(tr("tb_close"), self.close, True)]
        if not self.courses:
            self.modal = dict(title=title, lines=[tr("tb_none")], buttons=close, esc=True, kind="timetable")
            return
        lines = ["   ·   ".join(tr("tb_leg", s=COURSES[c][1], name=COURSES[c][0], w=where_text(c)) for c in self.courses),
                 tr("tb_rule")]
        if "pe" in self.courses:
            att, held = self.pe_record()
            lines.append(tr("tb_pe"))
            lines.append(tr("tb_pe_rec", a=att, h=held) if held else tr("tb_pe_none"))
        grid = {(d, h): c for c in self.courses for d, a, b in TIMETABLE[c] for h in range(a, b)}
        now = {c for c in self.courses if (c == "pe" and self.pe_now()) or (c != "pe" and self.class_state(c)[0] == "open")}
        cells = [(" ", _noop, False)] + [(WEEKDAYS[d], _noop, False) for d in range(5)]   # (" ": a Button needs a text)
        colors = {i: (TB_TODAY if i - 1 == wd else TB_BG) for i in range(6)}
        for h in sorted({h for d, h in grid}):
            colors[len(cells)] = TB_BG
            cells.append((fmt(h), _noop, False))
            for d in range(5):
                c = grid.get((d, h))
                lit = c in now and d == wd and any(a <= h < b for a, b in course_sessions(c, self.day))
                colors[len(cells)] = TB_EMPTY if c is None else (TB_NOW if lit else TB_COL[COURSES[c][2]])
                cells.append((COURSES[c][1] if c else " ", _noop, False))
        self.modal = dict(title=title, lines=lines, sections=[(None, cells, 6), (None, close, 1)], buttons=cells + close,
                          btn_colors=colors, esc=True, kind="timetable")

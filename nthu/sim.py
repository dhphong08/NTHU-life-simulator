"""The game rules (no graphics): time, stamina, stress, money, quests, exams and the action list."""

import math
import random

from .bus import BUS_CALL, BUS_ORDER
from .config import (
    ALLOWANCE, ALLOWANCE_DAYS, ARC_DEADLINE, BUS_EVERY, BUS_FIRST, BUS_LAST,
    AC_DAY_COST, AC_TOPUP, CHURCH_DRAIN, CHURCH_HOURS, CLASS_BONUS, CLASS_GAIN, CLOCK_RATE, CLUB_MAX, COST_AC,
    COST_ARC, COST_PERMIT, COST_SIM, COUNSEL_COST, course_need, CRAM_DAYS, CURVE_MAX, DOCTOR_COST, EASYCARD_PRICE,
    EXAM_BASE, EXAM_DAYS, EXAM_STUDY, EXAM_STUDY_MAX, FAINT_STRESS, FARE, FIVE_BONUS, HOSPITAL_EXAM_MALUS, INVITE_CHANCE,
    INVITE_GAP_DAYS, FT_HOURS, FT_SHOTS, FT_STAM, NOTES_LOST, PASS_SCORE, PE_RUN_M, PEN_HOURS, PEN_KICKS, PEN_STAM,
    SLEEP_COUNT_MAX, SLEEP_EARLY, STAM_COST, STAM_LOW,
    STAM_PER_UNIT, START_MONEY, STRESS_WARN, STUDY_PER_HOUR, TOTAL_DAYS, WALK_UPH,
)
from .data import CONVENIENCE, COURSES, FOODS, JOBS, LOC, OPEN_HOURS, SHOPS_IN, SPORT_TAGS, SPORTS, TYPHOON_SHUT, WEATHER_WEIGHTS
from .helpers import ending_text, fmt, grade, hours_text, letter, lname, open_state, slot_key
from .i18n import tr
from .quiz_banks import QUIZ_BANKS
from .sportsfield import on_track
from .titles import PlayerStats, TitleEvaluator

QUIZ_CHEAT_CODE = "2203"
QUIZ_ROUNDS = 3
QUIZ_COL_RIGHT = (46, 160, 90)
QUIZ_COL_WRONG = (176, 60, 60)
from .fieldball import FieldBallMixin
from .freethrow import BB_FLOOR, FreeThrowMixin
from .penalty import PenaltyMixin
from .sim_arcade import ArcadeMixin
from .sim_clubs import ClubMixin
from .sim_hospital import HospitalMixin
from .sim_social import SocialMixin
from .sim_timetable import TimetableMixin, when_text, where_text
from .social import CLUBS
from .travel import route
from .wardrobe import CUT_COST, DYE_COST, WardrobeMixin


# ====================== GAME LOGIC ======================
class Sim(SocialMixin, ClubMixin, HospitalMixin, ArcadeMixin, PenaltyMixin, FreeThrowMixin, FieldBallMixin, TimetableMixin,
          WardrobeMixin):
    def __init__(self):
        self.reset()

    def reset(self):
        self.day, self.hour, self.loc = 1, 5.0, "dorm"
        self.arc_deadline = ARC_DEADLINE         # (moved back while you are in the hospital)
        self.hospital_reset()
        self.social_reset()
        self.arcade_reset()
        self.penalty_reset()
        self.freethrow_reset()
        self.fieldball_reset()
        self.timetable_reset()
        self.wardrobe_reset()
        self.stamina, self.stress, self.money = 100.0, 10.0, START_MONEY
        self.sick_days = 0
        self.weather, self.typhoon = "sunny", False
        self.courses, self.done = [], set()    # the keys of your courses (data.COURSES), chosen in Quest 1
        self.pending = 0                       # allowance waiting for a bank account
        self.cstudy, self.cattend = {}, {}     # per course, since the last exam: study points / classes attended
        self.scores = []                       # per exam: {course: score}
        self.curve = {}                        # per course: the random 0 ... CURVE_MAX points added after the Final
        self.meals = 0
        # ---- title / end-game certificate tracking ----
        self.lib_night_hours = 0.0
        self.sleep_hours_sum, self.sleep_nights = 0.0, 0
        self.clarity_sum, self.clarity_days = 0.0, 0
        self.off_campus_trips = 0
        self.study_total, self.study_cram = 0.0, 0.0   # study points: all of them / earned in the last CRAM_DAYS before an exam
        self.delta_classes, self.seven_meals = 0, 0     # classes in the Delta Building (its labs) / meals bought at a
        #                                                 convenience store (7-Eleven, FamilyMart)
        self.job_today, self.church_today, self.church_food_today = False, False, False
        self.invite_day = -99                  # the last day somebody asked "Do you follow God?" (INVITE_GAP_DAYS apart)
        self.stam_warned = False               # (the "stamina low" message: once, until you have eaten or slept)
        self.easycard = False                 # Easy Card: free bus / Ubike rides (else FARE NTD per ride)
        self.accard, self.ac_balance = False, 0   # AC card (Service Center 1) and the NTD on it: power for your dorm room
        self.ac_day = -1                          # the day whose power is already paid
        self.inside, self.seated, self.biking = None, None, False   # in a building / on a lake bench / riding an Ubike
        self.floor = 0                         # the floor of the building you are in (0 = the ground floor: FLOORS)
        self.sports_today = set()              # the sports you did today (each once a day, but in PE class: data.SPORTS)
        self.bench_day, self.bench_left = -1, 0.0                    # stress the lake benches may still take away today
        self.start_extra, self.stam_acc = 0.0, 0.0                   # metres from where you stand to the door of self.loc
        self.late = False
        self.over = False
        self.logs = []
        self.modal = None
        self.keybuf = ""
        self.cheat_armed = False
        self.roll_weather()
        self.say(tr("welcome"))
        self.modal = dict(title=tr("intro_title"), buttons=[], foot=tr("intro_go"), any_key=self.open_creator,
                          lines=[tr("intro1"), tr("intro2"), tr("intro3", ac=COST_AC), tr("intro4"), tr("intro5")])

    # ---------- utilities ----------
    def say(self, t):
        self.logs = (self.logs + [t])[-40:]

    def tip(self, text, secs=3.2):
        """A short message on screen (the 3D app shows a toast; here it only goes to the log)."""
        self.say(text)

    def scene(self, tag, fn):
        """Do `fn`, with a short animated scene around it in the 3D app."""
        fn()

    def close(self):
        self.modal = None

    def quit(self):
        raise SystemExit

    def info(self, title, lines, btn="OK", then=None):
        def ok():
            self.modal = None
            if then:
                then()
        self.modal = dict(title=title, lines=lines, buttons=[(btn, ok, True)])

    @property
    def sick(self):
        return self.sick_days > 0

    @property
    def burnout(self):
        return self.stress >= 80

    def eff(self):
        return (0.5 if self.burnout else 1.0) * (0.5 if self.sick else 1.0)

    def exam_period(self):
        """The days the next exam covers: since the one before it (or since the start of the semester)."""
        nxt = min([d for d in EXAM_DAYS if d >= self.day] or [max(EXAM_DAYS)])
        return nxt - max([d for d in EXAM_DAYS if d < nxt] or [0])

    def need(self):
        """Study points the next exam asks for in EACH course: 8 a day in all (9 with 5 courses), shared out."""
        return course_need(self.exam_period(), len(self.courses))

    @property
    def study(self):
        """All your study points since the last exam (the scenes ease the numbers of the panel from this)."""
        return sum(self.cstudy.values())

    def course_name(self, c):
        return COURSES[c][0]

    def add_stress(self, v, calm=True):
        """calm: a cloudy day takes the edge off what stresses you (not off a fixed penalty)."""
        if v > 0 and calm and self.weather == "cloudy":
            v *= 0.85
        self.stress = max(0.0, min(100.0, self.stress + v))
        if self.stress >= 100:
            if not self.in_hospital and not self.over:
                self.collapse_pending = True           # stress 100: days in the hospital (see HospitalMixin)
        elif self.stress >= STRESS_WARN:
            if not self.stress_warned:
                self.stress_warned = True
                self.tip(tr("stress_warn"), 5.0)                  # (tip() also writes the log)
        elif self.stress < STRESS_WARN - 15:
            self.stress_warned = False

    def add_stamina(self, v):
        if v < 0 and self.sick:
            v *= 1.5
        self.stamina = max(0.0, min(100.0, self.stamina + v))
        if 0 < self.stamina < STAM_LOW and v < 0 and not self.stam_warned and not self.over:
            self.stam_warned = True                              # (at 0 you pass out: say so before it happens)
            self.tip(tr("stam_low", s=int(self.stamina)), 5.0)
        elif self.stamina >= STAM_LOW + 10:
            self.stam_warned = False

    def get_sick(self, why):
        if not self.sick:
            self.sick_days = 2
            self.say(tr("sick_msg", why=why))

    def roll_weather(self):
        self.typhoon = (self.day not in EXAM_DAYS
                        and not (self.arc_deadline - 4 <= self.day < self.arc_deadline)
                        and random.random() < 0.03)
        if self.typhoon:
            self.weather = "typhoon"
            self.say(tr("typhoon_say"))
        else:
            self.weather = random.choices([k for k, _ in WEATHER_WEIGHTS], [w for _, w in WEATHER_WEIGHTS])[0]

    # ---------- time ----------
    def advance(self, h, awake=True):
        """h hours pass (awake: being up after midnight stresses you)."""
        if self.over:
            return
        old = self.hour
        self.hour += h
        self.class_reminders(old)
        night = max(0.0, min(self.hour, 29) - max(old, 24))
        if night > 0:                               # 00:00 - 05:00
            self.late = True
            if awake:
                self.add_stress(4 * night)
            if random.random() < 0.05 * night:
                self.get_sick(tr("why_late"))
        if self.hour >= 29:
            self.say(tr("allnighter"))
            if random.random() < 0.5:
                self.get_sick(tr("why_exhaust"))
            self.new_day(forced=True)

    def tick(self, dt):
        """The clock runs while you roam: CLOCK_RATE in-game minutes per real second."""
        if CLOCK_RATE and not self.over:
            self.advance(dt * CLOCK_RATE / 60.0)

    def move_cost(self, dist, mode="walk"):
        """Stamina spent by moving `dist` metres on foot (walk / run) or by Ubike."""
        mult = {"lrain": 1.1, "hrain": 1.25, "typhoon": 1.25}.get(self.weather, 1.0)
        k = {"walk": 1.0, "run": 1.6, "bike": 0.4}[mode] * (2.0 if (mode == "bike" and self.weather == "wind") else 1.0)
        self.stam_acc += dist * STAM_PER_UNIT * k * mult
        if mode == "run":
            self.run_pe(dist)
        if self.stam_acc >= 0.5 or self.stamina - self.stam_acc <= 0:
            v, self.stam_acc = self.stam_acc, 0.0
            self.do(0, -v)

    def wake_up(self):
        """Called when a new day starts (the 3D app puts you back in your room)."""

    def do(self, hours, stam=0.0, stress=0.0, money=0, sport=False):
        """Perform an action: costs time, changes stamina/stress/money (signed numbers).  When it takes the last of your
        stamina you pass out: 3 hours lost and FAINT_STRESS more stress (a sport: only the hours)."""
        self.money += money
        self.add_stamina(stam)
        self.add_stress(stress)
        self.advance(hours)
        if self.stamina <= 0 and not self.over:
            self.tip(tr("faint_sport") if sport else tr("faint", x=FAINT_STRESS), 6.0)
            self.stamina = 20.0
            if not sport:
                self.add_stress(FAINT_STRESS)
            self.advance(3, awake=not sport)
        self.check_broke()

    def new_day(self, forced=False):
        if self.over:
            return
        t = self.hour
        self.pe_sleep_through(t)                       # (a PE class later today: missed)
        self.clarity_sum += 100.0 - self.stress
        self.clarity_days += 1
        if not forced:
            self.sleep_hours_sum += min(SLEEP_COUNT_MAX, 29.0 - t)     # (until 05:00; hours past midnight are 24...29)
            self.sleep_nights += 1
        was_late = self.late and not forced
        if forced:
            self.stamina, self.loc = 45.0, "dorm"
        else:
            base = 100 if t < 24 else (75 if t < 27 else 60)
            self.stamina = base * (0.85 if self.sick else 1.0)
            self.add_stress(-25 if t < 23 else -10)
            if self.sick_days:
                self.sick_days -= 1
                if not self.sick_days:
                    self.say(tr("healed"))
        self.day += 1
        self.hour = 5.0                                # (before the deportation too: it kept the hour of the night before
        if self.day >= self.arc_deadline and 2 not in self.done:   #  - 31:06 after an all-nighter)
            return self.deport()
        if self.day in ALLOWANCE_DAYS:
            self.pending += ALLOWANCE
            if 4 not in self.done:
                self.say(tr("allow_nobank"))
        self.flush_allowance()
        self.daily_reset()
        self.wake_up()
        if self.day in EXAM_DAYS:
            return self.run_exam()                     # (an exam on the last day: after_exam shows the results)
        if self.day >= TOTAL_DAYS:                     # the last day of the semester has begun: the results
            return self.finish()
        if was_late and random.random() < 0.35:
            self.hour = 11.0                           # (the morning's classes are missed)
            self.say(tr("overslept"))

    def add_study(self, gain, courses):
        """Study points for the next exam, for one course or shared out evenly over a list of them; courses you do not
        take get nothing.  (For the titles: how many points were crammed into the week before an exam.)  Returns the
        courses that got points."""
        got = [c for c in ([courses] if isinstance(courses, str) else courses) if c in self.courses]
        for c in got:
            self.cstudy[c] = self.cstudy.get(c, 0.0) + gain / len(got)
        if got:
            self.study_total += gain
            if any(0 < d - self.day <= CRAM_DAYS for d in EXAM_DAYS):
                self.study_cram += gain
        return got

    def desk_courses(self):
        """Your courses that are studied at a desk (all but Physical Education)."""
        return [c for c in self.courses if c != "pe"]

    def ask_sleep(self, go):
        """The bed ends the day, so ask first (pressed in the morning by mistake, it would throw the whole day away).
        go = what "Sleep" does (the 3D app passes the sleeping scene)."""
        def yes():
            self.modal = None
            go()
        lines = [tr("sleep_q", t=fmt(self.hour), d=self.day + 1)]
        if self.hour < SLEEP_EARLY:
            lines.append(tr("sleep_early"))
        self.modal = dict(title=tr("sleep_title"), lines=lines,
                          buttons=[(tr("sleep_yes"), yes, True), (tr("btn_cancel"), self.close, True)], esc=True)

    def daily_reset(self):
        """Everything that starts over in the morning (also after a stay in the hospital)."""
        self.meals = 0
        self.job_today, self.church_today, self.church_food_today = False, False, False
        self.counsel_today = False
        self.sports_today = set()
        self.late = False
        self.roll_weather()
        self.say(tr("day_hdr", d=self.day))
        self.social_new_day()
        self.day_started()

    def day_started(self):
        """A new day has begun (the 3D app scatters the dogs again)."""

    def flush_allowance(self):
        if self.pending and 4 in self.done:
            self.money += self.pending
            self.say(tr("allow_ok", n=f"{self.pending:,}"))
            self.pending = 0

    # ---------- exams & endings ----------
    def run_exam(self, then=None):
        name = EXAM_DAYS[self.day]
        n = len(self.courses)
        need = self.need()
        mult, notes = 1.0, []
        if self.sick:
            mult *= 0.7
            notes.append(tr("exam_sick"))
        if self.burnout:
            mult *= 0.85
            notes.append(tr("exam_burn"))
        if self.exam_hosp:
            mult *= HOSPITAL_EXAM_MALUS
            notes.append(tr("exam_hosp"))
        res, lines = {}, [tr("exam_l1", need=round(need), b=CLASS_BONUS) if n else tr("exam_none")]
        prev = max([d for d in EXAM_DAYS if d < self.day], default=0)
        for c in self.courses:                         # every course is scored on its own
            if c == "pe":                              # (PE has no exam: the classes attended since the last one)
                att, held = self.pe_record(prev, self.day)
                res[c] = score = self.pe_pass_line(att, held)
                lines.append(tr("exam_pe", c=self.course_name(c), a=att, h=held, score=score, g=letter(score)))
                continue
            s, a = self.cstudy.get(c, 0.0), self.cattend.get(c, 0)
            score = (EXAM_BASE + EXAM_STUDY * min(EXAM_STUDY_MAX, s / need) + min(CLASS_BONUS, a)
                     + (FIVE_BONUS if n == 5 else 0)) * mult
            res[c] = score = int(max(0, min(100, round(score))))
            lines.append(tr("exam_course", c=self.course_name(c), s=f"{s:.0f}", a=a, score=score, g=letter(score)))
        if n == 5:
            notes.insert(0, tr("exam_5c", b=FIVE_BONUS))
        self.scores.append(res)
        lines += notes
        self.cstudy, self.cattend = {}, {}

        def done():
            self.after_exam()
            if then and not self.over:
                then()
        self.info(tr("exam_title", d=self.day, name=name), lines, tr("btn_continue"), then=done)

    def after_exam(self):
        if self.day >= TOTAL_DAYS:
            self.finish()

    def end_buttons(self):
        return [(tr("btn_again"), self.reset, True), (tr("btn_quit"), self.quit, True)]

    def course_avg(self, c):
        """The average of a course's exam scores so far (None before its first exam)."""
        got = [s[c] for s in self.scores if c in s]
        return sum(got) / len(got) if got else None

    def failing(self):
        """Your courses whose exams so far average below the passing grade (Quest 6 is in danger) - and PE once you
        have missed one of its classes."""
        return [c for c in self.courses if (self.pe_missed() > 0 if c == "pe" else
                                             (self.course_avg(c) is not None and self.course_avg(c) < PASS_SCORE))]

    def results(self):
        """The semester: [(course, exam average, curve, final score, letter, grade points)], the GPA (4.3 scale) and
        the courses failed.  Final score = the exam average + the random curve, as a whole percentage (the curve is
        drawn once, when the semester ends)."""
        rows = []
        for c in self.courses:
            if c == "pe":                              # PE: every class attended -> 100, else failed (no curve)
                final = self.pe_pass_line(*self.pe_record())
                rows.append((c, float(final), 0, final) + grade(final))
                continue
            avg = self.course_avg(c) or 0.0
            if c not in self.curve:
                self.curve[c] = random.randint(0, CURVE_MAX)
            final = int(min(100, round(avg + self.curve[c])))
            rows.append((c, avg, self.curve[c], final) + grade(final))
        gpa = sum(r[5] for r in rows) / len(rows) if rows else 0.0
        return rows, gpa, [r[0] for r in rows if r[3] < PASS_SCORE]

    def finish(self):
        self.over = True
        rows, gpa, failed = self.results()
        lines = [tr("end_how", b=CURVE_MAX)]
        for c, avg, b, final, g, p in rows:
            if c == "pe":
                att, held = self.pe_record()
                lines.append(tr("end_pe", c=self.course_name(c), a=att, h=held, s=final, g=g, p=f"{p:.1f}"))
                continue
            lines.append(tr("end_course", c=self.course_name(c), avg=f"{avg:.1f}", b=b, s=final, g=g, p=f"{p:.1f}"))
        lines.append(tr("end_gpa", gpa=f"{gpa:.2f}"))
        if not rows:
            lines.append(tr("q6_none"))
        elif failed:
            lines.append(tr("q6_fail", c=", ".join(self.course_name(c) for c in failed)))
        else:
            self.done.add(6)
            lines.append(tr("q6_done"))
        lines.append(ending_text(gpa, len(failed), len(rows)))
        badge_name, badge_rarity = self.evaluate_title()
        lines.append(tr("end_badge", name=badge_name, rarity=badge_rarity))
        if self.style == "popular":
            lines += [tr("end_style", s=self.style_name()), tr("end_popular")]
        self.modal = dict(title=tr("end_title", gpa=f"{gpa:.2f}"), lines=lines, buttons=self.end_buttons())

    def evaluate_title(self):
        """Build end-game PlayerStats from the real run and return (title name, rarity)."""
        rows, gpa, failed = self.results()
        stats = PlayerStats(
            gpa=gpa,
            courses_taken=len(rows),
            courses_failed=len(failed),
            lab_assignments_completed=self.delta_classes,
            on_time_submission_rate=(1.0 - self.study_cram / self.study_total) if self.study_total else 1.0,
            library_night_hours=int(self.lib_night_hours),
            sleep_hours_avg=(self.sleep_hours_sum / self.sleep_nights) if self.sleep_nights else 7.5,
            gym_sessions=self.club_att.get("sport", 0),
            burnout_count=self.burnout_count,
            mental_clarity_avg=(self.clarity_sum / self.clarity_days) if self.clarity_days else 85.0,
            convenience_store_deals=self.seven_meals,
            budget_saved_ntd=max(0, int(self.money)),
            campus_events_attended=sum(self.club_att.values()),
            off_campus_trips=self.off_campus_trips,
        )
        result = TitleEvaluator().evaluate(stats)
        return result["primary_title"], result["rarity"]

    def deport(self):
        self.over = True
        self.modal = dict(title=tr("deport_title"), lines=[tr("deport_l1", d=self.arc_deadline), tr("deport_l2")],
                          buttons=self.end_buttons())

    # ---------- settings ----------
    # (open_settings - display mode, mouse sensitivity, keys - is drawn by nthu3d/settings.py)

    def confirm_quit(self):
        self.modal = dict(title=tr("set_quit_title"), lines=[tr("set_quit_q")],
                          buttons=[(tr("set_yes"), self.quit, True), (tr("set_no"), self.open_settings, True)],
                          esc=True)

    # ---------- travel ----------
    def fare_of(self, rides):
        return 0 if self.easycard else FARE * rides

    def can_pay(self, amount):
        """Free things stay free even when the hospital bill has pushed your money below zero."""
        return amount <= 0 or self.money >= amount

    def bus_call(self, stop, d, t_at):
        """Time (hour of the day) of the first bus at/after t_at that calls at `stop` heading d ('out' = towards
        Nanda, 'in' = back), or None when the last one has gone."""
        off = BUS_CALL[d][stop] / 60.0
        for k in range(int((BUS_LAST - BUS_FIRST) * 60 / BUS_EVERY + 1e-6) + 1):
            t = BUS_FIRST + k * BUS_EVERY / 60.0 + off
            if t >= t_at - 1e-9:
                return t
        return None

    def bus_trip(self, p, q, t_at):
        """Ride from stop p to stop q.  Returns (boarding time or None if no more buses today, ride time in hours)."""
        d = "out" if BUS_ORDER.index(p) < BUS_ORDER.index(q) else "in"
        return self.bus_call(p, d, t_at), (BUS_CALL[d][q] - BUS_CALL[d][p]) / 60.0

    def plan(self, dest, mode="walk"):
        hours = stam = 0.0
        bus, bus_ok, rides, bike, wait = None, True, 0, False, 0.0
        mult = {"lrain": 1.1, "hrain": 1.25, "typhoon": 1.25}.get(self.weather, 1.0)
        hours += self.start_extra / WALK_UPH                    # walk from where you stand to the door of self.loc
        stam += self.start_extra * STAM_PER_UNIT * mult
        for kind, d, p, q in route(self.loc, dest, mode):
            if kind == "bus":
                board, ride = self.bus_trip(p, q, self.hour + hours)
                if board is None:
                    bus_ok, board = False, self.hour + hours
                if bus is None:
                    bus = board
                wait += board - (self.hour + hours)
                hours += (board - (self.hour + hours)) + ride
                rides += 1                                     # (riding the bus itself costs no stamina)
            else:
                h, s_ = d / WALK_UPH, d * STAM_PER_UNIT * mult
                if kind == "ubike":
                    h, s_ = h / 2, s_ * 0.4
                    if self.weather == "wind":
                        h, s_ = h * 2, s_ * 2
                    bike = True
                hours += h
                stam += s_
        rides += 1 if bike else 0                       # one Ubike rental per trip
        return dict(hours=max(0.25, math.ceil(hours * 4 - 1e-9) / 4), raw=hours, stam=int(round(stam)), bus=bus, bus_ok=bus_ok,
                    wait=int(round(wait * 60)), rides=rides, fare=self.fare_of(rides))

    def fare_text(self, p):
        if not p["rides"]:
            return ""
        return tr("fare_free") if self.easycard else tr("fare_pay", f=p["fare"])

    def show_way(self, dest):
        """Show the way to a place - you always walk there yourself.  (The 3D app draws it: uimap.show_way.)"""

    def do_travel(self, dest, mode="bus"):
        """A bus ride from a shelter (interact.open_bus_stop) - the only trip the game makes for you."""
        p = self.plan(dest, mode)
        self.modal = None
        self.loc, self.start_extra, self.seated = dest, 0.0, None
        if LOC[dest][2] == "OUT":
            self.off_campus_trips += 1
        self.say(tr("arrive_say", name=lname(dest), how=tr("how_walkbus"), h=f"{p['hours']:g}", s=p["stam"]))
        if p["fare"]:
            self.say(tr("fare_say", f=p["fare"]))
        self.do(p["hours"], -p["stam"], 0, -p["fare"])
        if self.over or self.modal or self.loc != dest:
            return
        if self.weather == "hrain" and random.random() < 0.10:
            self.get_sick(tr("why_rain"))
        top = max(self.desk_courses(), key=lambda c: self.cstudy.get(c, 0.0), default=None)
        if self.weather == "wind" and top and self.cstudy.get(top, 0.0) >= NOTES_LOST and random.random() < 0.10:
            self.cstudy[top] -= NOTES_LOST             # (the notes of the course you have the most of)
            self.say(tr("notes_wind", c=self.course_name(top), p=f"{NOTES_LOST:g}"))
        self.maybe_invite()

    # ---------- events & quests ----------
    def maybe_invite(self):
        """Now and then an NPC asks whether you follow God (at most once every INVITE_GAP_DAYS days, daytime only:
        the 2-hour sermon ends before the Church closes)."""
        hh = self.hour % 24
        if (self.over or self.modal or self.day - self.invite_day < INVITE_GAP_DAYS or self.church_today
                or self.inside or self.biking or self.loc in ("church", "dorm") or not 7 <= hh < 21 or self.typhoon
                or random.random() >= INVITE_CHANCE):
            return
        self.invite_day = self.day
        self.invite()

    def invite(self):
        def yes():
            self.modal = None
            self.say(tr("invite_yes_say"))
            self.act_sermon()                          # (the 3D app puts you straight into the Church: place.act_sermon)

        def no():
            self.modal = None
            self.say(tr("invite_no_say"))
            self.on_invite_declined()
        self.modal = dict(title=tr("invite_title"), lines=[tr("invite_l1"), tr("invite_l2")],
                          buttons=[(tr("invite_yes"), yes, True), (tr("invite_no"), no, True)], esc=True, kind="invite")

    def on_invite_declined(self):
        pass                                           # the 3D app makes the NPC walk away

    def act_sermon(self):
        """Sit through the sermon: +10 stress, then -CHURCH_DRAIN stamina per hour. The free meal (a Shui Mu
        meal) is served afterwards at the table by the entrance, see act_church_food."""
        self.church_today = True
        self.say(tr("church_say", h=CHURCH_HOURS, d=CHURCH_DRAIN))
        self.add_stress(10)
        for _ in range(CHURCH_HOURS):
            if self.over or self.modal:
                break
            self.do(1, -CHURCH_DRAIN)

    def act_church_food(self):
        """The free meal served after the sermon, collected at the table by the entrance (= a Shui Mu meal)."""
        self.church_food_today = True
        gain = FOODS["shuimu"][2]
        self.meals += 1
        if self.meals > 3:
            gain *= 0.4
            self.say(tr("eat_full"))
        self.add_stamina(gain)
        self.say(tr("churchfood_say", g=f"{gain:.0f}"))

    def open_courses(self):
        sel = []

        def confirm():
            self.courses = [c for c in COURSES if c in sel]      # (in the catalogue's order)
            self.done.add(1)
            self.modal = None
            if self.loc == "dorm":                             # (on your own computer)
                self.power_use()
            self.say(tr("q1_done"))
            self.do(1, -STAM_COST["q1"], 3)
            if not self.modal and not self.over:
                self.open_timetable()                          # your timetable for the semester

        def render():
            btns = []
            for c, (name, _short, _where) in COURSES.items():
                def tog(c=c):
                    if c in sel:
                        sel.remove(c)
                    elif len(sel) < 5:
                        sel.append(c)
                    render()
                btns.append((("[x] " if c in sel else "[  ] ") + name, tog, True))
            btns.append((tr("course_ok", n=len(sel)), confirm, 4 <= len(sel) <= 5))
            btns.append((tr("btn_cancel"), self.close, True))
            week = [tr("course_tt", c=self.course_name(c), t=when_text(c), w=where_text(c)) for c in COURSES if c in sel]
            self.modal = dict(title=tr("course_title"), lines=[tr("course_hint"), tr("course_where")] + week,
                              buttons=btns, cols=2, esc=True, min_lines=9)
        render()

    def act_q2(self):
        self.done.add(2)
        self.say(tr("q2_done"))
        self.do(2, -STAM_COST["q2"], 3, -COST_ARC)

    def act_q3(self):
        self.done.add(3)
        self.say(tr("q3_done"))
        self.do(1, -STAM_COST["q3"], 1, -COST_SIM)

    def act_q4(self):
        self.done.add(4)
        self.say(tr("q4_done"))
        self.do(1, -STAM_COST["q4"], 2)
        self.flush_allowance()

    def act_q5(self):
        self.done.add(5)
        if self.loc == "dorm":
            self.power_use()
        self.say(tr("q5_done"))
        self.do(1, -STAM_COST["q5"], 2, -COST_PERMIT)

    # ---------- regular actions ----------
    def act_study(self, hours, mult, where):
        self.open_quiz_subjects(hours, mult, where)

    def finish_study(self, hours, mult, where, n_right, n_total, course):
        """The quiz is over: the hours of study pass (the 3D app plays the studying scene now - after the questions,
        while the clock runs)."""
        frac = n_right / n_total if n_total else 1.0

        def study():
            if self.loc == "dorm":                             # (at your desk: the lamp is on)
                self.power_use()
            gain = hours * mult * STUDY_PER_HOUR * (0.5 + 0.5 * frac) * self.eff()
            self.add_study(gain, course)
            warn = tr("warn_eff") if self.eff() < 1 else ""
            base = tr("study_say", where=where, h=hours, g=f"{gain:.1f}", c=self.course_name(course), warn=warn)
            self.say(base + " " + tr("quiz_score", c=n_right, n=n_total))
            if self.loc == "library" and slot_key(self.hour) in ("evening", "night"):
                self.lib_night_hours += hours
            self.do(hours, -STAM_COST["study"] / 2 * hours, 3 * hours)
        self.scene("study", study)

    def open_quiz_subjects(self, hours, mult, where, rounds=QUIZ_ROUNDS):
        def pick():                                    # (your courses only: the points go to the one you study)
            need = self.need()
            btns = [(tr("quiz_pick_btn", c=self.course_name(c), s=f"{self.cstudy.get(c, 0.0):.0f}", n=round(need)),
                     (lambda k=c: start(k)), True) for c in self.desk_courses() if c in QUIZ_BANKS]
            btns.append((tr("btn_cancel"), self.close, True))
            self.modal = dict(title=tr("quiz_pick_title"), lines=[tr("quiz_pick_hint")], buttons=btns,
                               cols=2, esc=True)

        chosen = []

        def start(key):
            chosen[:] = [key]
            bank = QUIZ_BANKS[key][1]
            qs = random.sample(bank, min(rounds, len(bank)))
            ask(self.course_name(key), qs, 0, 0)

        def ask(name, qs, i, n_right):
            q, correct, wrongs, hint = qs[i]
            opts = wrongs + [correct]
            random.shuffle(opts)
            self.cheat_armed, self.keybuf = False, ""

            def answer(choice, cheated=False):
                ok = cheated or choice == correct
                reveal(name, qs, i, n_right + (1 if ok else 0), q, hint, opts,
                       correct, correct if cheated else choice, ok, cheated)

            def arm_cheat():
                self.cheat_armed, self.keybuf = True, ""
                self.say(tr("cheat_armed_say"))
                if self.modal:
                    self.modal["corner_btn"] = (tr("cheat_btn_on"), lambda: None, False)

            btns = [(opt, (lambda o=opt: answer(o)), True) for opt in opts]
            btns.append((tr("btn_cancel"), self.close, True))
            lines = [tr("quiz_progress", i=i + 1, n=len(qs)), q] + ([hint] if hint else [])
            self.modal = dict(title=name, lines=lines, buttons=btns, cols=1, esc=True,
                               cheat=lambda: answer(correct, True),
                               corner_btn=(tr("cheat_btn"), arm_cheat, True))

        def reveal(name, qs, i, n_right, q, hint, opts, correct, picked, ok, cheated):
            is_last = i + 1 >= len(qs)

            def nxt():
                if is_last:
                    self.modal = None
                    self.finish_study(hours, mult, where, n_right, len(qs), chosen[0])
                else:
                    ask(name, qs, i + 1, n_right)

            colors = {}
            for j, opt in enumerate(opts):
                if opt == correct:
                    colors[j] = QUIZ_COL_RIGHT
                elif opt == picked:
                    colors[j] = QUIZ_COL_WRONG
            btns = [(opt, (lambda: None), False) for opt in opts]
            btns.append((tr("btn_continue") if is_last else tr("btn_next"), nxt, True))
            extra = tr("quiz_cheat", a=correct) if cheated else (tr("quiz_right") if ok else tr("quiz_wrong", a=correct))
            lines = [tr("quiz_progress", i=i + 1, n=len(qs)), q, extra] + ([hint] if hint else [])
            self.modal = dict(title=name, lines=lines, buttons=btns, cols=1, esc=False, btn_colors=colors)

        pick()

    def quiz_key(self, ch):
        """After clicking the corner cheat-code button, typing 2203 reveals + auto-answers the question."""
        if not self.cheat_armed or not (self.modal and self.modal.get("cheat")):
            return
        self.keybuf = (self.keybuf + ch)[-len(QUIZ_CHEAT_CODE):]
        if self.keybuf == QUIZ_CHEAT_CODE:
            self.modal["cheat"]()
            self.keybuf, self.cheat_armed = "", False

    def act_class(self, c):
        """A class of your timetable (you take your seat in time): you stay until it ends."""
        ok, why = self.class_ready(c)
        if not ok:                                     # (the clock moved on since the button was drawn)
            return self.tip(why)
        _st, a, b = self.class_state(c)
        gain = CLASS_GAIN * self.eff()
        self.add_study(gain, c)
        self.cattend[c] = self.cattend.get(c, 0) + 1   # (+1 at its next exam, up to CLASS_BONUS)
        if self.loc == "delta":
            self.delta_classes += 1
        self.say(tr("class_say", c=self.course_name(c), a=fmt(a), b=fmt(b), g=f"{gain:.1f}"))
        self.do(b - self.hour, -STAM_COST["class"], 2)

    def run_pe(self, metres):
        """Running (the run key) in PE class: PE_RUN_M metres of it on the Sports Field (its track, the pitch) attend
        the class - like any sport there or in the Gymnasium (act_sport)."""
        if "pe" not in self.courses or self.over:
            return
        pos = getattr(self, "walk_pos", None)
        if self.pe_now():
            if pos is None or on_track(pos[0], pos[1]):
                self.pe_run += metres
                if self.pe_run >= PE_RUN_M:
                    self.pe_attend()
            elif self.pe_where_day != self.day:        # (once a day: running here does not count)
                self.pe_where_day = self.day
                self.tip(tr("pe_where"), 5.0)
        elif self.pe_hint_day != self.day:             # (once a day: running only counts in PE class)
            self.pe_hint_day = self.day
            self.tip(tr("pe_off", w=when_text("pe")), 5.0)

    # (act_game - the Blue Magpie game on your computer - is in sim_arcade.py)

    def act_job(self, loc):
        name, hrs, pay, st, sr, _ = JOBS[loc]
        self.job_today = True
        self.say(tr("job_say", name=name, pay=pay))
        self.do(hrs, -st, sr, pay)

    def act_eat(self, loc):
        name, cost, gain, relief, hrs = FOODS[loc]
        self.meals += 1
        if loc in CONVENIENCE:
            self.seven_meals += 1
        if self.meals > 3:
            gain *= 0.4
            self.say(tr("eat_full"))
        self.say(tr("eat_say", name=name, cost=cost, gain=f"{gain:.0f}"))
        self.do(hrs, gain, -relief, -cost)

    def act_lake(self):
        self.say(tr("lake_say", lake=self.lake_name()))
        self.do(1, 3, -15)

    def lake_name(self):
        """The lake you are by (the 3D app knows which bench you sit on: Cheng Kung Lake or Kun Ming Lake)."""
        return lname("lake")

    def act_bigcity(self):
        self.say(tr("big_say"))
        self.do(2.5, -STAM_COST["big"], -35, -300)

    def act_easycard(self):
        self.easycard = True
        self.say(tr("easy_bought", c=EASYCARD_PRICE))
        self.do(0.1, 0, 0, -EASYCARD_PRICE)

    def act_accard(self):
        self.accard = True
        self.ac_balance += COST_AC
        self.tip(tr("ac_bought", c=COST_AC, r=AC_DAY_COST), 5.0)            # (tip() also writes the log)
        self.do(0.1, 0, 0, -COST_AC)

    def act_ac_topup(self):
        self.ac_balance += AC_TOPUP
        self.tip(tr("ac_topped", c=AC_TOPUP, b=self.ac_balance), 4.0)
        self.do(0.1, 0, 0, -AC_TOPUP)

    def power_ok(self):
        """Is there power in your dorm room now (today already paid, or enough on the AC card to pay for today)?"""
        return self.accard and (self.ac_day == self.day or self.ac_balance >= AC_DAY_COST)

    def power_use(self):
        """You use the desk lamp / computer of your dorm room: the first time today, a day of power comes off the card."""
        if self.ac_day == self.day:
            return
        self.ac_day = self.day
        self.ac_balance = max(0, self.ac_balance - AC_DAY_COST)
        self.say(tr("ac_day", c=AC_DAY_COST, b=self.ac_balance))
        days = self.ac_balance // AC_DAY_COST
        if days == 0:
            msg = tr("ac_out", b=self.ac_balance)
        elif days <= 3:
            msg = tr("ac_low", b=self.ac_balance, n=days)
        else:
            return
        self.tip(msg, 5.0)

    def sport_over(self, tag, text, hours, stam, relief):
        """A sport of today is over (a game of data.SPORTS, the penalties, the free throws): `text` says so on the screen,
        with the stress it takes away - it always does, even when you overdo it and pass out (do); in PE class it
        attends the class."""
        self.sports_today.add(tag)
        x = round(min(relief, self.stress))
        self.tip(text + (tr("sport_relief", x=x) if x > 0 else ""), 6.0)
        self.pe_attend()                               # (only when PE class is on)
        self.do(hours, -stam, -relief, sport=True)

    def act_sport(self, tag):
        """A sport (data.SPORTS) in the Gymnasium or on the Sports Field: an hour of it - tiring, but relaxing."""
        _pl, _fl, hrs, st, sr = SPORTS[tag]
        self.sport_over(tag, tr("say_" + tag), hrs, -st, -sr)

    def act_medicine(self):
        self.sick_days = 0
        self.say(tr("med_say"))
        self.do(0.25, 0, 0, -60)

    # ---------- action list for the current location ----------
    def act_loc(self):
        """Where the actions come from: the building you are in (the 3D app narrows this down)."""
        return self.loc

    def actions(self):
        """The menu panel's list: what you can do here - in a building with shops (data.SHOPS), at all of them (the 3D
        app's act_loc narrows that down to the counter nearest to you)."""
        loc = self.act_loc()
        acts = [a for k in (loc,) + SHOPS_IN.get(loc, ()) for a in self.actions_ex(k)]
        return [a[:4] for a in acts if a[4] != "wait"] + [a[:4] for a in acts if a[4] == "wait"][:1]   # (one "Wait")

    def shut_why(self, place):
        """Why the counters of `place` are shut now ('' when they are open): its opening hours, or a typhoon (the
        canteens and McDonald's close for the day: data.TYPHOON_SHUT)."""
        if self.typhoon and place in TYPHOON_SHUT:
            return tr("w_food_closed")
        if open_state(place, self.hour) is False:
            return tr("w_closed", t=hours_text(place))
        return ""

    # ---------- too tired? ----------
    def stam_cost(self, tag, loc=None):
        """The stamina an action of the list takes (config.STAM_COST, a job's, a club meeting's; 0: none to speak of)."""
        if tag == "job" and loc in JOBS:
            return JOBS[loc][3]
        if tag in SPORTS:
            return max(0, -SPORTS[tag][3])
        if tag == "field_pen":
            return PEN_STAM
        if tag == "gym_ft":
            return FT_STAM
        for c in CLUBS.values():
            if tag == c["tag"]:
                return max(0, -c["stam"])
        return STAM_COST.get(tag, 0)

    def act_wrap(self, tag, fn, loc=None):
        """How an action of the list is run: first a warning when it would use up the last of your stamina.  (The 3D
        app puts the scene of the action inside: place.LocationMixin.act_wrap.)"""
        return self.tired_wrap(self.stam_cost(tag, loc), fn, tag in SPORT_TAGS)

    def tired_wrap(self, cost, fn, sport=False):
        """fn, but asking first ("Too tired?") when it takes `cost` stamina and you do not have that much left."""
        if not cost:
            return fn

        def go():
            need = cost * (1.5 if self.sick else 1.0)              # (sick: everything tires you more - add_stamina)
            if self.stamina - need <= 0 and not self.over:
                return self.ask_tired(need, fn, sport)
            fn()
        return go

    def ask_tired(self, need, fn, sport=False):
        def yes():
            self.modal = None
            fn()
        self.modal = dict(title=tr("tired_title"), lines=[tr("tired_l1", s=int(self.stamina), c=int(round(need))),
                                                          tr("tired_sport") if sport else tr("tired_l2", x=FAINT_STRESS)],
                          buttons=[(tr("tired_yes"), yes, True), (tr("btn_cancel"), self.close, True)], esc=True,
                          kind="tired")

    def actions_ex(self, loc=None):
        """(label, function, usable, why-not, tag) for everything you can do at `loc` (default: where you are)."""
        L_, loc, hh = [], (loc or self.act_loc()), self.hour % 24
        d, m = self.done, self.money

        def add(label, fn, ok=True, why="", tag=""):
            L_.append((label, self.act_wrap(tag, fn, loc) if ok else fn, ok, why, tag))

        def opened(key):
            return open_state(key, hh) is not False

        def closed_msg(key):
            return "" if opened(key) else tr("w_closed", t=hours_text(key))

        def power():
            """(usable, why not) of something that runs on the power of your dorm room - the desk lamp and the computer
            need it, the bed does not (other places have their own power)."""
            if loc != "dorm" or self.power_ok():
                return True, ""
            if not self.accard:
                return False, tr("w_ac_need", c=COST_AC)
            return False, tr("w_ac_empty", b=self.ac_balance, c=AC_DAY_COST)
        # quests
        if loc in ("dorm", "library") and 1 not in d:
            ok, why = power()
            add(tr("a_q1"), self.open_courses, ok, why, tag="q1")
        if loc == "nia" and 2 not in d:
            add(tr("a_q2", c=f"{COST_ARC:,}"), self.act_q2, 1 in d and m >= COST_ARC and opened("nia"),
                closed_msg("nia") or tr("w_q2", c=f"{COST_ARC:,}"), "q2")
        if loc == "chunghwa" and 3 not in d:
            add(tr("a_q3", c=COST_SIM), self.act_q3, 2 in d and m >= COST_SIM and opened("chunghwa"),
                closed_msg("chunghwa") or tr("w_q3", c=COST_SIM), "q3")
        if loc in ("library", "postbank") and 4 not in d:
            bk = "postbank" if loc == "postbank" else "bank_library"
            add(tr("a_q4"), self.act_q4, {2, 3} <= d and opened(bk), closed_msg(bk) or tr("w_q4"), "q4")
        if loc in ("dorm", "library") and 5 not in d:
            ok, why = power()
            add(tr("a_q5", c=COST_PERMIT), self.act_q5, ok and {1, 2} <= d and m >= COST_PERMIT,
                tr("w_q5", c=COST_PERMIT) if ok else why, "q5")
        # by location
        no_course = "" if self.desk_courses() else tr("w_no_courses")      # (studying needs your courses: Quest 1)
        if loc == "dorm":
            add(tr("a_sleep"), lambda: self.ask_sleep(lambda: self.scene("sleep", self.new_day)), tag="sleep")
            ok, why = power()
            add(tr("a_study_room"), lambda: self.act_study(2, 0.7, tr("where_room")), ok and not no_course,
                why or no_course, tag="study")
            add(tr("a_game"), self.act_game, ok, why, tag="game")
            add(tr("a_mirror"), lambda: self.open_mirror("dorm"), tag="mirror")
        if loc == "service1":
            if not self.accard:
                add(tr("a_ac", c=COST_AC), self.act_accard, m >= COST_AC, tr("w_money"), "ac")
            else:
                add(tr("a_ac_top", c=AC_TOPUP, b=self.ac_balance), self.act_ac_topup, m >= AC_TOPUP, tr("w_money"), "actop")
        if loc == "library":
            add(tr("a_study_lib"), lambda: self.act_study(2, 1.0, tr("where_lib")), 8 <= hh < 23 and not no_course,
                no_course or tr("w_lib"), "study")
        if loc in ("general", "delta", "cs"):
            here = [c for c in self.courses if COURSES[c][2] == loc]           # (each course meets in its own building)
            now = [c for c in here if self.class_state(c)[0] == "open"]        # (at most one: no two share an hour)
            for c in now or here:                                              # (its timetable: sim_timetable.py)
                ok, why = self.class_ready(c)
                add(self.class_label(c), (lambda c=c: self.act_class(c)), ok, why, "class")
            if not here:
                where = ", ".join(f"{COURSES[c][1]} - {lname(COURSES[c][2])}" for c in self.desk_courses())
                add(tr("a_class_none"), lambda: None, False,
                    tr("w_class_here", w=where) if where else tr("w_no_courses"), "class")
        if loc in JOBS:                                          # (every place that sells food)
            name, hrs, pay, st, sr, (a, b) = JOBS[loc]
            storm = self.typhoon and loc in TYPHOON_SHUT
            why = (tr("w_job_permit") if 5 not in d else tr("w_food_closed") if storm else
                   tr("w_job_done") if self.job_today else tr("w_job_hours", a=f"{a:02d}", b=f"{b:02d}"))
            add(tr("a_job", name=name, h=hrs, pay=pay, s=st), lambda: self.act_job(loc),
                5 in d and not storm and not self.job_today and a <= hh < b, why, "job")
        if loc in FOODS:
            name, cost, gain, relief, hrs = FOODS[loc]
            closed = self.typhoon and loc in TYPHOON_SHUT
            add(tr("a_food", name=name, cost=cost, h=f"{hrs:g}", g=gain), lambda: self.act_eat(loc),
                m >= cost and not closed and opened(loc),
                tr("w_food_closed") if closed else closed_msg(loc) or tr("w_money"), "eat")
        if loc == "lake":
            add(tr("a_lake"), self.act_lake, tag="lake")
        if loc == "bigcity":
            add(tr("a_big", s=STAM_COST["big"]), self.act_bigcity, m >= 300 and opened("bigcity"),
                closed_msg("bigcity") or tr("w_money"), "big")
        if loc == "salon":
            add(tr("a_salon", c=CUT_COST, d=DYE_COST), lambda: self.open_mirror("salon"), opened("salon"), closed_msg("salon"), "salon")
        if loc == "uniqlo":
            add(tr("a_uniqlo"), lambda: self.open_mirror("uniqlo"), opened("uniqlo"), closed_msg("uniqlo"), "uniqlo")
        if loc in CONVENIENCE:                                   # (the only places that sell the Easy Card)
            add(tr("a_easy", c=EASYCARD_PRICE), self.act_easycard,
                not self.easycard and m >= EASYCARD_PRICE and opened(loc),
                tr("w_easy_have") if self.easycard else closed_msg(loc) or tr("w_money"), "easy")
        if loc == "church":
            g = FOODS["shuimu"][2]
            close = OPEN_HOURS["church"][1]
            in_time = hh + CHURCH_HOURS <= close                 # (the sermon ends before the Church - and the buses - close)
            why = (closed_msg("church") or (tr("w_church") if self.church_today else
                   tr("w_church_late", h=CHURCH_HOURS, t=f"{close - CHURCH_HOURS:02d}:00", c=f"{close:02d}:00")))
            add(tr("a_church", h=CHURCH_HOURS, d=CHURCH_DRAIN), self.act_sermon,
                opened("church") and not self.church_today and in_time, why, "church")
            why_food = tr("w_churchfood_done") if self.church_food_today else tr("w_churchfood_need")
            add(tr("a_churchfood", g=g), self.act_church_food, self.church_today and not self.church_food_today,
                why_food, "churchfood")
        if loc == "gate":
            add(tr("a_med"), self.act_medicine, self.sick and m >= 60,
                tr("w_healthy") if not self.sick else tr("w_money"), "med")
        if loc == "club":
            full = len(self.clubs) >= CLUB_MAX
            add(tr("a_club_join", n=len(self.clubs), m=CLUB_MAX), self.open_clubs, not full,
                tr("w_club_full", m=CLUB_MAX) if full else "", "clubjoin")
            for ck in self.clubs:
                ok, why = self.club_ready(ck)
                add(tr("a_club_meet", name=CLUBS[ck]["name"], h=CLUBS[ck]["hours"]), (lambda k=ck: self.act_club(k)), ok, why,
                    CLUBS[ck]["tag"])
        if loc in ("gym", "grass"):                              # the sports: one on each floor of the Gymnasium, two on
            pe = self.pe_now()                                   # the Sports Field; each once a day - but in a PE class
            pe_open = bool(pe) and not self.pe_log.get(f"{self.day}:{pe[0]}")        # you have not attended yet: always
            for tg, (pl, fl, hrs, st, sr) in SPORTS.items():
                if pl != loc:
                    continue
                again = tg in self.sports_today and not pe_open
                here = fl is None or self.floor == fl
                storm = loc == "grass" and self.typhoon
                why = (closed_msg(loc) or (tr("w_field_typhoon") if storm else "") or (tr("w_gym_done") if again else "")
                       or ("" if here else tr("w_gym_floor", f=tr(f"gym_fl{fl}"))))
                add(tr("a_" + tg, h=hrs, s=-st, x=-sr) + (tr("a_sport_pe") if pe_open else ""), (lambda t=tg: self.act_sport(t)),
                    opened(loc) and not again and here and not storm, why, tg)
            if loc == "grass":                                   # penalties at the north goal (nthu/penalty.py)
                again = "field_pen" in self.sports_today and not pe_open
                why = (closed_msg(loc) or (tr("w_field_typhoon") if self.typhoon else "") or (tr("w_gym_done") if again else ""))
                x = f"{self.pen_relief(0):.0f} to -{self.pen_relief(PEN_KICKS):.0f}"
                add(tr("a_field_pen", n=PEN_KICKS, h=PEN_HOURS, s=PEN_STAM, x=x) + (tr("a_sport_pe") if pe_open else ""),
                    self.act_penalty, opened(loc) and not again and not self.typhoon, why, "field_pen")
            if loc == "gym":                                     # free throws in the basketball hall (nthu/freethrow.py)
                again = "gym_ft" in self.sports_today and not pe_open
                here = self.floor == BB_FLOOR
                why = (closed_msg(loc) or (tr("w_gym_done") if again else "")
                       or ("" if here else tr("w_gym_floor", f=tr(f"gym_fl{BB_FLOOR}"))))
                x = f"{self.ft_relief(0):.0f} to -{self.ft_relief(FT_SHOTS):.0f}"
                add(tr("a_gym_ft", n=FT_SHOTS, h=FT_HOURS, s=FT_STAM, x=x) + (tr("a_sport_pe") if pe_open else ""),
                    self.act_freethrow, opened(loc) and not again and here, why, "gym_ft")
        if loc == "hospital":
            add(tr("a_doctor", c=DOCTOR_COST), self.act_doctor, self.sick and m >= DOCTOR_COST,
                tr("w_healthy") if not self.sick else tr("w_money"), "doctor")
            add(tr("a_counsel", c=COUNSEL_COST), self.act_counsel, not self.counsel_today and m >= COUNSEL_COST,
                tr("w_counsel") if self.counsel_today else tr("w_money"), "counsel")
        add(tr("a_wait"), lambda: self.do(1, -0.5, 0), tag="wait")
        return L_

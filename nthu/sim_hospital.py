"""Game rules for the hospital: at stress 100 you collapse and spend days in the hospital (and pay for it); a Ubike
that runs you over sends you there for a few days."""

import random

from .config import (
    ALLOWANCE, ALLOWANCE_DAYS, BIKE_HOSPITAL_COST, BIKE_HOSPITAL_DAYS, COUNSEL_COST, DOCTOR_COST, EXAM_DAYS,
    HOSPITAL_COST, HOSPITAL_DAYS, HOSPITAL_STRESS_AFTER, HOSPITAL_WAKE_HOUR, TOTAL_DAYS,
)
from .i18n import tr
from .social import FRIENDS


class HospitalMixin:
    def hospital_reset(self):
        self.collapse_pending = False                  # stress hit 100: the breakdown starts as soon as nothing else is going on
        self.in_hospital = False
        self.stress_warned = False
        self.counsel_today = False
        self.exam_hosp = False
        self.visitors = []
        self.notices = []                              # announcements waiting for a quiet moment: (title, lines)
        self.burnout_count = 0                         # how many times stress hit 100 and you collapsed
        self.accident_pending = False                  # a Ubike ran you over: the ambulance comes once you lie still
        self.stay = (HOSPITAL_DAYS, "stress")          # (days, why) of the current / last hospital stay

    def queue_notice(self, title, lines):
        self.notices.append((title, lines))

    def idle_events(self):
        """Called when nothing else is going on (no dialog, no trip, no scene): breakdown first, then queued notices."""
        if self.over or self.modal:
            return
        if self.accident_pending:
            return self.start_accident()
        if self.collapse_pending:
            if self.stress >= 100:
                return self.start_collapse()
            self.collapse_pending = False                  # stress has dropped again in the meantime: no breakdown
        if self.notices:
            title, lines = self.notices.pop(0)
            self.info(title, lines, tr("btn_continue"))

    # ---------- the breakdown ----------
    def start_collapse(self):
        self.collapse_pending = False
        self.in_hospital = True                        # (no second breakdown while this one is being dealt with)
        self.burnout_count += 1
        self.modal = dict(title=tr("collapse_title"),
                          lines=[tr("collapse_l1"), tr("collapse_l2", d=HOSPITAL_DAYS, c=f"{HOSPITAL_COST:,}"), tr("collapse_l3")],
                          buttons=[(tr("collapse_btn"), self.admit, True)])

    def admit(self):
        self.modal = None
        self.on_admit(self.hospital_stay)

    # ---------- run over by a Ubike ----------
    def start_accident(self):
        self.accident_pending = False
        self.collapse_pending = False
        self.in_hospital = True
        self.modal = dict(title=tr("acc_title"),
                          lines=[tr("acc_l1"), tr("collapse_l2", d=BIKE_HOSPITAL_DAYS, c=f"{BIKE_HOSPITAL_COST:,}"), tr("dead_tip")],
                          buttons=[(tr("collapse_btn"), self.admit_accident, True)])

    def admit_accident(self):
        self.modal = None
        self.on_admit(lambda: self.hospital_stay(BIKE_HOSPITAL_DAYS, BIKE_HOSPITAL_COST, "bike"))

    def on_admit(self, stay):
        """The 3D app brings you to the hospital and plays the bed scene around this."""
        stay()

    def hospital_stay(self, days=HOSPITAL_DAYS, cost=HOSPITAL_COST, why="stress"):
        """Days in bed: the money is gone, the calendar moves on (allowance, exams) and your body recovers."""
        self.stay = (days, why)
        self.money -= cost
        self.say(tr("hosp_bill", c=f"{cost:,}", d=days))
        if 2 not in self.done:
            self.arc_deadline += days
            self.say(tr("hosp_extend", d=days))
        self.sick_days = 0
        self.stress = min(self.stress, 45.0)           # the doctors calm you down first
        self.visitors = []
        exam = False
        for _ in range(days):
            self.day += 1
            self.hour = HOSPITAL_WAKE_HOUR                 # (a deportation, an exam or the results in bed: that morning,
            if self.day >= self.arc_deadline and 2 not in self.done:   #  not the hour you collapsed at)
                self.in_hospital = False
                return self.deport()
            if self.day in ALLOWANCE_DAYS:
                self.pending += ALLOWANCE
                if 4 not in self.done:
                    self.say(tr("allow_nobank"))
            self.flush_allowance()
            self.hospital_visit()
            if self.day in EXAM_DAYS:
                exam, self.exam_hosp = True, True
                self.run_exam(then=self.show_discharge)
                self.exam_hosp = False
            if self.day >= TOTAL_DAYS:
                if self.day not in EXAM_DAYS:              # the semester ends while you are in bed: the results
                    self.in_hospital = False               # (with an exam that day, after_exam shows them)
                    return self.finish()
                break
        self.in_hospital = False
        self.collapse_pending = False
        if self.day >= TOTAL_DAYS:
            return
        self.hour = HOSPITAL_WAKE_HOUR
        self.stamina, self.stress = 100.0, HOSPITAL_STRESS_AFTER
        self.daily_reset()
        self.check_broke()                             # (the bill: "ask a friend for a loan" now, not after your next action)
        if not exam:
            self.show_discharge()

    def hospital_visit(self):
        """Friends you are close to drop by."""
        cands = [fid for fid in FRIENDS if self.friend_level(fid) >= 2]
        if cands and random.random() < 0.5:
            fid = random.choice(cands)
            name = FRIENDS[fid]["name"]
            if name not in self.visitors:
                self.visitors.append(name)
            self.met.add(fid)
            self.add_friend_pts(fid, 3)
            self.stress = max(0.0, self.stress - 3)

    def show_discharge(self):
        days, why = self.stay
        lines = [tr("disch_l1", n=days, d=self.day, s=int(self.stress))]
        if self.visitors:
            lines.append(tr("disch_l2", names=", ".join(self.visitors)))
        lines.append(tr("disch_l3_bike" if why == "bike" else "disch_l3"))
        self.info(tr("disch_title"), lines, tr("btn_continue"))

    # ---------- the clinic ----------
    def act_doctor(self):
        self.sick_days = 0
        self.say(tr("doctor_say"))
        self.do(1, 0, -3, -DOCTOR_COST)

    def act_counsel(self):
        self.counsel_today = True
        self.say(tr("counsel_say"))
        self.do(1, 4, -25, -COUNSEL_COST)

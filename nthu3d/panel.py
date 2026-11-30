"""The menu panel on the right, opened with M (port of UiMixin.draw_panel).

Day, settings and friends buttons, time and weather, where you are, the Easy Card, stamina / stress bars, money,
study points of every course, the next exam, the 6 quests, the actions of the place you are at (buttons) and the log.  Built once; each
frame only the texts that changed are re-made.
"""

from ursina import Button, Entity, Text, camera

from nthu.config import AC_DAY_COST, EXAM_DAYS, POPULAR_COUNT, POPULAR_LEVEL, TOTAL_DAYS
from nthu.data import COURSES, QUEST_NAMES, WEATHER
from nthu.helpers import day_text, fmt, qname, slot_name
from nthu.i18n import tr

from .ui import FL, FM, FS, FXL, PANEL_W, PX, _c, en
from .util import hexrgb

N_ACT = 12
PBTN_S = 0.82                                                    # the size of the words on its buttons


def _noop():
    pass


class PanelMixin:
    def make_panel(self):
        p = self.panel = Entity(parent=camera.ui, z=-0.2, enabled=False, ignore=True)
        self.panel_bg = Entity(parent=p, model="quad", color=_c((28, 30, 38)), ignore=True)
        self.panel_edge = Entity(parent=p, model="quad", color=_c((78, 84, 106)), z=-0.001, ignore=True)
        self.ptexts = {}
        self.pbars = {}
        for name in ("stam", "stress"):
            self.pbars[name] = (Entity(parent=p, model="quad", color=_c((55, 58, 70)), z=-0.002, ignore=True),
                                Entity(parent=p, model="quad", z=-0.003, ignore=True))
        self.pdot = Entity(parent=p, model="circle", z=-0.003, ignore=True)
        self.pbtn = {}
        for name, label, fn, h in (("gear", tr("ui_settings"), lambda: None if self.modal else self.open_settings(), 26),
                                   ("friends", tr("ui_friends"), lambda: self.toggle_friends(), 24),
                                   ("timetable", tr("tb_btn"), lambda: self.toggle_timetable(), 24)):
            self.pbtn[name] = self._pbutton(label, fn, 120, h)
        self.pact = [self._pbutton("", None, 365, 28) for _ in range(N_ACT)]
        self._panel_x = None

    def _pbutton(self, label, fn, w, h):
        """(A Button keeps the size it was made with: resizing one later stretches its text and corners.)"""
        b = Button(parent=self.panel, text=label or " ", scale=(w * PX, h * PX), color=_c((55, 75, 120)), text_size=PBTN_S,
                   radius=0.2, text_origin=(-0.5, 0))
        b.highlight_color = _c((80, 120, 205))
        b.on_click = fn or _noop
        b.enabled = False
        return b

    def ptext(self, key, text, x, y, col, scale=FS, origin=(-0.5, 0.5)):
        """A text of the panel at layout pixel (x, y) (x from the panel's left edge, y from the top)."""
        t = self.ptexts.get(key)
        if t is None:
            t = self.ptexts[key] = Text(parent=self.panel, text=text, origin=origin, scale=scale, z=-0.004)
            t.ignore = True
            t._st = None
        st = (text, x, y, col)
        if st != t._st:
            if t._st is None or t._st[0] != text:
                t.text = text
            t._st = st
            t.position = (self._px0 + x * PX, self.T - y * PX, -0.004)
            t.color = _c(col)
        if not t.enabled:
            t.enabled = True
        self._pt_used.add(key)
        return t

    def _place_btn(self, b, x, y, w, h, label, ok):
        b.position = (self._px0 + (x + w / 2) * PX, self.T - (y + h / 2) * PX, -0.005)
        if getattr(b, "_st", None) != (label, ok):
            if b.text != label:
                b.text = label
                b.text_origin = (-0.5, 0)
                b.text_size = PBTN_S * min(1.0, (w - 18) * PX / max(1e-6, self.text_w(label, PBTN_S)))   # (smaller, if too long)
            b._st = (label, ok)
            b.disabled = not ok
            b.color = _c((55, 75, 120) if ok else (45, 47, 55))
            if b.text_entity:
                b.text_entity.x = -0.5 + 10.0 / w
                b.text_entity.color = _c((240, 240, 245) if ok else (120, 122, 130))
        en(b, True)

    def update_panel(self):
        show = self.show_panel
        en(self.panel, show)
        if not show:
            return
        x0 = self.R - PANEL_W * PX
        if self._panel_x != (x0, self.T):
            self._panel_x = (x0, self.T)
            self.panel_bg.scale = (PANEL_W * PX, 1.0)
            self.panel_bg.position = (x0 + PANEL_W * PX / 2, 0.0, 0.0)
            self.panel_edge.scale = (2 * PX, 1.0)
            self.panel_edge.position = (x0, 0.0, -0.001)
        self._px0 = x0 + 8 * PX                                  # the pygame panel's x = PX: 8 px in from its edge
        self._pt_used = set()
        busy = bool(self.anim or self.act)
        self.ptext("day", day_text(self.shown_day()), 0, 4, (230, 235, 245), FXL)
        # (while a dialog is up only its own button works - it closes it: the Settings took the place of whatever was asked
        #  there, for good: the hospital's dialog, GAME OVER, the first look at yourself ...)
        up = self.modal.get("kind") if self.modal else None
        self._place_btn(self.pbtn["gear"], 245, 6, 120, 26, tr("ui_settings"), not busy and not self.modal)
        self._place_btn(self.pbtn["friends"], 245, 35, 120, 24, tr("ui_friends"), not busy and (not self.modal or up == "friends"))
        self._place_btn(self.pbtn["timetable"], 245, 62, 120, 24, tr("tb_btn"), not busy and (not self.modal or up == "timetable"))
        hour_d = (self.shown_t % 24) if self.act and self.shown_t is not None else self.hour
        self.ptext("time", f"{fmt(hour_d)} · {slot_name(hour_d)}", 0, 40, (255, 220, 120), FL)
        wname, wcol, wdesc = WEATHER[self.weather]
        self.pdot.position, self.pdot.scale = (self._px0 + 8 * PX, self.T - 76 * PX, -0.004), 14 * PX
        self.pdot.color = _c(hexrgb(wcol))
        self.ptext("weather", tr("ui_weather", w=wname), 22, 66, (225, 230, 240), FM)
        self.ptext("wdesc", wdesc, 22, 85, (150, 160, 175))
        where = self.where_line()
        self.ptext("where", where, 0, 102, (190, 215, 255), FM)
        self.ptext("easy", tr("easy_yes") if self.easycard else tr("easy_no"), 0, 119,
                   (120, 220, 150) if self.easycard else (210, 170, 120))
        ac_col = ((210, 170, 120) if not self.accard else (255, 110, 110) if not self.power_ok() else
                  (255, 190, 90) if self.ac_balance < 4 * AC_DAY_COST else (120, 220, 150))
        self.ptext("ac", tr("ac_yes", b=self.ac_balance) if self.accard else tr("ac_no"), 365, 119, ac_col, origin=(0.5, 0.5))
        self.pbar("stam", 134, self.dv("stamina"), (90, 200, 110), tr("ui_stam"))
        self.pbar("stress", 156, self.dv("stress"), (230, 80, 80) if self.burnout else (230, 170, 70), tr("ui_stress"))
        money = int(self.dv("money"))
        self.ptext("money", tr("ui_money", m=f"{money:,}"), 0, 178, (255, 235, 150) if money >= 0 else (255, 110, 110), FM)
        tags = ([tr("ui_sick")] if self.sick else []) + ([tr("ui_burnout")] if self.burnout else [])
        if tags:
            self.ptext("tags", " · ".join(tags), 200, 178, (255, 100, 100), FM)
        need = round(self.need())
        self.ptext("study", tr("ui_study", n=need), 0, 198, (200, 210, 225), FM)
        per = "   ".join(f"{COURSES[c][1]} {self.cstudy.get(c, 0.0):.0f}" for c in self.courses) or tr("w_no_courses")
        self.ptext("cstudy", per, 0, 216, (170, 215, 255) if self.courses else (150, 160, 175))
        if len(self.scores) < len(EXAM_DAYS):
            nd = sorted(EXAM_DAYS)[len(self.scores)]
            self.ptext("exam", tr("ui_exam", e=EXAM_DAYS[nd], d=nd, n=nd - self.day), 0, 232, (200, 210, 225), FM)
        else:                                                    # (after the Final: the days until the results)
            self.ptext("exam", tr("ui_sem_end", d=TOTAL_DAYS, n=TOTAL_DAYS - self.day), 0, 232, (200, 210, 225), FM)
        self.ptext("quests", tr("ui_quests"), 0, 254, (230, 235, 245), FL)
        social = tr("style_pop") if self.popular else tr("ui_social", l=POPULAR_LEVEL, n=self.popular_count(), m=POPULAR_COUNT)
        self.ptext("social", social, 365, 263, (255, 214, 90) if self.popular else (150, 170, 200), FS, (0.5, 0.5))
        risk = self.failing()
        for i, q in enumerate(QUEST_NAMES):
            done = q in self.done
            urgent = (q == 2 and not done and self.day >= self.arc_deadline - 5) or (q == 6 and bool(risk))
            extra = tr("ui_deadline", d=self.arc_deadline - 1) if q == 2 and not done else ""
            if q == 6 and risk and not done:                      # (a course whose exams average below C-)
                extra = tr("ui_q6_risk", c=", ".join(COURSES[c][1] for c in risk))
            col = (110, 220, 130) if done else ((255, 110, 110) if urgent else (210, 215, 225))
            self.ptext(f"q{i}", f"[{'x' if done else ' '}] {q}. {qname(q)}{extra}", 0, 278 + 16 * i, col)
        self.ptext("actions", tr("ui_actions"), 0, 380, (230, 235, 245), FL)
        y = 404
        if not self.inside and self.seated is None:                # walking about outdoors: say how to get in
            msg = tr("ui_bike_on") if self.biking else tr("ui_outhint")
            for i, l in enumerate(self.wrap(msg, 365 * PX, FS)[:2]):
                self.ptext(f"out{i}", l, 0, y + 15 * i, (150, 200, 160) if self.biking else (160, 170, 185))
            y += 34
        acts = self.actions() if not busy else []
        hint = ""
        for i, b in enumerate(self.pact):
            if i < len(acts):
                label, fn, ok, why = acts[i]
                usable = ok and not busy and not self.modal
                self._place_btn(b, 0, y, 365, 28, label, usable)
                b.on_click = fn if usable else _noop
                if not ok and why and b.hovered:
                    hint = why
                y += 31
            elif b.enabled:
                b.enabled = False
        if hint:
            for i, l in enumerate(self.wrap(hint, 365 * PX, FS)[:2]):
                self.ptext(f"hint{i}", l, 0, 600 + 15 * i, (255, 170, 90))
        logs = tuple(self.logs[-10:])
        if logs != getattr(self, "_plogs", None):                  # (wrapping is the slow part: only when it changes)
            self._plogs = logs
            self._plog_lines = [l for t in logs for l in self.wrap(t, 365 * PX, FS)][-5:]
        for i, l in enumerate(self._plog_lines):
            self.ptext(f"log{i}", l, 0, 634 + 16 * i, (170, 180, 195))
        for key, t in self.ptexts.items():
            if key not in self._pt_used and t.enabled:
                t.enabled = False

    def pbar(self, name, y, v, col, label):
        bg, fill = self.pbars[name]
        x = self._px0
        yy = self.T - (y + 7) * PX
        bg.scale, bg.position = (250 * PX, 14 * PX), (x + 125 * PX, yy, -0.002)
        fw = 250 * PX * max(0.0, min(100.0, v)) / 100.0
        fill.enabled = fw > 0
        fill.scale, fill.position = (max(fw, 1e-4), 14 * PX), (x + fw / 2, yy, -0.003)
        fill.color = _c(col)
        self.ptext(f"bar_{name}", f"{label} {int(v)}", 260, y - 2, (235, 235, 240), FM)

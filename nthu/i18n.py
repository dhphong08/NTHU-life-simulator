"""tr() looks a sentence up by key.

Sentences that name a key write it as {k_<action>} ({k_interact}, {k_jump} ...; {k_move} = the four walking keys):
tr() fills in the key the player has bound to that action now (set_keys(), called by the Settings).
Sentences that give a number of the calendar (the length of the semester, the exam days, the ARC deadline ...)
write it as {n_<name>} (NUMS below), so that they follow nthu/config.py.
"""

from .config import (ALLOWANCE, ALLOWANCE_DAYS, ARC_DEADLINE, BIKE_HOSPITAL_DAYS, CLASS_BONUS, CLASS_EARLY, CLASS_LATE,
                     course_need, CURVE_MAX, DEFAULT_KEYS, EXAM_BASE, EXAM_DAYS, EXAM_STUDY, EXAM_STUDY_MAX,
                     FIRST_WEEKDAY, FIVE_BONUS, HIT_NPC_COST, HIT_NPC_STRESS, HOSPITAL_DAYS, LOAN_DUE_DAYS, PASS_SCORE,
                     PE_RUN_M, TOTAL_DAYS)
from .data import COURSES, GRADES, LOC, TIMETABLE, WEEKDAYS
from .strings import S
from .strings_clothes import S_CLOTHES
from .strings_extra import S_EXTRA


S.update(S_CLOTHES)
S.update(S_EXTRA)                          # the sentences of the newer features live in strings_extra.py
KEYS = {}                                  # "k_<action>" -> how its key is written ("E", "Space", "Ctrl" ...)


def _and(xs):
    """[5, 15, 25] -> '5, 15 and 25'."""
    xs = [str(x) for x in xs]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def _days(n):
    return f"{n} day" + ("" if n == 1 else "s")


def _grade(score):
    """(letter, grade points) of a whole score (as helpers.grade, which cannot be imported here)."""
    return next((g, p) for t, g, p in GRADES if score >= t)


def _grade_table():
    """'A+ 90-100 (4.3)  ·  A 85-89 (4.0)  ·  ...  ·  X 0 (0.0)' from data.GRADES."""
    out, top = [], 100
    for t, g, p in GRADES:
        out.append(f"{g} {t}-{top} ({p:.1f})" if t < top else f"{g} {t} ({p:.1f})")
        top = t - 1
    return "  ·  ".join(out)


def _exam_example(target=round(course_need(min(EXAM_DAYS), 4)), pts=None, classes=2):
    """How to play > Grades: the exam score of a course, worked out (4 courses, not sick; 80 % of the target)."""
    pts = pts if pts is not None else round(target * 0.8, 1)
    raw = EXAM_BASE + EXAM_STUDY * min(EXAM_STUDY_MAX, pts / target) + min(CLASS_BONUS, classes)
    s = min(100, int(round(raw)))
    return (f"target {target}, {pts} study points, {classes} classes: {EXAM_BASE} + {EXAM_STUDY} × {pts}/{target} + "
            f"{classes} = {raw:g}, so {s} ({_grade(s)[0]})")


def _final_example(exams=(76, 70, 81), curve=3):
    """How to play > Grades: the final score of a course, worked out."""
    avg = sum(exams) / len(exams)
    s = min(100, int(round(avg + curve)))
    g, p = _grade(s)
    return f"({' + '.join(map(str, exams))}) / {len(exams)} = {avg:.1f}, + {curve} = {s}: {g}, {p:.1f} points"


def course_when(c, ends=True):
    """When course c meets (data.TIMETABLE): 'Mon, Wed, Fri 08:00-09:00' or 'Tue, Thu 08:00-09:00 · Mon 15:00-16:00';
    ends=False: the start only (but PE's 2 hours), 'Tue, Thu 08:00 + Mon 15:00'."""
    by = {}
    for d, a, b in TIMETABLE[c]:
        by.setdefault((a, b), []).append(d)
    out = []
    for (a, b), ds in sorted(by.items(), key=lambda kv: (-len(kv[1]), min(kv[1]), kv[0])):
        t = f"{a:02d}:00-{b:02d}:00" if (ends or b - a > 1) else f"{a:02d}:00"
        out.append(", ".join(WEEKDAYS[d] for d in sorted(ds)) + " " + t)
    return (" · " if ends else " + ").join(out)


def _course_hours():
    """How to play > Timetable: the hours of every course, a line per building (PE, outdoors, last)."""
    lines = []
    for bld in dict.fromkeys(COURSES[c][2] for c in COURSES):          # (the buildings in the order of data.COURSES)
        cs = [c for c in COURSES if COURSES[c][2] == bld]
        where = LOC[bld][0] if bld else "Outdoors"
        lines.append(f"– {where}: " + "  ·  ".join(f"{COURSES[c][0]} {course_when(c, False)}" for c in cs))
    return "\n".join(lines)


_EX = sorted(EXAM_DAYS)
_NEED = [(b - a) for a, b in zip([0] + _EX, _EX)]          # the days each exam covers (as Sim.need counts them)
_DAY_NAMES = dict(zip(WEEKDAYS, ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")))
_FIRST_CLASS = next(d for d in range(1, 8) if (d - 1 + FIRST_WEEKDAY) % 7 < 5)      # (the first Monday-to-Friday day)
NUMS = {"n_days": TOTAL_DAYS, "n_day1": _DAY_NAMES[WEEKDAYS[FIRST_WEEKDAY]], "n_first_class": _FIRST_CLASS,
        "n_first_class_wd": _DAY_NAMES[WEEKDAYS[(_FIRST_CLASS - 1 + FIRST_WEEKDAY) % 7]],
        "n_need_day4": f"{course_need(1, 4) * 4:g}", "n_need_day5": f"{course_need(1, 5) * 5:g}","n_mid1": _EX[0], "n_mid2": _EX[1], "n_final": _EX[-1], "n_exams": _and(_EX),
        "n_arc": ARC_DEADLINE, "n_allow": f"{ALLOWANCE:,}", "n_allow_days": _and(ALLOWANCE_DAYS),
        "n_hosp": _days(HOSPITAL_DAYS), "n_bike_hosp": _days(BIKE_HOSPITAL_DAYS), "n_loan": _days(LOAN_DUE_DAYS),
        "n_hit_s": HIT_NPC_STRESS, "n_hit_c": f"{HIT_NPC_COST:,}",
        "n_need": ", ".join(f"{EXAM_DAYS[d]}: {round(course_need(p, 4))}" for d, p in zip(_EX, _NEED)),
        "n_need5": ", ".join(f"{round(course_need(p, 5))}" for p in _NEED),
        "n_pass": PASS_SCORE, "n_class_bonus": CLASS_BONUS, "n_curve": CURVE_MAX, "n_pe_m": PE_RUN_M,
        "n_early": round(CLASS_EARLY * 60), "n_late": round(CLASS_LATE * 60), "n_tt": _course_hours(),
        "n_ex_base": EXAM_BASE, "n_ex_study": EXAM_STUDY, "n_ex_max": f"{EXAM_STUDY_MAX:.0%}", "n_five": FIVE_BONUS,
        "n_ex": _exam_example(), "n_final_ex": _final_example(), "n_grades": _grade_table()}
_NAMED = {"control": "Ctrl", "shift": "Shift", "alt": "Alt", "space": "Space", "tab": "Tab", "enter": "Enter",
          "backspace": "Backspace", "escape": "Esc", "up arrow": "Up", "down arrow": "Down", "left arrow": "Left",
          "right arrow": "Right", "page up": "PgUp", "page down": "PgDn", "delete": "Del", "insert": "Ins",
          "caps_lock": "Caps Lock", "num_lock": "Num Lock", "scroll_lock": "Scroll Lock", "print_screen": "PrtSc"}


def key_label(k):
    """How a key is written for the player: 'e' -> 'E', 'control' -> 'Ctrl', 'up arrow' -> 'Up', 'f5' -> 'F5'."""
    if k in _NAMED:
        return _NAMED[k]
    if len(k) == 1:
        return k.upper()
    return k.replace("_", " ").title()


def set_keys(bind):
    """Fill the {k_<action>} of the sentences from the key bindings {action: key}."""
    KEYS.clear()
    for a, k in bind.items():
        KEYS["k_" + a] = key_label(k)
    mv = [KEYS["k_" + a] for a in ("forward", "left", "back", "right")]
    KEYS["k_move"] = "".join(mv) if all(len(m) == 1 for m in mv) else "/".join(mv)     # "WASD" or "Up/Left/Down/Right"


def tr(key, **kw):
    s = S[key]
    if "{k_" in s or "{n_" in s:
        return s.format(**{**NUMS, **KEYS, **kw})
    return s.format(**kw) if kw else s


set_keys(DEFAULT_KEYS)

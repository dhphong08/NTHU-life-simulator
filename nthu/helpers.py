"""Small text / time helpers shared by the game logic and the UI."""

from .config import FIRST_WEEKDAY, TOTAL_DAYS
from .data import GRADES, LOC, OPEN_HOURS, QUEST_NAMES, SHOPS, SHOPS_IN, WEEKDAYS
from .i18n import tr


# ====================== HELPERS ======================
def lname(k):
    return LOC[k][0]


def shop_name(k):
    """The name of a place as said inside its building: a shop's without the building ("McDonald's", not
    "McDonald's (XCB)" - data.SHOPS); any other place's as lname."""
    return LOC[k][0].split(" (")[0] if k in SHOPS else LOC[k][0]


def qname(q):
    return QUEST_NAMES[q]


def fmt(h):
    """'07:59' - rounded to the minute as a whole (07:59:40 is '08:00', not '07:00')."""
    m = int(round(h * 60)) % (24 * 60)
    return f"{m // 60:02d}:{m % 60:02d}"


def weekday(day):
    """0 = Monday ... 6 = Sunday (day 1 of the semester is a FIRST_WEEKDAY: a Saturday)."""
    return (day - 1 + FIRST_WEEKDAY) % 7


def week_of(day):
    """The week of the semester: week 1 is the first one with classes (the weekend before it counts as week 1 too)."""
    return max(1, (day - 1 + FIRST_WEEKDAY) // 7)


def day_text(day):
    """'Day 3/30 · Wed'."""
    return tr("ui_day", d=day, t=TOTAL_DAYS, w=WEEKDAYS[weekday(day)])


def slot_key(h):
    h %= 24
    if 5 <= h < 11:
        return "morning"
    if 11 <= h < 14:
        return "noon"
    if 14 <= h < 19:
        return "afternoon"
    if h >= 19:
        return "evening"
    return "night"


def slot_name(h):
    return tr("slot_" + slot_key(h))


def grade(score):
    """A course score (0-100) -> (letter, grade points on the 4.3 scale), as NTHU gives them (data.GRADES)."""
    score = int(round(score))
    for t, g, p in GRADES:
        if score >= t:
            return g, p
    return GRADES[-1][1:]


def letter(score):
    return grade(score)[0]


def ending_text(gpa, failed, n):
    """The last words of the semester: by the GPA, and by how many of the n courses you failed."""
    if failed:
        return tr("end_F") if failed * 2 >= n else tr("end_D")
    return tr("end_A") if gpa >= 3.7 else tr("end_B")


def open_state(key, hour):
    """None if the place has no opening hours, otherwise True/False (hour = in-game hour, may be >= 24)."""
    if key not in OPEN_HOURS:
        return None
    a, b = OPEN_HOURS[key]
    return a <= hour % 24 < b


def door_state(key, hour):
    """The door of building `key`, as open_state: open while the place or any shop inside it (data.SHOPS_IN) is -
    XCB's stays open all night for its 7-Eleven."""
    states = [open_state(k, hour) for k in (key,) + SHOPS_IN.get(key, ())]
    if all(s is None for s in states):
        return None
    return any(s is not False for s in states)


def hours_text(key):
    a, b = OPEN_HOURS[key]
    return tr("open24") if (a, b) == (0, 24) else tr("open_hours", a=f"{a:02d}", b=f"{b:02d}")

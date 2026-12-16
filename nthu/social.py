"""Friends, teachers and clubs: who they are, where they hang out and what the friend levels are worth."""

import zlib

from .config import ABSENT_PCT, FRIEND_PTS, GROUP_BONUS
from .data import SHOPS
from .helpers import open_state


# id -> look + daily routine.  sched = [(from, to, places)]: in that part of the day the person is at one of the places
# (picked by a fixed dice roll per day, so it is the same every time you look), or is not around at all.
FRIENDS = {
    "mei": dict(name="Mei", role="student", shirt="#e07fb0", pants="#2f3a5a", hair="#111111",
                bio="Taiwanese CS student. Always at the library with a bubble tea.",
                sched=[(8, 12, ("library", "cs")), (12, 14, ("xcb", "shuimu")), (14, 18, ("library", "general")),
                       (18, 21, ("fengyun", "lake"))]),
    "kenji": dict(name="Kenji", role="student", shirt="#4f86e0", pants="#3b3b3b", hair="#1c1c28",
                  bio="Exchange student from Japan, loves basketball and ramen.",
                  sched=[(8, 12, ("delta", "general")), (12, 14, ("fengyun", "mcd")), (14, 19, ("lake", "club")),
                         (19, 22, ("sukiya", "gym"))]),
    "linh": dict(name="Linh", role="student", shirt="#59b36b", pants="#38506b", hair="#2b2118",
                 bio="Vietnamese student who knows every shortcut on campus.",
                 sched=[(9, 12, ("library", "general")), (12, 14, ("shuimu", "xcb")), (14, 18, ("lake", "library")),
                        (18, 21, ("seven", "fengyun"))]),
    "arjun": dict(name="Arjun", role="student", shirt="#e0b44f", pants="#5a4630", hair="#111111",
                  bio="Indian grad student, builds robots in his spare time.",
                  sched=[(9, 12, ("cs", "delta")), (12, 14, ("xcb", "seven")), (14, 18, ("library", "club")),
                         (18, 22, ("sukiya", "fengyun"))]),
    "sofia": dict(name="Sofia", role="student", shirt="#a65fd0", pants="#2f3a5a", hair="#6b4a2b",
                  bio="Spanish exchange student. Plays guitar, knows everybody.",
                  sched=[(10, 13, ("lake", "general")), (13, 15, ("shuimu", "fengyun")), (15, 19, ("bigcity", "club")),
                         (19, 22, ("sukiya", "bigcity"))]),
    "prof_chen": dict(name="Prof. Chen", role="teacher", shirt="#3a4a6a", pants="#262a38", hair="#6a6a6a",
                      bio="Teaches Programming, Logic Design and Discrete Math. Advisor of the Coding Club.",
                      courses=("i2p_1", "logic", "discrete"),
                      sched=[(9, 12, ("cs",)), (14, 17, ("cs", "delta"))]),
    "prof_lin": dict(name="Prof. Lin", role="teacher", shirt="#7a4a5a", pants="#262a38", hair="#3b3b3b",
                     bio="Teaches Calculus, Physics and Chemistry. Strict, but fair.",
                     courses=("calc_b1", "phys_b1", "chem"),
                     sched=[(9, 12, ("general",)), (14, 17, ("general", "delta"))]),
    "prof_wu": dict(name="Prof. Wu", role="teacher", shirt="#4a6a5a", pants="#262a38", hair="#8a8a8a",
                    bio="Teaches Mandarin, Economics and Accounting. Patient and funny.",
                    courses=("zh_basic1", "econ", "acct_1"),
                    sched=[(10, 12, ("delta",)), (15, 17, ("general", "library"))]),
}                                                 # (office hours count for the courses of that teacher)
FRIEND_ORDER = list(FRIENDS)

# Clubs meet every `period` days (on days where (day + offset) % period == 0) during `window`.  Their members are at the
# Student Union (place "club") then.  `kind` is the animation, `study / stam / stress` what one meeting does to you.
CLUBS = {
    "code": dict(name="Coding Club", tag="club_code", kind="type", fee=300, period=3, offset=0,
                 window=(15, 18), hours=2, members=("mei", "arjun", "prof_chen"), study=6.0, stam=-8, stress=2, pts=4,
                 courses=("i2p_1", "logic", "discrete"),
                 desc="Hack on projects with Mei, Arjun and Prof. Chen. +6 study points per meeting for your "
                      "EECS courses (Programming, Logic Design, Discrete Math)."),
    "sport": dict(name="Basketball Club", tag="club_sport", kind="exercise", fee=300, period=3, offset=1,
                  window=(16, 19), hours=2, members=("kenji", "arjun"), study=0.0, stam=-15, stress=-14, pts=4,
                  desc="Play with Kenji and Arjun. -14 stress, -15 stamina per meeting."),
    "music": dict(name="Guitar Club", tag="club_music", kind="music", fee=300, period=3, offset=2,
                  window=(17, 20), hours=2, members=("sofia", "mei"), study=0.0, stam=-4, stress=-18, pts=4,
                  desc="Jam with Sofia and Mei. -18 stress per meeting."),
    "intl": dict(name="International Friends Club", tag="club_intl", kind="eat", fee=300, period=4,
                 offset=0, window=(15, 18), hours=2, members=("linh", "sofia", "kenji"), study=0.0, stam=-4, stress=-8,
                 pts=6, desc="Food and games with Linh, Sofia and Kenji. -8 stress, the best way to make friends (+6)."),
}


def level_of(pts):
    """Friend level 0 ... 5 for a number of friendship points."""
    lvl = 0
    for i, need in enumerate(FRIEND_PTS):
        if pts >= need:
            lvl = i
    return lvl


def club_day(ck, day):
    c = CLUBS[ck]
    return (day + c["offset"]) % c["period"] == 0


def next_club_day(ck, day):
    while not club_day(ck, day):
        day += 1
    return day


def _roll(fid, day, part):
    return zlib.crc32(f"{fid}|{day}|{part}".encode())


def friend_loc(fid, day, hour, typhoon=False):
    """Where somebody is on a given day / hour (a building key: somebody at the 7-Eleven or McDonald's is in XCB -
    data.SHOPS), or None when they are not around."""
    if typhoon or hour >= 24 or hour < 8:
        return None
    for ck, c in CLUBS.items():                       # club meetings beat everyday routines
        if fid in c["members"] and club_day(ck, day) and c["window"][0] <= hour < c["window"][1]:
            return "club"
    f = FRIENDS[fid]
    for part, (a, b, places) in enumerate(f["sched"]):
        if a <= hour < b:
            r = _roll(fid, day, part)
            if r % 100 < ABSENT_PCT[f["role"]]:
                return None
            place = places[(r // 100) % len(places)]
            return None if open_state(place, hour) is False else SHOPS.get(place, place)
    return None


def group_bonus(fid, lvl):
    """What one person adds to the efficiency of a study session (teachers explain a little better)."""
    return GROUP_BONUS[lvl] + (0.1 if FRIENDS[fid]["role"] == "teacher" and lvl >= 1 else 0.0)

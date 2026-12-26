"""Game balance constants."""


# ====================== CONFIG (tweak the balance here) ======================
# ----- the length of the game -----
# The full semester was 90 days (exams on days 30 / 60 / 90, the ARC card due on day 30), then 30 (exams on days 10 / 18
# / 27).  This short one is three weeks of classes, an exam at the end of each.  What else counts in days (the allowance,
# hospital stays, loans, the end-of-game titles) is scaled with per_semester(); the study points an exam asks for follow
# the days it covers (Sim.need).
TOTAL_DAYS = 21                            # the semester is over when day 21 begins: the Final, then the results
FIRST_WEEKDAY = 5                          # day 1 is a Saturday (0 = Monday): the paperwork weekend; classes start on day 3
EXAM_DAYS = {7: "Midterm 1", 14: "Midterm 2", 21: "Final Exam"}   # the Fridays (each covers 7 days); the Final is
                                                                  # on the last day: its scores, then the semester's
ARC_DEADLINE = 3                           # entering day 3 without an ARC card -> deported (do it on day 1 or 2)
# grades (every course on its own; the table of letters and grade points is data.GRADES)
PASS_SCORE = 60                            # C-: the passing grade for undergraduates (Quest 6: pass every course)
# the exam score of a course = EXAM_BASE + EXAM_STUDY x (its study points / the target, at most EXAM_STUDY_MAX)
#   + 1 per class of it attended since the last exam (at most CLASS_BONUS) + FIVE_BONUS if you take 5 courses
EXAM_BASE, EXAM_STUDY, EXAM_STUDY_MAX, FIVE_BONUS = 20, 70, 1.15, 6
CLASS_BONUS = 5
CURVE_MAX = 5                              # after the Final every course's average gets a random 0 ... CURVE_MAX points
PE_RUN_M = 400                             # Physical Education: running this far on the Sports Field's track in a PE class
                                           # attends it (so does any sport there or in the Gymnasium: data.SPORTS)
# How much there is to learn, set so that one session of study at your desk per course before each exam is enough to
# pass (a C), two of them - or the library, the classes - make an A.  (An exam every 7 days asks 3.5 points of each
# course: about what the 30-day semester's 8-10 days at 1.6 a day asked.)
NEED_DAY = 2.0                             # study points a day that an exam asks for, all your courses together (4 courses)
STUDY_PER_HOUR = 2.0                       # study points an hour at the library with every quiz answer right (your desk: x0.7)
CLASS_GAIN = 1.5                           # study points of one class (and +1 at the next exam for being there)
NOTES_LOST = 1.5                           # study points of one course the strong wind may blow away on a bus trip


def course_need(period, n):
    """Study points each course asks for at an exam that covers `period` days, when you take n courses: NEED_DAY a
    day in all with 4 courses, an eighth more with 5 (with 4 courses and a 7-day period: 3.5 each)."""
    n = n or 4
    return NEED_DAY * (1 + 0.125 * (n - 4)) * period / n
SEMESTER_SCALE = TOTAL_DAYS / 90.0         # this semester / the full 90-day one


def per_semester(n, step=1):
    """A number of the full 90-day semester (days, sessions, NTD ...), scaled to this one (rounded to step, >= step)."""
    return max(step, int(round(n * SEMESTER_SCALE / step)) * step)


ALLOWANCE_DAYS = tuple(int((2 * k + 1) * TOTAL_DAYS / 6 + 0.5) for k in range(3))   # money from your parents in the
#                                            middle of each third of the semester: days 4, 11, 18 (the Tuesdays) ...
ALLOWANCE = per_semester(10000, 500)       # ... 2,500 NTD each time (90 days: 10,000; about 350 NTD a day either way)
START_MONEY = 15000
COST_ARC, COST_SIM, COST_PERMIT = 1000, 300, 100   # SIM price is not in the GDD (chosen: 300)
BUS_FIRST, BUS_LAST, BUS_EVERY = 7, 23, 10   # first bus 07:00 from the GuangFu Campus stop, then every 10 min, last departure 23:00
BUS_SHOW_EVERY = 8                         # only every 8th departure is a bus you see driving on the roads: one bus at a time fits
                                           # through the narrow bends (traffic.BUS_ZONES), more of them only queue up there;
                                           # the timetable above stays as it is (and the bus you ride always comes)
CLOCK_RATE = 1.0                           # in-game minutes that pass per real second while you roam (lower = slower time; 0 = time only moves when you act)
WALK_SPEED, RUN_SPEED, BIKE_SPEED = 4.2, 7.0, 9.0   # metres per real second
JUMP_V, GRAVITY = 3.9, 15.0                # Space = jump: take-off speed (m/s) and gravity (m/s^2) -> a hop of ~0.5 m
SIT_EYE = 0.87                             # Ctrl = sit on the ground: eye height while sitting there (metres: as
#                                            big as everybody - nthu/rig.py PEOPLE_K, SEATED_EYE above the ground)
WALK_UPH = WALK_SPEED * 60.0 / (CLOCK_RATE or 1.0)  # metres you walk per in-game hour (used for the click-to-travel estimate)
STAM_PER_UNIT = 0.12                       # stamina lost per metre walked (running x1.6, Ubike x0.4)
STAM_LOW = 15                              # below this a message warns you to eat or rest (at 0 you pass out)
FAINT_STRESS = 10                          # the stress of passing out (3 hours lost too) - but not after a sport (Sim.do)
CLASS_EARLY, CLASS_LATE = 0.25, 0.5       # a class of your timetable (data.TIMETABLE) counts when you take your seat from
                                           # 15 min before it starts until 30 min after; you then stay until it ends
SLEEP_EARLY = 18                           # going to bed before 18:00: the "Go to sleep?" question warns that the rest of the day is lost
SLEEP_COUNT_MAX = 12                       # (end-of-game titles) the most hours one night counts as: the clock always wakes you at 05:00,
                                           # so going to bed at 07:00 would otherwise count as 22 hours of sleep
CRAM_DAYS = 1                              # (titles) study points earned in the last CRAM_DAYS days before an exam count as
#                                            cramming (the day before: with an exam every 7 days, about 1/6 of the work
#                                            of somebody who studies evenly - classes included - falls on it)
FARE = 10                                  # NTD per bus / Ubike ride WITHOUT an Easy Card (free with one)
EASYCARD_PRICE = 100                       # Easy Card, sold only at 7-Eleven (XCB) and the FamilyMarts (Gen IV, Shui Mu)
# AC card (Service Center 1): a prepaid card that pays for the power of your dorm room (desk lamp, computer, air
# conditioner).  It comes with COST_AC NTD on it; a day of power costs AC_DAY_COST (taken the first time you use the
# desk or the computer that day), and when it is empty you top it up (AC_TOPUP NTD) at Service Center 1.
COST_AC, AC_TOPUP, AC_DAY_COST = 250, 250, 10
CHURCH_HOURS, CHURCH_DRAIN = 2, 5          # sermon length (h) and automatic stamina loss per hour of sermon
# stamina that an action takes (its do() takes this much): with less than that left, you are asked first whether you
# really want to - you would pass out (3 hours lost).  Part-time jobs: data.JOBS; club meetings: social.CLUBS.
STAM_COST = {"study": 12, "group": 12, "class": 4, "office": 3, "big": 8, "church": CHURCH_HOURS * CHURCH_DRAIN,
             "game": 3, "q1": 3, "q2": 5, "q3": 3, "q4": 3, "q5": 2}
INVITE_CHANCE = 0.05                       # chance per arrival / walk about that an NPC invites you to church ...
INVITE_GAP_DAYS = 3                        # ... at most once every 3 days
# run over on the road: by a bus = death = GAME OVER (start again from day 1); by a Ubike = an ambulance takes you to the hospital
BIKE_HOSPITAL_DAYS, BIKE_HOSPITAL_COST = per_semester(3), 3000   # hit by a Ubike: days in the hospital (90 days: 3), the bill
HIT_NPC_STRESS, HIT_NPC_COST = 20, 2000    # riding your Ubike into somebody: the stress (whatever the weather), what you pay
                                          # them (NTD; money may go negative)
# traffic lights (real seconds; every crossing has its own signal): vehicles green -> amber -> red; during the vehicles'
# red, after an all-red gap, pedestrians get WALK, then a flashing HURRY, then another all-red gap before the green.
# Pedestrians wait CLEAR + GREEN + AMBER + CLEAR = 8.2 s and may walk for 9.8 s (+ 2 s flashing).
LIGHT_GREEN, LIGHT_AMBER, LIGHT_CLEAR, LIGHT_WALK, LIGHT_FLASH = 5.0, 1.2, 1.0, 9.8, 2.0
LIGHT_CYCLE = LIGHT_GREEN + LIGHT_AMBER + LIGHT_CLEAR + LIGHT_WALK + LIGHT_FLASH + LIGHT_CLEAR     # = 20 s
BUS_MPS = 8.75                             # how fast a bus really drives (metres per real second, whatever CLOCK_RATE is)
NPC_WALKERS, NPC_RIDERS = 16, 6            # people walking on the sidewalks / Ubike riders on the roads (fewer = smoother frames)

# ----- controls: the default keys and mouse sensitivity (players change them in Settings; saved per computer) -----
DEFAULT_KEYS = {"forward": "w", "back": "s", "left": "a", "right": "d", "run": "shift", "jump": "space",
                "sit": "control", "interact": "e", "friends": "f", "timetable": "t", "menu": "m", "map": "tab",
                "admin": "f1"}                 # (admin: the admin powers of the "admin" branch - nthu3d/admin.py)
MOUSE_SENS, MOUSE_SENS_RANGE = 1.0, (0.1, 3.0)   # x the base turning speed; the range the Settings allow

# ----- stress breakdown: stress reaches 100 -> you collapse and spend some days in the hospital -----
STRESS_WARN = 90                           # a warning appears when stress climbs past this
HOSPITAL_DAYS, HOSPITAL_COST = per_semester(7), 7000   # days in bed (90 days: 7) and the bill (NTD; money may go negative)
HOSPITAL_WAKE_HOUR, HOSPITAL_STRESS_AFTER = 7.0, 30.0    # the morning you are discharged, and the stress you leave with
HOSPITAL_EXAM_MALUS = 0.8                  # an exam sat from a hospital bed is worth 80% of its score
DOCTOR_COST, COUNSEL_COST = 250, 400       # optional hospital services (cure a sickness / -25 stress)

# ----- friends and teachers -----
FRIEND_PTS = (0, 8, 20, 36, 56, 80)        # friendship points needed for friend level 0 ... 5
FRIEND_MAX = 100
PTS_INTRO, PTS_CHAT, PTS_STUDY, PTS_GIFT, PTS_REPAY = 2, 3, 4, 6, 4    # friendship points earned by each kind of contact
GIFT_COST = 60                             # a drink / coffee for a friend (NTD)
CHAT_RELIEF = 2.0                          # stress relief of a chat (x2 for The Popular One)
GROUP_BONUS = (-0.15, 0.0, 0.20, 0.45, 0.75, 1.10)   # study efficiency that a friend of level 0 ... 5 adds to a study group
GROUP_CAP = 3.0                            # a study group is never more than x3 as efficient as studying alone
BROKE_LIMIT = 250                          # you can ask a friend for a loan when you have less than this (NTD)
LOAN_BY_LEVEL = {2: 500, 3: 1000, 4: 2000, 5: 3500}    # what a student friend of this level lends you
LOAN_DUE_DAYS, LOAN_LATE_PENALTY = per_semester(14), 10   # days to pay a loan back (90 days: 14); points lost when late
ABSENT_PCT = {"student": 20, "teacher": 15}   # chance (%) that somebody is not around in a given part of the day
POPULAR_LEVEL, POPULAR_COUNT = 3, 4        # "The Popular One": friend level >= POPULAR_LEVEL with at least POPULAR_COUNT people
POPULAR_STUDY, POPULAR_LOAN, POPULAR_DUE = 1.25, 1.5, per_semester(21)   # perks: study group x1.25, loans x1.5, longer to repay

# ----- clubs and dogs -----
CLUB_MAX = 2                               # clubs you can belong to at the same time
DOG_COUNT = 3                              # stray dogs on the campus every day: two yellow, one black and white (dogs.DOG_COATS)
DOG_PET_STRESS = 0.08                      # stress you lose per real second of petting (very little!)
DOG_DAILY_STRESS = 3.0                     # one dog only enjoys this much petting (stress points) per day
BENCH_STRESS = 0.05                        # stress you lose per real second sitting on a Cheng Kung Lake bench (a little)
BENCH_DAILY_STRESS = 4.0                   # ... but at most this much per day, on all the benches together

# ----- the computer game in your dorm room ("Blue Magpie", nthu/sim_arcade.py): Play games = 2 h, -3 stamina -----
GAME_TRIES = 3                             # tries per session; the best one counts
GAME_RELIEF, GAME_FULL = 12.0, 10          # stress it takes away: all of GAME_RELIEF from GAME_FULL points on, 60 % at 0 points

# ----- penalties at the north goal of the Sports Field (nthu/penalty.py): once a day (in PE class: always), like a sport -----
PEN_KICKS, PEN_HOURS, PEN_STAM = 5, 1, 6   # kicks, the hours they take, the stamina
PEN_RELIEF = (4.0, 1.5)                    # the stress they take away: this much, and this much more for every goal
FT_SHOTS, FT_HOURS, FT_STAM = 10, 1, 5    # free throws in the Gymnasium's basketball hall (nthu/freethrow.py)
FT_RELIEF = (4.0, 0.8)                     # the stress they take away: this much, and this much more for every basket
FB_RELIEF, FB_GOALS_DAY = 1.0, 6           # the ball on the Sports Field (nthu/fieldball.py): stress off for a goal, for
#                                            this many goals a day

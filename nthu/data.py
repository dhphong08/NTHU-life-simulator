"""Static game data: places, zones, opening hours, weather, food, jobs, courses."""

from .config import BUS_FIRST, BUS_LAST


# key: (name, (x, y) on the 2D layout, zone, colour)   zone: GF = GuangFu, OUT = outside, ND = Nanda
# (the zone is the area of world.zone_of where the place's door is: the Main Gate - "Outside School" - counts as
# outside, its bus stop is)
LOC = {
    "dorm":     ("Hsin Dorm",             (40, 120),  "GF",  "#78a0dc"),
    "service1": ("Service Center 1", (20, 150), "GF", "#b9c4d0"),
    "xcb":      ("XCB Canteen",           (160, 380), "GF",  "#e6aa5a"),
    # (the counters inside XCB - shops, SHOPS - from left to right as you come in)
    "mcd":      ("McDonald's (XCB)",      (130, 395), "GF",  "#d8282e"),
    "seven":    ("7-Eleven (XCB)",        (140, 395), "GF",  "#3fae6a"),
    "haofu":    ("Hao Fu (XCB)",          (150, 395), "GF",  "#3a3430"),    # 好富: aged black curry, rice bowls
    "baozi":    ("Baozi Shop (XCB)",      (160, 395), "GF",  "#1f3a6a"),    # 包子商行: steamed buns
    "ichiban":  ("Ichi-Ban Fast Food (XCB)", (170, 395), "GF", "#c62828"),  # 一番快餐: Taiwanese-style bento
    "beef":     ("Su Ji Beef Noodles (XCB)", (180, 395), "GF", "#8a5a3a"),  # 蘇記牛肉麵
    "seoul":    ("Seoul Asian Food (XCB)", (190, 395), "GF", "#c81e24"),    # 漢城異國美食: Korea, Singapore, Indonesia, Thailand
    "bistro":   ("Bistro Brunch (XCB)",   (200, 395), "GF",  "#f2a31c"),    # 比司多早午餐: burgers, milk tea, sandwiches
    "shuimu":   ("Shui Mu Canteen",    (250, 470), "GF",  "#e6aa5a"),
    "family_sm": ("FamilyMart (Shui Mu)", (262, 478), "GF", "#1a8fd0"),    # 全家: beside Shui Mu's canteen (SHOPS)
    "fengyun":  ("Feng Yun Canteen",     (200, 620), "GF",  "#e6aa5a"),
    "delta":    ("Delta Building",           (410, 200), "GF",  "#9678c8"),
    "general":  ("Physics Building",        (150, 200), "GF",  "#9678c8"),
    "busstop":  ("GuangFu Campus", (250, 255), "GF", "#f0c040"),       # (the campus bus stop, by Gen II)
    "cs":       ("EECS Building",             (280, 200), "GF",  "#9678c8"),
    "gen2":     ("Gen II Building",         (280, 310), "GF",  "#9fb3c8"),
    "gen3":     ("Gen III Building",       (410, 310), "GF",  "#b4a8d0"),
    "gen4":     ("Gen IV Building",         (330, 600), "GF",  "#a8b4d0"),
    "family":   ("FamilyMart (Gen IV)",     (340, 615), "GF",  "#1a8fd0"),    # 全家: on Gen IV's ground floor (SHOPS)
    "library":  ("Library (E.SUN Bank)", (510, 330), "GF", "#8c82d2"),
    "grass":    ("Sports Field",                (510, 400), "GF",  "#5ab15f"),
    "lake":     ("Cheng Kung Lake",      (410, 400), "GF",  "#50aadc"),
    "gate":     ("Outside School",          (525, 480), "OUT", "#c8c8c8"),   # (the Main Gate and its bus stop outside)
    "security": ("Security Office",  (480, 480), "GF",  "#c4c8ce"),
    "postbank": ("Post Bank",                (560, 460), "GF",  "#5abe78"),
    "chunghwa": ("Chunghwa Telecom",  (730, 330), "OUT", "#5abe78"),
    "sukiya":   ("Sukiya",                      (610, 430), "OUT", "#e67864"),
    "bigcity":  ("Big City Mall",             (665, 540), "OUT", "#dc64c8"),
    "uniqlo":   ("UNIQLO (Big City)",         (675, 540), "OUT", "#e0161e"),   # (a shop inside Big City: SHOPS)
    "salon":    ("Long Ka Hair Salon",        (610, 330), "OUT", "#b48ad0"),   # (haircuts: wardrobe.py)
    "church":   ("Church",                     (740, 640), "OUT", "#f0e696"),
    "nanda":    ("Nanda Campus",          (625, 120), "ND",  "#9678c8"),
    "nia":      ("NIA Immigration Agency", (740, 160), "ND", "#5abe78"),
    "club":     ("Student Union", (120, 330), "GF", "#f08a4b"),      # (the clubs meet there)
    "gym":      ("Gymnasium", (240, 120), "GF", "#4f8ad0"),          # (4 floors: sports - SPORTS)
    "hospital": ("Hospital", (690, 700), "OUT", "#e0505a"),
}
KUNMING_NAME = "Kun Ming Lake"                 # (a lake on the campus to look at: world.KUNMING_C - not a place)
# Shops with no building of their own: counters on the ground floor of another building (shop -> that building).  XCB
# holds, from left to right as you come in, a McDonald's, a 7-Eleven and the canteen's six stalls (STALLS) under one
# roof; its door stays open while any of them is (helpers.door_state), and inside, the counter you stand at - or, for
# the menu panel, the one nearest to you - decides whose menu opens (interiors: a spot's place).  Gen IV's ground floor
# is a FamilyMart: its door is the shop's.  Shui Mu has a second one, at the east end of its canteen.
STALLS = ("haofu", "baozi", "ichiban", "beef", "seoul", "bistro")      # XCB's own stalls, after the real ones
SHOPS = {**{s: "xcb" for s in ("mcd", "seven") + STALLS}, "uniqlo": "bigcity", "family": "gen4",   # (UNIQLO: wardrobe.py)
         "family_sm": "shuimu"}
CONVENIENCE = ("seven", "family", "family_sm")   # the convenience stores: the only ones with the Easy Card; their cheap
#                                                  meals count for a title (seven_meals)
SHOPS_IN = {b: tuple(s for s, sb in SHOPS.items() if sb == b) for b in SHOPS.values()}   # building -> its shops
ZONES = [
    ("GuangFu Campus", (20, 60, 520, 470), "#2e5c3c"),
    ("Outside campus", (560, 260, 240, 430), "#3e3e4c"),
    ("Nanda", (560, 50, 240, 180), "#384864"),
]
ZONE_NAMES = {"GF": ZONES[0][0], "OUT": ZONES[1][0], "ND": ZONES[2][0]}   # (you cannot walk between them: take the bus)
# opening hours (from, to) in 24h clock; places not listed are always accessible
OPEN_HOURS = {
    "nia": (9, 17), "chunghwa": (9, 17), "postbank": (9, 17), "bank_library": (9, 17),   # government / banks
    "shuimu": (8, 23), "fengyun": (7, 21), **{s: (7, 21) for s in STALLS},               # campus canteens, XCB's stalls
    "sukiya": (17, 22),                                                                   # the restaurant off campus
    "bigcity": (11, 22), "uniqlo": (11, 22),                                              # Big City Mall, its UNIQLO
    "salon": (10, 21),                                                                    # Long Ka, the hair salon
    "church": (BUS_FIRST, BUS_LAST),                                                      # Church: while the buses run
    "seven": (0, 24),                                                                     # 7-Eleven: 24 h
    "gen4": (8, 23), "family": (8, 23), "family_sm": (8, 23),                             # Gen IV, the FamilyMarts
    "mcd": (7, 23),                                                                       # McDonald's (in XCB)
    "club": (9, 21),                                                                      # Student Union (the clubs)
    "gym": (8, 22),                                                                       # Gymnasium
    "grass": (6, 22),                                                                     # Sports Field (floodlit)
}
# The sports: action tag -> (place, floor of the Gymnasium (None: the Sports Field), hours, stamina, stress).  Free for
# students; each once a day - but in PE class you may always play (that is how you attend PE: Sim.pe_attend).  Sport
# always takes stress away, also when you overdo it and pass out (Sim.sport_over).
SPORTS = {
    "gym_fit":    ("gym", 0, 1, -14, -10),     # 1F: the fitness room (and the entrance hall)
    "gym_tt":     ("gym", 1, 1, -6, -6),       # 2F: table tennis
    "gym_vball":  ("gym", 2, 1, -10, -7),      # 3F: the volleyball court
    "gym_bball":  ("gym", 3, 1, -12, -8),      # 4F: the indoor basketball court
    "field_run":  ("grass", None, 1, -12, -6),   # the Sports Field: laps of the track
    "field_ball": ("grass", None, 1, -14, -9),   # ... a game of football on the pitch
}
SPORT_TAGS = (*SPORTS, "field_pen", "gym_ft")  # (the penalties and the free throws: nthu/penalty.py, nthu/freethrow.py)

WEATHER = {
    "sunny":   ("Sunny", "#ffd246", "Normal activity"),
    "cloudy":  ("Cloudy", "#bec8d2", "Cool: Stress rises more slowly"),
    "lrain":   ("Light rain", "#6eaaf0", "Travel costs 10% more stamina"),
    "hrain":   ("Heavy rain", "#3c6ec8", "+25% stamina, no Ubike, easy to get sick"),
    "wind":    ("Strong wind", "#96dcc8", "Ubike 50% slower, x2 stamina, may lose notes"),
    "typhoon": ("TYPHOON - day off", "#d25050", "No classes, buses or Ubikes; some places closed"),
}
WEATHER_WEIGHTS = [("sunny", 40), ("cloudy", 25), ("lrain", 15), ("hrain", 8), ("wind", 12)]
TYPHOON_SHUT = ("shuimu", "fengyun", "mcd")    # closed all day in a typhoon (XCB's stalls, its 7-Eleven and the
                                               # FamilyMarts - also the one in Shui Mu - stay open)

# location: (name, price, +stamina, -stress, hours)
# (the more expensive the meal, the more stamina it restores)
FOODS = {
    "baozi":   ("Eat at the Baozi Shop", 50, 9, 1, 0.25),       # (XCB) steamed buns and soy milk
    "seven":   ("Eat at 7-Eleven", 60, 10, 1, 0.5),
    "family":  ("Eat at FamilyMart", 60, 10, 1, 0.5),           # (Gen IV) a rice ball, a bento from the fridge
    "family_sm": ("Eat at FamilyMart", 60, 10, 1, 0.5),         # (Shui Mu) the same
    "bistro":  ("Eat at Bistro Brunch", 70, 12, 2, 0.5),        # (XCB) a burger or a sandwich, milk tea
    "shuimu":  ("Eat at Shui Mu", 85, 15, 2, 0.75),
    "seoul":   ("Eat at Seoul Asian Food", 90, 17, 3, 0.75),    # (XCB) Korean BBQ pork, Thai basil pork, nasi goreng
    "ichiban": ("Eat at Ichi-Ban", 95, 18, 3, 0.75),            # (XCB) a Taiwanese bento
    "haofu":   ("Eat at Hao Fu", 110, 21, 3, 0.75),             # (XCB) black curry on rice
    "fengyun": ("Eat at Feng Yun", 120, 23, 4, 0.75),
    "beef":    ("Eat at Su Ji Beef Noodles", 140, 26, 4, 0.75), # (XCB) a bowl of beef noodle soup
    "mcd":     ("Eat at McDonald's", 150, 28, 4, 0.5),
    "sukiya":  ("Eat at Sukiya", 180, 36, 5, 1),
}
# location: (name, hours, pay, -stamina, +stress, (start from, to)).  Every place that sells food has part-time work,
# one shift a day in all; a shift starts in its window - early enough to end before the place closes.
JOBS = {
    "mcd":     ("Part-time at McDonald's", 4, 640, 30, 9, (7, 19)),
    "seven":   ("Part-time at 7-Eleven", 4, 600, 28, 10, (8, 22)),
    "family":  ("Part-time at FamilyMart", 4, 600, 28, 10, (8, 19)),
    "family_sm": ("Part-time at FamilyMart", 4, 600, 28, 10, (8, 19)),
    "haofu":   ("Part-time at Hao Fu", 3, 450, 22, 6, (7, 18)),
    "baozi":   ("Part-time at the Baozi Shop", 3, 450, 22, 6, (7, 18)),
    "ichiban": ("Part-time at Ichi-Ban", 3, 450, 22, 6, (7, 18)),
    "beef":    ("Part-time at Su Ji Beef Noodles", 3, 450, 22, 6, (7, 18)),
    "seoul":   ("Part-time at Seoul Asian Food", 3, 450, 22, 6, (7, 18)),
    "bistro":  ("Part-time at Bistro Brunch", 3, 450, 22, 6, (7, 18)),
    "shuimu":  ("Part-time at Shui Mu", 3, 450, 22, 6, (8, 20)),
    "fengyun": ("Part-time at Feng Yun", 3, 450, 22, 6, (7, 18)),
    "sukiya":  ("Part-time at Sukiya", 3, 480, 24, 7, (17, 19)),
}
QUEST_NAMES = {1: "Course selection",
               2: "ARC residence card (NIA)",
               3: "SIM card (Chunghwa Telecom)",
               4: "Bank account",
               5: "Work Permit",
               6: "Pass every course (C- or better)"}
# course key -> (name, short name, the building its classes meet in).  The key of a course is also that of its question
# bank (nthu/quiz_banks.py): studying that subject or attending its class counts for that course only.  Physical
# Education has no questions and no classroom, and no exam: you pass it by attending every one of its classes - doing
# a sport during it: the fitness room, table tennis, volleyball or basketball in the Gymnasium, running or football
# on the Sports Field (Sim.pe_attend).
COURSES = {
    "calc_b1":   ("Calculus B I", "Calc", "general"),
    "phys_b1":   ("General Physics B I", "Phys", "general"),
    "chem":      ("General Chemistry (I)", "Chem", "general"),
    "i2p_1":     ("Intro to Programming", "Prog", "cs"),
    "logic":     ("Logic Design", "Logic", "cs"),
    "discrete":  ("Discrete Mathematics", "Discr", "cs"),
    "zh_basic1": ("Mandarin Basic I", "Mand", "delta"),
    "econ":      ("Principles of Economics", "Econ", "delta"),
    "acct_1":    ("Principles of Accounting I", "Acct", "delta"),
    "pe":        ("Physical Education", "PE", None),
}
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")   # (day 1 of the semester: config.FIRST_WEEKDAY)
# The weekly timetable: course key -> its classes, (weekday 0 = Mon ... 4 = Fri, from, to) in hours.  A course meets 3
# times a week for 1 hour (PE twice, for 2 hours on the Sports Field or in the Gymnasium); nothing on Saturdays and Sundays.  No two
# courses ever share an hour, so whichever courses you pick, your timetable has no clashes.
TIMETABLE = {
    "calc_b1":   ((0, 8, 9), (2, 8, 9), (4, 8, 9)),
    "phys_b1":   ((1, 8, 9), (3, 8, 9), (0, 15, 16)),
    "chem":      ((1, 13, 14), (3, 13, 14), (2, 15, 16)),
    "i2p_1":     ((0, 10, 11), (2, 10, 11), (4, 10, 11)),
    "logic":     ((0, 14, 15), (2, 14, 15), (4, 14, 15)),
    "discrete":  ((1, 10, 11), (3, 10, 11), (0, 16, 17)),
    "zh_basic1": ((0, 11, 12), (2, 11, 12), (4, 11, 12)),
    "econ":      ((0, 13, 14), (2, 13, 14), (4, 13, 14)),
    "acct_1":    ((1, 14, 15), (3, 14, 15), (2, 16, 17)),
    "pe":        ((1, 15, 17), (4, 15, 17)),
}
# NTHU: the letter grade and grade points (4.3 scale) of a course score (an integer percentage), from the top
GRADES = ((90, "A+", 4.3), (85, "A", 4.0), (80, "A-", 3.7), (77, "B+", 3.3), (73, "B", 3.0), (70, "B-", 2.7),
          (67, "C+", 2.3), (63, "C", 2.0), (60, "C-", 1.7), (50, "D", 1.0), (1, "E", 0.0), (0, "X", 0.0))

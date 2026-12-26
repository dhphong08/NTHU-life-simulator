"""Sentences of the newer features (hospital, clubs, friends, dogs, quiz), and what people say."""




S_EXTRA = {
    # --- the timetable (nthu/sim_timetable.py) ---
    "tb_title": "Timetable  ·  week {n}  ·  today: {w}, day {d}",
    "tb_leg": "{s} = {name} ({w})",
    "tb_outdoors": "Sports Field / Gymnasium",
    "tb_rule": ("A class counts (+1 at its next exam, up to +{n_class_bonus}) only when you take your seat in its "
                "classroom from {n_early} min before it starts until {n_late} min after; you then stay until it ends. "
                "No classes at the weekend."),
    "tb_pe": ("PE has no exam: go to EVERY PE class - miss one and you fail PE. You attend it by doing a sport while it "
              "is on: the fitness room, table tennis, volleyball, basketball or free throws in the Gymnasium, or on the Sports Field "
              "laps of the track (or {n_pe_m} m of running there, {k_run}), football or penalties."),
    "tb_pe_rec": "PE so far: {a} of {h} classes attended.",
    "tb_pe_none": "PE so far: no class yet.",
    "tb_none": "You have no courses yet: choose them first (Quest 1, on your desk computer or in the Library).",
    "tb_close": "Close",
    "tb_btn": "Timetable ({k_timetable})",
    "when_today": "today {t}",
    "when_tomorrow": "tomorrow {t}",
    "when_day": "{w} {t}",
    "rem_class": "{c} starts at {t} in the {w} - take your seat now!",
    "rem_pe": ("PE class has started ({a}-{b}): do a sport in the Gymnasium, or run / play football on the Sports "
               "Field - miss it and you fail PE!"),
    "pe_off": "Running only counts for PE during PE class: {w}.",
    "pe_where": "Running counts for PE on the Sports Field only (or do a sport in the Gymnasium) - not here.",
    "pe_attended": "PE class attended ({a} of {h} so far).",
    "ui_cls_none": "Choose your courses (Quest 1)",
    "ui_cls_typhoon": "Typhoon: no classes today",
    "ui_cls_weekend": "Weekend: no classes",
    "ui_cls_done": "No more classes today",
    "ui_cls_now": "Class now: {c} {t} · {w}",
    "ui_cls_next": "Next class: {c} {t} · {w}",
    "ui_cls_pe": "PE now (until {b}): do a sport!",
    "ui_cls_pe_done": "PE today: attended (class until {b})",
    "act_timetable": "Timetable",
    # --- too tired (Sim.tired_wrap) ---
    "tired_title": "Too tired?",
    "tired_l1": "You have {s} stamina left, and this takes about {c}.",
    "tired_l2": "You would pass out halfway through: 3 hours lost and +{x} stress. Eat something or sleep first?",
    "tired_sport": "You would pass out at the end and lose 3 hours. Eat something or sleep first?",
    "tired_yes": "Do it anyway",
    "stam_low": "Stamina low ({s}): eat something or rest soon - at 0 you pass out and lose 3 hours.",
    # --- study quiz ---
    "quiz_pick_title": "Study: pick a course",
    "quiz_pick_hint": "Answer 3 questions. The study points go to that course (points so far / the target).",
    "quiz_pick_btn": "{c}  ({s}/{n})",
    "quiz_progress": "Question {i}/{n}",
    "cheat_btn": "Cheat code",
    "cheat_btn_on": "Type the code...",
    "cheat_armed_say": "Type the code on your keyboard...",
    "quiz_right": "Correct!",
    "quiz_wrong": "Wrong - the answer was: {a}.",
    "quiz_cheat": "[Cheat 2203] Answer revealed: {a}.",
    "quiz_score": "Quiz result: {c}/{n} correct.",
    "btn_next": "Next",
    "end_badge": "Title earned: {name} [{rarity}]",
    # --- hud ---
    "ui_friends": "Friends ({k_friends})",
    "ui_social": "Friends Lv{l}+: {n}/{m}",
    "ui_style": "Play style: {s}",
    "style_pop": "THE POPULAR ONE",
    "ui_petting": "Petting the dog... your stress melts away (move or press {k_interact} to stop)",
    # --- hospital ---
    "stress_warn": "WARNING: your stress is almost 100! Rest, pet a dog, see friends - or you will collapse.",
    "collapse_title": "Stress overload!",
    "collapse_l1": "Your stress hit 100 and you collapsed. An ambulance takes you to the hospital.",
    "collapse_l2": "You must stay {d} days and pay {c} NTD (your money can go negative = debt).",
    "collapse_l3": "The calendar keeps moving: the allowance arrives and exams are still held while you lie in bed.",
    "collapse_btn": "Go to the hospital",
    "hosp_bill": "Hospital bill: -{c} NTD. You stay {d} days.",
    "hosp_extend": "The immigration office extends your ARC deadline by {d} days because you were in hospital.",
    "disch_title": "Discharged",
    "disch_l1": "After {n} days of rest you are discharged on day {d}: stress {s}, stamina full.",
    "disch_l2": "Visitors: {names}",
    "disch_l3": "Lesson learned: take breaks (the lake, the dogs, friends, a club) before the stress bar fills up!",
    "disch_l3_bike": "Lesson learned: stay on the sidewalk, and cross the road only at a zebra crossing on a green walk light!",
    "acc_title": "Hit by a Ubike!",
    "acc_l1": "A cyclist ran into you on the road. You are hurt, and an ambulance takes you to the hospital.",
    "exam_hosp": "Sat the exam from a hospital bed: -20% score",
    "sp_clinic": "Press {k_interact} at the reception desk",
    "a_doctor": "See a doctor (1h, -{c} NTD): cures sickness",
    "a_counsel": "Counselling (1h, -{c} NTD): stress -25",
    "w_counsel": "Only one counselling session per day",
    "doctor_say": "The doctor treated you. You are no longer sick.",
    "counsel_say": "The counsellor listened to you for an hour. You feel much lighter.",
    # --- the Gymnasium: its floors and sports ---
    "p_stairs": "Press {k_interact}: take the stairs to another floor",
    "fl_title": "{name} - stairs",
    "fl_line": "Which floor do you want to go to?",
    "fl_here": "{f} (you are here)",
    "in_floor": "{l}, {f}",
    # --- a building with two doors (Hsin Dorm, XCB): which way out? ---
    "ex_title": "Leave {name}",
    "ex_line": "Which door do you go out by?",
    "ex_dorm_front": "Front door - the courtyard",
    "ex_dorm_back": "Back door - to XCB and Service Center 1",
    "ex_xcb_front": "Front door - the main road",
    "ex_xcb_back": "Back door - to Hsin Dorm",
    "gym_fl0": "1F - Fitness room",
    "gym_fl1": "2F - Table tennis",
    "gym_fl2": "3F - Volleyball court",
    "gym_fl3": "4F - Basketball court",
    "sp_bball": "Press {k_interact} to shoot some hoops",
    "sp_vball": "Press {k_interact} to play volleyball",
    "sp_tt": "Press {k_interact} to play table tennis",
    "sp_fit": "Press {k_interact} to work out",
    "a_gym_bball": "Basketball ({h} h, -{s} stamina, -{x} stress)",
    "a_gym_vball": "Volleyball ({h} h, -{s} stamina, -{x} stress)",
    "a_gym_tt": "Table tennis ({h} h, -{s} stamina, -{x} stress)",
    "a_gym_fit": "Work out ({h} h, -{s} stamina, -{x} stress)",
    "sport_relief": "  (-{x} stress)",
    "faint_sport": "Out of stamina: you passed out and lost 3 hours.",
    "w_gym_done": "You already did that today - come back tomorrow",
    "w_gym_floor": "That is on {f}: take the stairs",
    "say_gym_bball": "You shot hoops for an hour. Sweaty, but your head feels clear.",
    "say_gym_vball": "A fast game of volleyball - your side won the last set!",
    "say_gym_tt": "An hour of table tennis: ping, pong, and the stress is gone.",
    "say_gym_fit": "A good workout in the fitness room. Tired, but proud.",
    "sp_run": "Press {k_interact} to run laps on the track",
    "sp_ball": "Press {k_interact} to play football",
    "a_field_run": "Run laps on the track ({h} h, -{s} stamina, -{x} stress)",
    "a_field_ball": "Play football ({h} h, -{s} stamina, -{x} stress)",
    "a_sport_pe": "  ·  PE class!",
    "say_field_run": "You ran lap after lap on the track. Legs like jelly, head clear.",
    "say_field_ball": "A game of football on the pitch - you even scored a goal!",
    "w_field_typhoon": "Typhoon: the Sports Field is closed",
    # --- penalties at the north goal (nthu/penalty.py) ---
    "sp_pen": "Press {k_interact} to take penalties",
    "a_field_pen": "Take {n} penalties ({h} h, -{s} stamina, -{x} stress)",
    "pen_name": "PENALTIES",
    "pen_title": "Penalty {i} of {n}",
    "pen_goals": "Goals: {g}   ·   your record: {b}",
    "pen_power": "Power",
    "pen_hint": "Mouse / {k_move}: aim   ·   hold the click or {k_jump}, let go: shoot   ·   Esc: stop",
    "pen_goal": "GOAL!",
    "pen_saved": "SAVED!",
    "pen_post": "OFF THE POST!",
    "pen_wide": "WIDE!",
    "pen_over": "OVER THE BAR!",
    "pen_over_title": "Penalties: the end",
    "pen_over_l1": "You scored {g} of {n}   ·   your record: {r}",
    "pen_record": "A new record!",
    "pen_over_l2": "The kicks took {h} h and {s} stamina; the goals take {x} stress away.",
    "pen_done": "OK",
    "pen_say": "Penalties at the north goal: {g} of {n} in the net.",
    # --- free throws in the Gymnasium's basketball hall (nthu/freethrow.py) ---
    "sp_ft": "Press {k_interact} to take free throws",
    "a_gym_ft": "Take {n} free throws ({h} h, -{s} stamina, -{x} stress)",
    "ft_name": "FREE THROWS",
    "ft_title": "Free throw {i} of {n}",
    "ft_score": "Baskets: {g}   ·   your record: {b}",
    "ft_hint": "Mouse / {k_left} {k_right}: aim at the hoop   ·   hold the click or {k_jump}, let go in the green   ·   Esc: stop",
    "ft_swish": "SWISH!",
    "ft_bank": "BANK SHOT!",
    "ft_in": "IN!",
    "ft_rim": "OFF THE RIM!",
    "ft_board": "OFF THE BOARD!",
    "ft_air": "AIRBALL!",
    "ft_over_title": "Free throws: the end",
    "ft_over_l1": "You made {g} of {n}   ·   your record: {r}",
    "ft_record": "A new record!",
    "ft_over_l2": "The shots took {h} h and {s} stamina; the baskets take {x} stress away.",
    "ft_done": "OK",
    "ft_say": "Free throws in the basketball hall: {g} of {n} through the hoop.",
    # --- the ball on the Sports Field (nthu/fieldball.py) ---
    "fb_hint": "Hold the left mouse button to kick - the ball goes where you look",
    "fb_goal": "GOAL!",
    "fb_say": "A goal on the Sports Field! ({n} today)",
    # --- clubs ---
    "sp_clubjoin": "Press {k_interact} at the club desk",
    "sp_clubmeet": "Press {k_interact} to join the club meeting",
    "a_club_join": "Join a club ({n}/{m})",
    "a_club_meet": "{name}: meeting ({h}h)",
    "w_club_full": "You already belong to {m} clubs",
    "w_club_day": "{name} meets on day {n} (every {p} days)",
    "w_club_time": "Meetings of the {name} start between {a}:00 and {b}:00",
    "w_club_done": "You already went to this meeting today",
    "club_title": "Student clubs",
    "club_pick": "Join up to {m} clubs (fee {fee} NTD each). Members become your friends - and a club meeting is the fastest way to make them.",
    "club_btn": "Join {name} (-{fee} NTD)",
    "club_btn_in": "{name} - member",
    "club_joined": "You joined the {name}! It meets every {p} days; the next meeting is on day {n}.",
    "club_today": "Today is a meeting day for the {name} ({a}:00-{b}:00).",
    "club_say_code": "Coding Club: you hacked on a project with the members. +{g} study points for your EECS courses.",
    "club_say_sport": "Basketball Club: a sweaty game with the team. You feel great!",
    "club_say_music": "Guitar Club: a long jam session. The music washed your worries away.",
    "club_say_intl": "International Friends Club: food, games and stories from all over the world.",
    # --- friends ---
    "fr_title": "Friends & teachers",
    "fr_lvl_0": "Stranger",
    "fr_lvl_1": "Acquaintance",
    "fr_lvl_2": "Friendly",
    "fr_lvl_3": "Friend",
    "fr_lvl_4": "Close friend",
    "fr_lvl_5": "Best friend",
    "fr_role_student": "student",
    "fr_role_teacher": "teacher",
    "fr_row": "{name} ({role}) - Lv {lv} {lname} [{p}/{n}]{where}{debt}",
    "fr_max": "MAX",
    "fr_unmet": "??? - {n} more people you have not met yet. Look for them around campus (library, canteens, lake, clubs...).",
    "fr_where": " - now at {place}",
    "fr_away": " - not around",
    "fr_debt": " | you owe {a} NTD (pay by day {d})",
    "fr_head": "Friends at level {l}+: {n}/{m}   |   Play style: {s}",
    "fr_style_none": "none yet",
    "fr_hint": ("Reach friend level {l} with {m} people to become THE POPULAR ONE: study groups x{s}, loans x{ln} with {d} days to repay, "
                "more stress relief from chatting."),
    "fr_nophone_hint": "Get a Taiwanese phone number (Quest 3) to see where your friends are.",
    "fr_find": "Find {name} ({place})",
    "fr_close": "Close",
    "p_talk": "Press {k_interact} to talk to {name} (Lv {lv})",
    "tag_lv": "{name} - Lv {lv}",
    "fm_title": "{name} - {lname} (Lv {lv})",
    "fm_progress": "Friendship {p}/{n}.   {bio}",
    "fm_owe": "You owe {name} {a} NTD - please pay it back by day {d}.",
    "fm_chat": "Chat (0.5h)",
    "fm_study": "Study together (2h)  [x{m} efficiency]",
    "fm_group": "Studying here together: {who}.",
    "fm_office": "Office hours with {name} (1h)",
    "fm_gift": "Buy {name} a drink (-{c} NTD)",
    "fm_gift_t": "Bring {name} a coffee (-{c} NTD)",
    "fm_borrow": "Borrow {a} NTD",
    "fm_borrow_any": "Ask for a loan",
    "fm_repay": "Pay back {a} NTD",
    "fm_bye": "Goodbye",
    "fm_no_study": "This is not a place to study together.",
    "fm_no_study_state": "You can't study right now (sick or typhoon).",
    "fm_no_gift": "You already treated them today.",
    "fm_no_office": "You already visited this teacher today.",
    "fm_loan_rich": "You still have enough money. A loan is only for when you are broke (under {a} NTD).",
    "fm_loan_lvl": "{name} does not know you well enough to lend money (needs friend level 2).",
    "fm_loan_debt": "You must pay back your last loan first.",
    "fm_loan_teacher": "Teachers do not lend money to students.",
    "chat_first": "You meet {name}: \"Nice to meet you!\" (+{g} friendship)",
    "chat_say": "You chatted with {name}. (+{g} friendship)",
    "gift_say": "{name} loves it! (+{g} friendship)",
    "study_group_say": "Group study with {names}: +{g} study points, shared over your courses (x{m} efficiency).",
    "office_say": "Office hours with {name}: +{g} study points ({c}).",
    "fm_office_none": "{name} teaches {c} - none of them is your course.",
    "lvl_up": "{name} is now your {lname}! (friend level {lv})",
    "loan_say": "{name} lent you {a} NTD. Pay it back within {d} days.",
    "loan_title": "A friend in need",
    "loan_l1": "\"Don't worry about it. Here, take {a} NTD.\"",
    "loan_l2": "{name} trusts you. Pay it back within {d} days or the friendship suffers.",
    "repay_say": "You paid {name} back {a} NTD. They trust you even more. (+{g} friendship)",
    "loan_late": "{name} is upset that you are late paying back your loan. (-{g} friendship)",
    "broke_hint": "You are almost broke! A friend of level 2+ might lend you money ({k_friends} = friends list).",
    "pop_title": "You are now \"The Popular One\"!",
    "pop_l1": "{n} people are your friends at level {l} or higher. Everybody on campus knows your name.",
    "pop_l2": "Perks: study groups are {s}% more efficient, friends lend x{m} more with {d} days to repay, and chatting relieves more stress.",
    "pop_l3": "This is now your play style. Keep your friends close - and keep paying your debts!",
    "end_popular": "As \"The Popular One\", half of NTHU comes to see you off at the exam hall. Everybody has your number.",
    "end_style": "Play style: {s}",
    # --- dogs ---
    "p_pet": "Press {k_interact} to pet the dog",
    "p_pet_done": "This dog has had enough pets for today",
    "pet_first": "You pet the dog. It wags its tail, and your stress melts a little.",
    "pet_enough": "The dog has had enough pets for today and trots away happily.",
    # --- settings: mouse sensitivity and keys ---
    "set_saved": "Mouse sensitivity and keys are saved on this computer.",
    "set_mouse": "Mouse sensitivity (how fast the view turns)",
    "set_slower": "-  Slower",
    "set_faster": "Faster  +",
    "set_sens": "{v}x",
    "set_sens_def": "{v}x (default)",
    "set_controls": "Controls",
    "set_keys_btn": "Change keys...",
    # admin powers (the "admin" branch only: nthu3d/admin.py)
    "set_admin": "Admin",
    "set_admin_btn": "Admin powers... ({k_admin})",
    "adm_title": "Admin powers",
    "adm_intro": "Set the weather, make yourself sick or well, see where everybody is - met or not. {k_admin} opens and closes this.",
    "adm_weather_now": "Weather now: {w} (tomorrow brings its own)",
    "adm_health_sick": "Health: sick, {d} more day(s)",
    "adm_health_ok": "Health: well",
    "adm_sec_weather": "Weather",
    "adm_sec_health": "Health",
    "adm_sec_friends": "Friends",
    "adm_sick": "Make me sick ({d} days)",
    "adm_well": "Make me well",
    "adm_friends_on": "[x] Everybody on the map and in the list",
    "adm_friends_off": "[  ] Everybody on the map and in the list",
    "adm_find": "Find {name} ({place})",
    "adm_friend_here": "{name} is here ({place}).",
    "adm_away": "Not around now: {names}.",
    "adm_list_head": "Friends & teachers (admin)",
    "adm_list_row": "{name}: {where}",
    "adm_st_unmet": "{where} - not met yet",
    "adm_unmet_row": "{name} ({role}) - not met yet - {where}",
    "adm_st_typhoon": "at home (typhoon)",
    "adm_st_back": "not around - back {t}",
    "adm_st_tomorrow": "not around until tomorrow",
    "adm_close": "Close",
    "adm_set_weather": "Admin: the weather is now {w}.",
    "adm_set_sick": "Admin: you are sick for {d} days.",
    "adm_set_well": "Admin: you are well again.",
    "keys_title": "Controls",
    "keys_l1": "Click an action, then press its new key (a key already in use swaps with it).",
    "keys_l2": "Esc, the mouse buttons and the wheel stay as they are.",
    "keys_row": "{a}:  {k}",
    "keys_reset": "Default keys",
    "keys_back": "Back",
    "cap_title": "Change key",
    "cap_l1": "Press the new key for: {a}",
    "cap_l2": "Now: {k}.   Esc = cancel",
    "cap_cancel": "Cancel",
    "cap_set": "{a} = {k}",
    "cap_swap": "{a} = {k}  ({b} now uses {o})",
    "keys_reset_done": "Default keys restored.",
    "act_forward": "Walk forward",
    "act_back": "Walk back",
    "act_left": "Step left",
    "act_right": "Step right",
    "act_run": "Run (hold)",
    "act_jump": "Jump / skip a trip",
    "act_sit": "Sit down / stand up",
    "act_interact": "Interact",
    "act_friends": "Friends list",
    "act_menu": "Menu panel",
    "act_map": "Map",
    "act_admin": "Admin powers",
    # How to play (Settings -> How to play...; nthu3d/settings.py GUIDE): "gd_tab_<page>" = its tab, "gd_<page>" = its
    # text (one bullet per line).  The numbers are those of nthu/config.py and nthu/data.py: change them here too
    # (the calendar ones - {n_days}, {n_arc} ... - are filled in from nthu/config.py by tr(): see i18n.NUMS).
    "set_help": "Help",
    "set_guide_btn": "How to play...",
    "gd_title": "How to play  ·  {i}/{n}  ·  {name}",
    "gd_prev": "«  Previous",                  # (not "<": Ursina reads <...> in a text as a colour tag)
    "gd_next": "Next  »",
    "gd_back": "Back to Settings",
    "gd_back_start": "Back",
    "gd_tab_basics": "Basics",
    "gd_basics": (
        "You are a new international student at NTHU. Survive one {n_days}-day semester and pass Midterm 1 (day "
        "{n_mid1}), Midterm 2 (day {n_mid2}) and the Final (day {n_final}) in all your courses: grades and GPA come "
        "out when day {n_days} begins.\n"
        "• Stamina (0-100) is your energy: walking, classes, studying and work use it up, food and sleep bring it back. "
        "At 0 you pass out and lose 3 hours.\n"
        "• Stress (0-100): from 80 on you are burnt out and learn half as well; at 100 you collapse and spend "
        "{n_hosp} in the hospital.\n"
        "• Money (NTD) pays for paperwork, food, cards and fun. Study points decide your scores (see Grades).\n"
        "• The clock runs while you walk around (1 game minute per real second) and stops while a dialog or the big "
        "map is open. Every action (a class, a meal, studying ...) takes game hours.\n"
        "• A day starts at 05:00 in your room in Hsin Dorm and ends when you sleep in your bed. Day 1 is a {n_day1}.\n"
        "• GAME OVER: no ARC card by day {n_arc} (you are deported), or run over by a bus.\n"
        "• First steps: buy an AC card at Service Center 1, right next to Hsin Dorm, so your desk and computer have "
        "power. Then do the quests (see Quests).\n"
        "• Settings > Save game: 3 slots, and an autosave every morning. To carry on later: Load a saved game in the main "
        "menu, or Settings > Load game."),
    "gd_tab_controls": "Controls",
    "gd_controls": (
        "These are your keys now - change them in Settings > Change keys...\n"
        "• {k_move}: walk  ·  hold {k_run}: run (faster, but more tiring; on the Sports Field during PE class it trains you for PE)  ·  "
        "mouse: look around  ·  wheel: zoom\n"
        "• {k_jump}: jump  ·  on a bus ride: skip the trip\n"
        "• {k_sit}: sit down (on the bench or pew in front of you, otherwise on the ground) / stand up\n"
        "• {k_interact}: interact - do what the prompt at the bottom of the screen says: enter or leave a building, "
        "use a bed, desk, counter or seat, talk to someone, pet a dog, rent or return a Ubike, take the bus.\n"
        "• {k_friends}: friends list  ·  {k_timetable}: your timetable  ·  {k_menu}: menu panel (stats, quests, what "
        "you can do here, the log)  ·  {k_map}: big map\n"
        "• Left click a building, its name tag or a place on the map: the way there is drawn in pink - walk it "
        "yourself. Click it again to hide it.\n"
        "• Penalties, free throws: the mouse or {k_move} aims; hold the click or {k_jump}, let go to shoot. The ball "
        "on the Sports Field: walk into it to dribble; near it, hold the click and let go to kick it where you look.\n"
        "• While the menu panel or the map is open the mouse cursor is free: drag with the left button to look "
        "around.\n"
        "• Esc: Settings, or close a dialog.  ·  Any key or click skips a short scene (eating, studying, "
        "sleeping ...)."),
    "gd_tab_places": "Places",
    "gd_places": (
        "Walk up to a door and press {k_interact} to go in; to leave, walk back to the door (EXIT) and press "
        "{k_interact}. Inside, stand by a bed, desk, counter, table or seat and press {k_interact}. The menu panel "
        "({k_menu}) lists what you can do where you are - and why not, if you can't yet. A gold \"!\" over a name tag "
        "marks a place where your next quest can be done.\n"
        "• Hsin Dorm, your room: the bed = sleep; the desk = study, Quests 1 and 5, the computer game. The hall under it "
        "is open: the courtyard on one side; on the other, across the road, a brick path down to XCB's back door.\n"
        "• Service Center 1: the AC card.  ·  Library (study 08:00-23:00): study, Quests 1, 4 and 5.\n"
        "• XCB, all on its ground floor, from left to right: McDonald's (07:00-23:00), a 24 h 7-Eleven (Easy Card, "
        "cheap food), then six stalls (07:00-21:00) - Hao Fu (black curry), the Baozi Shop, Ichi-Ban (bento), Su Ji "
        "Beef Noodles, Seoul Asian Food and Bistro Brunch. Press {k_interact} at the counter you want: food, and part-time "
        "work at every one. The menu panel lists the counter nearest to you.\n"
        "• Canteens Shui Mu (08:00-23:00) and Feng Yun (07:00-21:00).\n"
        "• Gen IV and Shui Mu: FamilyMart (08:00-23:00) - food, part-time work, Easy Card.\n"
        "• Cheng Kung Lake: benches to rest on.  ·  Student Union (09:00-21:00): the clubs.\n"
        "• Physics, EECS and Delta: classes (Timetable).\n"
        "• Gymnasium (08:00-22:00): 1F fitness room, 2F table tennis, 3F volleyball, 4F basketball and free throws - "
        "stairs in the corner. Each sport once a day: less stress, but tiring. PE classes too.\n"
        "• Sports Field (06:00-22:00, west of the campus): a running track round a football pitch - laps of the "
        "track (the line by the way in), football (the centre circle) or penalties (the north goal). PE classes too.\n"
        "• Just inside the school gate: the Post Bank (Quest 4) and the medicine kiosk.\n"
        "• Outside campus: Chunghwa Telecom (Quest 3), Sukiya (17:00-22:00), Big City (11:00-22:00), "
        "the Church (07:00-23:00) and the Hospital.\n"
        "• Nanda: the NIA Immigration Agency (Quest 2).  ·  NIA, Chunghwa and the banks are open 09:00-17:00."),
    "gd_tab_travel": "Getting around",
    "gd_travel": (
        "The world is three separate maps: GuangFu campus, Outside campus (the Outside School stop, by the school "
        "gate) and Nanda. You cannot walk from one to another - past the edge there is only mist. Take the bus.\n"
        "• Bus: GuangFu Campus - Outside School - Nanda Campus, 07:00-23:00, every 10 minutes. Press {k_interact} at "
        "a bus shelter and pick where to go; {k_jump} skips the ride.\n"
        "• Ubike: press {k_interact} at a rack (the yellow marks on the map: XCB, Delta Building, the GuangFu Campus "
        "bus stop, Outside School) to "
        "rent one, ride it with {k_move} - faster and less tiring than walking - and press {k_interact} at any rack "
        "to return it. Park it before you go inside. No Ubikes in heavy rain or a typhoon.\n"
        "• A bus or Ubike ride costs 10 NTD - nothing with an Easy Card (100 NTD at 7-Eleven or FamilyMart).\n"
        "• Click a place, or open the map ({k_map}) and click there, to see the way. If it is on another map, the "
        "way leads to the bus stop you need.\n"
        "• Roads are dangerous! Cross only at a zebra crossing while the pedestrian light shows WALK. A bus kills you "
        "(GAME OVER); a Ubike sends you to the hospital for {n_bike_hosp} (3,000 NTD). Riding into people: +{n_hit_s} "
        "stress, -{n_hit_c} NTD."),
    "gd_tab_quests": "Quests",
    "gd_quests": (
        "Five pieces of paperwork, in this order, and one goal for the whole semester. The menu panel ({k_menu}) "
        "shows which ones are done.\n"
        "• 1. Course selection - on your desk computer or in the Library. Pick 4 or 5 of the 10 courses: with 5 you "
        "study more in all ({n_need_day5} points a day instead of {n_need_day4}) but get +6 on every exam. You get your student card and "
        "your timetable ({k_timetable}).\n"
        "• 2. ARC residence card - NIA Immigration Agency in Nanda, 1,000 NTD, needs Quest 1. Get it BEFORE DAY "
        "{n_arc} or you are deported! (A stay in the hospital moves the deadline back.)\n"
        "• 3. SIM card - Chunghwa Telecom, outside campus, 300 NTD, needs the ARC card. With a phone number the "
        "friends list shows where your friends are.\n"
        "• 4. Bank account - Post Bank or the E.SUN Bank in the Library, needs the ARC card and the phone number. "
        "Your parents' allowance only arrives in a bank account.\n"
        "• 5. Work Permit - on your desk computer or in the Library, 100 NTD, needs Quests 1 and 2. You may then "
        "take part-time jobs.\n"
        "• NIA, Chunghwa Telecom and the banks are open 09:00-17:00 only - plan your bus trips.\n"
        "• 6. Pass every course - each one must end the semester at C- ({n_pass}) or better (see Grades). "
        "The menu panel shows a course in danger in red."),
    "gd_tab_study": "Study & exams",
    "gd_study": (
        "Every course has its own study points and its own score at each exam (the menu panel shows them). Target "
        "per course: {n_need} ({n_need5} with 5 courses).\n"
        "• Desk (2 h) or Library (2 h, better): pick one of your courses and answer 3 questions - wrong answers give "
        "fewer points. One session per course before each exam is enough to pass, two make an A.\n"
        "• Classes (1 h, 3 a week per course): a few study points, and +1 at the next exam of that course (up to "
        "+{n_class_bonus}) - only when you are there at the hours of your timetable (see Timetable). Physics "
        "Building - Calculus, Physics, Chemistry  ·  EECS - Programming, Logic, Discrete Math  ·  Delta - "
        "Mandarin, Economics, Accounting.\n"
        "• Physical Education has no study points and no exam: go to every PE class (see Timetable) - miss one and "
        "you fail PE.\n"
        "• Group study (2 h) is shared over your courses - up to 3x with close friends. Office hours: that "
        "teacher's courses. Coding Club: your EECS courses.\n"
        "• Sick or burnt out (stress 80+): you learn only half as much.\n"
        "• Exams are written on the morning of days {n_exams}; after each one the points of every course start "
        "again from 0.\n"
        "• How the points become a score, a letter grade and your GPA: see Grades."),
    "gd_tab_timetable": "Timetable",
    "gd_timetable": (
        "Day 1 is a {n_day1}: the weekend is for your paperwork, classes start on {n_first_class_wd}, day "
        "{n_first_class}. Courses meet at fixed hours, Monday to Friday, and never clash.\n"
        "• {k_timetable} or the menu panel's Timetable button: your week - today gold, a class you can sit in now "
        "green. The top-left box shows your next class; a reminder pops up {n_early} min before.\n"
        "• A class counts only if you sit down in its classroom ({k_interact} at the seats) from {n_early} min before "
        "to {n_late} min after its start - then you stay until it ends.\n"
        "• PE (twice a week, 2 hours): you must attend EVERY class. To attend, do one sport while it is on - in the "
        "Gymnasium the fitness room (1F), table tennis (2F), volleyball (3F) or basketball (4F); on the Sports Field "
        "laps of the track ({n_pe_m} m of running with {k_run} counts too) or football. No PE on typhoon days; days "
        "in the hospital are excused.\n"
        "• No class on typhoon days or when sick; oversleeping costs the morning's classes.\n"
        "• The hours (a class lasts 1 hour, PE 2):\n"
        "{n_tt}"),
    "gd_tab_grades": "Grades",
    "gd_grades": (
        "Every course gets its own score (0-100) at each exam, from what you did for THAT course since the exam "
        "before.\n"
        "• Exam score = {n_ex_base} + {n_ex_study} × (its study points ÷ the target) + 1 per class of it (up to "
        "+{n_class_bonus}) + {n_five} if you take 5 courses, at most 100. Points above the target count up to "
        "{n_ex_max} of it.\n"
        "• Example - {n_ex}.\n"
        "• Sick at the exam: -30%  ·  burnt out: -15%  ·  in the hospital: -20%. PE has no exam: 100 if you attended every class, failed if you missed one.\n"
        "• After the Final: course score = the average of its 3 exams + a random 0-{n_curve} points, rounded. "
        "Example: {n_final_ex}.\n"
        "• NTHU letter grades (grade points): {n_grades}.\n"
        "• Below C- ({n_pass}) the course is FAILED. Quest 6: pass every course.\n"
        "• GPA = the average of the grade points of your courses (4.3 scale). You also get a title for the way "
        "you played.\n"
        "• The menu panel ({k_menu}) shows each course's points and the target; after an exam, a course that "
        "averages below {n_pass} turns Quest 6 red."),
    "gd_tab_food": "Food & sleep",
    "gd_food": (
        "Stamina goes down as you walk (more when you run or in rain, less on a Ubike), study, work and attend "
        "classes. At 0 you pass out: 3 hours lost and +10 stress (no stress after a sport). A message warns you when it runs low, and you are "
        "asked first before something that would take more than you have left.\n"
        "• Eat (NTD, +stamina): in XCB, the Baozi Shop 50 (+9)  ·  7-Eleven 60 (+10)  ·  Bistro Brunch 70 (+12)  ·  "
        "Seoul Asian Food 90 (+17)  ·  Ichi-Ban 95 (+18)  ·  Hao Fu 110 (+21)  ·  Su Ji Beef Noodles 140 (+26)  ·  "
        "McDonald's 150 (+28); FamilyMart (Gen IV, Shui Mu) 60 (+10)  ·  Shui Mu 85 (+15)  ·  Feng Yun 120 (+23)  ·  "
        "Sukiya 180 (+36). A meal also lowers stress a little. After 3 meals in a day you "
        "are full and get much less from a 4th.\n"
        "• Sleep in your bed in Hsin Dorm to end the day; you wake up at 05:00. In bed before midnight = full stamina, "
        "later only 75 or 60. Before 23:00 sleep also takes away more stress (-25, later -10).\n"
        "• Staying up after midnight adds stress every hour, can make you sick, and you may oversleep until 11:00 the "
        "next day and miss the morning's classes. Not sleeping at all: you collapse at your desk at 05:00.\n"
        "• \"Wait 1 hour\" in the menu panel lets time pass."),
    "gd_tab_stress": "Stress & health",
    "gd_stress": (
        "Classes, studying, work and late nights raise your stress. A warning appears at 90; from 80 on you are burnt "
        "out.\n"
        "• Lower it: sleep and food; a bench by Cheng Kung Lake (sit down and stay - while you sit, the menu panel "
        "offers \"Relax by the lake\"); petting a stray dog; chatting with friends; the Basketball, Guitar and "
        "International clubs; Big City Mall (-35, 300 NTD); the computer game in your room; counselling at the "
        "Hospital (-25, 400 NTD, once a day).\n"
        "• At 100 stress you collapse: {n_hosp} in the hospital and 7,000 NTD (your money can go below zero). The days "
        "go on without you: the allowance arrives and exams are written from the bed (-20%).\n"
        "• You can get sick from late nights, an all-nighter or a bus trip in heavy rain. Sick for 2 days: everything "
        "tires you more, you learn half as much and cannot go to class. Cure: medicine at the kiosk by the school gate "
        "(60 NTD), a doctor at the Hospital (250 NTD), or sleep it off."),
    "gd_tab_money": "Money & jobs",
    "gd_money": (
        "You start with 15,000 NTD. Your parents send {n_allow} NTD on days {n_allow_days} - but only into a bank "
        "account (Quest 4); until you have one, it waits.\n"
        "• Part-time jobs need the Work Permit (Quest 5), one shift a day, at any place that sells food - press "
        "{k_interact} at its counter: XCB's six stalls and Feng Yun 3 h for 450 NTD (start 07:00-18:00), Shui Mu "
        "(08:00-20:00)  ·  McDonald's 4 h for 640 (07:00-19:00)  ·  7-Eleven 4 h for 600 (08:00-22:00), FamilyMart "
        "(08:00-19:00)  ·  Sukiya 3 h for 480 (17:00-19:00). Work is tiring and stressful.\n"
        "• AC card (Service Center 1, 250 NTD): the power of your room. Each day you use the desk or computer costs "
        "10 NTD from the card; top it up there when it runs low. The bed needs no power.\n"
        "• Easy Card (100 NTD, only at 7-Eleven in XCB and the FamilyMarts in Gen IV and Shui Mu): free buses and "
        "Ubikes, otherwise "
        "10 NTD a ride.\n"
        "• Other costs: ARC 1,000  ·  SIM 300  ·  Work Permit 100  ·  a club 300  ·  Big City 300  ·  medicine 60  ·  "
        "doctor 250  ·  counselling 400  ·  hospital 3,000 or 7,000  ·  riding your Ubike into somebody {n_hit_c}.\n"
        "• Broke (under 250 NTD)? A student friend of level 2 or more lends you money. Pay it back within {n_loan} or "
        "the friendship suffers."),
    "gd_tab_friends": "Friends",
    "gd_friends": (
        "5 students and 3 teachers live their own day on campus (the Library, classrooms, canteens, the lake, "
        "clubs ...). People you have not met yet are \"???\". Walk up to someone and press {k_interact}:\n"
        "• Chat (0.5 h): friendship and a little less stress - the first chat of the day counts the most.\n"
        "• Study together (2 h) in the Library, a classroom building, a canteen or the Student Union - with "
        "everyone of them who is there.\n"
        "• Office hours (teachers, 1 h, once a day): a lot of study points for the courses that teacher teaches.\n"
        "• Buy a drink / bring a coffee (60 NTD, once a day): a lot of friendship.\n"
        "• Borrow money when you are broke (students of level 2+); pay it back from the same menu.\n"
        "• Levels: Stranger, Acquaintance, Friendly, Friend, Close friend, Best friend. A club is the fastest way to "
        "get close; friends of level 2+ visit you in the hospital.\n"
        "• {k_friends}: the friends list. With a phone number (Quest 3) it shows where everyone is and draws the "
        "way there.\n"
        "• Reach level 3 with 4 people to become THE POPULAR ONE: better study groups, bigger loans and more "
        "stress relief from chats."),
    "gd_tab_fun": "Clubs & fun",
    "gd_fun": (
        "• Clubs: join up to 2 at the club desk in the Student Union (300 NTD each). A club meets every few days for 2 hours "
        "- the morning log tells you, and the club desk tells you the next meeting day. Its members become your "
        "friends. A meeting may start:\n"
        "– Coding Club, 15:00-18:00: +6 study points for your EECS courses\n"
        "– Basketball Club, 16:00-19:00: -14 stress, but tiring\n"
        "– Guitar Club, 17:00-20:00: -18 stress\n"
        "– International Friends Club, 15:00-18:00: -8 stress, the most friendship\n"
        "• Gymnasium (08:00-22:00, free): the fitness room (1F, -10 stress), table tennis (2F, -6), volleyball (3F, -7) "
        "and basketball (4F, -8) or 10 free throws there (-4, and -0.8 a basket) - an hour each, once a day each, tiring.\n"
        "• Sports Field (free): laps of the track (-6 stress), football (-9) or 5 penalties at the north goal (-4, and "
        "-1.5 a goal). In PE class any of these attends it. A ball lies on the pitch to kick about: -1 stress a goal.\n"
        "• Stray dogs: 3 dogs roam the campus. Press {k_interact} next to one to pet it - your stress melts a "
        "little. Each dog only wants so many pets a day.\n"
        "• Blue Magpie: \"Play games to relax\" on your room computer (2 h). Flap with {k_jump}, {k_forward}, Up or a "
        "click and fly between the stacks of textbooks. Of 3 tries the best one decides how much stress goes away. "
        "Esc stops.\n"
        "• Big City Mall (11:00-22:00): shopping and fun, 2.5 h, 300 NTD, a lot less stress. Its UNIQLO sells clothes: try "
        "them on in the fitting room, buy what you like. At home, the mirror on your wardrobe shows you what you look "
        "like and lets you change into anything you own.\n"
        "• Long Ka (10:00-21:00, north of the main road on the Outside School map): a haircut 350 NTD, hair dye 900 NTD.\n"
        "• Church (07:00-23:00, as the buses run): sit in a pew for the 2-hour sermon (+10 stress, tiring; the last "
        "one starts at 21:00), then take the free meal at the table by the entrance."),
    "gd_tab_weather": "Weather & events",
    "gd_weather": (
        "Every day has its own weather (see the menu panel).\n"
        "• Sunny: normal.  ·  Cloudy: stress rises a little more slowly.\n"
        "• Light rain: walking costs 10% more stamina.\n"
        "• Heavy rain: +25% stamina, no Ubikes, and a bus trip can make you sick.\n"
        "• Strong wind: a Ubike is half as fast and twice as tiring, and a bus trip may blow away your notes "
        "(-1.5 study points of one course).\n"
        "• TYPHOON, a rare day off: no classes or PE, no buses (you cannot leave the map you are on) and no Ubikes. "
        "Shui Mu's canteen, Feng Yun, McDonald's and the Sports Field are closed; XCB's stalls, its 7-Eleven, both "
        "FamilyMarts, the "
        "library and the Gymnasium stay open. A good day to study or catch up on sleep.\n"
        "• Once in a while (a few days apart) somebody stops you: \"Do you follow God?\" Yes = straight to the Church "
        "sermon (with a free meal); No = they walk away.\n"
        "• The allowance, club meeting days, a low AC card and friend level-ups show up as messages - read them all "
        "again in the log of the menu panel ({k_menu})."),
    # the way to a place clicked on the map
    "nav_set": "The way to {name} is drawn on the map in pink - walk there yourself.",
    "nav_off": "Route hidden.",
    "nav_done": "You have arrived: {name}.",
    "nav_here": "You are already at {name}.",
    "nav_pill": "{name} · {m} m",
    "tt_nav": "Click: show the way there (about {m} m)",
    "tt_nav_off": "Click again: hide the way",
    # the three separate maps (GuangFu campus, outside the campus, Nanda): only the bus goes from one to another
    "stop_busstop": "GuangFu Campus bus stop",
    "stop_gate": "Outside School bus stop",
    "stop_nanda": "Nanda Campus bus stop",
    "map_title": "Map · {zone}",
    "t_border": "End of this map ({zone}): you cannot walk on from here. To get to another map, take the bus at the {stop}.",
    "t_border_typhoon": "Typhoon: no buses today, so you cannot leave this map ({zone}).",
    "t_typhoon_nobus": "Typhoon: no buses today, so there is no way to another map ({zone}).",
    "nav_bus": "{name} is on another map ({zone}): you cannot walk there. The way to the {stop} is drawn on the map - take the bus from there.",
    "nav_pill_bus": "{name} · {m} m to the {stop}",
    "nav_pill_board": "{name} · take the bus here",
    "tt_nav_bus": "On another map ({zone}): only the bus goes there. Click: show the way to the {stop}",
    # saving and loading (nthu/savegame.py)
    "set_game": "Game",
    "set_save": "Save game",
    "set_load": "Load game",
    "sv_title_save": "Save game",
    "sv_title_load": "Load game",
    "sv_l_save": "Choose a slot to save your game in. Saves are kept on this computer.",
    "sv_l_load": "Choose a game to carry on with. The autosave is made every morning, when you wake up.",
    "sv_off": "Saving is switched off here.",
    "sv_busy": "You can save once this trip, scene or game is over.",
    "sv_row": "{slot}: {info}",
    "sv_slot_name": "Slot {n}",
    "sv_auto_name": "Autosave",
    "sv_empty": "(empty)",
    "sv_info": "Day {d} {t} · {m} NTD · {place} · saved {when}",
    "sv_back": "Back",
    "sv_over_title": "Save over {slot}?",
    "sv_over_l1": "It holds: {info}",
    "sv_over_yes": "Yes, save over it",
    "sv_load_title": "Load {slot}?",
    "sv_load_l1": "Whatever you have played since that save will be lost.",
    "sv_load_yes": "Yes, load it",
    "sv_saved": "Game saved ({slot}).",
    "sv_failed": "The game could not be saved: the save folder cannot be written.",
    "sv_loaded": "Game loaded ({slot}): day {d}, {t}.",
    "sv_bad": "That save cannot be read.",
    "sv_autosaved": "Autosaved: day {d}.",
    "btn_load_game": "Load a saved game",
    # the computer game in your dorm room (nthu/sim_arcade.py, nthu3d/arcade.py)
    "arc_name": "BLUE MAGPIE",
    "arc_sub": "Fly the magpie between the stacks of textbooks!",
    "arc_ready": "Press {k_jump} or click to start",
    "arc_hint": "{k_jump} / click: flap   ·   Esc: stop playing",
    "arc_try": "Try {i}/{n}",
    "arc_best": "Record {b}",
    "arc_over_title": "Crashed! (try {i}/{n})",
    "arc_over_l1": "Score {s}   ·   best this time {b}   ·   your record {r}",
    "arc_record": "A new record!",
    "arc_over_l2": "Playing takes 2 hours. Your best try decides how much stress it takes away: -{x} so far (-{m} from {f} points on).",
    "arc_again": "Try again ({n} left)",
    "arc_done": "Stop playing",
    "arc_say": "Blue Magpie: best score {b} (record {r}), stress -{x}.",
}

# what people say, by (role, tier): tier 0 = stranger / acquaintance, 1 = friendly / friend, 2 = close / best friend
TALK = {
    ("student", 0): [
        "Oh, hi! Are you new here?",
        "The library gets crowded before exams. Come early!",
        "The Hsinchu wind is crazy today, isn't it?",
        "Have you tried the beef noodles at Su Ji in XCB?",
    ],
    ("student", 1): [
        "Hey, good to see you! Want to study together later?",
        "I heard the midterm questions are tough this year...",
        "Ugh, I barely slept. How about you?",
        "If you ever run out of money, just tell me.",
    ],
    ("student", 2): [
        "You are my favourite person on campus!",
        "Let's get dinner after this. My treat... maybe.",
        "Whatever happens in the exams, we have each other.",
        "I saved you a seat. Obviously.",
    ],
    ("teacher", 0): [
        "Good day. Please read the syllabus before the exam.",
        "Attendance matters. Please come to class.",
        "An international student? Welcome to NTHU.",
    ],
    ("teacher", 1): [
        "Your questions in class were good. Keep it up.",
        "Come to my office hours if anything is unclear.",
        "Don't forget to rest. A tired mind learns nothing.",
    ],
    ("teacher", 2): [
        "I am proud of your progress this semester.",
        "Between us: review chapters 3 and 5 carefully.",
        "Whenever you need advice, my door is open.",
    ],
}

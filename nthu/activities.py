"""Short staged scenes (studying, eating, sleeping ...) that play when you do something."""

import math
import random

from .interiors import CHURCH_MY_SEAT, CHURCH_PEW_Y, DORM_KEYS, DORM_KEYS_D, DORM_MONITOR, dumbbell, int_free, LIB_STUDY, ROOMS
from .rig import FOOT_Y, HEAD_S, PEOPLE_K, SIT_HIP, STAND_HIP, WIDTH_K, make_pose, resize, v_add, v_sub, v_unit
from .social import FRIENDS
from .sportsfield import lane_point, lane_s
from .util import hexrgb, smooth
from .world import BENCH_SEAT_Y, BENCHES


# ====================== ACTIVITY SCENES (what you see while studying, eating, sleeping ...) ======================
ACT_DUR = {"study": 5.2, "game": 4.8, "class": 5.2, "eat": 4.4, "sleep": 7.4, "church": 8.6, "job": 5.4, "q2": 4.0, "q3": 4.0,
           "q4": 4.0, "q5": 4.4, "big": 5.0, "easy": 3.6, "med": 3.4, "lake": 4.4, "wait": 2.8,
           "club_code": 5.2, "club_sport": 5.4, "club_music": 5.4, "club_intl": 4.8, "hospital": 8.4, "doctor": 6.4,
           "counsel": 6.4, "group": 5.2, "office": 4.2, "ac": 3.6, "actop": 3.6,
           "gym_bball": 5.0, "gym_vball": 5.0, "gym_tt": 5.0, "gym_fit": 5.0, "field_run": 6.0, "field_ball": 5.0}
ACT_KIND = {"study": "write", "game": "game", "class": "class", "eat": "eat", "sleep": "sleep", "church": "pray", "job": "work",
            "q2": "paper", "q3": "paper", "q4": "paper", "q5": "type", "big": "shop", "easy": "paper", "med": "med",
            "lake": "bench", "wait": "phone",
            "club_code": "type", "club_sport": "exercise", "club_music": "music", "club_intl": "eat", "hospital": "sleep",
            "doctor": "doctor", "counsel": "counsel", "group": "write", "office": "office", "ac": "paper", "actop": "paper",
            "gym_bball": "exercise", "gym_vball": "volley", "gym_tt": "pingpong", "gym_fit": "lift",
            "field_run": "jog", "field_ball": "football"}
# camera for each scene: (yaw relative to the way he faces, pitch, distance, aim forward of him, aim height)
VIEW_SIDE = (1.3, -1.3, 0.75, -0.75)
VIEW_BACK = (math.pi + 0.55, math.pi - 0.55, math.pi + 1.2, math.pi - 1.2)
VIEW_FRONT = (0.7, -0.7, 1.3, -1.3)
ACT_CAM = {"write": (VIEW_SIDE, 0.5, 5.0, 0.3, 1.0), "game": (VIEW_BACK, 0.42, 4.8, 0.7, 1.1), "class": (VIEW_BACK, 0.5, 6.2, 0.7, 1.1),
           "eat": (VIEW_SIDE, 0.5, 5.0, 0.3, 1.0), "pray": (VIEW_FRONT + VIEW_SIDE, 0.6, 6.0, 0.0, 1.0), "work": (VIEW_FRONT + VIEW_SIDE, 0.45, 5.4, 0.3, 1.1),
           "paper": (VIEW_SIDE + VIEW_FRONT, 0.45, 5.4, 0.5, 1.1), "type": (VIEW_BACK, 0.5, 4.8, 0.7, 1.1), "shop": (VIEW_FRONT, 0.4, 6.0, 0.0, 1.1),
           "med": (VIEW_FRONT, 0.35, 5.0, 0.0, 1.2), "bench": (VIEW_FRONT + VIEW_SIDE, 0.4, 6.4, 0.0, 1.0), "phone": (VIEW_FRONT, 0.35, 5.6, 0.0, 1.1),
           "estand": (VIEW_FRONT, 0.4, 5.2, 0.0, 1.1), "office": (VIEW_SIDE, 0.36, 5.4, 0.55, 1.55),
           "exercise": (VIEW_FRONT + VIEW_SIDE, 0.38, 6.2, 0.3, 1.0), "music": (VIEW_FRONT + VIEW_SIDE, 0.4, 5.4, 0.3, 1.0),
           "volley": (VIEW_FRONT + VIEW_SIDE, 0.34, 6.0, 0.5, 1.2), "pingpong": (VIEW_SIDE + VIEW_BACK, 0.45, 5.2, 1.0, 0.9),
           "lift": (VIEW_FRONT + VIEW_SIDE, 0.36, 5.0, 0.0, 1.0),
           "sleep": ((0.95, 0.6, 0.3, 0.05, -0.35, -0.7), 0.58, 4.4, -0.42, 0.72),
           "doctor": (VIEW_SIDE, 0.28, 4.2, 0.42, 1.15), "counsel": (VIEW_SIDE, 0.34, 4.6, 0.8, 0.85),
           "jog": ((1.15,), 0.32, 6.0, 0.8, 1.0), "football": (VIEW_FRONT + VIEW_SIDE, 0.34, 5.6, 0.4, 0.8)}
# scenes with their own caption (by action tag) instead of the one of their kind
ACT_TAG_TITLE = {"club_code": "Coding club meeting...",
                 "club_sport": "Basketball practice...",
                 "club_music": "Guitar jam...",
                 "club_intl": "International food party...",
                 "hospital": "Resting in the hospital...",
                 "group": "Studying together...",
                 "office": "At the teacher's office hours...",
                 "ac": "Buying an AC card...",
                 "actop": "Topping up the AC card...",
                 "counsel": "Talking to the counsellor...",
                 "doctor": "Seeing the doctor...",
                 "gym_bball": "Shooting hoops...",
                 "gym_fit": "Working out in the fitness room...",
                 "field_run": "Running laps on the track...",
                 "field_ball": "Playing football..."}
ACT_TITLE = {"write": "Studying hard...", "game": "Playing games...",
             "class": "In class...", "eat": "Eating...", "estand": "Eating...",
             "sleep": "Sleeping...", "pray": "Listening to the sermon...",
             "work": "Working your shift...", "paper": "Handling the paperwork...",
             "type": "Filling in the forms...", "shop": "Shopping...",
             "med": "Taking medicine...", "bench": "Relaxing by the lake...",
             "phone": "Waiting...", "exercise": "Working out...",
             "music": "Playing music...", "office": "At the teacher's office hours...",
             "volley": "Playing volleyball...", "pingpong": "Playing table tennis...", "lift": "Working out...",
             "jog": "Running...", "football": "Playing football..."}
ACT_WORDS = {"write": ["E=mc2", "f(x)", "x+y", "A+", "42", "a2+b2"],
             "game": ["GG", "+100", "combo!", "level up", "pew pew"],
             "class": ["notes", "A+", "hmm?", "ok!"],
             "eat": ["yum", "mmm", "*munch*"],
             "sleep": ["z", "Z", "z"],
             "pray": ["la~", "amen", "~"],
             "work": ["beep", "$", "next!"],
             "paper": ["stamp!", "form", "ok"],
             "type": ["tap", "form", "submit"],
             "shop": ["$", "sale!", "-300"],
             "med": ["gulp", "ah", "+"],
             "counsel": ["...", "I see", "it's okay", "breathe...", "you can do it"],
             "bench": ["~", "ah...", "relax"],
             "phone": ["...", "hmm", "yawn"],
             "exercise": ["swish!", "pass!", "go go!"],
             "music": ["la la", "do re mi", "encore!"],
             "office": ["?", "I see!", "aha!", "notes"],
             "volley": ["bump!", "set!", "mine!", "spike!"],
             "pingpong": ["ping", "pong", "11-9!", "nice shot"],
             "lift": ["8...9...10", "+1 rep", "burn!", "hff"],
             "jog": ["huff", "puff", "one more lap!"],
             "football": ["nice touch!", "ole!", "goal!"]}


K = PEOPLE_K                                    # (how big people are: what is held in the hands, or near the body,
#                                                 is placed for that size; tables, counters and seats are not)
KW = WIDTH_K                                    # (... and how wide: where the feet go sideways, under the hips)
WORLD_PROPS = {"write", "game", "type", "class", "eat", "work", "paper", "pingpong"}   # (what is used lies on a table: it
#                                                 does not come nearer to a smaller body, like what is in the hands)


def sit_legs(zf=0.5):
    return ((("ik", (0.2 * KW, 0.05, zf * 0.85), (0.0, 0.3, 1.0))), (("ik", (-0.2 * KW, 0.05, zf * 0.85), (0.0, 0.3, 1.0))))


SIT_FOOT_Z = 0.45 * 0.85                       # where the feet are, sitting on a pew (sit_legs(0.45))
PRAY_HYMN, PRAY_RISE = (0.38, 0.56), 0.06       # the sermon's hymn (parts of the scene): stand up, sit down again in this
PRAY_STEP = 0.48                                # standing for it this far forward: before the seat (its front edge 0.31)


def cam_beside_wall(r, tx, tz, hz, yaw, m=0.25):
    """Would the camera of a scene in room r - hz from its target (tx, tz) the way yaw says, as it sways (update_act) -
    go beyond a wall (or within m of it: its near plane, render_interior.NEAR_IN, would) while it looks along the wall,
    not through it into the room?  Then the outside of the room shows beside the wall (a wall you look through from
    beyond is fine: its face looks the other way)."""
    for sway in (-0.12, 0.0, 0.12):
        sy, cs = math.sin(yaw + sway), math.cos(yaw + sway)
        ex, ez = tx + sy * hz, tz + cs * hz
        for beyond, into in ((ex - r["w"] / 2 + m, sy), (-ex - r["w"] / 2 + m, -sy), (ez - r["d"] / 2 + m, cs),
                             (-ez - r["d"] / 2 + m, -cs)):
            if beyond > 0.0 and into < 0.6:
                return True
    return False


NEAR_VIEW = (0.6, 0.7, 3.0)                     # a scene's camera where every usual view is blocked: this pitch, this
#                                                 much of its distance (from behind you too), what that costs (its score)


def scene_camera(r, cam, tgt, head, see=()):
    """(yaw, distance, pitch) of the camera of a scene in room r - cam = (angles, pitch, distance) of ACT_CAM - that
    looks at tgt (x, y, z), you facing head: of those angles, the one that keeps it inside the room and sees you (no
    wall, post or curtain in between, nor in front of the points of see) - nearer, over your shoulder too (NEAR_VIEW),
    where all of them look past something (a shop's sign).  Nearer where it would still stand outside a wall it looks
    along (the outside of the room would show): the way it can stay farthest off - from behind you, over your
    shoulder, when even that cannot (a seat facing a wall)."""
    offs, pitch0, dist0 = cam
    tx, ty, tz = tgt
    best, (yaw, dist, pitch) = -1e9, (head + offs[0], dist0, pitch0)
    back = tuple(o for o in VIEW_BACK if o not in offs)
    views = [(pitch0, dist0, 0.0, offs), (max(pitch0, NEAR_VIEW[0]), dist0 * NEAR_VIEW[1], NEAR_VIEW[2], tuple(offs) + back)]
    for pv, dv, cost, ways in views:
        if cost and best > -5.0:                                # (the usual view sees it all)
            break
        hz, cy_ = dv * math.cos(pv), ty + dv * math.sin(pv)
        for o in ways:
            cx_, cz_ = tx + math.sin(head + o) * hz, tz + math.cos(head + o) * hz
            sc = min(r["w"] / 2 - 0.5 - abs(cx_), r["d"] / 2 - 0.5 - abs(cz_)) - cost
            if view_blocked(r, (cx_, cy_, cz_), tgt):
                sc -= 100.0
            sc -= 10.0 * sum(view_blocked(r, (cx_, cy_, cz_), p) for p in see)
            if sc > best + 0.3:
                best, yaw, dist, pitch = sc, head + o, dv, pv
    hz = dist * math.cos(pitch)
    if not cam_beside_wall(r, tx, tz, hz, yaw):
        return yaw, dist, pitch
    for ways in (offs, [math.pi - o for o in offs]):            # (the same side of you, from behind)
        far, pick = -1.0, None
        for o in ways:
            sy, cs = math.sin(head + o), math.cos(head + o)
            h2 = min(hz, (r["w"] / 2 - 0.7 - tx * math.copysign(1.0, sy)) / max(abs(sy), 1e-6),
                     (r["d"] / 2 - 0.7 - tz * math.copysign(1.0, cs)) / max(abs(cs), 1e-6))
            eye = (tx + sy * h2, ty + h2 * math.tan(pitch), tz + cs * h2)
            if h2 >= 2.0 and h2 > far + 0.3 and not view_blocked(r, eye, tgt):
                far, pick = h2, (head + o, max(2.6, h2 / math.cos(pitch)), pitch)
        if pick:
            return pick
    return yaw, dist, pitch


def view_blocked(r, cam, tgt):
    """Is something of room r - a wall, a post, a shelf, a curtain (not a table, a stool, a counter top: lower than the
    line) - between the scene camera at cam and the point it looks at, tgt (x, y, z)?"""
    for it in r["items"]:
        if it[4] <= 0.3:
            continue
        u0, u1 = 0.0, 0.97                                      # (the part of the line inside the box: however thin it is)
        for k, (lo, hi) in enumerate(((it[0] - it[2] / 2, it[0] + it[2] / 2), (it[6], it[6] + it[4]), (it[1] - it[3] / 2, it[1] + it[3] / 2))):
            d = tgt[k] - cam[k]
            if abs(d) < 1e-9:
                if not lo <= cam[k] <= hi:
                    break
                continue
            a, b = (lo - cam[k]) / d, (hi - cam[k]) / d
            u0, u1 = max(u0, min(a, b)), min(u1, max(a, b))
            if u0 > u1:
                break
        else:
            return True
    return False


def at_mouth(J0):
    return v_add(v_add(J0["head"], J0["hf"], 0.34 * HEAD_S), J0["hu"], -0.16 * HEAD_S)


DOCTOR = {"doctor": (0.86, 0.0), "counsel": (1.6, 0.45)}   # how far away who comes to see you is, the seat you both sit on
JOG_SPEED = 5.0                                 # metres a second the runner of the "laps" scene goes round the track
NEAR_TABLE = 0.10                               # what is on the table (keyboard, bowl, notes) lies this much nearer the
#                                                 edge: within reach of these arms (still on the table)
SEAT_FRONT = 0.19                               # at a table: the hips at most this far forward of the middle of the seat
# the paperwork at a counter (pose_paper, pose_the_clerk): you stand PAPER_GAP from it, lay your form on it and push it
# over; the clerk draws it in, stamps it twice and pushes it back - with the card you came for on it (CARDS: its colour)
PAPER_GAP = 0.30
CARDS = {"q2": (214, 232, 220), "easy": (64, 140, 214), "ac": (236, 190, 60), "actop": (236, 190, 60)}
FORM_W, FORM_L = 0.21, 0.28                     # the form (A4), lying across the counter
PALM = 0.08, 0.16                               # a hand on something lying flat: this far above it, behind where it touches
STAMP = (0.105, 0.06)                           # the stamp: its height (base, handle, knob), the width of its base
SPOON = 0.13                                    # from the grip of a hand (where its arm reaches) to the bowl of its spoon
INK = (200, 40, 46)
# a dumbbell (one of the rack's: interiors.dumbbell) in the space of a closed hand (nthu3d/humans.py hands(): along the bar
# towards the thumb, ahead, out of the back of the hand)
DUMBBELL = [("bar", (a, 0.0, 0.0), (b, 0.0, 0.0), w, hexrgb(col)) for a, b, w, col in dumbbell()]
# a table tennis bat in the same space: the grip, the blade on the side of the thumb, red ahead and black behind
PADDLE = [("bar", (-0.05, 0.0, 0.0), (0.065, 0.0, 0.0), 0.028, (150, 100, 60)),
          ("bar", (0.13, 0.0, 0.0), (0.13, 0.008, 0.0), 0.155, (200, 40, 40)), ("bar", (0.13, -0.008, 0.0), (0.13, 0.0, 0.0), 0.155, (34, 34, 38))]


def paper_bag(w, h, col):
    """A shopping bag that hangs from a closed hand (in metres from the middle of the fist: x sideways, y up, z ahead): two
    strings through the fist, the bag under them, its wide side along the leg, a white label on both sides."""
    top, d = -0.12, 0.12
    out = [("box", 0.0, 0.0, d, w, h, top - h, col), ("box", 0.0, 0.0, d + 0.004, 0.45 * w, 0.3 * h, top - 0.68 * h, (250, 250, 250))]
    for x in (-1, 1):
        line = [(x * 0.055, top - 0.03, -0.075), (x * 0.012, -0.012, -0.048), (x * 0.006, 0.0, 0.0), (x * 0.012, -0.012, 0.048), (x * 0.055, top - 0.03, 0.075)]
        out += [("bar", p, q, 0.008, (246, 240, 226)) for p, q in zip(line, line[1:])]
    return out


BAGS = paper_bag(0.32, 0.36, (222, 90, 150)), paper_bag(0.34, 0.40, (70, 160, 220))


def hymn_book(c, half, k):
    """An open book, its middle at c, its sides `half` from there (in the hands: pose_pray), the far edge a little up: a
    red cover, two pages, lines on them.  k: how big you are (the props' places come nearer by it, their widths do not)."""
    d, n = (0.0, 0.208, 0.978), (0.0, 0.978, -0.208)            # (up the page, out of it)

    def slab(x, w, low, high, near, far, col):
        p, q = (v_add(v_add(v_add(c, (1.0, 0.0, 0.0), x), n, 0.5 * (low + high)), d, e) for e in (near, far))
        return ("ob", p, q, w * k, high - low, col)
    out = [slab(0.0, 2.0 * half, -0.007, -0.003, -0.105, 0.105, (112, 30, 38))]
    for x in (-0.5 * half, 0.5 * half):
        out.append(slab(x, half - 0.012, -0.003, 0.007, -0.099, 0.099, (244, 240, 226)))
        out += [slab(x, half - 0.044, 0.006, 0.008, 0.0675 - 0.034 * i, 0.0725 - 0.034 * i, (150, 146, 138)) for i in range(5)]
    return out


def span(u, a, b):
    """0 .. 1 (eased) while u goes from a to b."""
    return smooth((u - a) / (b - a))


def mix3(p, q, k):
    return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k, p[2] + (q[2] - p[2]) * k)


def paper_plan(st, u):
    """The paperwork at a counter at u (0 .. 1) of the scene, all in your local space (x to your left, y up, z ahead;
    the clerk stands at z = D, facing you): where your right hand, the clerk's two hands and the form are, how far you
    and the clerk reach and look down, and what lies about (the form, its stamp mark, the card, the stamp, its pad)."""
    R, TY = st["reach"], st["top_y"]
    cl = st["clerk"]
    D, Rc = cl["dist"], cl["reach"]
    yf = TY + 0.004                                             # (the form lying on the counter)
    z1 = R + 0.22                                               # laid down
    z2 = R + 0.30 + PALM[1]                                     # as far as you push it
    z3 = max(z2, D - Rc - 0.28 - PALM[1])                       # as far as the clerk reaches for it
    z4 = max(z3, D - Rc - 0.20 - PALM[1])                       # in front of the clerk, to be stamped
    fx = -0.03
    hold = (fx, TY + 0.20, R + 0.12)                            # the form in your hand, up to look at it
    # -- the form: in your hand, laid down and pushed over, sliding on, drawn in; pushed back, picked up
    tilt = 0.0
    if u < 0.12:
        k = span(u, 0.0, 0.12)
        fz, fy = hold[2] + (z1 - hold[2]) * k, hold[1] + (yf - hold[1]) * k
        tilt = 0.45 * (1.0 - k)
    elif u < 0.95:
        fy = yf
        if u < 0.26:
            fz = z1 + (z2 - z1) * span(u, 0.12, 0.26)
        elif u < 0.34:
            fz = z2 + (z3 - z2) * span(u, 0.26, 0.34)
        elif u < 0.86:
            fz = z3 + (z4 - z3) * span(u, 0.34, 0.46)
        elif u < 0.91:
            fz = z4 + (z3 - z4) * span(u, 0.86, 0.91)
        else:
            fz = z3 + (z2 - z3) * span(u, 0.91, 0.95)
    else:
        k = span(u, 0.95, 1.0)
        fz, fy, tilt = z2 + (hold[2] - z2) * k, yf + (hold[1] - yf) * k, 0.55 * k
    sa, ca = math.sin(tilt), math.cos(tilt)

    def on_form(x, along, up=0.0):                              # a point of the form (x sideways, along it to the far edge)
        return (fx + x, fy + along * sa + up * ca, fz + along * ca - up * sa)
    mine = on_form(0.0, -PALM[1] + 0.02, PALM[0])               # your hand on its near half
    theirs = (fx + 0.02, yf + PALM[0], fz + PALM[1])            # the clerk's on the far half
    # -- your right hand: on the form, back on the counter, out for the form again
    rest = (-0.18, TY + PALM[0], R + 0.05)
    if u < 0.26 or u >= 0.95:
        me = mine
    elif u < 0.34:
        me = mix3(mine, rest, span(u, 0.26, 0.34))
    elif u < 0.88:
        me = rest
    else:
        me = mix3(rest, mine, span(u, 0.88, 0.95))
    # -- the clerk's right hand: out for the form, the stamp, two stamps, the stamp put back, the form pushed back
    c_rest = (0.17, TY + PALM[0], D - Rc - 0.06)
    pad = (0.27, TY, D - Rc - 0.15)                             # (on the clerk's right, away from a computer)
    mark = on_form(0.03, -0.045)
    grip = (0.0, STAMP[0] + 0.02, -0.07)                        # from the bottom of the stamp to the hand round its knob
    lift = 0.14 * (1.0 - max(0.0, 1.0 - abs(u - 0.63) / 0.035) - max(0.0, 1.0 - abs(u - 0.74) / 0.035))
    stamp = (pad[0], pad[1] + 0.012, pad[2])
    if u < 0.24:
        cr = c_rest
    elif u < 0.46:
        cr = mix3(c_rest, theirs, span(u, 0.24, 0.33))
    elif u < 0.80:
        at_pad = (stamp[0] + grip[0], stamp[1] + grip[1], stamp[2] - grip[2])
        over = (mark[0], yf + 0.003 + lift, mark[2])
        if u < 0.50:
            cr = mix3(theirs, at_pad, span(u, 0.46, 0.50))
        else:
            b = mix3(stamp, over, span(u, 0.50, 0.56))
            stamp = b
            cr = (b[0] + grip[0], b[1] + grip[1], b[2] - grip[2])
    elif u < 0.86:
        at_pad = (stamp[0] + grip[0], stamp[1] + grip[1], stamp[2] - grip[2])
        over = (mark[0], yf + 0.003 + 0.14, mark[2])
        k = span(u, 0.80, 0.84)
        stamp = mix3(over, stamp, k)
        cr = (stamp[0] + grip[0], stamp[1] + grip[1], stamp[2] - grip[2]) if k < 1.0 else mix3(at_pad, theirs, span(u, 0.84, 0.87))
    elif u < 0.91:
        cr = theirs
    else:
        cr = mix3(theirs, c_rest, span(u, 0.91, 0.97))
    steady = 0.48 < u < 0.82                                    # (the left hand holds the form down while it is stamped)
    c_left = (fx - 0.07, yf + PALM[0], fz + PALM[1] - 0.02) if steady else (-0.2, TY + PALM[0], D - Rc - 0.06)
    # -- what lies about
    white, wood = (246, 246, 240), (130, 84, 52)
    near, far = on_form(0.0, -FORM_L / 2), on_form(0.0, FORM_L / 2)
    props = [("ob", near, far, FORM_W, 0.004, white),
             ("box", pad[0], pad[2], 0.1, 0.075, 0.012, TY, (52, 40, 44)), ("box", pad[0], pad[2], 0.08, 0.055, 0.002, TY + 0.012, INK),
             ("cyl", stamp[0], stamp[2], STAMP[1], 0.025, stamp[1], (196, 46, 50)),
             ("cyl", stamp[0], stamp[2], 0.026, 0.06, stamp[1] + 0.025, wood),
             ("ball", stamp[0], stamp[2], 0.038, stamp[1] + 0.078, wood)]
    if u > 0.63:                                                # its red mark, once it is stamped
        props.append(("ob", on_form(0.03, -0.07, 0.003), on_form(0.03, -0.02, 0.003), 0.05, 0.002, INK))
    card = CARDS.get(st.get("tag"))
    if card and (u > 0.86 or st.get("tag") == "actop"):         # the card you came for (topped up: yours, there and back)
        props.append(("ob", on_form(-0.035, 0.02, 0.006), on_form(-0.035, 0.074, 0.006), 0.086, 0.004, card))
    return dict(me=me, clerk=(c_left, cr), reach=(me[2] - R) / 0.30, c_reach=(D - cr[2] - Rc) / 0.28,
                look=0.5 if u > 0.95 else 0.32, c_look=0.5 if 0.34 < u < 0.86 else 0.18,
                c_talk=u < 0.18 or u > 0.88, props=props)


def kk(x, y, z):
    """A point near a person standing on the ground, given for the bodies at size 1 (rig.PEOPLE_K)."""
    return (x * K, y * K, z * K)


def kf(x, y, z):
    """Where a foot goes, given for the bodies at size 1: sideways as wide as the people are (rig.WIDTH_K - under the
    hips), up and forward as long as they are (rig.PEOPLE_K)."""
    return (x * KW, y * K, z * K)


class ActMixin:
    """Short staged scenes: the world pauses, a camera shows you doing the activity, then its effects are applied."""

    # ---------- finding where to put him ----------
    def find_seat(self, key, near):
        r = ROOMS[key]
        tops = [it for it in r["items"] if it[6] >= 0.55 and it[4] <= 0.12 and it[6] + it[4] <= 0.9   # (tables: not the high
                and (it[2] >= 0.9 or (it[3] >= 0.9 and it[2] >= 0.7 and it[7]))]   # counters, for people this size; a solid
        #                                                         desk may run north - south: Hsin Dorm's, along the wall)
        best = None
        for it in r["items"]:
            if not (abs(it[2] - 0.42) < 0.01 and abs(it[3] - 0.42) < 0.01 and abs(it[4] - 0.5) < 0.01):
                continue
            sx, sz = it[0], it[1]
            if any(n[6] and math.hypot(n[0] - sx, n[1] - sz) < 0.5 for n in r["npcs"]):
                continue
            tgt = None
            for tp in tops:
                nx = max(tp[0] - tp[2] / 2, min(sx, tp[0] + tp[2] / 2))
                nz = max(tp[1] - tp[3] / 2, min(sz, tp[1] + tp[3] / 2))
                d = math.hypot(nx - sx, nz - sz)
                if d < 0.9 and (tgt is None or d < tgt[0]):
                    tgt = (d, nx, nz, tp)
            if not tgt:
                continue
            dn = math.hypot(sx - near[0], sz - near[1])
            if best is None or dn < best[0]:
                best = (dn, sx, sz, tgt)
        if not best:
            return None
        _d, sx, sz, (d, nx, nz, tp) = best
        head = math.atan2(nx - sx, nz - sz)
        reach = max(0.35, d)
        small = 1.0 - self.me_k
        shift = max(-0.08, min(SEAT_FRONT, reach - 0.30 + 1.3 * small))     # (small people sit up to the front of the chair,
        sx, sz = sx + math.sin(head) * shift, sz + math.cos(head) * shift      # near the table, to reach it - still on it)
        return dict(pos=(sx, sz), head=head, reach=reach - shift, top_y=tp[6] + tp[4], seat_h=0.5)

    def counter_ahead(self, key, pos, head, default=(0.55, 1.06)):
        """(distance to the counter in front of him, height of its top) - or default, with none within 1.65 m."""
        r = ROOMS[key]
        fx, fz = math.sin(head), math.cos(head)
        for i in range(4, 34):
            d = i * 0.05
            px, pz = pos[0] + fx * d, pos[1] + fz * d
            for it in r["items"]:
                if 0.85 <= it[4] <= 1.3 and it[7] and abs(px - it[0]) <= it[2] / 2 and abs(pz - it[1]) <= it[3] / 2:
                    return d - 0.02, it[4] + 0.06
        return default

    def player_facing(self):
        return (self.cam.fyaw + math.pi) if self.cam.fp else self.pl_head

    def office_spot(self, key, walk):
        """Office hours: stand 1.1 m in front of the teacher you are talking to (the nearest one), facing them - and
        the teacher turns to you.  None when no teacher is here."""
        best = None
        for f in self.people_now:
            if FRIENDS[f["fid"]]["role"] == "teacher":
                d = math.hypot(f["x"] - walk[0], f["z"] - walk[1])
                if best is None or d < best[0]:
                    best = (d, f)
        if best is None:
            return None
        f = best[1]
        npcs = ROOMS[key]["npcs"] if key else []
        a0 = math.atan2(walk[0] - f["x"], walk[1] - f["z"])        # from the teacher towards you
        for da in (0.0, 0.5, -0.5, 1.0, -1.0, 1.6, -1.6, 2.4, -2.4, math.pi):
            px, pz = f["x"] + math.sin(a0 + da) * 1.1, f["z"] + math.cos(a0 + da) * 1.1
            if key and not int_free(key, px, pz, 0.3):
                continue
            if any(math.hypot(n[0] - px, n[1] - pz) < 0.6 for n in npcs):
                continue
            head = math.atan2(f["x"] - px, f["z"] - pz)
            return dict(pos=(px, pz), head=head, reach=0.5, top_y=1.0,
                        teacher=dict(fid=f["fid"], x=f["x"], z=f["z"], head=head + math.pi))
        return None

    def build_stage(self, kind, place=None):
        """Where he is and what the room offers for this activity (None = no scene, just do it).  place = whose action
        it is, when the room has the counters of several (interiors._mk owners)."""
        key = self.room                                         # (the room of the floor you are on)
        walk = (float(self.walk_pos[0]), float(self.walk_pos[1]))
        st = dict(kind=kind, s=1.0, room=key)
        fixed = ROOMS[key]["stages"].get(kind) if key else None
        if fixed:                                               # the room says where this is done (the Gymnasium)
            st.update(pos=fixed[:2], head=fixed[2], reach=0.6, top_y=1.0)
            x, z, h = fixed[:3]
            if kind in DOCTOR:                                  # (who comes to see you, opposite you)
                d, seat = DOCTOR[kind]
                ox, oz = x + math.sin(h) * d, z + math.cos(h) * d
                st.update(doctor=(ox, oz, h + math.pi), seat_h=seat, see=[(px, y, pz) for px, pz in ((x, z), (ox, oz)) for y in (0.3, 0.9, 1.6)])
            return st
        if kind == "jog":                                       # laps of the track: from the point of lane 1 nearest
            s0 = lane_s(*walk)                                  # you, on round it (update_act)
            x, z, h = lane_point(s0)
            st.update(pos=(x, z), head=h, reach=0.6, top_y=1.0, lap=s0)
            return st
        if kind == "sleep":
            bed = ROOMS[key]["bed"] if key else None
            if bed is None:                                     # only rooms with a bed (your dorm room, the hospital)
                return None
            x, z = bed                                          # (nothing may stand before the pillow, the middle, the foot)
            by, bw = ROOMS[key]["bed_y"], ROOMS[key]["bed_w"]   # (a loft bed: up there, narrower)
            st.update(pos=bed, head=0.0, bed_y=by, bed_w=bw,
                      see=[(x + dx, by + 0.4, z + dz) for dx in (-bw / 2 - 0.01, bw / 2 + 0.01) for dz in (-1.1, -0.2, 0.9)])
            return st
        if kind == "pray":
            if key != "church":
                return None
            sx, sz = (self.seated[1], self.seated[2]) if isinstance(self.seated, tuple) else CHURCH_MY_SEAT
            st.update(pos=(sx, sz + 0.06), head=math.pi, seat_h=CHURCH_PEW_Y, reach=0.9, top_y=0.95, seat=(sx, sz), aisle=(math.copysign(0.45, sx), sz))
            return st
        if kind == "bench":
            if not isinstance(self.seated, int):
                kind = st["kind"] = "phone"
            else:
                bx, bz, by = BENCHES[self.seated]
                st.update(pos=(bx, bz), head=by, seat_h=BENCH_SEAT_Y, reach=0.6, top_y=0.7)
                return st
        if kind == "office":                                    # face the teacher you came to see
            spot = self.office_spot(key, walk)
            if spot:
                st.update(spot)
                return st
            kind = st["kind"] = "paper"                         # (no teacher in sight: the paperwork scene)
        sitting = kind in ("write", "game", "class", "eat", "type")
        if sitting and key:
            near = {"class": (0.0, 2.2)}.get(kind, walk)
            if kind == "write" and key == "library":
                near = LIB_STUDY
            seat = self.find_seat(key, near)
            if seat:
                st.update(seat)
                if key == "dorm" and kind in ("game", "type", "write"):
                    st["monitor"] = DORM_MONITOR
                    st["keys"] = math.hypot(DORM_KEYS[0] - st["pos"][0], DORM_KEYS[1] - st["pos"][1])   # (its keyboard)
                    st["under"] = ROOMS[key]["bed_y"] + 0.22                # (the underside of the loft over the desk)
                return st
        if kind in ("game", "write", "class", "type") and key is None:
            return None
        if kind in ("write", "game", "class", "type") and not sitting:
            return None
        if kind == "eat":                                       # no free stool: eat standing up
            if key is None:
                return None
            kind = st["kind"] = "estand"
        if kind in ("work", "paper") and key:
            r = ROOMS[key]
            clerks = [n for n, o in zip(r["npcs"], r["owners"]) if not n[6] and o in (None, place)]
            clerks = [n for n in clerks if self.counter_ahead(key, n[:2], n[2], None)] or clerks   # (behind a counter:
            if clerks:                                          #  not somebody waiting in the room)
                n = min(clerks, key=lambda c_: math.hypot(c_[0] - walk[0], c_[1] - walk[1]))
                h = n[2]
                if kind == "work":                              # stand beside the clerk, behind the counter
                    for sgn in (1.0, -1.0):
                        pos = (n[0] + math.cos(h) * 1.3 * sgn, n[1] - math.sin(h) * 1.3 * sgn)
                        if not any(math.hypot(o[0] - pos[0], o[1] - pos[1]) < 0.9 for o in r["npcs"]):
                            break
                    head = h
                else:                                           # stand in front of the window, facing the clerk
                    pos = (n[0] + math.sin(h) * 2.0, n[1] + math.cos(h) * 2.0)
                    head = h + math.pi
                reach, top = self.counter_ahead(key, pos, head)
                theirs = self.counter_ahead(key, n[:2], h, None) if kind == "paper" else None
                if theirs and self.counter_ahead(key, pos, head, None):
                    step = max(0.0, reach - PAPER_GAP)          # (up to the counter, to hand the form over)
                else:
                    step = min(1.0 - self.me_k, max(0.0, reach - 0.34))      # (a smaller person stands nearer to it)
                pos = (pos[0] + math.sin(head) * step, pos[1] + math.cos(head) * step)
                st.update(pos=pos, head=head, reach=reach - step, top_y=top)
                if theirs:                                      # the clerk serves you (pose_the_clerk), opposite you
                    d = math.hypot(n[0] - pos[0], n[1] - pos[1])
                    st.update(clerk=dict(i=next(i for i, m in enumerate(r["npcs"]) if m is n), dist=d, reach=theirs[0]),
                              aim=d * 0.5)
                return st
        pos, head = walk, self.player_facing()
        if key:
            reach, top = self.counter_ahead(key, pos, head)
        else:
            reach, top = 0.6, 1.0
        st.update(pos=pos, head=head, reach=reach, top_y=top)
        if kind in ("write", "game", "class", "type", "pray"):
            kind = st["kind"] = "phone"
        return st

    # ---------- the poses ----------
    @property
    def stoop(self):
        """How much farther somebody smaller bends over a table, to reach what lies on it."""
        return 2.0 * (1.0 - self.me_k)

    def pose_write(self, st, t, u):
        R, TY = st["reach"], st["top_y"]
        N = R                                                   # (the notebook's near edge at N + 0.17: at the dorm desk
        if "keys" in st:                                       #  it lies beyond the keyboard, not on it - the hands
            N = max(R, st["keys"] + DORM_KEYS_D / 2 + 0.02 - 0.17)   #  stay where they reach)
        lean, nod = 0.46 + 0.03 * math.sin(t * 0.9) + 0.4 * self.stoop, 0.62 + 0.1 * math.sin(t * 0.6)    # (not the face on the page)
        wr = (-0.12 + 0.09 * math.sin(t * 6.0), TY + 0.09, R + 0.30 + 0.04 * math.cos(t * 8.0))
        lh = (0.30, TY + 0.09, R + 0.26)
        J = make_pose(hip=(0.0, st["seat_h"] + 0.12, 0.0), lean=lean, nod=nod,
                      arms=(("at", lh, (0.5, -1.0, -0.3)), ("at", wr, (-0.5, -1.0, -0.3))), legs=sit_legs(0.5))
        pencil = ("bar", (wr[0], wr[1] - 0.04, wr[2] + 0.03), (wr[0] + 0.02, TY + 0.035, wr[2] + 0.16), 0.014, (240, 200, 50))
        props = [("box", 0.0, N + 0.34, 0.46, 0.34, 0.03, TY, (240, 238, 226)),
                 ("box", -0.55, R + 0.30, 0.26, 0.2, 0.1, TY, (200, 90, 70)), ("box", -0.55, R + 0.30, 0.24, 0.18, 0.1, TY + 0.1, (70, 110, 190)),
                 pencil]
        return J, props

    def pose_game(self, st, t, u):
        R, TY = (st["keys"] - 0.32 if "keys" in st else st["reach"] - NEAR_TABLE), st["top_y"]     # (the desk's own keyboard)
        win = u > 0.86
        hit = 0.014 * math.sin(t * 19.0)
        mt = t * min(1.0, 0.86 / max(u, 0.01))                  # (the hand moves the mouse until he wins, within reach of
        mx = -0.42 * self.me_k ** 3 + 0.04 * math.sin(mt * 2.3)     #  shorter arms too)
        mz = R + 0.32 + 0.035 * math.cos(mt * 2.9)
        if win:                                                 # victory! both fists, beside the head: the loft bed is over it
            w = 0.5 + 0.5 * math.sin(t * 9.0)
            J = make_pose(hip=(0.0, st["seat_h"] + 0.12, 0.0), lean=-0.12, nod=-0.25, mouth=1.0,
                          arms=(("bend", 0.75 + 0.35 * w, 0.45, 1.95 - 0.25 * w), ("bend", 1.10 - 0.35 * w, 0.45, 1.70 + 0.25 * w)), legs=sit_legs(0.5))
            J["held"] = (), ()
        else:
            lean, nod = 0.34 + 0.05 * math.sin(t * 2.7) + self.stoop, 0.12 + 0.07 * math.sin(t * 3.1)
            lh = (0.22, TY + 0.09 + hit, R + 0.30)
            rh = (mx, TY + 0.09, mz)
            J = make_pose(hip=(0.0, st["seat_h"] + 0.12, 0.0), lean=lean, nod=nod, mouth=0.5 + 0.5 * math.sin(t * 4.0),
                          arms=(("at", lh, (0.5, -1.0, -0.3)), ("at", rh, (-0.5, -1.0, -0.3))), legs=sit_legs(0.5))
        props = [("egg", mx, TY + 0.012, mz + 0.03, 0.065, 0.045, 0.115, (60, 60, 70))]          # mouse
        if "keys" not in st:
            props.append(("box", 0.12, R + 0.32, 0.46, 0.15, 0.025, TY, (40, 40, 48)))      # keyboard
        return J, props

    def pose_type(self, st, t, u):
        R, TY = (st["keys"] - 0.36 if "keys" in st else st["reach"] - NEAR_TABLE), st["top_y"]
        hit = 0.012 * math.sin(t * 17.0)
        J = make_pose(hip=(0.0, st["seat_h"] + 0.12, 0.0), lean=0.34 + self.stoop, nod=0.28 + 0.05 * math.sin(t * 1.3),
                      arms=(("at", (0.2, TY + 0.09 + hit, R + 0.34), (0.5, -1.0, -0.3)),
                            ("at", (-0.2, TY + 0.09 - hit, R + 0.34), (-0.5, -1.0, -0.3))), legs=sit_legs(0.5))
        props = []
        if not st.get("monitor"):                               # a laptop on the table
            props += [("box", 0.0, R + 0.38, 0.5, 0.34, 0.03, TY, (150, 154, 164)),
                      ("ob", (0.0, TY + 0.03, R + 0.55), (0.0, TY + 0.36, R + 0.62), 0.5, 0.025, (60, 64, 76)),
                      ("quad", [(-0.22, TY + 0.06, R + 0.545), (0.22, TY + 0.06, R + 0.545), (0.22, TY + 0.33, R + 0.605), (-0.22, TY + 0.33, R + 0.605)],
                       (90, 150, 220))]
        return J, props

    def pose_class(self, st, t, u):
        R, TY = st["reach"] - NEAR_TABLE, st["top_y"]
        ph = t % 3.2
        hand = 2.0 < ph < 2.9                                   # now and then he raises his hand
        look = 1.2 < ph < 3.0
        wr = (-0.1 + 0.08 * math.sin(t * 6.0), TY + 0.09, R + 0.28)
        right = ("fk", 2.9, 0.12, 0.15 + 0.2 * math.sin(t * 8.0)) if hand else ("at", wr, (-0.5, -1.0, -0.3))
        J = make_pose(hip=(0.0, st["seat_h"] + 0.12, 0.0), lean=(0.2 if look else 0.4) + self.stoop, nod=-0.05 if look else 0.55,
                      turn=0.25 * math.sin(t * 0.9) if look else 0.0,
                      arms=(("at", (0.28, TY + 0.09, R + 0.24), (0.5, -1.0, -0.3)), right), legs=sit_legs(0.5))
        props = [("box", 0.0, R + 0.30, 0.4, 0.3, 0.03, TY, (240, 238, 226))]
        return J, props

    def pose_eat(self, st, t, u):
        R, TY = st["reach"] - NEAR_TABLE, st["top_y"]
        cyc = (t * 0.9) % 1.0                                   # 0 = spoon in the bowl, 0.5 = at the mouth
        k = smooth(min(cyc, 1.0 - cyc) * 2.0)
        lean = 0.30 - 0.12 * k + self.stoop
        J0 = make_pose(hip=(0.0, st["seat_h"] + 0.12, 0.0), lean=lean, nod=0.25 - 0.2 * k)
        food = (0.08, TY + 0.12, R + 0.34)                      # (the soup in the bowl)
        mouth = at_mouth(resize(J0, self.me_k))
        S = mix3(food, mouth, k)                                # where the bowl of the spoon is
        full = u > 0.9
        d = v_unit(v_sub(S, J0["sh"]))                          # (the spoon lies along the hand: from the grip of the
        for _ in range(3):                                      #  hand - the target of the arm - on past its fingers)
            tgt = v_add(S, d, -SPOON)
            J = make_pose(hip=(0.0, st["seat_h"] + 0.12, 0.0), lean=lean, nod=0.25 - 0.2 * k, mouth=(1.0 if 0.35 < k < 0.8 else 0.0),
                          eyes=0.0 if full else 1.0,
                          arms=(("at", (0.3, TY + 0.1, R + 0.22), (0.5, -1.0, -0.3)), ("at", tgt, (-0.5, -1.0, -0.2))), legs=sit_legs(0.5))
            _sh, elbow, grip = resize(J, self.me_k)["armR"]
            d = v_unit(v_sub(grip, elbow))
        steel = (210, 210, 218)
        props = [("box", 0.0, R + 0.34, 0.5, 0.34, 0.025, TY, (190, 70, 60)),
                 ("cyl", 0.08, R + 0.34, 0.13, 0.03, TY + 0.025, (236, 236, 230)), ("egg", 0.08, TY + 0.075, R + 0.34, 0.23, 0.10, 0.23, (245, 245, 240)),
                 ("cyl", 0.08, R + 0.34, 0.19, 0.012, TY + 0.112, (222, 160, 70)),                        # the bowl, the spoon
                 ("bar", v_add(tgt, d, -0.04), v_add(S, d, -0.025), 0.012, steel),
                 ("egg", S[0], S[1], S[2], 0.04, 0.014, 0.05, steel)]
        for i in range(3):                                      # steam
            p = (t * 0.5 + i * 0.33) % 1.0
            props.append(("ball", 0.08 + 0.05 * math.sin(p * 8 + i), R + 0.34, 0.045 * (1.0 - 0.6 * p), TY + 0.16 + p * 0.4, (235, 235, 240)))
        return J, props

    def pose_estand(self, st, t, u):
        cyc = (t * 0.8) % 1.0
        k = smooth(min(cyc, 1.0 - cyc) * 2.0)
        J0 = make_pose(lean=0.1, nod=0.1)
        mouth = at_mouth(J0)
        rest = kk(-0.27, 1.08, 0.34)
        tgt = (rest[0] + (mouth[0] - rest[0]) * k, rest[1] + (mouth[1] - rest[1]) * k, rest[2] + (mouth[2] - rest[2]) * k)
        J = make_pose(lean=0.1, nod=0.1, mouth=1.0 if 0.35 < k < 0.8 else 0.0, eyes=0.0 if u > 0.9 else 1.0,
                      arms=(("ik", kk(0.3, 1.0, 0.3), (0.5, -1.0, -0.2)), ("ik", tgt, (-0.5, -1.0, -0.2))))
        props = [("egg", tgt[0], tgt[1] + 0.012, tgt[2] + 0.05 * K, 0.12, 0.085, 0.09, (226, 182, 110)),            # a burger
                 ("cyl", tgt[0], tgt[2] + 0.05 * K, 0.118, 0.016, tgt[1] - 0.012, (70, 130, 60)),
                 ("cyl", tgt[0], tgt[2] + 0.05 * K, 0.108, 0.018, tgt[1] - 0.028, (110, 62, 36)),
                 ("cyl", tgt[0], tgt[2] + 0.05 * K, 0.112, 0.022, tgt[1] - 0.048, (226, 182, 110))]
        return J, props

    def pose_pray(self, st, t, u):
        """On the pew; everyone stands for the hymn (PRAY_HYMN): up off the seat and a step forward, before it - not
        where you sat, or your legs would be in the seat - then down again."""
        cyc = (t / 2.6) % 1.0
        a, b = PRAY_HYMN
        up = smooth((u - a) / PRAY_RISE) * (1.0 - smooth((u - b + PRAY_RISE) / PRAY_RISE))
        stand = up > 0.5
        hz = PRAY_STEP * up                                     # (the hips: from over the seat to over the feet)
        hipy = st["seat_h"] + 0.12 + (STAND_HIP - st["seat_h"] - 0.12) * up
        fz = SIT_FOOT_Z + (PRAY_STEP - SIT_FOOT_Z) * up         # (the feet: before the seat as you sit, a little on)
        fy = 0.05 + (FOOT_Y * K - 0.05) * up
        bow = smooth((cyc - 0.55) * 4.0) * (1.0 - smooth((cyc - 0.85) * 6.0)) * (1.0 - up)
        legs = tuple((("ik", (s * 0.2 * KW, fy, fz), (0.0, 0.3, 1.0))) for s in (1, -1))
        hx, hy, hd = mix3((0.07 * K, hipy + 0.30 * K, 0.38 * K), (0.197, 1.34, 0.32), up)     # (the hands: folded / at the book's sides)
        out, palm = 0.5 * (1.0 - up), None if up == 0.0 else 0.7 - 1.1 * up                 # (the elbows; the thumbs up)
        J = make_pose(hip=(0.0, hipy, hz), lean=0.05 + 0.18 * bow + 0.45 * up * (1.0 - up), nod=0.15 + 0.55 * bow + 0.27 * up,
                      eyes=0.0 if bow > 0.3 else 1.0, mouth=(0.5 + 0.5 * math.sin(t * 7.0)) if stand else 0.0,
                      arms=(("ik", (hx, hy, hz + hd), (out, -1.0, -0.2)), ("ik", (-hx, hy, hz + hd), (-out, -1.0, -0.2))),
                      legs=legs, palm=(palm, palm))
        return J, hymn_book((0.0, hy + 0.093 - 0.17 * (1.0 - self.me_k), hz + hd + 0.02), hx - 0.047, self.me_k) if stand else []

    def pose_work(self, st, t, u):
        R, TY = st["reach"], st["top_y"]
        sl = (t * 0.55) % 1.0                                   # goods slide along the counter, he scans them
        sx = 0.8 - 1.6 * sl
        k = self.me_k ** 2                                      # (shorter arms)
        J = make_pose(lean=0.12 + self.stoop, nod=0.3 + 0.1 * math.sin(t * 3.0), mouth=0.0,
                      arms=(("at", (0.25 * k, TY + 0.1, R + 0.12), (0.5, -1.0, -0.3)),
                            ("at", (sx * 0.5 * k - 0.05, TY + 0.1, R + 0.15 * k + 0.03 * math.sin(t * 9.0)), (-0.5, -1.0, -0.3))))
        cols = [(220, 70, 60), (70, 130, 210), (230, 190, 60), (80, 170, 100)]
        props = [("box", sx + i * 0.45, R + 0.12, 0.2, 0.16, 0.2, TY, cols[(i + int(t * 0.55)) % 4])
                 for i in range(3) if -0.8 < sx + i * 0.45 < 0.8]
        props.append(("box", -0.5, R + 0.12, 0.3, 0.2, 0.05, TY, (60, 64, 76)))          # the scanner
        return J, props

    def pose_paper(self, st, t, u):
        """At a counter: you hand your form over, the clerk stamps it (pose_the_clerk) and hands it back."""
        if "clerk" not in st:
            return self.pose_paper_alone(st, t, u)
        R, TY = st["reach"], st["top_y"]
        p = paper_plan(st, u)
        reach = min(1.0, max(0.0, p["reach"]))
        J = make_pose(lean=0.12 + 0.22 * reach + self.stoop, nod=p["look"], mouth=0.0,
                      arms=(("at", (0.2, TY + PALM[0], R + 0.07), (0.5, -1.0, -0.3)), ("at", p["me"], (-0.5, -1.0, -0.3))))
        return J, p["props"]

    def pose_the_clerk(self, st, t):
        """Who serves you at the counter (in the clerk's own local space): reaches for your form, stamps it, pushes it
        back."""
        u = min(1.0, t / st.get("dur", 4.0))
        p = paper_plan(st, u)
        D = st["clerk"]["dist"]

        def mine(q):                                            # (from your space to the clerk's: turned round, at D)
            return (-q[0], q[1], D - q[2])
        reach = min(1.0, max(0.0, p["c_reach"]))
        J = make_pose(lean=0.1 + 0.3 * reach, nod=p["c_look"],
                      arms=(("at", mine(p["clerk"][0]), (0.5, -1.0, -0.3)), ("at", mine(p["clerk"][1]), (-0.5, -1.0, -0.3))))
        J["mouth_talk"] = p["c_talk"]
        return J

    def pose_paper_alone(self, st, t, u):
        """... and with nobody behind the counter: you fill your form in and stamp it yourself."""
        R, TY = st["reach"], st["top_y"]
        ph = (t / 2.0) % 1.0
        fz, pad = R + 0.24, (-0.26, TY, R + 0.12)
        stamp = (pad[0], TY + 0.012, pad[2])
        if 0.55 < ph < 0.98:                                    # the stamp: from its pad onto the form, and back
            lift = 0.13 * (1.0 - max(0.0, 1.0 - abs(ph - 0.78) / 0.04))
            stamp = mix3(stamp, (0.03, TY + 0.007 + lift, fz - 0.045), span(ph, 0.55, 0.66) * (1.0 - span(ph, 0.9, 0.98)))
            hand = (stamp[0], stamp[1] + STAMP[0] + 0.02, stamp[2] - 0.07)
        else:                                                   # writing on it
            hand = (0.0 + 0.06 * math.sin(t * 6.0), TY + PALM[0], fz - PALM[1] + 0.03 + 0.03 * math.cos(t * 8.0))
        J = make_pose(lean=0.22 + self.stoop, nod=0.45, mouth=0.0,
                      arms=(("at", (0.2, TY + PALM[0], R + 0.07), (0.5, -1.0, -0.3)), ("at", hand, (-0.5, -1.0, -0.3))))
        wood = (130, 84, 52)
        props = [("ob", (0.0, TY + 0.004, fz - FORM_L / 2), (0.0, TY + 0.004, fz + FORM_L / 2), FORM_W, 0.004, (246, 246, 240)),
                 ("box", pad[0], pad[2], 0.1, 0.075, 0.012, TY, (52, 40, 44)), ("box", pad[0], pad[2], 0.08, 0.055, 0.002, TY + 0.012, INK),
                 ("cyl", stamp[0], stamp[2], STAMP[1], 0.025, stamp[1], (196, 46, 50)),
                 ("cyl", stamp[0], stamp[2], 0.026, 0.06, stamp[1] + 0.025, wood), ("ball", stamp[0], stamp[2], 0.038, stamp[1] + 0.078, wood)]
        if ph < 0.55:                                           # (the pencil)
            props.append(("bar", (hand[0], hand[1] - 0.04, hand[2] + 0.03), (hand[0] + 0.02, TY + 0.035, hand[2] + 0.16), 0.014, (240, 200, 50)))
        if ph > 0.78:
            props.append(("ob", (0.03, TY + 0.007, fz - 0.07), (0.03, TY + 0.007, fz - 0.02), 0.05, 0.002, INK))
        return J, props

    def pose_office(self, st, t, u):
        """Office hours: you hold your notes out to the teacher, ask, and nod at the answer."""
        ph = (t / 2.4) % 1.0
        ext = math.sin(min(1.0, ph / 0.55) * math.pi) if ph < 0.55 else 0.0     # show the notes, take them back
        listen = 1.0 - ext
        hand = kk(0.02, 1.10 + 0.09 * ext, 0.30 + 0.15 * ext)
        J = make_pose(lean=0.04 + 0.06 * ext, nod=0.12 + 0.14 * listen * max(0.0, math.sin(t * 3.2)),
                      mouth=0.6 if ext > 0.3 and (t % 0.5) < 0.25 else 0.0,
                      arms=(("ik", kk(0.24, 1.0, 0.26), (0.5, -1.0, -0.3)), ("ik", hand, (-0.5, -1.0, -0.3))))
        props = [("box", hand[0] + 0.04, hand[2] + 0.05, 0.22, 0.16, 0.012, hand[1] + 0.01, (246, 246, 240)),   # the notes
                 ("box", hand[0] + 0.04, hand[2] + 0.05, 0.16, 0.10, 0.002, hand[1] + 0.022, (90, 110, 170))]   # the writing
        return J, props

    def pose_shop(self, st, t, u):
        """At the mall: a full bag in each hand, looking round."""
        bob = 0.015 * math.sin(t * 5.0)
        arm = ("bend", 0.04, 0.20 + 0.9 * (1.0 - self.me_k), 0.14)      # (off the legs, wider on a woman)
        J = make_pose(hip=(0.0, STAND_HIP + bob, 0.0), turn=0.8 * math.sin(t * 1.3), mouth=0.5, arms=(arm, arm), palm=(-0.28, -0.28))
        J["hung"] = BAGS
        return J, []

    def pose_med(self, st, t, u):
        ph = (t / 3.4) % 1.0
        k = smooth(ph * 2.2) * (1.0 - smooth((ph - 0.55) * 3.0))
        J0 = make_pose(lean=0.0, nod=-0.35 * k)
        mouth = at_mouth(J0)
        rest = kk(-0.27, 1.08, 0.3)
        tgt = (rest[0] + (mouth[0] - rest[0]) * k, rest[1] + (mouth[1] - rest[1]) * k, rest[2] + (mouth[2] - rest[2]) * k)
        J = make_pose(lean=0.0, nod=-0.35 * k, mouth=1.0 if k > 0.7 else 0.0, eyes=0.0 if k > 0.8 else 1.0,
                      arms=(("ik", kk(0.27, 1.08, 0.3), (0.5, -1.0, -0.2)), ("ik", tgt, (-0.5, -1.0, -0.2))))
        props = [("cyl", tgt[0], tgt[2] + 0.04 * K, 0.075, 0.11, tgt[1] - 0.055, (225, 238, 245)),
                 ("cyl", 0.27 * K, 0.32 * K, 0.06, 0.09, 1.0 * K, (230, 90, 90)), ("cyl", 0.27 * K, 0.32 * K, 0.045, 0.025, 1.0 * K + 0.09, (245, 245, 245))]
        return J, props

    def pose_bench(self, st, t, u):
        stretch = 0.55 < u < 0.75
        hy = st["seat_h"] + 0.12 + 0.30 * K                     # (the hands on the bench beside him)
        arms = (("fk", 2.7, 0.5, 0.2), ("fk", 2.7, 0.5, 0.2)) if stretch else (("ik", (0.35 * K, hy, 0.12 * K), (0.5, -1.0, -0.2)),
                                                                              ("ik", (-0.35 * K, hy, 0.12 * K), (-0.5, -1.0, -0.2)))
        J = make_pose(hip=(0.0, st["seat_h"] + 0.12, 0.0), lean=-0.12, nod=0.0, turn=0.6 * math.sin(t * 0.7),
                      mouth=1.0 if stretch else 0.0, eyes=0.0 if stretch else 1.0, arms=arms,
                      legs=((("ik", (0.2 * KW, 0.05, 0.42 + 0.1 * math.sin(t * 1.5)), (0.0, 0.3, 1.0))),
                            (("ik", (-0.2 * KW, 0.05, 0.38), (0.0, 0.3, 1.0)))))
        return J, []

    def pose_phone(self, st, t, u):
        ph = (t / 2.8) % 1.0
        yawn = 0.45 < ph < 0.8
        if yawn:
            J = make_pose(lean=-0.05, nod=-0.2, mouth=1.0, eyes=0.0, arms=(("fk", 2.9, 0.3, 0.3), ("fk", 2.9, 0.3, 0.3)))
            return J, []
        J = make_pose(lean=0.03, nod=0.46, arms=(("fk", 0.04, 0.07, 0.25), ("ik", (-0.06, 1.20, 0.30), (-0.6, -1.0, -0.2))), palm=(None, -0.5))
        props = [("ob", (-0.05, 1.173, 0.293), (-0.05, 1.297, 0.377), 0.075, 0.012, (30, 34, 44))]      # the phone, in the hand as everybody holds it
        return J, props

    def pose_exercise(self, st, t, u):
        """Dribbling a basketball."""
        ph = t * 4.2
        by = 0.14 + (0.66 * K - 0.04 + 0.4 * (1.0 - self.me_k)) * abs(math.cos(ph))      # the ball bounces between the floor and his hand
        hop = 0.03 * abs(math.sin(ph))
        J = make_pose(hip=(0.0, STAND_HIP - 0.04 * K + hop, 0.0), lean=0.14, nod=0.1, mouth=0.5 + 0.5 * math.sin(t * 2.0),
                      arms=(("fk", 0.5, 0.9 + 0.2 * math.sin(ph), 0.2), ("ik", (-0.34 * K, by + 0.14, 0.46 * K), (-0.5, -1.0, -0.2))),
                      legs=((("ik", kf(0.24, 0.04, 0.12 * math.sin(ph)), (0.0, 0.3, 1.0))),
                            (("ik", kf(-0.24, 0.04, -0.12 * math.sin(ph)), (0.0, 0.3, 1.0)))))
        props = [("ball", -0.34 * K, 0.46 * K, 0.25, by - 0.12, (222, 108, 40))]
        return J, props

    def pose_music(self, st, t, u):
        """Strumming a guitar: the left hand closed round its neck, the right one over the strings."""
        strum = math.sin(t * 9.0)

        def at(a, b=0.0, c=0.0):                                # (a point of the guitar: from its waist along the neck, up across the strings, out of its face)
            return (0.04 + 0.848 * a - 0.530 * b, 0.96 + 0.530 * a + 0.848 * b, 0.215 + c)
        J = make_pose(lean=0.06, nod=0.35 + 0.08 * math.sin(t * 1.6), mouth=0.6 + 0.4 * math.sin(t * 3.0), turn=0.2 * math.sin(t * 0.8), palm=(-1.7, None),
                      arms=(("ik", kk(0.398, 1.266, 0.198), (0.24, -1.0, -0.97)), ("ik", at(-0.05, 0.045 + 0.04 * strum, 0.115), (-0.93, 0.29, -0.35))),
                      legs=((("ik", kf(0.2, 0.04, 0.0), (0.0, 0.3, 1.0))), (("ik", kf(-0.2, 0.04, 0.2), (0.0, 0.3, 1.0)))))
        J["held"] = (), None
        wood, dark = (214, 150, 80), (60, 40, 30)
        props = [("egg", *at(-0.19), 0.36, 0.34, 0.11, wood), ("egg", *at(0.0), 0.28, 0.27, 0.10, wood), ("egg", *at(-0.055, 0.0, 0.045), 0.10, 0.10, 0.02, (40, 30, 26)),
                 ("bar", at(0.06, 0.0, 0.02), at(0.52, 0.0, -0.008), 0.03, (90, 60, 40)), ("ob", at(0.50, 0.0, -0.006), at(0.64, 0.0, -0.016), 0.02, 0.075, dark)]
        return J, props

    def pose_volley(self, st, t, u):
        """Volleyball: bumping the ball up off the forearms, again and again (he looks up at it): the arms straight, the fists
        together."""
        ph = (t * 0.9) % 1.0                                    # 0: the ball on his arms, 0.5: at the top
        s = math.sin(ph * math.pi)
        hit = max(0.0, 1.0 - s * 4.0)                           # (just as it comes down on his arms)
        arm = ("bend", 0.80 + 0.35 * hit, -0.24, 0.15)
        J = make_pose(hip=(0.0, STAND_HIP - 0.07 * hit, 0.0), lean=0.16 + 0.1 * hit, nod=-0.35 * s, arms=(arm, arm), palm=(-0.3, -0.3),
                      legs=((("ik", kf(0.24, 0.04, 0.1), (0.0, 0.3, 1.0))), (("ik", kf(-0.24, 0.04, -0.05), (0.0, 0.3, 1.0)))))
        J["held"] = (), ()                                      # (nothing: just closed hands)
        props = [("ball", 0.0, 0.63 * K, 0.22, 1.21 + 0.45 * (1.0 - self.me_k) + 1.5 * s, (240, 220, 90))]
        return J, props

    def pose_pingpong(self, st, t, u):
        """Table tennis: the ball flies over the net to the far end of the table and back; he hits it back."""
        ph = (t * 0.8) % 1.0
        tri = 1.0 - abs(1.0 - 2.0 * ph)                         # 0: on his paddle -> 1: at the far end -> 0
        swing = max(0.0, 1.0 - tri * 5.0)                       # the stroke, as the ball comes back
        hand = (-0.27 + 0.17 * swing, 1.06, 0.31 + 0.15 * swing)
        J = make_pose(hip=(0.0, STAND_HIP - 0.05, 0.0), lean=0.22, nod=0.25, turn=-0.25 + 0.3 * swing, palm=(None, -0.2),
                      arms=(("ik", kk(0.22, 1.0, 0.3), (0.5, -1.0, -0.3)), ("at", hand, (-0.5, -1.0, -0.2))),
                      legs=((("ik", kf(0.26, 0.04, 0.12), (0.0, 0.3, 1.0))), (("ik", kf(-0.26, 0.04, -0.08), (0.0, 0.3, 1.0)))))
        J["held"] = None, PADDLE
        bx, by, bz = mix3((-0.015, 1.142, 0.50), (0.0, 0.86, 3.4), tri)                    # (the ball: from the middle of the blade)
        return J, [("ball", bx, bz, 0.045, by + 0.25 * math.sin(tri * math.pi), (250, 250, 250))]

    def pose_lift(self, st, t, u):
        """The fitness room: hammer curls.  The elbows stay at the sides, the forearms swing up to the shoulders and down
        again, the thumbs on top all the way: the dumbbells turn with the hands that hold them, clear of the body."""
        c = 0.5 - 0.5 * math.cos(t * 2.8)                       # 0: arms down, 1: the dumbbells up at the shoulders
        out = 0.20 + 0.9 * (1.0 - self.me_k)                    # (the arms down: off the hips, wider on a woman)
        arm, palm = ("bend", 0.02 + 0.16 * c, out + (0.13 - out) * c, 0.16 + 2.05 * c), -0.28 - 0.30 * c
        J = make_pose(lean=0.02 - 0.03 * c, nod=0.05, mouth=1.0 if c > 0.85 else 0.0, arms=(arm, arm), palm=(palm, palm),
                      legs=((("ik", kf(0.2, 0.04, 0.0), (0.0, 0.3, 1.0))), (("ik", kf(-0.2, 0.04, 0.0), (0.0, 0.3, 1.0)))))
        J["held"] = (DUMBBELL, DUMBBELL)
        return J, []

    def pose_jog(self, st, t, u):
        """Running: the legs stride, the arms swing the other way, a little bounce."""
        ph = t * 9.0
        s = math.sin(ph)
        lift_l, lift_r = max(0.0, s), max(0.0, -s)
        J = make_pose(hip=(0.0, STAND_HIP - 0.06 + 0.04 * abs(math.cos(ph)), 0.0), lean=0.16, nod=-0.08,
                      mouth=0.6,
                      arms=(("fk", 0.25 - 0.75 * s, 0.12, 1.5), ("fk", 0.25 + 0.75 * s, 0.12, 1.5)),
                      legs=((("ik", kf(0.2, 0.04 + 0.32 * lift_l, 0.42 * s), (0.0, 0.3, 1.0))),
                            (("ik", kf(-0.2, 0.04 + 0.32 * lift_r, -0.42 * s), (0.0, 0.3, 1.0)))))
        return J, []

    def pose_football(self, st, t, u):
        """Football: keeping the ball up with the right foot (it comes down, the foot meets it), eyes on the ball."""
        T = 0.9
        w = (t % T) / T                                         # 0 / 1: the ball on the foot, 0.5: at the top
        top = math.sin(w * math.pi)
        hit = max(0.0, 1.0 - min(w, 1.0 - w) * 6.0)
        foot = kf(-0.2, 0.04 + 0.34 * hit, 0.22 + 0.16 * hit)
        J = make_pose(hip=(0.0, STAND_HIP - 0.03, 0.0), lean=0.06, nod=0.5 - 0.3 * top, mouth=0.0,
                      arms=(("fk", 0.45, 0.55, 0.3), ("fk", 0.45, 0.55, 0.3)),
                      legs=((("ik", kf(0.2, 0.04, 0.0), (0.0, 0.3, 1.0))), (("ik", foot, (0.0, 0.3, 1.0)))))
        by = foot[1] + 0.03 + 0.85 * top
        bx_, bz_ = foot[0], foot[2] + 0.06
        props = [("ball", bx_, bz_, 0.22, by, (246, 246, 246))]
        for px, py, pz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (.6, .6, .5), (-.6, .6, -.5), (.6, -.6, -.5), (-.6, -.6, .5)):
            props.append(("ball", bx_ + px * 0.079, bz_ + pz * 0.079, 0.072, by + 0.11 + py * 0.079 - 0.036, (30, 30, 34)))
        return J, props

    # ---------- at the hospital ----------
    def pose_doctor(self, st, t, u):
        """The doctor listens to your chest (breathe in, breathe out ... say ah), then you take your medicine."""
        dur = st.get("dur", 6.4)
        med = smooth((t - dur * 0.55) / 0.5)
        ph = max(0.0, (t - dur * 0.60) / (dur * 0.36))          # the glass: up to the mouth and down again
        k = smooth(ph * 2.4) * (1.0 - smooth((ph - 0.66) * 3.4))
        br = math.sin(t * 2.6) * (1.0 - med)                    # deep breaths
        ah = max(0.0, 1.0 - abs(t - dur * 0.47) / 0.55)
        lean, nod = -0.03 - 0.035 * br, 0.04 - 0.04 * br - 0.30 * k - 0.12 * ah
        J0 = make_pose(lean=lean, nod=nod)
        mouth = at_mouth(J0)
        rest = (-0.13, 1.02, 0.30)
        tgt = tuple(r + (m - r) * k for r, m in zip(rest, (mouth[0] - 0.01, mouth[1] - 0.02, mouth[2] + 0.02)))
        hold = tuple(d + (v - d) * med for d, v in zip((-0.21, 0.86, 0.08), tgt))
        left = tuple(d + (v - d) * med for d, v in zip((0.21, 0.86, 0.08), (0.15, 1.00, 0.28)))
        say = ["breathe in...", "breathe out...", "hmm"] if t < dur * 0.36 else (["say ah!", "ahh"] if t < dur * 0.58 else ["take this", "gulp", "get well!"])
        J = make_pose(lean=lean, nod=nod, mouth=max(ah, 0.5 * max(0.0, br) if not med else 0.0, 0.5 if k > 0.8 else 0.0), eyes=1.0,
                      arms=(("ik", left, (0.6, -1.0, -0.4)), ("ik", hold, (-0.6, -1.0, -0.4))))
        J["words"] = say
        props = []
        if med > 0.5:
            tilt = 0.075 * k                                    # a glass of water, a little bottle of pills
            props = [("bar", (tgt[0], tgt[1] - 0.05, tgt[2] + 0.05), (tgt[0], tgt[1] + 0.05, tgt[2] + 0.05 - tilt), 0.062, (214, 232, 244)),
                     ("cyl", left[0], left[2] + 0.04, 0.045, 0.065, left[1] - 0.02, (236, 120, 60)),
                     ("cyl", left[0], left[2] + 0.04, 0.05, 0.02, left[1] + 0.045, (248, 248, 248))]
        return J, props

    def pose_the_doctor(self, st, t):
        """Who examines you: the stethoscope on your chest (here, there), then the hands in front again, nodding."""
        dur = st.get("dur", 6.4)
        k = smooth((t - 0.3) / 0.5) * (1.0 - smooth((t - dur * 0.40) / 0.5))
        spot = smooth((t - dur * 0.20) / 0.3)
        chest = (0.10 - 0.14 * spot, (1.27 - 0.07 * spot) * self.me_k, 0.62)
        rest = (-0.16, 1.06, 0.26)
        hand = tuple(r + (c - r) * k for r, c in zip(rest, chest))
        J = make_pose(lean=0.05 + 0.13 * k, nod=0.10 + 0.12 * k + 0.05 * math.sin(t * 3.0) * (1.0 - k), turn=0.0,
                      arms=(("ik", (0.17, 1.05, 0.26), (0.6, -1.0, -0.4)), ("at", hand, (-0.7, -0.7, -0.3))), palm=(None, -0.3))
        J["mouth_talk"] = not (0.2 < k)
        neck = v_add(J["sh"], J["ax"], 0.02)
        tube, col = [], (44, 48, 60)                            # the stethoscope: round the neck, down, to the hand
        a, b = (0.07, neck[1] + 0.01, neck[2] + 0.02), (-0.07, neck[1] + 0.01, neck[2] + 0.02)
        mid = (0.0, neck[1] - 0.26, neck[2] + 0.17 + 0.05 * k)
        for p, q in ((a, mid), (b, mid)):
            m = ((p[0] + q[0]) / 2 + 0.02 * (1 if p[0] > 0 else -1), (p[1] + q[1]) / 2, (p[2] + q[2]) / 2 + 0.055)
            tube += [("bar", p, m, 0.013, col), ("bar", m, q, 0.013, col)]
        end = (hand[0], hand[1], hand[2] + 0.03) if k > 0.02 else (0.0, mid[1] - 0.16, mid[2] + 0.02)
        sag = ((mid[0] + end[0]) / 2, (mid[1] + end[1]) / 2 - 0.05 * k, (mid[2] + end[2]) / 2)
        tube += [("bar", mid, sag, 0.013, col), ("bar", sag, end, 0.013, col),
                 ("egg", end[0], end[1], end[2] + 0.015, 0.045, 0.045, 0.02, (190, 194, 204))]
        return J, tube

    @staticmethod
    def turn_to_talk(t):
        """0 listening .. 1 talking: 1.6 seconds each, in turn."""
        p = t % 3.2
        return smooth(min(p, 1.6 - p) * 4.0) if p < 1.6 else 0.0

    def pose_counsel(self, st, t, u):
        """Sitting opposite the counsellor: first bent forward, the hands together, then more and more upright."""
        ease = smooth((t - 2.6) / 1.6)
        hy = st["seat_h"] + SIT_HIP
        talk = self.turn_to_talk(t)                             # (you, then the counsellor)
        g = math.sin(t * 2.1) * talk
        lean = 0.34 * (1.0 - ease) + 0.04 + 0.01 * math.sin(t * 1.7)
        nod = 0.36 * (1.0 - ease) + 0.05 + 0.05 * math.sin(t * 4.2) * (1.0 - talk)
        z = 0.30 + 0.10 * (1.0 - ease)
        J = make_pose(hip=(0.0, hy, -0.04), lean=lean, nod=nod, mouth=(0.35 + 0.35 * math.sin(t * 11.0)) * talk, legs=sit_legs(0.47),
                      arms=(("ik", (0.06 + 0.10 * ease * max(0.0, g), hy + 0.15 + 0.12 * ease * max(0.0, g), z), (0.7, -0.8, -0.2)),
                            ("ik", (-0.06, hy + 0.15, z), (-0.7, -0.8, -0.2))))
        return J, []

    def pose_the_counsellor(self, st, t):
        hy = st["seat_h"] + SIT_HIP
        talk = self.turn_to_talk(t + 1.6)
        g = math.sin(t * 2.4) * talk
        J = make_pose(hip=(0.0, hy, -0.04), lean=0.12 + 0.02 * g, nod=0.10 + 0.05 * math.sin(t * 4.0) * (1.0 - talk), legs=sit_legs(0.45),
                      arms=(("ik", (0.10, hy + 0.17, 0.30), (0.7, -0.8, -0.2)),
                            ("ik", (-0.13 - 0.06 * max(0.0, g), hy + 0.19 + 0.12 * max(0.0, g), 0.33), (-0.7, -0.8, -0.2))))
        J["mouth_talk"] = talk > 0.5
        return J, [("box", 0.08, 0.35, 0.21, 0.28, 0.018, hy + 0.135, (70, 110, 160)), ("box", 0.08, 0.35, 0.18, 0.24, 0.004, hy + 0.153, (248, 248, 244))]

    # ---------- in bed ----------
    def bed_times(self, st, t, dur):
        """Going to bed and getting up: how far (0 .. 1) you have swung your legs onto the bed, lain down, pulled the
        blanket up, woken up, sat up, and stretch.  In the hospital you lie there from the start."""
        if st["room"] == "hospital":
            swing = lie = pull = 1.0
        else:
            swing, lie, pull = smooth((t - 0.55) / 1.0), smooth((t - 1.45) / 0.9), smooth((t - 1.75) / 0.85)
        o = t - (dur - 1.75)
        return swing, lie, pull, smooth(o / 0.35), smooth((o - 0.15) / 0.75), smooth((o - 0.7) / 0.4) * (1.0 - smooth((o - 1.35) / 0.4))

    def bed_cover(self, st, t, dur):
        """How the blanket lies (nthu3d/bed.py): its upper edge, whether somebody lies under it, the breath, how big you are."""
        _swing, lie, pull, _wake, sit, _stretch = self.bed_times(st, t, dur)
        edge = 0.58 - 1.44 * pull                               # from the foot of the bed up to the shoulders
        return (edge + (0.50 * sit if sit else 0.0), max(pull, lie), math.sin(t * 1.9) * (1.0 - sit), self.me_k)

    def pose_sleep(self, st, t, u):
        dur = st.get("dur", 6.0)
        swing, lie, pull, wake, sit, stretch = self.bed_times(st, t, dur)
        low = lie * (1.0 - sit)                                 # 0 sitting .. 1 lying
        TOP = 0.5                                               # (the top of the mattress)
        lift = smooth(swing * 2.0)                              # (the feet first, then the turn)
        turn = smooth((swing - 0.15) / 0.85)
        lean = 0.06 + (-0.26 * turn) - (math.pi / 2 - 0.26) * low - 0.10 * stretch
        tilt = lean * turn
        asleep = pull > 0.98 and wake < 0.02
        yawn = max(0.0, 1.0 - abs(t - 0.45) / 0.4) if st["room"] != "hospital" else 0.0
        # the head: upright, on the pillow with the chin a little down; asleep it turns slowly to one side
        p = 0.10 * (1.0 - low) + (-math.pi / 2 + 0.30) * low - 0.22 * stretch - 0.12 * yawn
        hip = (0.0, TOP + SIT_HIP + 0.01, 0.0)
        fy = FOOT_Y * K + (TOP + 0.015 - FOOT_Y * K) * lift
        fz = 0.44 + 0.43 * smooth((swing - 0.35) / 0.65)
        feet = tuple((sx * (0.2 * KW + 0.01 * low), fy, fz) for sx in (1, -1))
        bend = (0.0, 0.3 + 0.7 * turn, 1.0 - 0.7 * turn)

        def mixp(a, b, k):
            return tuple(m + (n - m) * k for m, n in zip(a, b))
        arms = []
        for sx in (1, -1):
            rest = mixp((sx * 0.18, TOP + 0.17, 0.24), (sx * 0.30, TOP + 0.05, -0.24), turn)      # on the lap, then behind you
            side = (sx * 0.29, TOP + 0.075, 0.02)                                                   # beside you, lying
            hand = mixp(rest, side, low)
            if sit:                                             # (sitting up again: on the blanket over the lap)
                hand = mixp(hand, (sx * 0.17, TOP + 0.22, 0.30), sit)
            if stretch:
                hand = mixp(hand, (sx * 0.34, TOP + 1.17, 0.06), stretch)
            if yawn and sx < 0:
                hand = mixp(hand, (-0.02, hip[1] + 0.58, 0.21), smooth(yawn * 1.4))
            arms.append(("ik", hand, (sx * 1.0, -0.4, -0.6 + 0.4 * low)))
        toes = -1.18 * turn - tilt                              # (lying, the toes point up)
        J = make_pose(hip=hip, lean=lean, nod=p - 0.45 * lean, arms=tuple(arms), legs=(("ik", feet[0], bend), ("ik", feet[1], bend)), feet=(toes, toes))
        J["tilt"] = tilt
        a = 0.34 * low * math.sin(t * 0.55) * (1.0 if asleep else 0.0) if asleep else 0.0
        if a:                                                   # (the head rolls on the pillow: round the neck)
            hu, hf = J["hu"], J["hf"]
            r = (hu[1] * hf[2] - hu[2] * hf[1], hu[2] * hf[0] - hu[0] * hf[2], hu[0] * hf[1] - hu[1] * hf[0])
            J["hf"] = tuple(f * math.cos(a) + s_ * math.sin(a) for f, s_ in zip(hf, r))
        J["blink"] = max(smooth((t - 1.9) / 0.5) if st["room"] != "hospital" else 1.0, smooth(yawn * 1.5)) * (1.0 - wake)
        J["mouth"] = 0.85 * yawn + 0.7 * stretch + (0.22 * max(0.0, math.sin(t * 1.9)) if asleep else 0.0)
        J["asleep"] = asleep
        J["socks"] = tilt + toes
        # where the hips are on the bed and which way you face: from its edge (facing out) to its middle (facing the foot)
        edge = st.get("bed_w", 1.7) / 2 - 0.23                  # (the hips 0.23 m in from the side of the bed)
        J["at"] = (edge * (1.0 - turn), -0.46 + 0.10 * (1.0 - turn) - 0.72 * (1.0 - self.me_k) * turn, math.pi / 2 * (1.0 - turn))
        return J, []

    # ---------- running a scene (nthu3d/people.py draws it, nthu3d/ui.py shows its title and progress) ----------
    def start_act(self, tag, fn, place=None):
        """Play the scene of an action (place: whose action it is - in XCB, the 7-Eleven's job is done beside its own
        clerk)."""
        kind = ACT_KIND.get(tag)
        stage = self.build_stage(kind, place) if kind else None
        if stage is None or self.act or self.anim or self.death:
            return fn()
        inside0, day0 = self.inside, self.day
        t0 = self.shown_t if self.shown_t is not None else self.day * 24 + self.hour
        snap = dict(stamina=self.stamina, stress=self.stress, money=self.money, study=self.study)
        toast0 = self.toast
        self.modal = None
        self._starting = True
        try:
            fn()
        finally:
            self._starting = False
        stash, self.modal = self.modal, None
        if self.over or self.inside != inside0 or (self.day != day0 and stage["kind"] != "sleep"):
            self.modal = stash
            return
        later = None
        if self.toast is not toast0 and not stash:              # (what it says comes up when the scene is over - at once
            later, self.toast = self.toast, None                #  when a dialog follows, which would hide it)
        c = self.cam
        stage["dur"], stage["tag"] = ACT_DUR.get(tag, 4.0), tag
        self.act = dict(stage=stage, t=0.0, dur=ACT_DUR.get(tag, 4.0), t0=t0, t1=self.day * 24 + self.hour, stash=stash, snap=snap,
                        cam=(c.fp, c.fyaw, c.fpitch, c.yaw, c.pitch, c.dist, list(c.target), c.follow), seed=random.random() * 7.0,
                        tag=tag, days=(day0, self.day), toast=later,
                        title=ACT_TAG_TITLE.get(tag) or ACT_TITLE.get(stage["kind"], ACT_TITLE["phone"]))
        c.fp, c.follow, c.dist_min = False, False, 2.6
        self.prompt = None
        self.fall_t = 0.0

    def update_act(self, dt):
        a = self.act
        a["t"] += dt
        u = min(1.0, a["t"] / a["dur"])
        self.shown_t = a["t0"] + (a["t1"] - a["t0"]) * smooth(u)
        st, c = a["stage"], self.cam
        if "lap" in st:                                         # running round the track: on along lane 1
            x, z, h = lane_point(st["lap"] + JOG_SPEED * a["t"])
            st["pos"], st["head"] = (x, z), h
            a.pop("yaw", None)                                  # (the camera keeps beside the runner)
        self.pl_pos, self.pl_head = tuple(st["pos"]), st["head"]
        offs, pitch, dist, off, ty = ACT_CAM[st["kind"]] if st["kind"] in ACT_CAM else ACT_CAM["phone"]
        if st.get("bed_y"):                                     # (a loft bed under the ceiling: lower and nearer)
            pitch, dist = min(pitch, 0.3), min(dist, 3.2)
        elif st.get("under"):                                   # (a desk under a loft: from under it - its board, thinner
            dist = min(dist, 3.2)                               #  than what view_blocked counts, would hide the desk)
            pitch = min(pitch, math.asin(max(0.0, st["under"] - 0.12 - ty) / dist))
        off = st.get("aim", off)                                # (between you and who serves you)
        tx, tz = st["pos"][0] + math.sin(st["head"]) * off, st["pos"][1] + math.cos(st["head"]) * off
        ty += st.get("bed_y", 0.0)                              # (a loft bed: look up there)
        if "yaw" not in a:                                      # the angle that keeps the camera inside the room
            a["yaw"] = st["head"] + offs[0]                     # - and sees you: no wall, post, curtain or shop sign in
            if self.inside:                                     #   between, not even in front of your head
                a["yaw"], a["dist"], a["pitch"] = scene_camera(ROOMS[self.room], (offs, pitch, dist), (tx, ty, tz), st["head"],
                                                               list(st.get("see", ())) + self.heads_seen(st))
        yaw = a["yaw"]
        c.yaw, c.pitch, c.dist = yaw + 0.12 * math.sin(a["t"] * 0.45), a.get("pitch", pitch), a.get("dist", dist)
        c.target = [tx, ty, tz]
        if a["t"] >= a["dur"]:
            self.finish_act()

    def heads_seen(self, st):
        """The heads a scene's camera must see: yours (standing or sitting; in bed the stage says what) and the clerk's."""
        if st["kind"] == "sleep":
            return []
        x, z = st["pos"]
        out = [(x, (st["seat_h"] + 0.82) if st.get("seat_h") else 1.62 * self.me_k, z)]
        if "clerk" in st:
            d = st["clerk"]["dist"]
            out.append((x + math.sin(st["head"]) * d, 1.6, z + math.cos(st["head"]) * d))
        return out

    def skip_act(self):
        if self.act:
            self.act["t"] = max(self.act["t"], self.act["dur"] - 0.001)

    def finish_act(self):
        a, c = self.act, self.cam
        self.act = None
        c.fp, c.fyaw, c.fpitch, c.yaw, c.pitch, c.dist, tgt, c.follow = a["cam"]
        c.target, c.dist_min = list(tgt), 8.0
        self.shown_t = a["t1"]
        st = a["stage"]
        if st["kind"] == "sleep":                               # (a cut: from the bed to standing beside it)
            self.fade = max(self.fade, 0.8)
        if st["kind"] == "pray":                                # stand up in the aisle, looking at the altar
            self.seated = None
            self.walk_pos = [st["aisle"][0], st["aisle"][1]]
            c.fyaw, self.yaw_goal = 0.0, None
        self.pl_pos = (self.walk_pos[0], self.walk_pos[1])
        if c.fp and not self.inside:
            self.pl_head = c.fyaw + math.pi
        self.modal = a["stash"]
        if a["toast"]:
            self.toast = a["toast"]

    def dv(self, name):
        """The number shown in the side panel: it eases to its new value while a scene plays."""
        v = getattr(self, name)
        a = self.act
        if not a:
            return v
        k = smooth(min(1.0, a["t"] / a["dur"]))
        return a["snap"][name] + (v - a["snap"][name]) * k

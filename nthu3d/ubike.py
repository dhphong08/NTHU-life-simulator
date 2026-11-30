"""The Ubike, as the YouBike 2.0 of Taiwan's cities: a white step-through frame, an orange fork and an orange cover over
the rear wheel with a tail light, a brown saddle, grips and basket, and a small display on the bars.

One list of parts (parts()), drawn by people.bike (the bikes being ridden, every frame) and render_world.parked_bike
(the bikes in the docks, built once); people.fp_bike - what you see of your own bike - takes its colours from PAL.
Bike-local coordinates: x to the left, y up, z forward.  Where the rider touches the bike (saddle, grips, pedals:
nthu/ride.py's ride_pose) is where it always was.  y = 0 is the middle of the tyre at its bottom: whoever draws a
bike lifts it by SIT plus the height of the ground under it (the painted lots, the road), or the bottom of both
tyres disappears into the ground.
"""

import math

from nthu.ride import BIKE_BB, BIKE_FA, BIKE_RA, BIKE_R, pedal_pos, steer_xf

PAL = dict(frame=(236, 237, 233), orange=(242, 124, 30), brown=(116, 64, 46), basket=(106, 50, 44),
           wicker=(150, 88, 66), dark=(44, 44, 52), metal=(170, 174, 182), tire=(22, 22, 26), spoke=(196, 198, 204),
           light=(226, 40, 36), screen=(232, 240, 232))
COVER_R, COVER_T = BIKE_R + 0.06, 0.14         # the rear cover: radius of its middle and its thickness (it hides the top
COVER_W = 0.20                                 # of the tyre), and how wide it is
TYRE_W = 0.065                                 # how thick the tyres are; BIKE_R is the middle of the tyre, so a bike is
SIT = TYRE_W / 2                               # lifted by SIT (+ the height of what it stands on) to stand ON the ground


def round_tube(w, wb):
    """Is this tube drawn round (the frame, the saddle), not as a flat piece (the cover, the dock's panels)?"""
    return w <= 0.09 or (w == 0.22 and wb == 0.07)


def parts(steer=0.0, crank=0.0, detail=True):
    """The bike as ("tube", p, q, w, wb, colour) - a box from p to q, w wide (sideways) and wb thick -,
    ("box", (x, z), w, d, h, y0, yaw, colour) - an upright box, w sideways and d along the bike, turned by yaw from
    the bike's heading - and ("wheel", hub, yaw) for its two wheels (the front one turned by steer)."""
    P, out = PAL, []

    def tube(p, q, w, col, wb=None):
        out.append(("tube", p, q, w, wb or w, col))

    def S_(p):                                                 # (what turns with the bars)
        return steer_xf(p, steer)
    bb, ra, fa = BIKE_BB, BIKE_RA, BIKE_FA
    st_ = (0.0, 0.84, -0.30)                                   # top of the seat tube
    # the frame (white) never cuts through a tyre: the head tube stands above the front one, the low main tube curves
    # down behind it to the cranks (4 cm clear of it), the chain and seat stays go in pairs either side of the rear one
    tube((0.0, 0.74, 0.375), (0.0, 0.90, 0.41), 0.08, P["frame"])
    main = [(0.0, 0.80, 0.385), (0.0, 0.55, 0.10), (0.0, 0.36, 0.03), bb]
    for i, (p, q) in enumerate(zip(main, main[1:])):          # (3 cm into the next piece: no notch at a bend)
        d = [(b_ - a_) * 0.03 / math.dist(p, q) for a_, b_ in zip(p, q)]
        a = p if i == 0 else tuple(a_ - k_ for a_, k_ in zip(p, d))
        b = q if i == len(main) - 2 else tuple(b_ + k_ for b_, k_ in zip(q, d))
        tube(a, b, 0.075, P["frame"])
    tube(bb, st_, 0.06, P["frame"])
    for sd in (1, -1):
        tube((sd * 0.05, bb[1], bb[2]), (sd * 0.06, ra[1], ra[2]), 0.035, P["frame"])
        tube((sd * 0.045, st_[1], st_[2]), (sd * 0.06, ra[1], ra[2]), 0.03, P["frame"])
    tube(st_, (0.0, 0.94, -0.31), 0.035, P["metal"])          # seat post
    tube((0.0, 0.945, -0.46), (0.0, 0.945, -0.14), 0.22, P["brown"], 0.07)   # saddle
    # the orange cover over the rear wheel (it reaches round to the back), its tail light at the back end
    n = 6 if detail else 3                                     # pieces, from 0.55 rad (forward) over the top to 2.95
    angs = [0.55 + 2.4 * i / n for i in range(n + 1)]
    pts = [(0.0, ra[1] + COVER_R * math.sin(a), ra[2] + COVER_R * math.cos(a)) for a in angs]
    k = COVER_T * 0.3 / (2.0 * COVER_R * math.sin(1.2 / n))   # (each piece a little longer: no notches at the joints)
    for p, q in zip(pts, pts[1:]):
        d = (0.0, (q[1] - p[1]) * k, (q[2] - p[2]) * k)
        tube((0.0, p[1] - d[1], p[2] - d[2]), (0.0, q[1] + d[1], q[2] + d[2]), COVER_W, P["orange"], COVER_T)
    back = pts[-1][2] - COVER_T / 2 - 0.01
    tube((0.0, pts[-1][1] - 0.04, back), (0.0, pts[-1][1] + 0.05, back), 0.13, P["light"], 0.025)
    # fork (orange: its crown above the tyre, a leg either side of it), stem, bars with brown grips, the display, the
    # basket - all turn with the bars
    tube(S_((0.08, 0.75, 0.375)), S_((-0.08, 0.75, 0.375)), 0.05, P["orange"])
    for sd in (1, -1):
        tube(S_((sd * 0.06, 0.76, 0.375)), S_((sd * 0.06, fa[1], fa[2])), 0.035, P["orange"])
    tube(S_((0.0, 0.90, 0.41)), S_((0.0, 1.04, 0.32)), 0.045, P["dark"])       # stem
    tube(S_((0.30, 1.04, 0.30)), S_((-0.30, 1.04, 0.30)), 0.03, P["dark"])     # handlebar
    for sd in (1, -1):
        tube(S_((sd * 0.21, 1.04, 0.30)), S_((sd * 0.33, 1.04, 0.30)), 0.055, P["brown"])
    c = S_((0.0, 0.0, 0.33))
    out.append(("box", (c[0], c[2]), 0.17, 0.11, 0.07, 1.03, steer, P["orange"]))        # the display ...
    if detail:
        out.append(("box", (c[0], c[2]), 0.11, 0.07, 0.012, 1.10, steer, P["screen"]))   # ... and its screen
    c = S_((0.0, 0.0, 0.60))
    out.append(("box", (c[0], c[2]), 0.36, 0.27, 0.20, 0.88, steer, P["basket"]))        # the basket
    # cranks and pedals
    for sd in (1, -1):
        pp = pedal_pos(crank, sd)
        tube((sd * 0.09, bb[1], bb[2]), pp, 0.035, P["dark"])
        tube((pp[0], pp[1], pp[2] - 0.09), (pp[0], pp[1], pp[2] + 0.09), 0.10, P["dark"], 0.035)
    out.append(("wheel", ra, 0.0))
    out.append(("wheel", S_((0.0, BIKE_R, fa[2])), steer))
    return out


def dock_parts():
    """A Ubike dock (the bike stands with its front wheel at it): a base plate, a white post leaning back with a
    yellow panel on its front and a grey top - in dock-local coordinates (x sideways, z away from the bike), as
    ("tube", p, q, w, wb, colour) and ("box", (x, z), w, d, h, y0, 0.0, colour)."""
    lean, top = 0.14, 0.86
    ln = math.hypot(top, lean)
    dy, dz = top / ln, lean / ln                               # along the post ...
    ny, nz = dz, -dy                                           # ... and out of its front face (towards the bike)

    def on(t, off):                                            # a point t metres up the post, off out of its front
        return (0.0, 0.03 + dy * t + ny * off, dz * t + nz * off)
    return [("box", (0.0, -0.05), 0.30, 0.44, 0.03, 0.0, 0.0, (128, 132, 140)),
            ("tube", on(0.0, 0.0), on(ln, 0.0), 0.20, 0.12, (234, 236, 238)),
            ("tube", on(ln, 0.0), on(ln + 0.04, 0.0), 0.22, 0.14, (150, 154, 162)),
            ("tube", on(0.34, 0.065), on(0.78, 0.065), 0.15, 0.015, (246, 198, 40)),
            ("tube", on(0.62, 0.075), on(0.72, 0.075), 0.07, 0.008, (40, 40, 46))]       # (its QR code)

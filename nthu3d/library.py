"""The Main Library in 3D, after photos of the real one, 旺宏館 (its plan: nthu/library.py).

West, a big white block.  Its two lowest storeys are dark grey and, at the front, stand back under it behind round white
columns, a wooden ceiling over them (the glass of the café there); above them ribbons of windows - long white sunshades
over those of the front - a corner of deep fins at the west end of the front, four wooden boxes of rooms standing out
of its west side one over the other, a wall of blue glass at the back.  In the middle the entrance hall: three storeys
of glass in dark frames, a flat canopy over its doors.  East, the round building faced in brown: a band of windows
round the side that faces the square, its foot a band of glass behind white columns.  Before the white block, the flag
pole in its ring of white posts.
"""

import math

from nthu import library as LB

from .util import f4, hexrgb
from .walls import arc, band, glazing, lit, moved, roof, shelf, tile, Wall, wbox

WHITE, WHITE_F = tile(hexrgb("#eeede8"), "white"), f4(hexrgb("#f3f2ee"))    # (the walls / fins, slabs, columns)
DARK = tile(hexrgb("#504d4b"), "white")
WOOD, WOOD_D = f4(hexrgb("#a8784d")), f4(hexrgb("#6e4b2e"))
BROWN, BROWN_D = tile(hexrgb("#8f7866"), "white"), tile(hexrgb("#6f5d4f"), "white")
MULL = f4(hexrgb("#3b3f43"))
GLASS = (0.4, 0.47, 0.5, 1.0)                                       # (the café, the hall: lit at night)
BLUE = (0.3, 0.5, 0.72, 1.0)
X0, X1, Z0, Z1 = LB.X0, LB.X1, LB.Z0, LB.Z1
LV, TOP = LB.LEVEL, LB.TOP
UP = LB.UNDER * LV                                                  # the top of the dark storeys
FY = LB.FINS[2] * LV                                                # where the fins begin
AH = LB.ATRIUM_UP * LV                                              # the top of the hall
L, D = X1 - X0, Z1 - Z0


def build_library(app):
    ch = app._chunks
    _front(ch)
    _back(ch)
    _west(ch)
    _east(ch)
    roof(ch, [(X0, Z0), (X1, Z0), (X1, Z1), (X0, Z1)], TOP, f4(hexrgb("#a9a7a1")))
    t = 0.15                                                        # the parapet, and what stands on the roof
    for x0, x1, z0, z1 in ((X0, X1, Z0, Z0 + t), (X0, X1, Z1 - t, Z1), (X0, X0 + t, Z0, Z1), (X1 - t, X1, Z0, Z1)):
        wbox(ch, x0, x1, TOP, TOP + 0.5, z0, z1, WHITE_F)
    wbox(ch, -12.5, -9.5, TOP, TOP + 1.1, -40.5, -37.5, f4(hexrgb("#9b9a96")))
    wbox(ch, -7.5, -4.5, TOP, TOP + 1.7, -42.3, -39.8, WHITE_F)
    _hall(ch)
    _drum(ch)
    _flag(ch)


def _ribbon(w, s0, s1, y0, y1, k, out=0.0, tint=(0.86, 0.95, 1.0), pane=0.7):
    """A ribbon of windows: a dark frame, panes about `pane` wide (some lit at night, a room at a time)."""
    w.quad(s0, s1, y0, y1, out + 0.012, MULL)
    n = max(1, int(round((s1 - s0) / pane)))
    p = (s1 - s0) / n
    for i in range(n):
        sh = 0.5 + 0.2 * (lit(w.key, k, i, 7) % 50) / 50.0
        w.quad(s0 + p * i + 0.03, s0 + p * (i + 1) - 0.03, y0 + 0.04, y1 - 0.04, out + 0.02,
               (sh * tint[0], sh * tint[1], sh * tint[2], 1.0), "win_on" if lit(w.key, k, i // 3) < 40 else "win_off")


def _dark_windows(w, s0, s1, k0):
    """The windows of the two dark storeys, a row of them on each."""
    for k in range(LB.UNDER):
        _ribbon(w, s0, s1, k * LV + 0.45, k * LV + 1.3, k0 + k, pane=0.9)


def _front(ch):
    """The front: the dark storeys standing back behind the columns, the café's glass; above, ribbons of windows under
    long sunshades, and the corner of fins at its west end."""
    w = Wall(ch, (X0, Z1), (0.0, 1.0), 81)
    f1, IN = LB.FINS[1] - X0, LB.UNDER_IN
    w.quad(0.0, L, UP, FY, 0.0, WHITE, "tile")
    w.quad(f1, L, FY, TOP, 0.0, WHITE, "tile")
    w.flat(0.0, L, -IN, 0.0, UP, WOOD, up=False)                     # the wooden ceiling over the columns
    for i in range(1, int(L / 0.6)):                                # (the joints of its boards)
        w.flat(i * 0.6 - 0.02, i * 0.6 + 0.02, -IN, 0.0, UP - 0.005, WOOD_D, up=False)
    g = w.sub(0.0, -IN, 1)                                          # the dark storeys, standing back
    g.quad(0.0, L, 0.0, UP, 0.0, DARK, "tile")
    g.quad(0.6, 6.4, 0.0, UP - 0.35, 0.015, GLASS, "win_on")        # the café: glass in dark frames, its door
    for i in range(9):
        s = 0.6 + 5.8 * i / 8
        g.quad(s - 0.04, s + 0.04, 0.0, UP - 0.35, 0.025, MULL)
    for y in (0.04, 2.3, UP - 0.39):
        g.quad(0.6, 6.4, y - 0.04, y + 0.04, 0.025, MULL)
    _dark_windows(g, 7.2, L - 0.6, 10)
    w.side(L, 0.0, UP, -IN, 0.0, DARK, False)                       # (closing it by the hall)
    for x in LB.COLUMNS:
        ch.at(x, LB.COL_Z).prism(x, LB.COL_Z, LB.COL_R, 0.0, UP, WHITE_F, n=12, top=False)
    for k in range(LB.UNDER, LB.LEVELS):                            # the ribbons, the sunshades over them
        y = k * LV
        s0 = f1 + 0.5 if y >= FY else 0.6
        _ribbon(w, s0, L - 0.6, y + 0.4, y + 1.2, k)
        if y >= FY:
            w.box(s0 - 0.1, L - 0.5, y + 1.3, y + 1.36, 0.0, 0.55, WHITE_F)
            w.box(s0 - 0.1, L - 0.5, y + 0.78, y + 0.81, 0.38, 0.5, WHITE_F)
    r = 0.9                                                         # the corner of deep fins: glass behind them,
    for k in range(LB.FINS[2], LB.LEVELS):                          # a slab at every floor
        y = k * LV
        _ribbon(w, 0.0, f1, y + 0.08, y + LV - 0.04, 40 + k, out=-r, pane=0.65)
        w.box(0.0, f1, y - 0.1, y + 0.08, -r, 0.006, WHITE_F, sides="ftb")
    w.box(0.0, f1, TOP - 0.1, TOP, -r, 0.006, WHITE_F, sides="fb")   # (and one over the top storey)
    n = 8
    for i in range(1, n):
        s = f1 * i / n
        w.box(s - 0.06, s + 0.06, FY, TOP, -r, 0.08, WHITE_F, sides="flr")
    for s, right in ((0.0, True), (f1, False)):
        w.side(s, FY, TOP, -r, 0.0, WHITE, right)


def _back(ch):
    """The back: dark below, white above, the wall of blue glass at its east end, ribbons of windows."""
    w = Wall(ch, (X1, Z0), (0.0, -1.0), 82)
    w.quad(0.0, L, 0.0, UP, 0.0, DARK, "tile")
    w.quad(0.0, L, UP, TOP, 0.0, WHITE, "tile")
    _dark_windows(w, 0.6, L - 0.6, 20)
    b0, b1, y0, y1 = 0.8, 7.6, FY - 0.15, TOP - 0.3
    w.box(b0 - 0.1, b1 + 0.1, y0 - 0.1, y1 + 0.1, 0.0, 0.114, MULL)
    w.quad(b0, b1, y0, y1, 0.12, BLUE, "win_off")
    for i in range(9):
        s = b0 + (b1 - b0) * i / 8
        w.quad(s - 0.03, s + 0.03, y0, y1, 0.13, MULL)
    k = 0
    while y0 + k * LV / 2 < y1 + 0.01:
        y = y0 + k * LV / 2
        w.quad(b0, b1, max(y0, y - 0.025), min(y1, y + 0.025), 0.13, MULL)
        k += 1
    for k in range(LB.UNDER, LB.LEVELS):
        y = k * LV
        _ribbon(w, 0.6 if y < FY else b1 + 0.6, L - 0.6, y + 0.4, y + 1.2, 50 + k)


def _west(ch):
    """The west end: ribbons of windows either side of the four wooden boxes of rooms, one over the other."""
    w = Wall(ch, (X0, Z0), (-1.0, 0.0), 83)
    IN = LB.UNDER_IN
    w.quad(0.0, D - IN, 0.0, UP, 0.0, DARK, "tile")
    w.quad(0.0, D, UP, TOP, 0.0, WHITE, "tile")
    _dark_windows(w, 0.6, D - IN - 0.6, 30)
    for k in range(LB.UNDER, LB.LEVELS):
        y = k * LV
        _ribbon(w, 0.6, 4.2, y + 0.4, y + 1.2, 60 + k)
        _ribbon(w, 8.8, D - 0.6, y + 0.4, y + 1.2, 70 + k)
        a, c = (4.9, 7.5) if k % 2 == 0 else (5.6, 8.2)
        y0, y1, o = y + 0.12, y + LV - 0.12, 0.85
        w.box(a, c, y0, y1, 0.0, o, WOOD)
        w.quad(a + 0.15, c - 0.15, y0 + 0.15, y1 - 0.15, o + 0.005, (0.3, 0.33, 0.35, 1.0), "win_off")
        for i in range(1, 8):
            yy = y0 + (y1 - y0) * i / 8
            w.quad(a + 0.08, c - 0.08, yy - 0.035, yy + 0.035, o + 0.012, WOOD_D)


def _east(ch):
    """The east end: over the hall, and beside it at the back."""
    w = Wall(ch, (X1, Z1), (1.0, 0.0), 84)
    a = Z1 - LB.ATRIUM_Z0                                           # (the hall stands before it up to here)
    w.quad(0.0, D, AH, TOP, 0.0, WHITE, "tile")
    w.quad(a, D, UP, AH, 0.0, WHITE, "tile")
    w.quad(a, D, 0.0, UP, 0.0, DARK, "tile")
    _dark_windows(w, a + 0.3, D - 0.4, 80)
    for k in range(LB.UNDER, LB.LEVELS):
        y = k * LV
        if y >= AH:
            _ribbon(w, 0.6, 5.4, y + 0.4, y + 1.2, 90 + k)
            _ribbon(w, 6.6, D - 0.6, y + 0.4, y + 1.2, 95 + k)
        else:
            _ribbon(w, a + 0.3, D - 0.4, y + 0.4, y + 1.2, 99)


def _glass_wall(w, s1, doors=None):
    """A wall of the hall: glass from the ground to its top in dark frames, a floor apart (the doors: from .. to)."""
    w.quad(0.0, s1, 0.0, AH, 0.0, GLASS, "win_on")
    n = max(1, int(round(s1 / 0.9)))
    for i in range(n + 1):
        s = s1 * i / n
        if doors and doors[0] + 0.05 < s < doors[1] - 0.05:
            continue
        w.quad(max(0.0, s - 0.04), min(s1, s + 0.04), 0.0, AH, 0.012, MULL)
    for k in range(LB.ATRIUM_UP + 1):
        y = min(AH - 0.05, max(0.05, k * LV))
        parts = ((0.0, doors[0]), (doors[1], s1)) if doors and y < 2.3 else ((0.0, s1),)
        for a, c in parts:
            w.quad(a, c, y - 0.05, y + 0.05, 0.014, MULL)
    if doors:
        a, c = doors
        m = (a + c) / 2
        w.quad(a, c, 0.0, 2.25, 0.006, (0.62, 0.64, 0.6, 1.0), "win_on")
        for s in (a, (a + m) / 2, m, (m + c) / 2, c):
            w.quad(s - 0.035, s + 0.035, 0.0, 2.25, 0.016, MULL)
        w.quad(a, c, 2.22, 2.3, 0.016, MULL)


def _hall(ch):
    """The entrance hall: three storeys of glass, a flat canopy over the doors, a dark edge round its roof."""
    ax0, ax1, az0 = LB.ATRIUM[0], LB.ATRIUM[1], LB.ATRIUM_Z0
    W_ = ax1 - ax0
    m = LB.DOOR[0] - ax0
    front = Wall(ch, (ax0, Z1), (0.0, 1.0), 85)
    _glass_wall(front, W_, (m - 1.1, m + 1.1))
    _glass_wall(Wall(ch, (ax1, Z1), (1.0, 0.0), 86), Z1 - az0)
    _glass_wall(Wall(ch, (ax1, az0), (0.0, -1.0), 87), W_)
    roof(ch, [(ax0, az0), (ax1, az0), (ax1, Z1), (ax0, Z1)], AH, f4(hexrgb("#6d6f70")))
    e = 0.02                                                        # (a little proud of the glass)
    for x0, x1, z0, z1 in ((ax0, ax1 + e, Z1 - 0.12, Z1 + e), (ax0, ax1 + e, az0 - e, az0 + 0.12), (ax1 - 0.12, ax1 + e, az0, Z1)):
        wbox(ch, x0, x1, AH - 0.25, AH + 0.2, z0, z1, MULL)
    front.box(m - 1.7, m + 1.7, 2.6, 2.75, 0.0, 1.2, MULL)          # the canopy, a light under it
    lx, lz = LB.LIGHTS[0]
    ch.at(lx, lz, "lamp").blob(lx, 3.1, lz, 0.1, f4((255, 246, 220)))


def _drum(ch):
    """The round building: brown, a darker rim; a band of windows round the side towards the square; its foot glass,
    set back behind white columns."""
    cx, cz, r, h = LB.DRUM
    fy = LB.DRUM_FOOT
    n = 40
    out = arc(cx, cz, r, r, 2 * math.pi, 0.0, n)                    # (left to right seen from outside: the angle falls)
    band(ch, out, fy, h - 0.4, BROWN)
    band(ch, out, h - 0.4, h, BROWN_D, out=0.06)
    shelf(ch, moved(out, 0.06), out, h - 0.4, BROWN_D, up=False, layer="tile")
    roof(ch, out[:-1], h, f4(hexrgb("#8c8984")))
    rin = r - 0.6
    inner = arc(cx, cz, rin, rin, 2 * math.pi, 0.0, n)
    glazing(ch, inner, 0.0, fy, rows=((0.0, 0.78), (0.78, 1.0)), tint=(0.62, 0.7, 0.72), key=88, share=55,
            frame=hexrgb("#3b3f43"))
    shelf(ch, out, inner, fy, WHITE_F, up=False)                    # (the underside of the brown over the glass)
    for i in range(16):
        a = 2 * math.pi * (i + 0.5) / 16
        x, z = cx + math.cos(a) * (r - 0.28), cz + math.sin(a) * (r - 0.28)
        ch.at(x, z).prism(x, z, 0.2, 0.0, fy, WHITE_F, n=10, top=False)
    for a0, a1, y0, y1, k in ((200, 60, 4.3, 5.1, 89), (-20, -100, 5.9, 6.6, 90)):    # (and a shorter one high up
        glazing(ch, arc(cx, cz, r, r, math.radians(a0), math.radians(a1), int((a0 - a1) / 9)), y0, y1,   # at the back)
                tint=(0.78, 0.82, 0.84), key=k, share=40, frame=hexrgb("#5a524b"), out=0.03)


def _flag(ch):
    """The flag pole: on a round white base in a ring of white posts, the flag at its top."""
    fx, fz = LB.FLAG
    b = ch.at(fx, fz)
    b.prism(fx, fz, 0.75, 0.0, 0.25, WHITE_F, n=16)
    b.prism(fx, fz, 0.06, 0.25, 11.0, f4(hexrgb("#e4e4e2")), n=8)
    b.blob(fx, 11.32, fz, 0.1, f4(hexrgb("#d8b24a")))
    for i in range(10):
        a = 2 * math.pi * i / 10
        px, pz = fx + math.cos(a) * 1.2, fz + math.sin(a) * 1.2
        ch.at(px, pz).prism(px, pz, 0.09, 0.0, 0.55, WHITE_F, n=8)
    y0, y1, x1 = 9.95, 11.0, fx + 1.62
    wbox(ch, fx + 0.06, x1, y0, y1, fz - 0.01, fz + 0.01, hexrgb("#d52b1e"))
    cy = (y1 + (y0 + y1) / 2) / 2
    wbox(ch, fx + 0.06, fx + 0.84, (y0 + y1) / 2, y1, fz - 0.013, fz + 0.013, hexrgb("#1f3a93"))
    for side in (1.0, -1.0):
        Wall(ch, (fx, fz + 0.015 * side), (0.0, side)).disc(0.45 * side, cy, 0.12, 0.0, f4(hexrgb("#f4f4f4")), n=12)

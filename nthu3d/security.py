"""The Security Office in 3D, after a photo of the real one (its plan: nthu/security.py).

A low white house on a grey plinth under a flat white roof that reaches out over it - further on the right, as a
carport; along its front a window with notices in it, the door (glass over grey), a blue notice board and another
window; a window in each end.  Before its left end the car park's machines on an island edged in yellow - a teal
one, a grey one with its screen, a barrier raised - and two yellow bollards; on the right a red no-entry sign.
"""

from nthu import security as SE

from .util import f4, hexrgb
from .walls import Wall, wbar, wbox

WHITE, PLINTH = f4(hexrgb("#f4f4f0")), f4(hexrgb("#9a9c9e"))
GREY, YELLOW = hexrgb("#8c9094"), hexrgb("#f2c21e")
X0, X1, Z0, Z1 = SE.X0, SE.X1, SE.Z0, SE.Z1


def build_security(app):
    ch = app._chunks
    L, D, H = X1 - X0, Z1 - Z0, SE.WALL
    front = Wall(ch, (X0, Z1), (0.0, 1.0), 81)
    walls = ((front, L), (Wall(ch, (X1, Z1), (1.0, 0.0), 82), D), (Wall(ch, (X0, Z0), (-1.0, 0.0), 83), D),
             (Wall(ch, (X1, Z0), (0.0, -1.0), 84), L))
    for w, ln in walls:
        w.quad(0.0, ln, 0.0, H, 0.0, WHITE)
        w.box(0.0, ln, 0.0, 0.16, 0.0, 0.03, PLINTH, sides="ftlr")
    for i, (a, b) in enumerate(SE.WINDOWS):                        # the front: windows, the door, the notice board
        front.window(a, b, 0.95, 2.1, i, cols=2, transom=0.25, frame=hexrgb("#c4c6c8"))
    a, b = SE.WINDOWS[0]
    for k, (s, y) in enumerate(((a + 0.12, 1.55), (a + 0.42, 1.35))):   # (notices taped inside the left window)
        front.quad(s, s + 0.24, y, y + 0.32, 0.045, f4(hexrgb("#f6f6f2" if k else "#f2eeda")))
    d0, d1 = SE.DOOR
    front.quad(d0 - 0.06, d1 + 0.06, 0.0, 2.22, 0.01, f4(hexrgb("#7c8084")))
    front.quad(d0, d1, 0.0, 1.0, 0.02, f4(hexrgb("#a4a8ac")))
    front.glass(d0 + 0.05, d1 - 0.05, 1.05, 2.12, 0.02, 0.48, True)
    front.quad(d1 - 0.16, d1 - 0.08, 1.02, 1.08, 0.03, f4(hexrgb("#d8dadc")))     # (its handle)
    b0, b1 = SE.BOARD
    front.quad(b0, b1, 1.15, 1.85, 0.02, f4(hexrgb("#24468e")))
    for j in range(6):
        front.quad(b0 + 0.08, b1 - 0.08 - 0.12 * (j % 2), 1.72 - 0.1 * j, 1.75 - 0.1 * j, 0.025, f4(hexrgb("#dfe6f2")))
    for w, ln in walls[1:3]:                                        # a window in each end
        w.window(ln / 2 - 0.45, ln / 2 + 0.45, 1.0, 2.0, 5, cols=2, transom=0.25, frame=hexrgb("#c4c6c8"))
    sw, se, sb, sf, t = SE.SLAB                                     # the flat roof, reaching out; its grey edge
    wbox(ch, X0 + sw, X1 + se, H, H + t, Z0 - sb, Z1 + sf, (246, 246, 243))
    wbox(ch, X0 + sw - 0.01, X1 + se + 0.01, H + t - 0.05, H + t - 0.02, Z0 - sb - 0.01, Z1 + sf + 0.01, (168, 172, 178))
    lx, lz = SE.LIGHTS[0]                                           # the lamp under the roof, over the door
    ch.at(lx, lz, "lamp").blob(lx, H - 0.06, lz, 0.07, f4((255, 246, 220)))
    _machines(ch)
    sx, sz = SE.SIGN                                                # the no-entry sign on its pole
    wbar(ch, (sx, 0.0, sz), (sx, 2.35, sz), 0.07, (120, 124, 130))
    fw = Wall(ch, (sx, sz + 0.05), (0.0, 1.0), 85)
    fw.disc(0.0, 2.05, 0.3, 0.0, f4(hexrgb("#d42a2e")), n=24)
    fw.quad(-0.2, 0.2, 2.0, 2.1, 0.004, f4(hexrgb("#f6f6f4")))
    fw.disc(0.0, 2.05, 0.3, -0.012, f4(hexrgb("#b8bcc0")), n=24)    # (its back)


def _machines(ch):
    """The car park's machines on their island: a yellow edge, a teal one, a grey one with a screen, a barrier
    raised, two yellow bollards."""
    x0, z0, x1, z1 = SE.ISLAND
    wbox(ch, x0, x1, 0.0, 0.15, z0, z1, YELLOW)
    wbox(ch, x0 + 0.08, x1 - 0.08, 0.15, 0.16, z0 + 0.08, z1 - 0.08, (176, 176, 170))
    cx = (x0 + x1) / 2
    wbox(ch, cx - 0.17, cx + 0.17, 0.16, 1.4, z0 + 0.2, z0 + 0.5, (38, 150, 152))          # the teal one
    wbox(ch, cx - 0.12, cx + 0.12, 1.0, 1.22, z0 + 0.501, z0 + 0.51, (24, 60, 70))
    wbox(ch, cx - 0.16, cx + 0.16, 0.16, 1.55, z0 + 0.7, z0 + 1.0, GREY)                    # the grey one, its screen
    wbox(ch, cx - 0.11, cx + 0.11, 1.15, 1.38, z0 + 1.001, z0 + 1.01, (40, 54, 70))
    wbox(ch, cx - 0.06, cx + 0.06, 0.8, 0.9, z0 + 1.001, z0 + 1.02, (230, 196, 40))
    bz = z0 + 1.35
    wbox(ch, cx - 0.14, cx + 0.14, 0.16, 1.05, bz - 0.12, bz + 0.12, (226, 228, 230))     # the barrier, its arm up
    wbar(ch, (cx, 0.95, bz), (cx - 0.25, 3.3, bz), 0.07, (246, 246, 244))
    for k in range(3):
        y = 1.4 + 0.6 * k
        a = (cx - 0.25 * (y - 0.95) / 2.35, y, bz)
        b = (cx - 0.25 * (y + 0.25 - 0.95) / 2.35, y + 0.25, bz)
        wbar(ch, a, b, 0.075, (212, 42, 46))
    for dx in (-0.2, 0.2):                                          # two yellow bollards at its end
        wbar(ch, (cx + dx, 0.15, z1 - 0.3), (cx + dx, 0.9, z1 - 0.3), 0.12, (242, 194, 30))
        wbar(ch, (cx + dx, 0.62, z1 - 0.3), (cx + dx, 0.69, z1 - 0.3), 0.13, (40, 40, 44))

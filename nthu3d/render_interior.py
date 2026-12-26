"""Building interiors in 3D (port of render_interior.py of the pygame version).

Every room of nthu/interiors.py is built once, while the game loads, into a few merged meshes:
    solid  floor, checker tiles, rugs, walls, trims, posters, door posts, furniture - lit by the fixed indoor light
    glow   ceiling, ceiling lights, EXIT sign - unshaded (the pygame version drew them without light too)
    sky    window panes - unshaded, the colour of the sky outside (it changes with the hour)
    door   the bright doorway - the same, a little brighter
plus one small mesh per spot (the pulsing yellow marks on the floor where you can do something).

A room sits at the origin in its own local coordinates - the very ones nthu/interiors.py and int_free() use, so
walking and collisions need no conversion - and the outdoor world is hidden while you are inside.
"""

import math

from ursina import Color, Entity, Text, camera

from nthu.i18n import tr
from nthu.interiors import IN_H, ROOMS

from .bed import MADE, Blanket, pillow
from .camguard import CLEAR_IN, CamGuard
from .coords import U
from .fonts import cjk_font
from .meshes import MIRROR_MASK, MeshBuilder
from .shaders import world_shader
from .util import f4, hexrgb, mix

NEAR_IN, NEAR_OUT = 0.1, 0.2          # camera near plane indoors / outdoors (indoors you get much closer to things)
WHITE = f4((255, 255, 255))


def _col(rgb255, a=1.0):
    return Color(rgb255[0] / 255.0, rgb255[1] / 255.0, rgb255[2] / 255.0, a)


class InteriorMixin:
    def setup_interiors(self):
        self.rooms = {}
        self._room_cache = {}
        self._shown_inside = "?"                 # (forces the first show_room)

    def room_data(self, key):
        """Port of InteriorDrawMixin.room_data: items split into flat / solid, posters, where the windows go."""
        d = self._room_cache.get(key)
        if d is None:
            r = ROOMS[key]
            flat, solid = [], []
            for x, z, w, dd, h, col, y0, sol in r["items"]:
                it = (x, z, w, dd, h, hexrgb(col), y0)
                (flat if (h <= 0.02 and y0 <= 0.02) else solid).append(it)      # (paint, a rug: nobody sees its sides)
            panels = [(wl, u, y0, w, h, hexrgb(c)) for wl, u, y0, w, h, c in r["panels"]]
            wins = list(r["wins"]) if r.get("wins") is not None else []
            if r["windows"] and r.get("wins") is None:          # windows on the east / west walls, away from the posters
                for wl, ln in (("e", r["d"]), ("w", r["d"])):
                    n = 3 if ln >= 11 else 2
                    for i in range(n):
                        u = (i - (n - 1) / 2) * (ln / (n + 0.4))
                        if all(not (p[0] == wl and abs(p[1] - u) < (p[3] + 1.8) / 2 + 0.25) for p in panels):
                            wins.append((wl, u, 1.05, 1.8, 1.25))
            d = dict(r=r, flat=flat, solid=solid, panels=panels, wins=wins, floor=hexrgb(r["floor"]), wall=hexrgb(r["wall"]),
                     ceil=hexrgb(r["ceil"]), trim=hexrgb(r["trim"]))
            self._room_cache[key] = d
        return d

    # ================= build (once per room) =================
    def build_room(self, key):
        D = self.room_data(key)
        r = D["r"]
        hw, hd, H = r["w"] / 2, r["d"] / 2, r.get("h", IN_H)
        ridge = r.get("gable")
        root = Entity(parent=self.world_root, name=f"room_{key}", enabled=False)
        solid, glow, sky, door = MeshBuilder(), MeshBuilder(), MeshBuilder(), MeshBuilder()
        guard = CamGuard(CLEAR_IN)
        # floor (checkered tiles), door mat, rugs
        base = D["floor"]
        solid.rect((-hw, -hd, hw, hd), 0.0, f4(base))
        if r.get("tiles"):                                  # small tiles: grout lines between them
            ts, g = r["tiles"], f4(mix(base, (0, 0, 0), 0.2))
            for i in range(1, int(r["w"] / ts) + 1):
                if -hw + i * ts < hw - 0.05:
                    solid.rect((-hw + i * ts - 0.008, -hd, -hw + i * ts + 0.008, hd), 0.004, g)
            for j in range(1, int(r["d"] / ts) + 1):
                if -hd + j * ts < hd - 0.05:
                    solid.rect((-hw, -hd + j * ts - 0.008, hw, -hd + j * ts + 0.008), 0.004, g)
        else:
            alt, ts = f4(mix(base, (0, 0, 0), 0.10)), 2.0
            for i in range(int(math.ceil(r["w"] / ts))):
                for j in range(int(math.ceil(r["d"] / ts))):
                    if (i + j) % 2 == 0:
                        x0, z0 = -hw + i * ts, -hd + j * ts
                        solid.rect((x0, z0, min(hw, x0 + ts), min(hd, z0 + ts)), 0.004, alt)
        solid.rect((-1.1, hd - 1.15, 1.1, hd - 0.12), 0.01, f4((62, 58, 52)))
        for x, z, ww, dd, h, col, y0 in D["flat"]:
            solid.rect((x - ww / 2, z - dd / 2, x + ww / 2, z + dd / 2), y0 + h, f4(col))
        for pts, col, y in r.get("floor_art", ()):           # patterns on the floor (the church's aisle)
            solid.face([(x, y, z) for x, z in pts], f4(hexrgb(col)), (0, 1, 0))
        # ceiling with lights
        if ridge:                                           # a gable: two slopes up to the ridge, a grid of tiles on them
            self._gable_ceiling(glow, hw, hd, H, ridge, D["ceil"])
        else:
            glow.face(((-hw, H, -hd), (hw, H, -hd), (hw, H, hd), (-hw, H, hd)), f4(mix(D["ceil"], (30, 30, 40), 0.22)), (0, -1, 0))
        if r.get("tiles") and not ridge:                    # small floor tiles: a suspended ceiling, its grid
            ts, g = r["tiles"], f4(mix(D["ceil"], (30, 30, 40), 0.34))
            for i in range(1, int(r["w"] / ts) + 1):
                x = -hw + i * ts
                if x < hw - 0.05:
                    glow.face(((x - 0.012, H - 0.005, -hd), (x + 0.012, H - 0.005, -hd), (x + 0.012, H - 0.005, hd),
                               (x - 0.012, H - 0.005, hd)), g, (0, -1, 0))
            for j in range(1, int(r["d"] / ts) + 1):
                z = -hd + j * ts
                if z < hd - 0.05:
                    glow.face(((-hw, H - 0.005, z - 0.012), (hw, H - 0.005, z - 0.012), (hw, H - 0.005, z + 0.012),
                               (-hw, H - 0.005, z + 0.012)), g, (0, -1, 0))
        for pts, col, dy in r.get("ceil_art", ()):           # shapes on the ceiling (the Student Union's coffers)
            glow.face([(x, H - dy, z) for x, z in pts], f4(hexrgb(col)), (0, -1, 0))
        for lx in (range(int(-hw + 2), int(hw - 1), 4) if not ridge and r.get("lamps", True) else ()):   # (a gable: its own)
            for lz in range(int(-hd + 2), int(hd - 1), 4):
                glow.face(((lx - 0.7, H - 0.02, lz - 0.25), (lx + 0.7, H - 0.02, lz - 0.25),
                           (lx + 0.7, H - 0.02, lz + 0.25), (lx - 0.7, H - 0.02, lz + 0.25)), f4((255, 250, 228)), (0, -1, 0))

        # walls: local u runs along the wall, every face looks into the room
        def wp(wl, u, y, off=0.0):
            return {"n": (u, y, -hd + off), "s": (u, y, hd - off), "e": (hw - off, y, u), "w": (-hw + off, y, u)}[wl]

        def quad(b, wl, u0, u1, y0, y1, col, off=0.0):
            b.face((wp(wl, u0, y0, off), wp(wl, u1, y0, off), wp(wl, u1, y1, off), wp(wl, u0, y1, off)), col, inward[wl])
        inward = {"n": (0, 0, 1), "s": (0, 0, -1), "e": (-1, 0, 0), "w": (1, 0, 0)}
        span = {"n": hw, "s": hw, "e": hd, "w": hd}
        wc, tc = f4(D["wall"]), f4(D["trim"])
        for wl in ("n", "s", "e", "w"):
            a = span[wl]
            if wl == "s" and r["door"]:                         # the door wall: two pieces and a header over the doorway
                for u0, u1 in ((-a, -0.95), (0.95, a)):
                    quad(solid, wl, u0, u1, 0.0, H, wc)
                    guard.box(((u0, hd), (u1, hd), (u1, hd), (u0, hd)), 0.0, H)     # (the door jambs)
                quad(solid, wl, -0.95, 0.95, 2.35, H, wc)
            else:
                quad(solid, wl, -a, a, 0.0, H, wc)
            if ridge and wl in "ns":                                 # (the gable's end)
                solid.face((wp(wl, -a, H), wp(wl, a, H), wp(wl, 0.0, ridge)), wc, inward[wl])
            quad(solid, wl, -a, a, 0.0, 0.16, tc, off=0.01)          # baseboard
            quad(solid, wl, -a, a, H - 0.14, H, tc, off=0.01)        # top band
        for wl, pts, col, off in r.get("art", ()):                   # shapes on the walls (the church's mosaic ...)
            solid.face([wp(wl, u, y, off) for u, y in pts], f4(hexrgb(col)), inward[wl])
        placed = []                                                  # posters / boards
        for wl, u, y0, pw, ph, pc in D["panels"]:
            box = (u - pw / 2 - 0.07, u + pw / 2 + 0.07, y0 - 0.07, y0 + ph + 0.07)
            # a poster on top of an earlier one (the red cross on the hospital board) sits a little further out -
            # the pygame version just drew it later; with a depth buffer equal distances would flicker
            lv = 1 + max([p[5] for p in placed if p[0] == wl and p[1] < box[1] and box[0] < p[2] and p[3] < box[3] and box[2] < p[4]],
                         default=-1)
            placed.append((wl,) + box + (lv,))
            quad(solid, wl, box[0], box[1], box[2], box[3], f4(mix(pc, (0, 0, 0), 0.5)), off=0.02 + 0.03 * lv)
            quad(solid, wl, u - pw / 2, u + pw / 2, y0, y0 + ph, f4(pc), off=0.035 + 0.03 * lv)
        for wl, u, y0, ww, wh in D["wins"]:                           # windows: frame + four panes of sky (more, up
            quad(solid, wl, u - ww / 2 - 0.08, u + ww / 2 + 0.08, y0 - 0.08, y0 + wh + 0.08, tc, off=0.03)   # a tall one)
            rows = max(2, round(wh / 0.8))
            for i in range(2):
                for j in range(rows):
                    ua, ub = u - ww / 2 + i * ww / 2 + 0.03, u - ww / 2 + (i + 1) * ww / 2 - 0.03
                    ya, yb = y0 + j * wh / rows + 0.03, y0 + (j + 1) * wh / rows - 0.03
                    quad(sky, wl, ua, ub, ya, yb, WHITE, off=0.05)
        if r["door"]:                                           # the doorway: bright outside, wooden posts, an EXIT sign
            door.face(((-0.95, 0, hd + 0.01), (0.95, 0, hd + 0.01), (0.95, 2.35, hd + 0.01), (-0.95, 2.35, hd + 0.01)), WHITE, (0, 0, -1))
            for sx in (-1, 1):
                solid.face(((sx * 0.95 - 0.05, 0, hd - 0.02), (sx * 0.95 + 0.05, 0, hd - 0.02),
                            (sx * 0.95 + 0.05, 2.4, hd - 0.02), (sx * 0.95 - 0.05, 2.4, hd - 0.02)), f4((84, 58, 40)), (0, 0, -1))
            glow.face(((-0.62, 2.5, hd - 0.03), (0.62, 2.5, hd - 0.03), (0.62, 2.98, hd - 0.03), (-0.62, 2.98, hd - 0.03)),
                      f4((30, 170, 80)), (0, 0, -1))
        # furniture (closed boxes - also from below - and kept away from the eye)
        for x, z, ww, dd, h, col, y0 in D["solid"]:
            cor = solid.box(x, z, ww, dd, h, f4(col), y0=y0, tcol=f4(mix(col, (110, 110, 118), 0.5)))
            guard.box(cor, y0, y0 + h)
        for p0, p1, th, col in r.get("rails", ()):                    # thin bars, sloping ones too (Long Ka's stair rail)
            solid.obox(p0, p1, th, th, f4(hexrgb(col)))

        def rods(b, bars):                                            # round bars: dumbbells, barbells
            for p0, p1, th, col in bars:
                b.rod(p0, p1, th, th, f4(hexrgb(col)), n=10 if th < 0.07 else 18)
        rods(solid, r["rods"])
        for x, z, ww, dd, h, col, y0, _sol in r.get("glows", ()):        # lamps (the church's chandeliers)
            glow.box(x, z, ww, dd, h, f4(hexrgb(col)), y0=y0)
        by, bw = r["bed_y"], r["bed_w"]                               # (a loft bed: higher, narrower)
        for x, z, col in r["beds"]:
            pillow(solid, x, by + 0.485, z - 1.17, min(0.92, bw - 0.3), 0.48, 0.17, f4((246, 246, 248)))
        back = MeshBuilder()                                         # (what the mirrors hang on: their camera does not see it)
        for x, z, ww, dd, h, col, y0, _sol in r["behind"]:
            cor = back.box(x, z, ww, dd, h, f4(hexrgb(col)), y0=y0)
            guard.box(cor, y0, y0 + h)
        guard.freeze()
        room = dict(root=root, guard=guard, spots=[],
                    solid=solid.entity(root, world_shader, name="room_solid"),
                    glow=glow.entity(root, world_shader, emissive=True, shadows=False, name="room_glow"),
                    sky=sky.entity(root, world_shader, emissive=True, shadows=False, name="room_sky"),
                    door=door.entity(root, world_shader, emissive=True, shadows=False, name="room_door"))
        e = room["behind"] = back.entity(root, world_shader, name="room_behind")
        if e is not None:
            e.hide(MIRROR_MASK)
        room["blankets"] = [(x, z, Blanket(root, x, z, hexrgb(col), by, bw)) for x, z, col in r["beds"]]
        room["glass"] = [self.build_glass(root, m) for m in r["mirrors"]]
        signs = [("s", 0.0, 2.74, tr("exit_sign"), 10)] if r["door"] else []
        turn = {"s": 180, "n": 0, "w": -90, "e": 90}                # (the words face into the room)
        cjk = cjk_font()                                             # (bold, with Chinese characters: shop signs)
        for sg in signs + r["signs"]:                                # the EXIT sign, words on the walls
            wl, u, y, text, size = sg[:5]
            bold = (len(sg) > 7 and sg[7]) or not text.isascii()
            if not text.isascii() and not cjk:                       # (no Chinese font on this computer)
                continue
            col = hexrgb(sg[5]) if len(sg) > 5 else (255, 255, 255)
            if len(sg) > 6:                                          # (on something standing out from the wall)
                off = sg[6]
            else:                                                    # (in front of the poster it is on)
                lv = max([p[5] for p in placed if p[0] == wl and p[1] <= u <= p[2] and p[3] <= y <= p[4]], default=0)
                off = 0.05 + 0.03 * lv
            kw = dict(font=cjk) if bold and cjk else {}
            sign = Text(parent=root, text=text, position=U(*wp(wl, u, y, off)), origin=(0, 0), scale=size,
                        rotation_y=turn[wl], color=_col(col), ignore=True, **kw)
            sign.setLightOff()
        for sp in r["spots"]:                                        # the pulsing yellow marks
            b = MeshBuilder()
            b.ground([(math.cos(i * 0.7854), math.sin(i * 0.7854)) for i in range(8)], 0.03, WHITE)
            e = b.entity(root, world_shader, emissive=True, shadows=False, name="spot")
            e.position = U(sp[0], 0.0, sp[1])
            room["spots"].append(e)
        room["shutters"] = []                                        # a counter's roller shutter: down while it is shut
        for place, boxes in r["shutters"]:
            b = MeshBuilder()
            for x, z, ww, dd, h, col, y0, _sol in boxes:
                b.box(x, z, ww, dd, h, f4(hexrgb(col)), y0=y0)
            e = b.entity(root, world_shader, name="shutter")
            e.enabled = False
            room["shutters"].append((place, e))
        room["away"] = []                                            # what is in your hands while a scene of that kind plays
        for kind, bars in r["away"].items():
            b = MeshBuilder()
            rods(b, bars)
            room["away"].append((kind, b.entity(root, world_shader, name="away")))
        self.rooms[key] = room
        return room

    @staticmethod
    def _gable_ceiling(glow, hw, hd, H, ridge, ceil):
        """The two slopes of a gable ceiling (seen from below), a grid of square tiles on them, the ridge."""
        base, g = f4(mix(ceil, (30, 30, 40), 0.18)), f4(mix(ceil, (30, 30, 40), 0.36))
        rise = ridge - H
        sl = math.hypot(rise, hw)
        for sx in (-1.0, 1.0):
            nrm = (-sx * rise / sl, -hw / sl, 0.0)

            def p(k, z, d=0.0):                                  # k: 0 at the wall .. 1 at the ridge; d: below the slope
                return (sx * hw * (1.0 - k) + nrm[0] * d, H + rise * k + nrm[1] * d, z)
            glow.face((p(0, -hd), p(1, -hd), p(1, hd), p(0, hd)), base, nrm)
            n = max(1, round(sl / 0.9))
            for i in range(1, n):                                # lines along the room ...
                k, e = i / n, 0.012 / sl
                glow.face((p(k - e, -hd, 0.005), p(k + e, -hd, 0.005), p(k + e, hd, 0.005), p(k - e, hd, 0.005)), g, nrm)
            m = max(1, round(2 * hd / 0.9))
            for j in range(1, m):                                # ... and across it
                z = -hd + 2 * hd * j / m
                glow.face((p(0, z - 0.012, 0.005), p(1, z - 0.012, 0.005), p(1, z + 0.012, 0.005), p(0, z + 0.012, 0.005)), g, nrm)
        glow.box(0.0, 0.0, 0.3, 2 * hd, 0.16, f4(mix(ceil, (255, 255, 255), 0.3)), y0=ridge - 0.12)

    def build_rooms(self):
        """Build every room while the game loads (XCB alone took a third of a second, as you walked in)."""
        for key in ROOMS:
            if key not in self.rooms:
                self.build_room(key)

    # ================= per frame =================
    def show_room(self):
        """Swap between the outdoor world and the room you are in when that changes (another building, another floor)."""
        key = self.room
        if key == self._shown_inside:
            return
        self._shown_inside = key
        for k, room in self.rooms.items():
            room["root"].enabled = False
        if key:
            room = self.rooms.get(key) or self.build_room(key)
            room["root"].enabled = True
        outdoors = key is None
        self.island_root.enabled = outdoors
        self.sea.enabled = outdoors
        for _r, e in self.ripples:
            e.enabled = outdoors
        camera.clip_plane_near = NEAR_OUT if outdoors else NEAR_IN
        self._sun_t = -1.0                                       # re-aim the light at once (indoor light / the sun)

    def room_guard_blocked(self, x, z):
        room = self.rooms.get(self.room)
        return room is not None and room["guard"].blocked(x, z)

    def update_room(self, dt):
        room = self.rooms.get(self.room)
        if room is None:
            return
        pulse = math.sin(self.clock_t * 4.0)
        k = 0.5 + 0.5 * pulse
        spot_col = _col(mix((70, 60, 20), (255, 224, 90), 0.5 + 0.5 * k))
        rr = 0.45 + 0.1 * k
        for e in room["spots"]:                                  # (hidden while a scene plays, as before)
            if e.enabled != (not self.act and not self.mirror):
                e.enabled = not self.act and not self.mirror
            e.scale = (rr, 1.0, rr)
            e.color = spot_col
        e = room["behind"]                                       # (looking out of a mirror, your eye is in what it hangs on:
        if e is not None and e.enabled != (not self.mirror):     #  the side of the wardrobe hid half of you)
            e.enabled = not self.mirror
        st = self.act["stage"] if self.act else None
        for x, z, e in room["blankets"]:                         # (made, but for the one you sleep in)
            mine = st and st["kind"] == "sleep" and st["pos"] == (x, z)
            e.drape(self.bed_cover(st, self.act["t"], self.act["dur"]) if mine else MADE)
        for kind, e in room["away"]:
            there = not (st and st["kind"] == kind)
            if e.enabled != there:
                e.enabled = there
        for place, e in room["shutters"]:
            shut = bool(self.shut_why(place))
            if e.enabled != shut:
                e.enabled = shut
        sky = mix(self.sky_bot, (255, 255, 255), 0.25)
        if room["sky"] is not None:                              # (the church has no windows)
            room["sky"].color = _col(sky)
        if room["door"] is not None:
            room["door"].color = _col(mix(sky, (255, 255, 255), 0.3))

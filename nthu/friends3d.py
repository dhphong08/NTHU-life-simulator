"""Friends and teachers around you: where they stand and how close you must be to talk."""

import math
import zlib

from .i18n import tr
from .interiors import int_free, ROOMS
from .social import FRIENDS
from .world import BENCHES, blocked_pt


TALK_R = 2.3                                   # how close you must be to talk to somebody
TIER_COL = [(150, 156, 170), (110, 200, 230), (110, 215, 130), (240, 215, 90), (245, 150, 70), (250, 110, 170)]   # name tag colour by friend level


class FriendViewMixin:
    # ---------- where people stand ----------
    def room_spots(self, key):
        """Places in a room where visitors can stand ({'teacher': [...], 'student': [...]}): free floor, away from the door and the
        things you use, chosen once per room."""
        cache = self._room_spots
        if key in cache:
            return cache[key]
        r = ROOMS[key]
        hw, hd = r["w"] / 2 - 1.0, r["d"] / 2 - 1.0
        cands, x = [], -hw
        while x <= hw + 1e-6:
            z = -hd
            while z <= hd + 1e-6:
                if (int_free(key, x, z, 0.65) and not (z > r["d"] / 2 - 3.6 and abs(x) < 2.6)
                        and all(math.hypot(x - sx, z - sz) > 1.7 for sx, sz, *_ in r["spots"])
                        and all(math.hypot(x - n[0], z - n[1]) > 1.3 for n in r["npcs"])):
                    cands.append((round(x, 2), round(z, 2)))
                z += 0.6
            x += 0.6
        out = {"teacher": [], "student": []}
        for p in sorted(cands, key=lambda p: (p[1], abs(p[0]))):                       # teachers: near the front wall
            if all(math.hypot(p[0] - q[0], p[1] - q[1]) > 2.6 for q in out["teacher"]) and len(out["teacher"]) < 2:
                out["teacher"].append(p)
        for p in sorted(cands, key=lambda p: zlib.crc32(f"{key}{p}".encode())):
            if (all(math.hypot(p[0] - q[0], p[1] - q[1]) > 2.0 for q in out["student"] + out["teacher"])
                    and len(out["student"]) < 6):
                out["student"].append(p)
        cache[key] = out
        return out

    def lake_spots(self):
        """Standing places behind some of the lake benches."""
        if self._lake_spots is None:
            spots = []
            for i in (2, 6, 10):                       # (Cheng Kung Lake's)
                bx, bz, by = BENCHES[i % len(BENCHES)]
                for back, side in ((1.7, 0.0), (1.7, 1.5), (1.7, -1.5), (2.4, 0.0)):
                    x = bx - math.sin(by) * back + math.cos(by) * side
                    z = bz - math.cos(by) * back - math.sin(by) * side
                    if not blocked_pt(x, z, 0.45, 0.35):
                        spots.append((x, z))
                        break
            self._lake_spots = spots
        return self._lake_spots

    def friends_here(self):
        """Everybody around you right now: [dict(fid, x, z, head)], in the coordinates of the room (or of the world outdoors)."""
        if self.over:
            return []
        fids = self.friends_at(self.inside or "lake")
        if not fids:
            return []
        px, pz = self.walk_pos
        if self.inside:
            spots = self.room_spots(self.room)
        else:
            sp = self.lake_spots()
            spots = {"teacher": sp, "student": sp}
        used, out = set(), []
        for fid in fids:
            role = FRIENDS[fid]["role"]
            pool = (spots["teacher"] if role == "teacher" else spots["student"]) or spots["teacher"] or spots["student"]
            if not pool:
                continue
            start, pick = zlib.crc32(fid.encode()) % len(pool), None
            for k in range(len(pool)):                                  # the first free spot, starting from "their" spot
                p = pool[(start + k) % len(pool)]
                if p not in used:
                    pick = p
                    break
            if pick is None:
                continue
            used.add(pick)
            x, z = pick
            near = math.hypot(px - x, pz - z)
            head = math.atan2(px - x, pz - z) if near < 9.0 else (math.pi if self.inside else 0.0)
            out.append(dict(fid=fid, x=x, z=z, head=head))
        return out

    def friend_near(self, maxd=TALK_R):
        """(distance, person) of the nearest person you can talk to."""
        if self.biking or self.anim or self.act:
            return None
        px, pz = self.walk_pos
        best = None
        for f in self.friends_here():
            d = math.hypot(px - f["x"], pz - f["z"])
            if d <= maxd and (best is None or d < best[0]):
                best = (d, f)
        return best

    def friend_prompt(self, f):
        fid = f["fid"]
        return dict(text=tr("p_talk", name=FRIENDS[fid]["name"], lv=self.friend_level(fid)),
                    act=lambda: self.open_friend_menu(fid), ok=True)
    # (the people and their name tags are drawn by nthu3d/people.py and nthu3d/ui.py)

"""Path finding on the map grid, polyline helpers and lane offsets for vehicles."""

import math
from collections import deque
from functools import lru_cache

from . import lake as LK
from .world import ARMS, blocked_pt, CARR, CW, FOOT, LAKE_PATH_MARGIN, LANE, NODES, PC, SIDE, WORLD_X, WORLD_Z


# ---------- path finding (the pink way to a place, the trips): sidewalks are cheap, lawns dearer, and on foot a road
# is crossed at a zebra crossing - stepping onto the carriageway anywhere else costs as much as a long detour ----------
GX0, GZ0 = int(math.floor(WORLD_X[0])) - 2, int(math.floor(WORLD_Z[0])) - 2   # grid origin and size (1 unit cells):
GN, GM = int(math.ceil(WORLD_X[1])) + 2 - GX0, int(math.ceil(WORLD_Z[1])) + 2 - GZ0   # covers the whole island
TERR = [[0] * GM for _ in range(GN)]                      # 0 = lawn, 1 = sidewalk / footpath, 2 = carriageway, 3 = zebra
ZEBRAS = []                                               # the zebra crossings (x0, z0, x1, z1), as traffic.SIGNALS has them
for _n, (_nx, _nz) in NODES.items():
    for _arm, (_dx, _dz) in (("N", (0, -1)), ("S", (0, 1)), ("W", (-1, 0)), ("E", (1, 0))):
        if _arm in ARMS[_n]:
            _cx, _cz = _nx + _dx * PC, _nz + _dz * PC
            _hx, _hz = (CW / 2 + 0.3, 1.2) if _arm in ("N", "S") else (1.2, CW / 2 + 0.3)
            ZEBRAS.append((_cx - _hx, _cz - _hz, _cx + _hx, _cz + _hz))
for _rects, _val in ((SIDE, 1), (FOOT, 1), (LK.PAVED, 1), (CARR, 2), (ZEBRAS, 3)):     # (LK: the lake's island, bridge)
    for _x0, _z0, _x1, _z1 in _rects:
        for _i in range(max(0, int(math.floor(_x0 - GX0))), min(GN, int(math.floor(_x1 - GX0)) + 1)):
            for _j in range(max(0, int(math.floor(_z0 - GZ0))), min(GM, int(math.floor(_z1 - GZ0)) + 1)):
                if _x0 <= GX0 + _i + 0.5 <= _x1 and _z0 <= GZ0 + _j + 0.5 <= _z1:
                    TERR[_i][_j] = _val


ROAD_TERR = (2, 3)                                        # the kinds of ground that are carriageway (zebras too)
PAVED_LAKE = 0.35                                         # how far from the water a route keeps on paved ground


def terr_at(x, z):
    i, j = int(math.floor(x - GX0)), int(math.floor(z - GZ0))
    return TERR[i][j] if 0 <= i < GN and 0 <= j < GM else 0


# (the lakes: on the lawn one keeps world.LAKE_PATH_MARGIN from the water; a footpath leads where it leads - Gen IV's,
# between Cheng Kung Lake and the edge of the campus)
GRID = [[blocked_pt(GX0 + i + 0.5, GZ0 + j + 0.5, 0.9, PAVED_LAKE if TERR[i][j] else LAKE_PATH_MARGIN) for j in range(GM)]
        for i in range(GN)]
COSTS = {"walk": (1.6, 1.0, 40.0, 1.0), "bike": (2.6, 1.2, 0.8, 0.8)}     # per cell of lawn, sidewalk, road, zebra
CURB_WALK, PULL = 2.5, 40                                 # metres a route on foot may go along the edge of a carriageway at a
#                                                           time; how many cells ahead a straight stretch may reach
WALK_M = 0.8                                              # a route keeps this far from things (the body's 0.75 m, controls.py)
EXTRA_PAD = 0.35                                          # and its straight stretches this much further from the things of
#   add_blocker than the student must: one who follows the way cuts its corners (~0.3 m) - at the crossings by the Main
#   Gate and by Feng Yun the way ran 0.1 m beside the guard of a traffic-light pole, and cutting the corner before it you
#   walked head-on into the guard and stuck there
_PATHS = {}
_EXTRA = []                                               # more things in the way (add_blocker)


def add_blocker(blocked):
    """Things the student cannot walk through that blocked_pt does not know: the 3D app's camera guard (low tree
    crowns, sign posts, traffic-light poles ...).  Routes keep out of them too from now on.  blocked(x, z, pad=0.0):
    pad = how much further from them to keep."""
    if blocked in _EXTRA:
        return
    _EXTRA.append(blocked)
    for i in range(GN):                                   # (cell centres only: a 2 m sidewalk with a lamp or a tree on it
        for j in range(GM):                               #  must stay passable, or routes would go round it on the road)
            if not GRID[i][j] and blocked(GX0 + i + 0.5, GZ0 + j + 0.5):
                GRID[i][j] = True
    _PATHS.clear()


def _solid(x, z, m):
    return blocked_pt(x, z, m, PAVED_LAKE if terr_at(x, z) else LAKE_PATH_MARGIN) or any(b(x, z, EXTRA_PAD) for b in _EXTRA)


def clear_line(a, b, m=0.5, typed=False, foot=False):
    """Can one walk straight from a to b?  typed: only over the kinds of ground of its two ends; foot: and over a
    carriageway only for a few steps along its edge, when both ends are on it (stepping off the curb must not become a
    short cut across the road)."""
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(ln / 0.25))                            # (a pole is thin: look every 25 cm)
    dx, dz = (b[0] - a[0]) / n, (b[1] - a[1]) / n
    if typed:                                             # (the ground first: it is quickly looked up)
        ta, tb = terr_at(*a), terr_at(*b)
        ok = {ta, tb}
        if foot and not (ta == tb == 2 and ln <= CURB_WALK):
            ok.discard(2)
        for i in range(1, n):
            if terr_at(a[0] + dx * i, a[1] + dz * i) not in ok:
                return False
    for i in _spread(n):                                  # (far apart first: what is in the way is found sooner)
        if _solid(a[0] + dx * i, a[1] + dz * i, m):
            return False
    return True


def _out_line(a, c):
    """Can one walk straight from a to c with a little room (0.5 m), keeping only as far from the lakes as you may
    stand (PAVED_LAKE)?  (Out of a spot where the routes' grid is shut to the free cells round it.)"""
    n = max(1, int(math.hypot(c[0] - a[0], c[1] - a[1]) / 0.25))
    return not any(blocked_pt(a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n, 0.5, PAVED_LAKE)
                   or any(b(a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n) for b in _EXTRA)
                   for i in range(1, n + 1))


BODY_M = 0.75                                             # where the student may stand: this far from things (app.free_at)
CRAWL_STEP, CRAWL_R, CRAWL_CELLS = 0.15, 6.0, 4           # the fine search out of a narrow corner: its spacing, how far,
#                                                           how many free cells it finds


def _body_ok(x, z):
    return not (blocked_pt(x, z, BODY_M, PAVED_LAKE) or any(b(x, z) for b in _EXTRA))


def _crawl(a, skip=()):
    """Out of a narrow corner where no straight line leads to a free cell of the grid (on the lawn between EECS, a
    bench and Kun Ming Lake the way out is ~20 cm wider than the body): over a fine lattice of spots where the body
    itself may stand, to the nearest free cells but those in skip -> {cell: the points on the way there}."""
    n, found, prev = int(CRAWL_R / CRAWL_STEP), {}, {(0, 0): None}
    todo = deque([(0, 0)])
    while todo and len(found) < CRAWL_CELLS:
        k = todo.popleft()
        x, z = a[0] + k[0] * CRAWL_STEP, a[1] + k[1] * CRAWL_STEP
        c = (int(math.floor(x - GX0)), int(math.floor(z - GZ0)))
        if (k != (0, 0) and 0 <= c[0] < GN and 0 <= c[1] < GM and not GRID[c[0]][c[1]] and c not in found
                and c not in skip and _out_line((x, z), (GX0 + c[0] + 0.5, GZ0 + c[1] + 0.5))):
            pts, q = [], k
            while q is not None:
                pts.append((a[0] + q[0] * CRAWL_STEP, a[1] + q[1] * CRAWL_STEP))
                q = prev[q]
            pts.reverse()
            way, i = [], 0                                # (only the corners: from each point as far as the body goes
            while i < len(pts) - 1:                       #  straight on)
                j = len(pts) - 1
                while j > i + 1 and not _body_line(pts[i], pts[j]):
                    j -= 1
                way.append(pts[j])
                i = j
            found[c] = way
            continue
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (k[0] + d[0], k[1] + d[1])
            if q not in prev and abs(q[0]) <= n and abs(q[1]) <= n and \
                    _body_ok(a[0] + q[0] * CRAWL_STEP, a[1] + q[1] * CRAWL_STEP):
                prev[q] = k
                todo.append(q)
    return found


def _body_line(a, c):
    n = max(1, int(math.hypot(c[0] - a[0], c[1] - a[1]) / 0.05))
    return all(_body_ok(a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n) for i in range(1, n))


@lru_cache(maxsize=None)
def _spread(n):
    """1 ... n - 1, in an order that looks all along the line first, then in between."""
    out, step = [], 1
    while step < n:
        step *= 2
    seen = set()
    while step >= 1:
        for i in range(step, n, step):
            if i not in seen:
                seen.add(i)
                out.append(i)
        step //= 2
    return tuple(out)


def off_road(p):
    """A corner of a route on foot that lies on the carriageway beside a zebra crossing - the cells are a metre wide, and
    something on the sidewalk was in the way: moved back over the curb, if there is room to walk there."""
    def on_carr(x, z):
        return (any(r[0] - 0.05 < x < r[2] + 0.05 and r[1] - 0.05 < z < r[3] + 0.05 for r in CARR)
                and not any(r[0] - 0.3 <= x <= r[2] + 0.3 and r[1] <= z <= r[3] or r[0] <= x <= r[2] and r[1] - 0.3 <= z <= r[3] + 0.3
                            for r in ZEBRAS))
    if not on_carr(*p):
        return p
    for k in range(1, 12):
        for i in range(16):
            a = i * math.pi / 8
            q = (p[0] + math.cos(a) * 0.1 * k, p[1] + math.sin(a) * 0.1 * k)
            if not on_carr(*q) and not _solid(q[0], q[1], 0.76):
                return q
    return p


_STEPS = [(dx, dz, 1.4142 if dx and dz else 1.0) for dx in (-1, 0, 1) for dz in (-1, 0, 1) if dx or dz]


def find_path(a, b, kind="walk"):
    """Walkable polyline from point a to point b (world x, z).  kind: 'walk' or 'bike'."""
    key = (kind, round(a[0] * 2), round(a[1] * 2), round(b[0] * 2), round(b[1] * 2))
    if key in _PATHS:
        return _PATHS[key]
    import heapq
    a, b = (float(a[0]), float(a[1])), (float(b[0]), float(b[1]))
    cost = COSTS[kind]

    def cell(p):
        return (min(GN - 1, max(0, int(math.floor(p[0] - GX0)))), min(GM - 1, max(0, int(math.floor(p[1] - GZ0)))))
    s_, g_ = cell(a), cell(b)
    openh, best, prev, crawl = [(0.0, 0.0, s_)], {s_: 0.0}, {}, {}
    hmin = min(cost)
    push, pop, gx, gz = heapq.heappush, heapq.heappop, g_[0], g_[1]
    if GRID[s_[0]][s_[1]]:                                # you stand where the centre of your cell is too near something
        for r in (2, 4):                                  # (against a wall, by a lamp, on the lawn by a lake): its
            for di in range(-r, r + 1):                   # neighbours may all be shut too - no way was found, the way
                for dj in range(-r, r + 1):               # drawn ran straight through the building or the water.  Set
                    nx, nz = s_[0] + di, s_[1] + dj       # out to the free cells you can walk to as well (by a lake they
                    if ((di or dj) and 0 <= nx < GN and 0 <= nz < GM and not GRID[nx][nz]   # lie further: routes keep
                            and (nx, nz) not in best):    # LAKE_PATH_MARGIN from the water, you only PAVED_LAKE)
                        c = (GX0 + nx + 0.5, GZ0 + nz + 0.5)
                        if _out_line(a, c):
                            nc = math.hypot(c[0] - a[0], c[1] - a[1]) * cost[TERR[nx][nz]]
                            best[(nx, nz)], prev[(nx, nz)] = nc, s_
                            push(openh, (nc + math.hypot(gx - nx, gz - nz) * hmin, nc, (nx, nz)))
            if len(openh) > 1:
                break

    def crawl_out(skip):                                  # (no straight line out: crawl)
        crawl.update(_crawl(a, skip))
        for (nx, nz), way in crawl.items():
            if (nx, nz) not in skip:
                nc = path_len([a] + way) * cost[TERR[nx][nz]]
                best[(nx, nz)], prev[(nx, nz)] = nc, s_
                push(openh, (nc + math.hypot(gx - nx, gz - nz) * hmin, nc, (nx, nz)))

    def search():
        while openh:
            _, c, cur = pop(openh)
            if cur == g_:
                return True
            if c > best[cur] or (cur == s_ and shut):         # (out of a shut start cell only the ways set out above:
                continue                                      #  its neighbours may lie behind a post, round a corner)
            cx, cz = cur
            for dx, dz, ln in _STEPS:
                nx, nz = cx + dx, cz + dz
                if not (0 <= nx < GN and 0 <= nz < GM) or (GRID[nx][nz] and (nx != gx or nz != gz)):
                    continue
                if dx and dz and (GRID[nx][cz] or GRID[cx][nz]):
                    continue
                nc, at = c + ln * cost[TERR[nx][nz]], (nx, nz)
                if nc < best.get(at, 1e9):
                    best[at] = nc
                    prev[at] = cur
                    push(openh, (nc + math.hypot(gx - nx, gz - nz) * hmin, nc, at))
        return False

    crawled = False
    if GRID[s_[0]][s_[1]] and len(openh) == 1:
        crawl_out(set())
        crawled = True
    shut = GRID[s_[0]][s_[1]] and len(openh) > 1
    found = search()
    if not found and not crawled:                         # a dead end: the cells you got to are shut all round (one free
        crawl_out(set(best))                              # cell between the library's glass hall, its round building and
        found = search()                                  # a lamp) - crawl out of it to free cells beyond
    if not found:
        res = [a, b]
    else:
        cells = [g_]
        while cells[-1] != s_:
            cells.append(prev[cells[-1]])
        cells.reverse()
        pts = [a] + (crawl.get(cells[1], []) if len(cells) > 1 else []) + [(GX0 + i + 0.5, GZ0 + j + 0.5) for i, j in cells[1:-1]] + [b]
        res, i = [pts[0]], 0                              # string pulling: keep only the corners that are needed
        while i < len(pts) - 1:
            j = min(len(pts) - 1, i + PULL)
            while j > i + 1 and not clear_line(pts[i], pts[j], WALK_M, typed=True, foot=kind == "walk"):
                j -= 1
            res.append(pts[j])
            i = j
        if kind == "walk":
            res = [res[0]] + [off_road(p) for p in res[1:-1]] + [res[-1]]
    _PATHS[key] = res
    return res


def path_len(pts):
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def path_at(pts, s):
    """Point and heading at distance s along a polyline."""
    for i in range(len(pts) - 1):
        l = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        if s <= l or i == len(pts) - 2:
            u = 0.0 if l < 1e-9 else min(1.0, s / l)
            return ((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u),
                    math.atan2(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
        s -= l
    return pts[-1], 0.0


# ---------- traffic: buses and Ubike riders drive on the right-hand lane ----------
def lane_path(pts, off=LANE, closed=False):
    """Offset an axis-aligned polyline to the right-hand lane (x east, z south: right of (dx,dz) is (-dz,dx))."""
    n = len(pts)
    segs = n if closed else n - 1
    dirs = []
    for i in range(segs):
        p, q = pts[i], pts[(i + 1) % n]
        l = math.hypot(q[0] - p[0], q[1] - p[1])
        dirs.append(((q[0] - p[0]) / l, (q[1] - p[1]) / l))
    out = []
    for i, p in enumerate(pts):
        if closed:
            d1, d2 = dirs[i - 1], dirs[i]
        else:
            d1, d2 = dirs[max(0, i - 1)], dirs[min(segs - 1, i)]
        n1, n2 = (-d1[1], d1[0]), (-d2[1], d2[0])
        if abs(n1[0] - n2[0]) + abs(n1[1] - n2[1]) < 1e-6:
            out.append((p[0] + n1[0] * off, p[1] + n1[1] * off))
        else:
            out.append((p[0] + (n1[0] + n2[0]) * off, p[1] + (n1[1] + n2[1]) * off))
    return out

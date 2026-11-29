"""Walking / Ubike / bus route planning between the named places."""

import math

from .world import PLACE_ZONE, POS, ZONE_STOP


def dist(a, b):
    """Walking distance estimate between two places, in metres (a bit more than the straight line: streets bend)."""
    (x1, z1), (x2, z2) = POS[a], POS[b]
    return 1.25 * math.hypot(x1 - x2, z1 - z2)


def route_segments(a, b, mode="walk"):
    """Split a trip into segments (from, to, kind), kind = 'walk' | 'ubike' | 'bus'.
    The map has three areas (world.zone_of): GF (GuangFu campus), OUT (outside the campus, with the Outside School
    stop) and ND (Nanda).  Nobody walks from one area to another: such a trip is a walk to the bus stop of your area,
    the bus (GuangFu Campus -> Outside School -> Nanda Campus and back) and a walk from the stop of the other area."""
    segs = []

    def leg(p, q, kind="walk"):
        if p != q:
            segs.append((p, q, kind))

    za, zb = PLACE_ZONE[a], PLACE_ZONE[b]
    if za != zb:
        sa, sb = ZONE_STOP[za], ZONE_STOP[zb]
        leg(a, sa); leg(sa, sb, "bus"); leg(sb, b)
    else:
        leg(a, b, "ubike" if mode == "ubike" else "walk")
    return segs


def route(a, b, mode="walk"):
    out = []
    for p, q, k in route_segments(a, b, mode):
        out.append((k, 0 if k == "bus" else dist(p, q), p, q))
    return out

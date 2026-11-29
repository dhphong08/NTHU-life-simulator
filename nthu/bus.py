"""The bus line (GuangFu Campus - Outside School - Nanda Campus): route, timetable and positions."""

import math

from .config import BUS_MPS, CLOCK_RATE
from .paths import lane_path
from .world import NODES, SHELTER


CAB_DZ = 1.6                                   # the cabin you ride in (nthu/ride.py) is the front of the 10.4 m bus's lower
BUS_DOOR_Z = 2.1 + CAB_DZ                      # deck; its front door (right-hand side) is this far ahead of the bus's middle

BUS_ORDER = ["busstop", "gate", "nanda"]
UTURN_X = NODES["N0"][0] - 1.5                 # the bus turns round at the end of the Nanda road (it ends at N0)
BUS_PTS = [(SHELTER["busstop"][0], NODES["B"][1]), NODES["C"], NODES["F"], (SHELTER["gate"][0], NODES["F"][1]),
           NODES["G"], NODES["N1"], (SHELTER["nanda"][0], NODES["N1"][1]), (UTURN_X, NODES["N1"][1])]
BUS_IDX = {"busstop": 0, "gate": 3, "nanda": 6}
BUS_OUT = lane_path(BUS_PTS)                                   # busstop -> gate -> past Nanda to the end of its road
BUS_IN = lane_path(BUS_PTS[::-1])                              # back: Nanda (its shelter is on this side) -> gate -> busstop
BUS_FULL = BUS_OUT + BUS_IN                                    # the join is the U-turn at the end of the Nanda road
BUS_UPH = BUS_MPS * 60.0 / (CLOCK_RATE or 1.0)                 # bus speed in world units per game hour (= BUS_MPS per real second)
BUS_V = BUS_UPH / 60.0                                         # ... per game minute


def cum_len(pts):
    c = [0.0]
    for i in range(len(pts) - 1):
        c.append(c[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    return c


_cum_out, _cum_in, BUS_CUM = cum_len(BUS_OUT), cum_len(BUS_IN), cum_len(BUS_FULL)
BUS_LEN = BUS_CUM[-1]


def _s_back(k):
    """Arc position on BUS_FULL of the point of stop k on the way back."""
    return (_cum_out[-1] + math.hypot(BUS_IN[0][0] - BUS_OUT[-1][0], BUS_IN[0][1] - BUS_OUT[-1][1])
            + _cum_in[len(BUS_PTS) - 1 - BUS_IDX[k]])


# stops along the whole trip: (arc position of the bus's middle, dwell in minutes).  At Nanda the bus stops after its
# U-turn with its door by the shelter (its tail then is just out of the end of the road, its front before the junction).
_S_GATE_OUT, _S_NANDA, _S_GATE_IN = _cum_out[BUS_IDX["gate"]], _s_back("nanda") - BUS_DOOR_Z, _s_back("gate")
BUS_STOPS_S = [(_S_GATE_OUT, 1.0), (_S_NANDA, 3.0), (_S_GATE_IN, 1.0), (BUS_LEN, 2.0)]


def _bus_times():
    t, s_prev, res = 0.0, 0.0, []
    for s_stop, dwell in BUS_STOPS_S:
        t += (s_stop - s_prev) / BUS_V
        res.append(t)                                     # arrival time at this stop
        t += dwell
        s_prev = s_stop
    return res


_t_gate_out, _t_nanda, _t_gate_in, _t_end = _bus_times()
# minutes after a departure from the General stop at which the bus calls at each stop (out = towards Nanda)
BUS_CALL = {"out": {"busstop": 0.0, "gate": _t_gate_out, "nanda": _t_nanda},
            "in": {"nanda": _t_nanda, "gate": _t_gate_in, "busstop": _t_end}}
BUS_TRIP_END = _t_end + BUS_STOPS_S[-1][1]


def path_at_cum(pts, cum, s):
    lo, hi = 0, len(cum) - 1
    while lo < hi - 1:
        mid = (lo + hi) // 2
        if cum[mid] <= s:
            lo = mid
        else:
            hi = mid
    l = cum[lo + 1] - cum[lo]
    u = 0.0 if l < 1e-9 else min(1.0, max(0.0, (s - cum[lo]) / l))
    p, q = pts[lo], pts[lo + 1]
    return (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u), math.atan2(q[0] - p[0], q[1] - p[1])


def bus_path(p, q):
    """Polyline a passenger rides between two stops of the line busstop - gate - nanda."""
    i, j = BUS_ORDER.index(p), BUS_ORDER.index(q)
    n = len(BUS_PTS) - 1
    if i < j:
        if q == "nanda":                                    # (past the Nanda stop, round, and back to it)
            return BUS_OUT[BUS_IDX[p]:] + BUS_IN[:n - BUS_IDX[q] + 1]
        return BUS_OUT[BUS_IDX[p]:BUS_IDX[q] + 1]
    return BUS_IN[n - BUS_IDX[p]:n - BUS_IDX[q] + 1]

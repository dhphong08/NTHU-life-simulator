"""Posed people: vectors, two-bone limbs and the person rig (drawn by nthu3d/people.py and humans.py)."""

import math


# ====================== POSED PEOPLE (rig used by the activity scenes, the bikes and the bus) ======================
def v_add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_len(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def v_unit(a):
    n = v_len(a)
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-9 else (0.0, 1.0, 0.0)


def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def limb_fk(root, l1, l2, pitch, roll, flex, side=1.0):
    """(root, middle joint, end) of a two-bone limb: pitch 0 = hanging down, pi/2 = pointing forward, pi = up;
    roll swings it sideways; flex bends the second bone forward."""
    d1 = (side * math.sin(roll), -math.cos(pitch) * math.cos(roll), math.sin(pitch) * math.cos(roll))
    mid = v_add(root, d1, l1)
    p2 = pitch + flex
    d2 = (side * math.sin(roll), -math.cos(p2) * math.cos(roll), math.sin(p2) * math.cos(roll))
    return (root, mid, v_add(mid, d2, l2))


def limb_ik(root, target, l1, l2, bend):
    """Two-bone limb that reaches for `target` (as far as it can); the joint bends towards `bend`."""
    d = v_sub(target, root)
    dist = v_len(d)
    dn = v_unit(d) if dist > 1e-6 else (0.0, -1.0, 0.0)
    dc = min(max(dist, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    a = (l1 * l1 - l2 * l2 + dc * dc) / (2.0 * dc)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    b = v_add(bend, dn, -v_dot(bend, dn))
    b = v_unit(b) if v_len(b) > 1e-6 else (0.0, 0.0, 1.0)
    mid = v_add(v_add(root, dn, a), b, h)
    return (root, mid, v_add(root, dn, dc))


# Everybody's size (the player too): HEIGHT tall, the eyes at EYE (the first-person camera: camera.EYE_H).  BODY = the
# lengths of the bones at size 1, people are PEOPLE_K big: the proportions of the body models (nthu3d/humans.py - a real
# body: the hip joints at 0.945 m, the shoulders at 1.44 m, 39 cm apart, one person well within one bus seat).  The head
# is HEAD_S big (its eyes 0.03 x HEAD_S above its middle) on a neck NECK long.  The world (seats, desks, bikes) keeps its
# size, so a pose's hip and its ("ik", target) points stay where they are given.
BODY = dict(torso=0.6215, uarm=0.292, farm=0.389, thigh=0.4868, shin=0.5001)      # (farm: from the elbow to the palm)
HEIGHT, EYE = 1.83, 1.70
PEOPLE_K = 0.893                               # lengths: the top of the torso at 1.50 m
WIDTH_K = 0.55                                 # widths
SHOULDER_W, SHOULDER_D = 0.353, 0.063          # the shoulder joints: sideways (x WIDTH_K) / below the top of the torso (x PEOPLE_K)
ANKLE = 0.0863                                 # the ankle joint of a foot (in its shoe) on the ground; a pose's foot ("ik", target)
#                                                is FOOT_Y x PEOPLE_K above the ground when the foot stands on it
FOOT_Y = 0.04
HEAD_S = (HEIGHT - EYE) / (0.365 - 0.03)       # 0.388
STAND_HIP = 1.0583 * PEOPLE_K                  # the hip of somebody standing on the ground (y = 0)
NECK = EYE - 0.03 * HEAD_S - STAND_HIP - BODY["torso"] * PEOPLE_K     # from the shoulders to the middle of the head
SIT_HIP = 0.11                                 # the hip of somebody sitting: this far above the seat (half a thigh)
SEATED_EYE = SIT_HIP + BODY["torso"] * PEOPLE_K + NECK + 0.03 * HEAD_S    # the eyes of somebody sitting, above the seat

def make_pose(hip=None, lean=0.0, nod=0.0, turn=0.0, arms=None, legs=None, eyes=1.0, mouth=0.0, size=PEOPLE_K, feet=(0.0, 0.0),
              twist=0.0, palm=(None, None)):
    """Joints of a person in local space (x sideways, y up, z forward).  arms / legs: (left, right) where each side is
    ("fk", pitch, roll, flex) or ("ik", target, bend).  size: how big the body is (its limbs, torso, shoulders, head;
    the joints are where they are - hip None = standing on the ground).  feet: how much the (left, right) foot points
    down; twist: the hips turn this way, the shoulders the other; palm: how far a hand turns its palm down (None: as it
    comes).  nthu3d/humans.py bends the body model into it."""
    k = size
    kw, kn = WIDTH_K * k / PEOPLE_K, k / PEOPLE_K
    hip = hip if hip is not None else (0.0, STAND_HIP * kn, 0.0)
    ax = (0.0, math.cos(lean), math.sin(lean))
    sh = v_add(hip, ax, BODY["torso"] * k)
    p = lean * 0.45 + nod
    f0 = (math.sin(turn), 0.0, math.cos(turn))
    hf = v_add((f0[0] * math.cos(p), 0.0, f0[2] * math.cos(p)), (0.0, -1.0, 0.0), math.sin(p))
    hu = v_add((0.0, math.cos(p), 0.0), f0, math.sin(p))
    J = dict(hip=hip, sh=sh, ax=ax, hf=hf, hu=hu, head=v_add(sh, hu, NECK * kn), eyes=eyes, mouth=mouth,
             feet=feet, twist=twist, palm=palm)
    up = (ANKLE - FOOT_Y * PEOPLE_K) * kn                           # (from a foot's target to its ankle)

    def limb(spec, root, l1, l2, side, dy=0.0):
        if spec[0] == "fk":
            return limb_fk(root, l1, l2, spec[1], spec[2], spec[3], side)
        return limb_ik(root, (spec[1][0], spec[1][1] + dy, spec[1][2]), l1, l2, spec[2])
    arms = arms or (("fk", 0.08, 0.10, 0.12), ("fk", 0.08, 0.10, 0.12))
    legs = legs or ((("ik", (0.2 * kw, FOOT_Y * k, 0.0), (0.0, 0.3, 1.0))), (("ik", (-0.2 * kw, FOOT_Y * k, 0.0), (0.0, 0.3, 1.0))))
    J["fk"] = (arms[0][0] == "fk", arms[1][0] == "fk")
    for name, side, spec in (("armL", 1.0, arms[0]), ("armR", -1.0, arms[1])):
        J[name] = limb(spec, v_add(sh, (side * SHOULDER_W * kw, -SHOULDER_D * k, 0.0)), BODY["uarm"] * k, BODY["farm"] * k, side)
    for name, side, spec in (("legL", 1.0, legs[0]), ("legR", -1.0, legs[1])):
        J[name] = limb(spec, (hip[0] + side * 0.2 * kw, hip[1], hip[2]), BODY["thigh"] * k, BODY["shin"] * k, side, up)
    return J

def pose_xform(J, a, off):
    """Turn a pose about the sideways axis by angle a (-pi/2 = lying on the back) and move it by off."""
    ca, sa = math.cos(a), math.sin(a)

    def P(p):
        return (p[0] + off[0], p[1] * ca - p[2] * sa + off[1], p[1] * sa + p[2] * ca + off[2])

    def V(v):
        return (v[0], v[1] * ca - v[2] * sa, v[1] * sa + v[2] * ca)
    out = dict(J, tilt=J.get("tilt", 0.0) + a)
    for k in ("hip", "sh", "head"):
        out[k] = P(J[k])
    for k in ("hf", "hu", "ax"):
        out[k] = V(J[k])
    for k in ("armL", "armR", "legL", "legR"):
        out[k] = tuple(P(p) for p in J[k])
    return out

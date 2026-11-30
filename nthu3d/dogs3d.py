"""The stray dogs' bodies: the dog model of humans.py in its coats, and its poses (what a dog does: nthu/dogs.py)."""

import math

from .humans import Look

TAU = 6.2831853
FRAMES = 32
_LOOKS = {}


def dog_look(coat):
    """The Look of a coat: body, belly, ears, socks and tail tip."""
    key = coat["body"] + coat["belly"]
    lk = _LOOKS.get(key)
    if lk is None:
        leg = coat.get("leg") or tuple(int(v * 0.88) for v in coat["body"])
        lk = _LOOKS[key] = Look("dog", 0, coat["body"], coat["belly"], leg, None, 3)
        lk.sex, lk.accent = "d", coat["ear"]
    return lk


def _tail(u, up, k):
    w = math.sin(TAU * u) * k
    return {"clavL": (up, w * 0.6), "clavR": (up * 0.4, w)}


def stand(u):
    b = math.sin(TAU * u)
    return dict(root=(0.0, 0.50 + 0.003 * b, -0.24), neck=(0.02 * b, 0.0), **_tail(u * 2.0, 0.0, 0.5))


def walk(u):
    """Trotting: the diagonal legs go together."""
    P = dict(root=(0.0, 0.495 + 0.012 * math.cos(2 * TAU * u), -0.24), neck=(0.04 * math.sin(2 * TAU * u), 0.0), **_tail(u * 2.0, -0.1, 0.35))
    for s, k in (("L", 0.0), ("R", 0.5)):
        a = TAU * (u + k)
        P["uarm" + s] = (0.42 * math.sin(a), 0.0)
        P["farm" + s] = (0.55 * max(0.0, math.cos(a)), 0.0)
        P["hand" + s] = (-0.3 * max(0.0, math.cos(a)), 0.0)
        b = TAU * (u + k + 0.5)
        P["thigh" + s] = (0.40 * math.sin(b), 0.0)
        P["shin" + s] = (0.45 * max(0.0, math.cos(b)), 0.0)
        P["foot" + s] = (-0.45 * max(0.0, math.cos(b)), 0.0)
    return P


def sit(u):
    b = math.sin(TAU * u)
    P = dict(root=(0.0, 0.205, -0.20), pelvis=(-0.92, 0.0), spine=(0.06, 0.0), chest=(0.10, 0.0), neck=(0.34 + 0.015 * b, 0.0), head=(0.36, 0.0))
    P.update({"clavL": (-0.15, math.sin(TAU * u * 2.0) * 0.45), "clavR": (-0.45, math.sin(TAU * u * 2.0) * 0.4)})
    for s in "LR":
        P["uarm" + s] = (0.80, 0.0)
        P["farm" + s] = (-0.02, 0.0)
        P["hand" + s] = (-0.02, 0.0)
        P["thigh" + s] = (-0.22, 0.0)
        P["shin" + s] = (0.95, 0.0)
        P["foot" + s] = (-1.25, 0.0)
    return P


def lie(u):
    b = math.sin(TAU * u)
    P = dict(root=(0.0, 0.150, -0.24), pelvis=(0.0, 0.0), spine=(0.03 * b, 0.0), neck=(0.10 + 0.02 * b, 0.0), head=(0.12, 0.0))
    P.update({"clavL": (-0.95, math.sin(TAU * u) * 0.12 + 0.3), "clavR": (-0.55, 0.3)})
    for s in "LR":
        P["uarm" + s] = (0.55, 0.0)
        P["farm" + s] = (-1.95, 0.0)
        P["hand" + s] = (-0.12, 0.0)
        P["thigh" + s] = (-1.05, 0.0)
        P["shin" + s] = (2.10, 0.0)
        P["foot" + s] = (-1.95, 0.0)
    return P


def dog_row(H, d, t):
    """The row of humans.py's poses a dog is in now."""
    st = d["st"]
    if st in ("walk", "come"):
        return H.loop("dog_walk", "d", FRAMES, walk) + int(d["ph"] / TAU % 1.0 * FRAMES) % FRAMES
    name, fn, per = {"sit": ("dog_sit", sit, 1.6), "lie": ("dog_lie", lie, 4.0)}.get(st, ("dog_stand", stand, 1.4))
    return H.loop(name, "d", FRAMES, fn) + int((t / per + d["hx"] * 0.37) % 1.0 * FRAMES) % FRAMES

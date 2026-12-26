"""The people's bodies: realistic, skinned models drawn by the graphics card (who stands where, in which pose: people.py).

assets/people.bin holds a few dressed bodies without heads (VARIANTS: a man in a T-shirt, a woman in a skirt ...), the faces
and the hairstyles - meshes in up to 4 levels of detail with 19 bones; assets/*.jpg are the pictures on them (skins,
clothes, hair ...).  They are made from MakeHuman's CC0 (public domain) data: assets/CREDITS.txt.  Which body, face and
hair somebody has, the skin and the colours of the shirt, the trousers, the hair and the bag are chosen for each person
(Look), so the few models make a varied crowd.

Like the boxes of batch.py, nothing is built in Python while you play:
    * every pose is a row of a float texture: 2 texels per bone (its turn as a quaternion, where its joint is),
    * every person is a row of another one: where, which pose, which colours,
    * people of the same model and level of detail are drawn in one call (instancing), the vertex shader bends them.
Poses that come round again and again (walking, standing, sitting) are worked out once (loop()); the others - riding a
bike, the scenes - each frame from the joints of nthu/rig.py (solve()).

assets/fist.bin closes the player's hands: how far each point of the open hands above moves when they hold a bar (add's
grip: 1 = closed), and where in the hand that bar is (hands()) - so a dumbbell really is in the hand, whatever the arm does.

Everything here is in GAME coordinates; the z mirror into Ursina's is in the vertex shader (see coords.py).
"""

import json
import math
import os
import struct
import zlib
from array import array

from panda3d.core import (Filename, Geom, GeomEnums, GeomNode, GeomTriangles, GeomVertexArrayFormat, GeomVertexData,
                          GeomVertexFormat, InternalName, LVecBase4f, OmniBoundingVolume, PNMImage, PTA_LVecBase4f,
                          SamplerState, Texture, TransparencyAttrib)
from ursina import Entity

from nthu.rig import SIZE, limb_ik, resize

from .meshes import MAIN_MASK, SHADOW_MASK
from .shaders import blob_shader, people_shader, people_hair_shader

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
LOD_DIST = (4.5, 8.0, 18.0)                    # metres: how far each level of detail is used (the last one beyond; the
                                               #  middle and far ones nearer than before: a crowd draws a fifth faster)
HAIR_DIST = (2.2, 4.8)                         # ... of somebody's face (the first) and hair (beyond LOD_DIST[1] face and
                                               #  hair are one simple piece)
MAX_PEOPLE, MAX_DYN = 256, 96                  # people drawn / poses worked out in one frame
MAX_ROWS = 3072                                # rows of all the loops together
FLOATS = 27                                    # of a vertex (see _format)
CLOSE = 18                                     # the first of the six floats that close a hand (the blink, mouth of a face)
TEXELS = 8                                     # of a person's row
_K = 1.0 / 255.0


# ---------- quaternions (x, y, z, w) ----------
def q_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def q_rot(q, v):
    x, y, z, w = q
    a, b, c = v
    tx, ty, tz = 2.0 * (y * c - z * b), 2.0 * (z * a - x * c), 2.0 * (x * b - y * a)
    return (a + w * tx + y * tz - z * ty, b + w * ty + z * tx - x * tz, c + w * tz + x * ty - y * tx)


def q_axis(x, y, z, ang):
    s = math.sin(ang * 0.5)
    return (x * s, y * s, z * s, math.cos(ang * 0.5))


def q_swing(a, b):
    """The shortest turn from unit vector a to unit vector b."""
    w = 1.0 + a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
    if w < 1e-4:
        return (1.0, 0.0, 0.0, 0.0)
    x, y, z = a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]
    n = 1.0 / math.sqrt(x * x + y * y + z * z + w * w)
    return (x * n, y * n, z * n, w * n)


def q_mix(a, b, k):
    if a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3] < 0.0:
        b = (-b[0], -b[1], -b[2], -b[3])
    q = tuple(p + (r - p) * k for p, r in zip(a, b))
    n = 1.0 / math.sqrt(sum(c * c for c in q))
    return (q[0] * n, q[1] * n, q[2] * n, q[3] * n)


def q_basis(r, u, f):
    """The turn that takes the x, y and z axes to r, u, f."""
    t = r[0] + u[1] + f[2]
    if t > 0.0:
        s = math.sqrt(t + 1.0) * 2.0
        return ((u[2] - f[1]) / s, (f[0] - r[2]) / s, (r[1] - u[0]) / s, 0.25 * s)
    if r[0] > u[1] and r[0] > f[2]:
        s = math.sqrt(1.0 + r[0] - u[1] - f[2]) * 2.0
        return (0.25 * s, (r[1] + u[0]) / s, (f[0] + r[2]) / s, (u[2] - f[1]) / s)
    if u[1] > f[2]:
        s = math.sqrt(1.0 + u[1] - r[0] - f[2]) * 2.0
        return ((r[1] + u[0]) / s, 0.25 * s, (u[2] + f[1]) / s, (f[0] - r[2]) / s)
    s = math.sqrt(1.0 + f[2] - r[0] - u[1]) * 2.0
    return ((f[0] + r[2]) / s, (u[2] + f[1]) / s, 0.25 * s, (r[1] - u[0]) / s)


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _unit(a):
    n = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-9 else (0.0, 1.0, 0.0)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _read(name):
    """(header, data) of one of the binary files in assets: four letters, how long the two are, json, zlib."""
    with open(os.path.join(ASSETS, name), "rb") as fh:
        _magic, nh, _nb = struct.unpack("<4sII", fh.read(12))
        return json.loads(fh.read(nh)), memoryview(zlib.decompress(fh.read()))


def worn(name):
    """Is this model something somebody wears (a bag, a face, your shoes ...), not a body?"""
    return name.startswith(("bag_", "p_", "far_")) or (name.startswith("me_") and "_top_" not in name)


class Look:
    """What somebody looks like: which model, which skin, the colours of the clothes and the hair (0..255)."""
    __slots__ = ("who", "sex", "skin", "shirt", "pants", "hair", "bag", "seed", "extra", "accent", "hat", "far")

    def __init__(self, who, skin, shirt, pants, hair, bag=None, seed=0):
        self.who, self.sex, self.skin = who, (who[3] if who.startswith("me_") else who[0]), skin
        self.shirt, self.pants, self.hair, self.bag, self.seed = shirt, pants, hair, bag, seed
        self.hat = False
        self.extra, self.accent = (), None       # more models worn with it (you: head, trousers, shoes ...), a hat's colour
        self.far = None                          # the others (extra: face, hair, perhaps glasses): the head from far away


class DogSkeleton:
    """A dog's joints in the same 19 slots as a person's: pelvis, spine, chest, neck, head, the legs (uarm / farm / hand =
    a front leg, thigh / shin / foot = a hind leg) and, in the slots of the collar bones, the tail (its root, its tip)."""
    PARENT = dict(spine="pelvis", chest="spine", neck="chest", head="neck", clavL="pelvis", clavR="clavL", uarmL="chest", farmL="uarmL",
                  handL="farmL", uarmR="chest", farmR="uarmR", handR="farmR", thighL="pelvis", shinL="thighL", footL="shinL", thighR="pelvis",
                  shinR="thighR", footR="shinR")
    ORDER = ("pelvis", "spine", "chest", "neck", "head", "clavL", "clavR", "uarmL", "farmL", "handL", "uarmR", "farmR", "handR", "thighL",
             "shinL", "footL", "thighR", "shinR", "footR")

    def __init__(self, J):
        self.J = {k: tuple(v) for k, v in J.items()}

    def solve(self, P):
        """P: root = where the pelvis is; a bone's name -> (turn about x: > 0 = nose / paw down and back, about y)."""
        out, J = {}, self.J
        for b in self.ORDER:
            a = P.get(b, (0.0, 0.0))
            q = q_mul(q_axis(0.0, 1.0, 0.0, a[1]), q_axis(1.0, 0.0, 0.0, a[0])) if a[1] else q_axis(1.0, 0.0, 0.0, a[0])
            par = self.PARENT.get(b)
            if par is None:
                out[b] = (q, P["root"])
            else:
                pq, pp = out[par]
                out[b] = (q_mul(pq, q), _add(pp, q_rot(pq, _sub(J[b], J[par]))))
        return [out[b] for b in self.bones]


class Skeleton:
    """The joints of the men / the women standing at rest, and what solve() needs of them."""

    def __init__(self, J):
        self.J = {k: tuple(v) for k, v in J.items()}
        j = self.J
        self.off = {b: _sub(j[b], j[a]) for a, b in (("pelvis", "spine"), ("spine", "chest"), ("chest", "neck"), ("neck", "head"),
                                                     ("chest", "clavL"), ("chest", "clavR"), ("clavL", "uarmL"), ("clavR", "uarmR"),
                                                     ("pelvis", "thighL"), ("pelvis", "thighR"))}
        self.limb = {}
        for n, a, b, c in (("armL", "uarmL", "farmL", "gripL"), ("armR", "uarmR", "farmR", "gripR"),
                           ("legL", "thighL", "shinL", "footL"), ("legR", "thighR", "shinR", "footR")):
            u, v = _sub(j[b], j[a]), _sub(j[c], j[b])
            self.limb[n] = (math.sqrt(sum(k * k for k in u)), math.sqrt(sum(k * k for k in v)), _unit(u), _unit(v))
        self.hand = {s: _sub(j["hand" + s], j["farm" + s]) for s in "LR"}

    def solve(self, P):
        """The bones of a pose P (nthu.rig.make_pose's joints): [(quaternion, joint)] in the order of BONES."""
        off = self.off
        hip, ax, tilt = P["hip"], P["ax"], P.get("tilt", 0.0)
        lean = math.atan2(ax[2], ax[1]) - tilt
        lean = (lean + math.pi) % (2.0 * math.pi) - math.pi
        tw, ro = P.get("twist", 0.0), P.get("roll", 0.0)
        base = q_axis(1.0, 0.0, 0.0, tilt)
        q_pel = q_mul(base, q_axis(1.0, 0.0, 0.0, lean * P.get("pelvis", 0.6)))
        q_spi = q_mul(base, q_axis(1.0, 0.0, 0.0, lean))
        q_che = q_mul(base, q_axis(1.0, 0.0, 0.0, lean * 1.12))
        if tw:
            q_pel = q_mul(q_pel, q_axis(0.0, 1.0, 0.0, tw))
            q_che = q_mul(q_che, q_axis(0.0, 1.0, 0.0, -tw))
        if ro:                                                     # (the hips tip, the chest the other way a little)
            q_pel = q_mul(q_pel, q_axis(0.0, 0.0, 1.0, ro))
            q_che = q_mul(q_che, q_axis(0.0, 0.0, 1.0, -0.35 * ro))
        p_spi = _add(hip, q_rot(q_pel, off["spine"]))
        p_che = _add(p_spi, q_rot(q_spi, off["chest"]))
        p_nec = _add(p_che, q_rot(q_che, off["neck"]))
        hu, hf = _unit(P["hu"]), _unit(P["hf"])
        q_hea = q_basis(_unit(_cross(hu, hf)), hu, hf)
        q_nec = q_mix(q_che, q_hea, 0.45)
        p_hea = _add(p_nec, q_rot(q_nec, off["head"]))
        out = {"pelvis": (q_pel, hip), "spine": (q_spi, p_spi), "chest": (q_che, p_che), "neck": (q_nec, p_nec), "head": (q_hea, p_hea)}
        fk, stiff = P.get("fk", (False, False)), P.get("bend", (False, False))
        palm = P.get("palm", (None, None))
        for i, s in enumerate("LR"):
            sg = 1.0 if s == "L" else -1.0
            root, mid, end = P["arm" + s]
            l1, l2, d1, d2 = self.limb["arm" + s]
            p_cla = _add(p_che, q_rot(q_che, off["clav" + s]))
            up = _unit(_sub(mid, root))                            # raising the arm lifts the shoulder
            rise = up[0] * sg * 0.5 + q_rot(q_che, (0.0, 1.0, 0.0))[1] * up[1] + 0.55
            q_cla = q_mul(q_che, q_axis(0.0, 0.0, 1.0, sg * 0.30 * max(0.0, min(1.5, rise)) if rise > 0.0 else 0.0))
            p_arm = _add(p_cla, q_rot(q_cla, off["uarm" + s]))
            if fk[i]:
                end = _add(end, _sub(p_arm, root))
            m0 = (0.5 * (root[0] + end[0]), 0.5 * (root[1] + end[1]), 0.5 * (root[2] + end[2]))
            bend = _sub(mid, m0)
            if bend[0] * bend[0] + bend[1] * bend[1] + bend[2] * bend[2] < 1e-4:
                bend = (sg * 0.3, -0.4, -1.0)
            if stiff[i]:                                           # (its angles, whatever its length)
                elb = _add(p_arm, tuple(l1 * k for k in up))
                hnd = _add(elb, tuple(l2 * k for k in _unit(_sub(P["arm" + s][2], mid))))
            else:
                _r, elb, hnd = limb_ik(p_arm, end, l1, l2, bend)
            q_arm = q_mul(q_swing(q_rot(q_che, d1), _unit(_sub(elb, p_arm))), q_che)
            fd = _unit(_sub(hnd, elb))
            q_for = q_mul(q_swing(q_rot(q_arm, d2), fd), q_arm)
            pr = palm[i]
            if pr is None:                                         # a hand held out in front: the palm turns down
                pr = 0.0 if fk[i] else 0.9 * max(0.0, min(1.0, (fd[2] - 0.25) * 1.6))
            q_han = q_for
            if pr:
                q_han = q_mul(q_for, q_axis(d2[0], d2[1], d2[2], sg * pr))
                q_for = q_mul(q_for, q_axis(d2[0], d2[1], d2[2], sg * pr * 0.5))
            out["clav" + s] = (q_cla, p_cla)
            out["uarm" + s] = (q_arm, p_arm)
            out["farm" + s] = (q_for, elb)
            out["hand" + s] = (q_han, _add(elb, q_rot(q_for, self.hand[s])))
        feet = P.get("feet", (0.0, 0.0))
        for i, s in enumerate("LR"):
            root, mid, end = P["leg" + s]
            l1, l2, d1, d2 = self.limb["leg" + s]
            p_th = _add(hip, q_rot(q_pel, off["thigh" + s]))
            m0 = (0.5 * (root[0] + end[0]), 0.5 * (root[1] + end[1]), 0.5 * (root[2] + end[2]))
            bend = _sub(mid, m0)
            if bend[0] * bend[0] + bend[1] * bend[1] + bend[2] * bend[2] < 1e-5:
                bend = (0.0, 0.3, 1.0)
            _r, knee, ank = limb_ik(p_th, end, l1, l2, bend)
            q_th = q_mul(q_swing(q_rot(q_pel, d1), _unit(_sub(knee, p_th))), q_pel)
            q_sh = q_mul(q_swing(q_rot(q_th, d2), _unit(_sub(ank, knee))), q_th)
            out["thigh" + s] = (q_th, p_th)
            out["shin" + s] = (q_sh, knee)
            out["foot" + s] = (q_mul(base, q_axis(1.0, 0.0, 0.0, feet[i])), ank)
        return [out[b] for b in self.bones]


def _format():
    af = GeomVertexArrayFormat()
    for name, n, kind in (("vertex", 3, Geom.C_point), ("normal", 3, Geom.C_normal), ("texcoord", 2, Geom.C_texcoord),
                          ("mat", 2, Geom.C_other), ("bidx", 4, Geom.C_other), ("bwgt", 4, Geom.C_other), ("mblink", 3, Geom.C_other),
                          ("mmouth", 3, Geom.C_other), ("msmile", 3, Geom.C_other)):
        af.add_column(InternalName.make(name), n, Geom.NT_float32, kind)
    return GeomVertexFormat.register_format(GeomVertexFormat(af))


def _float_tex(name):
    t = Texture(name)
    t.set_minfilter(SamplerState.FT_nearest)
    t.set_magfilter(SamplerState.FT_nearest)
    t.set_wrap_u(SamplerState.WM_clamp)
    t.set_wrap_v(SamplerState.WM_clamp)
    return t


class Humans:
    def __init__(self, parent):
        info, blob = _read("people.bin")
        self.bones = info["bones"]
        self.skins = {k: i for i, k in enumerate(info["skins"])}
        self.layers = {k: i for i, k in enumerate(info["layers"])}
        self.skel = {}
        for sex, J in info["skel"].items():
            sk = self.skel[sex[0]] = DogSkeleton(J) if sex == "dog" else Skeleton(J)
            sk.bones, sk.size = self.bones, SIZE.get(sex[0], 1.0)
        self._load_textures(info)
        self.root = Entity(parent=parent, name="humans", ignore=True)
        self.root.hide(SHADOW_MASK)
        # the textures with the people and the poses
        self.inst, self.poses, self.dyn = _float_tex("people"), _float_tex("poses"), _float_tex("dyn_poses")
        self.inst.setup_2d_texture(TEXELS, MAX_PEOPLE, Texture.T_float, Texture.F_rgba32)
        self.width = 2 * len(self.bones)
        self.dyn.setup_2d_texture(self.width, MAX_DYN, Texture.T_float, Texture.F_rgba32)
        self.poses.setup_2d_texture(self.width, MAX_ROWS, Texture.T_float, Texture.F_rgba32)
        for t in (self.inst, self.poses, self.dyn):                # (setup_2d_texture forgets these)
            t.set_minfilter(SamplerState.FT_nearest)
            t.set_magfilter(SamplerState.FT_nearest)
        self.pose_data, self.pose_rows, self._dirty = array("f"), 0, True
        self._shown = set()                                         # (the models drawn in the last frame)
        self.loops = {}
        r = self.root
        r.set_shader_input("inst", self.inst)
        r.set_shader_input("poses", self.poses)
        r.set_shader_input("dyn", self.dyn)
        r.set_shader_input("layers", self.tex)
        r.set_shader_input("bits_layer", float(self.layers["bits"]))
        self._load_fists(info, blob)
        self._build(info, blob)
        self._build_blob()
        self._zero_i = array("f", [0.0]) * (TEXELS * 4)
        self.eye, self.zoom, self._mirror_only = (0.0, 0.0, 0.0), 1.0, False
        self.begin()

    # ---------- loading ----------
    def _load_textures(self, info):
        t = self.tex = Texture("people_layers")
        names = info["layers"]
        t.setup_2d_texture_array(1024, 1024, len(names), Texture.T_unsigned_byte, Texture.F_rgba)
        alpha = set(info["alpha"])

        def read(name):
            im = PNMImage()
            im.read(Filename.from_os_specific(os.path.join(ASSETS, name + ".jpg")))
            return im
        for i, n in enumerate(names):
            im = read(n)
            im.add_alpha()
            if n in alpha:
                im.copy_channel(read(n + "_a"), 0, 0, 3, 0, 0, 0)
            else:
                im.alpha_fill(1.0)
            t.load(im, i, 0)
        t.set_minfilter(SamplerState.FT_linear_mipmap_linear)
        t.set_magfilter(SamplerState.FT_linear)
        t.set_anisotropic_degree(4)
        t.set_wrap_u(SamplerState.WM_clamp)
        t.set_wrap_v(SamplerState.WM_clamp)

    def _load_fists(self, info, blob):
        """The closed hands: self.fist = where a point of your hands is at rest -> how far it and its normal move (made for
        the left hand of the NTHU T-shirts, the right one is its mirror image; every top has the same hands), and for each
        sex the bar they close round, in the left hand at rest: its middle from the hand's joint, its three directions."""
        head, data = _read("fist.bin")
        at, self.fist, self.bar = 0, {}, {}
        for sex, h in head.items():
            e, n = info["variants"][f"me_{sex}_top_nthu"], h["points"]
            num, d = data[at:at + 2 * n].cast("H"), data[at + 2 * n:at + 14 * n].cast("h")
            at += 14 * n
            v = blob[e["vo"]:e["vo"] + e["verts"] * FLOATS * 4].cast("f")
            for i, k in enumerate(num):
                x, y, z = v[k * FLOATS:k * FLOATS + 3]
                mx, my, mz = (c / 100000.0 for c in d[3 * i:3 * i + 3])
                nx, ny, nz = (c / 16000.0 for c in d[3 * (n + i):3 * (n + i) + 3])
                self.fist[x, y, z] = array("f", (mx, my, mz, nx, ny, nz))
                self.fist[-x, y, z] = array("f", (-mx, my, mz, -nx, ny, nz))
            self.bar[sex] = h["mid"], h["along"], h["ahead"], h["back"]

    def _with_fists(self, raw):
        """The points of one of your tops, its hands ready to close."""
        v = array("f", bytes(raw))
        for i, p in enumerate(zip(v[0::FLOATS], v[1::FLOATS], v[2::FLOATS])):
            d = self.fist.get(p)
            if d:
                v[i * FLOATS + CLOSE:i * FLOATS + CLOSE + 6] = d
        return v

    def _build(self, info, blob):
        fmt = _format()
        self.nodes = {}                                             # (model, level) -> [node paths], how many now
        for name, e in info["variants"].items():
            vd = GeomVertexData(name, fmt, Geom.UH_static)
            vd.unclean_set_num_rows(e["verts"])
            raw = blob[e["vo"]:e["vo"] + e["verts"] * FLOATS * 4]
            top = name.startswith("me_") and "_top_" in name
            if top:
                raw = self._with_fists(raw)
            vd.modify_array(0).modify_handle().copy_data_from(raw)
            rest = PTA_LVecBase4f.empty_array(len(self.bones))
            for i, b in enumerate(self.bones):
                rest[i] = LVecBase4f(*e["rest"][b], 0.0)
            both = name.startswith("me_") and ("_face_" in name or "_hair_" in name or name.endswith("_glasses"))
            for lv, (o, n, h) in enumerate(e["lods"]):              # (h: hard ones first, then the see-through hair, brows)
                idx = array("H")
                idx.frombytes(bytes(blob[o:o + n * 2]))
                hard, hair = idx[:h], idx[h:]
                mine, others = [], []                               # (faces, hair: yours, only in full detail - and theirs)
                for part, sh in ((hard, people_shader), (hair, people_hair_shader)):
                    if not part:
                        continue
                    prim = GeomTriangles(Geom.UH_static)
                    prim.set_index_type(GeomEnums.NT_uint16)
                    prim.modify_vertices().modify_handle().copy_data_from(part)
                    geom = Geom(vd)
                    geom.add_primitive(prim)
                    for nps in ((mine,) if not both else (mine, others) if lv == 0 else (others,)):
                        node = GeomNode(f"{name}_{lv}")
                        node.add_geom(geom)
                        node.set_bounds(OmniBoundingVolume())
                        node.set_final(True)
                        np = self.root.attach_new_node(node)
                        np.set_shader(sh)
                        np.set_shader_input("emissive", 0.0)
                        np.set_shader_input("rest", rest)
                        np.set_transparency(TransparencyAttrib.M_none)
                        if sh is people_hair_shader:               # (seen from both sides, soft edges)
                            np.set_two_sided(True)
                            np.set_transparency(TransparencyAttrib.M_multisample)
                        elif top:                                  # (you can look into the sleeves of an arm held up)
                            np.set_two_sided(True)
                        np.set_instance_count(1)
                        np.stash()
                        nps.append(np)
                if mine:
                    self.nodes[name, lv] = [mine, 0, -1]
                if others:
                    self.nodes["p" + name[2:], lv] = [others, 0, -1]

    def _build_blob(self):
        """The soft shadow under everybody's feet."""
        af = GeomVertexArrayFormat()
        af.add_column(InternalName.get_vertex(), 3, Geom.NT_float32, Geom.C_point)
        vd = GeomVertexData("blob", GeomVertexFormat.register_format(GeomVertexFormat(af)), Geom.UH_static)
        vd.unclean_set_num_rows(4)
        vd.modify_array(0).modify_handle().copy_data_from(array("f", (-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1)))
        prim = GeomTriangles(Geom.UH_static)
        prim.add_vertices(0, 2, 1)
        prim.add_vertices(0, 3, 2)
        geom = Geom(vd)
        geom.add_primitive(prim)
        node = GeomNode("blob")
        node.add_geom(geom)
        node.set_bounds(OmniBoundingVolume())
        node.set_final(True)
        np = self.blob = self.root.attach_new_node(node)
        np.set_shader(blob_shader)
        np.set_transparency(TransparencyAttrib.M_alpha)
        np.set_depth_write(False)
        np.set_depth_offset(2)
        np.set_two_sided(True)
        np.set_shader_input("emissive", 0.0)
        np.set_instance_count(1)
        np.stash()
        self._blob_n = 0

    def only_in_mirrors(self, on):
        """Is your own body to be seen in the mirrors only (you look out of your own eyes), or by everybody?"""
        if on != self._mirror_only:
            self._mirror_only = on
            for (name, _lv), nd in self.nodes.items():
                if name.startswith("me_"):
                    for np in nd[0]:
                        (np.hide if on else np.show)(MAIN_MASK)

    # ---------- poses ----------
    @staticmethod
    def _row(bones, data):
        for q, p in bones:                                          # (texels are stored blue, green, red, alpha)
            data.extend((q[2], q[1], q[0], q[3], p[2], p[1], p[0], 0.0))

    def loop(self, key, sex, n, fn):
        """The first row of a loop of n poses, worked out the first time: fn(u) -> pose, u = 0 ... 1 once round."""
        k = (key, sex)
        row = self.loops.get(k)
        if row is None:
            if self.pose_rows + n > MAX_ROWS:                       # (never in the game: whatever was there first)
                return 0
            row = self.loops[k] = self.pose_rows
            sk = self.skel[sex]
            for i in range(n):
                self._row(sk.solve(resize(fn(i / n), sk.size)), self.pose_data)
            self.pose_rows += n
            self._dirty = True
        return row

    def pose(self, sex, P, change=None):
        """A row for a pose of this frame only (a negative number).  change(bones, skeleton): alters the bones."""
        if self.dyn_n >= MAX_DYN:
            return -MAX_DYN
        sk = self.skel[sex]
        bones = sk.solve(resize(P, sk.size))
        if change:
            change(bones, sk)
        self._row(bones, self.dyn_data)
        self.dyn_n += 1
        return -self.dyn_n

    def hands(self, sex, P):
        """The closed hands of somebody in pose P, (left, right), each as f(point) -> where that is.  The point: from the
        middle of the bar in the fist along it (to the thumb), on ahead (away from the wrist), out of the back of the hand."""
        sk = self.skel[sex]
        bones = sk.solve(resize(P, sk.size))
        out = []
        for name, sg in (("handL", 1.0), ("handR", -1.0)):
            q, at = bones[self.bones.index(name)]
            mid, *axes = (q_rot(q, (sg * v[0], v[1], v[2])) for v in self.bar[sex])
            mid = _add(at, mid)
            out.append(lambda p, mid=mid, axes=axes: tuple(mid[k] + sum(p[i] * axes[i][k] for i in range(3)) for k in range(3)))
        return out

    # ---------- every frame ----------
    def begin(self):
        self.lists = {}
        self.n = 0
        self.dyn_data, self.dyn_n = array("f"), 0

    def add(self, look, x, y, z, head, row, row_b=0, mix=0.0, glow=0.0, blink=0.0, mouth=0.0, smile=0.0, shadow=1.0, part=0,
            bag=True, near=False, gaze=(0.0, 0.0), grip=(0.0, 0.0)):
        """Somebody at (x, y, z), facing `head`, in the pose of a row (blended with row_b by mix).  near: always in full
        detail.  part: 0 = all of the body, 1 = only the head, 2 = only the arms and thighs.  gaze: how far the head is
        turned (sideways, down).  grip: how far the (left, right) hand is closed (yours: _with_fists)."""
        if self.n >= MAX_PEOPLE:
            return
        ex, ey, ez = self.eye
        d2 = ((x - ex) ** 2 + (z - ez) ** 2 + (y + 1.2 - ey) ** 2) / (self.zoom * self.zoom)
        lv = 0
        near = near or look.who.startswith("me_")                  # (you: only made in full detail)
        while not near and lv < 3 and d2 > LOD_DIST[lv] * LOD_DIST[lv]:
            lv += 1
        if lv > 1 and mix < 1.0 and mix > 0.0 and d2 > 400.0:          # (far away nobody sees a blend)
            row, mix = (row_b, 0.0) if mix > 0.5 else (row, 0.0)
        sk = look.skin
        s, p, h, b = look.shirt, look.pants, look.hair, look.bag or look.accent or (0, 0, 0)
        rec = (z, y, x, head, mix, row_b, row, shadow,
               s[2] * _K, s[1] * _K, s[0] * _K, glow, p[2] * _K, p[1] * _K, p[0] * _K, blink,
               h[2] * _K, h[1] * _K, h[0] * _K, mouth, smile, float(self.layers["skin_0"] + sk // 4) * 4.0 + sk % 4, float(sk), float(part),
               b[2] * _K, b[1] * _K, b[0] * _K, 1.0 if look.hat else 0.0, grip[1], gaze[1], gaze[0], grip[0])
        self.n += 1
        self.lists.setdefault((look.who, lv), []).append(rec)
        if look.far:                                                # (somebody else's head)
            if lv > 1:
                self._put(look.far, lv - 2, rec)
                if lv == 2:                                         # (glasses: still seen at that distance)
                    for e in look.extra:
                        if e.endswith("_glasses"):
                            self._put(e, 0, rec)
            else:
                hd = min(1, lv) if near else 0 if d2 < HAIR_DIST[0] ** 2 else 1 if d2 < HAIR_DIST[1] ** 2 else 2
                for e in look.extra:
                    self._put(e, hd if "_hair_" in e else 0 if e.endswith("_glasses") else min(hd, 1), rec)
        elif look.extra:                                            # (in bed: your head, without the hat and the glasses;
            ex = look.extra
            if part:
                ex = [e for e in ex if (("_face" in e or "_hair_" in e) if part == 1 else "_bot_" in e)]
            for e in ex:                                            #  on a bike: your thighs in their trousers)
                self._put(e, lv, rec)
        if look.bag and bag:
            self._put("bag_" + look.who, lv, rec)

    def _put(self, name, lv, rec):
        """One more model at somebody's place."""
        if self.n < MAX_PEOPLE:
            self.n += 1
            self.lists.setdefault((name, lv), []).append(rec)

    def flush(self):
        data, at = array("f"), 0
        people = 0
        order = sorted(self.lists, key=lambda k: worn(k[0]))                   # (bags, shoes ... last: no shadow of their own)
        for k in order:
            l = self.lists[k]
            nd = self.nodes[k]
            for rec in l:
                data.extend(rec)
            n = len(l)
            if not worn(k[0]):
                people += n
            if nd[1] != n or nd[2] != at:
                for np in nd[0]:
                    if nd[1] != n:
                        np.set_instance_count(n)
                    if nd[1] == 0:
                        np.unstash()
                    if nd[2] != at:
                        np.set_shader_input("inst_base", float(at))
                nd[1], nd[2] = n, at
            at += n
        for k in self._shown - self.lists.keys():
            nd = self.nodes[k]
            for np in nd[0]:
                np.stash()
            nd[1] = 0
        self._shown = set(self.lists)
        if people != self._blob_n:
            if people and not self._blob_n:
                self.blob.unstash()
            elif not people:
                self.blob.stash()
            if people:
                self.blob.set_instance_count(people)
            self._blob_n = people
        if at:
            if at < MAX_PEOPLE:
                data.extend(self._zero_i * (MAX_PEOPLE - at))
            self.inst.set_ram_image(data)
        if self.dyn_n:
            need = self.width * 4 * MAX_DYN
            self.dyn_data.extend(array("f", [0.0]) * (need - len(self.dyn_data)))
            self.dyn.set_ram_image(self.dyn_data)
        if self._dirty:
            full = array("f", self.pose_data)
            full.extend(array("f", [0.0]) * (self.width * 4 * MAX_ROWS - len(full)))
            self.poses.set_ram_image(full)
            self._dirty = False

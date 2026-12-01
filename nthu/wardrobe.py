"""You: what you look like, what you wear, what is in your wardrobe - and the places where you see to it.

`me` is what you look like (man or woman, the shape of the face, the colour of the skin, the hair and its colour): chosen when a
new game starts (open_creator), the hair also at Long ca, the hair salon on the Outside School map.  `outfit` is what you
wear (a top, trousers, shoes, and a hat and glasses or none), `wardrobe` what you own; UNIQLO (in Big City) sells more.

A piece of clothing is (kind, model, colour); its id is "model:#rrggbb" ("model" for shoes, hats and glasses, which come
in one colour).  The models are body models of nthu3d/humans.py (me_m_* and me_f_*).

Looking in a mirror - your room, UNIQLO's fitting room, the salon's chair, and the new game's first look at yourself - is
the state `mirror`; the dialog beside it is made here, nthu3d/mirror.py shows you and lets you turn round.
"""

import random

from .i18n import tr
from .rig import SIZE

# ---------- what you look like ----------
SEXES = ("m", "f")
FACES = {"m": {"triangle": "Triangle", "oval": "Oval", "round": "Round", "long": "Long", "diamond": "Diamond", "square": "Square", "heart": "Heart"},
         "f": {"round": "Round", "oval": "Oval", "triangle": "Triangle", "square": "Square", "rectangle": "Rectangle", "diamond": "Diamond"}}
SKIN_TONES = (("asian", "Light"), ("cauc", "Fair"), ("brown", "Brown"), ("dark", "Dark"))
HAIR = {"m": {"slick": "Slicked back", "bun": "Man bun", "fringe": "Side fringe", "part": "Side part", "pomp": "Pompadour", "buzz": "Buzz cut"},
        "f": {"wavy": "Long waves", "wispy": "Wispy bangs", "half": "Half up", "layers": "Short layers", "sleek": "Long, sleek", "curls": "Short curls"}}
# (what was there before 2026-12: in a save)
OLD_FACE = {0: "oval", 1: "round", 2: "triangle", 3: "square", 4: "oval", 5: "oval"}
OLD_HAIR = {"m": {"short01": "pomp", "short02": "fringe", "short03": "fringe", "short04": "slick", "bob01": "fringe", "bob02": "fringe", "long01": "bun",
                  "ponytail01": "bun", "braid01": "bun"},
            "f": {"short01": "curls", "short02": "layers", "short03": "layers", "short04": "sleek", "bob01": "layers", "bob02": "layers", "long01": "sleek",
                  "ponytail01": "half", "braid01": "half"}}
HAIR_COLORS = (("Black", "#17151a"), ("Dark brown", "#2b2118"), ("Brown", "#4a3324"), ("Chestnut", "#6b4a2b"), ("Blond", "#b89058"),
               ("Grey", "#8a8a8e"), ("Red", "#8a2f22"), ("Blue", "#2f4f8a"), ("Purple", "#6a3f8a"), ("Pink", "#c0668a"))
START_ME = {"sex": "m", "face": "oval", "skin": "asian", "hair": "fringe", "hair_col": "#2b2118"}
START_HAIR = {"m": "fringe", "f": "wavy"}
CUT_COST, DYE_COST, SALON_HOURS, SALON_STRESS = 350, 900, 1.0, -6      # at Long ca

# ---------- clothes ----------
TOP_COLORS = (("White", "#f2f2ee"), ("Black", "#26262a"), ("Grey", "#8c9096"), ("Navy", "#27365e"), ("Blue", "#4f86e0"),
              ("Red", "#c8382f"), ("Pink", "#e59ab8"), ("Yellow", "#f2c230"), ("Green", "#4f9a5e"), ("Beige", "#cdb894"))
TROUSER_COLORS = (("Blue", "#38506b"), ("Navy", "#2f3a5a"), ("Black", "#2a2a2e"), ("Grey", "#6a6e76"), ("Beige", "#b09a78"),
                  ("Brown", "#5a4630"))
# kind -> {model: (name, price in NTD, colours or None, for whom: "mf" / "f")}
CLOTHES = {
    "top": {
        "tee": ("Crew neck T-shirt", 390, TOP_COLORS, "mf"),
        "long": ("Long-sleeve T-shirt", 590, TOP_COLORS, "mf"),
        "stripe": ("Striped shirt", 790, TOP_COLORS, "mf"),
        "shirt": ("Linen shirt", 990, TOP_COLORS, "mf"),
        "jacket": ("Utility jacket", 1990, TOP_COLORS, "mf"),
        "blazer": ("Blazer with shirt and tie", 2990, TOP_COLORS, "mf"),
        "overalls": ("Denim overalls", 1290, TROUSER_COLORS, "mf"),       # (worn instead of trousers)
        "nthu": ("NTHU T-shirt", 0, TOP_COLORS, "mf"),                    # (what you came with: not sold at UNIQLO)
    },
    "trousers": {
        "jeans": ("Straight jeans", 990, TROUSER_COLORS, "mf"),
        "chinos": ("Chinos with a belt", 1190, TROUSER_COLORS, "mf"),
        "slacks": ("Smart slacks", 1290, TROUSER_COLORS, "mf"),
        "leggings": ("Leggings", 590, TROUSER_COLORS, "f"),
        "shorts": ("Denim shorts", 690, TROUSER_COLORS, "f"),
        "skirt": ("Pencil skirt", 890, TROUSER_COLORS, "f"),
    },
    "shoes": {
        "trainers": ("White trainers", 990, None, "mf"),
        "boots": ("Outdoor shoes", 1190, None, "mf"),
        "brogues": ("Brown leather shoes", 1490, None, "mf"),
        "leather": ("Black leather shoes", 1490, None, "mf"),
    },
    "hat": {
        "grey": ("Grey felt hat", 790, None, "mf"),
        "navy": ("Navy felt hat", 790, None, "mf"),
        "brown": ("Brown felt hat", 790, None, "mf"),
    },
    "glasses": {"round": ("Glasses", 590, None, "mf")},
}
BARE_LEGS = ("shorts", "skirt")                # (with socks)
HAT_COLORS = dict(grey="#8c9096", navy="#27365e", brown="#6a4b30")
KINDS = ("top", "trousers", "shoes", "hat", "glasses")
OPTIONAL = ("hat", "glasses")                  # (you can go without)
NOT_SOLD = {("top", "nthu")}
START_OUTFIT = {"top": "nthu:#f2c230", "trousers": "jeans:#2f3a5a", "shoes": "trainers", "hat": "", "glasses": ""}
BUY_HOURS, BUY_STRESS = 0.25, -4               # what a purchase takes / does for your mood
PICKED = (36, 128, 190)


def split(pid):
    """'tee:#f2f2ee' -> ('tee', '#f2f2ee'), 'trainers' -> ('trainers', None)."""
    model, _c, col = pid.partition(":")
    return model, col or None


def known(kind, pid, sex):
    """Is this a piece the game knows, for this player (a save may hold others)?"""
    if not pid:
        return kind in OPTIONAL
    model, col = split(pid)
    e = CLOTHES[kind].get(model)
    return e is not None and (e[2] is None) == (col is None) and sex in e[3]


def color_name(col, table=TOP_COLORS + TROUSER_COLORS):
    for n, c in table:
        if c == col:
            return n
    return col or ""


def piece_name(kind, pid):
    if not pid:
        return tr("cl_none_" + kind)
    model, col = split(pid)
    name = CLOTHES[kind][model][0]
    return f"{name} ({color_name(col).lower()})" if col else name


def price(kind, pid):
    return CLOTHES[kind][split(pid)[0]][1] if pid else 0


def rgb(hex_):
    return tuple(int(hex_[i:i + 2], 16) for i in (1, 3, 5))


class Page:
    """The sections of a mirror's dialog: rows of buttons, some of them coloured."""

    def __init__(self):
        self.secs, self.colors, self.n = [], {}, 0

    def row(self, head, btns, cols, colored=None):
        self.secs.append((head, btns, cols))
        for i, c in (colored or {}).items():
            self.colors[self.n + i] = c
        self.n += len(btns)

    def choice(self, head, options, current, pick, cols):
        """options: [(value, label)]; the current one is marked."""
        self.row(head, [(lb, (lambda v=v: pick(v)), True) for v, lb in options], cols,
                 {i: PICKED for i, (v, _lb) in enumerate(options) if v == current})

    def swatches(self, head, table, current, pick, cols=5):
        self.row(head, [(f"[{nm}]" if c == current else nm, (lambda c=c: pick(c)), True) for nm, c in table], cols,
                 {i: rgb(c) for i, (_nm, c) in enumerate(table)})


class WardrobeMixin:
    def wardrobe_reset(self):
        self.me = dict(START_ME)
        self.outfit = dict(START_OUTFIT)
        self.wardrobe = {k: [START_OUTFIT[k]] if START_OUTFIT[k] else [] for k in KINDS}
        self.mirror = None                         # looking in a mirror: dict(place, tab, try_on, look, spin, zoom)

    def check_outfit(self):
        """After a save is loaded: only looks and pieces the game knows, and at least what you came with."""
        m = self.me = {**START_ME, **{k: v for k, v in self.me.items() if k in START_ME}}
        if m["sex"] not in SEXES:
            m["sex"] = "m"
        m["face"] = OLD_FACE.get(m["face"], m["face"])
        if m["face"] not in FACES[m["sex"]]:
            m["face"] = "oval"
        if m["skin"] not in [t for t, _n in SKIN_TONES]:
            m["skin"] = "asian"
        m["hair"] = OLD_HAIR[m["sex"]].get(m["hair"], m["hair"])
        if m["hair"] not in HAIR[m["sex"]]:
            m["hair"] = START_HAIR[m["sex"]]
        for k in KINDS:
            own = [p for p in self.wardrobe.get(k, []) if p and known(k, p, m["sex"])]
            if START_OUTFIT[k] and START_OUTFIT[k] not in own:
                own.insert(0, START_OUTFIT[k])
            self.wardrobe[k] = own
            if not known(k, self.outfit.get(k, ""), m["sex"]) or (self.outfit.get(k) and self.outfit[k] not in own):
                self.outfit[k] = START_OUTFIT[k]

    @property
    def me_k(self):
        """How big you are (1 = a man: nthu/rig.py)."""
        return SIZE[self.me["sex"]]

    def owns(self, kind, pid):
        return not pid or pid in self.wardrobe[kind]

    def wear(self, kind, pid):
        self.outfit[kind] = pid

    # ---------- the mirror ----------
    def open_mirror(self, place):
        """Look at yourself.  place: 'dorm' (change into what you own), 'uniqlo' (try on and buy), 'salon' (a haircut),
        'create' (a new game: who you are)."""
        self.mirror = dict(place=place, tab="top", try_on=dict(self.outfit), look=dict(self.me), spin=0.0,
                           zoom={"salon": 0.45, "create": 0.55}.get(place, 0.0))
        self.on_mirror(True)
        self.mirror_page()

    def open_creator(self):
        self.open_mirror("create")

    def close_mirror(self):
        if self.mirror:
            if self.mirror["place"] == "create":
                self.me = dict(self.mirror["look"])
                self.check_outfit()
            self.mirror = None
            self.on_mirror(False)
        if self.modal and self.modal.get("kind") == "mirror":
            self.modal = None

    def on_mirror(self, opened):
        """(The 3D app moves the camera.)"""

    def mirror_page(self):
        getattr(self, "page_" + {"dorm": "dorm", "uniqlo": "uniqlo", "salon": "salon", "create": "create"}[self.mirror["place"]])()

    def _show(self, page, lines):
        m = self.mirror
        self.modal = dict(title=tr("cl_title_" + m["place"]), lines=lines, sections=page.secs, buttons=[b for s in page.secs for b in s[1]],
                          btn_colors=page.colors, esc=True, back=self.close_mirror, kind="mirror", dock="right")

    # ---------- a new game: who you are ----------
    def look_set(self, **kw):
        lk = self.mirror["look"]
        if "sex" in kw and kw["sex"] != lk["sex"]:
            kw.setdefault("hair", START_HAIR[kw["sex"]])
            kw.setdefault("face", lk["face"] if lk["face"] in FACES[kw["sex"]] else "oval")
        lk.update(kw)
        self.mirror_page()

    def look_random(self):
        sex = random.choice(SEXES)
        self.look_set(sex=sex, face=random.choice(list(FACES[sex])), skin=random.choice(SKIN_TONES)[0], hair=random.choice(list(HAIR[sex])),
                      hair_col=random.choice(HAIR_COLORS[:6])[1])

    def page_create(self):
        lk, p = self.mirror["look"], Page()
        p.choice(tr("me_sex"), [("m", tr("me_m")), ("f", tr("me_f"))], lk["sex"], lambda v: self.look_set(sex=v), 2)
        p.choice(tr("me_face"), list(FACES[lk["sex"]].items()), lk["face"], lambda v: self.look_set(face=v), 4 if lk["sex"] == "m" else 3)
        p.choice(tr("me_skin"), list(SKIN_TONES), lk["skin"], lambda v: self.look_set(skin=v), 4)
        p.choice(tr("me_hair"), list(HAIR[lk["sex"]].items()), lk["hair"], lambda v: self.look_set(hair=v), 3)
        p.swatches(tr("me_hair_col", c=color_name(lk["hair_col"], HAIR_COLORS).lower()), HAIR_COLORS, lk["hair_col"],
                   lambda c: self.look_set(hair_col=c))
        p.row(None, [(tr("me_random"), self.look_random, True), (tr("me_ok"), self.close_mirror, True)], 2)
        self._show(p, [tr("me_hint"), tr("cl_turn")])

    # ---------- Long ca: the hair salon ----------
    def salon_total(self):
        lk = self.mirror["look"]
        return (CUT_COST if lk["hair"] != self.me["hair"] else 0) + (DYE_COST if lk["hair_col"] != self.me["hair_col"] else 0)

    def page_salon(self):
        lk, p = self.mirror["look"], Page()
        p.choice(tr("sl_style", c=CUT_COST), list(HAIR[lk["sex"]].items()), lk["hair"], lambda v: self.look_set(hair=v), 3)
        p.swatches(tr("sl_colour", c=DYE_COST, n=color_name(lk["hair_col"], HAIR_COLORS).lower()), HAIR_COLORS, lk["hair_col"],
                   lambda c: self.look_set(hair_col=c))
        total = self.salon_total()
        p.row(None, [(tr("sl_pay", p=f"{total:,}") if total else tr("sl_none"), self.salon_pay, 0 < total <= self.money),
                     (tr("cl_undo"), self.salon_undo, total > 0), (tr("cl_done"), self.close_mirror, True)], 3)
        self._show(p, [tr("cl_money", m=f"{self.money:,}"), tr("sl_hello"), tr("cl_turn")])

    def salon_undo(self):
        self.mirror["look"] = dict(self.me)
        self.mirror_page()

    def salon_pay(self):
        total = self.salon_total()
        if not 0 < total <= self.money:
            return
        self.me = dict(self.mirror["look"])
        self.tip(tr("sl_done", p=f"{total:,}"), 4.5)
        self.do(SALON_HOURS, 0, SALON_STRESS, -total)
        self._after_paying()

    def _after_paying(self):
        if self.mirror and not self.over and (self.modal is None or self.modal.get("kind") == "mirror"):
            self.mirror_page()
        else:                                      # (something else came up: a dialog, the end of the day)
            self.close_mirror()

    # ---------- your wardrobe, UNIQLO ----------
    def mirror_tab(self, tab):
        self.mirror["tab"] = tab
        self.mirror_page()

    def mirror_pick(self, kind, pid):
        m = self.mirror
        m["try_on"][kind] = pid
        if m["place"] == "dorm":                   # (your own clothes: you change at once)
            self.wear(kind, pid)
        self.mirror_page()

    def mirror_total(self):
        t = self.mirror["try_on"]
        return sum(price(k, t[k]) for k in KINDS if not self.owns(k, t[k]))

    def _tabs(self, p, col):
        p.row(None, [(tr("cl_tab_" + k), (lambda k=k: self.mirror_tab(k)), True) for k in KINDS], 5, {KINDS.index(self.mirror["tab"]): col})

    def page_dorm(self):
        m, p = self.mirror, Page()
        tab, cur = m["tab"], m["try_on"][m["tab"]]
        self._tabs(p, (70, 110, 70))
        items = [(pid, piece_name(tab, pid)) for pid in self.wardrobe[tab]] + ([("", tr("cl_none_" + tab))] if tab in OPTIONAL else [])
        p.choice(tr("cl_yours"), items, cur, lambda v: self.mirror_pick(tab, v), 1)
        p.row(None, [(tr("cl_done"), self.close_mirror, True)], 1)
        self._show(p, [tr("cl_turn")] + ([tr("cl_overalls")] if m["try_on"]["top"].startswith("overalls") else []))

    def page_uniqlo(self):
        m, p = self.mirror, Page()
        tab, on = m["tab"], m["try_on"]
        cur = on[tab]
        model, col = split(cur) if cur else (None, None)
        self._tabs(p, (190, 45, 45))
        items, cur_id = [], None
        for mo, (name, pr, cols_, who) in CLOTHES[tab].items():      # everything UNIQLO sells, and what you have
            if self.me["sex"] not in who or ((tab, mo) in NOT_SOLD and not any(split(q)[0] == mo for q in self.wardrobe[tab])):
                continue
            if cols_ is None:
                pid = mo
            else:                                  # (the colour you are looking at, if it comes in it)
                have = [c for _n, c in cols_]
                own = [split(q)[1] for q in self.wardrobe[tab] if split(q)[0] == mo]
                pid = f"{mo}:{col if col in have and (tab, mo) not in NOT_SOLD else (own[0] if own else have[0])}"
            items.append((pid, tr("cl_item_own" if self.owns(tab, pid) else "cl_item", name=name, p=f"{pr:,}")))
            if mo == model:
                cur_id = pid
        if tab in OPTIONAL:
            items.append(("", tr("cl_none_" + tab)))
            cur_id = cur_id if cur else ""
        p.choice(tr("cl_sells"), items, cur_id, lambda v: self.mirror_pick(tab, v), 1)
        if model and CLOTHES[tab][model][2] and (tab, model) not in NOT_SOLD:
            p.swatches(tr("cl_colour", c=color_name(col).lower()), CLOTHES[tab][model][2], col, lambda c: self.mirror_pick(tab, f"{model}:{c}"))
        total = self.mirror_total()
        first = ((tr("cl_buy", p=f"{total:,}"), self.mirror_buy, self.money >= total) if total else (tr("cl_wear"), self.mirror_wear, on != self.outfit))
        p.row(None, [first, (tr("cl_undo"), self.mirror_undo, on != self.outfit), (tr("cl_done"), self.close_mirror, True)], 3)
        self._show(p, [tr("cl_money", m=f"{self.money:,}"), tr("cl_turn")] + ([tr("cl_overalls")] if on["top"].startswith("overalls") else []))

    def mirror_undo(self):
        self.mirror["try_on"] = dict(self.outfit)
        self.mirror_page()

    def mirror_wear(self):
        self.outfit = dict(self.mirror["try_on"])
        self.tip(tr("cl_worn"), 2.5)
        self.mirror_page()

    def mirror_buy(self):
        """Buy everything you are trying on that is not yours yet, and keep it on."""
        t, total = self.mirror["try_on"], self.mirror_total()
        if total <= 0 or self.money < total:
            return
        new = [(k, t[k]) for k in KINDS if not self.owns(k, t[k])]
        for k, pid in new:
            self.wardrobe[k].append(pid)
        self.outfit = dict(t)
        self.tip(tr("cl_bought", what=", ".join(piece_name(k, q) for k, q in new), p=f"{total:,}"), 4.5)
        self.do(BUY_HOURS, 0, BUY_STRESS, -total)
        self._after_paying()

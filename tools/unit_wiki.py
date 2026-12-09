"""Unit Wiki: the Full details part of every Unit Lookup card, the Ranges explained examples and the Excel sheet of
every unit (docs/superpowers/specs/2026-12-09-unit-wiki-design.md).

Every number is read from the INI field the engine reads, through the shared Chaos reader in tools.cameo_names
(inheritance as there), for the object as built (a build stub's first variation): no upgrades, veterancy or
General's Powers. What each range does in a match was checked in the released game source (GeneralsMD / Core), see
docs/superpowers/plans/2026-12-09-unit-wiki.md. Something the build relies on that Chaos changes stops it with
WikiMismatch.
"""
import re

from tools import cameo_names as cn
from tools import unit_lookup as ul


class WikiMismatch(ValueError):
    """Chaos holds something the wiki has no rule for: decide one rather than show a guess."""


SLOT_NAMES = {"PRIMARY": "Primary", "SECONDARY": "Secondary", "TERTIARY": "Tertiary"}
# damage types of weapons that do no harm (cameo_names.NO_HARM, and every SUBDUAL_*): the page's word for each
NO_HARM_LABELS = {"STATUS": "Status", "HAZARD_CLEANUP": "Cleanup", "HEALING": "Healing", "DEPLOY": "Deploy",
                  "DISARM": "Disarm", "SURRENDER": "Surrender", "HACK": "Hack"}
SUBDUAL_LABEL = "Disable"


def _round(x):
    return int(x + 0.5)


def _num(value):
    return cn._number(value)


# ---------------------------------------------------------------- ranges

def _detector(chaos, o):
    """(range, later) of the first StealthDetectorUpdate that can reveal a unit (cn._sees_units: not the mine-only
    ones of dozers and workers), or None. Range: its DetectionRange when above 0, else the object's VisionRange
    (StealthDetectorUpdate.cpp). Later: it starts disabled (InitiallyDisabled), so an upgrade turns it on."""
    for f in (dict(m) for m in cn.modules(chaos, o, "StealthDetectorUpdate")):
        if not cn._sees_units(f):
            continue
        reach = _num(f.get("DetectionRange")) or 0.0
        if reach <= 0:
            reach = _num(cn._first(chaos.ini["Object"], o, "VisionRange")) or 0.0
        return _round(reach), cn._yes(f, "InitiallyDisabled", False)
    return None


def _auras(chaos, o):
    """The radii around the object that change a fight, in module order:
    ["heal", radius, HP a pulse, seconds between pulses, later] for an AutoHealBehavior with a Radius above 0 (it heals
    allies in the radius; Radius 0 only heals itself, AutoHealBehavior.cpp; later = not StartsActive, an upgrade turns
    it on); ["propaganda", radius, heal percent a second] for a PropagandaTowerBehavior (allies within get the
    Enthusiastic weapon bonus and heal); ["pointdefense", range] for a PointDefenseLaserUpdate, the range of its
    WeaponTemplate (its ScanRange is only how far it looks)."""
    out = []
    for f in (dict(m) for m in cn.modules(chaos, o, "AutoHealBehavior")):
        radius = _num(f.get("Radius")) or 0.0
        if radius > 0:
            out.append(["heal", _round(radius), int(_num(f.get("HealingAmount")) or 0),
                        (_num(f.get("HealingDelay")) or 0.0) / 1000, not cn._yes(f, "StartsActive", False)])
    for f in (dict(m) for m in cn.modules(chaos, o, "PropagandaTowerBehavior")):
        pct = _num((f.get("HealPercentEachSecond") or "").replace("%", " "))
        out.append(["propaganda", _round(_num(f.get("Radius")) or 1.0), pct or 0.0])
    for f in (dict(m) for m in cn.modules(chaos, o, "PointDefenseLaserUpdate")):
        weapon = (f.get("WeaponTemplate") or "").split()[:1]
        reach = _num(cn._weapon(chaos, weapon[0], "AttackRange")) if weapon else None
        if reach:
            out.append(["pointdefense", _round(reach)])
    return out


def ranges(chaos, obj):
    """{"sight": VisionRange (engine default 0), "reveal": ShroudClearingRange (default -1: reveals nothing, 0 here),
    "all": ShroudRevealToAllRange when above 0, "detect" (+ "detect_later": True) when a stealth detector can reveal
    units, "auras" when it has any (_auras)} of the object as built, rounded; {} for a missing object."""
    OB = chaos.ini["Object"]
    if (obj or "").lower() not in OB:
        return {}
    o = ul._as_built(chaos, obj)
    if o.lower() not in OB:
        raise WikiMismatch(f"{obj}: its build variation {o} is not in the INI")
    read = lambda key: _num(cn._first(OB, o, key))
    out = {"sight": max(0, _round(read("VisionRange") or 0.0)), "reveal": max(0, _round(read("ShroudClearingRange")
                                                                                         or 0.0))}
    if (read("ShroudRevealToAllRange") or 0) > 0:
        out["all"] = _round(read("ShroudRevealToAllRange"))
    detect = _detector(chaos, o)
    if detect:
        out["detect"] = detect[0]
        if detect[1]:
            out["detect_later"] = True
    auras = _auras(chaos, o)
    if auras:
        out["auras"] = auras
    return out


def guard_factor(chaos):
    """GuardOuterModifierHuman of AIData.ini as the game reads it (Data\\INI\\AIData.ini, else the Default one): a
    human player's unit looks for targets on its own out to VisionRange times this (AI.cpp
    getAdjustedVisionRangeForObject). WikiMismatch when neither file sets it."""
    for key in ("data\\ini\\aidata.ini", "data\\ini\\default\\aidata.ini"):
        if key not in chaos.ini_files:
            continue
        for line in cn.bigfile.read_file(*chaos.ini_files[key]).decode("latin-1").splitlines():
            code = re.split(r";|//", line, maxsplit=1)[0]
            if "=" in code and code.split("=", 1)[0].strip().lower() == "guardoutermodifierhuman":
                got = _num(code.split("=", 1)[1])
                if got:
                    return got
    raise WikiMismatch("AIData.ini sets no GuardOuterModifierHuman")


# ---------------------------------------------------------------- weapons

def type_label(kind, harm):
    """The page's word for a weapon's damage type: the card's LABELS for a weapon that does harm, NO_HARM_LABELS (or
    "Disable" for SUBDUAL_*) for one that does not; WikiMismatch for a type with no word."""
    if harm and kind in ul.LABELS:
        return ul.LABELS[kind]
    if not harm and kind in NO_HARM_LABELS:
        return NO_HARM_LABELS[kind]
    if not harm and kind.startswith("SUBDUAL_"):
        return SUBDUAL_LABEL
    if kind in ul.LABELS:
        return ul.LABELS[kind]
    raise WikiMismatch(f"damage type {kind} has no word in tools/unit_lookup.py LABELS or tools/unit_wiki.py")


def _weapon_row(chaos, slot, weapon, ordered):
    """[slot, tag, range, min, damage, per second, type, splash, on order] of one weapon."""
    air, ground = cn.hits(chaos, weapon)
    harm = air or ground
    reach = _num(cn._weapon(chaos, weapon, "AttackRange"))
    if reach is not None and reach >= cn.ANYWHERE:
        reach = -1
    elif reach is not None:
        reach = _round(reach)
    low = _round(_num(cn._weapon(chaos, weapon, "MinimumAttackRange")) or 0.0)
    splash = _round(_num(cn._weapon(chaos, weapon, "PrimaryDamageRadius")) or 0.0)
    info = cn.weapon_info(chaos, weapon, True) if harm and reach != -1 else None
    shot, per_second = (info.shot, info.per_second or "") if info and info.kind == "attack" else ("", "")
    tag = "Ground + Air" if air and ground else "Air" if air else "Ground" if ground else ""
    return [SLOT_NAMES[slot], tag, reach, low, shot, per_second, type_label(cn.damage_kind(chaos, weapon), harm),
            splash, ordered]


def weapons(chaos, obj):
    """The weapons of the set the object is built with (cn.now_set of the object as built; without one, its built-in
    turret's), slot order, also those it fires only on order: [slot name, "Ground" / "Air" / "Ground + Air" / "" (no
    harm), range (-1 = anywhere, None = none given), minimum range, damage per shot, per second ("" when the card's
    rules give none: a stand-in, a suicide blast, a jet that flies home), damage type word, splash radius (its
    PrimaryDamageRadius), on order]."""
    if (obj or "").lower() not in chaos.ini["Object"]:
        return []
    o = ul._as_built(chaos, obj)
    s = cn.now_set(chaos, o)
    if not s or not (s.weapons or s.ordered):
        turret = cn._turret(chaos, o)
        s = cn.now_set(chaos, turret) if turret else None
    if not s:
        return []
    rows = []
    for slot in cn.SLOTS:
        if slot in s.weapons:
            rows.append(_weapon_row(chaos, slot, s.weapons[slot], False))
        elif slot in (s.ordered or {}):
            rows.append(_weapon_row(chaos, slot, s.ordered[slot], True))
    return rows


# ---------------------------------------------------------------- range notes

def _fmt(x):
    return str(int(x)) if x == int(x) else f"{x:g}"


def range_notes(rng, rows, factor):
    """Plain lines made from the numbers (the page's "range notes"): what the weapon range, minimum range, sight,
    reveal, stealth detection and shown-to-all range mean for this unit. Its range is the longest of its weapons
    that do harm and fire on their own (longest)."""
    reach = longest(rows)
    low = max((r[3] for r in rows if r[1] and r[3] and not r[8]), default=0)
    sight, reveal = rng.get("sight", 0), rng.get("reveal", 0)
    notes = []
    if reach:
        if reveal <= 0:
            notes.append("Reveals nothing itself: it needs another unit or a scan to show its targets.")
        elif reach > reveal:
            notes.append(f"Shoots farther than it reveals ({reach} vs {reveal}): past {reveal} it needs another unit "
                         f"or a scan to show the target.")
        auto = _round(sight * factor)
        if sight <= 0:
            notes.append("Never picks targets on its own (sight 0): order it to attack.")
        elif auto < reach:
            notes.append(f"On its own it picks targets out to about {auto} (sight {sight} × {_fmt(factor)}); "
                         f"order it to attack farther ones.")
        if reveal >= reach + 100:
            notes.append(f"Reveals farther than it shoots ({reveal} vs {reach}): it can spot for longer-range units.")
    if low:
        notes.append(f"Can't hit anything closer than {low}: an enemy that gets that close is safe from it.")
    if rng.get("detect"):
        notes.append(f"Detects stealth units within {rng['detect']}"
                     + (" (after an upgrade)." if rng.get("detect_later") else "."))
    if rng.get("all"):
        notes.append(f"Enemies see the area within {rng['all']} around it.")
    return notes


# ---------------------------------------------------------------- armor

def armor_rows(table, dealt, crushable):
    """[[word, percent]] of every damage type some playable unit or defense deals (`dealt`; CRUSH only when the unit
    can be run over), highest percent first, then by word: the full table behind the card's armor chips."""
    kinds = set(dealt) - {"CRUSH"}
    if crushable:
        kinds.add("CRUSH")
    rows = [[ul.label(k), _round(ul.coefficient(table, k) * 100)] for k in kinds]
    return sorted(rows, key=lambda r: (-r[1], r[0]))


# ---------------------------------------------------------------- production and body

# buttons every unit or building has that say nothing about it (moving, guarding, selling, unloading)
GENERIC_COMMANDS = frozenset({"STOP", "GUARD", "GUARD_WITHOUT_PURSUIT", "GUARD_FLYING_UNITS_ONLY", "ATTACK_MOVE",
                              "SELL", "EXIT_CONTAINER", "EVACUATE", "SET_RALLY_POINT", "SELECT_ALL_UNITS_OF_TYPE",
                              "WAYPOINTS", "PLACE_BEACON", "SCATTER", "CANCEL_UNIT_BUILD", "CANCEL_UPGRADE",
                              "DOZER_CONSTRUCT_CANCEL", "CANCEL_DOZER_CONSTRUCT"})


def _button_name(chaos, d):
    return cn._clean(chaos.strings.get(cn._label(chaos, d).lower(), ""))


def buttons(chaos, obj):
    """{"builds": [object], "upgrades": [[name, cost]], "abilities": [name]} of the buttons in the object's command
    sets (every CommandSet field, its own or its parent's; a build stub's first variation's when it has none), each
    once, in button order: the objects its shown build buttons make (Unit Lookup's rule: a name and a picture), the
    upgrades it researches (PLAYER_UPGRADE / OBJECT_UPGRADE with a name; cost = the Upgrade's BuildCost; one with
    neither cost nor BuildTime is a button trick, Chaos's build-list scroll and taunt buttons, left out) and every
    other named button but the ones all units have (GENERIC_COMMANDS)."""
    OB, CB, CS = chaos.ini["Object"], chaos.ini["CommandButton"], chaos.ini["CommandSet"]
    out = {"builds": [], "upgrades": [], "abilities": []}
    if (obj or "").lower() not in OB:
        return out
    sets = ul._command_sets(chaos, obj) or ul._command_sets(chaos, ul._as_built(chaos, obj))
    for set_name in sets:
        for _slot, button in cn._fields((CS.get(set_name.lower()) or {"lines": []})["lines"]):
            b = CB.get(button.split()[0].lower()) if button.split() else None
            if not b:
                continue
            d = dict(cn._fields(b["lines"]))
            command = d.get("Command")
            if command in cn.BUILD:
                made = OB.get(((d.get("Object") or "").split() or [""])[0].lower())
                if made and ul._shown(chaos, d) and made["name"] not in out["builds"]:
                    out["builds"].append(made["name"])
                continue
            name = _button_name(chaos, d)
            if not name or command in GENERIC_COMMANDS:
                continue
            if command in cn.UPGRADES:
                cost = int(_num(cn._first(chaos.ini["Upgrade"], d.get("Upgrade"), "BuildCost")) or 0)
                time = _num(cn._first(chaos.ini["Upgrade"], d.get("Upgrade"), "BuildTime")) or 0
                if not cost and not time:          # a button trick (Chaos's build-list scroll, taunts), no research
                    continue
                if [name, cost] not in out["upgrades"]:
                    out["upgrades"].append([name, cost])
            elif name not in out["abilities"]:
                out["abilities"].append(name)
    return out


def body(chaos, obj, top_crusher):
    """{"speed": its normal locomotor's Speed or None, "crusher": CrusherLevel (default 0), "crushable":
    CrushableLevel (default 255), "crushed": something the generals build can run it over (ul.crushable), "stealth":
    cn.stealth_levels as a list or None, "seats": cn.capacity} of the object as built. The engine crushes when the
    crusher's level is above the other's crushable level (Object.cpp)."""
    OB = chaos.ini["Object"]
    o = ul._as_built(chaos, obj)
    loco = cn._own_or_parent(chaos, o, cn._normal_locomotor)
    speed = _num(cn._first(chaos.ini["Locomotor"], loco, "Speed")) if loco else None
    crusher, crushable = (_num(cn._first(OB, o, k)) for k in ("CrusherLevel", "CrushableLevel"))
    stealth = cn.stealth_levels(chaos, obj)
    return {"speed": None if speed is None else _round(speed), "crusher": int(crusher or 0),
            "crushable": 255 if crushable is None else int(crushable), "crushed": ul.crushable(chaos, obj, top_crusher),
            "stealth": list(stealth) if stealth else None, "seats": cn.capacity(chaos, obj)}


# ---------------------------------------------------------------- the card's wiki part and the page's examples

def _link(chaos, obj, index):
    """A card's index for an object that has one, else the object's own name as the game shows it, else None."""
    b = chaos.ini["Object"].get((obj or "").lower())
    if b and b["name"] in index:
        return index[b["name"]]
    return cn._object_name(chaos, obj) or None


def needs_links(chaos, obj, index):
    """ul.needs with each Object alternative as its card's index where it has a card (a name otherwise; a name Chaos
    does not give is left out), Science lines as the science's name."""
    reqs = []
    for key, names in cn._own_or_parent(chaos, obj, ul._prerequisites) or []:
        if key == "Object":
            shown = [x for x in (_link(chaos, o, index) for o in names) if x is not None]
        elif key == "Science":
            shown = [n for n in (cn._clean(chaos.strings.get(
                (cn._first(chaos.ini["Science"], s, "DisplayName") or "").lower(), "")) for s in names) if n]
        else:
            continue
        if shown:
            reqs.append(shown)
    return reqs


def card_wiki(chaos, obj, index, builders, armor, guard, top_crusher, seen=None):
    """The wiki part of one card, compact for the page: "r" ranges (s sight, v reveal, a shown to all, d detect, dl
    detect after an upgrade, au auras; zero / missing ones left out), "n" range notes, "w" weapons rows, "a" the
    armor rows' index (`armor`: the index of armor_rows in the page's shared list), "p" production (t build time in
    seconds, pw power, at built at, nd needs, bd builds, up upgrades, ab abilities; card links are card indexes),
    "b" body (sp speed, cr crusher level, cb crushable level, cd can be run over, st stealth, se seats).
    `builders`: the objects whose buttons build it (every general); `seen`: the object whose sight and reveal count,
    when not obj (a mob holder's members: ul.shot_at; the holder itself sees and reveals nothing)."""
    OB = chaos.ini["Object"]
    rng, rows = ranges(chaos, seen or obj), weapons(chaos, obj)
    r = {k: rng[n] for k, n in (("s", "sight"), ("v", "reveal"), ("a", "all"), ("d", "detect"), ("dl", "detect_later"),
                                ("au", "auras")) if rng.get(n)}
    at = []
    for b in builders:
        x = _link(chaos, b, index)
        if x is not None and x not in at:
            at.append(x)
    own = buttons(chaos, obj)
    time, power = (_num(cn._first(OB, obj, k)) for k in ("BuildTime", "EnergyProduction"))
    p = {"t": time or 0, "pw": int(power or 0), "at": at, "nd": needs_links(chaos, obj, index),
         "bd": [index[o] for o in own["builds"] if o in index], "up": own["upgrades"], "ab": own["abilities"]}
    bd = body(chaos, obj, top_crusher)
    b = {"sp": bd["speed"], "cr": bd["crusher"], "cb": bd["crushable"], "cd": bd["crushed"], "st": bd["stealth"],
         "se": bd["seats"]}
    return {"r": r, "n": range_notes(rng, rows, guard), "w": rows, "a": armor, "p": p, "b": b}


def longest(rows):
    """The longest range among weapons rows that do harm and fire on their own (not only on order, like the
    Patriot's assist missile; not anywhere), 0 without one."""
    return max((r[2] for r in rows if r[1] and r[2] and r[2] > 0 and not r[8]), default=0)


MAP_WIDE = 2000       # a weapon range from here up is a map-wide one (Chaos's 9001 and 99999): no example of range


def examples(cards, n=3):
    """Ranges explained's real examples: {"range", "sight", "reveal": [[card index, value]]}, the n highest, one card
    per name (the same unit under several generals counts once), ties by name; map-wide weapons (MAP_WIDE) left
    out of "range"."""
    pick = {"range": lambda w: longest(w["w"]) if longest(w["w"]) < MAP_WIDE else 0, "sight": lambda w: w["r"].get("s", 0),
            "reveal": lambda w: w["r"].get("v", 0)}
    out = {}
    for key, value in pick.items():
        ranked = sorted(((value(c["wiki"]), c["name"], i) for i, c in enumerate(cards)), key=lambda x: (-x[0], x[1]))
        got, seen = [], set()
        for v, name, i in ranked:
            if v > 0 and name not in seen and len(got) < n:
                seen.add(name)
                got.append([i, v])
        out[key] = got
    return out


# ---------------------------------------------------------------- the Excel sheet

SHEET_SLOTS = ("Primary", "Secondary", "Tertiary")
SHEET_WEAPON = ("range", "min range", "damage", "per second", "type", "ground/air")


def _number_or_text(text):
    """A page number text ("240", "5.5") as a number for sorting; "" or None as an empty cell."""
    if text in ("", None):
        return None
    try:
        x = float(text)
    except (TypeError, ValueError):
        return text
    return int(x) if x == int(x) else x


def sheet_rows(data):
    """(header, rows) of the Excel sheet: one row per card (see write_xlsx)."""
    words = list(dict.fromkeys(w for rows in data["armors"] for w, _pct in rows))
    order = {w: i for i, w in enumerate(ul.LABELS.values())}
    words.sort(key=lambda w: (order.get(w, len(order)), w))
    head = (["Name", "Build button", "Side", "Generals", "Kind", "Cost", "Build time (s)", "Power", "HP", "Speed",
             "Sight", "Reveals", "Detects stealth"]
            + [f"{slot} {k}" for slot in SHEET_SLOTS for k in SHEET_WEAPON] + [f"Armor {w} %" for w in words])
    out = []
    for c in data["cards"]:
        w, gens = c["wiki"], list(dict.fromkeys(g for g, _at in c["by"]))
        top = {("HP" if k == "HP each" else k): v for k, v in c["stats"]["top"]}
        row = [c["name"], c["alias"] or None,
               ", ".join(dict.fromkeys(data["generals"][g]["faction"] for g in gens)),
               ", ".join(data["generals"][g]["short"] for g in gens), c["kind"], c["cost"],
               _number_or_text(w["p"]["t"]), w["p"]["pw"], _number_or_text(top.get("HP")), w["b"].get("sp"),
               w["r"].get("s", 0), w["r"].get("v", 0), w["r"].get("d")]
        by_slot = {r[0]: r for r in w["w"]}
        for slot in SHEET_SLOTS:
            r = by_slot.get(slot)
            row += ([r[2], r[3] or None, _number_or_text(r[4]), _number_or_text(r[5]), r[6], r[1] or None]
                    if r else [None] * len(SHEET_WEAPON))
        armor = dict(map(tuple, data["armors"][w["a"]]))
        row += [armor.get(x) for x in words]
        out.append(row)
    return head, out


def write_xlsx(data, path):
    """Write the Excel sheet of every card to path (openpyxl): a frozen header row and name column, filters on, one
    row per card: name, build button, side, generals, kind, cost, build time, power, HP, speed, sight, reveals,
    detects stealth, then per weapon slot its range / min range / damage / per second / type / ground-air (-1 range =
    anywhere), then one column per damage type with the armor percent. Returns the number of card rows."""
    import openpyxl
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter
    head, rows = sheet_rows(data)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Units"
    ws.append(head)
    for row in rows:
        ws.append(row)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(head))}{len(rows) + 1}"
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["D"].width = 24
    wb.save(path)
    return len(rows)

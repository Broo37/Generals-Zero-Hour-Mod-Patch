"""Unit Lookup page: one offline HTML page of every Chaos v49 unit and building, for the phone. Type a name, see its
numbers (the Cameo Names tooltip lines), who builds it, its armor, Chaos's own Strong/Weak lines and which of your
general's units beat it. See docs/superpowers/specs/2026-12-03-unit-lookup-page-design.md.

Python works everything out (this module, on top of tools.cameo_names); the page only searches and shows.
"""
import collections
import re

from tools import cameo_names as cn

# ---------------------------------------------------------------- generals and who builds what

General = collections.namedtuple("General", "template side label short")   # PlayerTemplate name, Side, picker text
Build = collections.namedtuple("Build", "obj button builder")             # made object, its button, whose set has it

_BASE_SIDES = {"America": "USA", "China": "China", "GLA": "GLA"}


def short_name(side):
    """The usual short name of a general from its Side: "USA", "China", "GLA" for the three base sides, otherwise the
    Side without America/China/GLA and General, CamelCase split ("ChinaTankGeneral" -> "Tank",
    "AmericaSuperWeaponGeneral" -> "Super Weapon")."""
    if side in _BASE_SIDES:
        return _BASE_SIDES[side]
    rest = re.sub(r"General$", "", re.sub(r"^(America|China|GLA)", "", side))
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", rest)


def generals(chaos):
    """The playable generals (PlayerTemplates with PlayableSide = Yes) in INI order. Label: Chaos's own name for the
    general without a final " General", then the short name in brackets ("China Matryoshka-Tank (Tank)"); Chaos's
    joke names stay as written."""
    out = []
    for p in chaos.ini["PlayerTemplate"].values():
        d = dict(cn._fields(p["lines"]))
        if (d.get("PlayableSide") or "").split()[:1] != ["Yes"]:
            continue
        side = (d.get("Side") or "").split()[0]
        name = re.sub(r" General$", "", cn._clean(chaos.strings.get((d.get("DisplayName") or "").lower(), "")))
        out.append(General(p["name"], side, f"{name} ({short_name(side)})", short_name(side)))
    return out


def _command_sets(chaos, obj):
    """Every CommandSet an object can show: any field whose key starts with CommandSet, in its lines or its modules
    (CommandSetUpgrade), its own or else its parent's."""
    read = lambda lines: [v.split()[0] for k, v in cn._fields(lines) if k.startswith("CommandSet") and v.split()] or None
    return cn._own_or_parent(chaos, obj, read) or []


def _shown(chaos, d):
    """Whether a button has a name and a picture, as Cameo Names' collect needs (Chaos hides the others)."""
    return bool(cn._clean(chaos.strings.get(cn._label(chaos, d).lower(), ""))
                and chaos.ini["MappedImage"].get((d.get("ButtonImage") or "").lower()))


def buildable(chaos, general):
    """{made object's INI name: [Build]} of everything the general can build: from its StartingBuilding and
    StartingUnitN, every build button (Command UNIT_BUILD / DOZER_CONSTRUCT with an Object, a name and a picture) in
    the command sets of each object reached, repeated for what those make. The object's Side is not read (Chaos's
    Disgruntled Civilian says GLA, but only GLA Salvage builds it). Raises ValueError for a general without a
    StartingBuilding or a reached button whose Object is not in the INI."""
    OB, CB, CS = (chaos.ini[k] for k in ("Object", "CommandButton", "CommandSet"))
    fields = cn._fields(chaos.ini["PlayerTemplate"][general.template.lower()]["lines"])
    if not any(k == "StartingBuilding" and v.split() for k, v in fields):
        raise ValueError(f"{general.template}: no StartingBuilding")
    todo = [v.split()[0] for k, v in fields if re.fullmatch(r"StartingBuilding|StartingUnit\d+", k) and v.split()]
    seen, out = set(), {}
    while todo:
        obj = todo.pop(0)
        if obj.lower() in seen:
            continue
        seen.add(obj.lower())
        builder = OB[obj.lower()]["name"] if obj.lower() in OB else obj
        for set_name in _command_sets(chaos, obj):
            for _slot, button in cn._fields((CS.get(set_name.lower()) or {"lines": []})["lines"]):
                b = CB.get(button.split()[0].lower()) if button.split() else None
                d = dict(cn._fields(b["lines"])) if b else {}
                if d.get("Command") not in cn.BUILD or not (d.get("Object") or "").split() or not _shown(chaos, d):
                    continue
                made = OB.get(d["Object"].split()[0].lower())
                if not made:
                    raise ValueError(f"{b['name']}: its Object {d['Object']} is not in the INI")
                build = Build(made["name"], b["name"], builder)
                if build not in out.setdefault(made["name"], []):
                    out[made["name"]].append(build)
                todo.append(made["name"])
    return out


def _prerequisites(lines):
    """[(key, value)] of the Prerequisites block's Object / Science lines, or None without one."""
    out, inside = None, False
    for line in lines:
        s = line.strip()
        if not inside:
            if s.lower() == "prerequisites":
                inside, out = True, []
        elif s.lower() == "end":
            inside = False
        elif "=" in s:
            k, v = s.split("=", 1)
            out.append((k.strip(), v.split()))
    return out


def needs_text(chaos, obj):
    """What the object needs before it can be built, as shown: each Object line one requirement whose names are
    alternatives ("Palace or Command Truck"), each Science line the science's name; requirements joined with " + ";
    a name Chaos does not give is left out; None when nothing is left."""
    reqs = []
    for key, names in cn._own_or_parent(chaos, obj, _prerequisites) or []:
        if key == "Object":
            shown = [n for n in (cn._object_name(chaos, o) for o in names) if n]
        elif key == "Science":
            shown = [n for n in (cn._clean(chaos.strings.get(
                (cn._first(chaos.ini["Science"], s, "DisplayName") or "").lower(), "")) for s in names) if n]
        else:
            continue
        if shown:
            reqs.append(" or ".join(shown))
    return " + ".join(reqs) or None


# ---------------------------------------------------------------- armor and the ranking

# damage type -> the short word the card shows; a type some unit deals that is missing here stops the build
LABELS = {"EXPLOSION": "Explosive", "ARMOR_PIERCING": "AP", "SMALL_ARMS": "Guns", "GATTLING": "Gattling",
          "FLAME": "Flame", "POISON": "Poison", "COMANCHE_VULCAN": "Vulcan", "INFANTRY_MISSILE": "Missile",
          "SNIPER": "Sniper", "JET_MISSILES": "Jet missile", "PARTICLE_BEAM": "Beam", "LASER": "Laser",
          "AURORA_BOMB": "Aurora bomb", "MOLOTOV_COCKTAIL": "Molotov", "MELEE": "Melee", "RADIATION": "Radiation",
          "STEALTHJET_MISSILES": "Stealth missile", "MICROWAVE": "Microwave", "LAND_MINE": "Mine",
          "UNRESISTABLE": "Unresistable", "KILL_GARRISONED": "Garrison clear", "CRUSH": "Crush",
          "FALLING": "Falling"}

Attacker = collections.namedtuple("Attacker", "obj name cost hits")   # hits: {HIT_GROUND: [Hit], HIT_AIR: [Hit]}
Pick = collections.namedtuple("Pick", "obj name value cost")          # value: score rounded (per second or per trip)


def _as_built(chaos, obj):
    """The object the numbers come from: a build stub's first variation (the factory makes one of those), else obj."""
    variations = (cn._first(chaos.ini["Object"], obj, "BuildVariations") or "").split()
    return variations[0] if variations else obj


def _armor_name(lines):
    """The Armor of the ArmorSet without conditions (Conditions = None or none given), or None."""
    cur, found = None, None
    for line in lines:
        s = line.strip()
        if cur is None:
            if s.lower() == "armorset":
                cur = {}
        elif s.lower() == "end":
            if set((cur.get("conditions") or "None").upper().split()) <= {"NONE"} and cur.get("armor"):
                found = found or cur["armor"].split()[0]
            cur = None
        elif "=" in s:
            k, v = s.split("=", 1)
            cur[k.strip().lower()] = v.strip()
    return found


def armor_table(chaos, obj):
    """{damage type: coefficient} of the object's armor as built (2026-12-03 design): the ArmorSet without
    conditions, its own or else its parent's, a build stub's first variation's; "DEFAULT" kept as its own key; {}
    without armor."""
    name = cn._own_or_parent(chaos, _as_built(chaos, obj), _armor_name)
    block = chaos.ini["Armor"].get((name or "").lower())
    out = {}
    for k, v in cn._fields(block["lines"]) if block else ():
        w = v.split()
        if k == "Armor" and len(w) >= 2:
            try:
                out[w[0].upper()] = float(w[1].rstrip("%")) / 100
            except ValueError:
                continue
    return out


def coefficient(table, kind):
    """How much of a damage type gets through: the type's own line, else the armor's DEFAULT, else 100%."""
    return table.get(kind, table.get("DEFAULT", 1.0))


def target_class(chaos, obj):
    """HIT_AIR for an aircraft (KindOf AIRCRAFT), else HIT_GROUND: which of a unit's guns can hit it."""
    return cn.HIT_AIR if "AIRCRAFT" in (cn._first(chaos.ini["Object"], obj, "KindOf") or "").split() else cn.HIT_GROUND


def attacker(chaos, obj, name):
    """The object as a candidate for Your best: its name, cost (BuildCost) and hits on each target class (the
    tooltip's own numbers, cn.target_hits; a build stub's first variation's)."""
    built = _as_built(chaos, obj)
    cost = int(cn._number(cn._first(chaos.ini["Object"], obj, "BuildCost")) or 0)
    return Attacker(obj, name, cost, {t: cn.target_hits(chaos, built, t)[1] for _label, t in cn.TARGETS})


def rank(attackers, table, t):
    """(Your best, Hit and run) for a target with armor table on target class t, each a full sorted list of Pick.
    Score per attacker: damage per second x armor for every hit with a per second (crews: each member with its own
    damage type, added up); without one, damage in one trip x armor (jets that fly home, suicide units). Highest
    first, then cheaper, then name; a score that rounds to 0 is dropped."""
    lists = ([], [])
    for a in attackers:
        hits = a.hits.get(t, [])
        per_second = sum(h.per_second * h.count * coefficient(table, h.kind) for h in hits if h.per_second)
        per_trip = sum(h.per_trip * h.count * coefficient(table, h.kind) for h in hits if not h.per_second)
        score, which = (per_second, 0) if per_second > 0 else (per_trip, 1)
        if int(score + 0.5) > 0:
            lists[which].append((score, a))
    order = lambda lst: sorted(lst, key=lambda x: (-x[0], x[1].cost, x[1].name))
    return tuple([Pick(a.obj, a.name, int(s + 0.5), a.cost) for s, a in order(lst)] for lst in lists)


def label(kind):
    """The card's word for a damage type; ValueError for a type LABELS lacks (a Chaos update brought a new one)."""
    if kind not in LABELS:
        raise ValueError(f"damage type {kind} has no label in tools/unit_lookup.py LABELS")
    return LABELS[kind]


def armor_lines(table, dealt, crushable):
    """(Takes extra, Shrugs off) as [(label, percent)]: of the damage types some playable unit or defense deals
    (`dealt`, plus CRUSH when the unit can be run over), up to 3 above 100% highest first and up to 3 at or below 50%
    lowest first, ties by label. Both empty: the card says "Normal armor"."""
    kinds = set(dealt) | ({"CRUSH"} if crushable else set())
    rows = [(label(k), int(coefficient(table, k) * 100 + 0.5)) for k in sorted(kinds)]
    extra = sorted((r for r in rows if r[1] > 100), key=lambda r: (-r[1], r[0]))[:3]
    shrugs = sorted((r for r in rows if r[1] <= 50), key=lambda r: (r[1], r[0]))[:3]
    return extra, shrugs


def crushable(chaos, obj, top_crusher):
    """Whether something in the game can run the object over: its CrushableLevel (engine default 255, never;
    ThingTemplate.cpp) is below top_crusher, the highest CrusherLevel among what the playable generals build."""
    level = cn._number(cn._first(chaos.ini["Object"], _as_built(chaos, obj), "CrushableLevel"))
    return (255 if level is None else level) < top_crusher

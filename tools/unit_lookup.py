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

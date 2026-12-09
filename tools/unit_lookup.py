"""Unit Lookup page: one offline HTML page of every Chaos v49 unit and building, for the phone. Type a name, see its
numbers (the Cameo Names tooltip lines), who builds it, its armor, Chaos's own Strong/Weak lines and which of your
general's units beat it. See docs/superpowers/specs/2026-12-03-unit-lookup-page-design.md.

Python works everything out (this module, on top of tools.cameo_names); the page only searches and shows.
"""
import base64
import collections
import io
import json
import os
import re

from PIL import Image

from tools import cameo_names as cn
from tools import game_logos as gl
from tools import unit_wiki as uw

# ---------------------------------------------------------------- generals and who builds what

General = collections.namedtuple("General", "template side label short")   # PlayerTemplate name, Side, picker text
Build = collections.namedtuple("Build", "obj button builder")             # made object, its button, whose set has it

_BASE_SIDES = gl.BASE_SIDES


def short_name(side):
    """The usual short name of a general from its Side: "USA", "China", "GLA" for the three base sides, otherwise the
    Side without America/China/GLA and General, CamelCase split ("ChinaTankGeneral" -> "Tank",
    "AmericaSuperWeaponGeneral" -> "Super Weapon")."""
    if side in _BASE_SIDES:
        return _BASE_SIDES[side]
    rest = re.sub(r"General$", "", re.sub(r"^(America|China|GLA)", "", side))
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", rest)


def faction(side):
    """The side family of a general's Side, "USA", "China" or "GLA" (the card's "USA vehicle" line); ValueError for
    any other Side."""
    for prefix, name in _BASE_SIDES.items():
        if side.startswith(prefix):
            return name
    raise ValueError(f"side {side} is not USA, China or GLA")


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


def starts(chaos, general):
    """The objects a general starts with: its StartingBuilding and StartingUnitN (ValueError without a
    StartingBuilding)."""
    fields = cn._fields(chaos.ini["PlayerTemplate"][general.template.lower()]["lines"])
    if not any(k == "StartingBuilding" and v.split() for k, v in fields):
        raise ValueError(f"{general.template}: no StartingBuilding")
    return [v.split()[0] for k, v in fields if re.fullmatch(r"StartingBuilding|StartingUnit\d+", k) and v.split()]


def _build_buttons(chaos, obj):
    """[(button block, its fields)] of the build buttons (Command UNIT_BUILD / DOZER_CONSTRUCT with an Object) in the
    object's command sets, shown or not."""
    CB, CS = chaos.ini["CommandButton"], chaos.ini["CommandSet"]
    out = []
    for set_name in _command_sets(chaos, obj):
        for _slot, button in cn._fields((CS.get(set_name.lower()) or {"lines": []})["lines"]):
            b = CB.get(button.split()[0].lower()) if button.split() else None
            d = dict(cn._fields(b["lines"])) if b else {}
            if d.get("Command") in cn.BUILD and (d.get("Object") or "").split():
                out.append((b, d))
    return out


def buildable(chaos, general):
    """{made object's INI name: [Build]} of everything the general can build: from its StartingBuilding and
    StartingUnitN, every build button (Command UNIT_BUILD / DOZER_CONSTRUCT with an Object, a name and a picture) in
    the command sets of each object reached, repeated for what those make. The object's Side is not read (Chaos's
    Disgruntled Civilian says GLA, but only GLA Salvage builds it). Raises ValueError for a general without a
    StartingBuilding or a reached button whose Object is not in the INI."""
    OB = chaos.ini["Object"]
    todo, seen, out = starts(chaos, general), set(), {}
    while todo:
        obj = todo.pop(0)
        if obj.lower() in seen:
            continue
        seen.add(obj.lower())
        builder = OB[obj.lower()]["name"] if obj.lower() in OB else obj
        for b, d in _build_buttons(chaos, obj):
            if _shown(chaos, d):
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


def needs(chaos, obj):
    """What the object needs before it can be built, as shown: one list per requirement (all are needed), each
    holding its alternatives (any one will do): an Object line's names ["Palace", "Command Truck"], a Science line's
    science name; a name Chaos does not give is left out; [] when nothing is left. The card shows a pill each."""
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
            reqs.append(shown)
    return reqs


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


def shot_at(chaos, obj):
    """The object a player actually shoots: a mob holder's or unattackable spawner's first spawned unit (Chaos's
    Angry Mobs are immortal holders of the mob members: KindOf MOB_NEXUS, the base one also UNATTACKABLE, plus
    SpawnTemplateName), else obj."""
    OB = chaos.ini["Object"]
    if {"MOB_NEXUS", "UNATTACKABLE"} & set((cn._first(OB, obj, "KindOf") or "").split()):
        spawn = (cn._first(OB, obj, "SpawnTemplateName") or "").split()
        if spawn and spawn[0].lower() in OB:
            return spawn[0]
    return obj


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
    (`dealt`: a set, or {type: how many units deal it}; CRUSH counts only when the unit can be run over), up to 3 above
    100% highest first and up to 3 at or below 50% lowest first. Equal percents: the type more units deal first (a
    type one unit deals would otherwise crowd out the common ones), then by label. Both empty: "Normal armor"."""
    counts = collections.Counter(dealt)
    crush = counts.pop("CRUSH", 0)
    if crushable:
        counts["CRUSH"] = max(crush, 1)
    rows = [(label(k), int(coefficient(table, k) * 100 + 0.5), counts[k]) for k in sorted(counts)]
    extra = sorted((r for r in rows if r[1] > 100), key=lambda r: (-r[1], -r[2], r[0]))[:3]
    shrugs = sorted((r for r in rows if r[1] <= 50), key=lambda r: (r[1], -r[2], r[0]))[:3]
    return [r[:2] for r in extra], [r[:2] for r in shrugs]


def crushable(chaos, obj, top_crusher):
    """Whether something in the game can run the object over: its CrushableLevel (engine default 255, never;
    ThingTemplate.cpp) is below top_crusher, the highest CrusherLevel among what the playable generals build."""
    level = cn._number(cn._first(chaos.ini["Object"], _as_built(chaos, obj), "CrushableLevel"))
    return (255 if level is None else level) < top_crusher


# ---------------------------------------------------------------- cards and the page

_SAYS = re.compile(r"(?i)^(strong|weak)\s+vs\b")
PAGE_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "unit_lookup_page.html")
DATA_MARKER = "/*DATA*/"
FONT_MARKER = "/*FONT*/"
# Rajdhani Bold (OFL, no reserved name) cut to Latin-1 + dashes, quotes, ellipsis and minus, as WOFF, so the page
# carries 11 KB instead of 400 KB: python -m fontTools.subset tools/fonts/Rajdhani-Bold.ttf --flavor=woff
#   --unicodes="U+0020-007E,U+00A0-00FF,U+2013-2014,U+2018-201D,U+2026,U+2212" --layout-features="kern,liga"
#   --no-hinting --desubroutinize --output-file=tools/fonts/Rajdhani-Bold-latin.woff
FONT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Rajdhani-Bold-latin.woff")
BEST, TRIPS, DEFENSES = 5, 3, 3          # rows shown: Your best, Hit and run, Your defenses


def _rows(picks, n):
    """The first n rows of a ranked list; a row alike in name, value and cost to one above it is left out (two
    objects that look the same on the page would only take a second place)."""
    out, seen = [], set()
    for p in picks:
        if (p.name, p.value, p.cost) not in seen and len(out) < n:
            seen.add((p.name, p.value, p.cost))
            out.append(p)
    return out


def chaos_says(text):
    """Chaos's own Strong vs / Weak vs lines of one Generals.str tooltip text (lines split at its \\n codes), as
    written."""
    return [s for s in (part.strip() for part in text.split("\\n")) if _SAYS.match(s)]


_TOP = re.compile(r"(HP|Speed|Power|Build) (\S+)")
_GUN = re.compile(r"(Ground \+ Air|Ground|Air): (.*)")
_NUM = r"\d+(?:\.\d+)?"
_PART = re.compile(rf"({_NUM})(?: \[({_NUM})/s\])?(?: \xd7(\d+))?")


def _parts(line, text):
    """[[damage, per second, count]] of a Dmg value ("40 [32/s] \xd73 + 25"), "" for what it lacks."""
    out = []
    for part in text.split(" + "):
        m = _PART.fullmatch(part)
        if not m:
            raise ValueError(f"numbers line {line!r}: damage {part!r} has another shape")
        out.append([m.group(1), m.group(2) or "", m.group(3) or ""])
    return out


def stats(lines):
    """The tooltip's numbers lines (cn.numbers_lines) split into the card's boxes, every value as the tooltip shows
    it: {"top": [[field, value]] of the HP . Speed . Power . Build line, "guns": [[target, range, [[damage, per
    second, count]]]] one per target line ("Ground", "Air", "Ground + Air"; a Dmg pushed onto a line of its own joins
    the target line above), "inside": the soldiers it comes with or ""}. ValueError for a line of any other shape
    (Cameo Names changed its lines: fix this rather than show a guess)."""
    top, guns, inside = [], [], ""
    for line in lines:
        gun = _GUN.fullmatch(line)
        if line.startswith("Inside: "):
            inside = line[len("Inside: "):]
        elif gun:
            reach, dmg = "", []
            for field in gun.group(2).split(cn.DOT):
                if re.fullmatch(rf"Range {_NUM}", field):
                    reach = field[len("Range "):]
                elif field.startswith("Dmg "):
                    dmg = _parts(line, field[len("Dmg "):])
                else:
                    raise ValueError(f"numbers line {line!r}: {field!r} is not Range or Dmg")
            guns.append([gun.group(1), reach, dmg])
        elif line.startswith("Dmg ") and guns and not guns[-1][2]:
            guns[-1][2] = _parts(line, line[len("Dmg "):])
        else:
            for field in line.split(cn.DOT):
                m = _TOP.fullmatch(field)
                if not m:
                    raise ValueError(f"numbers line {line!r}: {field!r} is not HP, Speed, Power or Build")
                top.append([m.group(1), m.group(2)])
    return {"top": top, "guns": guns, "inside": inside}


def card_stats(chaos, obj, target):
    """The card's boxes, stats() of the object's tooltip lines; for an object fought through another (`target`, a
    mob holder's member: shot_at), HP and Speed are the member's, HP named "HP each" (the holder's own HP 99999 is
    never hit). The guns stay the whole mob's."""
    out = stats(cn.numbers_lines(chaos, obj))
    if target != obj:
        member = dict(stats(cn.numbers_lines(chaos, target))["top"])
        out["top"] = [["HP each" if k == "HP" else k, member.get(k, v)] if k in ("HP", "Speed") else [k, v]
                      for k, v in out["top"]]
    return out


# HD badges and crests as lossy WebP (quality 80): 31 KB for the 15 badges and 3 crests against 98 KB lossless, and
# no visible difference at 2x zoom (checked 2026-12-05); the old 24x22 badges needed lossless, these do not
BADGE_LOSSLESS = False


def picture_uri(image, lossless=False):
    """A picture as the page's data address (WebP, quality 80: about 3 KB for a 120x96 button picture; lossless when
    asked; transparency kept)."""
    buf = io.BytesIO()
    if lossless:
        image.save(buf, "WEBP", lossless=True)
    else:
        image.save(buf, "WEBP", quality=80)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def build_data(chaos, tooltips=None, guard=None):
    """The page's data, ready for JSON: "generals" (side, label, short, faction, badge = the index of its lobby
    badge in HD, 96x88, in "pics", or None), "sides" ({"USA"/"China"/"GLA": the side's crest, 96 px tall, else its base
    general's badge}), "lists" (shared pick lists, each
    pick [name, value, cost, the index of its own card]), "pics" (button pictures as data addresses, each once),
    "cards" (one per object some general builds: id, name (the unit's own, as the game shows it on the unit), alias
    (its build button's name when that differs, else ""), kind, by = [[general index, building names]], cost, needs,
    pic = its button picture's index, stats = the tooltip's numbers lines split into boxes, extra / shrugs = armor
    lines, says = Chaos's lines, best = per general [Your best, Hit and run, Your defenses] list indexes) and
    "counts". Unit Wiki (2026-12-09): each card's "wiki" (uw.card_wiki), "armors" (the full armor tables, shared),
    "ranges" (Ranges explained's examples, uw.examples) and "guard" (AIData's GuardOuterModifierHuman). `tooltips`:
    {label lower-case: text} of Chaos's original Generals.str (read from Chaos when None); `guard`: the AIData factor
    (read from Chaos when None)."""
    if tooltips is None:
        tooltips = cn.str_entries(chaos.generals_str().decode("latin-1"))
    if guard is None:
        guard = uw.guard_factor(chaos)
    OB, CB = chaos.ini["Object"], chaos.ini["CommandButton"]
    gens = generals(chaos)
    made = [buildable(chaos, g) for g in gens]
    first = {}                                   # object -> the first button reaching it (its name on the card)
    for m in made:
        for obj, builds in m.items():
            first.setdefault(obj, builds[0])
    fields = {obj: dict(cn._fields(CB[b.button.lower()]["lines"])) for obj, b in first.items()}
    buttons = {obj: cn._clean(chaos.strings.get(cn._label(chaos, d).lower(), "")) for obj, d in fields.items()}
    # the name the game shows on the unit itself (what the player sees on an enemy), else the button's; the button's
    # name is kept as an alias when it differs (Chaos's "Angry Man" button builds the "Disgruntled Civilian")
    names = {obj: cn._object_name(chaos, obj) or buttons[obj] for obj in first}
    # a pick is something to find on your own build bar, so it carries the button's name ("Advanced Biplane", not a
    # second "Biplane")
    attackers = {obj: attacker(chaos, obj, buttons[obj] or names[obj]) for obj in first}
    crushers = [cn._number(cn._first(OB, _as_built(chaos, o), "CrusherLevel")) or 0 for o in first]
    top_crusher = max(crushers, default=0)
    dealt = collections.Counter(k for a in attackers.values()     # {damage type: how many objects deal it}
                                for k in {h.kind for hits in a.hits.values() for h in hits})
    dealt["CRUSH"] = sum(1 for level in crushers if level > 0)
    pools = [([attackers[o] for o in m if chaos.kind(o) != "Building"],
              [attackers[o] for o in m if chaos.kind(o) == "Building"]) for m in made]
    lists, list_ids, rankings = [], {}, {}
    index = {obj: i for i, obj in enumerate(first)}               # card order is `first`'s order
    pics, pic_ids, pic_of = [], {}, {}                             # pictures once each; by MappedImage name

    def pic_of_uri(uri):
        if uri not in pic_ids:
            pic_ids[uri] = len(pics)
            pics.append(uri)
        return pic_ids[uri]

    def pic(d):
        image = (d.get("ButtonImage") or "").split()[0].lower()
        if image not in pic_of:
            md = dict(cn._fields(chaos.ini["MappedImage"][image]["lines"]))
            pic_of[image] = pic_of_uri(picture_uri(chaos.picture(md)))
        return pic_of[image]

    def button_pic(image):                         # an upgrade's or ability's button picture: None when it has none
        key = (image or "").lower()
        if key not in chaos.ini["MappedImage"]:    # no ButtonImage, or one Chaos has no MappedImage for: the game
            return None                            # draws an empty button
        return pic({"ButtonImage": key})

    # the generals' badges in HD (game_logos: redrawn at 8x), shrunk to 4x: sharp at 1.25em on a 3x phone screen
    badges = []
    for g in gens:
        hd = gl.hd_badge(chaos, g)
        badges.append(None if hd is None else pic_of_uri(picture_uri(
            hd.resize((hd.width // 2, hd.height // 2), Image.LANCZOS), BADGE_LOSSLESS)))
    sides = {}                                     # a side's pill: its crest, else its base general's badge
    for family in dict.fromkeys(faction(g.side) for g in gens):
        crest = gl.side_logo(chaos, family)
        if crest is not None:
            sides[family] = pic_of_uri(picture_uri(
                crest.resize((max(1, round(crest.width * 96 / crest.height)), 96), Image.LANCZOS), BADGE_LOSSLESS))
            continue
        base = next((b for g, b in zip(gens, badges)
                     if g.side in _BASE_SIDES and faction(g.side) == family and b is not None), None)
        if base is not None:
            sides[family] = base

    def list_id(picks):
        key = tuple((p.name, p.value, p.cost, index[p.obj]) for p in picks)
        if key not in list_ids:
            list_ids[key] = len(lists)
            lists.append([list(k) for k in key])
        return list_ids[key]

    armors, armor_ids = [], {}

    def armor_id(rows):
        key = tuple(map(tuple, rows))
        if key not in armor_ids:
            armor_ids[key] = len(armors)
            armors.append([list(r) for r in rows])
        return armor_ids[key]

    cards = []
    for obj in first:
        target = shot_at(chaos, obj)
        table, t = armor_table(chaos, target), target_class(chaos, target)
        key = (tuple(sorted(table.items())), t)
        if key not in rankings:                  # cards with the same armor and class share their lists
            rankings[key] = []
            for units, defenses in pools:
                best, trips = rank(units, table, t)
                rankings[key].append([list_id(_rows(best, BEST)), list_id(_rows(trips, TRIPS)),
                                      list_id(_rows(rank(defenses, table, t)[0], DEFENSES))])
        crush = crushable(chaos, target, top_crusher)
        extra, shrugs = armor_lines(table, dealt, crush)
        by = []
        for i, m in enumerate(made):
            if obj in m:
                at = []
                for b in m[obj]:
                    name = cn._object_name(chaos, b.builder)
                    if name and name not in at:
                        at.append(name)
                by.append([i, at])                    # each building apart: the card shows one pill each
        alias = buttons[obj] if buttons[obj].lower() != names[obj].lower() else ""
        cards.append({"id": obj, "name": names[obj], "alias": alias, "kind": chaos.kind(obj), "by": by,
                      "cost": attackers[obj].cost, "needs": needs(chaos, obj), "pic": pic(fields[obj]),
                      "stats": card_stats(chaos, obj, target),
                      "extra": [list(r) for r in extra], "shrugs": [list(r) for r in shrugs],
                      "says": chaos_says(tooltips.get((fields[obj].get("DescriptLabel") or "").lower(), "")),
                      "best": rankings[key],
                      "wiki": uw.card_wiki(chaos, obj, index, [b.builder for m in made for b in m.get(obj, [])],
                                           armor_id([] if uw.armor_varies(chaos, target)
                                                    else uw.armor_rows(table, dealt, crush)),
                                           guard, top_crusher, target, button_pic)})
    reached = set(first) | {o for g in gens for o in starts(chaos, g)}
    hidden = {b["name"] for o in reached for b, d in _build_buttons(chaos, o) if not _shown(chaos, d)}
    return {"generals": [{"side": g.side, "label": g.label, "short": g.short, "faction": faction(g.side),
                          "badge": badges[i]} for i, g in enumerate(gens)],
            "sides": sides,
            "lists": lists, "pics": pics, "cards": cards,
            "armors": armors, "ranges": uw.examples(cards), "guard": guard,
            "counts": {"generals": len(gens), "cards": len(cards), "hidden": len(hidden)}}


def page_html(data):
    """The whole page: the template with the number font inside its @font-face and the data as JSON inside its data
    block; every "</" is written "<\\/" so no text can end the block early."""
    with open(PAGE_TEMPLATE, encoding="utf-8") as f:
        template = f.read()
    for marker in (DATA_MARKER, FONT_MARKER):
        if template.count(marker) != 1:
            raise ValueError(f"{PAGE_TEMPLATE}: expected one {marker} marker")
    with open(FONT_FILE, "rb") as f:
        font = base64.b64encode(f.read()).decode("ascii")
    return (template.replace(FONT_MARKER, font)
            .replace(DATA_MARKER, json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/")))

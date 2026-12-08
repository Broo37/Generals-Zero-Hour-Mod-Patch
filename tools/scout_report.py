"""Scout Report, part 2: what a campaign mission's enemy has at the start, worked out from the map (tools.scout_mission)
and Chaos v49's own numbers (tools.cameo_names): the enemy split into groups numbered closest to the player's start
first, each group's defenses with their reach, the hidden traps, the reinforcements and routes the mission script
uses, which of the player's units shoot farther than each defense, and the note text for Obsidian. Read only. See
docs/superpowers/specs/2026-12-04-scout-report-design.md.
"""
import collections
import math
import re

from tools import cameo_names as cn
from tools import mapfile
from tools import unit_lookup as ul
from tools.scout_mission import distance

GRID = 8                    # the picture's grid: 8 columns A-H, 8 rows 1-8 (row 1 at the top, north)
GROUP_LINK = 220.0          # world units: two enemy objects this close are in the same group
GROUP_RADIUS = 300.0        # a group wider than this from its middle is cut in two (about half a screen across)
START_LINK = 300.0          # the player's start: the biggest bunch of the player's objects at this spacing
NEAR = 250.0                # closer than this to the start reads "at your start"
MIN_GROUP = 3               # a bunch of fewer loose units gets no number
TRAP_WEIGHT = 300.0         # a trap's share of a group's strength (traps have no HP worth counting)
DOTS = 5                    # strength shown as up to 5 dots
MIN_BUILDING_RANGE = 20.0   # a building weapon shorter than this is a self-destruct or a stand-in, not a gun

# category, its label in the counts table, in legend order
CATEGORIES = (("superweapon", "Superweapons"), ("defense", "Defenses"), ("trap", "Hidden traps"),
              ("vehicle", "Tanks and vehicles"), ("aircraft", "Aircraft"), ("infantry", "Infantry"),
              ("building", "Other buildings"), ("other", "Other"))
_ORDER = {c: i for i, (c, _l) in enumerate(CATEGORIES)}

Info = collections.namedtuple("Info", "template name category ground air hidden disguised hp")
Group = collections.namedtuple("Group", "number things center radius cell direction strength")
SpawnPoint = collections.namedtuple("SpawnPoint", "at x y cell direction times units difficulties")
RouteInfo = collections.namedtuple("RouteInfo", "label loop start end cells near_you")


# ---------------------------------------------------------------- what each object is

def _stealth(lines):
    """"hidden" (a StealthUpdate that starts stealthed: InnateStealth not No, the engine's default being Yes),
    "disguised" (DisguisesAsTeam = Yes, the Bomb Truck), "" (stealth only after an upgrade) or None (no
    StealthUpdate in these lines)."""
    inside, fields = False, {}
    for line in lines:
        s = line.strip()
        if not inside:
            if re.match(r"(?i)^Behavior\s*=\s*StealthUpdate\b", s):
                inside, fields = True, {}
        elif s.lower() == "end":
            first = lambda k, d: ((fields.get(k) or d).split() or [d])[0].lower()
            if first("disguisesasteam", "no") == "yes":
                return "disguised"
            return "hidden" if first("innatestealth", "yes") != "no" else ""
        elif "=" in s:
            k, v = s.split("=", 1)
            fields[k.strip().lower()] = v.strip()
    return None


class Catalog:
    """Info per template, read once from Chaos."""

    def __init__(self, chaos):
        self.chaos = chaos
        self._cache = {}

    def get(self, template):
        key = template.lower()
        if key not in self._cache:
            self._cache[key] = self._read(template)
        return self._cache[key]

    def _read(self, template):
        chaos = self.chaos
        OB = chaos.ini["Object"]
        if key_missing(OB, template):
            return Info(template, template, "other", None, None, False, False, None)
        built = ul._as_built(chaos, template)
        ranges = {}
        for _label, t in cn.TARGETS:
            rng, hits = cn.target_hits(chaos, built, t)
            if not hits:                                  # a mob holder: its spawned members carry the guns
                rng, hits = cn.target_hits(chaos, ul.shot_at(chaos, built), t)
            ranges[t] = rng if hits else None
        ko = set((cn._first(OB, built, "KindOf") or "").split()) | set((cn._first(OB, template, "KindOf") or "")
                                                                       .split())
        if "STRUCTURE" in ko:            # a building's tiny "weapon" (a bunker's self-destruct) is no gun
            ranges = {t: (r if r is not None and r >= MIN_BUILDING_RANGE else None) for t, r in ranges.items()}
        armed = ranges[cn.HIT_GROUND] is not None or ranges[cn.HIT_AIR] is not None
        if ko & {"DEMOTRAP", "MINE", "BOOBY_TRAP"}:
            cat = "trap"
        elif "FS_SUPERWEAPON" in ko:
            cat = "superweapon"
        elif "STRUCTURE" in ko:          # base defenses and tech ones (Missile Artillery Platform); not a GLA Power
            cat = "defense" if armed and ko & {"FS_BASE_DEFENSE", "TECH_BASE_DEFENSE"} else "building"   # Plant's gag
        elif "AIRCRAFT" in ko:
            cat = "aircraft"
        elif "INFANTRY" in ko:
            cat = "infantry"
        elif "VEHICLE" in ko:
            cat = "vehicle"
        else:
            cat = "other"
        stealth = cn._own_or_parent(chaos, built, _stealth) or ""
        name = cn._object_name(chaos, template) or cn._object_name(chaos, built)
        if not name and "MOB_NEXUS" in ko:               # an Angry Mob holder: named after its members
            member = cn._object_name(chaos, ul.shot_at(chaos, built))
            name = f"Angry Mob ({member})" if member else "Angry Mob"
        name = name or template
        hp = cn._number(cn._first(OB, built, "MaxHealth"))
        return Info(template, name, cat, ranges[cn.HIT_GROUND], ranges[cn.HIT_AIR], stealth == "hidden",
                    stealth == "disguised", hp)


def key_missing(blocks, name):
    return (name or "").lower() not in blocks


# ---------------------------------------------------------------- where things are

def cell(x, y, size, n=GRID):
    """Grid cell of a world point on the picture: column letter from the west, row number from the north ("C3")."""
    w, h = size
    col = min(n - 1, max(0, int(x / w * n)))
    row = min(n - 1, max(0, int((h - y) / h * n)))
    return f"{chr(ord('A') + col)}{row + 1}"


_COMPASS = ("east", "north-east", "north", "north-west", "west", "south-west", "south", "south-east")


def direction(start, point, near=NEAR):
    """Where a point lies from the start, as one of 8 compass words; "at your start" when closer than near."""
    dx, dy = point[0] - start[0], point[1] - start[1]
    if math.hypot(dx, dy) < near:
        return "at your start"
    return _COMPASS[int(((math.degrees(math.atan2(dy, dx)) + 22.5) % 360) // 45)]


def clusters(things, link):
    """Single-link groups: two things closer than link share a group. Lists of things, in input order inside a group,
    groups ordered by their first thing."""
    parent = list(range(len(things)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    cell_of = collections.defaultdict(list)          # a coarse grid so only near pairs are compared
    for i, t in enumerate(things):
        cell_of[(int(t.x // link), int(t.y // link))].append(i)
    for (cx, cy), members in cell_of.items():
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in cell_of.get((cx + dx, cy + dy), ()):
                    for i in members:
                        if i < j and math.hypot(things[i].x - things[j].x, things[i].y - things[j].y) < link:
                            parent[root(j)] = root(i)
    out = collections.OrderedDict()
    for i, t in enumerate(things):
        out.setdefault(root(i), []).append(t)
    return list(out.values())


def centroid(things):
    return (sum(t.x for t in things) / len(things), sum(t.y for t in things) / len(things))


ONE_DIFFICULTY = ("EASY", "NORM", "MEDIUM", "HARD", "BRUTAL")   # waypoint names for one difficulty


def start_point(mission):
    """(x, y, guessed): the Player_1_Start waypoint when the map has one (where Generals Challenge and skirmish start
    you); else the middle of the biggest bunch of the player's placed objects on the map, film units (CINE_...) and
    crates left out (GLA12 Stealth's only placed things are an off-map Command Center and Black Market and a crate);
    without any, the first waypoint whose name has "start" in it, one named for a single difficulty only when there
    is no other (GLA12's EASY_Starting_Bonus_Team is Easy's extra team), else the middle of the map (guessed = True
    for those two)."""
    for w in mission.waypoints.values():
        if w.name.lower() == "player_1_start":
            return w.x, w.y, False
    width, height = mission.size
    placed = [t for t in mission.player_things() if 0 <= t.x <= width and 0 <= t.y <= height
              and "crate" not in t.template.lower()]
    mine = [t for t in placed if not t.template.upper().startswith("CINE")] \
        or placed                                    # an intro parade (CINE_ film units) is not the base
    if mine:
        biggest = max(clusters(mine, START_LINK), key=len)
        x, y = centroid(biggest)
        return x, y, False
    starts = [w for w in mission.waypoints.values() if "start" in w.name.lower()]
    for w in [w for w in starts if not w.name.upper().startswith(ONE_DIFFICULTY)] + starts:
        return w.x, w.y, True
    return mission.size[0] / 2, mission.size[1] / 2, True


# ---------------------------------------------------------------- the enemy, grouped

def weight(info):
    """A thing's share of its group's strength: an armed thing's HP, a trap TRAP_WEIGHT, else 0."""
    if info.category == "trap":
        return TRAP_WEIGHT
    if info.ground is not None or info.air is not None:
        return info.hp or 0.0
    return 0.0


def numbered(group, catalog):
    """Whether a bunch gets a number: MIN_GROUP things or more, or any building, defense or superweapon."""
    return len(group) >= MIN_GROUP or any(catalog.get(t.template).category in ("defense", "building", "superweapon")
                                          for t in group)


def traps(mission, catalog):
    """[Thing] of the enemy's hidden traps (they get their own marks and list, not a group)."""
    return [t for t in mission.enemy_things() if catalog.get(t.template).category == "trap"]


def split(things, rmax=GROUP_RADIUS):
    """A bunch cut into parts no wider than rmax from their middle: two-means (seeded by the thing farthest from the
    middle and the thing farthest from that), again on each part, until every part fits. Order kept inside parts."""
    c = centroid(things)
    if len(things) < 2 or max(distance(c, (t.x, t.y)) for t in things) <= rmax:
        return [things]
    a = max(things, key=lambda t: distance(c, (t.x, t.y)))
    b = max(things, key=lambda t: distance((a.x, a.y), (t.x, t.y)))
    ca, cb = (a.x, a.y), (b.x, b.y)
    side = []
    for _ in range(20):
        side = [distance(ca, (t.x, t.y)) <= distance(cb, (t.x, t.y)) for t in things]
        part_a = [t for t, s in zip(things, side) if s]
        part_b = [t for t, s in zip(things, side) if not s]
        if not part_a or not part_b:
            return [things]
        na, nb = centroid(part_a), centroid(part_b)
        if (na, nb) == (ca, cb):
            break
        ca, cb = na, nb
    part_a = [t for t, s in zip(things, side) if s]
    part_b = [t for t, s in zip(things, side) if not s]
    return split(part_a, rmax) + split(part_b, rmax)


def enemy_groups(mission, catalog, start):
    """([Group] numbered 1.. by distance from start, closest first; [Thing] of the loose units left over). Traps are
    left out (see traps). Bunches wider than GROUP_RADIUS are cut (split). Strength: 1-DOTS dots, the group's weight
    against the heaviest group's, 0 for a group with nothing armed."""
    things = [t for t in mission.enemy_things() if catalog.get(t.template).category not in ("other", "trap")]
    bunches = [part for b in clusters(things, GROUP_LINK) for part in split(b)]
    kept = [b for b in bunches if numbered(b, catalog)]
    loose = [t for b in bunches if not numbered(b, catalog) for t in b]
    kept.sort(key=lambda b: distance(start, centroid(b)))
    weights = [sum(weight(catalog.get(t.template)) for t in b) for b in kept]
    top = max(weights, default=0.0) or 1.0
    out = []
    for i, (b, w) in enumerate(zip(kept, weights)):
        c = centroid(b)
        radius = max(distance(c, (t.x, t.y)) for t in b)
        dots = 0 if w <= 0 else max(1, min(DOTS, int(math.ceil(DOTS * w / top))))
        out.append(Group(i + 1, b, c, radius, cell(c[0], c[1], mission.size), direction(start, c), dots))
    return out, loose


def _merge(a, b):
    """One Info for two templates the player sees as the same thing: the longer ranges, hidden or disguised if
    either is."""
    longest = lambda x, y: y if x is None else x if y is None else max(x, y)
    return a._replace(ground=longest(a.ground, b.ground), air=longest(a.air, b.air), hidden=a.hidden or b.hidden,
                      disguised=a.disguised or b.disguised, hp=longest(a.hp, b.hp))


def rows(things, catalog):
    """[(Info, count)] of things by what the player sees: templates alike in name and category share a row (Chaos's
    Technical chassis, the Scrap Car and its suicide twin; see _merge); by category order then most first then
    name."""
    merged = collections.OrderedDict()
    for t in things:
        i = catalog.get(t.template)
        key = (i.name, i.category)
        if key in merged:
            merged[key] = [_merge(merged[key][0], i), merged[key][1] + 1]
        else:
            merged[key] = [i, 1]
    return sorted(((i, n) for i, n in merged.values()), key=lambda r: (_ORDER[r[0].category], -r[1], r[0].name))


def hits_text(info):
    g, a = info.ground is not None, info.air is not None
    return "Ground + Air" if g and a else "Ground" if g else "Air" if a else "—"


def range_text(info):
    """"225 / 400" (ground / air), "225" or "— / 400" for one of them, "" for none."""
    g = None if info.ground is None else str(int(info.ground + 0.5))
    a = None if info.air is None else str(int(info.air + 0.5))
    if g and a:
        return f"{g} / {a}"
    return g or (f"— / {a}" if a else "")


def note_text(info):
    return "hidden" if info.hidden else "disguised" if info.disguised else ""


# ---------------------------------------------------------------- the player's side of it

def player_units(chaos, catalog, general_template):
    """[(name, ground range)] of the player's general's ground units (vehicles and infantry it can build) that hit
    ground, longest first; one row per name (its longest)."""
    made = _buildable(chaos, general_template)
    best = {}
    for obj in made:
        if chaos.kind(obj) not in ("Vehicle", "Infantry"):
            continue
        i = catalog.get(obj)
        if i.ground is not None:
            best[i.name] = max(best.get(i.name, 0.0), i.ground)
    return sorted(best.items(), key=lambda kv: (-kv[1], kv[0]))


def _buildable(chaos, general_template):
    for g in ul.generals(chaos):
        if g.template.lower() == (general_template or "").lower():
            return ul.buildable(chaos, g)
    return {}


def outrangers(units, reach, n=3):
    """The first n of units (name, range) that shoot farther than reach."""
    return [(name, rng) for name, rng in units if rng > reach][:n]


def counters(chaos, catalog, general_template, templates, n=3):
    """{template: [(name, damage per second)]}: the player's n best units against each template's armor (the Unit
    Lookup page's Your best ranking: damage per second x armor), from what the general can build; aircraft are left
    out against something that hits aircraft."""
    made = _buildable(chaos, general_template)
    units = [o for o in made if chaos.kind(o) != "Building"]
    out = {}
    for tpl in templates:
        if key_missing(chaos.ini["Object"], tpl):
            continue
        shoots_air = catalog.get(tpl).air is not None
        attackers = [ul.attacker(chaos, o, catalog.get(o).name) for o in units
                     if not (shoots_air and chaos.kind(o) == "Aircraft")]
        target = ul.shot_at(chaos, ul._as_built(chaos, tpl))
        best, _trips = ul.rank(attackers, ul.armor_table(chaos, target), ul.target_class(chaos, target))
        out[tpl] = [(p.name, p.value) for p in ul._rows(best, n)]
    return out


GeneralAnswers = collections.namedtuple("GeneralAnswers", "label units counters")   # one general: see every_general


def every_general(chaos, catalog, templates):
    """[GeneralAnswers] of each playable general in Chaos's own order, for maps where the player picks any general:
    its picker label (as on the Unit Lookup page), its ground units by reach (player_units) and its best against each
    template (counters)."""
    return [GeneralAnswers(g.label, player_units(chaos, catalog, g.template),
                           counters(chaos, catalog, g.template, templates)) for g in ul.generals(chaos)]


# ---------------------------------------------------------------- the enemy's script

def difficulty_text(flags):
    """"" for all three difficulties, else the ones the script runs on ("Hard", "Normal + Hard")."""
    if tuple(flags) == (1, 1, 1):
        return ""
    return " + ".join(name for name, on in zip(("Easy", "Normal", "Hard"), flags) if on)


def spawn_points(mission, start):
    """[SpawnPoint] of the enemy's reinforcements by grid cell and difficulty, in first use order: how many teams
    the script sends there, the units over all of them, the difficulties ("" = all); at, x, y are the first arrival
    waypoint's."""
    by = collections.OrderedDict()
    for s in mission.spawns():
        key = (cell(s.x, s.y, mission.size), difficulty_text(s.difficulties))
        p = by.setdefault(key, {"at": s.at, "x": s.x, "y": s.y, "times": 0, "units": collections.Counter()})
        p["times"] += 1
        for t, n in s.units:
            p["units"][t] += n
    return [SpawnPoint(p["at"], p["x"], p["y"], c, direction(start, (p["x"], p["y"])), p["times"], p["units"], d)
            for (c, d), p in by.items()]


def route_infos(mission, start, near=3 * NEAR):
    """[RouteInfo] of the enemy's waypoint routes: a loop is a patrol; otherwise where it starts and ends (the
    waypoints with no link in, no link out) and whether it ends near the player's start."""
    out = []
    for r in mission.routes():
        froms = [a for a, _b in r.segments]
        tos = [b for _a, b in r.segments]
        starts = [p for p in froms if p not in tos] or froms[:1]
        ends = [p for p in tos if p not in froms] or tos[-1:]
        pts = froms + tos
        cells = sorted({cell(x, y, mission.size) for x, y in pts})
        near_you = any(distance(start, p) < near for p in ends) and not r.loop
        out.append(RouteInfo(r.label, r.loop, cell(*starts[0], mission.size), cell(*ends[0], mission.size), cells,
                             near_you))
    return out


def removed_on_difficulty(mission, catalog):
    """[(difficulty text, template, count)] of enemy objects placed on the map that a script deletes or kills on some
    difficulties only (NAMED_DELETE / NAMED_KILL by object name, TEAM_DELETE by team)."""
    enemy = mission.enemy_things()
    by_name = {t.name: t for t in enemy if t.name}
    out = collections.Counter()
    for s in mission.scripts:
        flags = difficulty_text(s.difficulties)
        if not flags:
            continue
        for a in s.actions:
            if not a.params:
                continue
            v = a.params[0].str_value
            if a.name in ("NAMED_DELETE", "NAMED_KILL") and v in by_name:
                out[(flags, by_name[v].template)] += 1
            elif a.name == "TEAM_DELETE":
                for t in enemy:
                    if t.team == v:
                        out[(flags, t.template)] += 1
    return [(f, tpl, n) for (f, tpl), n in out.items()]


def useful_spots(mission, catalog):
    """[(name, cell, x, y)] of supply sources and tech buildings (oil derricks, hospitals...) nobody at war owns:
    things worth taking."""
    out = []
    for t in mission.things:
        if t.side == mission.player.name or t.side in mission.enemies:
            continue
        ko = set((cn._first(catalog.chaos.ini["Object"], t.template, "KindOf") or "").split())
        if "SUPPLY_SOURCE" in ko or t.template.lower().startswith("tech"):
            out.append((catalog.get(t.template).name, cell(t.x, t.y, mission.size), t.x, t.y))
    return out


_NAMELESS_BLOCK = re.compile(r"(?m)^(?!end\b)([A-Za-z]\w*)[ \t\r]*$", re.IGNORECASE)   # "Weather" in column 0
_MODULE_CHANGE = re.compile(r"^\s*((?:Add|Remove|Replace)Module\s+\S+)")


def deleted_by_name(mission):
    """Script names of the objects a script that can run deletes by name (NAMED_DELETE)."""
    from tools import scout_hard          # imported here: scout_hard imports this module
    return {a.params[0].str_value for s in mission.scripts if scout_hard.ever_runs(s, mission)
            for a in s.actions + s.else_actions if a.name == "NAMED_DELETE" and a.params}


def off_map(mission, catalog):
    """[(name, cell, count)] of the player's buildings placed past the playable edge (every China Chaos Tank map hides
    a plain Command Center there), in map order; cell is the nearest one on the map. Units are left out: an intro may
    drive them in; so is a building a script that can run deletes by name (China 04 Artillery's intro deletes its
    off-map Internet Cafe and Power Plant)."""
    w, h = mission.size
    out = collections.Counter()
    gone = deleted_by_name(mission) if getattr(mission, "scripts", None) else set()
    for t in mission.player_things():
        i = catalog.get(t.template)
        if t.name and t.name in gone:
            continue
        if i.category in ("building", "defense", "superweapon") and not (0 <= t.x <= w and 0 <= t.y <= h):
            out[(i.name, cell(t.x, t.y, mission.size))] += 1
    return [(name, c, n) for (name, c), n in out.items()]


def target_spots(mission, targets):
    """[(label, kind, x, y)] of the notes' targets (scout_notes.Target) on the map, in the notes' order: the object
    with that script name on any side (China02's goal buildings are civilian), else the first of the player's own
    objects of that template (an unnamed starting building); a target the map lacks is left out."""
    named, own = {}, {}
    for t in mission.things:
        if t.name:
            named.setdefault(t.name, t)
        if t.side == mission.player.name:
            own.setdefault(t.template, t)
    out = []
    for g in targets:
        t = named.get(g.name) or own.get(g.name)
        if t:
            out.append((g.label, g.kind, t.x, t.y))
    return out


def map_ini_changes(text, templates):
    """{template: [what changes]} of the given templates (in their order) that a mission's map.ini redefines with
    anything but Buildable: field names and module changes ("RemoveModule SpyTag_1"), each once, in file order. A
    block with no name in column 0 (the map's Weather, WaterTransparency) ends the object before it: the shared INI
    reader runs an object to the next "Kind Name" header."""
    if not text:
        return {}
    blocks = cn.parse_ini([_NAMELESS_BLOCK.sub(r"\1 _", text)])["Object"]
    out = {}
    for tpl in templates:
        b = blocks.get(tpl.lower())
        if not b:
            continue
        found = []
        for line in b["lines"]:
            line = cn._strip(line)
            m = _MODULE_CHANGE.match(line)
            what = " ".join(m.group(1).split()) if m else line.split("=", 1)[0].strip() if "=" in line else ""
            if what and what.lower() != "buildable" and what not in found:
                found.append(what)
        if found:
            out[tpl] = found
    return out


# ---------------------------------------------------------------- one mission, all of it

COUNTER_ROWS = 8            # the Your Answers table: the enemy's most common armed kinds
SPAWN_ROWS = 40             # reinforcement rows shown before "and N more"


ANSWERS = ("own", "every")


def build_scout(catalog, mission, map_ini="", notes=None, answers="own"):
    """Everything the note and picture show for one mission, as a dict: catalog, start (x, y, guessed), groups,
    loose, traps, spawns, routes, spots, removed, ini_changes, units (the player's ground units by reach), counters
    (the player's best against the enemy's most common armed kinds), top_kinds (those kinds, most first), lines (the
    hand-written notes), areas ([(label, kind, points)] of the notes' trigger areas the map has), targets
    ([(label, kind, x, y)] of the notes' win / keep-alive objects, target_spots), answers and by_general. answers="own": units and counters are for the mission's own general (China Chaos Tank); "every"
    (Generals Challenge, where the player picks any general): units and counters stay empty and by_general holds
    every playable general's (every_general). ValueError for anything else."""
    if answers not in ANSWERS:
        raise ValueError(f"answers must be one of {ANSWERS}, not {answers!r}")
    own = answers == "own"
    notes = notes or {"lines": [], "areas": []}
    polys = mapfile.polygons(mission.buf) if notes["areas"] else {}
    areas = [(a.label, a.kind, polys[a.polygon]) for a in notes["areas"] if a.polygon in polys]
    chaos = catalog.chaos
    sx, sy, guessed = start_point(mission)
    groups, loose = enemy_groups(mission, catalog, (sx, sy))
    enemy = mission.enemy_things()
    armed = collections.Counter()
    for t in enemy:
        i = catalog.get(t.template)
        if i.category not in ("trap", "other", "building") and (i.ground is not None or i.air is not None):
            armed[t.template] += 1
    top_kinds, seen = [], set()
    for tpl, _n in armed.most_common():
        name = catalog.get(tpl).name
        if name not in seen and len(top_kinds) < COUNTER_ROWS:
            seen.add(name)
            top_kinds.append(tpl)
    general = mission.player.faction
    return {"catalog": catalog, "start": (sx, sy, guessed), "groups": groups, "loose": loose,
            "traps": traps(mission, catalog), "spawns": spawn_points(mission, (sx, sy)),
            "routes": route_infos(mission, (sx, sy)), "spots": useful_spots(mission, catalog),
            "removed": removed_on_difficulty(mission, catalog),
            "ini_changes": map_ini_changes(map_ini, list(dict.fromkeys(t.template for t in enemy))),
            "units": player_units(chaos, catalog, general) if own else [],
            "counters": counters(chaos, catalog, general, top_kinds) if own else {}, "top_kinds": top_kinds,
            "by_general": [] if own else every_general(chaos, catalog, top_kinds),
            "lines": list(notes["lines"]), "areas": areas, "answers": answers,
            "targets": target_spots(mission, notes.get("targets", [])), "off_map": off_map(mission, catalog),
            "later": [t for t in getattr(mission, "later", []) if t.side in mission.enemies]}


def _dots(n):
    return "●" * n + "○" * (DOTS - n) if n else "unarmed"


def _units_text(counter, catalog):
    """"Rebel ×39, RPG Trooper ×22" by most first, same names added up."""
    names = collections.Counter()
    for tpl, n in counter.items():
        names[catalog.get(tpl).name] += n
    return ", ".join(f"{name} ×{n}" for name, n in sorted(names.items(), key=lambda kv: (-kv[1], kv[0])))


def _cells_text(things, size):
    """"C2 ×8, B2 ×5" of things by grid cell, most first."""
    c = collections.Counter(cell(t.x, t.y, size) for t in things)
    return ", ".join(f"{k} ×{n}" if n > 1 else k for k, n in sorted(c.items(), key=lambda kv: (-kv[1], kv[0])))


def _md(text):
    """Text safe inside a markdown table cell."""
    return str(text).replace("|", "/")


def _range(r):
    return str(int(r + 0.5))


def _answers_table(top_kinds, counts, cat):
    """The Your Answers table: per enemy kind its range and the best against it (counts: counters' dict)."""
    out = ["| Enemy | Its range (ground / air) | Your best vs it (damage per second) |", "|---|---|---|"]
    for tpl in top_kinds:
        i = cat.get(tpl)
        best = ", ".join(f"{n} {v}/s" for n, v in counts.get(tpl, []))
        out.append(f"| {_md(i.name)} | {range_text(i) or '—'} | {_md(best) or '—'} |")
    return out


def _reach_text(units, n=4):
    return ", ".join(f"{name} ({_range(r)})" for name, r in units[:n])


def note_markdown(title, mission, scout, picture, made, campaign="udr's China Chaos Tank campaign", opponent="",
                  download=""):
    """The Obsidian note (the vault's style: emoji headings, bold info lines, --- between sections, no YAML);
    download: a Download line (markdown link to the map's page) under the Mission line."""
    cat = scout["catalog"]
    enemy = mission.enemy_things()
    start = scout["start"]
    units = scout["units"]
    own = scout.get("answers", "own") == "own"
    lines = [f"# 🔭 {title} - Scout Report", "",
             f"**Mission:** {mission.name} ({campaign})"]
    if download:
        lines.append(f"**Download:** {download}")
    if opponent:
        lines.append(f"**Opponent:** {opponent}")
    lines += [f"**Enemy sides:** {', '.join(mission.enemies)} (the map's own names)",
             f"**Your start:** {cell(start[0], start[1], mission.size)}"
             + (" (a guess: the map places none of your units)" if start[2] else "")]
    if scout.get("off_map"):
        owned = ", ".join(f"{name}{f' ×{n}' if n > 1 else ''} (past the edge at {c})"
                          for name, c, n in scout["off_map"])
        lines.append(f"**Off the map:** you also own {_md(owned)}, most likely out of everyone's reach. A lose check "
                     "that waits for all your buildings to be gone most likely never fires while they stand.")
    lines += [f"**Last Updated:** {made}", "",
             "> [!warning] Read from the map file, not checked in a real match yet",
             "> It shows the enemy as the mission starts. What the script sends later is under 🚚 Enemy Moves.", "",
             f"![[{picture}]]", "",
             "**How to read the picture:** north is at the top, like the minimap. Numbers are enemy groups, "
             "1 = closest to your start (green star, \"YOU\"). Grid letters go left to right, numbers top to bottom.",
             ""]
    # hand-written notes from the script
    if scout.get("lines"):
        lines += ["---", "", "## 🧭 How This Mission Plays", "",
                  "*Read from the mission script by Claude, not checked in a real match yet.*", ""]
        lines += [f"- {line}" for line in scout["lines"]] + [""]
    if scout.get("hard"):
        lines += ["---", "", "## 🔥 Why It's Hard", "",
                  "*Read automatically from the mission script and its map.ini; each line names its scripts. Not "
                  "checked in a real match yet.*", ""]
        lines += [f"- {line}" for line in scout["hard"]] + [""]
    if scout.get("beat"):
        lines += ["---", "", "## 🏆 How to Beat It", "",
                  f"*A plan for {scout.get('beat_map') or 'the main map'} ({scout.get('beat_label') or mission.name}), "
                  "worked out from the map file and Chaos v49's numbers by Claude; not tested in a real match yet.*",
                  ""]
        lines += [f"{i}. {step}" for i, step in enumerate(scout["beat"], 1)] + [""]
    if scout.get("versions"):
        lines += ["---", "", "## 📦 Versions", "",
                  "This mission has a second map too. The picture and every other part of this note show the main "
                  "map; here is what the other map changes.", ""]
        for label, map_name, hand, auto in scout["versions"]:
            lines += [f"### {label}", "", f"**Map:** {map_name}", ""]
            lines += [f"- {line}" for line in hand]
            if auto:
                lines += ([""] if hand else []) + ["**What the map file changes** (automatic, against the main map):",
                                                   ""]
                lines += [f"- {line}" for line in auto]
            elif not hand:
                lines.append("- The two maps read the same.")
            lines.append("")

    # at the start
    lines += ["---", "", "## 📋 Enemy at the Start", "", "| What | Count | Most |", "|---|---|---|"]
    by_cat = collections.defaultdict(list)
    for t in enemy:
        by_cat[cat.get(t.template).category].append(t)
    for c, label in CATEGORIES:
        if c == "other" or not by_cat.get(c):
            continue
        most = ", ".join(f"{i.name} ×{n}" for i, n in rows(by_cat[c], cat)[:3])
        lines.append(f"| {label} | {len(by_cat[c])} | {_md(most)} |")
    lines.append("")
    defenses = [cat.get(t.template) for t in by_cat.get("defense", [])]
    reach = max((i for i in defenses if i.ground is not None), key=lambda i: i.ground, default=None)
    if reach:
        lines.append(f"**Longest-reach defense:** {reach.name}, Range {_range(reach.ground)}.")
    supers = by_cat.get("superweapon", [])
    if supers:
        where = [f"{i.name} at {_cells_text([t for t in supers if cat.get(t.template).name == i.name], mission.size)}"
                 for i, _n in rows(supers, cat)]
        lines.append("**⚠️ Superweapons:** " + "; ".join(where) + ".")
    hidden = sum(1 for t in enemy if cat.get(t.template).hidden and cat.get(t.template).category != "trap")
    if hidden:
        lines.append(f"**Hidden at the start (besides traps):** {hidden}, drawn with a white edge.")
    if scout.get("later"):
        lines.append("**The AI builds later** (its build list, not on the picture): "
                     + _md(", ".join(f"{i.name} ×{n}" for i, n in rows(scout["later"], cat))) + ".")
    lines.append("")

    # groups
    lines += ["---", "", "## 🎯 Groups, Closest First", "",
              "Strength dots compare the groups of this mission (armed HP added up, traps not counted).", ""]
    for g in scout["groups"]:
        lines += [f"### {g.number} · {g.cell} · {g.direction} · {_dots(g.strength)}", "",
                  "| Enemy | Count | Hits | Range | Note |", "|---|---|---|---|---|"]
        for i, n in rows(g.things, cat):
            lines.append(f"| {_md(i.name)} | {n} | {hits_text(i)} | {range_text(i)} | {note_text(i)} |")
        g_def = [cat.get(t.template) for t in g.things
                 if cat.get(t.template).category == "defense" and cat.get(t.template).ground is not None]
        if g_def:
            top = max(g_def, key=lambda i: i.ground)
            far = outrangers(units, top.ground)
            lines.append("")
            if not own:
                lines.append(f"**Longest reach:** {top.name}, {_range(top.ground)} (stay outside it, or shoot from "
                             "farther)")
            elif far:
                lines.append(f"**Shoots farther than its defenses ({top.name}, {_range(top.ground)}):** "
                             + ", ".join(f"{name} ({_range(r)})" for name, r in far))
            else:
                lines.append(f"**Nothing of yours outranges its {top.name} ({_range(top.ground)}).**")
        lines.append("")
    if scout["loose"]:
        lines += ["**Loose units** (alone or in pairs, no number): "
                  + ", ".join(f"{i.name} ×{n}" for i, n in rows(scout["loose"], cat)) + ".", ""]

    # traps
    if scout["traps"]:
        lines += ["---", "", "## 💣 Hidden Traps", "",
                  f"{len(scout['traps'])} trap{'' if len(scout['traps']) == 1 else 's'}, invisible until a detector "
                  "sees them or something sets them off "
                  "(yellow X on the picture).", "",
                  f"**By grid cell:** {_cells_text(scout['traps'], mission.size)}", ""]

    # moves
    lines += ["---", "", "## 🚚 Enemy Moves (from the Mission Script)", ""]
    spawns = scout["spawns"]
    if spawns:
        lines += ["**Reinforcements** (pink R on the picture; *when* they come depends on the mission's own "
                  "triggers):", "",
                  "| Arrive at | From you | Teams | Units (all those teams added up) | Difficulty |",
                  "|---|---|---|---|---|"]
        for p in spawns[:SPAWN_ROWS]:
            lines.append(f"| {p.cell} | {p.direction} | {p.times} | {_md(_units_text(p.units, cat))} | "
                         f"{p.difficulties or 'all'} |")
        if len(spawns) > SPAWN_ROWS:
            rest = sum(p.times for p in spawns[SPAWN_ROWS:])
            lines.append(f"| {len(spawns) - SPAWN_ROWS} more spots | | {rest} | | |")
        lines.append("")
    else:
        lines += ["No reinforcement teams in the script.", ""]
    attack = [r for r in scout["routes"] if not r.loop]
    patrol = [r for r in scout["routes"] if r.loop]
    if attack:
        lines.append("**Routes** (orange arrows):")
        for r in attack:
            lines.append(f"- {_md(r.label)}: {r.start} → {r.end}" + (" — **ends near you**" if r.near_you else ""))
        lines.append("")
    if patrol:
        lines += ["**Patrol loops** (thin yellow lines): "
                  + "; ".join(f"{_md(r.label)} ({r.cells[0]}–{r.cells[-1]})" for r in patrol) + ".", ""]
    if scout["removed"]:
        lines += ["**Difficulty differences:** a script removes these at some point, only on the difficulties "
                  "named: " + "; ".join(f"{d}: {cat.get(t).name} ×{n}" for d, t, n in scout["removed"]) + ".", ""]

    # answers
    if scout["counters"]:
        lines += ["---", "", "## 🛠️ Your Answers", ""] + _answers_table(scout["top_kinds"], scout["counters"], cat)
        lines += ["", "*Your best* is the Unit Lookup page's list: most damage per second against its armor; aircraft "
                  "are left out against something that shoots aircraft. It uses everything the "
                  f"{scout.get('general', 'Tank General')} builds, and the mission may not let you build all of it."]
        if units:
            lines.append(f"**Your longest ground reach:** {_reach_text(units)}.")
        lines.append("")
    if scout.get("by_general"):
        lines += ["---", "", "## 🛠️ Your Answers (pick your general)", "",
                  "Click your general to open its box. *Your best* is the Unit Lookup page's list: most damage per "
                  "second against its armor; aircraft are left out against something that shoots aircraft. Each box "
                  "counts everything that general builds.", ""]
        for ga in scout["by_general"]:
            box = [f"[!tip]- {ga.label}"] + _answers_table(scout["top_kinds"], ga.counters, cat) + [""]
            if ga.units:
                box.append(f"**Longest ground reach:** {_reach_text(ga.units)}.")
            if reach:
                base = f"the base's longest-reach defense ({reach.name}, {_range(reach.ground)})"
                far = outrangers(ga.units, reach.ground)
                box.append(f"**Shoots farther than {base}:** {_reach_text(far)}." if far
                           else f"**Nothing of this general's outranges {base}.**")
            lines += [f"> {b}" if b else ">" for b in box] + [""]

    # spots, map.ini
    if scout["spots"]:
        spots = collections.Counter((n, c) for n, c, _x, _y in scout["spots"])
        lines += ["---", "", "## 💰 Worth Taking", "",
                  "Owned by nobody at war: " + ", ".join(f"{n} {c}" + (f" ×{k}" if k > 1 else "")
                                                       for (n, c), k in spots.items()) + ".", ""]
    if scout["ini_changes"]:
        lines += ["> [!note] This mission's map.ini changes some enemy kinds; the numbers above are Chaos's own",
                  "> " + "; ".join(f"{cat.get(t).name}: {', '.join(f)}" for t, f in scout["ini_changes"].items()),
                  ""]

    # only ask about what this note shows: no traps / no reinforcements, no box for them
    lines += ["---", "", "## ✅ To Check in Game", "",
              "- [ ] North on the picture is north on the minimap, and group 1 is where the picture shows it"]
    if scout["traps"]:
        lines.append("- [ ] Hidden traps are where the note says")
    if spawns:
        lines.append("- [ ] Reinforcements arrive at the pink R spots")
    lines.append("")
    return "\n".join(lines)

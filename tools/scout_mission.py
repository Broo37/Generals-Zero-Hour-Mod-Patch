"""Scout Report, part 1: read one campaign mission map (udr's China Chaos Tank missions) into what the report needs:
the player's side and its enemies, every placed object with its side, the reinforcement teams and the waypoint routes
the enemy's script uses, the height map and the water. Read only. See
docs/superpowers/specs/2026-12-04-scout-report-design.md.
"""
import collections
import math
import struct

from tools import mapfile
from tools.mapfile import MapFile, Reader

Side = collections.namedtuple("Side", "name faction human allies enemies")
Team = collections.namedtuple("Team", "name owner units production priority max_alive on_create callbacks",
                              defaults=("", 0, 0, "", ()))
# units: [(template, how many)]; production: the AI's production condition script ("" = the AI never builds it);
# priority, max_alive (teamMaxInstances), on_create (the script it runs when built); script names kept exactly as
# written, end spaces too (the game looks them up by the exact name); callbacks: ((dict key, script name), ...) of
# every *Script key of the team (teamOnCreateScript, teamOnDestroyedScript, teamOnIdleScript, ...)
Thing = collections.namedtuple("Thing", "template name team side x y")
Waypoint = collections.namedtuple("Waypoint", "id name x y labels")
Spawn = collections.namedtuple("Spawn", "team side at x y units difficulties")   # one CREATE_REINFORCEMENT_TEAM
Route = collections.namedtuple("Route", "label segments loop")         # segments: [((x, y), (x, y))] in link order

CIVILIAN = "FactionCivilian"
CUTSCENE_PREFIXES = ("cine", "intro", "end_", "ending", "finale")      # sides that only act in the film bits
FOLLOW_ACTIONS = ("TEAM_FOLLOW_WAYPOINTS", "TEAM_FOLLOW_WAYPOINTS_EXACT", "NAMED_FOLLOW_WAYPOINTS",
                  "NAMED_FOLLOW_WAYPOINTS_EXACT")
ALL_DIFFICULTIES = (1, 1, 1)


def read_dict(m, r):
    """A map Dict with every value type kept: bool, int, real, ascii and unicode strings."""
    out = {}
    for _ in range(r.u16()):
        kt = r.i32()
        t, key = kt & 0xFF, m.names.get((kt >> 8) & 0xFFFFFF, "?")
        if t == 0:
            out[key] = bool(m.buf[r.p])
            r.p += 1
        elif t == 1:
            out[key] = struct.unpack_from("<i", m.buf, r.p)[0]
            r.p += 4
        elif t == 2:
            out[key] = struct.unpack_from("<f", m.buf, r.p)[0]
            r.p += 4
        elif t == 3:
            out[key] = r.astr()
        elif t == 4:
            out[key] = r.ustr()
        else:
            raise ValueError(f"unknown dict type {t}")
    return out


def sides_and_teams(m):
    """([Side] in file order, {team name: Team}) from the SidesList chunk; the empty first side is "(neutral)"."""
    for name, ver, ds, _de in m.chunks(m.body, len(m.buf)):
        if name != "SidesList":
            continue
        r = Reader(m.buf, ds)
        sides = []
        for _ in range(r.i32()):
            d = read_dict(m, r)
            sides.append(Side(d.get("playerName") or "(neutral)", d.get("playerFaction", ""),
                              bool(d.get("playerIsHuman")), (d.get("playerAllies") or "").split(),
                              (d.get("playerEnemies") or "").split()))
            for _ in range(r.i32()):                  # the AI build list, not used here
                r.astr()
                r.astr()
                r.p += 16 + 1 + 4
                if ver >= 3:
                    r.astr()
                    r.p += 4 + 3
        teams = {}
        for _ in range(r.i32() if ver >= 2 else 0):
            d = read_dict(m, r)
            units = []
            for i in range(1, 8):
                t = (d.get(f"teamUnitType{i}") or "").strip()
                n = int(d.get(f"teamUnitMaxCount{i}") or 0)
                if t and t != "<none>" and n > 0:
                    units.append((t, n))
            teams[d.get("teamName", "")] = Team(d.get("teamName", ""), d.get("teamOwner") or "(neutral)", units,
                                                d.get("teamProductionCondition") or "",
                                                int(d.get("teamProductionPriority") or 0),
                                                int(d.get("teamMaxInstances") or 0),
                                                d.get("teamOnCreateScript") or "",
                                                tuple((k, v) for k, v in d.items()
                                                      if k.endswith("Script") and isinstance(v, str) and v))
        return sides, teams
    return [], {}


def objects_and_waypoints(m, team_side):
    """([Thing] of every placed object but waypoints, {waypoint id: Waypoint}); a Thing's side is its team's owner."""
    things, wps = [], {}
    for name, _ver, ds, de in m.chunks(m.body, len(m.buf)):
        if name != "ObjectsList":
            continue
        for _o, _ov, ods, _ode in m.chunks(ds, de):
            x, y = struct.unpack_from("<ff", m.buf, ods)
            r = Reader(m.buf, ods + 20)               # x, y, z, angle, flags
            template = r.astr()
            props = read_dict(m, r)
            if template == "*Waypoints/Waypoint" or "waypointID" in props:
                labels = tuple(v for k in ("waypointPathLabel1", "waypointPathLabel2", "waypointPathLabel3")
                               for v in [(props.get(k) or "").strip()] if v)
                wps[props.get("waypointID", -1)] = Waypoint(props.get("waypointID", -1),
                                                            props.get("waypointName", ""), x, y, labels)
                continue
            team = props.get("originalOwner", "")
            things.append(Thing(template, props.get("objectName", ""), team, team_side.get(team, "(neutral)"), x, y))
    return things, wps


def waypoint_links(m):
    """[(from id, to id)] of the WaypointsList chunk."""
    for name, _ver, ds, _de in m.chunks(m.body, len(m.buf)):
        if name == "WaypointsList":
            n = struct.unpack_from("<i", m.buf, ds)[0]
            return [struct.unpack_from("<ii", m.buf, ds + 4 + 8 * i) for i in range(n)]
    return []


def route(label, wps, links):
    """The Route of a waypoint path label: every link whose two waypoints both carry the label, and whether it
    loops (some waypoint of it is reached again by following the links), or None when no link carries it."""
    segs, nxt = [], {}
    for a, b in links:
        wa, wb = wps.get(a), wps.get(b)
        if wa and wb and label in wa.labels and label in wb.labels:
            segs.append(((wa.x, wa.y), (wb.x, wb.y)))
            nxt.setdefault(a, []).append(b)
    if not segs:
        return None
    loop = False
    for start in nxt:                                 # a walk from any waypoint that comes back to one seen before
        seen, todo = set(), [start]
        while todo and not loop:
            w = todo.pop()
            for n in nxt.get(w, ()):
                if n == start:
                    loop = True
                if n not in seen:
                    seen.add(n)
                    todo.append(n)
        if loop:
            break
    return Route(label, segs, loop)


def player_side(sides, things):
    """The human player's side, the engine's way: PlayerList::newGame makes the first side marked human (in file
    order) the local player when no network game runs, even when a later human side owns more placed objects (GLA01's
    "Player" before "EastSideForces"). Civilian and film sides are skipped. ValueError when there is none. (things is
    kept for the callers; the engine does not look at what a side owns.)"""
    humans = [s for s in sides if s.human and s.faction and s.faction != CIVILIAN
              and not s.name.lower().startswith(CUTSCENE_PREFIXES)]
    if not humans:
        raise ValueError("no human player side")
    return humans[0]


def enemy_sides(sides, player):
    """Names of the sides that fight the player, as the map states it (either side naming the other an enemy), then
    the allies of those sides (either way) that are not the player's allies too, such as Townes's base turrets, which
    name no enemy of their own; civilian factions and film sides left out, in file order."""
    def eligible(s):
        return not (s.name == player.name or s.faction == CIVILIAN or s.name.lower().startswith(CUTSCENE_PREFIXES))

    stated = {s.name for s in sides if eligible(s) and (s.name in player.enemies or player.name in s.enemies)}
    allied = {s.name for s in sides if eligible(s) and s.name not in stated
              and not (s.name in player.allies or player.name in s.allies)
              and any(s.name in e.allies or e.name in s.allies for e in sides if e.name in stated)}
    return [s.name for s in sides if s.name in stated or s.name in allied]


BUILD_NEAR = 20.0   # a build-list entry this close to a placed object of the same kind is that object


def from_build_list(entries, things, near=BUILD_NEAR):
    """([Thing] at the start, [Thing] later) of AI build-list entries (mapfile.BuildEntry): the game puts up the
    "initially built" ones at the start, the AI builds the rest later. An entry standing on a placed object of the
    same kind is that object (or its rebuild) and is left out."""
    start, later = [], []
    for e in entries:
        if any(t.template.lower() == e.template.lower() and math.hypot(t.x - e.x, t.y - e.y) < near for t in things):
            continue
        (start if e.built else later).append(Thing(e.template, e.name, "", e.side, e.x, e.y))
    return start, later


class Mission:
    """One mission map, read once. Fields: name, buf, sides, teams, things (placed objects plus the AI build lists'
    initially built entries), later (build-list entries the AI builds later), waypoints (by id), links, player (Side),
    enemies (side names), scripts, heightmap, water (list of point lists), size (playable width, height)."""

    def __init__(self, name, raw):
        self.name = name
        self.buf = mapfile.decompress_map(raw)
        m = MapFile(self.buf)
        self.sides, self.teams = sides_and_teams(m)
        team_side = {t.name: t.owner for t in self.teams.values()}
        self.things, self.waypoints = objects_and_waypoints(m, team_side)
        built, self.later = from_build_list(mapfile.build_lists(self.buf), self.things)
        self.things += built
        self.links = waypoint_links(m)
        self.player = player_side(self.sides, self.things)
        self.enemies = enemy_sides(self.sides, self.player)
        self.scripts = mapfile.iter_scripts(self.buf)
        self.heightmap = mapfile.heightmap(self.buf)
        self.water = mapfile.water_areas(self.buf)
        hm = self.heightmap
        self.size = ((hm.width - 2 * hm.border) * mapfile.MAP_XY_FACTOR,
                     (hm.height - 2 * hm.border) * mapfile.MAP_XY_FACTOR)

    def waypoint(self, name):
        """(x, y) of the first waypoint of that name, or None."""
        for w in self.waypoints.values():
            if w.name == name:
                return w.x, w.y
        return None

    def enemy_things(self):
        return [t for t in self.things if t.side in self.enemies]

    def player_things(self):
        return [t for t in self.things if t.side == self.player.name]

    def spawns(self):
        """Every CREATE_REINFORCEMENT_TEAM of an enemy team in any script, in file order, with the team's units and
        the script's difficulty flags (easy, normal, hard); a team or waypoint the map lacks is left out."""
        out = []
        for s in self.scripts:
            for a in s.actions + s.else_actions:
                if a.name != "CREATE_REINFORCEMENT_TEAM" or len(a.params) < 2:
                    continue
                team = self.teams.get(a.params[0].str_value)
                at = self.waypoint(a.params[1].str_value)
                if team and at and team.owner in self.enemies and team.units:
                    out.append(Spawn(team.name, team.owner, a.params[1].str_value, at[0], at[1], team.units,
                                     tuple(s.difficulties)))
        return out

    def routes(self):
        """The Route of every waypoint path an enemy script sends units along (FOLLOW_ACTIONS), by label, in first
        use order; labels without links are left out."""
        labels = []
        for s in self.scripts:
            if s.side not in self.enemies:
                continue
            for a in s.actions + s.else_actions:
                if a.name in FOLLOW_ACTIONS and len(a.params) >= 2:
                    label = a.params[1].str_value
                    if label and label not in labels:
                        labels.append(label)
        out = []
        for label in labels:
            r = route(label, self.waypoints, self.links)
            if r:
                out.append(r)
        return out


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

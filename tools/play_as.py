"""Copies of udr's campaign missions where the player is another general than the one udr made them for.

The "from" general is a `Source` table: KWAI_SOURCE (udr's China Chaos Tank missions, Kwai the Tank General),
KASSAD_SOURCE (udr's GLA Chaos Stealth Ver2 missions, Kassad the Stealth General) or TOWNES_SOURCE (udr's USA Chaos
Laser missions, Townes the Laser General). The general the player becomes is a `General` table:
build_play_as_tao.py (Tao, the Nuke General), build_play_as_infantry.py (the Infantry General), both on Kwai's maps,
build_play_as_demolition.py (Juhziz, the Demolition General) and build_play_as_toxin.py (Dr. Thrax, the Toxin General)
on Kassad's, build_play_as_air_force.py (Granger, the Air Force General) on Townes's, build_play_as_salvage.py (the
Salvage General) on Kassad's, and the others in docs/play-as-*.md. Each copy is named
like udr's maps, after the general you play ("China01 Chaos Tank" -> "China01 Chaos Nuke", "GLA01 Chaos Stealth
Ver2" -> "GLA01 Chaos Demolition"; the user's 2026-12-15 call), and in the user's Maps folder it gets:
- every side with the source general's faction switched to the general's (his rank tree, side bar and general powers),
  apart from the map's kept sides (General.kept_sides: GLA09's enemy is Kassad himself); a side udr left with his
  faction and nothing on it stays as it is (General.idle_sides: USA12), and so does a side udr already gave the
  general's faction (General.his_sides: GLA02's helper sides on the Salvage copies);
- every source thing on the map turned into his, whoever owns it (apart from what kept sides own): placed objects,
  team unit lists and script parameters. Tank_X / Slth_X / Lazr_X becomes <prefix>X, or a stand-in where he has no
  twin;
- the rank-power names in the player's science locks and grants switched to his;
- copies of some script lines right after udr's (add_twins): his build locks next to the kept sides' on a map with
  kept sides, and the lines of a thing of his that follows another (Juhziz's Karl Gerat follows the Scud Storm);
- (build part) a map.ini block that makes his side-bar powers work (not on General.no_fix maps), and on China10 the
  opinion drain switched off;
- (build part) udr's map.ini Object blocks for source buildings moved to his (rename_ini_objects: USA09);
- on China09, udr's spy-post carpet bomb moved to Kwai's carpet bomb, so it stays the spy posts' own power;
- on China01, a spare nuke truck for the intro when udr's truck dies before its blast area (truck_fallback).
The build stops when a copy would give the player a side-bar clash the source general did not have (new_clashes),
unless the general's table accepts that clash on that map.

udr's own folders are only read. See docs/play-as-tao.md, docs/play-as-infantry.md and docs/play-as-demolition.md.
"""
import argparse
import collections
import dataclasses
import os
import re
import struct

import build_china10_no_drain as no_drain
import build_lend_lease_fix as lend_lease
from tools import cameo_names, mapcopy, mapfile, mapswap, mapwrite, scout_mission, sentry_win, truck_win

MAPS_DIR = lend_lease.MAPS_DIR
SOURCES = tuple(f"China{n:02d} Chaos Tank" for n in range(1, 13))
KWAI = "FactionChinaTankGeneral"

# Kwai things no China general has a version of: none since 2026-12-20. China06's civilian Industrial Plant gets a
# stand-in per general (Tao: Nuclear Research Plant, Infantry: War Factory; the user: "i played as tao but in the map
# still kwai's industrial plant")
LEFTOVERS = frozenset()
SCIENCE_ACTIONS = {"PLAYER_SCIENCE_AVAILABILITY", "PLAYER_GRANT_SCIENCE", "PLAYER_ACQUIRED_SCIENCE"}
# A player lock on a power Kwai can't buy but the general can (udr's locks did nothing in Kwai's missions; the user's
# call, 2026-12-09, "picked 2 bro") is set to this availability. Grants stay: they are udr's gifts.
UNLOCKED = "Available"
NAME_KINDS = ("Object", "CommandButton", "Science", "Upgrade", "CommandSet")
# udr's scripts put the two upgrade buttons on the power plant at these slots
UPGRADE_SLOTS = (7, 9)

# The side bar picks the building that fires a power by the power's type (docs/lend-lease-fix.md). Each map gives the
# player a plain China Command Center whose powers can share a type with the general's side-bar powers, so the copy's
# map.ini removes those modules from it (General.cc_tags).
CC = "ChinaCommandCenter"
DRAIN = {"China10 Chaos Tank"}  # copies that also get the opinion drain switched off (the user's 2026-12-07 call)
# udr's map.ini can give a building a power of its own, and his scripts can hand that building to the player (China09:
# the spy posts' carpet bomb). The copy moves the gift to Kwai's power of the same kind, a type no button on the
# general's side bar has: the gift works as it did for Kwai, apart from the general's own power.
# {udr's power: (Kwai's power, {udr's science and button names: Kwai's})}; the names change in the player's script
# lines and in lines that start with the name (COMMANDBAR_ADD_BUTTON_OBJECTTYPE_SLOT).
GIFTS = {"Early_SuperweaponChinaCarpetBomb": ("SuperweaponChinaCarpetBomb",
                                              {"Early_SCIENCE_ChinaCarpetBomb": "SCIENCE_ChinaCarpetBomb",
                                               "Early_Command_ChinaCarpetBomb": "Command_ChinaCarpetBomb"})}
# script actions that hand a team or a named object to a player: (action, its params: what, to whom)
HAND_OVERS = {"TEAM_TRANSFER_TO_PLAYER": "team", "NAMED_TRANSFER_OWNERSHIP_PLAYER": "name"}
# a script action that hands a whole side to a player: params (the side handed over, the side that gets it)
TRANSFER_SIDE = "PLAYER_TRANSFER_OWNERSHIP_PLAYER"
# script actions that name no player but bind every player: the engine sets a build lock on the building type itself
# (ScriptActions::doModifyBuildableStatus -> GameLogic::setBuildableStatusOverride). On a map with kept sides their
# source names stay, so the kept sides stay locked, and add_twins adds the general's line after each.
GLOBAL_ACTIONS = {"TECHTREE_MODIFY_BUILDABILITY_OBJECT"}

# China01's intro (docs/play-as-tao.md, "China01's nuke truck"): only the GLA nuke truck driving into its blast area
# starts the nuke, the white flash, the ruins and the pan (udr's INTRODetonation). The truck has 100 HP and drives
# through the parade fight; on Vanguard, whose seed never changes, the Tao copy's truck dies on the way every time and
# the intro stops on its last shot. The copy adds four once-only scripts (truck_fallback): when the truck is gone
# before it got there, a spare truck appears in the blast area once udr's last camera move has started, and udr's own
# detonation lines run; a truck still not there 20 s into that move is deleted, which brings the spare too.
TRUCK_MAPS = {"China01 Chaos Tank"}
TRUCK, TRUCK_TEMPLATE, TRUCK_TEAM = "INTROGLANukeTruck01", "CINE_ConvoyNuke", "INTROGLANukeTruck"
BLAST, SPARE_SPOT = "INTRONukeArea", "INTROGLANukeTruckPathEnd"    # the waypoint lies inside the area
DETONATION, TRUCK_GO = "INTRODetonation", "INTROSpawningRunningCivillians"   # the latter sends the truck off
DETONATION_ACTIONS = ["NAMED_ATTACK_AREA", "SOUND_DISABLE_TYPE", "SET_MILLISECOND_TIMER", "SET_MILLISECOND_TIMER",
                      "MUSIC_SET_TRACK"]
SCENE_TIMERS = ["INTROGoToWhite", "INTROKillAllDelay"]   # the flash and the parade's end: they start everything after
LAST_SHOT = "INTROLookAtFrankAgainDelay"   # runs out when the intro's last camera move (to the parade stand) starts
LATE_SECONDS = 20.0
# numbers and param types as udr's China01 scripts carry them (truck_fallback checks they still do)
TRUCK_SPEC = {"NAMED_ENTERED_AREA": (37, [14, 9]), "NAMED_DESTROYED": (15, [14]), "FLAG": (2, [5, 8]),
              "SET_FLAG": (1, [5, 8]), "NAMED_ATTACK_AREA": (47, [14, 9])}
for _name, _spec in TRUCK_SPEC.items():
    if mapwrite.SPEC.setdefault(_name, _spec) != _spec:
        raise ImportError(f"tools.mapwrite has {_name} as {mapwrite.SPEC[_name]}, not {_spec}")
# a script action whose param names the thing it is about: {action: that param's index} (add_twins)
TWIN_ACTIONS = {"TECHTREE_MODIFY_BUILDABILITY_OBJECT": 0, "COMMANDBAR_REMOVE_BUTTON_OBJECTTYPE": 0}
# the lock and button families: a twins key in one of their lines that add_twins does not twin stops the build (the
# twin would be locked or open when the key is not). Other lines that name a key (object lists, attack priorities,
# conditions) are udr's mission logic and get no twin: GLA12's lists name the Scud Storm, not the Karl Gerat.
LOCK_FAMILIES = ("TECHTREE_", "COMMANDBAR_")
KIND_ORDER = ("faction", "object", "team_unit", "param", "science", "unlock", "gift", "lock", "twin")


class PlayAsMismatch(Exception):
    """The map or the installed Chaos is not what this build was written for."""


@dataclasses.dataclass(frozen=True, kw_only=True)
class Source:
    """The general udr's missions were made for (the "from" general). Names are Chaos's exact spelling."""
    label: str              # "Kwai": in messages
    map_word: str           # "Tank": the end of udr's map names ("China01 Chaos Tank"), swapped for General.map_word
    faction: str            # his PlayerTemplate: the player's side has it on udr's maps
    prefix: str             # his object prefix ("Tank_"): every name with it is his
    maps: tuple             # udr's source folders in the user's Maps folder
    own_cc: str             # his Command Center and side bar: the clashes udr's maps already give him
    side_bar: str
    plain_cc: str           # the plain Command Center udr's maps hide for the player; the map.ini block names it
    gifts: dict             # GIFTS: map.ini powers moved to his power of the same kind
    drain: set              # maps whose copies also get the opinion drain switched off
    truck_maps: set         # maps whose copies get the spare intro nuke truck
    upgrade_slots: tuple    # the power plant slots udr's scripts put upgrade buttons in; () for none


# Kwai's facts are the module's own objects: the China tests patch GIFTS in place.
KWAI_SOURCE = Source(label="Kwai", map_word="Tank", faction=KWAI, prefix="Tank_", maps=SOURCES,
                     own_cc=lend_lease.TANK_CC,
                     side_bar=lend_lease.SIDE_BAR, plain_cc=CC, gifts=GIFTS, drain=DRAIN, truck_maps=TRUCK_MAPS,
                     upgrade_slots=UPGRADE_SLOTS)
KASSAD_SOURCE = Source(label="Kassad", map_word="Stealth Ver2", faction="FactionGLAStealthGeneral", prefix="Slth_",
                       maps=tuple(f"GLA{n:02d} Chaos Stealth Ver2" for n in range(1, 13)),
                       own_cc="Slth_GLACommandCenter", side_bar="Slth_SpecialPowerShortcutGLA",
                       plain_cc="GLACommandCenter", gifts={}, drain=frozenset(), truck_maps=frozenset(),
                       upgrade_slots=())
# udr's USA Chaos Laser missions. USA10's player is plain USA (the Burton mission), not Townes: not a source.
TOWNES_SOURCE = Source(label="Townes", map_word="Laser - Unlocked", faction="FactionAmericaLaserGeneral",
                       prefix="Lazr_",
                       maps=tuple(f"USA{n:02d} Chaos Laser - Unlocked" for n in range(1, 13) if n != 10),
                       own_cc="Lazr_AmericaCommandCenter", side_bar="Lazr_SpecialPowerShortcutUSA",
                       plain_cc="AmericaCommandCenter", gifts={}, drain=frozenset(), truck_maps=frozenset(),
                       upgrade_slots=())


class _TruckNamed:
    """The names truck_fallback gives its four scripts, its flag, its timer and the spare truck: script_prefix + a fixed
    word each."""

    @property
    def truck_scripts(self):
        p = self.script_prefix
        return (p + "TruckArrived", p + "TruckLateClock", p + "TruckLate", p + "SpareTruck")

    @property
    def spare(self):
        return self.script_prefix + "SpareNukeTruck"

    @property
    def arrived(self):   # a flag
        return self.script_prefix + "TruckArrived"

    @property
    def late(self):      # a timer
        return self.script_prefix + "TruckLate"


@dataclasses.dataclass(frozen=True)
class TruckNames(_TruckNamed):
    """truck_fallback's names for a copy of China01 that is not a play-as copy (build_lend_lease_fix.py's)."""
    script_prefix: str


@dataclasses.dataclass(frozen=True, kw_only=True)
class General(_TruckNamed):
    """One general's table. Names are Chaos's exact spelling. "Source" below is the general udr's missions were made
    for (Source: Kwai on the China maps, Kassad on the GLA maps)."""
    label: str              # "Tao": in messages and map.ini comments
    map_word: str           # "Nuke": the copy of "China01 Chaos Tank" is "China01 Chaos Nuke" (copy_name)
    faction: str            # his PlayerTemplate
    prefix: str             # his object prefix: <source prefix>X becomes prefix + X when Chaos has it
    source: Source          # the general udr's missions were made for
    stand_ins: dict         # {source name: his stand-in} for source things with no twin
    leftovers: set          # source names he has no version of, left as they are (they only sit in lists or locks)
    sciences: dict          # {source science: his}, only in the player's science lines; each from the source's
                            # promotion screen (or a prerequisite of one) to his
    own_cc: str             # his Command Center
    side_bar: str           # his SpecialPowerShortcutCommandSet
    cc_tags: dict           # {plain CC module tag: the power it holds} the map.ini removes
    expected_clashes: list  # [(his side-bar power, plain CC, the plain CC power)] before the fix
    fix_comment: str        # the first line of the map.ini block
    script_prefix: str      # names of the China01 truck scripts, flag, timer and spare truck
    power_plant: str | None = None  # where udr's scripts put the two upgrade buttons (Source.upgrade_slots)
    accepted_clashes: dict = dataclasses.field(default_factory=dict)  # {source map: [(power, object, other power)]}
    kept_sides: dict = dataclasses.field(default_factory=dict)  # {source map: {sides whose strings stay the source's}}
    twins: dict = dataclasses.field(default_factory=dict)       # {his name: a name whose lines follow it (add_twins)}
    twin_builder: str = ""  # the unit whose CommandSet holds the twinned buttons
    twin_lines: dict = dataclasses.field(default_factory=dict)  # {source map: how many twin lines its copy gets}
    no_fix: frozenset = frozenset()  # source maps whose copies get no side-bar block in map.ini
    # [(his side-bar power, his own building, its other power)]: clashes Chaos itself gives him in every game (Thrax's
    # Command Center holds Acid Strike and the Sturmtiger, one type); left after the fix and accepted on every map
    own_clashes: list = dataclasses.field(default_factory=list)
    # {source map: {plain CC tag: power}}: the tags that map's block removes instead of cc_tags (a non-empty part of
    # cc_tags; GLA06's Thrax copy keeps the Rebel Ambush its enemy fires)
    map_cc_tags: dict = dataclasses.field(default_factory=dict)
    # {source map: {sides}}: sides that already have his faction on udr's map and nothing on them (USA12's unused Air
    # Force side); the "already swapped" check skips them once check_idle finds them still idle
    idle_sides: dict = dataclasses.field(default_factory=dict)
    # {source map: {sides}}: sides udr's map already gives his faction, in use (GLA02's FTWSTH holds the intro base
    # handed to the player, FauxPlayer the Quad reinforcements: both Salvage sides); the "already swapped" check skips
    # them once check_his finds each on the map with his faction
    his_sides: dict = dataclasses.field(default_factory=dict)

    def copy_name(self, src):
        """The copy's folder (and file) name: udr's map name with the source general's word swapped for his."""
        if src not in self.source.maps or not src.endswith(" Chaos " + self.source.map_word):
            raise PlayAsMismatch(f"{src!r} is not one of {self.source.label}'s maps")
        return src[:-len(self.source.map_word)] + self.map_word

    @property
    def copies(self):
        return tuple((src, self.copy_name(src)) for src in self.source.maps)

    def tags_for(self, src):
        """The plain Command Center tags the map.ini block of src's copy removes (map_cc_tags, else cc_tags)."""
        return self.map_cc_tags.get(src, self.cc_tags)

    def _block(self, tags):
        return (self.fix_comment, f"Object {self.source.plain_cc}", *(f"  RemoveModule {tag}" for tag in tags), "End")

    def fix_for(self, src):
        """The lines of the map.ini block of src's copy."""
        return self._block(self.tags_for(src))

    @property
    def fix(self):
        return self._block(self.cc_tags)


def canonical(chaos, name):
    """Chaos's exact spelling of name (any case) as an Object, CommandButton, Science, Upgrade or CommandSet."""
    low = name.lower()
    for kind in NAME_KINDS:
        block = chaos.ini.get(kind, {}).get(low)
        if block:
            return block["name"]
    return None


def _respace(raw, name):
    """name with raw's leading and trailing whitespace around it."""
    core = raw.strip()
    start = raw.index(core) if core else 0
    return raw[:start] + name + raw[start + len(core):]


def new_name(chaos, gen, raw):
    """The general's name for a source string (Tank_..., Slth_...), whitespace kept; None for a leftover he has no
    version of."""
    src = gen.source
    core = raw.strip()
    if not core.lower().startswith(src.prefix.lower()):
        raise ValueError(f"not a {src.label} name: {raw!r}")
    name = canonical(chaos, core)
    if name is None:
        raise PlayAsMismatch(f"{core!r} is not a name in the installed Chaos")
    if name.lower() in {k.lower() for k in gen.leftovers}:
        return None
    stand_ins = {k.lower(): v for k, v in gen.stand_ins.items()}
    target = stand_ins.get(name.lower()) or canonical(chaos, gen.prefix + name[len(src.prefix):])
    if target is None:
        raise PlayAsMismatch(f"{name} has no {gen.prefix} twin and no stand-in")
    return _respace(raw, target)


def check_idle(gen, buf, idle):
    """Raise PlayAsMismatch unless each of the idle sides (General.idle_sides) is on the map, has the general's faction
    and nothing on it: no placed object on its teams, no scripts, and no script line naming it or one of its teams."""
    sides = {s.name for s in scout_mission.sides_and_teams(mapfile.MapFile(buf))[0]}
    missing = sorted(set(idle) - sides)
    if missing:
        raise PlayAsMismatch(f"idle sides {missing} are not on the map")
    factions = {r.owner: r.value.strip() for r in mapswap.string_refs(buf) if r.kind == "faction"}
    owners = mapfile.team_owners(buf)
    scripts = list(mapfile.iter_scripts(buf))
    for side in sorted(idle):
        if factions.get(side, "").lower() != gen.faction.lower():
            raise PlayAsMismatch(f"idle side {side} is not a {gen.faction} side ({factions.get(side)!r})")
        names = {t for t, o in owners.items() if o == side} | {side}
        placed = sum(1 for p in mapfile.placed(buf) if p.team in names)
        own = [s.name for s in scripts if s.side == side]
        named = sorted({s.name for s in scripts
                        for a in [c for clause in s.conditions for c in clause] + s.actions + s.else_actions
                        if any((p.str_value or "").strip() in names for p in a.params)})
        if placed or own or named:
            raise PlayAsMismatch(f"idle side {side} is not idle: {placed} placed objects, scripts {own}, "
                                 f"named in {named}")


def check_his(gen, buf, his):
    """Raise PlayAsMismatch unless each of the sides udr already gave the general's faction (General.his_sides) is on
    the map with that faction."""
    factions = {r.owner: r.value.strip() for r in mapswap.string_refs(buf) if r.kind == "faction"}
    for side in sorted(his):
        if side not in factions:
            raise PlayAsMismatch(f"his side {side} is not on the map")
        if factions[side].lower() != gen.faction.lower():
            raise PlayAsMismatch(f"his side {side} is not a {gen.faction} side ({factions[side]!r})")


def player_side(gen, buf, kept=frozenset(), idle=frozenset(), his=frozenset()):
    """The player's side: the first side in file order whose faction is the source general's and that is not kept
    (General.kept_sides). It must be the map's human side, the engine's rule (scout_mission.player_side). A side
    that already has the general's faction stops the build (already swapped) unless it is one of the map's idle
    sides (General.idle_sides) and check_idle finds it still idle, or one of the sides udr already gave his faction
    (General.his_sides) and check_his finds it so."""
    refs = [r for r in mapswap.string_refs(buf) if r.kind == "faction"]
    if idle:
        check_idle(gen, buf, idle)
    if his:
        check_his(gen, buf, his)
    if any(r.value.strip().lower() == gen.faction.lower() and r.owner not in idle and r.owner not in his
           for r in refs):
        raise PlayAsMismatch(f"the map already has a {gen.faction} side: already swapped")
    sides = scout_mission.sides_and_teams(mapfile.MapFile(buf))[0]
    missing = sorted(set(kept) - {s.name for s in sides})
    if missing:
        raise PlayAsMismatch(f"kept sides {missing} are not on the map")
    faction = gen.source.faction
    found = [r.owner for r in refs if r.value.strip().lower() == faction.lower() and r.owner not in kept]
    if not found:
        raise PlayAsMismatch(f"expected a {faction} side that is not kept, found none")
    human = scout_mission.player_side(sides, None).name
    if found[0] != human:
        raise PlayAsMismatch(f"the first {faction} side {found[0]} is not the map's human side ({human})")
    return found[0]


def string_owners(buf):
    """{string offset (mapswap.string_refs): the sides that own the string}: a side's faction, that side; a team's unit
    type, the team's owner; a placed object, its team's owner; a script parameter, the sides its line names (a side's
    name, or a team's whose owner counts; compared exactly), else the script's side."""
    sides = {s.name for s in scout_mission.sides_and_teams(mapfile.MapFile(buf))[0]}
    teams = {t: o or "(neutral)" for t, o in mapfile.team_owners(buf).items()}
    out = {}
    for r in mapswap.string_refs(buf):
        if r.kind == "object":
            out[r.offset] = frozenset({teams.get(r.owner, r.owner)})
        elif r.kind != "param":
            out[r.offset] = frozenset({r.owner})
    for s in mapfile.iter_scripts(buf):
        for a in [c for clause in s.conditions for c in clause] + s.actions + s.else_actions:
            named = {v if v in sides else teams[v] for v in (p.str_value for p in a.params) if v in sides or v in teams}
            owners = frozenset(named or {s.side})
            for p in a.params:
                if p.int_offset >= 0:
                    out[p.int_offset + 8] = owners
    return out


def is_kept(owners, kept):
    """Whether a string with these owners (string_owners) belongs to the kept sides; PlayAsMismatch when its line names
    a kept side and another side, so neither swapping nor keeping it would be right."""
    hit, rest = set(owners) & set(kept), set(owners) - set(kept)
    if hit and rest:
        raise PlayAsMismatch(f"one line names kept sides {sorted(hit)} and other sides {sorted(rest)}")
    return bool(hit)


def promotion_sciences(chaos, faction):
    """The sciences on a general's promotion screen: every button of its PurchaseScienceCommandSetRank1/3/8."""
    pt = chaos.ini["PlayerTemplate"].get(faction.lower())
    if not pt:
        raise PlayAsMismatch(f"no PlayerTemplate {faction} in the installed Chaos")
    out = set()
    for key, cs_name in cameo_names._fields(pt["lines"]):
        if not key.startswith("PurchaseScienceCommandSet"):
            continue
        cs = chaos.ini["CommandSet"].get(cs_name.lower())
        if not cs:
            raise PlayAsMismatch(f"{faction}'s {key} {cs_name} is not in the installed Chaos")
        for _slot, button in cameo_names._fields(cs["lines"]):
            if button:
                out.update((cameo_names._first(chaos.ini["CommandButton"], button.split()[0], "Science") or "").split())
    return out


def renamable_sciences(chaos, faction):
    """The sciences a rename may start from: those on a general's promotion screen and their PrerequisiteSciences (a
    step between two levels of one power can be off the screen, like Kassad's Rebel Ambush 2)."""
    screen = promotion_sciences(chaos, faction)
    out = set(screen)
    for science in screen:
        out.update((cameo_names._first(chaos.ini["Science"], science, "PrerequisiteSciences") or "").split())
    return out


def _unlocks(chaos, gen, buf, player, gifts=()):
    """{string offset: "Available"} for the player's locks on a power the source general can't buy but the general
    can. A lock on a science that one of `gifts` renames (Source.gifts) belongs to the gift and keeps udr's value: on
    China09 it hides the spy posts' science, which the Infantry General's own Carpet Bomb has the name of."""
    kwai = {s.lower() for s in promotion_sciences(chaos, gen.source.faction)}
    own = {s.lower() for s in promotion_sciences(chaos, gen.faction)}
    own -= {k.lower() for g in gifts for k in gen.source.gifts[g][1]}
    out = {}
    for s in mapfile.iter_scripts(buf):
        for a in s.actions + s.else_actions:
            if a.name != "PLAYER_SCIENCE_AVAILABILITY" or len(a.params) < 3 or a.params[0].str_value != player:
                continue
            science, avail = a.params[1].str_value.strip().lower(), a.params[2]
            if science not in kwai and science in own and avail.str_value.strip().lower() != UNLOCKED.lower():
                out[avail.int_offset + 8] = _respace(avail.str_value, UNLOCKED)
    return out


def map_gifts(text, gifts=GIFTS):
    """The `gifts` powers (Source.gifts) a map.ini (None: none) gives a building, in their order."""
    given = {p.lower() for mods in lend_lease.map_ini_powers(text).values() for _tag, p in mods}
    return [g for g in gifts if g.lower() in given]


def swap_edits(chaos, gen, buf, gifts=(), kept=frozenset(), idle=frozenset(), his=frozenset()):
    """({string offset: new value}, [(kind, old, new)]) for every source string in the map. A science name in the
    player's science lines is listed with kind "science", a lock set to Available with kind "unlock", and a name of
    one of `gifts` (map_gifts of the map.ini) with kind "gift". Every side with the source's faction gets the
    general's, apart from the kept sides; with kept sides, a faction or source name they own stays, and so does a
    source name in a GLOBAL_ACTIONS line (add_twins adds the general's line after it). idle and his: the map's
    General.idle_sides and General.his_sides (player_side)."""
    player = player_side(gen, buf, kept, idle, his)
    owners = string_owners(buf) if kept else {}
    faction = gen.source.faction.lower()
    unlocks = _unlocks(chaos, gen, buf, player, gifts)
    sciences = {k.lower(): v for k, v in gen.sciences.items()}
    names = {k.lower(): v for g in gifts for k, v in gen.source.gifts[g][1].items()}
    prefix = gen.source.prefix.lower()
    edits, changes = {}, []
    for r in mapswap.string_refs(buf):
        core, kind, new = r.value.strip(), r.kind, None
        source = core.lower().startswith(prefix)
        if kept and (r.kind == "faction" or source) and (
                is_kept(owners[r.offset], kept) or (source and r.kind == "param" and r.action in GLOBAL_ACTIONS)):
            continue
        if r.offset in unlocks:
            kind, new = "unlock", unlocks[r.offset]
        elif r.kind == "faction":
            if core.lower() == faction and r.owner not in kept:
                new = _respace(r.value, gen.faction)
        elif source:
            new = new_name(chaos, gen, r.value)
        elif r.kind == "param" and r.action in SCIENCE_ACTIONS and r.first == player and core.lower() in sciences:
            kind, new = "science", _respace(r.value, sciences[core.lower()])
        elif r.kind == "param" and core.lower() in names and r.first.strip() in (player, core):
            kind, new = "gift", _respace(r.value, names[core.lower()])
        if new is not None and new != r.value:
            edits[r.offset] = new
            changes.append((kind, r.value, new))
    return edits, changes


def play_as(chaos, gen, buf, gifts=(), kept=frozenset(), idle=frozenset(), his=frozenset()):
    """(the map with the source general swapped for the general, [(kind, old, new)]); gifts: map_gifts of the map's
    map.ini; kept: the map's General.kept_sides; idle: its General.idle_sides; his: its General.his_sides."""
    edits, changes = swap_edits(chaos, gen, buf, gifts, kept, idle, his)
    out = mapswap.replace_strings(buf, edits)
    mapswap.check_chunks(out)
    return out, changes


def _one_script(scripts, name):
    found = [s for s in scripts if s.name == name]
    if len(found) != 1:
        raise PlayAsMismatch(f"expected one script {name}, found {len(found)}")
    return found[0]


def add_twins(chaos, gen, buf, kept=frozenset()):
    """(the swapped map with copies of some script lines right after them, [(kind, old, new)]):
    - with kept sides, each GLOBAL_ACTIONS line naming a source thing the general has a version of (kind "lock"): the
      line stays the source's (swap_edits), so the kept sides stay locked, and the copy locks the general's;
    - each TWIN_ACTIONS line naming a General.twins key, the copies above included (kind "twin"): the twin's line
      follows the key's, so it is locked and unlocked exactly when the key is.
    Raises PlayAsMismatch when a twins key sits in any other lock or button line (LOCK_FAMILIES)."""
    prefix = gen.source.prefix.lower()
    twins = {k.lower(): v for k, v in gen.twins.items()}
    inserts, changes = {}, []
    for s in mapfile.iter_scripts(buf):
        for a in s.actions + s.else_actions:
            at = TWIN_ACTIONS.get(a.name)
            for i, p in enumerate(a.params):
                if (p.int_offset >= 0 and p.str_value.strip().lower() in twins and i != at
                        and a.name.startswith(LOCK_FAMILIES)):
                    raise PlayAsMismatch(f"{s.name}: {a.name} names {p.str_value.strip()}: add_twins does not know it")
            if at is None or len(a.params) <= at or a.params[at].int_offset < 0:
                continue
            names = [a.params[at].str_value]
            if kept and a.name in GLOBAL_ACTIONS and names[0].strip().lower().startswith(prefix):
                lock = new_name(chaos, gen, names[0])
                if lock is not None:
                    changes.append(("lock", names[0], lock))
                    names.append(lock)
            copies = names[1:]
            for name in names:
                twin = twins.get(name.strip().lower())
                if twin is not None:
                    new = _respace(name, twin)
                    changes.append(("twin", name, new))
                    copies.append(new)
            if copies:
                inserts[a.type_offset] = [mapswap.action_bytes(buf, a, {at: new}) for new in copies]
    out = mapswap.insert_after(buf, inserts)
    mapswap.check_chunks(out)
    return out, changes


def _inside(point, poly):
    """Whether (x, y) lies inside the polygon (even-odd rule)."""
    x, y = point
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def _truck_parts(gen, buf):
    """(INTRODetonation, the two lines that make the truck's team the player's and civilians' enemy) of China01, after
    checking every name and number truck_fallback relies on is still the way udr wrote it."""
    scripts = list(mapfile.iter_scripts(buf))
    if any(s.name in gen.truck_scripts for s in scripts):
        raise PlayAsMismatch("the map already has the spare-truck scripts")
    if not scripts or scripts[0].side != "(neutral)":
        raise PlayAsMismatch("the first script list is not the neutral side's: the new scripts would run for a player")
    for s in scripts:
        for a in [c for clause in s.conditions for c in clause] + s.actions + s.else_actions:
            if a.name in TRUCK_SPEC and (a.type_value, [p.ptype for p in a.params]) != tuple(TRUCK_SPEC[a.name]):
                raise PlayAsMismatch(f"{s.name}: {a.name} is {a.type_value} {[p.ptype for p in a.params]} on this map")
    det = _one_script(scripts, DETONATION)
    trigger = [[(c.name, [p.str_value for p in c.params]) for c in clause] for clause in det.conditions]
    if ((det.side, det.group, det.active, det.oneshot, det.subroutine, det.difficulties, det.else_actions)
            != ("(neutral)", "INTRO", 1, 1, 0, (1, 1, 1), [])
            or trigger != [[("NAMED_ENTERED_AREA", [TRUCK, BLAST])]]
            or [a.name for a in det.actions] != DETONATION_ACTIONS
            or [p.str_value for p in det.actions[0].params] != [TRUCK, BLAST]
            or [a.params[0].str_value for a in det.actions[2:4]] != SCENE_TIMERS):
        raise PlayAsMismatch(f"{DETONATION} is not udr's: {trigger} {[a.name for a in det.actions]}")
    go = _one_script(scripts, TRUCK_GO)
    enemies = [a for a in go.actions if a.name == "TEAM_SET_OVERRIDE_RELATION_TO_PLAYER"]
    if [[p.str_value or p.int_value for p in a.params] for a in enemies] != [[TRUCK_TEAM, "Player", 0],
                                                                             [TRUCK_TEAM, "PlyrCivilian", 0]]:
        raise PlayAsMismatch(f"{TRUCK_GO} no longer makes {TRUCK_TEAM} the enemy of Player and PlyrCivilian")
    setters = [s.name for s in scripts for a in s.actions + s.else_actions
               if a.name.startswith("SET_") and a.name.endswith("TIMER") and a.params[0].str_value == LAST_SHOT]
    if setters != ["INTROCameraMove10"]:
        raise PlayAsMismatch(f"{LAST_SHOT} is set by {setters}, not only by udr's last camera move")
    placed = [p for p in mapfile.placed(buf) if p.name in (TRUCK, gen.spare)]
    if [(p.name, p.template, p.team) for p in placed] != [(TRUCK, TRUCK_TEMPLATE, TRUCK_TEAM)]:
        raise PlayAsMismatch(f"expected one {TRUCK} ({TRUCK_TEMPLATE} on {TRUCK_TEAM}) and no {gen.spare}: {placed}")
    if any(gen.spare in [p.str_value for p in a.params] for s in scripts for a in s.actions + s.else_actions):
        raise PlayAsMismatch(f"udr's scripts already use the name {gen.spare}")
    spot = mapfile.waypoints(buf).get(SPARE_SPOT, [])
    area = [p for p in mapfile._polygon_triggers(buf) if p.name == BLAST]
    if len(spot) != 1 or len(area) != 1 or not _inside(spot[0][:2], [pt[:2] for pt in area[0].points]):
        raise PlayAsMismatch(f"waypoint {SPARE_SPOT} is not one point inside the one area {BLAST}")
    return det, enemies


def truck_fallback(gen, buf):
    """China01 with the truck scripts added first on the neutral side (see TRUCK_MAPS); udr's scripts stay as they
    are. gen: a General or a TruckNames (the names come from its script_prefix)."""
    _truck_parts(gen, buf)
    buf, m = mapwrite.ensure_names(buf, ["Script", "OrCondition", "Condition", "ScriptAction",
                                         "TIMER_EXPIRED", "SET_MILLISECOND_TIMER", "NAMED_DELETE",
                                         "CREATE_NAMED_ON_TEAM_AT_WAYPOINT", *TRUCK_SPEC])
    det, enemies = _truck_parts(gen, buf)   # read again: the name table grew, so every offset moved
    script = mapwrite.encode_script
    names = gen.truck_scripts
    arrived = script(m, names[0], [("NAMED_ENTERED_AREA", [TRUCK, BLAST])], [("SET_FLAG", [gen.arrived, 1])],
                     oneshot=True, delay=0)
    clock = script(m, names[1], [("TIMER_EXPIRED", [LAST_SHOT])],
                   [("SET_MILLISECOND_TIMER", [gen.late, LATE_SECONDS])], oneshot=True, delay=0)
    late = script(m, names[2], [("TIMER_EXPIRED", [gen.late]), ("FLAG", [gen.arrived, 0])],
                  [("NAMED_DELETE", [TRUCK])], oneshot=True, delay=0)
    spare = script(m, names[3],
                   [("NAMED_DESTROYED", [TRUCK]), ("FLAG", [gen.arrived, 0]), ("TIMER_EXPIRED", [LAST_SHOT])],
                   [("CREATE_NAMED_ON_TEAM_AT_WAYPOINT", [gen.spare, TRUCK_TEMPLATE, TRUCK_TEAM, SPARE_SPOT])],
                   oneshot=True, delay=0)
    # then udr's own lines: the truck's team the enemy of the parade, the attack (on the spare), the rest of his
    # detonation (panic sound off, the flash and end-of-parade timers, the music)
    tail = ([mapswap.action_bytes(buf, a) for a in enemies]
            + [mapwrite.encode_call(m, "ScriptAction", "NAMED_ATTACK_AREA", [gen.spare, BLAST])]
            + [mapswap.action_bytes(buf, a) for a in det.actions[1:]])
    cid, ver, size = struct.unpack_from("<IHi", spare)
    body = spare[10:] + b"".join(tail)
    spare = struct.pack("<IHi", cid, ver, len(body)) + body
    out = mapwrite.insert_scripts(buf, [arrived, clock, late, spare])
    mapswap.check_chunks(out)
    return out


def check_names(chaos, gen):
    """Raise PlayAsMismatch unless every stand-in and science of the general is a Chaos name spelled exactly, each
    rename goes from the source's promotion screen (or a prerequisite of a science on it) to his (the same: Thrax's
    Ambush 2 is a step off his screen, like Kassad's), and the slots udr's scripts put the upgrade buttons in are free
    on his power plant."""
    src = gen.source
    for name in list(gen.stand_ins.values()) + list(gen.sciences.values()):
        if canonical(chaos, name) != name:
            raise PlayAsMismatch(f"{name} is not in the installed Chaos (found {canonical(chaos, name)!r})")
    kwai = {s.lower() for s in renamable_sciences(chaos, src.faction)}
    own = {s.lower() for s in renamable_sciences(chaos, gen.faction)}
    for old, new in gen.sciences.items():
        if old.lower() not in kwai or new.lower() not in own:
            raise PlayAsMismatch(f"{old} -> {new}: renames are only for a power on {src.label}'s promotion screen (or "
                                 f"a step to one) whose {gen.label} version is on {gen.label}'s")
    if not (src.upgrade_slots and gen.power_plant):
        return
    cs_name = cameo_names._first(chaos.ini["Object"], gen.power_plant, "CommandSet")
    cs = chaos.ini["CommandSet"].get((cs_name or "").lower())
    if not cs:
        raise PlayAsMismatch(f"{gen.power_plant} has no CommandSet ({cs_name!r})")
    used = {k.strip() for k, v in cameo_names._fields(cs["lines"]) if v}
    taken = [s for s in src.upgrade_slots if str(s) in used]
    if taken:
        raise PlayAsMismatch(f"{cs_name} slots {taken} are taken: udr's upgrade buttons go there")


def _move_gifts(gen, text):
    """text with each map_gifts power line pointing at the source's power instead, a comment naming udr's at its
    end."""
    gifts = gen.source.gifts
    for gift in map_gifts(text, gifts):
        kwai = gifts[gift][0]
        text = re.sub(rf"(?im)^([ \t]*SpecialPowerTemplate[ \t]*=[ \t]*)({re.escape(gift)})(?!\w)([^\r\n]*)",
                      lambda m: f"{m.group(1)}{kwai}{m.group(3).rstrip()} ; Play as {gen.label}: was {m.group(2)}",
                      text)
        if gift in map_gifts(text, gifts):
            raise ValueError(f"map.ini gives {gift} in a line this build cannot move")
    return text


# a map.ini Object block's first line: "Object <name>" at a line's start, "Object" in any case (comments start ";")
_INI_OBJECT = re.compile(r"(?im)^([ \t]*Object[ \t]+)([^\s;]+)")


def rename_ini_objects(chaos, gen, text):
    """(map.ini text with each Object block of a source thing moved to the general's version, [(old, new)]): udr's
    map.ini can change a source building (USA09: Townes's Command Center builds in 20 s, his War Factory hands out a
    free upgrade), and the copy gives the same to the general's. Every other byte stays; None stays None. Raises
    PlayAsMismatch when he has no version of the thing (a leftover), when his version is not his own (a stand-in
    like the plain Paladin: the block would change it for every side), or when his version already has a block."""
    if text is None:
        return None, []
    prefix = gen.source.prefix.lower()
    have = {m.group(2).lower() for m in _INI_OBJECT.finditer(text)}
    moved = []

    def move(m):
        name = m.group(2)
        if not name.lower().startswith(prefix):
            return m.group(0)
        new = new_name(chaos, gen, name)
        if new is None or not new.lower().startswith(gen.prefix.lower()):
            raise PlayAsMismatch(f"map.ini changes {name}: {gen.label} has no {gen.prefix} version of it ({new})")
        if new.lower() in have:
            raise PlayAsMismatch(f"map.ini already has an Object {new} block next to {name}'s")
        moved.append((name, new))
        return m.group(1) + new

    return _INI_OBJECT.sub(move, text), moved


def fix_map_ini(gen, text, add_block=True, tags=None):
    """map.ini text (None: the map has none) with the side-bar block added at the end (unless add_block is False:
    General.no_fix) and udr's gifts moved to the source's powers (Source.gifts), keeping the file's line endings.
    The block removes tags (None: General.cc_tags; build passes General.tags_for(map)). Without the block, None stays
    None. Raises ValueError when a block of the plain Command Center already names one of the tags (already fixed, or
    changed so a RemoveModule would not find the tag and the map would fail to load), and PlayAsMismatch when the text
    names a source thing outside a comment."""
    src = gen.source
    tags = gen.cc_tags if tags is None else tags
    had = text is not None
    text = text or ""
    for name, lines in lend_lease._object_blocks(text):
        if name.lower() == src.plain_cc.lower():
            named = sorted({t for t in tags for line in lines if re.search(rf"\b{t}\b", line, re.I)})
            if named:
                raise ValueError(f"map.ini already changes {src.plain_cc} {named}")
    kwai = sorted({m.group(0) for line in text.splitlines()
                   for m in re.finditer(rf"\b{re.escape(src.prefix)}\w+", lend_lease._code(line), re.I)})
    if kwai:
        raise PlayAsMismatch(f"map.ini names {src.label} things: {kwai}")
    text = _move_gifts(gen, text)
    if not add_block:
        return text if had else None
    nl = "\n" if "\n" in text and "\r\n" not in text else "\r\n"
    block = nl.join(gen._block(tags)) + nl
    if not text:
        return block
    return text + ("" if text.endswith("\n") else nl) + nl + block


def check_gifts(chaos, gen):
    """Raise PlayAsMismatch unless every Source.gifts move is still needed and right: udr's power shares a type with a
    power on the general's side bar, the source's power has a type none there has, and the names move udr's science
    and buttons to the source's."""
    src = gen.source
    bar = {lend_lease.power_type(chaos, p) for p in lend_lease.side_bar_powers(chaos, gen.side_bar)}
    sp, cb = chaos.ini["SpecialPower"], chaos.ini["CommandButton"]
    for old, (new, names) in src.gifts.items():
        if lend_lease.power_type(chaos, old) not in bar:
            raise PlayAsMismatch(f"{old} no longer shares a type with a power on {gen.label}'s side bar: the move is "
                                 f"not needed")
        if sp.get(new.lower(), {}).get("name") != new or lend_lease.power_type(chaos, new) in bar:
            raise PlayAsMismatch(f"{old} -> {new}: {src.label}'s power must be a Chaos power whose type no "
                                 f"{gen.label} side-bar power has")
        science = cameo_names._first(sp, old, "RequiredScience")
        if names.get(science) != cameo_names._first(sp, new, "RequiredScience"):
            raise PlayAsMismatch(f"{old} -> {new}: the names must move its science {science} to {new}'s")
        buttons = {k: v for k, v in names.items() if k != science}
        if not buttons or any(cameo_names._first(cb, k, "SpecialPower") != old
                              or cameo_names._first(cb, v, "SpecialPower") != new for k, v in buttons.items()):
            raise PlayAsMismatch(f"{old} -> {new}: the other names must be buttons of the two powers: {buttons}")
        for name in names.values():
            if canonical(chaos, name) != name:
                raise PlayAsMismatch(f"{name} is not in the installed Chaos (found {canonical(chaos, name)!r})")


def check_twins(chaos, gen):
    """Raise PlayAsMismatch unless every General.twins pair is two Chaos names spelled exactly, of one kind: two
    objects, or two buttons on the twin builder's CommandSet whose objects are a twins pair."""
    obj, cb = chaos.ini["Object"], chaos.ini["CommandButton"]
    for name in [n for pair in gen.twins.items() for n in pair]:
        if canonical(chaos, name) != name:
            raise PlayAsMismatch(f"twin name {name} is not in the installed Chaos (found {canonical(chaos, name)!r})")
    cs_name = cameo_names._first(obj, gen.twin_builder, "CommandSet")
    cs = chaos.ini["CommandSet"].get((cs_name or "").lower())
    if not cs:
        raise PlayAsMismatch(f"{gen.twin_builder} has no CommandSet ({cs_name!r})")
    on_set = {v.split()[0].lower() for _k, v in cameo_names._fields(cs["lines"]) if v}
    for old, new in gen.twins.items():
        if old.lower() in obj and new.lower() in obj:
            continue
        if not (old.lower() in cb and new.lower() in cb):
            raise PlayAsMismatch(f"twins {old} -> {new}: not two objects or two buttons")
        for button in (old, new):
            if button.lower() not in on_set:
                raise PlayAsMismatch(f"{button} is not on {gen.twin_builder}'s {cs_name}")
        built = [cameo_names._first(cb, b, "Object") for b in (old, new)]
        if gen.twins.get(built[0]) != built[1]:
            raise PlayAsMismatch(f"twins {old} -> {new} build {built}, not a twins pair of objects")


def check_chaos(chaos, gen):
    """Raise PlayAsMismatch unless the installed Chaos still looks the way the general's table was written for: the
    names exist, the plain Command Center holds the table's powers at its tags, those are his only side-bar clashes
    (apart from General.own_clashes, which stay), each map's own tags are some of them, and the Source.gifts moves are
    right."""
    check_names(chaos, gen)
    check_gifts(chaos, gen)
    if gen.twins:
        check_twins(chaos, gen)
    for src_name in gen.idle_sides:
        if src_name not in gen.source.maps:
            raise PlayAsMismatch(f"idle_sides names {src_name!r}: not one of {gen.source.label}'s maps")
    for src_name in gen.his_sides:
        if src_name not in gen.source.maps:
            raise PlayAsMismatch(f"his_sides names {src_name!r}: not one of {gen.source.label}'s maps")
    for src_name, tags in gen.map_cc_tags.items():
        if src_name not in gen.source.maps or src_name in gen.no_fix:
            raise PlayAsMismatch(f"map_cc_tags names {src_name!r}: not one of {gen.source.label}'s maps, or no_fix")
        wrong = [(t, p) for t, p in tags.items() if gen.cc_tags.get(t) != p]
        if not tags or wrong:
            raise PlayAsMismatch(f"{src_name}: map_cc_tags {tags} must be some of cc_tags {gen.cc_tags} ({wrong})")
    cc = gen.source.plain_cc
    mods = lend_lease.power_modules(chaos, cc)
    for tag, power in gen.cc_tags.items():
        held = [p for t, p in mods if (t or "").lower() == tag.lower()]
        if held != [power]:
            raise PlayAsMismatch(f"{cc} {tag} holds {held}, not [{power}]: RemoveModule would take the wrong module")
    both = [cc, gen.own_cc]
    clashes = lend_lease.side_bar_clashes(chaos, both, side_bar=gen.side_bar)
    if clashes != gen.expected_clashes:
        raise PlayAsMismatch(f"{gen.label}'s side-bar clashes changed: {clashes}")
    left = lend_lease.side_bar_clashes(chaos, both, removed={cc: set(gen.cc_tags)}, side_bar=gen.side_bar)
    if left != list(gen.own_clashes):
        raise PlayAsMismatch(f"side-bar clashes left after the fix: {left} (the table's own: {gen.own_clashes})")


def _ini_lines(text, key):
    """[(object, words after "key")] of a map.ini's Object blocks (comments cut off); key is matched in any case."""
    out = []
    for name, lines in lend_lease._object_blocks(text):
        for line in lines:
            k, eq, value = line.partition("=")
            words = (value if eq else line).split()
            if eq and k.strip().lower() == key.lower():
                out.append((name, words))
            elif not eq and words and words[0].lower() == key.lower():
                out.append((name, words[1:]))
    return out


def _capturable(chaos, obj, ini_kinds):
    """Whether obj has KindOf CAPTURABLE after a map.ini's KindOf lines for it (a "+X"/"-X" line changes Chaos's
    flags, any other line replaces them)."""
    words = set((cameo_names._first(chaos.ini["Object"], obj, "KindOf") or "").upper().split())
    for name, line in ini_kinds:
        if name.lower() != obj.lower():
            continue
        if line and line[0][0] not in "+-":
            words = set()
        for w in line:
            (words.discard if w.startswith("-") else words.add)(w.lstrip("+-").upper())
    return "CAPTURABLE" in words


def may_own(chaos, buf, ini, side):
    """Templates of what a side can come to own on a map besides its own builds: objects placed on its teams or on the
    teams of a side handed to it whole (TRANSFER_SIDE), objects and team units a script hands to it (HAND_OVERS), and
    placed objects it can capture (KindOf CAPTURABLE, with the map.ini's changes)."""
    given, sides = {"team": set(), "name": set()}, {side}
    for s in mapfile.iter_scripts(buf):
        for a in s.actions + s.else_actions:
            if a.name in HAND_OVERS and len(a.params) > 1 and a.params[1].str_value == side:
                given[HAND_OVERS[a.name]].add(a.params[0].str_value)
            elif a.name == TRANSFER_SIDE and len(a.params) > 1 and a.params[1].str_value == side:
                sides.add(a.params[0].str_value)
    owners, kinds = mapfile.team_owners(buf), _ini_lines(ini, "KindOf")
    placed = mapfile.placed(buf)
    out = {o.template for o in placed
           if owners.get(o.team, o.team) in sides or o.team in given["team"] or o.name in given["name"]}
    out |= {t for t in {o.template for o in placed} - out if _capturable(chaos, t, kinds)}
    teams = mapfile.teams(buf)
    for team in given["team"]:
        out |= {v.strip() for k, v in teams.get(team, {}).items() if k in mapswap.TEAM_UNITS and v.strip()}
    return out


def new_clashes(chaos, gen, before, before_ini, after, after_ini, kept=frozenset(), idle=frozenset(),
                his=frozenset()):
    """[(the general's side-bar power, object, the other power it would fire)] for each side-bar clash the copy gives
    the player that udr's map did not give the source general (the same object with a power of the same type), over
    everything the
    player can come to own (may_own) and its own Command Center, apart from General.own_clashes (Chaos's own, in every
    game of his). kept: the map's General.kept_sides; idle: its General.idle_sides; his: its General.his_sides."""
    player = player_side(gen, before, kept, idle, his)

    def clashes(buf, ini, cc, side_bar):
        removed = {}
        for name, words in _ini_lines(ini, "RemoveModule"):
            removed.setdefault(name, set()).update(words[:1])
        return lend_lease.side_bar_clashes(chaos, may_own(chaos, buf, ini, player) | {cc}, removed,
                                           lend_lease.map_ini_powers(ini), side_bar)

    had = {(obj.lower(), lend_lease.power_type(chaos, other))
           for _p, obj, other in clashes(before, before_ini, gen.source.own_cc, gen.source.side_bar)}
    return [c for c in clashes(after, after_ini, gen.own_cc, gen.side_bar)
            if (c[1].lower(), lend_lease.power_type(chaos, c[2])) not in had and c not in gen.own_clashes]


def build(gen, maps, src_name, out_name, chaos):
    """Write Maps\\<out_name>\\ from Maps\\<src_name>\\ and return its path."""
    source = gen.source
    src = mapcopy.source_folder(maps, src_name)
    with open(os.path.join(src, src_name + ".map"), "rb") as f:
        buf = mapfile.decompress_map(f.read())
    lines = []
    if src_name in source.drain:
        buf, drained = no_drain.stop_drain(buf)
        lines.append(f"opinion drain off: {len(drained)} scripts")
    src_ini = mapcopy.read_map_ini(src)
    gifts = map_gifts(src_ini, source.gifts)
    kept = gen.kept_sides.get(src_name, frozenset())
    idle = gen.idle_sides.get(src_name, frozenset())
    his = gen.his_sides.get(src_name, frozenset())
    new, changes = play_as(chaos, gen, buf, gifts, kept, idle, his)
    new, added = add_twins(chaos, gen, new, kept)
    twins = sum(1 for kind, _old, _new in added if kind == "twin")
    if twins != gen.twin_lines.get(src_name, 0):
        raise PlayAsMismatch(f"{src_name}: {twins} twin lines, the table expects {gen.twin_lines.get(src_name, 0)} "
                             f"(udr's lines for {', '.join(gen.twins)} are not where they were)")
    if src_name in source.truck_maps:
        new = truck_fallback(gen, new)
    add_block = src_name not in gen.no_fix
    tags = gen.tags_for(src_name)
    moved_ini, moved = rename_ini_objects(chaos, gen, src_ini)
    ini = fix_map_ini(gen, moved_ini, add_block, tags)
    if src_name in truck_win.MAPS:
        ini = truck_win.add(ini)
    if src_name in sentry_win.MAPS:
        ini = sentry_win.add(ini)
    clashes = new_clashes(chaos, gen, buf, src_ini, new, ini, kept, idle, his)
    accepted = gen.accepted_clashes.get(src_name, [])
    extra = [c for c in clashes if c not in accepted]
    if extra:
        raise PlayAsMismatch(f"{src_name}: the copy gives the player side-bar clashes {source.label} did not have: "
                             f"{extra}")
    gone = [c for c in accepted if c not in clashes]
    if gone:
        raise PlayAsMismatch(f"{src_name}: accepted side-bar clashes no longer happen (Chaos or the map changed): "
                             f"{gone}")
    dst = mapcopy.write_copy(maps, src_name, out_name, new, ini)   # uncompressed CkMp; the game reads both kinds
    counts = collections.Counter(kind for kind, _old, _new in changes + added)
    lines.append(", ".join(f"{counts[k]} {k}" for k in KIND_ORDER if counts[k] and k not in ("lock", "twin"))
                 + " strings swapped")
    if added:
        lines.append(f"lines added after udr's: {counts['lock']} lock, {counts['twin']} twin "
                     f"({', '.join(sorted({new.strip() for _k, _old, new in added}))})")
    if kept:
        lines.append(f"kept {source.label}'s: {', '.join(sorted(kept))}")
    if idle:
        lines.append(f"idle {gen.label} sides udr never uses, left as they are: {', '.join(sorted(idle))}")
    if his:
        lines.append(f"{gen.label} sides udr made, kept as they are: {', '.join(sorted(his))}")
    if src_name in source.truck_maps:
        lines.append(f"intro: spare nuke truck ({len(gen.truck_scripts)} scripts)")
    if moved:
        lines.append(f"map.ini: Object blocks moved to {gen.label}'s: "
                     + ", ".join(f"{old} -> {new}" for old, new in moved))
    if add_block:
        lines.append(f"map.ini: {source.plain_cc} without {', '.join(tags)}")
    elif not gen.cc_tags:
        lines.append("map.ini: no side-bar block needed")
    else:
        lines.append(f"map.ini: no side-bar block ({source.plain_cc} keeps "
                     f"{', '.join(f'{t} {p}' for t, p in gen.cc_tags.items())})")
    if src_name in truck_win.MAPS:
        lines.append("map.ini: Command Trucks no longer count as buildings (the win check)")
    if src_name in sentry_win.MAPS:
        lines.append("map.ini: sentry guns no longer count as buildings (the win check)")
    lines += [f"map.ini: {g} moved to {source.gifts[g][0]}" for g in gifts]
    lines += [f"side bar: accepted after a capture: {power} vs {obj}'s {other}" for power, obj, other in accepted]
    lines += [f"side bar: Chaos's own clash (every {gen.label} game): {power} vs {obj}'s {other}"
              for power, obj, other in gen.own_clashes]
    for line in lines:
        print(" -", line)
    print("wrote", dst)
    return dst


def missing_sources(gen, maps):
    """The general's source maps found neither in Maps nor in a backup next to it (mapcopy.source_folder)."""
    return [s for s, _o in gen.copies if not os.path.exists(os.path.join(mapcopy.source_folder(maps, s), s + ".map"))]


def main(gen, argv=None, description=None):
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--maps", default=MAPS_DIR)
    args = ap.parse_args(argv)
    missing = missing_sources(gen, args.maps)
    if missing:
        raise SystemExit(f"source maps not found in {args.maps}: {missing}")
    chaos = lend_lease.load_chaos()
    check_chaos(chaos, gen)
    for src_name, out_name in gen.copies:
        build(gen, args.maps, src_name, out_name, chaos)

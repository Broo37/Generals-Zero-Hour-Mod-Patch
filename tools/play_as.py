"""Copies of udr's China Chaos Tank missions where the player is another China general instead of Kwai (Tank General).

One table per general (`General`): build_play_as_tao.py (Tao, the Nuke General) and build_play_as_infantry.py (the
Infantry General). Each copy "China0N Chaos Tank - <label>" in the user's Maps folder gets:
- the player's side switched to the general's faction (his rank tree, side bar and general powers);
- every Kwai thing on the map turned into his, whoever owns it: placed objects, team unit lists and script
  parameters. Tank_X becomes <prefix>X, or a stand-in where he has no twin;
- the rank-power names in the player's science locks and grants switched to his;
- (build part) a map.ini block that makes his side-bar powers work, and on China10 the opinion drain switched off;
- on China09, udr's spy-post carpet bomb moved to Kwai's carpet bomb, so it stays the spy posts' own power;
- on China01, a spare nuke truck for the intro when udr's truck dies before its blast area (truck_fallback).
The build stops when a copy would give the player a side-bar clash Kwai did not have (new_clashes), unless the
general's table accepts that clash on that map.

udr's own folders are only read. See docs/play-as-tao.md and docs/play-as-infantry.md.
"""
import argparse
import collections
import dataclasses
import os
import re
import struct

import build_china10_no_drain as no_drain
import build_lend_lease_fix as lend_lease
from tools import cameo_names, mapcopy, mapfile, mapswap, mapwrite

MAPS_DIR = lend_lease.MAPS_DIR
SOURCES = tuple(f"China{n:02d} Chaos Tank" for n in range(1, 13))
KWAI = "FactionChinaTankGeneral"

LEFTOVERS = {"Tank_ChinaIndustrialPlant"}  # a civilian building in China06; no other China general has one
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
KIND_ORDER = ("faction", "object", "team_unit", "param", "science", "unlock", "gift")


class PlayAsMismatch(Exception):
    """The map or the installed Chaos is not what this build was written for."""


@dataclasses.dataclass(frozen=True)
class General:
    """One general's table. Names are Chaos's exact spelling."""
    label: str              # "Tao": the copy is "<source> - Tao"; also in messages and map.ini comments
    faction: str            # his PlayerTemplate
    prefix: str             # his object prefix: Tank_X becomes prefix + X when Chaos has it
    stand_ins: dict         # {Kwai name: his stand-in} for Kwai things with no twin
    sciences: dict          # {Kwai science: his}, only in the player's science lines; each from Kwai's promotion
                            # screen to his
    power_plant: str        # where udr's scripts put the two upgrade buttons (UPGRADE_SLOTS)
    own_cc: str             # his Command Center
    side_bar: str           # his SpecialPowerShortcutCommandSet
    cc_tags: dict           # {plain CC module tag: the power it holds} the map.ini removes
    expected_clashes: list  # [(his side-bar power, CC, the plain CC power)] before the fix
    fix_comment: str        # the first line of the map.ini block
    script_prefix: str      # names of the China01 truck scripts, flag, timer and spare truck
    accepted_clashes: dict = dataclasses.field(default_factory=dict)  # {source map: [(power, object, other power)]}

    @property
    def suffix(self):
        return " - " + self.label

    @property
    def copies(self):
        return tuple((src, src + self.suffix) for src in SOURCES)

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

    @property
    def fix(self):
        return (self.fix_comment, f"Object {CC}", *(f"  RemoveModule {tag}" for tag in self.cc_tags), "End")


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
    """The general's name for a Kwai string (Tank_...), whitespace kept; None for a leftover he has no version of."""
    core = raw.strip()
    if not core.lower().startswith("tank_"):
        raise ValueError(f"not a Kwai name: {raw!r}")
    name = canonical(chaos, core)
    if name is None:
        raise PlayAsMismatch(f"{core!r} is not a name in the installed Chaos")
    if name.lower() in {k.lower() for k in LEFTOVERS}:
        return None
    stand_ins = {k.lower(): v for k, v in gen.stand_ins.items()}
    target = stand_ins.get(name.lower()) or canonical(chaos, gen.prefix + name[len("Tank_"):])
    if target is None:
        raise PlayAsMismatch(f"{name} has no {gen.prefix} twin and no stand-in")
    return _respace(raw, target)


def player_side(gen, buf):
    """The name of the one side whose faction is Kwai's."""
    refs = [r for r in mapswap.string_refs(buf) if r.kind == "faction"]
    if any(r.value.strip().lower() == gen.faction.lower() for r in refs):
        raise PlayAsMismatch(f"the map already has a {gen.faction} side: already swapped")
    kwai = [r.owner for r in refs if r.value.strip().lower() == KWAI.lower()]
    if len(kwai) != 1:
        raise PlayAsMismatch(f"expected one {KWAI} side, found {len(kwai) or 'none'}: {kwai}")
    return kwai[0]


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


def _unlocks(chaos, gen, buf, player, gifts=()):
    """{string offset: "Available"} for the player's locks on a power Kwai can't buy but the general can. A lock on a
    science that one of `gifts` renames (GIFTS) belongs to the gift and keeps udr's value: on China09 it hides the
    spy posts' science, which the Infantry General's own Carpet Bomb has the name of."""
    kwai = {s.lower() for s in promotion_sciences(chaos, KWAI)}
    own = {s.lower() for s in promotion_sciences(chaos, gen.faction)}
    own -= {k.lower() for g in gifts for k in GIFTS[g][1]}
    out = {}
    for s in mapfile.iter_scripts(buf):
        for a in s.actions + s.else_actions:
            if a.name != "PLAYER_SCIENCE_AVAILABILITY" or len(a.params) < 3 or a.params[0].str_value != player:
                continue
            science, avail = a.params[1].str_value.strip().lower(), a.params[2]
            if science not in kwai and science in own and avail.str_value.strip().lower() != UNLOCKED.lower():
                out[avail.int_offset + 8] = _respace(avail.str_value, UNLOCKED)
    return out


def map_gifts(text):
    """The GIFTS powers a map.ini (None: none) gives a building, in GIFTS order."""
    given = {p.lower() for mods in lend_lease.map_ini_powers(text).values() for _tag, p in mods}
    return [g for g in GIFTS if g.lower() in given]


def swap_edits(chaos, gen, buf, gifts=()):
    """({string offset: new value}, [(kind, old, new)]) for every Kwai string in the map. A science name in the
    player's science lines is listed with kind "science", a lock set to Available with kind "unlock", and a name of
    one of `gifts` (map_gifts of the map.ini) with kind "gift"."""
    player = player_side(gen, buf)
    unlocks = _unlocks(chaos, gen, buf, player, gifts)
    sciences = {k.lower(): v for k, v in gen.sciences.items()}
    names = {k.lower(): v for g in gifts for k, v in GIFTS[g][1].items()}
    edits, changes = {}, []
    for r in mapswap.string_refs(buf):
        core, kind, new = r.value.strip(), r.kind, None
        if r.offset in unlocks:
            kind, new = "unlock", unlocks[r.offset]
        elif r.kind == "faction":
            if r.owner == player:
                new = _respace(r.value, gen.faction)
        elif core.lower().startswith("tank_"):
            new = new_name(chaos, gen, r.value)
        elif r.kind == "param" and r.action in SCIENCE_ACTIONS and r.first == player and core.lower() in sciences:
            kind, new = "science", _respace(r.value, sciences[core.lower()])
        elif r.kind == "param" and core.lower() in names and r.first.strip() in (player, core):
            kind, new = "gift", _respace(r.value, names[core.lower()])
        if new is not None and new != r.value:
            edits[r.offset] = new
            changes.append((kind, r.value, new))
    return edits, changes


def play_as(chaos, gen, buf, gifts=()):
    """(the map with Kwai swapped for the general, [(kind, old, new)]); gifts: map_gifts of the map's map.ini."""
    edits, changes = swap_edits(chaos, gen, buf, gifts)
    out = mapswap.replace_strings(buf, edits)
    mapswap.check_chunks(out)
    return out, changes


def _one_script(scripts, name):
    found = [s for s in scripts if s.name == name]
    if len(found) != 1:
        raise PlayAsMismatch(f"expected one script {name}, found {len(found)}")
    return found[0]


def _raw_action(buf, action):
    """The whole ScriptAction chunk of a parsed action, header included, as the map holds it."""
    size = struct.unpack_from("<i", buf, action.type_offset - 4)[0]
    return buf[action.type_offset - 10:action.type_offset + size]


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
    """China01 with the general's truck scripts added first on the neutral side (see TRUCK_MAPS); udr's scripts stay
    as they are."""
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
    tail = ([_raw_action(buf, a) for a in enemies]
            + [mapwrite.encode_call(m, "ScriptAction", "NAMED_ATTACK_AREA", [gen.spare, BLAST])]
            + [_raw_action(buf, a) for a in det.actions[1:]])
    cid, ver, size = struct.unpack_from("<IHi", spare)
    body = spare[10:] + b"".join(tail)
    spare = struct.pack("<IHi", cid, ver, len(body)) + body
    out = mapwrite.insert_scripts(buf, [arrived, clock, late, spare])
    mapswap.check_chunks(out)
    return out


def check_names(chaos, gen):
    """Raise PlayAsMismatch unless every stand-in and science of the general is a Chaos name spelled exactly, each
    rename goes from Kwai's promotion screen to his, and the slots udr's scripts put the upgrade buttons in are free on
    his power plant."""
    for name in list(gen.stand_ins.values()) + list(gen.sciences.values()):
        if canonical(chaos, name) != name:
            raise PlayAsMismatch(f"{name} is not in the installed Chaos (found {canonical(chaos, name)!r})")
    kwai = {s.lower() for s in promotion_sciences(chaos, KWAI)}
    own = {s.lower() for s in promotion_sciences(chaos, gen.faction)}
    for old, new in gen.sciences.items():
        if old.lower() not in kwai or new.lower() not in own:
            raise PlayAsMismatch(f"{old} -> {new}: renames are only for a power on Kwai's promotion screen whose "
                                 f"{gen.label} version is on {gen.label}'s")
    cs_name = cameo_names._first(chaos.ini["Object"], gen.power_plant, "CommandSet")
    cs = chaos.ini["CommandSet"].get((cs_name or "").lower())
    if not cs:
        raise PlayAsMismatch(f"{gen.power_plant} has no CommandSet ({cs_name!r})")
    used = {k.strip() for k, v in cameo_names._fields(cs["lines"]) if v}
    taken = [s for s in UPGRADE_SLOTS if str(s) in used]
    if taken:
        raise PlayAsMismatch(f"{cs_name} slots {taken} are taken: udr's upgrade buttons go there")


def _move_gifts(gen, text):
    """text with each map_gifts power line pointing at Kwai's power instead, a comment naming udr's at its end."""
    for gift in map_gifts(text):
        kwai = GIFTS[gift][0]
        text = re.sub(rf"(?im)^([ \t]*SpecialPowerTemplate[ \t]*=[ \t]*)({re.escape(gift)})(?!\w)([^\r\n]*)",
                      lambda m: f"{m.group(1)}{kwai}{m.group(3).rstrip()} ; Play as {gen.label}: was {m.group(2)}",
                      text)
        if gift in map_gifts(text):
            raise ValueError(f"map.ini gives {gift} in a line this build cannot move")
    return text


def fix_map_ini(gen, text):
    """map.ini text (None: the map has none) with the side-bar block added at the end and udr's gifts moved to Kwai's
    powers (GIFTS), keeping the file's line endings. Raises ValueError when a ChinaCommandCenter block already names
    one of the tags (already fixed, or changed so a RemoveModule would not find the tag and the map would fail to
    load), and PlayAsMismatch when the text names a Kwai thing outside a comment."""
    text = text or ""
    for name, lines in lend_lease._object_blocks(text):
        if name.lower() == CC.lower():
            named = sorted({t for t in gen.cc_tags for line in lines if re.search(rf"\b{t}\b", line, re.I)})
            if named:
                raise ValueError(f"map.ini already changes {CC} {named}")
    kwai = sorted({m.group(0) for line in text.splitlines()
                   for m in re.finditer(r"\bTank_\w+", lend_lease._code(line), re.I)})
    if kwai:
        raise PlayAsMismatch(f"map.ini names Kwai things: {kwai}")
    text = _move_gifts(gen, text)
    nl = "\n" if "\n" in text and "\r\n" not in text else "\r\n"
    block = nl.join(gen.fix) + nl
    if not text:
        return block
    return text + ("" if text.endswith("\n") else nl) + nl + block


def check_gifts(chaos, gen):
    """Raise PlayAsMismatch unless every GIFTS move is still needed and right: udr's power shares a type with a power
    on the general's side bar, Kwai's power has a type none there has, and the names move udr's science and buttons to
    Kwai's."""
    bar = {lend_lease.power_type(chaos, p) for p in lend_lease.side_bar_powers(chaos, gen.side_bar)}
    sp, cb = chaos.ini["SpecialPower"], chaos.ini["CommandButton"]
    for old, (new, names) in GIFTS.items():
        if lend_lease.power_type(chaos, old) not in bar:
            raise PlayAsMismatch(f"{old} no longer shares a type with a power on {gen.label}'s side bar: the move is "
                                 f"not needed")
        if sp.get(new.lower(), {}).get("name") != new or lend_lease.power_type(chaos, new) in bar:
            raise PlayAsMismatch(f"{old} -> {new}: Kwai's power must be a Chaos power whose type no {gen.label} "
                                 f"side-bar power has")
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


def check_chaos(chaos, gen):
    """Raise PlayAsMismatch unless the installed Chaos still looks the way the general's table was written for: the
    names exist, the plain Command Center holds the table's powers at its tags, those are his only side-bar clashes,
    and the GIFTS moves are right."""
    check_names(chaos, gen)
    check_gifts(chaos, gen)
    mods = lend_lease.power_modules(chaos, CC)
    for tag, power in gen.cc_tags.items():
        held = [p for t, p in mods if (t or "").lower() == tag.lower()]
        if held != [power]:
            raise PlayAsMismatch(f"{CC} {tag} holds {held}, not [{power}]: RemoveModule would take the wrong module")
    both = [CC, gen.own_cc]
    clashes = lend_lease.side_bar_clashes(chaos, both, side_bar=gen.side_bar)
    if clashes != gen.expected_clashes:
        raise PlayAsMismatch(f"{gen.label}'s side-bar clashes changed: {clashes}")
    left = lend_lease.side_bar_clashes(chaos, both, removed={CC: set(gen.cc_tags)}, side_bar=gen.side_bar)
    if left:
        raise PlayAsMismatch(f"side-bar clashes left after the fix: {left}")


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
    """Templates of what a side can come to own on a map besides its own builds: objects placed on its teams, objects
    and team units a script hands to it (HAND_OVERS), and placed objects it can capture (KindOf CAPTURABLE, with the
    map.ini's changes)."""
    given = {"team": set(), "name": set()}
    for s in mapfile.iter_scripts(buf):
        for a in s.actions + s.else_actions:
            if a.name in HAND_OVERS and len(a.params) > 1 and a.params[1].str_value == side:
                given[HAND_OVERS[a.name]].add(a.params[0].str_value)
    owners, kinds = mapfile.team_owners(buf), _ini_lines(ini, "KindOf")
    placed = mapfile.placed(buf)
    out = {o.template for o in placed
           if owners.get(o.team, o.team) == side or o.team in given["team"] or o.name in given["name"]}
    out |= {t for t in {o.template for o in placed} - out if _capturable(chaos, t, kinds)}
    teams = mapfile.teams(buf)
    for team in given["team"]:
        out |= {v.strip() for k, v in teams.get(team, {}).items() if k in mapswap.TEAM_UNITS and v.strip()}
    return out


def new_clashes(chaos, gen, before, before_ini, after, after_ini):
    """[(the general's side-bar power, object, the other power it would fire)] for each side-bar clash the copy gives
    the player that udr's map did not give Kwai (the same object with a power of the same type), over everything the
    player can come to own (may_own) and its own Command Center."""
    player = player_side(gen, before)

    def clashes(buf, ini, cc, side_bar):
        removed = {}
        for name, words in _ini_lines(ini, "RemoveModule"):
            removed.setdefault(name, set()).update(words[:1])
        return lend_lease.side_bar_clashes(chaos, may_own(chaos, buf, ini, player) | {cc}, removed,
                                           lend_lease.map_ini_powers(ini), side_bar)

    had = {(obj.lower(), lend_lease.power_type(chaos, other))
           for _p, obj, other in clashes(before, before_ini, lend_lease.TANK_CC, lend_lease.SIDE_BAR)}
    return [c for c in clashes(after, after_ini, gen.own_cc, gen.side_bar)
            if (c[1].lower(), lend_lease.power_type(chaos, c[2])) not in had]


def build(gen, maps, src_name, out_name, chaos):
    """Write Maps\\<out_name>\\ from Maps\\<src_name>\\ and return its path."""
    src = os.path.join(maps, src_name)
    with open(os.path.join(src, src_name + ".map"), "rb") as f:
        buf = mapfile.decompress_map(f.read())
    lines = []
    if src_name in DRAIN:
        buf, drained = no_drain.stop_drain(buf)
        lines.append(f"opinion drain off: {len(drained)} scripts")
    src_ini = mapcopy.read_map_ini(src)
    gifts = map_gifts(src_ini)
    new, changes = play_as(chaos, gen, buf, gifts)
    if src_name in TRUCK_MAPS:
        new = truck_fallback(gen, new)
    ini = fix_map_ini(gen, src_ini)
    clashes = new_clashes(chaos, gen, buf, src_ini, new, ini)
    accepted = gen.accepted_clashes.get(src_name, [])
    extra = [c for c in clashes if c not in accepted]
    if extra:
        raise PlayAsMismatch(f"{src_name}: the copy gives the player side-bar clashes Kwai did not have: {extra}")
    gone = [c for c in accepted if c not in clashes]
    if gone:
        raise PlayAsMismatch(f"{src_name}: accepted side-bar clashes no longer happen (Chaos or the map changed): "
                             f"{gone}")
    dst = mapcopy.write_copy(maps, src_name, out_name, new, ini)   # uncompressed CkMp; the game reads both kinds
    counts = collections.Counter(kind for kind, _old, _new in changes)
    lines.append(", ".join(f"{counts[k]} {k}" for k in KIND_ORDER if counts[k]) + " strings swapped")
    if src_name in TRUCK_MAPS:
        lines.append(f"intro: spare nuke truck ({len(gen.truck_scripts)} scripts)")
    lines.append(f"map.ini: {CC} without {', '.join(gen.cc_tags)}")
    lines += [f"map.ini: {g} moved to {GIFTS[g][0]}" for g in gifts]
    lines += [f"side bar: accepted after a capture: {power} vs {obj}'s {other}" for power, obj, other in accepted]
    for line in lines:
        print(" -", line)
    print("wrote", dst)
    return dst


def main(gen, argv=None, description=None):
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--maps", default=MAPS_DIR)
    args = ap.parse_args(argv)
    missing = [s for s, _o in gen.copies if not os.path.exists(os.path.join(args.maps, s, s + ".map"))]
    if missing:
        raise SystemExit(f"source maps not found in {args.maps}: {missing}")
    chaos = lend_lease.load_chaos()
    check_chaos(chaos, gen)
    for src_name, out_name in gen.copies:
        build(gen, args.maps, src_name, out_name, chaos)

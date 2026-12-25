"""Soft copies of USA11 for every USA general: udr's Chaos Laser map ("USA11 Chaos Laser - Unlocked"), the user's call
2026-12-24/25 after losing it again and again ("lets plan the soft one bro", then the list below, then "Start the
plan"), and our three play-as copies of that map (Air Force, Super Weapon, Armor; "the soft map is good, so can you ...
build for each general usa bro?", 2026-12-25). The play-as copies keep udr's script names, objects and map.ini, so all
four get exactly the same changes.

What a copy changes (everything else is the source's):

1. Rebel Ambush off: "Use Rebel Ambush01-03" and their six "Re-enable" scripts are flagged for no difficulty
   (ScriptEngine::executeScript skips a script not flagged for the current difficulty).
2. Medium clocks. udr flagged the Easy, Normal and Hard clock scripts for every level, so the last one to run (Hard)
   won: hunting groups and the city woke at 300 s. Here all three hold the Normal value (600 s). The vehicle-wave
   clocks get the Normal values too (360 s, then 300 s), though in udr's map the scripts that turn those clocks into
   waves are subroutines nobody calls, so they may never have run.
3. udr's own trip wires off: "karl on  !" (Karl gun countdown + Anthrax Bomb, Skydiver Bomb, Sneak Attack) and
   "ALL OUT !" (every GLA unit hunts). "!gla upgrade" stops the Karl countdown at the start and nothing else starts it.
4. The Scud Storm countdown starts on its clock only (1200 s on Normal; the Hard clock now holds 1200 too): the
   "player has seen it" branch asks about an object that does not exist, which the engine reads as "not seen".
5. Home oil derricks OilDerrik_01 and OilDerrik_13: no booby trap (the action now names a team that does not exist)
   and the three Demo Traps beside them are gone (their template name is one the game does not know, so
   GameLogic::startNewGame skips them).
6. Centre and lower bridges gone: their two end points lose the bridge-point flags, so neither W3DBridgeBuffer nor
   the logic side makes a bridge of them. The north bridge stays.
7. Airships stay home: the Airship slot in the two attack teams that carry one gets min/max 0 (Team.cpp keeps a slot
   only when max > 0).
8. map.ini: MaxSimultaneousOfType = 3 for the Flying Scud Launcher, Scud Launcher, Dragonfly and Balloon. The AI obeys
   it (AIPlayer::startTraining -> ProductionUpdate::queueCreateUnit -> BuildAssistant::canMakeUnit ->
   Player::canBuildMoreOfType) and skips a team it can't make a unit of (AIPlayer::isPossibleToBuildTeam). Units a
   script creates skip it: udr's tunnel guards bring 8 Scud Launchers at the start (4 on Hard), and 3 more stand in the
   GLA base, so the GLA builds no Scud Launcher until fewer than 3 are left.

Every map change is the same size as what it replaces, and each one checks the old value first, so a map that is not
this mission (or is already a soft copy) is refused.

usage: python -I build_usa11_soft.py [--maps <Maps folder> ...]
For each (source, copy) in COPIES: reads Maps\\<source>\\ (only read) and writes Maps\\<copy>\\ in each Maps folder. Run
it again after a play-as set is rebuilt.
"""
import argparse
import collections
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import mapcopy, mapfile, mapswap  # noqa: E402

DOCS = os.path.join(os.path.expanduser("~"), "Documents")
MAPS_DIRS = (os.path.join(DOCS, "GeneralsX", "GeneralsZH", "Maps"),                       # Generals Vanguard
             os.path.join(DOCS, "Command and Conquer Generals Zero Hour Data", "Maps"))
SUFFIX = " - Soft"
COPIES = (("USA11 Chaos Laser - Unlocked", "USA11 Chaos Laser" + SUFFIX),) + tuple(
    (src, src + SUFFIX) for src in ("USA11 Chaos Air Force", "USA11 Chaos Super Weapon", "USA11 Chaos Armor"))

SWITCHED_OFF = tuple(f"Use Rebel Ambush0{n}" for n in (1, 2, 3)) + tuple(
    f"Re-enable Rebel Ambush 0{n} - {level}" for level in ("MED", "HARD") for n in (1, 2, 3)) + (
    "karl on  !", "ALL OUT !")

# (script, timer it sets, old seconds, new seconds)
CLOCKS = (
    ("Set_Hunt_Timer_Easy", "ALLOW_HuntTeams_TIMER", 900.0, 600.0),
    ("Set_Hunt_Timer_Easy", "01_City_Setup_Starting_Variables_TIMER", 900.0, 600.0),
    ("Set_Hunt_Timer_Hard", "ALLOW_HuntTeams_TIMER", 300.0, 600.0),
    ("Set_Hunt_Timer_Hard", "01_City_Setup_Starting_Variables_TIMER", 300.0, 600.0),
    ("GLA_Phase01_StartAttacking", "GLA_HARD_StartAttacking_VehiclesTeam01_TIMER", 120.0, 360.0),
    ("GLA_Phase01_StartAttacking", "GLA_EASY_StartAttacking_VehiclesTeam01_TIMER", 600.0, 360.0),
    ("GLA_EASY_Vehicles_Timer", "GLA_StartPhase02_Vehicles_Timer", 480.0, 300.0),
    ("GLA_HARD_Vehicles_Timer", "GLA_StartPhase02_Vehicles_Timer", 240.0, 300.0),
    ("GLA_EnableScud_Timers", "GLA_StartBuildingScud_HARD", 600.0, 1200.0),
)

SCUD_SEEN = ("GLA_StartBuildingScud_MED", "GLA_StartBuildingScud_HARD")
SCUD_STORM, NO_OBJECT = "GLA_ScudStorm", "GLA_NoSuchObj"
HOME_DERRICKS = ("OilDerrik_01", "OilDerrik_13")
NO_TEAM = {"OilDerrik_01": "NoDerrick_01", "OilDerrik_13": "NoDerrick_13"}
TRAP_SCRIPTS = ("Set_BoobyTraps_Easy", "Set_BoobyTraps_Normal", "Set_BoobyTraps_Hard")
DEMO_TRAP, NO_TEMPLATE = "GLADemoTrap", "GLADemoGone"
DEMO_TRAPS = ((1693, 242), (1525, 265), (1519, 525))      # beside OilDerrik_13, OilDerrik_01, east of the lower bridge
BRIDGE = "EuropeanBridgeWide"
BRIDGE_ENDS = ((1243, 1116), (1520, 969), (1104, 484), (1386, 451))     # centre bridge, lower bridge
BRIDGE_FLAGS = 0x10 | 0x20                                # FLAG_BRIDGE_POINT1 | FLAG_BRIDGE_POINT2 (MapObject.h)
AIRSHIP = "GLAVehicleAirship"
AIRSHIP_TEAMS = ("GLA_Phase01_Vehicles_Team08. 1", "GLA_Hunt_Team10. 1")
CAPPED = ("GLAFlyingScudLauncher", "GLAVehicleScudLauncher", "GLAVehicleDragonfly", "GLAVehicleBalloon")
CAP = 3

Obj = collections.namedtuple("Obj", "template x y flags objectName name_offset flags_offset")
Unit = collections.namedtuple("Unit", "slot template low high low_offset high_offset")


def objects(buf):
    """Every placed object in file order, with where its template string and its flags sit."""
    m = mapfile.MapFile(buf)
    out = []
    for cname, _ver, ds, de in m.chunks(m.body, len(buf)):
        if cname != "ObjectsList":
            continue
        for _n, _v, ods, _ode in m.chunks(ds, de):
            x, y = struct.unpack_from("<ff", buf, ods)
            flags = struct.unpack_from("<i", buf, ods + 16)[0]
            r = mapfile.Reader(buf, ods + 20)
            name_offset = r.p
            template = r.astr()
            out.append(Obj(template, x, y, flags, m.read_dict(r).get("objectName", ""), name_offset, ods + 16))
    return out


def _dict_entries(m, r):
    """One Dict as {key: (type, value, offset of the value)}."""
    out = {}
    for _ in range(r.u16()):
        kt = r.i32()
        t, key = kt & 0xFF, m.names.get((kt >> 8) & 0xFFFFFF, "?")
        at = r.p
        if t == 0:
            out[key] = (t, r.u8(), at)
        elif t == 1:
            out[key] = (t, r.i32(), at)
        elif t == 2:
            out[key] = (t, r.f32(), at)
        elif t == 3:
            out[key] = (t, r.astr(), at)
        elif t == 4:
            out[key] = (t, r.ustr(), at)
        else:
            raise ValueError(f"unknown dict type {t}")
    return out


def team_units(buf):
    """{team name: [Unit, ...]} for every team definition: each filled unit slot with its min and max count."""
    m = mapfile.MapFile(buf)
    out = {}
    for name, ver, ds, _de in m.chunks(m.body, len(buf)):
        if name != "SidesList":
            continue
        r = mapfile.Reader(buf, ds)
        for _ in range(r.i32()):
            m.read_dict(r)
            for _ in range(r.i32()):
                r.astr()
                r.astr()
                r.p += 16 + 1 + 4
                if ver >= 3:
                    r.astr()
                    r.p += 4 + 3
        for _ in range(r.i32() if ver >= 2 else 0):
            d = _dict_entries(m, r)
            units = []
            for slot in range(1, 8):
                kind = d.get(f"teamUnitType{slot}")
                low, high = d.get(f"teamUnitMinCount{slot}"), d.get(f"teamUnitMaxCount{slot}")
                if kind and kind[1] and low and high:
                    units.append(Unit(slot, kind[1], low[1], high[1], low[2], high[2]))
            out[d["teamName"][1] if "teamName" in d else ""] = units
    return out


def _one(scripts, name):
    found = [s for s in scripts if s.name == name]
    if len(found) != 1:
        raise ValueError(f"expected one script {name!r}, found {len(found)}")
    return found[0]


def soften(buf):
    """Return (the soft copy of the decompressed map, list of change lines). Raises ValueError on a map that is not
    udr's USA11 or a play-as copy of it."""
    out = bytearray(buf)
    changes = []
    scripts = list(mapfile.iter_scripts(buf))

    for name in SWITCHED_OFF:
        s = _one(scripts, name)
        if tuple(s.difficulties) != (1, 1, 1) or not s.active:
            raise ValueError(f"script {name!r}: flags {tuple(s.difficulties)}, active {s.active}")
        out[s.active_offset + 2:s.active_offset + 5] = b"\0\0\0"
        changes.append(f"script {name!r} flagged for no difficulty")

    for name, timer, old, new in CLOCKS:
        sets = [a for a in _one(scripts, name).actions if a.name == "SET_MILLISECOND_TIMER"
                and a.params[0].str_value == timer]
        if len(sets) != 1 or sets[0].params[1].real_value != old:
            raise ValueError(f"script {name!r} does not set {timer} to {old:g} once")
        struct.pack_into("<f", out, sets[0].params[1].int_offset + 4, new)
        changes.append(f"script {name!r}: {timer} {old:g} s -> {new:g} s")

    strings = {}
    for name in SCUD_SEEN:
        seen = [c for o in _one(scripts, name).conditions for c in o if c.name == "NAMED_DISCOVERED"]
        if len(seen) != 1 or seen[0].params[0].str_value != SCUD_STORM:
            raise ValueError(f"script {name!r} has no single 'player has seen {SCUD_STORM}' branch")
        strings[seen[0].params[0].int_offset + 8] = NO_OBJECT
        changes.append(f"script {name!r}: seeing the Scud Storm no longer starts its countdown")
    trapped = collections.Counter()
    for name in TRAP_SCRIPTS:
        for a in _one(scripts, name).actions:
            if a.name == "TEAM_SET_BOOBYTRAPPED" and a.params[1].str_value in NO_TEAM:
                trapped[a.params[1].str_value] += 1
                strings[a.params[1].int_offset + 8] = NO_TEAM[a.params[1].str_value]
    if sorted(trapped) != sorted(NO_TEAM):
        raise ValueError(f"booby trap scripts name {sorted(trapped)}, not both home derricks")
    changes.append(f"no booby trap on {' and '.join(HOME_DERRICKS)} ({sum(trapped.values())} script lines)")

    objs = objects(buf)
    for x, y in DEMO_TRAPS:
        hit = [o for o in objs if o.template == DEMO_TRAP and (int(o.x), int(o.y)) == (x, y)]
        if len(hit) != 1:
            raise ValueError(f"expected one {DEMO_TRAP} at {x},{y}, found {len(hit)}")
        strings[hit[0].name_offset] = NO_TEMPLATE
        changes.append(f"Demo Trap at {x},{y} removed")
    for x, y in BRIDGE_ENDS:
        hit = [o for o in objs if o.template == BRIDGE and (int(o.x), int(o.y)) == (x, y)]
        if len(hit) != 1 or hit[0].flags not in (0x10, 0x20):
            raise ValueError(f"expected one {BRIDGE} end at {x},{y}")
        struct.pack_into("<i", out, hit[0].flags_offset, hit[0].flags & ~BRIDGE_FLAGS)
        changes.append(f"bridge end at {x},{y} is no bridge point")

    teams = team_units(buf)
    for name in AIRSHIP_TEAMS:
        slots = [u for u in teams.get(name, []) if u.template == AIRSHIP]
        if len(slots) != 1 or slots[0].high <= 0:
            raise ValueError(f"team {name!r} has no single filled {AIRSHIP} slot")
        struct.pack_into("<i", out, slots[0].low_offset, 0)
        struct.pack_into("<i", out, slots[0].high_offset, 0)
        changes.append(f"team {name!r}: {AIRSHIP} {slots[0].low}-{slots[0].high} -> none")

    if any(len(v) != len(mapswap_value(buf, o)) for o, v in strings.items()):
        raise ValueError("a replacement string is not the size of the one it replaces")
    new = mapswap.replace_strings(bytes(out), strings)
    if len(new) != len(buf):
        raise ValueError("the copy is not the size of the original")
    mapswap.check_chunks(new)
    return new, changes


def mapswap_value(buf, offset):
    """The string stored at a string offset (u16 length, then the bytes)."""
    n = struct.unpack_from("<H", buf, offset)[0]
    return buf[offset + 2:offset + 2 + n].decode("latin-1")


def cap_map_ini(ini):
    """The source's map.ini text with the unit caps added at the end."""
    if ini is None:
        raise ValueError("the source has no map.ini")
    if "MaxSimultaneousOfType" in ini:
        raise ValueError("map.ini already caps a unit")
    eol = "\r\n" if "\r\n" in ini else "\n"
    lines = ["", f"; soft copy: at most {CAP} of each alive at one time (build_usa11_soft.py)"]
    for unit in CAPPED:
        lines += [f"Object {unit}", f"  MaxSimultaneousOfType = {CAP}", "End"]
    return ini + ("" if ini.endswith(("\n", "\r")) else eol) + eol.join(lines) + eol


def build(maps, src_name, out_name):
    src = mapcopy.source_folder(maps, src_name)
    with open(os.path.join(src, src_name + ".map"), "rb") as f:
        buf = mapfile.decompress_map(f.read())
    new, changes = soften(buf)
    ini = cap_map_ini(mapcopy.read_map_ini(src))
    changes.append(f"map.ini: MaxSimultaneousOfType = {CAP} for {', '.join(CAPPED)}")
    dst = mapcopy.write_copy(maps, src_name, out_name, new, ini)    # uncompressed CkMp; the game reads both kinds
    for line in changes:
        print(" -", line)
    print("wrote", dst)
    return dst


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--maps", action="append")
    args = ap.parse_args(argv)
    for maps in args.maps or MAPS_DIRS:
        for src_name, out_name in COPIES:
            build(maps, src_name, out_name)


if __name__ == "__main__":
    main()

"""20-minute truce on all 9 Generals Challenge maps (Shockwave Chaos v49).

Inserts three scripts at the top of each map, and a fourth that runs after every side's loose scripts:
  PRIV Truce Start  (once)       player <-> every enemy AI neutral; starts the 'PRIV Truce' timer
  PRIV Truce Keep   (every frame) keeps them neutral and keeps enemy army production off
  PRIV Truce Keep Late (every frame) the same, after the enemy's own scripts: one that switches production on
                                 later in the same frame would let the AI order units before the next Keep
  PRIV Truce End    (once, when the timer runs out)  stops both Keeps, makes them enemies again,
                                 turns production back on (except where the map's own clock
                                 does that) and switches on the held scripts
  PRIV Truce Recharge <s> (once, off until End) switches on the held power scripts in RECHARGE <s> seconds
                                 after 20:00, so a power charged during the truce waits one charge time
Held scripts are the map's own attack clocks (wave counters, power/superweapon/build
timers, "fire when ready" power scripts). They start switched off, so everything that hangs
off them moves 20 minutes later. Where a clock script's name appears twice in a map
(ENABLE_SCRIPT can only find one), its start timer is shifted by 20 minutes instead (SHIFT).
Run on a map that already went through tools.patch_money.
"""
import struct

from tools import mapwrite
from tools.mapfile import iter_scripts, side_names

TRUCE_SECONDS = 1200
TIMER = "PRIV Truce"
START, KEEP, END = "PRIV Truce Start", "PRIV Truce Keep", "PRIV Truce End"
KEEP_LATE, LATE_GROUP = "PRIV Truce Keep Late", "PRIV Truce Late"
PLAYER = "ThePlayer"
# Townes's map has no 'ThePlayer' side; its own scripts call the human '<Local Player>'.
PLAYER_BY_MAP = {"maps\\GC_LaserGeneral\\GC_LaserGeneral.map": "<Local Player>"}


class TruceMismatch(Exception):
    pass


ENEMIES = {
    "maps\\GC_ChemGeneral\\GC_ChemGeneral.map": ["SkirmishGLA"],
    "maps\\GC_NukeGeneral\\GC_NukeGeneral.map": ["AIOpponent"],
    "maps\\GC_DemolitionGeneral\\GC_DemolitionGeneral.map": ["AIOpponent", "AIOpponentNorth"],
    "maps\\GC_TankGeneral\\GC_TankGeneral.map": ["AIOpponent"],
    "maps\\GC_Stealth\\GC_Stealth.map": ["AIOpponent", "AIOpponent2"],
    "maps\\GC_LaserGeneral\\GC_LaserGeneral.map": ["PlyrAmericaLaserGeneral"],
    "maps\\GC_SuperWeaponsGeneral\\GC_SuperWeaponsGeneral.map": ["AIOpponent"],
    "maps\\GC_ChinaBoss\\GC_ChinaBoss.map": ["PlyrBossGeneral"],
    "maps\\GC_AirGeneral\\GC_AirGeneral.map": ["AirGen_Grainger"],
}


# Extra hostile sides that only get the neutral/enemy switch (no army production to stop):
# Townes's base turret groups and Leang's ledge artillery.
STATIC = {
    "maps\\GC_LaserGeneral\\GC_LaserGeneral.map": ["TurretsA1", "TurretsB1", "TurretsC1", "TurretsA2", "TurretsC2",
                                                 "TurretsA3", "TurretsB3", "TurretsC3", "TurretsD1", "TurretsD2"],
    "maps\\GC_ChinaBoss\\GC_ChinaBoss.map": ["PlyrLedgeArtillery"],
}


def _side(side, *names):
    return [(side, n) for n in names]


HOLD = {
    "maps\\GC_ChemGeneral\\GC_ChemGeneral.map": _side(
        "SkirmishGLA", "GC - EscalationTimer", "GLA - Rebels Hunt",
        "SCI - Initial Delay E", "SCI - Initial Delay N", "SCI - Initial Delay H",
        "Anthrax Bomb Upgrade Timer", "NerveGasBomb Upgrade Timer", "Scud Launcher Upgrade Timer",
        "Rebel Ambush Upgrade Timer", "Turn Building On (N)", "Turn Building On (H)",
        "Setup production restrictions (E)", "MMC Fire Delay",
        "GLA Fire SCUD Storm AI (E)", "GLA Fire SCUD Storm AI (NH)"),
    "maps\\GC_NukeGeneral\\GC_NukeGeneral.map": _side(
        "AIOpponent", "Nukes!_Set Delay Timer", "Build Delay Timer", "Nukes!_Startup_Secret Nuke",
        "Science Delay Set"),
    "maps\\GC_DemolitionGeneral\\GC_DemolitionGeneral.map":
        _side("AIOpponent", "Delay Timer E", "Delay Timer N", "Delay Timer H",
              "Escalation Incr E", "Escalation Incr N", "Escalation Incr H",
              "Karl - Timer INIT", "GLA Fire SCUD Storm AI (E)", "GLA Fire SCUD Storm AI (NH)")
        + _side("AIOpponentNorth", "North Escalation Incr"),
    "maps\\GC_TankGeneral\\GC_TankGeneral.map": _side(
        "AIOpponent", "TankGen_Super/Powers Delay Timers", "Spawn V4",
        "TankGen_Artillery Barrage_AI", "TankGen_Carpet Bomb_AI", "TankGen_Cluster Mines_AI",
        "TankGen_EMP Pulse_AI", "TankGen_Tank Paradrop_AI",
        # his nuke silo starts charging when you own a superweapon or park $15k near his base, and fires once you
        # use a superweapon or park $10k there; both stay off until 20:00
        "Enable Countdown", "Fire Nuke"),
    "maps\\GC_Stealth\\GC_Stealth.map":
        _side("(neutral)", "GC - EscalationTimer", "First Encounter - Timer Set",
              "General_Powers_Timer - EASY", "General_Powers_Timer - NORM", "General_Powers_Timer - HARD",
              "Upgrade_Timer")
        + _side("AIOpponent", "Artillery Capture - TIMER", "Set RebelAmbush")
        + _side("AIOpponent2", "SCUD TIMER - EASY", "SCUD TIMER - NORM", "SCUD TIMER - HARD",
                "SCI - Main Science Delays", "Fire - SCUD STORM", "Enable - SCUD STORM", "Discover Enable",
                "Terrorist Cycle Create - 1_EASY", "Terrorist Cycle Create - 2_EASY",
                "Terrorist Cycle Create - 3_EASY", "Terrorist Cycle Create - 1_NORM",
                "Terrorist Cycle Create - 2_NORM", "Terrorist Cycle Create - 3_NORM",
                "Terrorist Cycle Create - 1_HARD", "Terrorist Cycle Create - 2_HARD"),
    "maps\\GC_LaserGeneral\\GC_LaserGeneral.map":
        _side("PlyrAmericaLaserGeneral", "Timer", "Build Avengers", "Start Building Teams", "When Power Down",
              # once-scripts that order a team: an order placed while production is off is dropped for good
              "Start Building Commanches", "Cue Build Burton")
        + _side("TurretsA1", "Build First Dozer"),
    "maps\\GC_SuperWeaponsGeneral\\GC_SuperWeaponsGeneral.map": _side(
        "AIOpponent", "First Encounter - Timer Set", "Particle Cannon_Set Delay Timer", "A10-Attack_1_Initialize",
        "General_Powers_Timers - Easy", "General_Powers_Timers - NORM", "General_Powers_Timers - Hard",
        "ParticleCannon_Fire_Particle 1 - Grandma", "ParticleCannon_Startup_Particle 1 - Grandma",
        "Respond-Initial-Cond-01-A", "Respond-Initial-Cond-02-A", "Respond-Initial-Cond-01-B",
        "Respond-Initial-Cond-01-C", "Respond-Initial-Cond-03-D", "Respond-Initial-Cond-01-E",
        "Respond-Initial-Cond-02-E", "Team-Transport01-Spawn", "Team-Transport02-Spawn",
        "Team-Transport03-Spawn"),
    "maps\\GC_ChinaBoss\\GC_ChinaBoss.map": _side(
        "PlyrBossGeneral", "Setup ticker (E)", "Setup ticker (N)", "Setup ticker (H)",
        "Initial Delay (E)", "Initial Delay (N)", "Initial Delay (H)",
        "Escalation Incr E", "Escalation Incr N", "Escalation Incr H",
        "Artillery Barrage", "Badger Strike", "Grinder Mines Fire",
        # Hard: your Strategy Center/Propaganda Center/Palace jumps him to his production phase
        "T 50 - START PRODUCTION (H)"),
    "maps\\GC_AirGeneral\\GC_AirGeneral.map": _side(
        "AirGen_Grainger", "Escalation Incr", "Set Timer", "USA Fire Particle Cannon", "USA Particle Cannon AI"),
}

# (side, script, action index): a start timer whose seconds get +TRUCE_SECONDS. Used where the script's name is
# not unique in the map (ENABLE_SCRIPT could not switch the right one back on), or where the script must still run
# at its own time for its other actions or its trigger.
SHIFT = {
    "maps\\GC_Stealth\\GC_Stealth.map": [("AIOpponent", "Set Sneak_Attack - Timer", 0),
                                         ("AIOpponent2", "Set Sneak_Attack - Timer", 0)],
    # powers the three particle cannons down at the start (so they don't charge during the truce); only the
    # timers that power them back up move
    "maps\\GC_LaserGeneral\\GC_LaserGeneral.map": [("PlyrAmericaLaserGeneral", n, i)
                                                  for n in ("Start_Cannons_Timer", "Start_Cannons_Timer C")
                                                  for i in (6, 7, 8)],
    # 'AI Set to Build' counts from the end of the intro (flag INTRO_ENDED), so it moves instead of being held
    "maps\\GC_DemolitionGeneral\\GC_DemolitionGeneral.map": [
        ("AIOpponent", "IF INTRO_DONE is TRUE set TIMER to activate AIOpponent", 0)],
}
TIMER_SETTERS = ("SET_MILLISECOND_TIMER", "SET_RANDOM_MSEC_TIMER")

# Fresh charge: (side, held script, seconds) switched on that many seconds after 20:00 instead of at 20:00. These
# scripts fire (or switch on a script that fires) a power as soon as it is ready, and the power charged during the
# truce; waiting one Chaos charge time (SpecialPower ReloadTime) makes it act as if it started charging at 20:00.
RECHARGE_PREFIX = "PRIV Truce Recharge"
_SCUD = 300  # SuperweaponScudStorm
RECHARGE = {
    "maps\\GC_ChemGeneral\\GC_ChemGeneral.map": [
        ("SkirmishGLA", "GLA Fire SCUD Storm AI (E)", _SCUD), ("SkirmishGLA", "GLA Fire SCUD Storm AI (NH)", _SCUD)],
    "maps\\GC_DemolitionGeneral\\GC_DemolitionGeneral.map": [
        ("AIOpponent", "GLA Fire SCUD Storm AI (E)", _SCUD), ("AIOpponent", "GLA Fire SCUD Storm AI (NH)", _SCUD),
        # the Karl Gerat (300s charge) already waits 241-300s for a target spot, then 10s: 60s more makes 300
        ("AIOpponent", "Karl - Timer INIT", 60)],
    "maps\\GC_TankGeneral\\GC_TankGeneral.map": [
        ("AIOpponent", "TankGen_Artillery Barrage_AI", 300), ("AIOpponent", "TankGen_Carpet Bomb_AI", 180),
        ("AIOpponent", "TankGen_Cluster Mines_AI", 240), ("AIOpponent", "TankGen_EMP Pulse_AI", 360),
        ("AIOpponent", "TankGen_Tank Paradrop_AI", 210)],
    # the A-10 strike (240s charge) came 120s after its delay timer on Normal; on Hard that timer is longer anyway
    "maps\\GC_SuperWeaponsGeneral\\GC_SuperWeaponsGeneral.map": [("AIOpponent", "A10-Attack_1_Initialize", 240)],
    "maps\\GC_ChinaBoss\\GC_ChinaBoss.map": [
        ("PlyrBossGeneral", "Artillery Barrage", 300), ("PlyrBossGeneral", "Badger Strike", 240),
        ("PlyrBossGeneral", "Grinder Mines Fire", 240)],
    "maps\\GC_AirGeneral\\GC_AirGeneral.map": [
        ("AirGen_Grainger", "USA Fire Particle Cannon", 240), ("AirGen_Grainger", "USA Particle Cannon AI", 240)],
}

# Maps whose own (held, so shifted) clock switches army production on later than 20:00. Only safe where every
# script that switches it on cannot run before 20:00 (test_production_restart_is_late): Keep undoes an earlier one.
# Not Leang: his 'T 50 - START PRODUCTION' once-scripts are not his only way to build (the engine lets an AI build
# units by default) and the Hard one fires as soon as you own a tech building.
PRODUCTION_BY_MAP = {"maps\\GC_DemolitionGeneral\\GC_DemolitionGeneral.map"}


def _relations(player, sides, rel):
    out = []
    for e in sides:
        out += [("PLAYER_RELATES_PLAYER", [e, player, rel]), ("PLAYER_RELATES_PLAYER", [player, e, rel])]
    return out


def patch_truce(path, buf):
    """Return the map with the truce added. Raises TruceMismatch (listing every problem) before changing anything."""
    if path not in ENEMIES:
        raise KeyError(path)
    enemies, hold = ENEMIES[path], HOLD[path]
    player = PLAYER_BY_MAP.get(path, PLAYER)
    hostile = enemies + STATIC.get(path, [])
    scripts = iter_scripts(buf)
    problems = []
    if any(s.name in (START, KEEP, KEEP_LATE, END) for s in scripts):
        problems.append("the truce scripts are already there")
    sides = set(side_names(buf))
    for e in hostile + ([] if player.startswith("<") else [player]):
        if e not in sides:
            problems.append(f"the map has no side {e!r}")
    offsets = []
    for side, name in hold:
        found = [s for s in scripts if (s.side, s.name) == (side, name)]
        if len(found) != 1:
            problems.append(f"{side} / {name!r}: found {len(found)} scripts, expected 1")
        elif found[0].active != 1 or found[0].subroutine:
            problems.append(f"{side} / {name!r}: not an active, non-subroutine script")
        elif [s.name for s in scripts].count(name) != 1:
            problems.append(f"{side} / {name!r}: name is not unique in the map (use SHIFT)")
        else:
            offsets.append(found[0].active_offset)
    shifts = []
    for side, name, idx in SHIFT.get(path, []):
        found = [s for s in scripts if (s.side, s.name) == (side, name)]
        a = found[0].actions[idx] if len(found) == 1 and idx < len(found[0].actions) else None
        if a is None or a.name not in TIMER_SETTERS or found[0].active != 1:
            problems.append(f"{side} / {name!r}: action #{idx} is not an active start timer")
            continue
        shifts += [(p.int_offset + 4, p.real_value + TRUCE_SECONDS) for p in a.params if p.ptype == 1]
    delays = {}
    for side, name, seconds in RECHARGE.get(path, []):
        if (side, name) not in hold:
            problems.append(f"{side} / {name!r}: a recharge delay needs a held script")
        delays.setdefault(seconds, []).append(name)
    if problems:
        raise TruceMismatch(f"{path} does not match what the truce expects:\n  " + "\n  ".join(problems))

    out = bytearray(buf)
    for off in offsets:
        out[off] = 0
    for off, value in shifts:  # a param is int, real, string: the real sits right after the int
        struct.pack_into("<f", out, off, value)
    out, m = mapwrite.ensure_names(bytes(out), list(mapwrite.SPEC) + ["ScriptGroup"])
    start = mapwrite.encode_script(
        m, START, [("CONDITION_TRUE", [])],
        _relations(player, hostile, 1) + [("SET_MILLISECOND_TIMER", [TIMER, float(TRUCE_SECONDS)])], oneshot=True, delay=0)
    keeping = _relations(player, hostile, 1) + [("PLAYER_DISABLE_UNIT_CONSTRUCTION", [e]) for e in enemies]
    keep = mapwrite.encode_script(m, KEEP, [("CONDITION_TRUE", [])], keeping, oneshot=False, delay=0)
    keep_late = mapwrite.encode_script(m, KEEP_LATE, [("CONDITION_TRUE", [])], keeping, oneshot=False, delay=0)
    production = [] if path in PRODUCTION_BY_MAP else [("PLAYER_ENABLE_UNIT_CONSTRUCTION", [e]) for e in enemies]
    delayed = {name for names in delays.values() for name in names}
    # each delay gets a timer (started by End) and a switched-off script (switched on by End) that fires once when
    # that timer runs out and switches its scripts on
    releases, recharge = [], []
    for seconds, names in sorted(delays.items()):
        rname = f"{RECHARGE_PREFIX} {seconds}"
        recharge += [("SET_MILLISECOND_TIMER", [rname, float(seconds)]), ("ENABLE_SCRIPT", [rname])]
        releases.append(mapwrite.encode_script(m, rname, [("TIMER_EXPIRED", [rname])],
                                               [("ENABLE_SCRIPT", [n]) for n in names], oneshot=True, delay=0,
                                               active=False))
    end = mapwrite.encode_script(
        m, END, [("TIMER_EXPIRED", [TIMER])],
        [("DISABLE_SCRIPT", [KEEP]), ("DISABLE_SCRIPT", [KEEP_LATE])] + _relations(player, hostile, 0) + production
        + [("ENABLE_SCRIPT", [name]) for _side, name in hold if name not in delayed] + recharge, oneshot=True, delay=0)
    out = mapwrite.insert_scripts(out, [start, keep, end] + releases)
    # a group at the end of the last side's list is the last thing the engine runs each frame
    return mapwrite.insert_scripts(out, [mapwrite.encode_group(m, LATE_GROUP, [keep_late])], last=True)

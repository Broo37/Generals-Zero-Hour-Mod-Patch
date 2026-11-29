"""Superweapon rule and general's powers on the Generals Challenge maps, each strike warned 30 s ahead with a red ring
at the spot it will hit (user's rules, 2026-11-23 and 2026-11-27; designs:
docs/superpowers/specs/2026-11-23-superweapon-rule-design.md, docs/superpowers/specs/2026-11-26-strike-warnings-design.md).
Runs after tools.patch_truce.

Superweapons (GROUPS): Chaos's own fire scripts are retired (a never-true condition is added to every clause, so
Chaos's loops can switch them on but they never fire). Per group of superweapon buildings (key K = "SW <key>"):
  PRIV SW <key> Wait          after the truce, once a building stands: a 27.5-31.5 min timer (Thrax's Scud Storm on
                              Easy keeps Chaos's 60, minus the warning) shown as a clock; switches the warnings on
  PRIV K Warn Base k          charged + timer done + fewer than 2 base strikes + base spot k's turn: ring at base spot k
  PRIV K Warn Far k           charged + timer done + 2 base strikes made + far spot k's turn: ring at far spot k
  PRIV K Fire Base/Far j      30 s later: source j fires at the ring; the group waits again
One strike per ~30 min per group. tools.warn writes the warning, fire, clear and cancel scripts.

General's powers (POWERS): Chaos's fire scripts still decide when; their fire action becomes the warning, which
rings the next of the map's 4 base spots (shared turn with the superweapons) or the power's own fixed target, and the
power is fired at the ring 30 s later. The 2026-11-23 rule aiming powers at shield buildings is gone (user's choice
of set spots, 2026-11-26).
"""
import collections
import functools

from tools import mapwrite, markers, warn
from tools.base_spots import pick_base_spots
from tools.mapfile import build_lists, heightmap, iter_scripts, placed, team_owners, waypoints
from tools.patch_truce import PLAYER, PLAYER_BY_MAP, TIMER as TRUCE_TIMER


class StrikesMismatch(Exception):
    pass


RETIRED = "PRIV Retired"  # a counter nothing ever sets
LESS, EQUAL, AT_LEAST = 0, 2, 3
BASE_TURN = "PRIV Base Turn"  # whose turn among a map's 4 base spots (0..3), shared by every warned base strike
CLOCKS_SCRIPT = "PRIV Clocks On"
SPOTS_SCRIPT = "PRIV Spot Markers"  # amber marks on every strike spot, all game (addendum 2026-11-27)
SW_CLEAR = 30.0  # seconds the ring stays after a superweapon is fired
RING_FLOOR = 100.0  # smallest ring radius: beams wander and small strikes spill past their cursor circle
# each power's targeting circle (SpecialPower RadiusCursorRadius in Chaos v49): the area the game itself shows
RADIUS = {
    "SuperweaponScudStorm": 200.0, "SuperweaponKarlGerat": 200.0, "SuperweaponNeutronMissile": 245.0,
    "SuperweaponLaserUplinkCannon": 40.0, "SuperweaponAdvParticleUplinkCannon": 100.0,
    "SuperweaponParticleUplinkCannon": 40.0, "SuperweaponEarthshaker": 260.0,
    "SuperweaponAnthraxBomb": 300.0, "SuperweaponPlagueFist": 175.0, "Chem_SuperweaponRebelAmbush": 50.0,
    "SuperweaponAnthraxOmegaBomb": 120.0, "Nuke_SuperweaponArtilleryBarrage": 50.0,
    "Nuke_SuperweaponChinaCarpetBomb": 180.0, "SuperweaponClusterMines": 100.0,
    "SuperweaponGLADemoParaBombing": 180.0, "Demo_SuperweaponRebelAmbush": 50.0,
    "SuperweaponArtilleryBarrage": 200.0, "Tank_SuperweaponTankParadrop": 100.0, "SuperweaponEMPPulse": 200.0,
    "SuperweaponSneakAttack": 50.0, "SuperweaponRebelAmbush": 50.0, "SuperweaponUnderminer": 100.0,
    "SuperweaponGLABarrelBombingRun": 180.0, "SuperweaponSkydiverBomb": 200.0,
    "Lazr_SuperweaponA10ThunderboltMissileStrike": 50.0, "Lazr_SuperweaponParadropAmerica": 50.0,
    "SuperweaponDaisyCutter": 130.0, "SuperweaponLeafletDrop": 110.0, "SuperweaponSpectreGunship": 200.0,
    "SupW_SuperweaponA10ThunderboltMissileStrike": 125.0, "SuperweaponHyperSonicCruiseMissile": 100.0,
    "SupW_CruiseMissile": 210.0, "AirF_SuperweaponA10ThunderboltMissileStrike": 50.0,
    "AirF_SuperweaponSpectreGunship": 200.0, "SuperweaponHALOdrop": 100.0, "AirF_SuperweaponCarpetBomb": 180.0,
    "AirF_SuperweaponDaisyCutter": 100.0, "SuperweaponMOAB": 130.0, "SuperweaponChinaShockwaveBombs": 180.0,
    "Spec_SuperweaponNapalmStrike": 130.0, "SuperweaponGrinderMines": 160.0,
}

Group = collections.namedtuple("Group", "key side sources power button retire waits spots")
LEAD = warn.LEAD
ALL_30 = ((1, 1, 1), (1680.0 - LEAD, 1920.0 - LEAD))

CHEM = "maps\\GC_ChemGeneral\\GC_ChemGeneral.map"
NUKE = "maps\\GC_NukeGeneral\\GC_NukeGeneral.map"
DEMO = "maps\\GC_DemolitionGeneral\\GC_DemolitionGeneral.map"
TANK = "maps\\GC_TankGeneral\\GC_TankGeneral.map"
STEALTH = "maps\\GC_Stealth\\GC_Stealth.map"
LASER = "maps\\GC_LaserGeneral\\GC_LaserGeneral.map"
SUPW = "maps\\GC_SuperWeaponsGeneral\\GC_SuperWeaponsGeneral.map"
BOSS = "maps\\GC_ChinaBoss\\GC_ChinaBoss.map"
AIR = "maps\\GC_AirGeneral\\GC_AirGeneral.map"

# far spots: unique waypoints >= 900 from the player's start and >= 200 from the enemy's buildings
SPOTS = {
    CHEM: ("Waypoint 29", "Waypoint 6", "Waypoint 122"),
    NUKE: ("Waypoint 90", "WP_Spawn_Radiation07", "WP_Nukes!_Village East"),
    DEMO: ("Waypoint 149", "Waypoint 150", "DEMO-Tech_Protectors_Origin"),
    TANK: ("P - V4 Spawnpoint", "V4 Drop Plane Spawn", "Waypoint 36"),
    STEALTH: ("Terrorist Cycle Home - 3", "Waypoint 32", "Waypoint 80"),
    LASER: ("Waypoint 113", "Waypoint 120", "Waypoint 31"),
    SUPW: ("Team-GroundForce1-Spawn", "Team-Transport03", "Team-GroundForce4-Spawn"),
    BOSS: ("flee point", "Waypoint 92", "cam3 set z.41 p.77"),
    AIR: ("Waypoint 13", "Waypoint 70", "Flank2 Start"),
}


def _named(*names):
    return tuple(warn.Source("named", n, None) for n in names)


_SCUD_FIRE = ("GLA Fire SCUD Storm (E)", "GLA Fire SCUD Storm (NH)")
_TOWNES = tuple([f"PC_{i}" for i in range(10)] + [f"BPC_{i}" for i in range(10)] + [f"BPC_{i} C" for i in range(10)])
GROUPS = {
    CHEM: [Group("Scud", "SkirmishGLA", _named("Toxin Scud Storm"), "SuperweaponScudStorm", None, _SCUD_FIRE,
                 (((1, 0, 0), (3480.0 - LEAD, 3720.0 - LEAD)), ((0, 1, 1), (1680.0 - LEAD, 1920.0 - LEAD))),
                 SPOTS[CHEM]),
           Group("Cannon", "SkirmishGLA", _named("karl"), "SuperweaponKarlGerat", None, ("MMC - Fire", "MMC Fire Delay"),
                 (ALL_30,), SPOTS[CHEM])],
    NUKE: [Group("Nukes", "AIOpponent", _named("Nuke1", "Nuke2", "Nuke3", "Nuke4", "Nuke5", "secretNuke"),
                 "SuperweaponNeutronMissile", None, tuple(f"Nukes!_Fire_Nuke {i}" for i in range(1, 7)), (ALL_30,),
                 SPOTS[NUKE])],
    DEMO: [Group("Scud", "AIOpponent", _named("scudstorm"), "SuperweaponScudStorm", None, _SCUD_FIRE, (ALL_30,),
                 SPOTS[DEMO]),
           Group("Karl", "AIOpponent", _named("karlMortar"), "SuperweaponKarlGerat", None,
                 tuple(f"Karl - Do The Shooty Thing At Spot {x}" for x in "ABCD")
                 + ("Karl - Do The Shooty Thing At That General Area",), (ALL_30,), SPOTS[DEMO])],
    TANK: [Group("Nuke", "AIOpponent", _named("Nuke Missile"), "SuperweaponNeutronMissile", None,
                 ("Fire Nuke", "Fire Nuke Escalation", "TankGen_Nuke Silo_Fire"), (ALL_30,), SPOTS[TANK])],
    STEALTH: [Group("Scud", "AIOpponent2", _named("GLA_BASE_2 - ScudStorm"), "SuperweaponScudStorm", None,
                    ("Fire - SCUD STORM",), (ALL_30,), SPOTS[STEALTH])],
    LASER: [Group("Cannons", "PlyrAmericaLaserGeneral", _named("PCannon_1", "PCannon_2", "PCannon_3"),
                  "SuperweaponLaserUplinkCannon", None, _TOWNES, (ALL_30,), SPOTS[LASER])],
    SUPW: [Group("Cannons", "AIOpponent", _named("ParticleCannon1", "ParticleCannon2", "ParticleCannon3"),
                 "SuperweaponAdvParticleUplinkCannon", None,
                 ("ParticleCannon_Fire_Particle 1 - Grandma", "ParticleCannon_Fire_Particle 1",
                  "ParticleCannon_Fire_Particle 2", "ParticleCannon_Fire_Particle 3",
                  "SUPW ParticleCannon_Fire_Particle 1", "SUPW ParticleCannon_Fire_Particle 2",
                  "SUPW ParticleCannon_Fire_Particle 3"), (ALL_30,), SPOTS[SUPW])],
    BOSS: [Group("Temples", "PlyrBossGeneral", _named("Temple of Gaia", "Temple of Gaia 2"), "SuperweaponEarthshaker",
                 None, ("Fire Temples",), (ALL_30,), SPOTS[BOSS])],
    # Granger on Hard: his Sky Crane builds this cannon at waypoint PARTY (~29:10); it has no name, so the group checks
    # for it by type and fires it through his team with its own button (builder check, 2026-11-26)
    AIR: [Group("Cannon", "AirGen_Grainger",
                (warn.Source("type", "AirF_AmericaParticleCannonUplink", "teamAirGen_Grainger"),),
                "SuperweaponParticleUplinkCannon", "Command_FireParticleUplinkCannon",
                ("USA Fire Particle Cannon", "USA Particle Cannon AI"), (ALL_30,), SPOTS[AIR])],
}


def wait_scripts(g):
    """[(script name, (easy, normal, hard) flags, (min, max) seconds)] for the group's Wait scripts."""
    if len(g.waits) == 1:
        return [(f"PRIV SW {g.key} Wait", g.waits[0][0], g.waits[0][1])]
    return [(f"PRIV SW {g.key} Wait {''.join(c for c, on in zip('ENH', flags) if on)}", flags, w)
            for flags, w in g.waits]


def delay(g):
    return f"PRIV SW {g.key} Delay"


def strikes(g):
    return f"PRIV SW {g.key} Base Strikes"


def turn(g):
    return f"PRIV SW {g.key} Far Turn"


def sw_key(g):
    return f"SW {g.key}"


# where a superweapon strike can do damage, from its aim point (final review 2026-11-27: the targeting circle left
# most of the splash outside the ring). Checked against Chaos's INI by test_superweapon_rings_cover_the_damage.
SW_FOOTPRINT = {
    "SuperweaponScudStorm": 305.0,  # missiles land up to 0.866 x ScatterTargetScalar 120 out, splash 200
    "SuperweaponKarlGerat": 400.0,  # gun ScatterRadius 200 + shell SecondaryDamageRadius 200
    "SuperweaponNeutronMissile": 300.0,  # NeutronMissileWeapon PrimaryDamageRadius
    "SuperweaponEarthshaker": 350.0,  # TempleOfGaiaEarthShakerEarthQuakeShakeWeapon PrimaryDamageRadius
    # script-fired beams sweep 100 each way along the aim line and 50 sideways, burning up to 58 around the beam
    "SuperweaponLaserUplinkCannon": 171.0,
    "SuperweaponAdvParticleUplinkCannon": 171.0,
    "SuperweaponParticleUplinkCannon": 171.0,
}


def sw_diameter(g):
    return markers.ring_diameter(max(SW_FOOTPRINT[g.power], RING_FLOOR))


def base_spots(path, buf):
    return pick_base_spots(path, buf)


def warn_scripts(g):
    key = sw_key(g)
    return [warn.warn_name(key, f"Base {k}") for k in range(4)] + \
           [warn.warn_name(key, f"Far {k}") for k in range(len(g.spots))]


def lost_script(g):
    return f"PRIV SW {g.key} Lost"


def group_templates(path, buf, g):
    """The object types of the group's buildings (named ones looked up in the map's placements and build lists)."""
    names = {o.name: o.template for o in placed(buf) if o.name}
    names.update({e.name: e.template for e in build_lists(buf) if e.name and e.side == g.side})
    return sorted({names[s.name] if s.kind == "named" else s.name for s in g.sources})


def fire_names(g, variant):
    return [warn.fire_name(sw_key(g), variant, j) for j in range(len(g.sources))]


def _group_scripts(m, g, spots, hm, types):
    key, d = sw_key(g), sw_diameter(g)
    n = warn.names(key)
    waits, warns = [name for name, _f, _w in wait_scripts(g)], warn_scripts(g)
    owned = [warn.owned(src, g.side) for src in g.sources]
    base_f, far_f = fire_names(g, "Base"), fire_names(g, "Far")
    rearm = [("ENABLE_SCRIPT", [w]) for w in waits]
    out = []
    for name, flags, (lo, hi) in wait_scripts(g):
        out.append(mapwrite.encode_script(
            m, name, [[("TIMER_EXPIRED", [TRUCE_TIMER])] + o for o in owned],
            [("SET_RANDOM_MSEC_TIMER", [delay(g), lo, hi]),
             ("DISPLAY_COUNTDOWN_TIMER", [delay(g), markers.long_clock_label(key)])]
            + [("ENABLE_SCRIPT", [w]) for w in warns + [lost_script(g)]], oneshot=True, delay=0, difficulties=flags))
    # every building of the group gone and no strike pending: the long clock goes and the group waits for a rebuild
    out.append(mapwrite.encode_script(
        m, lost_script(g), [("COUNTER", [n["pending"], EQUAL, 0])]
        + [("PLAYER_HAS_OBJECT_COMPARISON", [g.side, LESS, 1, t]) for t in types],
        [("HIDE_COUNTDOWN_TIMER", [delay(g)])] + rearm + [("DISABLE_SCRIPT", [w]) for w in warns],
        oneshot=True, delay=0, active=False))
    ready = [("SKIRMISH_SPECIAL_POWER_READY", [g.side, g.power]), ("TIMER_EXPIRED", [delay(g)]),
             ("COUNTER", [n["pending"], EQUAL, 0])]

    def warn_script(me, extra, spot, fires, after):
        acts = [("HIDE_COUNTDOWN_TIMER", [delay(g)])] + warn.warn_actions(key, spot, d, fires) + after
        acts += [("DISABLE_SCRIPT", [w]) for w in warns if w != me]
        return mapwrite.encode_script(m, me, [ready + extra + o for o in owned], acts, oneshot=True, delay=0,
                                      active=False)

    for k, (x, y) in enumerate(spots):
        out.append(warn_script(warn.warn_name(key, f"Base {k}"),
                               [("COUNTER", [strikes(g), LESS, 2]), ("COUNTER", [BASE_TURN, EQUAL, k])],
                               warn.Spot("base", (x, y, hm.height_at(x, y)), None), base_f,
                               [("SET_COUNTER", [BASE_TURN, (k + 1) % len(spots)]), ("SET_COUNTER", [n["pending"], 1])]))
    for k, wp in enumerate(g.spots):
        out.append(warn_script(warn.warn_name(key, f"Far {k}"),
                               [("COUNTER", [strikes(g), AT_LEAST, 2]), ("COUNTER", [turn(g), EQUAL, k])],
                               warn.Spot("far", None, wp), far_f,
                               [("SET_COUNTER", [turn(g), (k + 1) % len(g.spots)]), ("SET_COUNTER", [n["pending"], 2])]))
    every = base_f + far_f
    out += warn.fire_scripts(m, key, "Base", g.side, g.power, g.button, g.sources, all_fires=every, pending_value=1,
                             after_fire=[("INCREMENT_COUNTER", [1, strikes(g)])] + rearm, clear_s=SW_CLEAR)
    out += warn.fire_scripts(m, key, "Far", g.side, g.power, g.button, g.sources, all_fires=every, pending_value=2,
                             after_fire=rearm, clear_s=SW_CLEAR)
    out += warn.cleanup_scripts(m, key, every, on_cancel=rearm)
    return out


def superweapon_strings(path):
    """{label: text} for the map's superweapon warnings."""
    out = {}
    for g in GROUPS.get(path, []):
        out.update(warn.strike_strings(sw_key(g), g.power, ["base", "far"], long_clock=True))
    return out


# ---------------------------------------------------------------- general's powers
#
# Each power's Chaos fire script keeps deciding when (its timers and conditions stay); its fire action becomes "start
# the warning" (Pending = 1, warn scripts on) and every clause gets "no warning pending" (Pending == 0), so a script
# looping on a still-ready power can't warn twice. The warning rings the next base spot (or the power's own fixed
# target), and 30 s later the power is fired at the ring from where Chaos fired it: the team holding the building
# that carries it (its command button) or, for Leang, the first of his named command centers still standing.

PW_CLEAR = 60.0  # seconds the ring stays after a power is fired (planes and gunships take a while)
POWER_BUTTONS = {
    "SuperweaponAnthraxBomb": "Command_AnthraxBomb", "SuperweaponPlagueFist": "Command_DeployPlagueFist",
    "Chem_SuperweaponRebelAmbush": "Chem_Command_Ambush",
    "SuperweaponAnthraxOmegaBomb": "Command_GLACommandBusAnthraxOmegaDrop",
    "Nuke_SuperweaponArtilleryBarrage": "Nuke_Command_ArtilleryBarrage",
    "Nuke_SuperweaponChinaCarpetBomb": "Nuke_Command_ChinaCarpetBomb", "SuperweaponClusterMines": "Command_ClusterMines",
    "SuperweaponGLADemoParaBombing": "Command_DemoParaBomb", "Demo_SuperweaponRebelAmbush": "Command_TerroristsAmbush",
    "SuperweaponArtilleryBarrage": "Command_ArtilleryBarrage", "Tank_SuperweaponTankParadrop": "Tank_Command_TankParadrop",
    "SuperweaponEMPPulse": "Command_EMPPulse", "SuperweaponSneakAttack": "Command_SneakAttack",
    "SuperweaponRebelAmbush": "Command_Ambush", "SuperweaponUnderminer": "Command_UnderminerSuperweaponAttack",
    "SuperweaponGLABarrelBombingRun": "Command_GLABarrelBomb", "SuperweaponSkydiverBomb": "Command_GLASkydiverBomb",
    "Lazr_SuperweaponA10ThunderboltMissileStrike": "Lazr_Command_A10ThunderboltMissileStrike",
    "Lazr_SuperweaponParadropAmerica": "Lazr_Command_Paradrop", "SuperweaponDaisyCutter": "Command_DaisyCutter",
    "SuperweaponLeafletDrop": "Command_LeafletDrop", "SuperweaponSpectreGunship": "Command_SpectreGunship",
    "SupW_SuperweaponA10ThunderboltMissileStrike": "SupW_Command_A10ThunderboltMissileStrike",
    "SuperweaponHyperSonicCruiseMissile": "Command_HyperSonicCruiseMissile",
    "AirF_SuperweaponA10ThunderboltMissileStrike": "AirF_Command_A10ThunderboltMissileStrike",
    "AirF_SuperweaponSpectreGunship": "AirF_Command_SpectreGunship", "SuperweaponHALOdrop": "Command_HALOdrop",
    "AirF_SuperweaponCarpetBomb": "AirF_Command_CarpetBomb",
    "SuperweaponAdvParticleUplinkCannon": "SupW_Command_FireParticleUplinkCannon",
}
BUTTON_POWERS = {b: p for p, b in POWER_BUTTONS.items()}
FIRE_ACTIONS = ("SKIRMISH_FIRE_SPECIAL_POWER_AT_MOST_COST", "NAMED_FIRE_SPECIAL_POWER_AT_WAYPOINT",
                "TEAM_ALL_USE_COMMANDBUTTON_ON_NEAREST_OBJECTTYPE", "NAMED_USE_COMMANDBUTTON_ABILITY_AT_WAYPOINT",
                "TEAM_USE_COMMANDBUTTON_ABILITY_ON_NAMED")

PowerSpec = collections.namedtuple("PowerSpec", "player scripts teams sources fixed")
Power = collections.namedtuple("Power", "side script key power button sources spot")


def _powers(path, scripts, teams=None, sources=None, fixed=None):
    return PowerSpec(PLAYER_BY_MAP.get(path, PLAYER), scripts, teams or {}, sources or {}, fixed or {})


def _sneaks(side):
    # Chaos named the first one 'Sneak Attack 1 ' (trailing space)
    return [(side, f"Sneak Attack {i}{' ' if i == 1 and not b else ''}{b}") for i in range(1, 5)
            for b in ("", " - Backup")]


_CAPTURE = [("AIOpponent", f"ParticleCannon_Fire_Particle {i} (Particle 1 Capture)") for i in (2, 3)]
_LEANG = [("PlyrBossGeneral", n) for n in ("Artillery Barrage", "EMP Bomb", "Shockwave Bombs", "Badger Strike",
                                          "Grinder Mines Fire")]
POWERS = {
    CHEM: _powers(CHEM, [("SkirmishGLA", n) for n in ("SCI - Fire Anthrax Bomb", "SCI - Fire Nerve Gas Bomb",
                                                       "SCI - Fire Amboosh", "SCI - Fire Anthrax Omega",
                                                       "Anthrax Omega Fire")],
                  # Anthrax Omega only rides on his Command Bus, which has a team of its own
                  {("SkirmishGLA", "SCI - Fire Anthrax Omega"): "GLA Command Bus",
                   ("SkirmishGLA", "Anthrax Omega Fire"): "GLA Command Bus"}),
    NUKE: _powers(NUKE, [("AIOpponent", f"Nuke Generals Power_{n} Fire")
                         for n in ("Artillery Strike", "Carpet Bomb", "Cluster Mines")]),
    DEMO: _powers(DEMO, [("AIOpponent", "GLA Fire Paradrop"), ("AIOpponent", "GLA Fire Demo Trap Ambush")]),
    TANK: _powers(TANK, [("AIOpponent", n) for n in ("TankGen_Artillery Barrage_Fire", "TankGen_Tank Paradrop_Fire",
                                                      "TankGen_EMP Pulse_Fire")]),
    STEALTH: _powers(STEALTH,
                     [("(neutral)", f"Anthrax-Attack 1A - {d}") for d in ("EASY", "NORM", "HARD")]
                     + [("(neutral)", f"Sneak-Attack 1 - {d}") for d in ("NORM", "HARD")]
                     + _sneaks("AIOpponent") + [("AIOpponent", f"LaunchAmbush-B{i}") for i in range(1, 5)]
                     + [("AIOpponent", f"HARD-LaunchAmbush-B{i}") for i in range(1, 5)]
                     + [("AIOpponent2", "Underminer2")] + _sneaks("AIOpponent2")
                     + [("AIOpponent2", "SCI - Fire Barrel Bombs"), ("AIOpponent2", "SCI - Fire Skydivers")],
                     # Chaos's Easy anthrax order names a team its command center is not in; the Underminer power
                     # rides on a placed Underminer with its own team
                     {("(neutral)", "Anthrax-Attack 1A - EASY"): "teamAIOpponent2",
                      ("AIOpponent2", "Underminer2"): "AI2Underminer"}),
    LASER: _powers(LASER, [("PlyrAmericaLaserGeneral", n) for n in ("Moniter F22", "SCI - Paradrop Fire",
                                                                     "SCI - Fuel Air Fire", "SCI - Leaflet Fire",
                                                                     "SCI - Spectre Fire")]),
    # cannons 2-3 fire at cannon 1 once the player captures it: the ring goes on cannon 1
    SUPW: _powers(SUPW, [("AIOpponent", n) for n in ("DaisyCutter-Attack 2A", "DaisyCutter-Attack 2A Original",
                                                      "A10-Attack 3", "Cruise Missile Fire")] + _CAPTURE,
                  fixed={k: "ParticleCannon1" for k in _CAPTURE}),
    # 'GEN - Fire A10 SW' aims at the player's superweapons from a spawned dummy command center's team
    AIR: _powers(AIR, [("AirGen_Grainger", n) for n in ("GEN - Fire A10", "GEN - Fire A10 old", "GEN - Fire Spectre",
                                                         "GEN - Fire HALO", "GEN - Fire Cawpet Bomber",
                                                         "GEN - Fire A10 SW")]),
    # Leang: his 3 command centers (and command tank) share one team, so a team order would fire from all of them;
    # these shared-timer powers fire from the first named one still standing
    BOSS: _powers(BOSS, _LEANG, sources={k: _named("ChinaCC1", "ChinaCC2", "ChinaCC3", "commandTank") for k in _LEANG}),
}

# fire scripts left alone, with why no warning is needed
DEAD_POWERS = {  # {(side, script): (power, side owning it, reason)}: nothing on the map carries the power
    NUKE: {("AIOpponent", "Nuke Generals Power_Nuke Drop Fire"):
           ("Nuke_SuperweaponNukeDrop", "AIOpponent", "no object in Chaos v49 carries this power"),
           ("AIOpponent", "Nuke Generals Power_Cluster Bomb Fire"):
           ("Nuke_SuperweaponNukeDrop", "AIOpponent", "no object in Chaos v49 carries this power")},
    DEMO: {("AIOpponent", "GLA Fire Dirty Nuke"):
           ("SuperweaponDetonateDirtyNuke", "AIOpponent", "only CINE_ConvoyTruckArmedWithNuke carries it; none on the map")},
    TANK: {("AIOpponent", "TankGen_Cluster Mines_Fire"):
           ("SuperweaponClusterMines", "AIOpponent", "Kwai's Tank_ command center lacks it (other generals' have it)"),
           ("AIOpponent", "TankGen_Carpet Bomb_Fire"):
           ("SuperweaponCarpetBomb", "AIOpponent", "Kwai's buildings lack it (cargo planes and US/GLA ones have it)")},
    SUPW: {("AIOpponent", "MOAB-Attack 2B"):
           ("SuperweaponMOAB", "AIOpponent", "only B3 bombers carry it; Alexander has none"),
           ("AIOpponent", "Specter-Attack A"):
           ("SupW_CruiseMissile", "AIOpponent", "only CruiseMissileold carries it; none on the map")},
    AIR: {("AirGen_Grainger", "GEN - Fire MOAB"):
          ("SuperweaponMOAB", "AirGen_Grainger", "only B3 bombers carry it; Granger has none")},
}
HARMLESS = {
    "SuperweaponEmergencyRepair": "repairs the enemy's own units",
    "Early_SuperweaponEmergencyRepair": "repairs the enemy's own units",
    "Slth_SuperweaponGPSScrambler": "hides the enemy's own base",
    "ChineseHackedSpecialPowerSpySatellite": "reveals an area",
    "SpecialAbilityRebelCaptureBuilding": "a rebel captures a building",
}
CINEMATIC = {  # intro cinematics: fire at cinematic waypoints in the first minute
    NUKE: {("AIOpponent", n): "intro: a nuke at the cinematic waypoint"
           for n in ("SP1.6_Drop the Bomb!", "SP1.6_Drop the Bomb!_USA", "SP1.6_Drop the Bomb!_China")},
    LASER: {("(neutral)", "INTRO - Particle Cannon Fire"): "intro: the cinematic cannon's beam"},
    SUPW: {("(neutral)", "IntroParticleCannon_Fire1"): "intro: the cinematic cannons' beams"},
    BOSS: {("ThePlayer", n): "intro cinematic" for n in ("CINE - particle cannon fire", "CINE - scud fire",
                                                         "CINE - nuke fire")},
}


def _fire_power(a):
    v = [p.str_value for p in a.params]
    if a.name.startswith(("TEAM_ALL_USE", "NAMED_USE", "TEAM_USE")):
        return BUTTON_POWERS.get(v[1])
    return v[1] if len(v) > 1 else None


def power_of(script):
    """The power a fire script fires (the first fire action with a power the patch warns about)."""
    return next((p for a in script.actions if a.name in FIRE_ACTIONS for p in [_fire_power(a)] if p in RADIUS), None)


def _team_of(script, spec, named):
    """`named()` gives {object or build-list name: team}; it is only called for a NAMED_ fire action."""
    key = (script.side, script.name)
    if key in spec.teams:
        return spec.teams[key]
    a = next(a for a in script.actions if a.name in FIRE_ACTIONS and _fire_power(a) in RADIUS)
    first = a.params[0].str_value
    if a.name.startswith("SKIRMISH"):
        return "team" + (script.side if first.startswith("<") else first)
    if a.name.startswith("TEAM_"):
        return first
    return named().get(first)


def _power_script(scripts, side, name):
    """The one script of that side and name that fires a warned power (Leang reuses names for science grants)."""
    found = [s for s in scripts if (s.side, s.name) == (side, name) and power_of(s)]
    return found[0] if len(found) == 1 else None


def power_entries(path, buf):
    """[Power] for the map's warned general's powers, keyed "PW 0", "PW 1", ... in POWERS order."""
    spec = POWERS.get(path)
    if not spec:
        return []
    scripts, objects = iter_scripts(buf), {o.name: o for o in placed(buf) if o.name}
    hm = heightmap(buf) if spec.fixed else None

    @functools.cache
    def named():  # built once per map, and only if some script fires from a named object
        teams = {e.name: "team" + e.side for e in build_lists(buf) if e.name}
        teams.update({name: o.team for name, o in objects.items()})
        return teams

    out = []
    for i, (side, name) in enumerate(spec.scripts):
        s = _power_script(scripts, side, name)
        if s is None:
            raise StrikesMismatch(f"{path}: {side} / {name!r}: not exactly one script firing a warned power")
        power = power_of(s)
        if (side, name) in spec.sources:
            sources, button = spec.sources[(side, name)], POWER_BUTTONS.get(power)
        else:
            sources, button = (warn.Source("team", _team_of(s, spec, named), None),), POWER_BUTTONS[power]
        spot = None
        if (side, name) in spec.fixed:
            o = objects[spec.fixed[(side, name)]]
            spot = (o.x, o.y, hm.height_at(o.x, o.y))
        out.append(Power(side, name, f"PW {i}", power, button, sources, spot))
    return out


def power_warn_scripts(e):
    if e.spot is not None:
        return [warn.warn_name(e.key, "Fixed")]
    return [warn.warn_name(e.key, f"Base {k}") for k in range(4)]


def power_fire_names(e):
    return [warn.fire_name(e.key, "Power", j) for j in range(len(e.sources))]


def power_diameter(e):
    # a superweapon fired through a power script (Alexander's cannons at a captured cannon 1) rings its real footprint
    return markers.ring_diameter(max(SW_FOOTPRINT.get(e.power, RADIUS[e.power]), RING_FLOOR))


def _power_scripts(m, e, spots, hm):
    d, warns, fires = power_diameter(e), power_warn_scripts(e), power_fire_names(e)
    out = []
    if e.spot is None:
        for k, (x, y) in enumerate(spots):
            acts = warn.warn_actions(e.key, warn.Spot("base", (x, y, hm.height_at(x, y)), None), d, fires)
            acts += [("SET_COUNTER", [BASE_TURN, (k + 1) % len(spots)])]
            acts += [("DISABLE_SCRIPT", [w]) for w in warns if w != warns[k]]
            out.append(mapwrite.encode_script(m, warns[k], [("COUNTER", [BASE_TURN, EQUAL, k])], acts, oneshot=True,
                                              delay=0, active=False))
    else:
        out.append(mapwrite.encode_script(m, warns[0], [("CONDITION_TRUE", [])],
                                          warn.warn_actions(e.key, warn.Spot("fixed", e.spot, None), d, fires),
                                          oneshot=True, delay=0, active=False))
    out += warn.fire_scripts(m, e.key, "Power", e.side, e.power, e.button, e.sources, all_fires=fires,
                             pending_value=None, after_fire=[], clear_s=PW_CLEAR)
    out += warn.cleanup_scripts(m, e.key, fires, on_cancel=[])
    return out


def spot_marks(path, buf):
    """[(marker name, Spot)] for every spot a warned strike can hit: the 4 base spots, then the far spots of the map's
    superweapon groups (each once)."""
    hm = heightmap(buf)
    marks = [(f"PRIV Spot Base {k}", warn.Spot("base", (x, y, hm.height_at(x, y)), None))
             for k, (x, y) in enumerate(base_spots(path, buf))]
    far = list(dict.fromkeys(wp for g in GROUPS.get(path, []) for wp in g.spots))
    return marks + [(f"PRIV Spot Far {k}", warn.Spot("far", None, wp)) for k, wp in enumerate(far)]


def _spot_script(m, path, buf):
    acts = []
    for name, spot in spot_marks(path, buf):
        if spot.waypoint:
            acts.append(("CREATE_NAMED_ON_TEAM_AT_WAYPOINT", [name, markers.SPOT_TYPE, warn.NEUTRAL_TEAM, spot.waypoint]))
        else:
            acts.append(("UNIT_SPAWN_NAMED_LOCATION_ORIENTATION",
                         [name, markers.SPOT_TYPE, warn.NEUTRAL_TEAM, tuple(float(v) for v in spot.xyz), 0.0]))
    return mapwrite.encode_script(m, SPOTS_SCRIPT, [("CONDITION_TRUE", [])], acts, oneshot=True, delay=0)


def strike_strings(path, buf):
    """{label: text} for every warning on the map (its map.str)."""
    out = superweapon_strings(path)
    for e in power_entries(path, buf):
        out.update(warn.strike_strings(e.key, e.power, ["fixed" if e.spot else "base"], long_clock=False))
    return out


def marker_diameters(path, buf):
    """Every ring diameter the map's warnings use."""
    return {sw_diameter(g) for g in GROUPS.get(path, [])} | {power_diameter(e) for e in power_entries(path, buf)}


def _is_fire(a):
    return "FIRE_SPECIAL_POWER" in a.name or "COMMANDBUTTON" in a.name


def harmless_else(script, retired):
    """A retired script's ELSE branch runs every time it is evaluated (its conditions are now never true). Allowed:
    passing on to another retired script (Townes's cannon chain), resetting a timer, and fire actions, which the
    patch drops (Townes's 'BPC_5' has its test the wrong way round and fires in its ELSE branch)."""
    for a in script.else_actions:
        target = a.params[0].str_value if a.params else ""
        if a.name in ("CALL_SUBROUTINE", "ENABLE_SCRIPT", "DISABLE_SCRIPT") and target in retired:
            continue
        if a.name in ("SET_MILLISECOND_TIMER", "SET_TIMER") or _is_fire(a):
            continue
        return False
    return True


# ---------------------------------------------------------------- the patch

def patch_strikes(path, buf):
    """Return the map with the superweapon rule and every warned strike added. Raises StrikesMismatch (listing every
    problem) before changing anything."""
    groups = GROUPS.get(path, [])
    scripts = iter_scripts(buf)
    found = collections.Counter((s.side, s.name) for s in scripts)
    by = {(s.side, s.name): s for s in scripts}
    problems = []
    if any(s.name == CLOCKS_SCRIPT for s in scripts):
        problems.append("the strike scripts are already there")
    spots = waypoints(buf)
    owners = team_owners(buf)
    named = {o.name for o in placed(buf) if o.name} | {e.name for e in build_lists(buf) if e.name}
    for g in groups:
        for name in g.retire:
            if found[(g.side, name)] != 1:
                problems.append(f"{g.side} / {name!r}: found {found[(g.side, name)]} scripts, expected 1")
            elif not harmless_else(by[(g.side, name)], g.retire):
                problems.append(f"{g.side} / {name!r}: has ELSE actions, which a never-true condition would run")
        for spot in g.spots:
            if len(spots.get(spot, [])) != 1:
                problems.append(f"spot {spot!r}: found {len(spots.get(spot, []))} waypoints, expected 1")
    try:
        entries = power_entries(path, buf)
    except (StrikesMismatch, KeyError) as e:
        problems.append(str(e))
        entries = []
    for e in entries:
        s = _power_script(scripts, e.side, e.script)
        if s.else_actions:
            problems.append(f"{e.side} / {e.script!r}: has ELSE actions, which would run while a warning is pending")
        for src in e.sources:
            if (src.kind == "team" and src.name not in owners) or (src.kind == "named" and src.name not in named):
                problems.append(f"{e.side} / {e.script!r}: source {src.name!r} not in the map")
    if problems:
        raise StrikesMismatch(f"{path} does not match what the strike rules expect:\n  " + "\n  ".join(problems))

    out, m = mapwrite.ensure_names(buf, list(mapwrite.SPEC))
    retire = mapwrite.encode_call(m, "Condition", "COUNTER", [RETIRED, EQUAL, 1])
    for g in groups:
        for name in g.retire:
            s = next(x for x in iter_scripts(out) if (x.side, x.name) == (g.side, name))
            out = mapwrite.rewrite_script(out, s, add_condition=retire,
                                          replace_else={i: [] for i, a in enumerate(s.else_actions) if _is_fire(a)})
    for e in entries:
        s = _power_script(iter_scripts(out), e.side, e.script)
        n = warn.names(e.key)
        # no warning pending for this power from this source, from this script or any other (the power stays ready
        # during the 30 s, and Chaos often has several scripts firing one power, like Kassad's 8 sneak attacks)
        siblings = [x for x in entries if x.power == e.power and x.sources == e.sources]
        guard = b"".join(mapwrite.encode_call(m, "Condition", "COUNTER", [warn.names(x.key)["pending"], EQUAL, 0])
                         for x in siblings)
        start = [mapwrite.encode_call(m, "ScriptAction", "SET_COUNTER", [n["pending"], 1])]
        start += [mapwrite.encode_call(m, "ScriptAction", "ENABLE_SCRIPT", [w]) for w in power_warn_scripts(e)]
        fires = [i for i, a in enumerate(s.actions) if a.name in FIRE_ACTIONS]
        first = next(i for i in fires if _fire_power(s.actions[i]) == e.power)
        out = mapwrite.rewrite_script(out, s, add_condition=guard, replace={i: (start if i == first else []) for i in fires})
    new = [mapwrite.encode_script(m, CLOCKS_SCRIPT, [("CONDITION_TRUE", [])],
                                  [("ENABLE_COUNTDOWN_TIMER_DISPLAY", [])], oneshot=True, delay=0)]
    if groups or entries:
        base, hm = base_spots(path, buf), heightmap(buf)
        new.append(_spot_script(m, path, buf))
        for g in groups:
            new += _group_scripts(m, g, base, hm, group_templates(path, buf, g))
        for e in entries:
            new += _power_scripts(m, e, base, hm)
    return mapwrite.insert_scripts(out, new, last=True)

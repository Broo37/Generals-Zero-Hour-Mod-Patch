"""Copies of udr's USA Chaos Laser missions where the player is General Granger, the Air Force General, instead of
Townes.

Each copy "USA0N Chaos Air Force" in the user's Maps folder (USA01-09, 11, 12; USA10's player is plain USA, the
Burton mission, so there is nothing to swap) gets:
- the player's Townes side (FactionAmericaLaserGeneral) switched to FactionAmericaAirForceGeneral (Granger's rank
  tree, side bar and general powers). USA12's unused Air Force side stays as it is (IDLE_SIDES);
- every Townes thing on the map turned into Granger's, whoever owns it: placed objects, team unit lists and script
  parameters. Lazr_X becomes AirF_X, or a stand-in where Granger has no twin;
- the Spectre Gunship and Emergency Repair names in the player's science locks and grants switched to Granger's (udr
  switched those lock scripts off; the names follow anyway);
- (build part) udr's map.ini blocks for Townes's buildings moved to Granger's (USA09: the Command Center's 20 s build
  time, the War Factory's drone gun grant).
No side-bar block: Granger's side-bar powers share no type with the plain USA Command Center's. The build stops when
a copy would give the player a side-bar clash Townes did not have, apart from the accepted ones (ACCEPTED_CLASHES:
Granger's HALO Drop has the GLA Rebel Ambush's type, so a captured GLA Command Center can take the side-bar button).

The logic lives in tools/play_as.py (shared with the Tao, Infantry, Demolition and Toxin builds); this file is
Granger's table. udr's own folders are only read. See docs/play-as-air-force.md.

usage: python -I build_play_as_air_force.py [--maps <Maps folder>]
For each (source, copy) in COPIES: reads Maps\\<source>\\ and writes Maps\\<copy>\\ (map, preview, wave file,
map.ini), which the game lists under the folder's name after its next start.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import play_as  # noqa: E402

AIR_FORCE_FACTION = "FactionAmericaAirForceGeneral"
TOWNES_MAPS = play_as.TOWNES_SOURCE.maps

# Townes things Granger has no AirF_ twin of (docs/superpowers/specs/2026-12-16-play-as-air-force-design.md)
STAND_INS = {
    "Lazr_AmericaTankCrusader": "AirForce_AmericaTankCrusader",   # his Sheridan, in the War Factory's Crusader slot
    "Lazr_AmericaTankPaladin": "AmericaTankPaladin",              # plain: udr's gift tanks stay as strong
    "Lazr_SCIENCE_Paradrop1": "SCIENCE_HALOdrop1",                # USA01's (switched-off) locks name his drop
    "Lazr_SCIENCE_Paradrop2": "SCIENCE_HALOdrop2",
    "Lazr_SCIENCE_Paradrop3": "SCIENCE_HALOdrop3",
}
# ...and those that only sit in conditions, lists and locks: left as they are (a udr trigger line that looks only for
# the ICBM never fires for Granger; lines that also count the Particle Cannon still do: docs/play-as-air-force.md)
LEFTOVERS = {"Lazr_AmericaParticleBombLauncher", "Lazr_AmericaTankBigLaserTank", "Lazr_AmericaVehicleIxDrone",
             "Lazr_AmericaVehicleBattleDrone", "Lazr_AmericaPDLTower", "Lazr_AmericaPDLTowerReal", "Lazr_CelebrusTurret"}
# Townes's Spectre Gunship and Emergency Repair levels become Granger's; only in the player's science lines
SCIENCES = {
    "SCIENCE_SpectreGunshipSolo": "SCIENCE_SpectreGunship1",
    "SCIENCE_SpectreGunshipSolo2": "SCIENCE_SpectreGunship2",
    "SCIENCE_SpectreGunshipSolo3": "SCIENCE_SpectreGunship3",
    **{f"SCIENCE_EmergencyRepair{n}": f"Early_SCIENCE_EmergencyRepair{n}" for n in (1, 2, 3)},
}
# USA12 has an Air Force side udr never uses: one team, nothing placed, no scripts, named by no script line
IDLE_SIDES = {"USA12 Chaos Laser - Unlocked": frozenset({"PlyrAmericaAirForceGeneral"})}
# Granger's HALO Drop (SPECIAL_AMBUSH) shares its type with the GLA Rebel Ambush: once the player captures a GLA
# Command Center, the side-bar HALO Drop button can pick it and do nothing (the button on his own Command Center still
# works). Taking the Ambush off GLA Command Centers would take it from the enemy too, so these stay, as on Toxin's
# GLA09. USA12 also has a Toxin Command Center on its Civilian side.
_HALO = ("SuperweaponHALOdrop", "GLACommandCenter", "SuperweaponRebelAmbush")
ACCEPTED_CLASHES = {
    **{f"USA{n:02d} Chaos Laser - Unlocked": [_HALO] for n in (1, 2, 4, 6, 8, 9, 11)},
    "USA12 Chaos Laser - Unlocked": [("SuperweaponHALOdrop", "Chem_GLACommandCenter", "Chem_SuperweaponRebelAmbush"),
                                     _HALO],
}
COMMENT = "; Play as Air Force (build_play_as_air_force.py)"   # unused: no copy gets a side-bar block

AIR_FORCE = play_as.General(
    label="Air Force", map_word="Air Force", faction=AIR_FORCE_FACTION, prefix="AirF_", source=play_as.TOWNES_SOURCE,
    stand_ins=STAND_INS, leftovers=LEFTOVERS, sciences=SCIENCES, own_cc="AirF_AmericaCommandCenter",
    side_bar="AirF_SpecialPowerShortcutUSA", cc_tags={}, expected_clashes=[], fix_comment=COMMENT,
    script_prefix="PlayAsAirForce_", accepted_clashes=ACCEPTED_CLASHES, no_fix=frozenset(TOWNES_MAPS),
    idle_sides=IDLE_SIDES)

COPIES = AIR_FORCE.copies


def main(argv=None):
    play_as.main(AIR_FORCE, argv, __doc__.splitlines()[0])


if __name__ == "__main__":
    main()

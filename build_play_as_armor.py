"""Copies of udr's USA Chaos Laser missions where the player is the Armor General (Chaos's taunts call him Ironside)
instead of Townes.

Each copy "USA0N Chaos Armor" in the user's Maps folder (USA01-09, 11, 12; USA10's player is plain USA, the Burton
mission, so there is nothing to swap) gets:
- the player's Townes side (FactionAmericaLaserGeneral) switched to FactionAmericaArmorGeneral (his rank tree, side
  bar and general powers);
- every Townes thing on the map turned into his, whoever owns it: placed objects, team unit lists and script
  parameters. Lazr_X becomes Armor_X (the Laser Paladin his Mammoth, the Laser Crusader his Wraith), or a stand-in
  where he has no twin he can build;
- Townes's Railgun Artillery science in the player's lock lines switched to his Mammoth Mattress science (udr switched
  those lock scripts off; the names follow anyway);
- udr's hidden plain A-10 levels in the player's lock lines set to Available (on his promotion screen, not Townes's:
  the Tao-set rule). Every one sits in a script udr switched off;
- (build part) udr's map.ini blocks for Townes's buildings moved to his (USA09: the Command Center's 20 s build time,
  the War Factory's drone gun grant).
No side-bar block: his B-52 strike shares a type with the plain USA Command Center's Carrier Airstrike (CC_TAGS), and
his Artillery Barrage with GLA's and China's Command Centers. Each only matters once the player captures such a
building (ACCEPTED_CLASHES); a block would take those powers from every side's buildings, allies' too. The build stops
when a copy would give the player any other side-bar clash Townes did not have.

The logic lives in tools/play_as.py (shared with the Tao, Infantry, Demolition, Toxin, Air Force and Super Weapon
builds); this file is his table. udr's own folders are only read. See docs/play-as-armor.md.

usage: python -I build_play_as_armor.py [--maps <Maps folder>]
For each (source, copy) in COPIES: reads Maps\\<source>\\ and writes Maps\\<copy>\\ (map, preview, wave file,
map.ini), which the game lists under the folder's name after its next start.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import play_as  # noqa: E402

ARMOR_FACTION = "FactionAmericaArmorGeneral"
TOWNES_MAPS = play_as.TOWNES_SOURCE.maps

# Townes things he has no Armor_ twin of that he can build (docs/superpowers/specs/2026-12-17-play-as-armor-design.md);
# a stand-in beats a twin, so Chaos's unbuildable Armor_AmericaVehicleTomahawk never reaches a map
STAND_INS = {
    "Lazr_AmericaVehicleTomahawk": "Armor_ArmericaVehicleHowitzer",      # Railgun Artillery -> his Mammoth Mattress
    "Lazr_AmericaVehicleComanche": "Armor_AmericaVehicleLittleBird",     # OP Laser Comanche -> his Missile Bird
    "Lazr_AmericaFireBase": "AmericaFireBase",                           # Laser Designator Base -> plain Fire Base
    "Lazr_AmericaInfantryChronoSoldier": "AmericaInfantryChronoSoldier",
    "Lazr_AmericaInfantryPathfinder": "AmericaInfantryPathfinder",
    "Lazr_SCIENCE_Paradrop1": "SCIENCE_CrusaderParadrop1",               # USA01's (switched-off) locks name his drop
    "Lazr_SCIENCE_Paradrop2": "SCIENCE_CrusaderParadrop2",
    "Lazr_SCIENCE_Paradrop3": "SCIENCE_CrusaderParadrop3",
    "Lazr_SCIENCE_A10ThunderboltMissileStrike1": "SCIENCE_A10ThunderboltMissileStrike1",   # his A-10 is the plain one
    "Lazr_SCIENCE_A10ThunderboltMissileStrike2": "SCIENCE_A10ThunderboltMissileStrike2",
    "Lazr_SCIENCE_A10ThunderboltMissileStrike3": "SCIENCE_A10ThunderboltMissileStrike3",
}
# ...and those that only sit in conditions, lists and locks: left as they are (a udr trigger line that looks only for
# the ICBM never fires for him; lines that also count the Particle Cannon still do: docs/play-as-armor.md). Chaos's
# Armor_AmericaVehicleDualM198 is an empty stub with no weapons
LEFTOVERS = {"Lazr_AmericaParticleBombLauncher", "Lazr_AmericaTankBigLaserTank", "Lazr_AmericaVehicleIxDrone",
             "Lazr_AmericaVehicleBattleDrone", "Lazr_AmericaPDLTower", "Lazr_AmericaPDLTowerReal", "Lazr_CelebrusTurret",
             "Lazr_AmericaVehicleDualM198", "Lazr_AmericaJetStealthFighter"}
# Townes's Railgun Artillery science becomes his Mammoth Mattress science: the stand-in above needs it (only in
# USA01's switched-off locks; added after the final review). He has no Spectre Gunship, Pathfinder or Mech Ambush, and
# Leaflet Drop, Daisy Cutter and Emergency Repair have the same names on both promotion screens
SCIENCES = {"SCIENCE_USALaserArtillary": "SCIENCE_Howitzer"}
# the plain USA Command Center's power that shares a type with his side bar: pinned by check_chaos, never removed
# (no_fix on every map)
CC_TAGS = {"ModuleTag_Hornet01": "SuperweaponCarrierAirstrike"}
_B52 = ("SuperweaponB52CruisMissileStrike", "AmericaCommandCenter", "SuperweaponCarrierAirstrike")
EXPECTED_CLASHES = [_B52]
# after the player captures one of these Command Centers, the side-bar button of that type may pick it and fire
# nothing (the button on his own Command Center still works). USA08/09 place plain USA ones; GLA's (and on USA12
# Thrax's) Skydiver Bomb and China's Artillery Barrage share his Artillery Barrage's type
_ARTY_GLA = ("SuperweaponUSAArtilleryBarrage", "GLACommandCenter", "SuperweaponSkydiverBomb")
_ARTY_CHINA = ("SuperweaponUSAArtilleryBarrage", "ChinaCommandCenter", "SuperweaponArtilleryBarrage")
_ARTY_CHEM = ("SuperweaponUSAArtilleryBarrage", "Chem_GLACommandCenter", "SuperweaponSkydiverBomb")
ACCEPTED_CLASHES = {
    "USA01 Chaos Laser - Unlocked": [_ARTY_GLA],
    "USA02 Chaos Laser - Unlocked": [_ARTY_GLA],
    "USA04 Chaos Laser - Unlocked": [_ARTY_GLA],
    "USA06 Chaos Laser - Unlocked": [_ARTY_CHINA, _ARTY_GLA],
    "USA07 Chaos Laser - Unlocked": [_ARTY_CHINA],
    "USA08 Chaos Laser - Unlocked": [_ARTY_GLA, _B52],
    "USA09 Chaos Laser - Unlocked": [_ARTY_GLA, _B52],
    "USA11 Chaos Laser - Unlocked": [_ARTY_GLA],
    "USA12 Chaos Laser - Unlocked": [_ARTY_CHEM, _ARTY_GLA],
}
COMMENT = "; Play as Armor (build_play_as_armor.py)"   # unused: no copy gets a side-bar block

ARMOR = play_as.General(
    label="Armor", map_word="Armor", faction=ARMOR_FACTION, prefix="Armor_", source=play_as.TOWNES_SOURCE,
    stand_ins=STAND_INS, leftovers=LEFTOVERS, sciences=SCIENCES, own_cc="Armor_AmericaCommandCenter",
    side_bar="Armor_SpecialPowerShortcutUSA", cc_tags=CC_TAGS, expected_clashes=EXPECTED_CLASHES, fix_comment=COMMENT,
    script_prefix="PlayAsArmor_", accepted_clashes=ACCEPTED_CLASHES, no_fix=frozenset(TOWNES_MAPS))

COPIES = ARMOR.copies


def main(argv=None):
    play_as.main(ARMOR, argv, __doc__.splitlines()[0])


if __name__ == "__main__":
    main()

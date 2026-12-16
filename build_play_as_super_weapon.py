"""Copies of udr's USA Chaos Laser missions where the player is General Alexander, the Super Weapon General, instead
of Townes.

Each copy "USA0N Chaos Super Weapon" in the user's Maps folder (USA01-09, 11, 12; USA10's player is plain USA, the
Burton mission, so there is nothing to swap) gets:
- the player's Townes side (FactionAmericaLaserGeneral) switched to FactionAmericaSuperWeaponGeneral (Alexander's rank
  tree, side bar and general powers);
- every Townes thing on the map turned into Alexander's, whoever owns it: placed objects, team unit lists and script
  parameters. Lazr_X becomes SupW_X, or a stand-in where Alexander has no twin;
- the Spectre Gunship and Leaflet Drop names in the player's science lines switched to his (udr switched those lock
  scripts off; the names follow anyway);
- (build part) udr's map.ini blocks for Townes's buildings moved to Alexander's (USA09: the Command Center's 20 s
  build time, the War Factory's drone gun grant).
No side-bar block: three of his side-bar powers share a type with the plain USA Command Center's (CC_TAGS), but
Townes already had two of those clashes on udr's maps and the third only matters once the player captures a plain
Command Center (USA08, USA09: ACCEPTED_CLASHES). A block would take those powers from every side's plain Command
Center, allies' too. The build stops when a copy would give the player any other side-bar clash Townes did not have.
His own Command Center holds the Carpet Bomb and the Hypersonic Cruise Missile, one type: Chaos's own (OWN_CLASHES).

The logic lives in tools/play_as.py (shared with the Tao, Infantry, Demolition, Toxin and Air Force builds); this file
is Alexander's table. udr's own folders are only read. See docs/play-as-super-weapon.md.

usage: python -I build_play_as_super_weapon.py [--maps <Maps folder>]
For each (source, copy) in COPIES: reads Maps\\<source>\\ and writes Maps\\<copy>\\ (map, preview, wave file,
map.ini), which the game lists under the folder's name after its next start.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import play_as  # noqa: E402

SUPER_WEAPON_FACTION = "FactionAmericaSuperWeaponGeneral"
TOWNES_MAPS = play_as.TOWNES_SOURCE.maps

# Townes things Alexander has no SupW_ twin of (docs/superpowers/specs/2026-12-16-play-as-super-weapon-design.md)
STAND_INS = {
    "Lazr_AmericaTankPaladin": "AmericaTankPaladin",              # plain: udr's gift tanks stay as strong
    "Lazr_SCIENCE_Paradrop1": "SCIENCE_TurretParadrop1",          # USA01's (switched-off) locks name his drop
    "Lazr_SCIENCE_Paradrop2": "SCIENCE_TurretParadrop2",
    "Lazr_SCIENCE_Paradrop3": "SCIENCE_TurretParadrop3",
}
# ...and those that only sit in conditions, lists and locks: left as they are (a udr trigger line that looks only for
# the ICBM never fires for Alexander; lines that also count the Particle Cannon still do: docs/play-as-super-weapon.md)
LEFTOVERS = {"Lazr_AmericaParticleBombLauncher", "Lazr_AmericaTankBigLaserTank", "Lazr_AmericaVehicleIxDrone",
             "Lazr_AmericaVehicleBattleDrone", "Lazr_AmericaPDLTower", "Lazr_AmericaPDLTowerReal", "Lazr_CelebrusTurret"}
# Townes's Spectre Gunship levels and Leaflet Drop become Alexander's; only in the player's science lines (Emergency
# Repair, Daisy Cutter, MOAB and Pathfinder have the same names on both screens)
SCIENCES = {
    "SCIENCE_SpectreGunshipSolo": "SCIENCE_SpectreGunship1",
    "SCIENCE_SpectreGunshipSolo2": "SCIENCE_SpectreGunship2",
    "SCIENCE_SpectreGunshipSolo3": "SCIENCE_SpectreGunship3",
    "SCIENCE_LeafletDrop": "Early_SCIENCE_LeafletDrop",
}
# the plain USA Command Center's powers that share a type with his side bar: pinned by check_chaos, never removed
# (no_fix on every map)
CC_TAGS = {"ModuleTag_22": "SuperweaponParadropAmerica", "ModuleTag_26": "SuperweaponA10ThunderboltMissileStrike",
           "ModuleTag_Hornet01": "SuperweaponCarrierAirstrike"}
_CRUISE = ("SuperweaponHyperSonicCruiseMissile", "AmericaCommandCenter", "SuperweaponCarrierAirstrike")
_OWN = ("SuperweaponHyperSonicCruiseMissile", "SupW_AmericaCommandCenter", "SuperweaponCarpetBomb")
EXPECTED_CLASHES = [("SuperweaponTurretParadrop", "AmericaCommandCenter", "SuperweaponParadropAmerica"),
                    ("SupW_SuperweaponA10ThunderboltMissileStrike", "AmericaCommandCenter",
                     "SuperweaponA10ThunderboltMissileStrike"),
                    _CRUISE, _OWN]
OWN_CLASHES = [_OWN]
# Townes had the Paradrop and A-10 clashes with the plain Command Center; the Cruise Missile one is new. USA08 and
# USA09 place plain USA Command Centers the player could capture: after that the side-bar Cruise Missile button may
# pick one and do nothing (the button on his own Command Center still works)
ACCEPTED_CLASHES = {"USA08 Chaos Laser - Unlocked": [_CRUISE], "USA09 Chaos Laser - Unlocked": [_CRUISE]}
COMMENT = "; Play as Super Weapon (build_play_as_super_weapon.py)"   # unused: no copy gets a side-bar block

SUPER_WEAPON = play_as.General(
    label="Super Weapon", map_word="Super Weapon", faction=SUPER_WEAPON_FACTION, prefix="SupW_",
    source=play_as.TOWNES_SOURCE, stand_ins=STAND_INS, leftovers=LEFTOVERS, sciences=SCIENCES,
    own_cc="SupW_AmericaCommandCenter", side_bar="SupW_SpecialPowerShortcutUSA", cc_tags=CC_TAGS,
    expected_clashes=EXPECTED_CLASHES, fix_comment=COMMENT, script_prefix="PlayAsSuperWeapon_",
    accepted_clashes=ACCEPTED_CLASHES, no_fix=frozenset(TOWNES_MAPS), own_clashes=OWN_CLASHES)

COPIES = SUPER_WEAPON.copies


def main(argv=None):
    play_as.main(SUPER_WEAPON, argv, __doc__.splitlines()[0])


if __name__ == "__main__":
    main()

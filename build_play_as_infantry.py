"""Copies of udr's China Chaos Tank missions where the player is the Infantry General instead of Kwai (Tank General).

Each copy "China0N Chaos Infantry" in the user's Maps folder gets:
- the player's side switched to FactionChinaInfantryGeneral (Chaos's "China Man-Spam": his rank tree, side bar and
  general powers);
- every Kwai thing on the map turned into his, whoever owns it: placed objects, team unit lists and script
  parameters. Tank_X becomes Infa_X, or a stand-in where he has no twin (Battlemasters become plain China
  Battlemasters, the user's pick);
- the rank-power names in the player's science locks and grants switched to his;
- (build part) a map.ini block that takes Cash Hack off the hidden plain China Command Center so his side-bar Cash
  Hack works, and on China10 the opinion drain switched off;
- on China09, udr's spy-post carpet bomb (his own rank power's name) moved to Kwai's carpet bomb;
- on China01, a spare nuke truck for the intro when udr's truck dies before its blast area.
The build stops when a copy would give the player a side-bar clash Kwai did not have, apart from the three captured
enemy Command Centers the table accepts (ACCEPTED_CLASHES).

The logic lives in tools/play_as.py (shared with build_play_as_tao.py); this file is the Infantry General's table.
udr's own folders are only read. See docs/play-as-infantry.md.

usage: python -I build_play_as_infantry.py [--maps <Maps folder>]
For each (source, copy) in COPIES: reads Maps\\<source>\\ and writes Maps\\<copy>\\ (map, preview, wave file,
map.ini), which the game lists under the folder's name after its next start.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import play_as  # noqa: E402

INFA = "FactionChinaInfantryGeneral"

# Kwai things the Infantry General has no Infa_ twin of (docs/superpowers/specs/2026-12-13-play-as-infantry-design.md)
STAND_INS = {
    "Tank_ChinaTankBattleMaster": "ChinaTankBattleMaster",                    # the user's pick: plain Battlemaster
    "Tank_ChinaTankOriginalEmperor": "Infa_ChinaTankOverlord_PlayerVersion",  # Emperor Overlord -> Battle Fortress
    "Tank_ChinaTankEmperor": "Infa_ChinaTankOverlord_PlayerVersion",          # Object 279
    "Tank_ChinaTankWarMaster": "Infa_ChinaTankOverlord_PlayerVersion",        # War Master (same $1500)
    "Tank_ChinaSentryTower": "Infa_ChinaGattlingCannon",                      # Ramjet Turret
    "Tank_Command_ConstructChinaVehicleHackerVan": "Ifna_Command_ConstructChinaVehicleHackerVan",   # Chaos's spelling
    "Tank_Command_UpgradeChinaNuclearTanks": "Command_UpgradeChinaChainGuns",     # none of his units use Kwai's
    "Tank_Command_UpgradeChinaUraniumShells": "Command_UpgradeChinaBlackNapalm",  # two tank upgrades
    # China06's civilian Industrial Plant (2026-12-20, the user's pick 1): he has no tech building like it; his War
    # Factory costs the same $2000 and sells Chain Guns like Kwai's plant
    "Tank_ChinaIndustrialPlant": "Infa_ChinaWarFactory",
}
# Kwai's rank powers whose Infantry version has another name; only in the player's science lines
SCIENCES = {
    "SCIENCE_ChinaCarpetBomb": "Early_SCIENCE_ChinaCarpetBomb",
    "SCIENCE_Frenzy1": "Early_SCIENCE_Frenzy1",
    "SCIENCE_Frenzy2": "Early_SCIENCE_Frenzy2",
    "SCIENCE_Frenzy3": "Early_SCIENCE_Frenzy3",
    "SCIENCE_TankParadrop1": "Infa_SCIENCE_InfantryParadrop1",   # udr hid Kwai's paradrop on China06, 08 and 10
    "SCIENCE_TankParadrop2": "Infa_SCIENCE_InfantryParadrop2",
    "SCIENCE_TankParadrop3": "Infa_SCIENCE_InfantryParadrop3",
}
CC_TAGS = {"ModuleTag_20": "SuperweaponCashHack"}
EXPECTED_CLASHES = [("Infa_SuperweaponCashHack", play_as.CC, "SuperweaponCashHack")]
# Clashes with an enemy Command Center the player can capture: his Frenzy shares its type (EARLY_SPECIAL_FRENZY) with
# GLA's Mine Trap and USA's Super Spectre Gunship. Kwai has the same kind of clash on these maps already; removing the
# powers would change what the enemy can do (the spec's "Captured enemy Command Centers").
_GLA_CC = [("Early_SuperweaponFrenzy", "GLACommandCenter", "SuperweaponMineTrap")]
ACCEPTED_CLASHES = {
    "China05 Chaos Tank": _GLA_CC,
    "China07 Chaos Tank": list(_GLA_CC),
    "China12 Chaos Tank": [("Early_SuperweaponFrenzy", "AmericaCommandCenter", "SuperweaponSuperSpectreGunship")],
}

INFANTRY = play_as.General(
    label="Infantry", map_word="Infantry", faction=INFA, prefix="Infa_", source=play_as.KWAI_SOURCE,
    stand_ins=STAND_INS,
    leftovers=play_as.LEFTOVERS, sciences=SCIENCES,
    power_plant="Infa_ChinaPowerPlant", own_cc="Infa_ChinaCommandCenter", side_bar="Infa_SpecialPowerShortcutChina",
    cc_tags=CC_TAGS, expected_clashes=EXPECTED_CLASHES,
    fix_comment=("; Play as Infantry (build_play_as_infantry.py): the plain China Command Center loses the power that "
                 "shares a type with the Infantry General's side-bar Cash Hack"),
    script_prefix="PlayAsInfantry_", accepted_clashes=ACCEPTED_CLASHES)

COPIES = INFANTRY.copies


def main(argv=None):
    play_as.main(INFANTRY, argv, __doc__.splitlines()[0])


if __name__ == "__main__":
    main()

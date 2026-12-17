"""Copies of udr's GLA Chaos Stealth missions where the player is the Salvage General instead of Kassad.

Each copy "GLA0N Chaos Salvage" in the user's Maps folder gets:
- every Kassad side (FactionGLAStealthGeneral) switched to FactionGLASalvageGeneral (his rank tree, side bar and
  general powers): the player's, and the sides that become his (GLA08's GLA base, GLA11's POWs and late
  reinforcements). GLA02's two helper sides already have his faction on udr's map (HIS_SIDES) and keep it;
- every Kassad thing on the map turned into his, whoever owns it: placed objects, team unit lists and script
  parameters. Slth_X becomes Salv_X, or a stand-in where he has no twin (his Scud Storm button builds the Soyuz
  Missile, so udr's Scud Storm lines name that);
- udr's locks on Kassad's Recon Vehicle Training (GLA03, GLA11) moved to his Armored Vehicle Training;
- on GLA09, whose enemy is Kassad himself, the enemy's sides keep everything (KEPT_SIDES). udr's build locks there bind
  every player, so they keep Kassad's names and get the same line with his name right after them;
- his Mega Man Cannon (the Karl Gerat) locked and its button removed wherever udr does that to the Scud Storm (TWINS);
- (build part) a map.ini block that takes the Mine Trap off the plain GLA Command Center udr hides for the player, so
  his side-bar Scavenged Salvage works (one power type). No udr script fires the Mine Trap.
The build stops when a copy would give the player a side-bar clash Kassad did not have, apart from the ones the table
accepts (ACCEPTED_CLASHES: captured US and China Command Centers).

The logic lives in tools/play_as.py (shared with the other play-as builds); this file is the Salvage General's table.
udr's own folders are only read. See docs/play-as-salvage.md.

usage: python -I build_play_as_salvage.py [--maps <Maps folder>]
For each (source, copy) in COPIES: reads Maps\\<source>\\ and writes Maps\\<copy>\\ (map, preview, wave file,
map.ini), which the game lists under the folder's name after its next start.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import play_as  # noqa: E402

SALVAGE_FACTION = "FactionGLASalvageGeneral"

# Kassad things he has no Salv_ twin of, or none he can build (docs/superpowers/specs/2026-12-17-play-as-salvage-design.md)
STAND_INS = {
    "Slth_GLATankScorpion": "Salv_GLATankMarauder",                    # his main tank (the user: "keep marauder")
    "Slth_GLAVehicleQuadCannon": "Salv_GLAVehicleQuadTank",            # the Salv_ Quad Cannon is in no command set
    "Slth_GLAVehicleRocketBuggy": "Salv_GLAVehicleWarTruck",           # same $900, anti-tank rockets
    "Slth_GLAVehicleBombTruck": "Salv_GLAVehicleScrapCar",             # his car bomb
    "Slth_GLAVehicleBattleBus": "Salv_GLAVehicleCommandTruck",         # his battle bus, the Command Bus
    "Slth_GLAInfantryRocketSniper": "Salv_GLAInfantryTunnelDefender",  # his Flash Trooper: rocket infantry
    "Slth_GLAInfantryFundamentalist": "Salv_GLAInfantryShotgunner",    # GLA05's "infantry hunters" checks count it
    "Slth_GLAScudStorm": "Salv_GLABaikonurMissile",                    # his "Construct Scud Storm" button builds it
    "Slth_GLAInfantryHijacker": "GLAInfantryHijacker",                 # plain GLA's: GLA10 hands you hijackers
    "Slth_GLAVehicleBiplane": "GLAVehicleBiplane",                     # plain GLA's; he builds it
}
# ...and those that only sit in lists, locks and button removals he can't meet anyway (or on GLA09's kept enemy)
LEFTOVERS = {"Slth_GLAVehicleUnderminer", "Slth_Command_ConstructGLATankUnderminer", "Slth_GLAMachineGunSite",
             "Slth_GLAVehicleAdvancedBiplane", "Slth_GLAMissileStation"}
# Kassad's rank-1 Recon Vehicle Training (Technicals, Rocket Buggies Veteran) sits where his Armored Vehicle Training
# (Badgers, Kraits Veteran) does, so udr's GLA03 and GLA11 locks hide his; Rebel Ambush stays (he has no ambush)
SCIENCES = {"SCIENCE_TechnicalTraining": "SCIENCE_GLAArmoredVehicleTraining"}
# The hidden plain GLA Command Center's Mine Trap shares its type (EARLY_SPECIAL_FRENZY) with his side-bar Scavenged
# Salvage.
CC_TAGS = {"ModuleTag_MineTrap01": "SuperweaponMineTrap"}
EXPECTED_CLASHES = [("SuperweaponGlaSalvageScavenging", "GLACommandCenter", "SuperweaponMineTrap")]
COMMENT = ("; Play as Salvage (build_play_as_salvage.py): the plain GLA Command Center loses the power that shares a "
           "type with his side-bar Scavenged Salvage")
# GLA09's enemy is Kassad (TheEnemy and its two helpers) plus the intro side that shows his powers (example, a US
# side): every string they own stays Kassad's.
KEPT_SIDES = {"GLA09 Chaos Stealth Ver2": frozenset({"TheEnemy", "TheEnemySub1", "TheEnemySub2", "example"})}
# GLA02's helper sides already have his faction on udr's map: FTWSTH holds the intro base handed to the player,
# FauxPlayer the Quad reinforcements.
HIS_SIDES = {"GLA02 Chaos Stealth Ver2": frozenset({"FauxPlayer", "FTWSTH"})}
# The Mega Man Cannon follows udr's Scud Storm lines (the Demolition set's pick A): building and build button.
TWINS = {"Salv_GLABaikonurMissile": "Salv_GLAKarlGeratSuperweapon",
         "Salv_Command_ConstructGLAScudStorm": "Salv_Command_ConstructGLAKarlGeratSuperweapon"}
TWIN_BUILDER = "Salv_GLAInfantryWorker"
# how many Mega Man Cannon lines each copy gets (udr's Scud Storm lines; none on GLA07, 11 and 12)
TWIN_LINES = {**{f"GLA{n:02d} Chaos Stealth Ver2": 1 for n in range(1, 7)},
              "GLA08 Chaos Stealth Ver2": 2, "GLA09 Chaos Stealth Ver2": 2, "GLA10 Chaos Stealth Ver2": 1}
# Clashes the copies give the player that Kassad did not have, accepted: each needs a captured enemy Command Center.
# His V1 Strike shares its type with China's Napalm Strike, his Phosphorus Air Strike with the US Carrier Airstrike and
# his Scavenged Salvage with the US Spectre Gunship.
_V1 = ("SuperweaponV1Strike", "ChinaCommandCenter", "SuperweaponNapalmStrike")
_PHOS = ("SuperweaponGlaPhosphorBombingRun", "AmericaCommandCenter", "SuperweaponCarrierAirstrike")
_SCAV = ("SuperweaponGlaSalvageScavenging", "AmericaCommandCenter", "SuperweaponSuperSpectreGunship")
ACCEPTED_CLASHES = {
    "GLA01 Chaos Stealth Ver2": [_V1],
    "GLA08 Chaos Stealth Ver2": [_PHOS, _SCAV],
    "GLA10 Chaos Stealth Ver2": [_PHOS, _SCAV],
    "GLA12 Chaos Stealth Ver2": [_PHOS, _SCAV, _V1],
}

SALVAGE = play_as.General(
    label="Salvage", map_word="Salvage", faction=SALVAGE_FACTION, prefix="Salv_", source=play_as.KASSAD_SOURCE,
    stand_ins=STAND_INS, leftovers=LEFTOVERS, sciences=SCIENCES, own_cc="Salv_GLACommandCenter",
    side_bar="Salv_SpecialPowerShortcutGLA", cc_tags=CC_TAGS, expected_clashes=EXPECTED_CLASHES, fix_comment=COMMENT,
    script_prefix="PlayAsSalvage_", accepted_clashes=ACCEPTED_CLASHES, kept_sides=KEPT_SIDES, twins=TWINS,
    twin_builder=TWIN_BUILDER, twin_lines=TWIN_LINES, his_sides=HIS_SIDES)

COPIES = SALVAGE.copies


def main(argv=None):
    play_as.main(SALVAGE, argv, __doc__.splitlines()[0])


if __name__ == "__main__":
    main()

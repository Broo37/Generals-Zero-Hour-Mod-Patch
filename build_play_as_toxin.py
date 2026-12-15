"""Copies of udr's GLA Chaos Stealth missions where the player is Dr. Thrax, the Toxin General, instead of Kassad.

Each copy "GLA0N Chaos Toxin" in the user's Maps folder gets:
- every Kassad side (FactionGLAStealthGeneral) switched to FactionGLAToxinGeneral (Thrax's rank tree, side bar and
  general powers): the player's, and the sides that become his (GLA08's GLA base, GLA11's POWs and late
  reinforcements);
- every Kassad thing on the map turned into Thrax's, whoever owns it: placed objects, team unit lists and script
  parameters. Slth_X becomes Chem_X (Thrax's own Scud Storm included), or a stand-in where Thrax has no twin;
- on GLA09, whose enemy is Kassad himself, the enemy's sides keep everything (KEPT_SIDES). udr's build locks there bind
  every player, so they keep Kassad's names and get the same line with Thrax's name right after them;
- the Rebel Ambush names in the player's science locks and grants switched to Thrax's own Ambush;
- (build part) a map.ini block that takes the Rebel Ambush and the Sturmtiger off the hidden plain GLA Command Center
  so Thrax's side-bar Ambush and Acid Strike work; GLA06's block takes only the Sturmtiger (MAP_CC_TAGS: its enemy
  fires its scripted Rebel Ambush from a plain Command Center, the user's call for the Demolition copies).
The build stops when a copy would give the player a side-bar clash Kassad did not have, apart from the ones the table
accepts (ACCEPTED_CLASHES) and Chaos's own (OWN_CLASHES: Thrax's Command Center holds Acid Strike and the Sturmtiger,
one power type, in every Toxin game; the engine still fires the button's own power on it).

The logic lives in tools/play_as.py (shared with the Tao, Infantry and Demolition builds); this file is Thrax's
table. udr's own folders are only read. See docs/play-as-toxin.md.

usage: python -I build_play_as_toxin.py [--maps <Maps folder>]
For each (source, copy) in COPIES: reads Maps\\<source>\\ and writes Maps\\<copy>\\ (map, preview, wave file,
map.ini), which the game lists under the folder's name after its next start.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import play_as  # noqa: E402

TOXIN_FACTION = "FactionGLAToxinGeneral"

# Kassad things Thrax has no Chem_ twin of (docs/superpowers/specs/2026-12-15-play-as-toxin-design.md)
STAND_INS = {
    "Slth_GLAInfantryHijacker": "GLAInfantryHijacker",                    # plain GLA's: GLA10 hands you hijackers
    "Slth_GLAInfantryRocketSniper": "Chem_GLAInfantryTunnelDefender",     # his Toxin RPG Trooper: rocket infantry
    "Slth_GLAInfantryFundamentalist": "Chem_GLAInfantryToxinGrenadier",   # $800 like it; GLA05's checks count it
}
# ...and those that only sit in lists, locks and button removals Thrax can't meet anyway: left as they are
LEFTOVERS = {"Slth_GLAVehicleUnderminer", "Slth_Command_ConstructGLATankUnderminer", "Slth_GLAMachineGunSite",
             "Slth_GLAVehicleAdvancedBiplane"}
# Kassad's Rebel Ambush becomes Thrax's own Ambush; only in the player's science lines. Level 2 is a step off both
# promotion screens (play_as.renamable_sciences).
SCIENCES = {f"SCIENCE_RebelAmbush{n}": f"Chem_SCIENCE_RebelAmbush{n}" for n in (1, 2, 3)}
# The hidden plain GLA Command Center's Rebel Ambush shares its type with Thrax's side-bar Ambush, its Sturmtiger with
# his Acid Strike (SPECIAL_CHINA_CARPET_BOMB).
CC_TAGS = {"ModuleTag_11": "SuperweaponRebelAmbush", "ModuleTag_12": "SuperweaponGLASturmtiger"}
EXPECTED_CLASHES = [("Chem_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush"),
                    ("SuperweaponCropDustah", "Chem_GLACommandCenter", "SuperweaponGLASturmtiger"),
                    ("SuperweaponCropDustah", "GLACommandCenter", "SuperweaponGLASturmtiger")]
OWN_CLASHES = [("SuperweaponCropDustah", "Chem_GLACommandCenter", "SuperweaponGLASturmtiger")]
COMMENT = ("; Play as Toxin (build_play_as_toxin.py): the plain GLA Command Center loses the powers that share a type "
           "with Thrax's side-bar Ambush and Acid Strike")
# GLA09's enemy is Kassad (TheEnemy and its two helpers) plus the intro side that shows his powers (example, a US
# side): every string they own stays Kassad's.
KEPT_SIDES = {"GLA09 Chaos Stealth Ver2": frozenset({"TheEnemy", "TheEnemySub1", "TheEnemySub2", "example"})}
# GLA06's enemy fires Rebel Ambush from its plain GLA Command Center: that copy's block takes only the Sturmtiger
MAP_CC_TAGS = {"GLA06 Chaos Stealth Ver2": {"ModuleTag_12": "SuperweaponGLASturmtiger"}}
# Clashes the copies give the player that Kassad did not have, accepted: on GLA06 the plain Command Center keeps the
# Rebel Ambush (MAP_CC_TAGS); on GLA09 a captured Kassad Command Center holds the Rebel Ambush and the Sturmtiger.
ACCEPTED_CLASHES = {
    "GLA06 Chaos Stealth Ver2": [("Chem_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush")],
    "GLA09 Chaos Stealth Ver2": [("Chem_SuperweaponRebelAmbush", "Slth_GLACommandCenter", "SuperweaponRebelAmbush"),
                                 ("SuperweaponCropDustah", "Slth_GLACommandCenter", "SuperweaponGLASturmtiger")],
}

TOXIN = play_as.General(
    label="Toxin", map_word="Toxin", faction=TOXIN_FACTION, prefix="Chem_", source=play_as.KASSAD_SOURCE,
    stand_ins=STAND_INS, leftovers=LEFTOVERS, sciences=SCIENCES, own_cc="Chem_GLACommandCenter",
    side_bar="Chem_SpecialPowerShortcutGLA", cc_tags=CC_TAGS, expected_clashes=EXPECTED_CLASHES, fix_comment=COMMENT,
    script_prefix="PlayAsToxin_", accepted_clashes=ACCEPTED_CLASHES, kept_sides=KEPT_SIDES, own_clashes=OWN_CLASHES,
    map_cc_tags=MAP_CC_TAGS)

COPIES = TOXIN.copies


def main(argv=None):
    play_as.main(TOXIN, argv, __doc__.splitlines()[0])


if __name__ == "__main__":
    main()

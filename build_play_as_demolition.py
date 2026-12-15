"""Copies of udr's GLA Chaos Stealth missions where the player is Juhziz, the Demolition General, instead of Kassad.

Each copy "GLA0N Chaos Demolition" in the user's Maps folder gets:
- every Kassad side (FactionGLAStealthGeneral) switched to FactionGLADemolitionGeneral (Juhziz's rank tree, side bar
  and general powers): the player's, and the sides that become his (GLA08's GLA base, GLA11's POWs and late
  reinforcements);
- every Kassad thing on the map turned into Juhziz's, whoever owns it: placed objects, team unit lists and script
  parameters. Slth_X becomes Demo_X, or a stand-in where Juhziz has no twin;
- on GLA09, whose enemy is Kassad himself, the enemy's sides keep everything (KEPT_SIDES). udr's build locks there bind
  every player, so they keep Kassad's names and get the same line with Juhziz's name right after them;
- the Rebel Ambush names in the player's science locks and grants switched to Terrorist Ambush;
- next to each of udr's Scud Storm locks and button removals, the same line for Juhziz's Karl Gerat (TWINS), so it is
  locked and unlocked exactly when the Scud Storm is;
- (build part) a map.ini block that takes Rebel Ambush off the hidden plain GLA Command Center so Juhziz's side-bar
  Terrorist Ambush works, on every copy but GLA06's (NO_FIX: the user's call, its enemy keeps its scripted ambush).
The build stops when a copy would give the player a side-bar clash Kassad did not have, apart from the ones the table
accepts (ACCEPTED_CLASHES).

The logic lives in tools/play_as.py (shared with build_play_as_tao.py and build_play_as_infantry.py); this file is
Juhziz's table. udr's own folders are only read. See docs/play-as-demolition.md.

usage: python -I build_play_as_demolition.py [--maps <Maps folder>]
For each (source, copy) in COPIES: reads Maps\\<source>\\ and writes Maps\\<copy>\\ (map, preview, wave file,
map.ini), which the game lists under the folder's name after its next start.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import play_as  # noqa: E402

DEMO = "FactionGLADemolitionGeneral"

# Kassad things Juhziz has no Demo_ twin of (docs/superpowers/specs/2026-12-14-play-as-demolition-design.md)
STAND_INS = {
    "Slth_GLAInfantryHijacker": "GLAInfantryHijacker",                  # plain GLA's: GLA10 hands you hijackers
    "Slth_GLAInfantryRocketSniper": "Demo_GLAInfantryTunnelDefender",   # his RPG Trooper: rocket infantry
    "Slth_GLAInfantryFundamentalist": "Demo_GLAInfantryFanatic",        # GLA05's "too many fighters" checks count it
}
# ...and those that only sit in lists, locks and button removals Juhziz can't meet anyway: left as they are
LEFTOVERS = {"Slth_GLAVehicleUnderminer", "Slth_Command_ConstructGLATankUnderminer", "Slth_GLAMachineGunSite",
             "Slth_GLAVehicleAdvancedBiplane"}
# Kassad's rank powers whose Juhziz version has another name; only in the player's science lines. Rebel Ambush 2 is not
# on Kassad's screen, but it is the step between levels 1 and 3 (play_as.renamable_sciences).
SCIENCES = {
    "SCIENCE_RebelAmbush1": "SCIENCE_TerroristAmbush1",
    "SCIENCE_RebelAmbush2": "SCIENCE_TerroristAmbush2",
    "SCIENCE_RebelAmbush3": "SCIENCE_TerroristAmbush3",
}
# The hidden plain GLA Command Center's Rebel Ambush shares its type with Juhziz's side-bar Terrorist Ambush.
CC_TAGS = {"ModuleTag_11": "SuperweaponRebelAmbush"}
EXPECTED_CLASHES = [("Demo_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush")]
COMMENT = ("; Play as Demolition (build_play_as_demolition.py): the plain GLA Command Center loses the power that "
           "shares a type with Juhziz's side-bar Terrorist Ambush")
# GLA09's enemy is Kassad (TheEnemy and its two helpers) plus the intro side that shows his powers (example, a US
# side): every string they own stays Kassad's.
KEPT_SIDES = {"GLA09 Chaos Stealth Ver2": frozenset({"TheEnemy", "TheEnemySub1", "TheEnemySub2", "example"})}
# The Karl Gerat follows udr's Scud Storm lines (the spec's question 1, Claude's pick A): building and build button.
TWINS = {"Demo_GLAScudStorm": "Demo_GLAKarlGeratSuperweapon",
         "Demo_Command_ConstructGLAScudStorm": "Demo_Command_ConstructGLAKarlGeratSuperweapon"}
TWIN_BUILDER = "Demo_GLAInfantryWorker"
# how many Karl Gerat lines each copy gets (udr's Scud Storm lines; none on GLA07, 11 and 12)
TWIN_LINES = {**{f"GLA{n:02d} Chaos Stealth Ver2": 1 for n in range(1, 7)},
              "GLA08 Chaos Stealth Ver2": 2, "GLA09 Chaos Stealth Ver2": 2, "GLA10 Chaos Stealth Ver2": 1}
# GLA06's enemy fires Rebel Ambush from its plain GLA Command Center: that copy gets no side-bar block (the user's
# call, 2026-12-14: "b bro i think i dont use the gla ambush")
NO_FIX = frozenset({"GLA06 Chaos Stealth Ver2"})
# Clashes the copies give the player that Kassad did not have, accepted (the spec's "Captured enemy Command Centers"):
# the Demo Trap bombing run shares its type with a captured US Command Center's Carrier Airstrike; on GLA09 a captured
# Kassad Command Center holds the plain Rebel Ambush; on GLA06 the plain one keeps it (NO_FIX).
_US_CC = [("SuperweaponGLADemoParaBombing", "AmericaCommandCenter", "SuperweaponCarrierAirstrike")]
ACCEPTED_CLASHES = {
    "GLA06 Chaos Stealth Ver2": [("Demo_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush")],
    "GLA08 Chaos Stealth Ver2": _US_CC,
    "GLA09 Chaos Stealth Ver2": [("Demo_SuperweaponRebelAmbush", "Slth_GLACommandCenter", "SuperweaponRebelAmbush")],
    "GLA10 Chaos Stealth Ver2": list(_US_CC),
    "GLA12 Chaos Stealth Ver2": list(_US_CC),
}

DEMOLITION = play_as.General(
    label="Demolition", map_word="Demolition", faction=DEMO, prefix="Demo_", source=play_as.KASSAD_SOURCE,
    stand_ins=STAND_INS,
    leftovers=LEFTOVERS, sciences=SCIENCES, own_cc="Demo_GLACommandCenter", side_bar="Demo_SpecialPowerShortcutGLA",
    cc_tags=CC_TAGS, expected_clashes=EXPECTED_CLASHES, fix_comment=COMMENT, script_prefix="PlayAsDemolition_",
    accepted_clashes=ACCEPTED_CLASHES, kept_sides=KEPT_SIDES, twins=TWINS, twin_builder=TWIN_BUILDER,
    twin_lines=TWIN_LINES, no_fix=NO_FIX)

COPIES = DEMOLITION.copies


def main(argv=None):
    play_as.main(DEMOLITION, argv, __doc__.splitlines()[0])


if __name__ == "__main__":
    main()

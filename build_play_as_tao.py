"""Copies of udr's China Chaos Tank missions where the player is Tao, the Nuke General, instead of Kwai (Tank General).

Each copy "China0N Chaos Nuke" in the user's Maps folder gets:
- the player's side switched to FactionChinaNukeGeneral (Tao's rank tree, side bar and general powers);
- every Kwai thing on the map turned into Tao's, whoever owns it: placed objects, team unit lists and script
  parameters. Tank_X becomes Nuke_X, or a stand-in where Tao has no twin;
- the rank-power names in the player's science locks and grants switched to Tao's;
- (build part) a map.ini block that makes Tao's side-bar powers work, and on China10 the opinion drain switched off;
- on China09, udr's spy-post carpet bomb moved to Kwai's carpet bomb, so it does not take over Tao's side-bar button;
- on China01, a spare nuke truck for the intro when udr's truck dies before its blast area (truck_fallback).
The build stops when a copy would give the player a side-bar clash Kwai did not have (new_clashes).

The logic lives in tools/play_as.py (shared with build_play_as_infantry.py); this file is Tao's table. udr's own
folders are only read. See docs/play-as-tao.md.

usage: python -I build_play_as_tao.py [--maps <Maps folder>]
For each (source, copy) in COPIES: reads Maps\\<source>\\ and writes Maps\\<copy>\\ (map, preview, wave file,
map.ini), which the game lists under the folder's name after its next start.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import play_as  # noqa: E402
# shared names, kept here for the Tao tests and callers
from tools.play_as import (  # noqa: E402,F401
    BLAST, CC, DETONATION, DETONATION_ACTIONS, DRAIN, GIFTS, HAND_OVERS, KIND_ORDER, KWAI, LAST_SHOT, LATE_SECONDS,
    LEFTOVERS, MAPS_DIR, NAME_KINDS, SCENE_TIMERS, SCIENCE_ACTIONS, SOURCES, SPARE_SPOT, TRUCK, TRUCK_GO, TRUCK_MAPS,
    TRUCK_SPEC, TRUCK_TEAM, TRUCK_TEMPLATE, UNLOCKED, UPGRADE_SLOTS, canonical, map_gifts, may_own,
    promotion_sciences)

TaoMismatch = play_as.PlayAsMismatch

TAO = "FactionChinaNukeGeneral"

# Kwai things Tao has no Nuke_ twin of (docs/superpowers/specs/2026-12-09-play-as-tao-design.md)
STAND_INS = {
    "Tank_ChinaTankOriginalEmperor": "Nuke_ChinaTankOverlord",       # Emperor Overlord
    "Tank_ChinaTankEmperor": "Nuke_ChinaTankOverlord",               # Object 279
    "Tank_ChinaTankWarMaster": "Nuke_ChinaTankDevastator",           # War Master
    "Tank_ChinaSentryTower": "Nuke_ChinaGattlingCannon",             # Ramjet Turret
    "Tank_Command_UpgradeChinaNuclearTanks": "Command_UpgradeChinaFusionReactors",
    "Tank_Command_UpgradeChinaUraniumShells": "Command_UpgradeChinaWGUraniumShells",
    # China06's civilian Industrial Plant (2026-12-20): his tech building of the same kind (needs the War Factory,
    # sells upgrades, capturable); it stood next to udr's civilian Power Plant and Propaganda Center, already his
    "Tank_ChinaIndustrialPlant": "Nuke_ChinaNuclearResearchPlant",
}
# Kwai's rank powers whose Tao version has another name; only in the player's science lines. Each must be on
# Kwai's promotion screen: udr's locks on a power Kwai can't buy (like SCIENCE_ArtilleryTraining) did nothing in his
# missions, and the user's call (2026-12-09, "picked 2 bro") is that they do nothing for Tao either.
SCIENCES = {
    "SCIENCE_ArtilleryBarrage1": "Nuke_SCIENCE_ArtilleryBarrage1",
    "SCIENCE_ArtilleryBarrage2": "Nuke_SCIENCE_ArtilleryBarrage2",
    "SCIENCE_ArtilleryBarrage3": "Nuke_SCIENCE_ArtilleryBarrage3",
    "SCIENCE_ChinaCarpetBomb": "Nuke_SCIENCE_ChinaCarpetBomb",
}
POWER_PLANT = "Nuke_ChinaPowerPlant"
TAO_CC = "Nuke_ChinaCommandCenter"
SIDE_BAR = "Nuke_SpecialPowerShortcutChina"  # FactionChinaNukeGeneral's SpecialPowerShortcutCommandSet
# Each map gives the player a plain China Command Center whose powers at these tags share a type with Tao's side-bar
# powers, so the copy's map.ini removes them from it.
CC_TAGS = {"ModuleTag_17": "SuperweaponArtilleryBarrage",
           "ModuleTag_22": "Early_SuperweaponChinaCarpetBomb",
           "ModuleTag_28": "SuperweaponNapalmStrike"}
EXPECTED_CLASHES = [("Nuke_SuperweaponArtilleryBarrage", CC, "SuperweaponArtilleryBarrage"),
                    ("Nuke_SuperweaponChinaCarpetBomb", CC, "Early_SuperweaponChinaCarpetBomb"),
                    ("SuperweaponNukeStrike", CC, "SuperweaponNapalmStrike")]

TAO_GENERAL = play_as.General(
    label="Tao", map_word="Nuke", faction=TAO, prefix="Nuke_", source=play_as.KWAI_SOURCE, stand_ins=STAND_INS,
    leftovers=play_as.LEFTOVERS, sciences=SCIENCES, power_plant=POWER_PLANT,
    own_cc=TAO_CC, side_bar=SIDE_BAR, cc_tags=CC_TAGS, expected_clashes=EXPECTED_CLASHES,
    fix_comment=("; Play as Tao (build_play_as_tao.py): the plain China Command Center loses the powers that share a "
                 "type with Tao's side-bar Artillery Barrage, Carpet Bomb and Nuke Strike"),
    script_prefix="PlayAsTao_")

COPIES = TAO_GENERAL.copies
FIX = TAO_GENERAL.fix
TRUCK_SCRIPTS = TAO_GENERAL.truck_scripts
SPARE = TAO_GENERAL.spare
ARRIVED, LATE = TAO_GENERAL.arrived, TAO_GENERAL.late   # a flag and a timer


def tao_name(chaos, raw):
    """Tao's name for a Kwai string (Tank_...), whitespace kept; None for a leftover Tao has no version of."""
    return play_as.new_name(chaos, TAO_GENERAL, raw)


def player_side(buf):
    """The name of the one side whose faction is Kwai's."""
    return play_as.player_side(TAO_GENERAL, buf)


def swap_edits(chaos, buf, gifts=()):
    return play_as.swap_edits(chaos, TAO_GENERAL, buf, gifts)


def play_as_tao(chaos, buf, gifts=()):
    """(the map with Kwai swapped for Tao, [(kind, old, new)]); gifts: map_gifts of the map's map.ini."""
    return play_as.play_as(chaos, TAO_GENERAL, buf, gifts)


def truck_fallback(buf):
    return play_as.truck_fallback(TAO_GENERAL, buf)


def check_names(chaos):
    play_as.check_names(chaos, TAO_GENERAL)


def check_gifts(chaos):
    play_as.check_gifts(chaos, TAO_GENERAL)


def check_chaos(chaos):
    play_as.check_chaos(chaos, TAO_GENERAL)


def fix_map_ini(text):
    return play_as.fix_map_ini(TAO_GENERAL, text)


def new_clashes(chaos, before, before_ini, after, after_ini):
    return play_as.new_clashes(chaos, TAO_GENERAL, before, before_ini, after, after_ini)


def build(maps, src_name, out_name, chaos):
    """Write Maps\\<out_name>\\ from Maps\\<src_name>\\ and return its path."""
    return play_as.build(TAO_GENERAL, maps, src_name, out_name, chaos)


def main(argv=None):
    play_as.main(TAO_GENERAL, argv, __doc__.splitlines()[0])


if __name__ == "__main__":
    main()

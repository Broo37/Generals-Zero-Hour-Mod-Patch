"""Copies of udr's GLA Chaos Stealth missions played as Dr. Thrax, the Toxin General (build_play_as_toxin.py)."""
import copy
import dataclasses
import os
import unittest

import build_lend_lease_fix as lend_lease
from build_play_as_toxin import ACCEPTED_CLASHES, COPIES, SCIENCES, STAND_INS, TOXIN, TOXIN_FACTION
from tests.paths import HAVE_CHAOS_INI
from tools import mapcopy, mapfile, play_as

GLA = tuple(f"GLA{n:02d} Chaos Stealth Ver2" for n in range(1, 13))
KASSAD = "FactionGLAStealthGeneral"


def gla_path(name):
    return os.path.join(play_as.MAPS_DIR, name, name + ".map")


def load_gla(name):
    with open(gla_path(name), "rb") as f:
        return mapfile.decompress_map(f.read())


def gla_ini(name):
    return mapcopy.read_map_ini(os.path.join(play_as.MAPS_DIR, name))


def kept_of(src):
    return TOXIN.kept_sides.get(src, frozenset())


HAVE_GLA = HAVE_CHAOS_INI and os.path.exists(gla_path(GLA[0]))
SKIP_GLA = "Chaos or udr's GLA Chaos Stealth Ver2 maps not installed"
_CHAOS = []


def chaos():
    if not _CHAOS:
        _CHAOS.append(lend_lease.load_chaos())
    return _CHAOS[0]


def fake_chaos():
    """A copy of the installed Chaos whose INI tables can be changed."""
    ch = copy.copy(chaos())
    ch.ini = {k: dict(v) for k, v in chaos().ini.items()}
    return ch


class TableTest(unittest.TestCase):
    def test_table(self):
        g = TOXIN
        self.assertEqual((g.label, g.map_word, g.faction, g.prefix, g.own_cc, g.side_bar, g.script_prefix),
                         ("Toxin", "Toxin", "FactionGLAToxinGeneral", "Chem_", "Chem_GLACommandCenter",
                          "Chem_SpecialPowerShortcutGLA", "PlayAsToxin_"))
        self.assertEqual(TOXIN_FACTION, g.faction)
        self.assertIs(g.source, play_as.KASSAD_SOURCE)
        self.assertIsNone(g.power_plant)
        self.assertEqual(g.copies[0], ("GLA01 Chaos Stealth Ver2", "GLA01 Chaos Toxin"))
        self.assertEqual(len(g.copies), 12)
        self.assertEqual(COPIES, g.copies)
        self.assertEqual((g.twins, g.twin_lines, g.no_fix), ({}, {}, frozenset()))

    def test_thrax_names(self):
        self.assertEqual(STAND_INS, {"Slth_GLAInfantryHijacker": "GLAInfantryHijacker",
                                     "Slth_GLAInfantryRocketSniper": "Chem_GLAInfantryTunnelDefender",
                                     "Slth_GLAInfantryFundamentalist": "Chem_GLAInfantryToxinGrenadier"})
        self.assertIs(TOXIN.stand_ins, STAND_INS)
        self.assertEqual(TOXIN.leftovers, {"Slth_GLAVehicleUnderminer", "Slth_Command_ConstructGLATankUnderminer",
                                           "Slth_GLAMachineGunSite", "Slth_GLAVehicleAdvancedBiplane"})
        self.assertEqual(SCIENCES, {f"SCIENCE_RebelAmbush{n}": f"Chem_SCIENCE_RebelAmbush{n}" for n in (1, 2, 3)})
        self.assertIs(TOXIN.sciences, SCIENCES)
        self.assertEqual(TOXIN.kept_sides,
                         {"GLA09 Chaos Stealth Ver2": {"TheEnemy", "TheEnemySub1", "TheEnemySub2", "example"}})

    def test_side_bar_table(self):
        g = TOXIN
        self.assertEqual(g.cc_tags, {"ModuleTag_11": "SuperweaponRebelAmbush",
                                     "ModuleTag_12": "SuperweaponGLASturmtiger"})
        self.assertEqual(g.expected_clashes, [
            ("Chem_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush"),
            ("SuperweaponCropDustah", "Chem_GLACommandCenter", "SuperweaponGLASturmtiger"),
            ("SuperweaponCropDustah", "GLACommandCenter", "SuperweaponGLASturmtiger")])
        self.assertEqual(g.own_clashes,
                         [("SuperweaponCropDustah", "Chem_GLACommandCenter", "SuperweaponGLASturmtiger")])
        self.assertEqual(g.map_cc_tags, {GLA[5]: {"ModuleTag_12": "SuperweaponGLASturmtiger"}})
        self.assertIs(g.accepted_clashes, ACCEPTED_CLASHES)
        self.assertEqual(g.accepted_clashes, {
            GLA[5]: [("Chem_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush")],
            GLA[8]: [("Chem_SuperweaponRebelAmbush", "Slth_GLACommandCenter", "SuperweaponRebelAmbush"),
                     ("SuperweaponCropDustah", "Slth_GLACommandCenter", "SuperweaponGLASturmtiger")]})


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
class NamesTest(unittest.TestCase):
    def name(self, raw):
        return play_as.new_name(chaos(), TOXIN, raw)

    def test_twin(self):
        self.assertEqual(self.name("Slth_GLABarracks"), "Chem_GLABarracks")
        self.assertEqual(self.name("Slth_GLAScudStorm"), "Chem_GLAScudStorm")

    def test_stand_ins(self):
        for kassad, stand_in in STAND_INS.items():
            with self.subTest(kassad):
                self.assertEqual(self.name(kassad), stand_in)

    def test_leftovers(self):
        for name in TOXIN.leftovers:
            with self.subTest(name):
                self.assertIsNone(self.name(name))

    def test_unknown_name_stops_the_build(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "Slth_NoSuchThing"):
            self.name("Slth_NoSuchThing")

    def test_installed_chaos_passes(self):
        play_as.check_names(chaos(), TOXIN)
        play_as.check_chaos(chaos(), TOXIN)

    def test_ambush_2_is_a_step_on_both_sides(self):
        self.assertNotIn("Chem_SCIENCE_RebelAmbush2", play_as.promotion_sciences(chaos(), TOXIN_FACTION))
        self.assertIn("Chem_SCIENCE_RebelAmbush2", play_as.renamable_sciences(chaos(), TOXIN_FACTION))
        self.assertLessEqual({"Chem_SCIENCE_RebelAmbush1", "Chem_SCIENCE_RebelAmbush3"},
                             play_as.promotion_sciences(chaos(), TOXIN_FACTION))

    def test_a_rename_to_neither_stops_the_build(self):   # Review Focus 3
        gen = dataclasses.replace(TOXIN, sciences={**SCIENCES, "SCIENCE_RebelAmbush1": "SCIENCE_ArtilleryTraining"})
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "SCIENCE_ArtilleryTraining"):
            play_as.check_names(chaos(), gen)

    def test_without_own_clashes_the_check_stops(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "left after the fix"):
            play_as.check_chaos(chaos(), dataclasses.replace(TOXIN, own_clashes=[]))

    def test_map_tags_must_be_checked_tags(self):   # Review Focus 2
        for bad in ({GLA[5]: {"ModuleTag_99": "SuperweaponGLASturmtiger"}},
                    {GLA[5]: {"ModuleTag_12": "SuperweaponRebelAmbush"}},
                    {GLA[5]: {}},
                    {"GLA13 Chaos Stealth Ver2": {"ModuleTag_12": "SuperweaponGLASturmtiger"}}):
            with self.subTest(bad=bad), self.assertRaises(play_as.PlayAsMismatch):
                play_as.check_chaos(chaos(), dataclasses.replace(TOXIN, map_cc_tags=bad))
        with self.assertRaises(play_as.PlayAsMismatch):
            play_as.check_chaos(chaos(), dataclasses.replace(TOXIN, no_fix=frozenset({GLA[5]})))


if __name__ == "__main__":
    unittest.main()

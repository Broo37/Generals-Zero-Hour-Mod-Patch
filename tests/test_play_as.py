"""The shared builder for "play udr's China Chaos Tank missions as another general" (tools/play_as.py)."""
import unittest

import build_lend_lease_fix as lend_lease
import build_play_as_infantry as infantry
import build_play_as_tao as tao
from tests.paths import HAVE_CHAOS_INI
from tools import play_as


class TaoTableTest(unittest.TestCase):
    def test_tao_is_a_general(self):
        g = tao.TAO_GENERAL
        self.assertIsInstance(g, play_as.General)
        self.assertEqual((g.label, g.suffix, g.faction, g.prefix), ("Tao", " - Tao", "FactionChinaNukeGeneral", "Nuke_"))
        self.assertEqual(g.truck_scripts, ("PlayAsTao_TruckArrived", "PlayAsTao_TruckLateClock",
                                           "PlayAsTao_TruckLate", "PlayAsTao_SpareTruck"))
        self.assertEqual((g.spare, g.arrived, g.late),
                         ("PlayAsTao_SpareNukeTruck", "PlayAsTao_TruckArrived", "PlayAsTao_TruckLate"))
        self.assertEqual(g.accepted_clashes, {})
        self.assertEqual(g.fix[1:], ("Object ChinaCommandCenter", "  RemoveModule ModuleTag_17",
                                     "  RemoveModule ModuleTag_22", "  RemoveModule ModuleTag_28", "End"))
        self.assertEqual(g.copies, tao.COPIES)
        self.assertEqual(g.copies[0], ("China01 Chaos Tank", "China01 Chaos Tank - Tao"))

    def test_patches_of_the_tao_names_reach_the_core(self):   # Review Focus 1
        self.assertIs(tao.SCIENCES, tao.TAO_GENERAL.sciences)
        self.assertIs(tao.STAND_INS, tao.TAO_GENERAL.stand_ins)
        self.assertIs(tao.GIFTS, play_as.GIFTS)
        self.assertIs(tao.TaoMismatch, play_as.PlayAsMismatch)

    def test_tao_names_are_the_tables(self):
        g = tao.TAO_GENERAL
        self.assertEqual((tao.TAO, tao.TAO_CC, tao.SIDE_BAR, tao.POWER_PLANT, tao.CC_TAGS, tao.EXPECTED_CLASHES, tao.FIX),
                         (g.faction, g.own_cc, g.side_bar, g.power_plant, g.cc_tags, g.expected_clashes, g.fix))
        self.assertEqual((tao.TRUCK_SCRIPTS, tao.SPARE, tao.ARRIVED, tao.LATE),
                         (g.truck_scripts, g.spare, g.arrived, g.late))


class SourceTest(unittest.TestCase):
    def test_kwai_source_is_the_module_facts(self):
        k = play_as.KWAI_SOURCE
        self.assertEqual((k.label, k.faction, k.prefix, k.own_cc, k.side_bar, k.plain_cc),
                         ("Kwai", "FactionChinaTankGeneral", "Tank_", "Tank_ChinaCommandCenter",
                          "Tank_SpecialPowerShortcutChina", "ChinaCommandCenter"))
        self.assertIs(k.maps, play_as.SOURCES)
        self.assertIs(k.gifts, play_as.GIFTS)
        self.assertEqual((k.drain, k.truck_maps, k.upgrade_slots),
                         ({"China10 Chaos Tank"}, {"China01 Chaos Tank"}, (7, 9)))

    def test_kassad_source(self):
        s = play_as.KASSAD_SOURCE
        self.assertEqual((s.label, s.faction, s.prefix, s.own_cc, s.side_bar, s.plain_cc),
                         ("Kassad", "FactionGLAStealthGeneral", "Slth_", "Slth_GLACommandCenter",
                          "Slth_SpecialPowerShortcutGLA", "GLACommandCenter"))
        self.assertEqual(s.maps, tuple(f"GLA{n:02d} Chaos Stealth Ver2" for n in range(1, 13)))
        self.assertEqual((s.gifts, set(s.drain), set(s.truck_maps), s.upgrade_slots), ({}, set(), set(), ()))

    def test_china_tables_point_at_kwai(self):
        for gen in (tao.TAO_GENERAL, infantry.INFANTRY):
            with self.subTest(gen=gen.label):
                self.assertIs(gen.source, play_as.KWAI_SOURCE)
                self.assertEqual(gen.leftovers, {"Tank_ChinaIndustrialPlant"})


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
class NewNameTest(unittest.TestCase):
    def test_tao_twin(self):
        ch = lend_lease.load_chaos()
        self.assertEqual(play_as.new_name(ch, tao.TAO_GENERAL, "Tank_ChinaTankDragon"), "Nuke_ChinaTankDragon")


if __name__ == "__main__":
    unittest.main()

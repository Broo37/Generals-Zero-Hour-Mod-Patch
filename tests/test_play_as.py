"""The shared builder for "play udr's China Chaos Tank missions as another general" (tools/play_as.py)."""
import unittest

import build_lend_lease_fix as lend_lease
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


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
class NewNameTest(unittest.TestCase):
    def test_tao_twin(self):
        ch = lend_lease.load_chaos()
        self.assertEqual(play_as.new_name(ch, tao.TAO_GENERAL, "Tank_ChinaTankDragon"), "Nuke_ChinaTankDragon")


if __name__ == "__main__":
    unittest.main()

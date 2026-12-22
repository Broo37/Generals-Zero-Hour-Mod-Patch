"""The shared builder for "play udr's China Chaos Tank missions as another general" (tools/play_as.py)."""
import unittest

import build_lend_lease_fix as lend_lease
import build_play_as_air_force as air_force
import build_play_as_armor as armor
import build_play_as_salvage as salvage
import build_play_as_demolition as demolition
import build_play_as_infantry as infantry
import build_play_as_super_weapon as super_weapon
import build_play_as_tao as tao
import build_play_as_toxin as toxin
from tests.paths import HAVE_CHAOS_INI
from tools import play_as


class TaoTableTest(unittest.TestCase):
    def test_tao_is_a_general(self):
        g = tao.TAO_GENERAL
        self.assertIsInstance(g, play_as.General)
        self.assertEqual((g.label, g.map_word, g.faction, g.prefix),
                         ("Tao", "Nuke", "FactionChinaNukeGeneral", "Nuke_"))
        self.assertEqual(g.truck_scripts, ("PlayAsTao_TruckArrived", "PlayAsTao_TruckLateClock",
                                           "PlayAsTao_TruckLate", "PlayAsTao_SpareTruck"))
        self.assertEqual((g.spare, g.arrived, g.late),
                         ("PlayAsTao_SpareNukeTruck", "PlayAsTao_TruckArrived", "PlayAsTao_TruckLate"))
        self.assertEqual(g.accepted_clashes, {})
        self.assertEqual(g.fix[1:], ("Object ChinaCommandCenter", "  RemoveModule ModuleTag_17",
                                     "  RemoveModule ModuleTag_22", "  RemoveModule ModuleTag_28", "End"))
        self.assertEqual(g.copies, tao.COPIES)
        self.assertEqual(g.copies[0], ("China01 Chaos Tank", "China01 Chaos Nuke"))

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


class TruckNamesTest(unittest.TestCase):
    def test_truck_names_for_a_copy_that_is_not_a_play_as_copy(self):   # build_lend_lease_fix.py's China01
        n = play_as.TruckNames("LendLeaseFix_")
        self.assertEqual(n.truck_scripts, ("LendLeaseFix_TruckArrived", "LendLeaseFix_TruckLateClock",
                                           "LendLeaseFix_TruckLate", "LendLeaseFix_SpareTruck"))
        self.assertEqual((n.spare, n.arrived, n.late),
                         ("LendLeaseFix_SpareNukeTruck", "LendLeaseFix_TruckArrived", "LendLeaseFix_TruckLate"))

    def test_a_general_names_them_the_same_way(self):
        g, n = tao.TAO_GENERAL, play_as.TruckNames(tao.TAO_GENERAL.script_prefix)
        self.assertEqual((g.truck_scripts, g.spare, g.arrived, g.late), (n.truck_scripts, n.spare, n.arrived, n.late))


class SourceTest(unittest.TestCase):
    def test_kwai_source_is_the_module_facts(self):
        k = play_as.KWAI_SOURCE
        self.assertEqual((k.label, k.faction, k.prefix, k.own_cc, k.side_bar, k.plain_cc),
                         ("Kwai", "FactionChinaTankGeneral", "Tank_", "Tank_ChinaCommandCenter",
                          "Tank_SpecialPowerShortcutChina", "ChinaCommandCenter"))
        self.assertEqual(k.map_word, "Tank")
        self.assertIs(k.maps, play_as.SOURCES)
        self.assertIs(k.gifts, play_as.GIFTS)
        self.assertEqual((k.drain, k.truck_maps, k.upgrade_slots),
                         ({"China10 Chaos Tank"}, {"China01 Chaos Tank"}, (7, 9)))

    def test_kassad_source(self):
        s = play_as.KASSAD_SOURCE
        self.assertEqual((s.label, s.faction, s.prefix, s.own_cc, s.side_bar, s.plain_cc),
                         ("Kassad", "FactionGLAStealthGeneral", "Slth_", "Slth_GLACommandCenter",
                          "Slth_SpecialPowerShortcutGLA", "GLACommandCenter"))
        self.assertEqual(s.map_word, "Stealth Ver2")
        self.assertEqual(s.maps, tuple(f"GLA{n:02d} Chaos Stealth Ver2" for n in range(1, 13)))
        self.assertEqual((s.gifts, set(s.drain), set(s.truck_maps), s.upgrade_slots), ({}, set(), set(), ()))

    def test_townes_source(self):
        s = play_as.TOWNES_SOURCE
        self.assertEqual((s.label, s.faction, s.prefix, s.own_cc, s.side_bar, s.plain_cc),
                         ("Townes", "FactionAmericaLaserGeneral", "Lazr_", "Lazr_AmericaCommandCenter",
                          "Lazr_SpecialPowerShortcutUSA", "AmericaCommandCenter"))
        self.assertEqual(s.map_word, "Laser - Unlocked")
        # USA10's player is plain USA (the Burton mission), not Townes: not a source
        self.assertEqual(s.maps, tuple(f"USA{n:02d} Chaos Laser - Unlocked" for n in range(1, 13) if n != 10))
        self.assertEqual((s.gifts, set(s.drain), set(s.truck_maps), s.upgrade_slots), ({}, set(), set(), ()))

    def test_china_tables_point_at_kwai(self):
        for gen in (tao.TAO_GENERAL, infantry.INFANTRY):
            with self.subTest(gen=gen.label):
                self.assertIs(gen.source, play_as.KWAI_SOURCE)
                self.assertEqual(gen.leftovers, frozenset())   # China06's plant has a stand-in since 2026-12-20


class CopyNameTest(unittest.TestCase):
    """The user's 2026-12-15 call: a copy is named like udr's maps, after the general you play ("GLA01 Chaos
    Demolition"), not "<udr's map> - <general>"."""
    GENERALS = (tao.TAO_GENERAL, infantry.INFANTRY, demolition.DEMOLITION, toxin.TOXIN, air_force.AIR_FORCE,
                super_weapon.SUPER_WEAPON, armor.ARMOR, salvage.SALVAGE)

    def test_names_say_the_general_you_play(self):
        self.assertEqual([g.copy_name(g.source.maps[0]) for g in self.GENERALS],
                         ["China01 Chaos Nuke", "China01 Chaos Infantry", "GLA01 Chaos Demolition",
                          "GLA01 Chaos Toxin", "USA01 Chaos Air Force", "USA01 Chaos Super Weapon",
                          "USA01 Chaos Armor", "GLA01 Chaos Salvage"])
        self.assertEqual(demolition.DEMOLITION.copies[11], ("GLA12 Chaos Stealth Ver2", "GLA12 Chaos Demolition"))

    def test_93_names_none_a_source_name(self):
        names = [c for g in self.GENERALS for _s, c in g.copies]
        sources = {s for g in self.GENERALS for s in g.source.maps}
        self.assertEqual(len(set(names)), 93)
        self.assertFalse(set(names) & sources)

    def test_a_map_of_another_general_is_refused(self):
        for bad in ("China01 Chaos Artillery General", "China01 Chaos Tank - Lend Lease Fix", "GLA01 Chaos Tank"):
            with self.subTest(bad=bad), self.assertRaises(play_as.PlayAsMismatch):
                tao.TAO_GENERAL.copy_name(bad)


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
class NewNameTest(unittest.TestCase):
    def test_tao_twin(self):
        ch = lend_lease.load_chaos()
        self.assertEqual(play_as.new_name(ch, tao.TAO_GENERAL, "Tank_ChinaTankDragon"), "Nuke_ChinaTankDragon")


if __name__ == "__main__":
    unittest.main()

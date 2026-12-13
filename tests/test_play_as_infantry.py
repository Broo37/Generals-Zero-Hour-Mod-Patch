"""Copies of udr's China Chaos Tank missions played as the Infantry General (build_play_as_infantry.py)."""
import unittest

import build_play_as_infantry as infantry
from build_play_as_infantry import INFANTRY
from tests.paths import HAVE_CHAOS_INI
from tests.test_play_as_tao import HAVE_MAPS, SKIP, chaos, ini_of, load
from tools import play_as

INFA = "FactionChinaInfantryGeneral"
STAND_INS = {
    "Tank_ChinaTankBattleMaster": "ChinaTankBattleMaster",
    "Tank_ChinaTankOriginalEmperor": "Infa_ChinaTankOverlord_PlayerVersion",
    "Tank_ChinaTankEmperor": "Infa_ChinaTankOverlord_PlayerVersion",
    "Tank_ChinaTankWarMaster": "Infa_ChinaTankOverlord_PlayerVersion",
    "Tank_ChinaSentryTower": "Infa_ChinaGattlingCannon",
    "Tank_Command_ConstructChinaVehicleHackerVan": "Ifna_Command_ConstructChinaVehicleHackerVan",
    "Tank_Command_UpgradeChinaNuclearTanks": "Command_UpgradeChinaChainGuns",
    "Tank_Command_UpgradeChinaUraniumShells": "Command_UpgradeChinaBlackNapalm",
}
COMMENT = ("; Play as Infantry (build_play_as_infantry.py): the plain China Command Center loses the power that shares "
           "a type with the Infantry General's side-bar Cash Hack")


class TableTest(unittest.TestCase):
    def test_table(self):
        self.assertEqual((INFANTRY.label, INFANTRY.faction, INFANTRY.prefix, infantry.INFA),
                         ("Infantry", INFA, "Infa_", INFA))
        self.assertEqual(INFANTRY.copies[0], ("China01 Chaos Tank", "China01 Chaos Tank - Infantry"))
        self.assertEqual(len(INFANTRY.copies), 12)
        self.assertEqual(infantry.COPIES, INFANTRY.copies)
        self.assertEqual(INFANTRY.truck_scripts[0], "PlayAsInfantry_TruckArrived")
        self.assertEqual((INFANTRY.own_cc, INFANTRY.side_bar, INFANTRY.power_plant),
                         ("Infa_ChinaCommandCenter", "Infa_SpecialPowerShortcutChina", "Infa_ChinaPowerPlant"))

    def test_map_ini_block(self):
        self.assertEqual(play_as.fix_map_ini(INFANTRY, None),
                         COMMENT + "\r\nObject ChinaCommandCenter\r\n  RemoveModule ModuleTag_20\r\nEnd\r\n")

    def test_refuses_a_map_ini_that_already_changes_tag_20(self):
        with self.assertRaises(ValueError):
            play_as.fix_map_ini(INFANTRY, "Object ChinaCommandCenter\r\n  RemoveModule ModuleTag_20\r\nEnd\r\n")
        out = play_as.fix_map_ini(INFANTRY, "Object ChinaCommandCenter\r\n  RemoveModule ModuleTag_17\r\nEnd\r\n")
        self.assertTrue(out.endswith("  RemoveModule ModuleTag_20\r\nEnd\r\n"))


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos not installed")
class NamesTest(unittest.TestCase):
    def test_twins(self):
        self.assertEqual(play_as.new_name(chaos(), INFANTRY, "Tank_ChinaTankDragon"), "Infa_ChinaTankDragon")
        self.assertEqual(play_as.new_name(chaos(), INFANTRY, "Tank_ChinaInfantryRedguard"), "Infa_ChinaInfantryRedguard")

    def test_stand_ins(self):
        self.assertEqual(INFANTRY.stand_ins, STAND_INS)
        for kwai, his in STAND_INS.items():
            with self.subTest(kwai=kwai):
                self.assertEqual(play_as.new_name(chaos(), INFANTRY, kwai), his)

    def test_chaos_spelling_and_whitespace(self):   # Review Focus 4
        self.assertEqual(play_as.new_name(chaos(), INFANTRY, "tank_chinatankbattlemaster"), "ChinaTankBattleMaster")
        self.assertEqual(play_as.new_name(chaos(), INFANTRY, " Tank_Command_ConstructChinaVehicleHackerVan\r"),
                         " Ifna_Command_ConstructChinaVehicleHackerVan\r")

    def test_leftover(self):
        self.assertIsNone(play_as.new_name(chaos(), INFANTRY, "Tank_ChinaIndustrialPlant"))

    def test_installed_chaos_passes(self):
        play_as.check_names(chaos(), INFANTRY)
        play_as.check_chaos(chaos(), INFANTRY)

    def test_renames_go_from_kwais_screen_to_his(self):
        kwai = play_as.promotion_sciences(chaos(), play_as.KWAI)
        his = play_as.promotion_sciences(chaos(), INFA)
        self.assertEqual(INFANTRY.sciences, {
            "SCIENCE_ChinaCarpetBomb": "Early_SCIENCE_ChinaCarpetBomb",
            "SCIENCE_Frenzy1": "Early_SCIENCE_Frenzy1", "SCIENCE_Frenzy2": "Early_SCIENCE_Frenzy2",
            "SCIENCE_Frenzy3": "Early_SCIENCE_Frenzy3",
            "SCIENCE_TankParadrop1": "Infa_SCIENCE_InfantryParadrop1",
            "SCIENCE_TankParadrop2": "Infa_SCIENCE_InfantryParadrop2",
            "SCIENCE_TankParadrop3": "Infa_SCIENCE_InfantryParadrop3"})
        for old, new in INFANTRY.sciences.items():
            with self.subTest(old=old):
                self.assertIn(old, kwai)
                self.assertIn(new, his)


@unittest.skipUnless(HAVE_MAPS, SKIP)
class OwnOutputTest(unittest.TestCase):
    def test_refuses_its_own_output(self):
        src = "China01 Chaos Tank"
        out = play_as.play_as(chaos(), INFANTRY, load(src), play_as.map_gifts(ini_of(src)))[0]
        with self.assertRaises(play_as.PlayAsMismatch):
            play_as.player_side(INFANTRY, out)


if __name__ == "__main__":
    unittest.main()

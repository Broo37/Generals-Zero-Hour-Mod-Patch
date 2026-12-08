import unittest

from tools import heavy_weapons_plant as hwp

DOZER = ("Object Tank_ChinaVehicleDozer\r\n"
         "  DisplayName         = OBJECT:Dozer\r\n"
         "  CommandSet          = Tank_ChinaDozerCommandSet\r\n"
         "  Behavior = CommandSetUpgrade ModuleTag_Defend01\r\n"
         "    CommandSet = Tank_ChinaDozerBaseDefenseCommandSet\r\n"
         "  End\r\n"
         "  Behavior = CommandSetUpgrade ModuleTag_Defend02\r\n"
         "    TriggeredBy = Upgrade_GLAWorkerRealCommandSet\r\n"
         "    CommandSet = Tank_ChinaDozerCommandSet ; back from the defenses\r\n"
         "  End\r\n"
         "End\r\n")

FACTORY = ("Object Tank_ChinaWarFactory\r\n"
           "  SelectPortrait         = SNWarFact_L\r\n"
           "  ButtonImage            = SNWarFact\r\n"
           "  DisplayName      = OBJECT:WarFactory\r\n"
           "  Prerequisites\r\n"
           "    Object = Tank_ChinaSupplyCenter\r\n"
           "  End\r\n"
           "  BuildCost        = 2000\r\n"
           "  BuildTime        = 15.0           ; in seconds\r\n"
           "  CommandSet       = Tank_ChinaWarFactoryCommandSet\r\n"
           "  Behavior = CommandSetUpgrade ModuleTag_25\r\n"
           "    CommandSet = Tank_ChinaWarFactoryCommandSetUpgrade\r\n"
           "    TriggeredBy = Upgrade_ChinaMines\r\n"
           "  End\r\n"
           "End\r\n")

# (field shown in the error, the line as in FACTORY) for the 9 values plant_object expects
PLANT_LINES = (("Object", "Object Tank_ChinaWarFactory\r\n"),
               ("DisplayName", "  DisplayName      = OBJECT:WarFactory\r\n"),
               ("BuildCost", "  BuildCost        = 2000\r\n"),
               ("BuildTime", "  BuildTime        = 15.0           ; in seconds\r\n"),
               ("Object", "    Object = Tank_ChinaSupplyCenter\r\n"),
               ("CommandSet", "  CommandSet       = Tank_ChinaWarFactoryCommandSet\r\n"),
               ("CommandSet", "    CommandSet = Tank_ChinaWarFactoryCommandSetUpgrade\r\n"),
               ("SelectPortrait", "  SelectPortrait         = SNWarFact_L\r\n"),
               ("ButtonImage", "  ButtonImage            = SNWarFact\r\n"))


class TextChangeTests(unittest.TestCase):
    def test_dozer_both_command_sets_swapped(self):
        got = hwp.dozer_ini(DOZER)
        self.assertEqual(got, DOZER.replace("= Tank_ChinaDozerCommandSet", "= PRIV_Tank_ChinaDozerCommandSet"))
        self.assertIn("  CommandSet          = PRIV_Tank_ChinaDozerCommandSet\r\n", got)
        self.assertIn("    CommandSet = PRIV_Tank_ChinaDozerCommandSet ; back from the defenses\r\n", got)

    def test_dozer_refuses_one_or_three(self):
        one = DOZER.replace("    CommandSet = Tank_ChinaDozerCommandSet ; back from the defenses\r\n", "")
        three = DOZER.replace("End\r\n", "  CommandSet = Tank_ChinaDozerCommandSet\r\nEnd\r\n")
        for text in (one, three):
            with self.assertRaises(hwp.PlantMismatch):
                hwp.dozer_ini(text)

    def test_dozer_leaves_defense_set_alone(self):
        self.assertIn("    CommandSet = Tank_ChinaDozerBaseDefenseCommandSet\r\n", hwp.dozer_ini(DOZER))

    def test_plant_fields(self):
        got = hwp.plant_object(FACTORY)
        lines = got.split("\r\n")
        self.assertEqual(lines[0], "Object PRIV_Tank_ChinaHeavyWeaponsPlant")
        for line in ("  DisplayName      = OBJECT:PRIVHeavyWeaponsPlant",
                     "  BuildCost        = 2000",
                     "  BuildTime        = 30.0           ; in seconds",
                     "    Object = Tank_ChinaIndustrialPlant",
                     "  CommandSet       = PRIV_Tank_HeavyWeaponsPlantCommandSet",
                     "    CommandSet = PRIV_Tank_HeavyWeaponsPlantCommandSetUpgrade",
                     "  SelectPortrait         = PRIVHWP_Plant_L",
                     "  ButtonImage            = PRIVHWP_Plant"):
            self.assertIn(line, lines)
        at = lines.index("  BuildTime        = 30.0           ; in seconds")
        self.assertEqual(lines[at + 1], "  MaxSimultaneousOfType = 1")
        self.assertEqual(len(got.split("\r\n")), len(FACTORY.split("\r\n")) + 1)
        self.assertTrue(got.endswith("End\r\n"))

    def test_plant_refuses(self):
        for field, line in PLANT_LINES:
            for text in (FACTORY.replace(line, ""), FACTORY.replace(line, line + line)):
                with self.subTest(field=field, line=line, doubled=len(text) > len(FACTORY)):
                    with self.assertRaises(hwp.PlantMismatch) as cm:
                        hwp.plant_object(text)
                    self.assertIn(field, str(cm.exception))
        with self.assertRaises(hwp.PlantMismatch) as cm:
            hwp.plant_object(FACTORY.replace("  BuildCost", "  MaxSimultaneousOfType = 3\r\n  BuildCost"))
        self.assertIn("MaxSimultaneousOfType", str(cm.exception))
        with self.assertRaises(hwp.PlantMismatch):
            hwp.plant_object(FACTORY + "Object Tank_ChinaOther\r\nEnd\r\n")

    def test_mismatch_is_value_error(self):
        self.assertTrue(issubclass(hwp.PlantMismatch, ValueError))


if __name__ == "__main__":
    unittest.main()

import copy
import difflib
import glob
import os
import re
import tempfile
import unittest

from tests.paths import CHAOS_INI_GIB, GAME_DIR, HAVE_CHAOS_INI
from tools import bigfile
from tools import cameo_names as cn
from tools import heavy_weapons_plant as hwp

CHAOS_DIR = os.path.dirname(CHAOS_INI_GIB)
ADDONS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "Addons")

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


def _text(files, path):
    return files[path].decode("latin-1")


def _chaos_text(chaos, path):
    return bigfile.read_file(*chaos.ini_files[path.lower()]).decode("latin-1")


def _slots(block):
    return {int(k): v for k, v in cn._fields(block["lines"])}


def _with_ini(chaos, kind, name, block):
    """A shallow copy of the reader whose INI has `block` as <kind> <name> (None: removed)."""
    fake = copy.copy(chaos)
    fake.ini = dict(chaos.ini)
    fake.ini[kind] = dict(chaos.ini[kind])
    if block is None:
        del fake.ini[kind][name.lower()]
    else:
        fake.ini[kind][name.lower()] = block
    return fake


def _hotkey(text):
    m = re.search(r"&(\w)", text or "")
    return m.group(1).lower() if m else None


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos v49 not installed")
class ChaosPlantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chaos = cn.Chaos(CHAOS_DIR, GAME_DIR)
        cls.files = hwp.build_files(cls.chaos)
        cls.labels = hwp.labels(cls.chaos.strings)
        cls.ours = cn.parse_ini(_text(cls.files, p) for p in sorted(cls.files))
        texts = {k: bigfile.read_file(a, n).decode("latin-1") for k, (a, n) in cls.chaos.ini_files.items()}
        texts.update({p.lower(): _text(cls.files, p) for p in cls.files})
        cls.merged = cn.parse_ini(texts[k] for k in sorted(texts))

    def test_paths(self):
        self.assertEqual(sorted(self.files),
                         sorted([hwp.DOZER_INI, hwp.PLANT_INI, hwp.SETS_INI, hwp.BUTTONS_INI, hwp.IMAGES_INI]))

    def test_generated_format(self):
        for path, data in self.files.items():
            text = data.decode("latin-1")
            self.assertNotIn("\n", text.replace("\r\n", ""), path)
            if path != hwp.DOZER_INI:
                self.assertTrue(text.startswith("; ") and "build_heavy_weapons_plant.py" in text.split("\r\n")[0]
                                and "v49" in text.split("\r\n")[0], path)

    def test_dozer_diff(self):
        old = _chaos_text(self.chaos, hwp.DOZER_INI).splitlines()
        new = _text(self.files, hwp.DOZER_INI).splitlines()
        self.assertEqual(len(old), len(new))
        changed = [(a, b) for a, b in zip(old, new) if a != b]
        self.assertEqual(len(changed), 2)
        for a, b in changed:
            self.assertIn("= Tank_ChinaDozerCommandSet", a)
            self.assertEqual(b, a.replace("Tank_ChinaDozerCommandSet", "PRIV_Tank_ChinaDozerCommandSet"))

    def test_plant_diff(self):
        old = _chaos_text(self.chaos, hwp.WAR_FACTORY_INI).splitlines()
        new = _text(self.files, hwp.PLANT_INI).splitlines()[1:]          # the comment line aside
        diff = [d for d in difflib.ndiff(old, new) if d[:1] in "+-"]
        removed = sorted(d[2:].split("=")[-1].split(";")[0].split()[-1] for d in diff if d[0] == "-")
        added = [d[2:] for d in diff if d[0] == "+"]
        # BuildCost is checked (2000) but stays 2000, so 8 lines change and 1 is added
        self.assertEqual(removed, sorted(["Tank_ChinaWarFactory", "OBJECT:WarFactory", "15.0", "Tank_ChinaSupplyCenter",
                                          "Tank_ChinaWarFactoryCommandSet", "Tank_ChinaWarFactoryCommandSetUpgrade",
                                          "SNWarFact_L", "SNWarFact"]))
        self.assertEqual(len(added), 9)
        self.assertIn("  MaxSimultaneousOfType = 1", added)
        self.assertIn("Object PRIV_Tank_ChinaHeavyWeaponsPlant", added)
        self.assertEqual(cn._first(self.ours["Object"], hwp.PLANT, "BuildCost"), "2000")

    def test_dozer_set(self):
        chaos_set = _slots(self.chaos.ini["CommandSet"][hwp.CHAOS_DOZER_SET.lower()])
        self.assertEqual(_slots(self.ours["CommandSet"][hwp.DOZER_SET.lower()]),
                         {**chaos_set, 12: hwp.PLANT_BUTTON})

    def test_plant_sets(self):
        self.assertEqual(_slots(self.ours["CommandSet"][hwp.PLANT_SET.lower()]),
                         {1: "PRIV_Command_ConstructV4Launcher", 13: "Command_UpgradeChinaMines", 14: "Command_Sell"})
        self.assertEqual(_slots(self.ours["CommandSet"][hwp.PLANT_SET_UPGRADE.lower()]),
                         {1: "PRIV_Command_ConstructV4Launcher", 13: "Command_UpgradeEMPMines", 14: "Command_Sell"})

    def test_buttons(self):
        CB = self.ours["CommandButton"]
        plant = dict(cn._fields(CB[hwp.PLANT_BUTTON.lower()]["lines"]))
        self.assertEqual(plant, {"Command": "DOZER_CONSTRUCT", "UnitSpecificSound": "MoneyWithdraw",
                                 "Object": hwp.PLANT, "TextLabel": hwp.BUTTON_LABEL, "ButtonImage": hwp.PIC_PLANT,
                                 "ButtonBorderType": "BUILD", "DescriptLabel": hwp.TIP_LABEL})
        v4 = dict(cn._fields(CB["priv_command_constructv4launcher"]["lines"]))
        self.assertEqual(v4, {"Command": "UNIT_BUILD", "UnitSpecificSound": "MoneyWithdraw",
                              "Object": "Spec_ChinaVehicleV4Launcher", "TextLabel": "CONTROLBAR:ConstructChinaVehicleV4",
                              "ButtonImage": "PRIVHWP_V4", "ButtonBorderType": "BUILD",
                              "DescriptLabel": "CONTROLBAR:PRIVTooltipV4Launcher"})

    def test_pictures_copy_the_v4_ones(self):
        MI, OURS = self.chaos.ini["MappedImage"], self.ours["MappedImage"]
        for ours, theirs in ((hwp.PIC_PLANT, "SACTomahawk"), (hwp.PIC_PLANT_PORTRAIT, "SACTomahawk_L"),
                             ("PRIVHWP_V4", "SACTomahawk")):
            self.assertEqual(cn._fields(OURS[ours.lower()]["lines"]), cn._fields(MI[theirs.lower()]["lines"]))

    def test_everything_resolves(self):
        M = self.merged
        objects = [hwp.PLANT, "Tank_ChinaVehicleDozer"]
        for o in objects:
            for k, v in cn._fields(M["Object"][o.lower()]["lines"]):
                if k == "CommandSet":
                    self.assertIn(v.lower(), M["CommandSet"], (o, v))
                if k in ("ButtonImage", "SelectPortrait"):
                    self.assertIn(v.lower(), M["MappedImage"], (o, v))
        self.assertIn(hwp.REQUIRES.lower(), M["Object"])
        for s in self.ours["CommandSet"]:
            for _slot, b in cn._fields(M["CommandSet"][s]["lines"]):
                self.assertIn(b.lower(), M["CommandButton"], (s, b))
        strings = {**self.chaos.strings, **{k.lower(): v for k, v in self.labels.items()}}
        for b in self.ours["CommandButton"].values():
            d = dict(cn._fields(b["lines"]))
            self.assertIn(d["Object"].lower(), M["Object"])
            self.assertIn(d["ButtonImage"].lower(), M["MappedImage"])
            for f in ("TextLabel", "DescriptLabel"):
                self.assertIn(d[f].lower(), strings, (b["name"], f))
        self.assertIn(cn._first(M["Object"], hwp.PLANT, "DisplayName").lower(), strings)

    def test_names_unique(self):
        ours = {"Object": [hwp.PLANT], "CommandSet": [hwp.DOZER_SET, hwp.PLANT_SET, hwp.PLANT_SET_UPGRADE],
                "CommandButton": [hwp.PLANT_BUTTON] + [u.button for u in hwp.UNITS],
                "MappedImage": [hwp.PIC_PLANT, hwp.PIC_PLANT_PORTRAIT] + [u.picture for u in hwp.UNITS]}
        for kind, names in ours.items():
            for name in names:
                self.assertNotIn(name.lower(), self.chaos.ini[kind], name)
                count = sum(1 for p in self.files for line in _text(self.files, p).splitlines()
                            if re.match(r"^" + kind + r"\s+" + re.escape(name) + r"\s*$", line))
                self.assertEqual(count, 1, name)
        for label in self.labels:
            self.assertNotIn(label.lower(), self.chaos.strings)

    def test_blocks_closed(self):
        for path in (hwp.SETS_INI, hwp.BUTTONS_INI, hwp.IMAGES_INI):
            lines = [cn._strip(line) for line in _text(self.files, path).splitlines()]
            heads = [line for line in lines if cn._is_header(line)]
            ends = [line for line in lines if line.strip() == "End"]
            self.assertEqual(len(heads), len(ends), path)
            self.assertTrue(heads)

    def test_hotkeys_distinct(self):
        strings = {**self.chaos.strings, **{k.lower(): v for k, v in self.labels.items()}}
        M = self.merged

        def keys(set_name):
            return {b: _hotkey(strings.get((cn._first(M["CommandButton"], b, "TextLabel") or "").lower()))
                    for _slot, b in cn._fields(M["CommandSet"][set_name.lower()]["lines"])}
        for s in (hwp.PLANT_SET, hwp.PLANT_SET_UPGRADE):
            got = [k for k in keys(s).values() if k]
            self.assertEqual(len(got), len(set(got)), (s, got))
        dozer = keys(hwp.DOZER_SET)
        self.assertEqual(dozer.pop(hwp.PLANT_BUTTON), "h")
        self.assertNotIn("h", dozer.values())        # Chaos's own repeats there (N, J) are Chaos's

    def test_labels(self):
        self.assertEqual(self.labels, {
            "OBJECT:PRIVHeavyWeaponsPlant": "Heavy Weapons Plant",
            "CONTROLBAR:PRIVConstructHeavyWeaponsPlant": "&Heavy Weapons Plant",
            "CONTROLBAR:PRIVTooltipHeavyWeaponsPlant": "Builds heavy long-range weapons. \\n \\n Power Required: 1",
            "CONTROLBAR:PRIVTooltipV4Launcher": self.chaos.strings["controlbar:tooltipchinabuildv4"]})
        text = self.chaos.generals_str().decode("latin-1")
        before, after = cn.str_entries(text), cn.str_entries(hwp.append_labels(text))
        self.assertEqual({k: v for k, v in after.items() if k not in before},
                         {k.lower(): v for k, v in self.labels.items()})
        self.assertEqual({k: after[k] for k in before}, before)

    def test_overlay_labels_are_marked(self):
        # Chaos's V4 tooltip ends in "Strong vs. ... Weak vs." lines, which Tooltip Marks marks: the overlay (Cameo
        # Names) carries the marked text, as Tooltip Marks' own copy does
        files, labels = hwp.overlay(self.chaos)
        self.assertEqual(files, self.files)
        v4 = labels["CONTROLBAR:PRIVTooltipV4Launcher"]
        self.assertIn("+ STRONG vs. Structures", v4)
        self.assertIn("- WEAK vs. Aircraft, Infantry", v4)
        self.assertEqual({k: v for k, v in labels.items() if k != "CONTROLBAR:PRIVTooltipV4Launcher"},
                         {k: v for k, v in self.labels.items() if k != "CONTROLBAR:PRIVTooltipV4Launcher"})

    def test_append_labels_refuses_twice(self):
        once = hwp.append_labels(self.chaos.generals_str().decode("latin-1"))
        with self.assertRaises(hwp.PlantMismatch):
            hwp.append_labels(once)

    def test_refuses_slot_taken(self):
        block = copy.deepcopy(self.chaos.ini["CommandSet"][hwp.CHAOS_DOZER_SET.lower()])
        block["lines"].append("  12 = Command_Sell")
        with self.assertRaises(hwp.PlantMismatch):
            hwp.build_files(_with_ini(self.chaos, "CommandSet", hwp.CHAOS_DOZER_SET, block))

    def test_refuses_other_factory_buttons(self):
        block = copy.deepcopy(self.chaos.ini["CommandSet"]["tank_chinawarfactorycommandsetupgrade"])
        block["lines"] = [line.replace("Command_UpgradeEMPMines", "Command_UpgradeChinaMines") for line in block["lines"]]
        with self.assertRaises(hwp.PlantMismatch):
            hwp.build_files(_with_ini(self.chaos, "CommandSet", "Tank_ChinaWarFactoryCommandSetUpgrade", block))

    def test_refuses_existing_name_or_missing_prerequisite(self):
        taken = _with_ini(self.chaos, "CommandButton", hwp.PLANT_BUTTON, {"name": hwp.PLANT_BUTTON, "lines": [],
                                                                           "parent": None})
        with self.assertRaises(hwp.PlantMismatch):
            hwp.build_files(taken)
        with self.assertRaises(hwp.PlantMismatch):
            hwp.build_files(_with_ini(self.chaos, "Object", hwp.REQUIRES, None))
        fake = copy.copy(self.chaos)
        fake.strings = {**self.chaos.strings, hwp.TIP_LABEL.lower(): "x"}
        with self.assertRaises(hwp.PlantMismatch):
            hwp.build_files(fake)

    def test_v4_as_planned(self):
        OB, WE = self.chaos.ini["Object"], self.chaos.ini["Weapon"]
        v4 = "Spec_ChinaVehicleV4Launcher"
        self.assertEqual((cn._first(OB, v4, "BuildCost"), cn._first(OB, v4, "BuildTime")), ("900", "15.0"))
        normal = next(s for s in cn.weapon_sets(self.chaos, v4) if not s.conditions)
        self.assertEqual(normal.weapons["PRIMARY"], "V4MissileWeapon")
        self.assertEqual(cn._first(WE, "V4MissileWeapon", "AttackRange"), "800.0")
        with self.assertRaises(hwp.PlantMismatch):
            hwp.build_files(_with_ini(self.chaos, "Object", v4, None))

    def test_no_shared_path_with_installed_addons(self):
        ours = {p.lower() for p in self.files}
        archives = [p for p in glob.glob(os.path.join(ADDONS_DIR, "*", "*", "*.gib"))
                    if os.path.basename(os.path.dirname(os.path.dirname(p))) != "Chaos Heavy Weapons Plant"]
        self.assertTrue(archives)
        for p in archives:
            shared = ours & {n.lower() for n, _o, _s in bigfile.read_entries(p)}
            self.assertFalse(shared, p)

    def test_preview_writes_png(self):
        from PIL import Image
        import build_heavy_weapons_plant as build
        with tempfile.TemporaryDirectory() as tmp:
            png = os.path.join(tmp, "p.png")
            build.preview(CHAOS_DIR, GAME_DIR, png)
            with Image.open(png) as img:
                w, h = img.size
                self.assertEqual(img.format, "PNG")
        self.assertGreaterEqual(w, 2 * cn.CELL[0])                  # one column per own button
        self.assertGreaterEqual(h, 3 * cn.CELL[1])                  # one row per look

    def test_archive(self):
        import build_heavy_weapons_plant as build
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "!!ChaosHeavyWeaponsPlant.gib")
            files = build.build(CHAOS_DIR, GAME_DIR, out)
            self.assertEqual(files, self.files)
            self.assertEqual(sorted(n for n, _o, _s in bigfile.read_entries(out)), sorted(self.files))
            for p, data in self.files.items():
                self.assertEqual(bigfile.read_file(out, p), data)
        self.assertEqual(os.path.basename(build.DEFAULT_OUT), "!!ChaosHeavyWeaponsPlant.gib")


if __name__ == "__main__":
    unittest.main()

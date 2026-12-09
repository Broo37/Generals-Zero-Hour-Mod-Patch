import os
import tempfile
import unittest

from tests.paths import GAME_DIR, HAVE_CHAOS
from tools import bigfile, vanguard_mod as vm

YAML = """FirstStart: false
Modifications:
- IsSelected: true
  Installed: true
  ModificationVersions:
  - IsSelected: true
    Name: Shockwave Chaos Mod
  Name: Shockwave Chaos Mod
  DependenceName: ''
Addons:
- IsSelected: true
  ModificationVersions:
  - IsSelected: true
    Name: Ctrl Bar Pro
    DependenceName: Shockwave Chaos Mod
  Name: Ctrl Bar Pro
  DependenceName: Shockwave Chaos Mod
- IsSelected: false
  ModificationVersions:
  - IsSelected: true
    Name: Chaos Cameo Names
  Name: Chaos Cameo Names
  DependenceName: Shockwave Chaos Mod
- IsSelected: true
  Name: HD Cameos
  DependenceName: Contra
Patches:
- IsSelected: true
  Name: English language and Leikeze hotkeys
  DependenceName: Contra
"""


class SelectionTests(unittest.TestCase):
    def test_only_switched_on_chaos_addons(self):
        # the nested ModificationVersions "IsSelected: true" is not the switch; Contra's add-ons are not Chaos's
        self.assertEqual(vm.selected_addons(YAML), ["Ctrl Bar Pro"])

    @unittest.skipUnless(os.path.exists(vm.YAML), "GenLauncher not installed")
    def test_real_yaml_parses(self):
        with open(vm.YAML, encoding="utf-8") as f:
            names = vm.selected_addons(f.read())
        for n in names:
            self.assertTrue(os.path.isdir(os.path.join(GAME_DIR, "GLM", vm.CHAOS, "Addons", n)), n)


class OrderTests(unittest.TestCase):
    PATHS = [r"x\!ShwW3D.gib", r"x\!!ChaosCameoNamesTactical.gib", r"x\!!!!!!ChaosTipFont.gib",
             r"x\!!!ChaosPrivateTweaks.gib", r"x\!0Shwpatch.gib", r"x\!Shw_ini.gib", r"x\!!!!!ControlBarPro SHW.gib"]

    def test_genlauncher_winner_gets_the_last_name(self):
        names = vm.target_names(self.PATHS)
        by_rank = [p for p, _ in sorted(names.items(), key=lambda kv: kv[1])]  # Vanguard load order
        # last loaded wins in Vanguard; GenLauncher's winner is the most '!' (first in filename order)
        self.assertEqual(by_rank[-1], r"x\!!!!!!ChaosTipFont.gib")
        self.assertEqual(by_rank[-2], r"x\!!!!!ControlBarPro SHW.gib")
        self.assertEqual(by_rank[-3], r"x\!!!ChaosPrivateTweaks.gib")
        self.assertEqual(by_rank[-4], r"x\!!ChaosCameoNamesTactical.gib")
        self.assertEqual(by_rank[0], r"x\!ShwW3D.gib")
        # every add-on beats every Chaos archive, and Chaos's patch beats the rest of Chaos
        self.assertGreater(names[r"x\!!ChaosCameoNamesTactical.gib"], names[r"x\!0Shwpatch.gib"])
        self.assertGreater(names[r"x\!0Shwpatch.gib"], names[r"x\!Shw_ini.gib"])

    def test_names_suit_the_launcher(self):
        for name in vm.target_names(self.PATHS).values():
            self.assertRegex(name, r"^V\d{3}_.*\.big$")  # lower-case .big, not '!', '340_' or '500_'

    def test_duplicate_names_refused(self):
        with self.assertRaises(vm.VanguardMismatch):
            vm.target_names([r"a\!X.gib", r"b\!x.gib"])


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.game = os.path.join(t, "game")
        chaos = os.path.join(self.game, "GLM", vm.CHAOS, vm.CHAOS_VERSION)
        os.makedirs(os.path.join(chaos, "Data", "Movies"))
        os.makedirs(os.path.join(self.game, "Data", "Scripts"))
        with open(os.path.join(chaos, "Data", "Movies", "Intro.bik"), "wb") as f:
            f.write(b"movie")
        with open(os.path.join(self.game, "Data", "Scripts", "SkirmishScripts.scb"), "wb") as f:
            f.write(b"stray")
        with open(os.path.join(self.game, "Data", "Scripts", "Other.ini"), "wb") as f:
            f.write(b"nobody else has me")
        self.low = os.path.join(chaos, "!Shw_scripts.gib")
        self.high = os.path.join(chaos, "!!Tweaks.gib")
        bigfile.write_big(self.low, {"Data\\Scripts\\SkirmishScripts.scb": b"chaos", "a.ini": b"1"})
        bigfile.write_big(self.high, {"Data\\Scripts\\SkirmishScripts.scb": b"tweaked"})
        self.mod = os.path.join(t, "Mods", "Shockwave Chaos")

    def tearDown(self):
        self.tmp.cleanup()

    def test_loose_clash_takes_the_winning_archive(self):
        loose = vm.loose_files(self.game, [self.low, self.high])
        self.assertEqual(loose[os.path.join("Data", "Scripts", "SkirmishScripts.scb")],
                         (self.high, "Data\\Scripts\\SkirmishScripts.scb"))
        self.assertIn(os.path.join("Data", "Movies", "Intro.bik"), loose)
        self.assertNotIn(os.path.join("Data", "Scripts", "Other.ini"), loose)  # no clash, nothing to do

    def test_build_writes_and_cleans_up(self):
        paths = [self.low, self.high]
        names = vm.build(self.mod, paths, vm.loose_files(self.game, paths), log=lambda *_: None)
        self.assertEqual(sorted(os.listdir(self.mod)),
                         sorted(["Data", vm.MANIFEST, "V001_!Shw_scripts.big", "V002_!!Tweaks.big"]))
        self.assertEqual(names[self.high], "V002_!!Tweaks.big")
        with open(os.path.join(self.mod, "Data", "Scripts", "SkirmishScripts.scb"), "rb") as f:
            self.assertEqual(f.read(), b"tweaked")
        keep = os.path.join(self.mod, "mine.txt")
        open(keep, "w").close()
        vm.build(self.mod, [self.low], vm.loose_files(self.game, [self.low]), log=lambda *_: None)
        self.assertFalse(os.path.exists(os.path.join(self.mod, "V002_!!Tweaks.big")))  # switched off: removed
        self.assertTrue(os.path.exists(keep))  # never touches a file it did not write
        with open(os.path.join(self.mod, "Data", "Scripts", "SkirmishScripts.scb"), "rb") as f:
            self.assertEqual(f.read(), b"chaos")


@unittest.skipUnless(HAVE_CHAOS, "Chaos not installed")
class RealChaosTests(unittest.TestCase):
    def test_real_layout(self):
        paths = vm.chaos_archives(GAME_DIR, ["Chaos Private Tweaks"])
        names = vm.target_names(paths)
        top = max(names.values())
        self.assertIn("ChaosPrivateTweaks", top)
        loose = vm.loose_files(GAME_DIR, paths)
        self.assertIn(os.path.join("Data", "Movies", "Shw_Intro.bik"), loose)


if __name__ == "__main__":
    unittest.main()

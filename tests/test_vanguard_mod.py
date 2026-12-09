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
        self.chaos = os.path.join(self.game, "GLM", vm.CHAOS, vm.CHAOS_VERSION)
        os.makedirs(os.path.join(self.chaos, "Data", "Movies"))
        os.makedirs(os.path.join(self.chaos, "Data", "English", "Movies"))
        os.makedirs(os.path.join(self.game, "Data", "Scripts"))
        os.makedirs(os.path.join(self.game, "Data", "English", "Movies"))
        self._write(self.chaos, "Data\\Movies\\Intro.bik", b"movie")  # only Chaos has it
        self._write(self.chaos, "Data\\English\\Movies\\Same.bik", b"same")  # the game folder has the same file
        self._write(self.game, "Data\\English\\Movies\\Same.bik", b"same")
        self._write(self.game, "Data\\Scripts\\SkirmishScripts.scb", b"stray")
        self._write(self.game, "Data\\Scripts\\Other.ini", b"nobody else has me")
        self.low = os.path.join(self.chaos, "!Shw_scripts.gib")
        self.high = os.path.join(self.chaos, "!!Tweaks.gib")
        bigfile.write_big(self.low, {"Data\\Scripts\\SkirmishScripts.scb": b"chaos", "a.ini": b"1"})
        bigfile.write_big(self.high, {"Data\\Scripts\\SkirmishScripts.scb": b"tweaked"})
        self.mod = os.path.join(t, "Mods", "Shockwave Chaos")

    def tearDown(self):
        self.tmp.cleanup()

    @staticmethod
    def _write(root, rel, data):
        with open(os.path.join(root, rel), "wb") as f:
            f.write(data)

    def _quiet_build(self, paths, loose):
        return vm.build(self.mod, paths, loose, log=lambda *_: None)

    def test_loose_files_skip_what_the_game_folder_already_has(self):
        loose = vm.chaos_loose_files(self.game)
        self.assertEqual(loose, {os.path.join("Data", "Movies", "Intro.bik"):
                                 os.path.join(self.chaos, "Data", "Movies", "Intro.bik")})

    def test_loose_file_different_from_the_game_folder_is_refused(self):
        # the game folder's loose copy would beat ours, and the launcher refuses a mod it would cover
        self._write(self.game, "Data\\English\\Movies\\Same.bik", b"other")
        with self.assertRaises(vm.VanguardMismatch):
            vm.chaos_loose_files(self.game)

    def test_game_folder_clashes(self):
        clashes = vm.game_folder_clashes(self.game, [self.low, self.high])
        self.assertEqual(clashes, [os.path.join("Data", "Scripts", "SkirmishScripts.scb")])

    def test_build_packs_loose_files_into_the_last_archive(self):
        paths = [self.low, self.high]
        names = self._quiet_build(paths, vm.chaos_loose_files(self.game))
        self.assertEqual(sorted(os.listdir(self.mod)),
                         sorted([vm.MANIFEST, "V001_!Shw_scripts.big", "V002_!!Tweaks.big", "V003_ChaosLooseFiles.big"]))
        self.assertEqual(names[self.high], "V002_!!Tweaks.big")
        packed = os.path.join(self.mod, "V003_ChaosLooseFiles.big")
        self.assertEqual(bigfile.read_file(packed, "Data\\Movies\\Intro.bik"), b"movie")
        self.assertEqual([e[0] for e in bigfile.read_entries(packed)], ["Data\\Movies\\Intro.bik"])
        self.assertEqual(vm.stray_files(self.mod), [])  # nothing loose: the launcher lists it as startable
        self.assertEqual(vm.game_folder_clashes(self.game, vm.mod_archives(self.mod)),
                         [os.path.join("Data", "Scripts", "SkirmishScripts.scb")])

    def test_rebuild_renumbers_and_cleans_up(self):
        self._quiet_build([self.low, self.high], vm.chaos_loose_files(self.game))
        keep = os.path.join(self.mod, "mine.txt")
        open(keep, "w").close()
        self._quiet_build([self.low], vm.chaos_loose_files(self.game))
        self.assertEqual(sorted(os.listdir(self.mod)),
                         sorted([vm.MANIFEST, "mine.txt", "V001_!Shw_scripts.big", "V002_ChaosLooseFiles.big"]))
        self._quiet_build([self.low], {})
        self.assertEqual(sorted(os.listdir(self.mod)), sorted([vm.MANIFEST, "mine.txt", "V001_!Shw_scripts.big"]))

    def test_old_loose_layout_is_removed(self):
        # builds before 2026-12-09 wrote loose files, which made the launcher list the mod as "cannot start"
        old = {os.path.join("Data", "Movies", "Intro.bik"): b"movie",
               os.path.join("Data", "Scripts", "SkirmishScripts.scb"): b"chaos"}
        os.makedirs(os.path.join(self.mod, "Data", "Movies"))
        os.makedirs(os.path.join(self.mod, "Data", "Scripts"))
        for rel, data in old.items():
            self._write(self.mod, rel, data)
        self._write(self.mod, "Data\\Scripts\\mine.scb", b"not ours")
        with open(os.path.join(self.mod, vm.MANIFEST), "w", encoding="utf-8") as f:
            f.write("old\n\n" + "".join(f"loose {rel}\n" for rel in old))
        self._quiet_build([self.low], vm.chaos_loose_files(self.game))
        self.assertFalse(os.path.exists(os.path.join(self.mod, "Data", "Movies")))  # emptied, so removed
        self.assertFalse(os.path.exists(os.path.join(self.mod, "Data", "Scripts", "SkirmishScripts.scb")))
        self.assertTrue(os.path.exists(os.path.join(self.mod, "Data", "Scripts", "mine.scb")))  # never ours
        self.assertEqual(vm.stray_files(self.mod), [os.path.join("Data", "Scripts", "mine.scb")])


@unittest.skipUnless(HAVE_CHAOS, "Chaos not installed")
class RealChaosTests(unittest.TestCase):
    def test_real_layout(self):
        paths = vm.chaos_archives(GAME_DIR, ["Chaos Private Tweaks"])
        names = vm.target_names(paths)
        top = max(names.values())
        self.assertIn("ChaosPrivateTweaks", top)
        loose = vm.chaos_loose_files(GAME_DIR)
        self.assertIn(os.path.join("Data", "Movies", "Shw_Intro.bik"), loose)
        # the game folder already has Chaos's copies of the vanilla movies
        self.assertNotIn(os.path.join("Data", "English", "Movies", "EA_LOGO.BIK"), loose)


if __name__ == "__main__":
    unittest.main()

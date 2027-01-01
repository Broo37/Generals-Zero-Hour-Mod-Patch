import os
import shutil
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
                         sorted([vm.MANIFEST, vm.MOD_LIST, "V001_!Shw_scripts.big", "V002_!!Tweaks.big",
                                 "V003_ChaosLooseFiles.big"]))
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
                         sorted([vm.MANIFEST, vm.MOD_LIST, "mine.txt", "V001_!Shw_scripts.big", "V002_ChaosLooseFiles.big"]))
        self._quiet_build([self.low], {})
        self.assertEqual(sorted(os.listdir(self.mod)), sorted([vm.MANIFEST, vm.MOD_LIST, "mine.txt", "V001_!Shw_scripts.big"]))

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


class ModListTests(unittest.TestCase):
    """gxmodlist.txt: the names our own Vanguard build shows in its MODS list."""
    tearDown = BuildTests.tearDown
    _write = staticmethod(BuildTests._write)

    def setUp(self):
        BuildTests.setUp(self)
        base = os.path.join(self.game, "GLM", vm.CHAOS, "Addons")
        self.zoom = os.path.join(base, "Chaos Zoom Out", "1", "!!ChaosZoomOut.gib")
        self.cameo_a = os.path.join(base, "Chaos Cameo Names", "1", "!!ChaosCameoNames.gib")
        self.cameo_b = os.path.join(base, "Chaos Cameo Names", "1", "!!!ChaosCameoNamesMore.gib")
        for p in (self.zoom, self.cameo_a, self.cameo_b):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            bigfile.write_big(p, {"x.ini": b"1"})
        self.paths = [self.low, self.high, self.zoom, self.cameo_a, self.cameo_b]
        self.loose = {"Data\\Movies\\Intro.bik": os.path.join(self.chaos, "Data", "Movies", "Intro.bik")}
        self.fixes = {"Data\\INI\\Fix.ini": b"; fix"}

    def _fields(self, lines):
        return [[f.strip() for f in line.split("|")] for line in lines if not line.startswith(";")]

    def test_every_archive_the_build_writes_has_one_line(self):
        rows = self._fields(vm.mod_list_lines(self.paths, self.loose, self.fixes))
        wanted = set(vm.target_names(self.paths).values()) | set(
            vm.extra_names(self.paths, self.loose, self.fixes).values())
        self.assertEqual(sorted(r[0] for r in rows), sorted(wanted))
        self.assertTrue(all(len(r) in (3, 4) for r in rows))

    def test_groups_and_names(self):
        rows = {r[0]: (r[1], r[2]) for r in self._fields(vm.mod_list_lines(self.paths, self.loose, self.fixes))}
        names = vm.target_names(self.paths)
        extra = vm.extra_names(self.paths, self.loose, self.fixes)
        self.assertEqual(rows[names[self.low]], ("Mod", "Shockwave Chaos " + vm.CHAOS_VERSION))
        self.assertEqual(rows[names[self.high]], ("Mod", "Shockwave Chaos " + vm.CHAOS_VERSION))
        self.assertEqual(rows[names[self.zoom]], ("Add-ons", "Chaos Zoom Out"))
        self.assertEqual(rows[names[self.cameo_a]], ("Add-ons", "Chaos Cameo Names"))
        self.assertEqual(rows[names[self.cameo_b]], ("Add-ons", "Chaos Cameo Names"))
        self.assertEqual(rows[extra["loose"]], ("Fixes", "Chaos's intro and videos"))
        self.assertEqual(rows[extra["fixes"]], ("Fixes", "Chaos for Vanguard fixes"))

    def test_a_known_archive_carries_a_note_on_what_it_changes(self):
        other = os.path.join(self.game, "GLM", vm.CHAOS, "Addons", "Somebody's Add-on", "1", "!!Theirs.gib")
        paths = self.paths + [other]
        rows = {r[0]: r for r in self._fields(vm.mod_list_lines(paths, self.loose, self.fixes))}
        names = vm.target_names(paths)
        extra = vm.extra_names(paths, self.loose, self.fixes)
        self.assertEqual(rows[names[self.zoom]][3], vm.ADDON_NOTES["chaos zoom out"])
        self.assertEqual(rows[names[self.low]][3], vm.MOD_NOTE)
        self.assertEqual(rows[extra["loose"]][3], vm.LOOSE_NOTE)
        self.assertEqual(rows[extra["fixes"]][3], vm.FIXES_NOTE)
        self.assertEqual(rows[names[other]], [names[other], "Add-ons", "Somebody's Add-on"])  # no note known: 3 fields

    def test_every_note_fits_the_engine(self):
        for note in list(vm.ADDON_NOTES.values()) + [vm.MOD_NOTE, vm.LOOSE_NOTE, vm.FIXES_NOTE]:
            self.assertEqual(vm._mod_list_field(note, "note"), note)
        self.assertEqual(sorted(vm.ADDON_NOTES), sorted(k.lower() for k in vm.ADDON_NOTES))

    def test_mod_lines_come_first_then_addons_then_fixes(self):
        groups = [r[1] for r in self._fields(vm.mod_list_lines(self.paths, self.loose, self.fixes))]
        self.assertEqual(groups, sorted(groups, key=["Mod", "Add-ons", "Other", "Fixes"].index))

    def test_without_loose_files_or_fixes_those_lines_are_left_out(self):
        rows = self._fields(vm.mod_list_lines(self.paths, {}, None))
        self.assertEqual(len(rows), len(self.paths))

    def test_fields_stay_inside_the_engine_caps(self):
        for line in vm.mod_list_lines(self.paths, self.loose, self.fixes):
            self.assertTrue(line.isascii())
        for r in self._fields(vm.mod_list_lines(self.paths, self.loose, self.fixes)):
            self.assertTrue(all(0 < len(f) <= 96 for f in r))
        for bad in ("Zoom | Out", "Z" * 97, "Zo\u00f6m"):
            p = os.path.join(self.game, "GLM", vm.CHAOS, "Addons", bad, "1", "!!Bad.gib")
            with self.assertRaises(vm.VanguardMismatch):
                vm.mod_list_lines([self.low, p], {}, None)

    def test_a_path_that_is_neither_chaos_nor_an_addon_is_listed_by_its_file_name(self):
        other = os.path.join(self.game, "Elsewhere", "!x.gib")
        rows = self._fields(vm.mod_list_lines([self.low, other], {}, None))
        self.assertEqual(rows[-1], [vm.target_names([self.low, other])[other], "Other", "!x"])

    def test_build_writes_the_file_and_the_launcher_still_takes_the_folder(self):
        vm.build(self.mod, self.paths, self.loose, self.fixes, log=lambda *_: None)
        path = os.path.join(self.mod, vm.MOD_LIST)
        with open(path, "rb") as f:
            data = f.read()
        self.assertTrue(data.startswith(b";"))
        self.assertIn(b"\r\n", data)
        self.assertNotIn(b"\r\r", data)
        self.assertEqual(vm.stray_files(self.mod), [])
        on_disk = {n for n in os.listdir(self.mod) if n.lower().endswith(".big")}
        self.assertEqual({r[0] for r in self._fields(data.decode("ascii").splitlines())}, on_disk)

    def test_names_follow_the_archives_on_disk_not_their_numbers(self):
        # the folder was built before an add-on was added: the numbers on disk differ from a fresh build's
        vm.build(self.mod, [self.low, self.high, self.zoom], self.loose, self.fixes, log=lambda *_: None)
        stray = os.path.join(self.mod, "V009_SomebodyElses.big")
        bigfile.write_big(stray, {"x.ini": b"1"})
        on_disk = sorted(n for n in os.listdir(self.mod) if n.lower().endswith(".big"))
        vm.write_mod_list(self.mod, self.paths, self.loose, self.fixes, log=lambda *_: None)
        with open(os.path.join(self.mod, vm.MOD_LIST), encoding="ascii") as f:
            rows = {r[0]: (r[1], r[2]) for r in self._fields(f.read().splitlines())}
        # every line names an archive that is there; the cameo add-on (not built) and the stranger have none
        self.assertEqual(sorted(rows), [n for n in on_disk if n != "V009_SomebodyElses.big"])
        zoom = [n for n in on_disk if n.endswith("_!!ChaosZoomOut.big")][0]
        self.assertEqual(rows[zoom], ("Add-ons", "Chaos Zoom Out"))
        with open(os.path.join(self.mod, vm.MOD_LIST), encoding="ascii") as f:
            self.assertIn(zoom + " | Add-ons | Chaos Zoom Out | " + vm.ADDON_NOTES["chaos zoom out"], f.read())
        self.assertEqual(rows[[n for n in on_disk if n.endswith("_VanguardFixes.big")][0]],
                         ("Fixes", "Chaos for Vanguard fixes"))
    def test_writing_the_names_alone_touches_no_archive(self):
        vm.build(self.mod, self.paths, self.loose, self.fixes, log=lambda *_: None)
        os.remove(os.path.join(self.mod, vm.MOD_LIST))
        before = {n: os.stat(os.path.join(self.mod, n)).st_mtime_ns for n in os.listdir(self.mod)}
        path = vm.write_mod_list(self.mod, self.paths, self.loose, self.fixes, log=lambda *_: None)
        self.assertTrue(os.path.isfile(path))
        after = {n: os.stat(os.path.join(self.mod, n)).st_mtime_ns for n in os.listdir(self.mod) if n != vm.MOD_LIST}
        self.assertEqual(after, before)


class MapSyncTests(unittest.TestCase):
    UF = "UF7\\UF7\\UF7 [EASY]"  # nested, square brackets: Vanguard's own import lost these .map files

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.src = os.path.join(t, "GenLauncher", "Maps")
        self.dst = os.path.join(t, "Vanguard", "Maps")
        self.backup = os.path.join(t, "Vanguard", "Maps_backup_x")
        for root, rel, data in [
            (self.src, "MapCache.ini", b"genlauncher cache"),
            (self.src, "Same\\Same.map", b"same"),
            (self.src, "China01 - Tao\\China01 - Tao.map", b"tao"),
            (self.src, "China01 - Tao\\map.ini", b"ini"),
            (self.src, self.UF + "\\UF7 [EASY].map", b"uf map"),
            (self.src, self.UF + "\\map.str", b"uf str"),
            (self.src, "Rebuilt\\Rebuilt.map", b"new build"),
            (self.dst, "MapCache.ini", b"vanguard cache"),
            (self.dst, "Same\\Same.map", b"same"),
            (self.dst, self.UF + "\\map.str", b"uf str"),
            (self.dst, "Rebuilt\\Rebuilt.map", b"old build"),
            (self.dst, "Arthandir\\Arthandir.map", b"vanguard only"),
        ]:
            path = os.path.join(root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)

    def tearDown(self):
        self.tmp.cleanup()

    def _read(self, root, rel):
        with open(os.path.join(root, rel), "rb") as f:
            return f.read()

    def _sync(self, dry_run=False):
        return vm.sync_maps(self.src, self.dst, self.backup, dry_run=dry_run)

    def test_missing_maps_and_files_are_copied(self):
        done = self._sync()
        self.assertEqual(done["added"], ["China01 - Tao\\China01 - Tao.map", "China01 - Tao\\map.ini",
                                         self.UF + "\\UF7 [EASY].map"])
        self.assertEqual(self._read(self.dst, "China01 - Tao\\China01 - Tao.map"), b"tao")
        self.assertEqual(self._read(self.dst, self.UF + "\\UF7 [EASY].map"), b"uf map")

    def test_changed_map_is_replaced_and_the_old_one_kept_in_the_backup(self):
        done = self._sync()
        self.assertEqual(done["replaced"], ["Rebuilt\\Rebuilt.map"])
        self.assertEqual(self._read(self.dst, "Rebuilt\\Rebuilt.map"), b"new build")
        self.assertEqual(self._read(self.backup, "Rebuilt\\Rebuilt.map"), b"old build")

    def test_vanguard_only_maps_and_each_games_map_cache_are_left_alone(self):
        self._sync()
        self.assertEqual(self._read(self.dst, "Arthandir\\Arthandir.map"), b"vanguard only")
        self.assertEqual(self._read(self.dst, "MapCache.ini"), b"vanguard cache")

    def test_nothing_to_back_up_means_no_backup_folder(self):
        os.remove(os.path.join(self.src, "Rebuilt", "Rebuilt.map"))
        done = self._sync()
        self.assertEqual(done["replaced"], [])
        self.assertFalse(os.path.exists(self.backup))
        self.assertEqual(self._sync(), {"added": [], "replaced": []})  # a second run has nothing left to do

    def test_dry_run_changes_nothing(self):
        done = self._sync(dry_run=True)
        self.assertEqual(len(done["added"]), 3)
        self.assertEqual(done["replaced"], ["Rebuilt\\Rebuilt.map"])
        self.assertFalse(os.path.exists(os.path.join(self.dst, "China01 - Tao")))
        self.assertEqual(self._read(self.dst, "Rebuilt\\Rebuilt.map"), b"old build")
        self.assertFalse(os.path.exists(self.backup))

    def test_map_folders_names_the_top_folders(self):
        done = self._sync(dry_run=True)
        self.assertEqual(vm.map_folders(done["added"]), {"China01 - Tao": 2, "UF7": 1})


class VanguardFixesTests(unittest.TestCase):
    r"""Vanguard always mounts its community patch (500_900_CommunityPatch_CoreINI.big), which blanks the 44 retail
    Data\INI\Object\*.ini and ships every object again in subfolders. A mod that supplies a non-empty file at one of
    those blanked paths makes Vanguard load only the top level of Data\INI\Object (INI::loadFileDirectory)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.game = os.path.join(t, "game")
        self.overlay = os.path.join(t, "GeneralsXPatch")
        os.makedirs(self.game)
        os.makedirs(self.overlay)
        bigfile.write_big(os.path.join(self.game, "INIZH.big"), {
            "Data\\INI\\AIData.ini": b"AIData base\r\nEnd\r\n",
            "Data\\INI\\Object\\TankGeneral.ini": b"Object Tank_CC\r\nEnd\r\n",
            "Data\\INI\\GameData.ini": b"GameData\r\n  SellPercentage = 50%\r\nEnd\r\n"})
        bigfile.write_big(os.path.join(self.overlay, "500_900_CommunityPatch_CoreINI.big"), {
            "Data\\INI\\Object\\TankGeneral.ini": b"",
            "Data\\INI\\Object\\CivilianBuilding.ini": b"",
            "Data\\INI\\Object\\Faction\\ChinaTank\\Tank_CC.ini": b"Object Tank_CC\r\nEnd\r\n",
            "Data\\INI\\AIData.ini": b"AIData patch\r\nEnd\r\n",
            "Data\\INI\\Weapon.ini": b"patch weapons",
            "Data\\INI\\Default\\GameData.ini": b"GameData\r\nMapName = NoName.map\r\nEnd\r\n",
            "Data\\INI\\GameData.ini": (b"GameData\r\n  SellPercentage = 50.0%\r\n  MaxCameraHeight = 310.0\r\n"
                                       b"  UseTrees = YES\r\n  WeaponBonus = VETERAN DAMAGE 110.0%\r\n"
                                       b"  WeaponBonus = ELITE DAMAGE 120.0%\r\nEnd\r\n")})
        bigfile.write_big(os.path.join(self.overlay, "!GXUIHD.big"), {"Data\\INI\\MappedImages\\GX.ini": b"x"})
        self.chaos = os.path.join(t, "!Shw_ini.gib")
        bigfile.write_big(self.chaos, {
            "Data\\INI\\Object\\TankGeneral.ini": b";blank",
            "Data\\INI\\Object\\CivilianBuilding.ini": b"Object Civ\r\nEnd\r\n",
            "Data\\INI\\Object\\China\\Tank\\CommandCenter.ini": b"Object Tank_CC\r\nEnd\r\n",
            "Data\\INI\\Weapon.ini": b"chaos weapons",
            "Data\\INI\\Default\\GameData.ini": b"GameData\r\n  MapName = NoName.map\r\nEnd\r\n",
            "Data\\INI\\GameData.ini": (b"GameData\r\n  SellPercentage = 0%   ; Chaos: no refunds\r\n"
                                       b"  MaxCameraHeight = 450.0\r\n  UseTrees = Yes\r\n"
                                       b"  WeaponBonus = VETERAN DAMAGE 110%\r\n  WeaponBonus = ELITE DAMAGE 125%\r\nEnd\r\n")})

    def tearDown(self):
        self.tmp.cleanup()

    def _fixes(self):
        return vm.vanguard_fixes(self.game, self.overlay, [self.chaos])

    def test_blanked_retail_object_files_stay_empty(self):
        fixes = self._fixes()
        self.assertEqual(fixes["Data\\INI\\Object\\TankGeneral.ini"], b"")  # Chaos's ';blank' stub: nothing to keep
        self.assertEqual(fixes["Data\\INI\\Object\\CivilianBuilding.ini"], b"")
        # Chaos's real content keeps loading, from a new path that sorts right after the old one
        self.assertEqual(fixes["Data\\INI\\Object\\CivilianBuilding_ChaosForVanguard.ini"], b"Object Civ\r\nEnd\r\n")
        self.assertNotIn("Data\\INI\\Object\\TankGeneral_ChaosForVanguard.ini", fixes)
        self.assertNotIn("Data\\INI\\Object\\China\\Tank\\CommandCenter.ini", fixes)  # Chaos's subfolders load as they are

    def test_patch_files_chaos_lacks_are_emptied_or_restored(self):
        fixes = self._fixes()
        self.assertEqual(fixes["Data\\INI\\Object\\Faction\\ChinaTank\\Tank_CC.ini"], b"")  # would define Tank_CC twice
        self.assertEqual(fixes["Data\\INI\\AIData.ini"], b"AIData base\r\nEnd\r\n")  # the base game's, as in GenLauncher
        self.assertNotIn("Data\\INI\\Weapon.ini", fixes)  # Chaos's own copy already wins
        self.assertNotIn("Data\\INI\\MappedImages\\GX.ini", fixes)  # Vanguard's own UI archives are left alone

    def test_gamedata_values_vanguard_read_before_the_mod_are_set_again(self):
        text = self._fixes()[vm.GAMEDATA_FIX].decode("latin-1")
        self.assertIn("GameData\r\n", text)
        self.assertIn("SellPercentage = 0%", text)
        self.assertIn("WeaponBonus = VETERAN DAMAGE 110%", text)  # every WeaponBonus line, so the set is Chaos's
        self.assertIn("WeaponBonus = ELITE DAMAGE 125%", text)
        self.assertNotIn("MaxCameraHeight", text)  # Vanguard's camera setting (SagePatch.ini)
        self.assertNotIn("UseTrees", text)  # same value, only spelled differently
        self.assertNotIn("MapName", text)
        self.assertTrue(text.rstrip().endswith("End"))

    def test_number_vanguard_cannot_read_gets_retails_value(self):
        # Vanguard reads whole numbers as 64-bit (std::from_chars) and throws on more; retail's sscanf wrapped mod 2^32
        bigfile.write_big(self.chaos, {"Data\\INI\\Object\\China\\HellStorm.ini":
                                       b"Object Spec_ChinaHellStorm\r\n  Behavior = AIUpdateInterface M6\r\n"
                                       b"      RecenterTime          = 99999999999999999999999999999999\r\n  End\r\nEnd\r\n"})
        fixed = self._fixes()["Data\\INI\\Object\\China\\HellStorm.ini"]
        self.assertIn(b"RecenterTime          = 4294967295\r\n", fixed)
        self.assertEqual(len(fixed.splitlines()), 5)

    def test_unknown_field_with_a_number_vanguard_cannot_read_is_refused(self):
        bigfile.write_big(self.chaos, {"Data\\INI\\Weapon.ini": b"Weapon W\r\n  ClipSize = 99999999999999999999\r\nEnd\r\n"})
        with self.assertRaises(vm.VanguardMismatch):  # an integer or a Real? decide before writing a value
            self._fixes()

    VIDEO = (b"Video Sizzle\r\n  Filename = Shw_Intro\r\n  Comment = This is the EA logo screen\r\nEnd\r\n\r\n"
             b"Video Sizzle640\r\n  Filename = Shw_Intro\r\nEnd\r\n"
             b"Video EALogoMovie\r\n  Filename = none\r\nEnd\r\n"
             b"Video EALogoMovie640\r\n  Filename    = none ; no logo\r\nEnd\r\n"
             b"Video PortraitLaserGenLeft\r\n  Filename = Comp_Shw_LaserGen_000\r\nEnd\r\n")

    def test_intro_moves_to_the_ea_logo_slot_vanguard_plays(self):
        # Vanguard's Intro.cpp plays only the EA logo movie at start; the sizzle slot needs GX_INTRO=1
        bigfile.write_big(self.chaos, {"Data\\INI\\Video.ini": self.VIDEO})
        fixes = self._fixes()
        video = fixes["Data\\INI\\Video.ini"]
        self.assertEqual(video, self.VIDEO.replace(b"Filename = Shw_Intro", b"Filename = none")
                         .replace(b"Filename = none\r\nEnd\r\nVideo EALogoMovie640", b"Filename = Shw_Intro\r\nEnd\r\nVideo EALogoMovie640")
                         .replace(b"Filename    = none ; no logo", b"Filename    = Shw_Intro ; no logo"))
        self.assertEqual(vm.describe_fixes(fixes, [self.chaos])["edited"], ["Data\\INI\\Video.ini"])

    def test_intro_left_alone_when_the_ea_logo_slot_already_plays_a_movie(self):
        logo = self.VIDEO.replace(b"Filename = none", b"Filename = EA_LOGO").replace(b"Filename    = none", b"Filename = EA_LOGO")
        bigfile.write_big(self.chaos, {"Data\\INI\\Video.ini": logo})
        self.assertNotIn("Data\\INI\\Video.ini", self._fixes())

    LANGUAGE = (b"Language\r\n  UnicodeFontName = \"Comic Sans MS\"\r\n  MilitaryCaptionSpeed = 1\r\n"
                b"  TooltipFontName = \"Comic Sans MS\" 8 No                  ;mouse tooltips\r\nEnd\r\n")
    BOX = (b'WINDOW\r\n  NAME = "ControlBarPopupDescription.wnd:Parent";\r\n'
           b'  FONT = NAME: "Times New Roman", SIZE: 14, BOLD: 0;\r\n  HEADERTEMPLATE = "[NONE]";\r\n'
           + b"".join(b'CHILD\r\nWINDOW\r\n  NAME = "ControlBarPopupDescription.wnd:' + box + b'";\r\n'
                      b'  FONT = NAME: "%(font)s", SIZE: %(size)s, BOLD: 0;\r\n  HEADERTEMPLATE = "%(template)s";\r\nEND\r\n'
                      for box in (b"StaticTextDescription", b"StaticTextCost", b"StaticTextName"))
           + b"ENDALLCHILDREN\r\nEND\r\n")

    def _tip_font_addon(self, font, size, template):
        tip = os.path.join(self.tmp.name, "!!!!!!ChaosTipFont.gib")  # sorts first: wins in GenLauncher
        bigfile.write_big(tip, {"Window\\ControlBarPopupDescription.wnd": self.BOX % {b"font": font, b"size": size, b"template": template}})
        return tip

    def test_tooltip_font_follows_the_tooltip_box(self):
        # Vanguard draws the build tooltip in UnicodeFontName, whatever the box's FONT says (overrideTooltipGadgetFont)
        bigfile.write_big(self.chaos, {"Data\\English\\Language.ini": self.LANGUAGE,
                                       "Window\\ControlBarPopupDescription.wnd": self.BOX % {b"font": b"Arial", b"size": b"8", b"template": b"LabelSmall"}})
        paths = [self.chaos, self._tip_font_addon(b"CCN Tip Mono", b"14", b"[NONE]")]
        fixes = vm.vanguard_fixes(self.game, self.overlay, paths)
        ours = self.LANGUAGE.replace(b'UnicodeFontName = "Comic Sans MS"', b'UnicodeFontName = "CCN Tip Mono"')
        self.assertEqual(fixes["Data\\English\\Language.ini"], vm._caption_font_fix(ours, vm.caption_font_path()))
        self.assertEqual(vm.describe_fixes(fixes, paths)["edited"], ["Data\\English\\Language.ini"])

    def test_tooltip_font_left_alone_when_the_box_keeps_its_header_template(self):
        # Ctrl Bar Pro's and Chaos's boxes take LabelSmall's font (Comic Sans MS): nothing to follow
        bigfile.write_big(self.chaos, {"Data\\English\\Language.ini": self.LANGUAGE})
        paths = [self.chaos, self._tip_font_addon(b"Arial", b"8", b"LabelSmall")]
        self.assertNotIn("Data\\English\\Language.ini", vm.vanguard_fixes(self.game, self.overlay, paths))

    def test_tooltip_font_without_a_unicode_font_line_is_refused(self):
        bigfile.write_big(self.chaos, {"Data\\English\\Language.ini": b"Language\r\n  MilitaryCaptionSpeed = 1\r\nEnd\r\n"})
        paths = [self.chaos, self._tip_font_addon(b"CCN Tip Mono", b"14", b"[NONE]")]
        with self.assertRaises(vm.VanguardMismatch):  # Vanguard would use Arial Unicode MS: add the line by hand first
            vm.vanguard_fixes(self.game, self.overlay, paths)

    def test_new_name_that_would_change_the_load_order_is_refused(self):
        bigfile.write_big(self.chaos, {"Data\\INI\\Object\\CivilianBuilding.ini": b"Object Civ\r\nEnd\r\n",
                                       "Data\\INI\\Object\\CivilianBuilding2.ini": b"Object Civ2\r\nEnd\r\n"})
        with self.assertRaises(vm.VanguardMismatch):
            self._fixes()

    def test_no_object_file_left_that_trips_the_rule(self):
        fixes = self._fixes()
        mod = os.path.join(self.tmp.name, "Mods", "Shockwave Chaos")
        vm.build(mod, [self.chaos], {}, fixes, log=lambda *_: None)
        self.assertEqual(sorted(os.listdir(mod)), sorted([vm.MANIFEST, vm.MOD_LIST, "V001_!Shw_ini.big",
                                                           "V002_VanguardFixes.big"]))
        self.assertEqual(vm.top_level_only_triggers(vm.mod_archives(mod), self.overlay), [])
        self.assertEqual(vm.top_level_only_triggers([self.chaos], self.overlay),
                         ["Data\\INI\\Object\\CivilianBuilding.ini", "Data\\INI\\Object\\TankGeneral.ini"])


class FlatBulletTests(unittest.TestCase):
    """Vanguard runs 60 logic ticks a second, retail 30. Chaos fires most bullets as invisible projectiles lobbed 300
    above both ends at WeaponSpeed 9999: at 30 ticks a shot is drawn at 2 points (gun, target), at 60 at 3 or 4, so on
    Vanguard the bullet flies into the sky and back down (seen 2026-12-11, a Rebel shooting a Battlemaster)."""
    setUp = VanguardFixesTests.setUp
    tearDown = VanguardFixesTests.tearDown
    _fixes = VanguardFixesTests._fixes

    # Chaos's WeaponTracerObjects.ini has Unix line ends
    TRACERS = (b"Object GenericMachinegunProjectile\n"
               b"  Draw = W3DModelDraw ModuleTag_Art01\n    DefaultConditionState\n      Model = NONE\n    End\n  End\n"
               b"  KindOf = PROJECTILE NO_COLLIDE\n"
               b"  Behavior = DumbProjectileBehavior ModuleTag_04\n    DetonateCallsKill = Yes\n"
               b"    FirstHeight = 300\n    SecondHeight = 300 ; up high\n"
               b"    FirstPercentIndent = 0%\n    SecondPercentIndent = 100%\n"
               b"    FlightPathAdjustDistPerSecond = 9999\n  End\nEnd\n\n"
               b"Object Lazr_RailGunBeam\n  Behavior = DumbProjectileBehavior ModuleTag_04\n"
               b"    FirstHeight = 100\n    SecondHeight = 300\n    FirstPercentIndent = 0%\n    SecondPercentIndent = 100%\n"
               b"  End\nEnd\n\n"
               b"Object MortarShell\n  Behavior = DumbProjectileBehavior ModuleTag_04\n"
               b"    FirstHeight = 50\n    SecondHeight = 180\n    FirstPercentIndent = 30%\n    SecondPercentIndent = 70%\n"
               b"  End\nEnd\n")
    WEAPONS = (b"Weapon GLARebelRPDMachineGun\r\n  AttackRange = 175.0\r\n  WeaponSpeed = 9999\r\n"
               b"  ProjectileObject = GenericMachinegunProjectile\r\nEnd\r\n"
               b"Weapon Lazr_ArtillaryRailgun\r\n  AttackRange = 600\r\n  WeaponSpeed = 9999\r\n"
               b"  ProjectileObject = Lazr_RailGunBeam\r\nEnd\r\n"
               b"Weapon Infa_MortarGun\r\n  AttackRange = 400\r\n  WeaponSpeed = 250\r\n"
               b"  ProjectileObject = MortarShell\r\nEnd\r\n")

    def test_lob_model(self):
        # DumbProjectileBehavior::calcFlightPath: ceil(length / speed per tick) points, the first at the gun
        rebel = (300, 300, 0.0, 1.0)
        self.assertEqual(len(vm.lob_heights(175, rebel, 9999 / 30)), 2)  # GenLauncher: gun, target
        at60 = vm.lob_heights(175, rebel, 9999 / 60)
        self.assertEqual(len(at60), 4)  # Vanguard: gun, 2 points in the sky, target
        self.assertGreater(max(at60), 200)
        self.assertEqual(len(vm.lob_heights(175, (0, 0, 0.0, 1.0), 9999 / 60)), 2)  # flat: gun, target again
        self.assertGreater(len(vm.lob_heights(600, (100, 300, 0.0, 1.0), 9999 / 30)), 2)  # railgun: GenLauncher shows it

    def test_bullet_lob_is_flattened(self):
        bigfile.write_big(self.chaos, {"Data\\INI\\Object\\WeaponTracerObjects.ini": self.TRACERS,
                                       "Data\\INI\\Weapon.ini": self.WEAPONS})
        fixes = self._fixes()
        self.assertEqual(fixes["Data\\INI\\Object\\WeaponTracerObjects.ini"], self.TRACERS.replace(
            b"    FirstHeight = 300\n", b"    FirstHeight = 0 ; Chaos for Vanguard: flat bullet, was 300\n").replace(
            b"    SecondHeight = 300 ; up high\n",
            b"    SecondHeight = 0 ; Chaos for Vanguard: flat bullet, was 300 ; up high\n"))  # railgun, mortar as they were
        self.assertEqual(vm.flat_bullets_in(fixes), ["GenericMachinegunProjectile"])
        self.assertNotIn("Data\\INI\\Weapon.ini", fixes)

    def test_flattened_in_a_moved_unit_file(self):
        # Chaos's WeaponObjects.ini is one of the 44 files the community patch blanks: its content already moved
        bigfile.write_big(os.path.join(self.overlay, "500_900_CommunityPatch_CoreINI.big"),
                          {"Data\\INI\\Object\\WeaponObjects.ini": b""})
        bigfile.write_big(self.chaos, {"Data\\INI\\Object\\WeaponObjects.ini": self.TRACERS,
                                       "Data\\INI\\Weapon.ini": self.WEAPONS})
        fixes = self._fixes()
        self.assertEqual(fixes["Data\\INI\\Object\\WeaponObjects.ini"], b"")  # stays empty
        moved = fixes["Data\\INI\\Object\\WeaponObjects_ChaosForVanguard.ini"]
        self.assertIn(b"    FirstHeight = 0 ; Chaos for Vanguard: flat bullet, was 300\n", moved)
        self.assertEqual(vm.flat_bullets_in(fixes), ["GenericMachinegunProjectile"])

    def test_a_lob_that_retail_shows_is_kept(self):
        # a second, slow weapon fires the same projectile: 30 ticks draw its arc, so the arc is Chaos's design
        slow = b"Weapon SlowGun\r\n  AttackRange = 300\r\n  WeaponSpeed = 400\r\n  ProjectileObject = GenericMachinegunProjectile\r\nEnd\r\n"
        bigfile.write_big(self.chaos, {"Data\\INI\\Object\\WeaponTracerObjects.ini": self.TRACERS,
                                       "Data\\INI\\Weapon.ini": self.WEAPONS + slow})
        self.assertNotIn("Data\\INI\\Object\\WeaponTracerObjects.ini", self._fixes())

    def test_inherited_lob_is_refused(self):
        # flattening the parent would change every object built on it: decide by hand first
        child = self.TRACERS + b"\nChildObject RebelTracer GenericMachinegunProjectile\nEnd\n"
        bigfile.write_big(self.chaos, {"Data\\INI\\Object\\WeaponTracerObjects.ini": child,
                                       "Data\\INI\\Weapon.ini": self.WEAPONS.replace(
                                           b"= GenericMachinegunProjectile", b"= RebelTracer")})
        with self.assertRaises(vm.VanguardMismatch):
            self._fixes()

    def test_bullet_defined_twice_is_refused(self):
        bigfile.write_big(self.chaos, {"Data\\INI\\Object\\WeaponTracerObjects.ini": self.TRACERS,
                                       "Data\\INI\\Object\\Shared\\Weapon\\Tracers.ini": self.TRACERS.split(b"\n\n")[0],
                                       "Data\\INI\\Weapon.ini": self.WEAPONS})
        with self.assertRaises(vm.VanguardMismatch):  # which one does the game keep? decide by hand
            self._fixes()

    def test_manifest_names_the_flat_bullets(self):
        bigfile.write_big(self.chaos, {"Data\\INI\\Object\\WeaponTracerObjects.ini": self.TRACERS,
                                       "Data\\INI\\Weapon.ini": self.WEAPONS})
        mod = os.path.join(self.tmp.name, "Mods", "Shockwave Chaos")
        vm.build(mod, [self.chaos], {}, self._fixes(), log=lambda *_: None)
        with open(os.path.join(mod, vm.MANIFEST), encoding="utf-8") as f:
            self.assertIn("flat bullets (1): GenericMachinegunProjectile\n", f.read())


_REAL = {}


def _real_fixes(addons=("Chaos Private Tweaks",)):
    """vanguard_fixes for the installed Chaos with `addons`, worked out once (it reads every INI file)."""
    if addons not in _REAL:
        paths = vm.chaos_archives(GAME_DIR, list(addons))
        _REAL[addons] = (paths, vm.vanguard_fixes(GAME_DIR, vm.OVERLAY_DIR, paths))
    return _REAL[addons]


@unittest.skipUnless(HAVE_CHAOS, "Chaos not installed")
class OverlayDirTests(unittest.TestCase):
    def test_our_own_copy_comes_first_and_the_installed_vanguard_after_it(self):
        with tempfile.TemporaryDirectory() as r:
            own, local = os.path.join(r, "base"), os.path.join(r, "local")
            theirs = os.path.join(local, "Programs", "GeneralsVanguard", "GeneralsXPatch")
            self.assertEqual(vm.overlay_dir_of(own, local), theirs)
            os.makedirs(os.path.join(own, "GeneralsXPatch"))
            self.assertEqual(vm.overlay_dir_of(own, local), os.path.join(own, "GeneralsXPatch"))


class RealChaosTests(unittest.TestCase):
    def test_real_layout(self):
        paths = vm.chaos_archives(GAME_DIR, ["Chaos Private Tweaks"])
        names = vm.target_names(paths)
        # the add-on beats every archive of Chaos itself (its folder may hold more archives than its own:
        # a test add-on was installed there, 2026-12-17, so "the top name is Private Tweaks" was too strict)
        addons = os.path.join("Addons", "Chaos Private Tweaks")
        tweaks = [n for p, n in names.items() if addons in p and "ChaosPrivateTweaks" in n]
        self.assertEqual(len(tweaks), 1)
        self.assertGreater(tweaks[0], max(n for p, n in names.items() if addons not in p))
        loose = vm.chaos_loose_files(GAME_DIR)
        self.assertIn(os.path.join("Data", "Movies", "Shw_Intro.bik"), loose)
        # the game folder already has Chaos's copies of the vanilla movies
        self.assertNotIn(os.path.join("Data", "English", "Movies", "EA_LOGO.BIK"), loose)

    @unittest.skipUnless(os.path.isdir(vm.OVERLAY_DIR), "Generals Vanguard not installed")
    def test_real_vanguard_fixes(self):
        paths, fixes = _real_fixes()
        self.assertTrue(vm.top_level_only_triggers(paths, vm.OVERLAY_DIR))  # what made Chaos's units vanish
        self.assertEqual(fixes["Data\\INI\\Object\\TankGeneral.ini"], b"")
        self.assertIn("Data\\INI\\Object\\WeaponObjects_ChaosForVanguard.ini", fixes)
        self.assertIn(b"SellPercentage", fixes[vm.GAMEDATA_FIX])
        hellstorm = fixes["Data\\INI\\Object\\China\\SpecialWeapons\\Defences\\HellStorm.ini"]  # crashed Vanguard
        self.assertIn(b"RecenterTime          = 4294967295", hellstorm)
        self.assertRegex(fixes["Data\\INI\\Video.ini"], rb"Video EALogoMovie\s+Filename\s*=\s*Shw_Intro\b")
        self.assertEqual(vm.describe_fixes(fixes, paths)["edited"],
                         ["Data\\INI\\Object\\China\\SpecialWeapons\\Defences\\HellStorm.ini",
                          "Data\\INI\\Object\\WeaponTracerObjects.ini",  # flat bullets
                          "Data\\INI\\Video.ini"])
        self.assertNotIn("Data\\English\\Language.ini", fixes)  # no tooltip font add-on: Chaos's Comic Sans MS stays

    @unittest.skipUnless(os.path.isdir(vm.OVERLAY_DIR), "Generals Vanguard not installed")
    def test_real_flat_bullets(self):
        paths, fixes = _real_fixes()
        flat = vm.flat_bullets_in(fixes)
        for name in ("GenericMachinegunProjectile",  # the Rebel's RPD, 65 weapons
                     "GenericMachinegunHeroicProjectile", "GenericAutoCannonCannonProjectile",
                     "GenericHeavyMachinegunAirProjectile", "ZSU57CannonProjectileGround", "AmericaA10Projectile",
                     "SpectreGattlingCannonProjectile", "TestLeechShell"):
            self.assertIn(name, flat)
        self.assertNotIn("Lazr_RailGunBeam", flat)  # Railgun Artillery keeps its arc (the player likes it)
        self.assertNotIn("MortarShell", flat)  # a visible lob in GenLauncher too
        self.assertEqual(len(flat), 36)
        self.assertEqual(fixes["Data\\INI\\Object\\WeaponObjects.ini"], b"")  # the blanked file stays empty
        # each edited file differs from what Chaos serves only in FirstHeight / SecondHeight lines of those objects
        served = vm._winners(sorted(paths, key=lambda p: vm.target_names(paths)[p]))
        notes = 0
        for name, data in fixes.items():
            if vm.FLAT_NOTE.encode() not in data:
                continue
            low = name.lower()
            if low.endswith(vm.MOVED_SUFFIX.lower() + ".ini"):
                low = low[:-len(vm.MOVED_SUFFIX) - 4] + ".ini"
            archive, real, _size = served[low]
            old, new = bigfile.read_file(archive, real).splitlines(), data.splitlines()
            self.assertEqual(len(old), len(new), name)
            for a, b in zip(old, new):
                if a != b:
                    self.assertRegex(b, rb"^\s*(First|Second)Height\s*= 0 ; Chaos for Vanguard: flat bullet, was \d")
                    notes += 1
        self.assertGreaterEqual(notes, 36)

    @unittest.skipUnless(os.path.isdir(vm.OVERLAY_DIR), "Generals Vanguard not installed")
    def test_real_tactical_tooltip_font(self):
        # the Tactical look's tooltip box names CCN Tip Mono, whose icons sit on Latin-1 letters
        paths = vm.chaos_archives(GAME_DIR, ["Ctrl Bar Pro", "Chaos Cameo Names Tactical"])
        language = vm.vanguard_fixes(GAME_DIR, vm.OVERLAY_DIR, paths)["Data\\English\\Language.ini"]
        self.assertRegex(language, rb'(?m)^\s*UnicodeFontName\s*=\s*"CCN Tip Mono"')
        self.assertRegex(language, rb'(?m)^\s*TooltipFontName\s*=\s*"Comic Sans MS" 8')  # the rest stays Chaos's
        # "Building: 65%": Vanguard hardcodes Arial Unicode MS, so the game loads our font under that name
        self.assertIn(b"\n  LocalFontFile = " + vm.caption_font_path().encode(), language)
        self.assertLess(language.index(b"Language"), language.index(b"LocalFontFile"))


class CaptionFontTests(unittest.TestCase):
    def test_line_goes_inside_the_language_block(self):
        self.assertEqual(vm._caption_font_fix(b"; c\r\nLanguage\r\n  A = 1\r\nEnd\r\n", "C:\\x\\f.otf"),
                         b"; c\r\nLanguage\r\n  LocalFontFile = C:\\x\\f.otf\r\n  A = 1\r\nEnd\r\n")

    def test_refuses_what_the_ini_reader_would_split(self):
        for path in ("C:\\a b\\f.otf", "C:\\a=b\\f.otf", "C:\\\u00e9\\f.otf"):
            with self.assertRaises(vm.VanguardMismatch):
                vm._caption_font_fix(b"Language\r\nEnd\r\n", path)
        with self.assertRaises(vm.VanguardMismatch):
            vm._caption_font_fix(b"; nothing\r\n", "C:\\f.otf")


class CaptionFontWriteTests(unittest.TestCase):
    """The caption font file is rewritten only when the font really changed: each build of it carries a new time stamp,
    and Windows keeps the file locked once the game has loaded it (a rebuild stopped on that, 2026-12-23)."""

    @classmethod
    def setUpClass(cls):
        import io
        from fontTools.ttLib import TTFont
        from tools import tip_font
        cls.tip_font = tip_font
        cls.font = tip_font.build_caption_font()
        again = TTFont(io.BytesIO(cls.font))
        again["head"].modified += 86400            # the same font, built a day later
        again.recalcTimestamp = False
        out = io.BytesIO()
        again.save(out)
        cls.later = out.getvalue()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "Fonts", "CCNCaption.otf")
        os.makedirs(os.path.dirname(self.path))

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, **patches):
        from unittest import mock
        log = []
        with mock.patch.object(vm, "caption_font_path", return_value=self.path), \
                mock.patch.object(self.tip_font, "build_caption_font", return_value=self.font):
            with mock.patch.multiple(vm, **patches) if patches else mock.patch.object(vm, "MANIFEST", vm.MANIFEST):
                vm.write_caption_font(log.append)
        return log

    def test_same_font_ignores_the_time_stamp(self):
        self.assertNotEqual(self.font, self.later)
        self.assertTrue(self.tip_font.same_font(self.font, self.later))
        self.assertTrue(self.tip_font.same_font(self.font, self.font))

    def test_same_font_sees_a_real_change(self):
        import io
        from fontTools.ttLib import TTFont
        other = TTFont(io.BytesIO(self.font))
        other["hhea"].ascent += 1
        out = io.BytesIO()
        other.save(out)
        self.assertFalse(self.tip_font.same_font(self.font, out.getvalue()))
        self.assertFalse(self.tip_font.same_font(self.font, b"not a font"))
        self.assertFalse(self.tip_font.same_font(self.font, b""))

    def test_a_font_built_at_another_time_is_left_alone(self):
        with open(self.path, "wb") as f:
            f.write(self.later)
        log = self._write()
        with open(self.path, "rb") as f:
            self.assertEqual(f.read(), self.later)
        self.assertTrue(log[0].startswith("same "))

    def test_a_changed_or_missing_font_is_written(self):
        log = self._write()
        with open(self.path, "rb") as f:
            self.assertEqual(f.read(), self.font)
        self.assertTrue(log[0].startswith("write "))
        with open(self.path, "wb") as f:
            f.write(b"junk")
        self._write()
        with open(self.path, "rb") as f:
            self.assertEqual(f.read(), self.font)

    def test_a_locked_font_says_what_to_do(self):
        from unittest import mock
        with open(self.path, "wb") as f:
            f.write(b"junk")
        real = open

        def locked(path, mode="r", *a, **k):
            if "w" in mode and os.path.normcase(path) == os.path.normcase(self.path):
                raise PermissionError(13, "Permission denied", path)
            return real(path, mode, *a, **k)

        with mock.patch("builtins.open", locked):
            with self.assertRaises(vm.VanguardMismatch) as caught:
                self._write()
        self.assertIn("CCNCaption.otf", str(caught.exception))
        self.assertIn("sign out", str(caught.exception))

class TooltipEmojiTests(unittest.TestCase):
    """The colour pictures our own Vanguard build draws in tooltips (GXTooltipParts.h names them CCNEmoji_<Name>)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mod = os.path.join(self.tmp.name, "mod")
        self.src = os.path.join(self.tmp.name, "!Shw_ini.big")
        bigfile.write_big(self.src, {"a.txt": b"x"})

    def tearDown(self):
        self.tmp.cleanup()

    def test_emoji_files_have_the_tooltip_cards_pictures(self):
        self.assertEqual(vm.CARD_EMOJI_NAMES, ("Time", "KindVehicle", "KindAircraft", "KindInfantry", "KindBuilding", "Crown"))  # GXTooltipDraw.h
        files = vm.emoji_files()
        blocks = [b for b in files[vm.CARD_EMOJI_INI].decode("ascii").split("MappedImage ")[1:]]
        self.assertEqual([b.split()[0] for b in blocks], ["CCNEmoji_" + n for n in vm.CARD_EMOJI_NAMES])
        self.assertIn("Coords = Left:64 Top:64 Right:128 Bottom:128", blocks[5])       # the sixth: second row, second cell
        tga = files[vm.CARD_EMOJI_TEXTURE]
        self.assertEqual((int.from_bytes(tga[12:14], "little"), int.from_bytes(tga[14:16], "little")), (256, 128))
        self.assertEqual(len(tga), 18 + 256 * 128 * 4)

    def test_emoji_files_16_names_in_order(self):
        self.assertEqual(vm.EMOJI_NAMES, ("Cost", "Strong", "Weak", "HP", "Speed", "Build", "Range", "Dmg", "Power",
                                          "Cooldown", "Research", "Seats", "Garrison", "Max", "Affects", "Requires"))
        files = vm.emoji_files()
        self.assertEqual(sorted(files), ["Art\\Textures\\CCNEmoji.tga", "Art\\Textures\\CCNEmojiCard.tga", "Art\\Textures\\CCNEmojiHud.tga",
                                         "Data\\INI\\MappedImages\\TextureSize_512\\CCNEmoji.ini",
                                         "Data\\INI\\MappedImages\\TextureSize_512\\CCNEmojiCard.ini",
                                         "Data\\INI\\MappedImages\\TextureSize_512\\CCNEmojiHud.ini"])
        ini = files["Data\\INI\\MappedImages\\TextureSize_512\\CCNEmoji.ini"].decode("ascii")
        blocks = ini.split("MappedImage ")[1:]
        self.assertEqual([b.split()[0] for b in blocks], ["CCNEmoji_" + n for n in vm.EMOJI_NAMES])
        for block in blocks:
            self.assertIn("  Texture = CCNEmoji.tga\r\n  TextureWidth = 256\r\n  TextureHeight = 256\r\n", block)
            self.assertIn("  Status = NONE\r\nEnd", block)
        self.assertIn("Coords = Left:0 Top:0 Right:64 Bottom:64", blocks[0])
        self.assertIn("Coords = Left:192 Top:192 Right:256 Bottom:256", blocks[15])
        self.assertIn("Coords = Left:0 Top:64 Right:64 Bottom:128", blocks[4])   # row by row, four to a row

    def test_hud_pictures_have_their_own_sheet(self):
        self.assertEqual(vm.HUD_EMOJI_NAMES, ("HudIncome", "HudPower", "HudCash", "HudXP"))     # GXSpectatorHud.inl ownIcon
        files = vm.emoji_files()
        ini = files["Data\\INI\\MappedImages\\TextureSize_512\\CCNEmojiHud.ini"].decode("ascii")
        blocks = ini.split("MappedImage ")[1:]
        self.assertEqual([b.split()[0] for b in blocks], ["CCNEmoji_" + n for n in vm.HUD_EMOJI_NAMES])
        for block in blocks:
            self.assertIn("  Texture = CCNEmojiHud.tga\r\n  TextureWidth = 256\r\n  TextureHeight = 64\r\n", block)
        self.assertIn("Coords = Left:192 Top:0 Right:256 Bottom:64", blocks[3])
        tga = files["Art\\Textures\\CCNEmojiHud.tga"]
        self.assertEqual((int.from_bytes(tga[12:14], "little"), int.from_bytes(tga[14:16], "little")), (256, 64))
        self.assertEqual(len(tga), 18 + 256 * 64 * 4)
        for i in range(4):
            solid = sum(tga[18 + (y * 256 + i * 64 + x) * 4 + 3] == 255 for x in range(64) for y in range(64))
            self.assertGreater(solid, 200, vm.HUD_EMOJI_NAMES[i])

    def test_emoji_texture_is_256_tga(self):
        tga = vm.emoji_files()["Art\\Textures\\CCNEmoji.tga"]
        self.assertEqual(tga[:3], bytes([0, 0, 2]))                       # no id, no palette, plain true colour
        self.assertEqual((int.from_bytes(tga[12:14], "little"), int.from_bytes(tga[14:16], "little")), (256, 256))
        self.assertEqual(tga[16], 32)                                     # with see-through
        self.assertEqual(len(tga), 18 + 256 * 256 * 4)
        # rows are stored bottom first: the picture's top-left corner is see-through, a cell's middle is not
        def pixel(x, y):
            at = 18 + ((255 - y) * 256 + x) * 4
            return tga[at:at + 4]
        self.assertEqual(pixel(0, 0)[3], 0)
        for i in range(16):
            x0, y0 = (i % 4) * 64, (i // 4) * 64
            solid = sum(pixel(x0 + x, y0 + y)[3] == 255 for x in range(64) for y in range(64))
            self.assertGreater(solid, 200, vm.EMOJI_NAMES[i])       # a picture, not an empty cell
            edge = [pixel(x0 + x, y0 + y)[3] for x in range(64) for y in (0, 1, 62, 63)]
            self.assertEqual(set(edge), {0}, vm.EMOJI_NAMES[i])     # with a see-through edge

    def test_emoji_missing_png_stops(self):
        folder = os.path.join(self.tmp.name, "emoji")
        shutil.copytree(vm.EMOJI_DIR, folder)
        os.remove(os.path.join(folder, "Requires.png"))
        with self.assertRaises(vm.VanguardMismatch):
            vm.emoji_files(folder)

    def test_emoji_wrong_size_png_stops(self):
        from PIL import Image
        folder = os.path.join(self.tmp.name, "emoji")
        shutil.copytree(vm.EMOJI_DIR, folder)
        Image.new("RGBA", (72, 60)).save(os.path.join(folder, "HP.png"))
        with self.assertRaises(vm.VanguardMismatch):
            vm.emoji_files(folder)

    def test_licence_file_present(self):
        with open(os.path.join(vm.EMOJI_DIR, "LICENSE.txt"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("Google", text)
        self.assertIn("SIL Open Font License", text)

    def test_build_writes_emoji_archive_and_lists_it(self):
        loose = {os.path.join("Data", "Movies", "Intro.bik"): self.src}
        fixes = {"Data\\INI\\x.ini": b"; fix\r\n"}
        emoji = vm.emoji_files()
        vm.build(self.mod, [self.src], loose, fixes, log=lambda *_: None, emoji=emoji)
        self.assertEqual(sorted(os.listdir(self.mod)),
                         sorted([vm.MANIFEST, vm.MOD_LIST, "V001_!Shw_ini.big", "V002_TooltipEmoji.big",
                                 "V003_ChaosLooseFiles.big", "V004_VanguardFixes.big"]))
        packed = os.path.join(self.mod, "V002_TooltipEmoji.big")
        self.assertEqual(sorted(e[0] for e in bigfile.read_entries(packed)), sorted(emoji))
        with open(os.path.join(self.mod, vm.MOD_LIST), encoding="ascii") as f:
            rows = [[x.strip() for x in line.split("|")] for line in f if not line.startswith(";")]
        self.assertIn(["V002_TooltipEmoji.big", "Add-ons", "Tooltip pictures", vm.EMOJI_NOTE], rows)
        with open(os.path.join(self.mod, vm.MANIFEST), encoding="utf-8") as f:
            self.assertIn("emoji V002_TooltipEmoji.big: 16 pictures", f.read())
        # without the pictures the archive goes away again and the others move up
        vm.build(self.mod, [self.src], loose, fixes, log=lambda *_: None)
        self.assertEqual(sorted(os.listdir(self.mod)),
                         sorted([vm.MANIFEST, vm.MOD_LIST, "V001_!Shw_ini.big", "V002_ChaosLooseFiles.big",
                                 "V003_VanguardFixes.big"]))

    def test_note_fits_the_engine(self):
        self.assertEqual(vm._mod_list_field(vm.EMOJI_NOTE, "x"), vm.EMOJI_NOTE)

if __name__ == "__main__":
    unittest.main()

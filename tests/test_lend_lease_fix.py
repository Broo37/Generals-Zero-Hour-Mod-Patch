"""Copies of udr's China Chaos Tank missions where Lend Lease Artillery fires from the side bar
(build_lend_lease_fix.py), plus the shared map-copy helper (tools/mapcopy.py)."""
import os
import shutil
import tempfile
import unittest

import build_lend_lease_fix as ll
import build_play_as_tao as tao
from tests.paths import CHAOS_INI_GIB, GAME_DIR, HAVE_CHAOS_INI
from tools import mapcopy, mapfile, mapswap, play_as

CHAOS_DIR = os.path.dirname(CHAOS_INI_GIB)
BLOCK = "Object ChinaCommandCenter\r\n  RemoveModule ModuleTag_18\r\nEnd\r\n"
CHINA01 = "China01 Chaos Tank"


def map_path(name):
    return os.path.join(mapcopy.source_folder(ll.MAPS_DIR, name), name + ".map")


def shape_of(a):
    """(name, type number, [(param type, int, real, string)]) of a condition or action."""
    return (a.name, a.type_value, [(p.ptype, p.int_value, round(p.real_value, 4), p.str_value) for p in a.params])


class FixMapIniTest(unittest.TestCase):
    def test_appends_the_block_after_the_untouched_original(self):
        text = "Object GLAScudStorm\r\n  Buildable = No\r\nEnd"          # China02/03/07 end without a newline
        out = ll.fix_map_ini(text)
        self.assertTrue(out.startswith(text + "\r\n"))
        self.assertTrue(out.endswith(BLOCK))
        self.assertEqual(out.count("RemoveModule"), 1)

    def test_keeps_lf_files_lf(self):
        out = ll.fix_map_ini("Object X\n  Buildable = No\nEnd\n")
        self.assertNotIn("\r", out)
        self.assertTrue(out.endswith(BLOCK.replace("\r\n", "\n")))

    def test_a_map_without_map_ini_gets_only_the_block(self):   # China11 has none
        out = ll.fix_map_ini(None)
        self.assertTrue(out.endswith(BLOCK))
        self.assertEqual([line for line in out.splitlines() if line and not line.startswith(";")],
                         BLOCK.splitlines())

    def test_refuses_a_map_ini_it_already_fixed(self):
        with self.assertRaises(ValueError):
            ll.fix_map_ini(ll.fix_map_ini("Object X\r\nEnd\r\n"))

    def test_refuses_a_map_ini_that_already_changes_module_tag_18(self):
        # a second RemoveModule of a tag that is gone throws INI_INVALID_DATA (ThingTemplate::parseRemoveModule)
        for text in ("Object ChinaCommandCenter\r\n ReplaceModule ModuleTag_18\r\n  Behavior = X Y\r\n  End\r\n End\r\nEnd",
                     "object chinacommandcenter\n  removemodule moduletag_18\nend\n"):
            with self.assertRaises(ValueError):
                ll.fix_map_ini(text)

    def test_other_objects_and_comments_naming_the_tag_are_fine(self):
        text = ("Object ChinaCommandCenter\r\n  BuildTime = 25.0\r\nEnd\r\n"         # China03's own block
                "; Object ChinaCommandCenter RemoveModule ModuleTag_18\r\n"
                "Object Tank_ChinaCommandCenter\r\n  RemoveModule ModuleTag_18\r\nEnd\r\n")
        self.assertTrue(ll.fix_map_ini(text).endswith(BLOCK))

    def test_map_ini_powers_reads_added_power_modules(self):
        text = ("Object ChinaAirfield\r\n AddModule\r\n  Behavior = OCLSpecialPower ModuleTag_Override01\r\n"
                "    SpecialPowerTemplate = SuperweaponCarpetBomb ; comment\r\n  End\r\n End\r\nEnd\r\n"
                ";Object Foo\r\n;  SpecialPowerTemplate = Nope\r\n")
        self.assertEqual(ll.map_ini_powers(text), {"chinaairfield": [("ModuleTag_Override01", "SuperweaponCarpetBomb")]})


class WriteCopyTest(unittest.TestCase):
    def setUp(self):
        self.maps = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.maps)

    def _source(self, name, files):
        os.makedirs(os.path.join(self.maps, name))
        for fn, data in files.items():
            with open(os.path.join(self.maps, name, fn), "wb") as f:
                f.write(data)

    def _read(self, *parts):
        with open(os.path.join(self.maps, *parts), "rb") as f:
            return f.read()

    def test_copies_map_and_sidecars_under_the_new_name(self):
        self._source("Src", {"Src.map": b"CkMp-map", "Src.tga": b"tga", "Src.wak": b"wak", "map.ini": b"Object X\r\nEnd",
                             "Srca.map": b"stray", "map.ini.bak-2026-11-30": b"old"})
        dst = ll.build(self.maps, "Src", "Src - Lend Lease Fix")
        self.assertEqual(dst, os.path.join(self.maps, "Src - Lend Lease Fix"))
        self.assertEqual(sorted(os.listdir(dst)), ["Src - Lend Lease Fix.map", "Src - Lend Lease Fix.tga",
                                                   "Src - Lend Lease Fix.wak", "map.ini"])
        self.assertEqual(self._read("Src - Lend Lease Fix", "Src - Lend Lease Fix.map"), b"CkMp-map")
        self.assertEqual(self._read("Src - Lend Lease Fix", "Src - Lend Lease Fix.wak"), b"wak")
        self.assertEqual(self._read("Src - Lend Lease Fix", "map.ini"), ll.fix_map_ini("Object X\r\nEnd").encode("latin-1"))
        self.assertEqual(self._read("Src", "map.ini"), b"Object X\r\nEnd")          # the original is only read

    def test_capital_map_ini_and_no_map_ini(self):
        self._source("Twelve", {"Twelve.map": b"m", "Twelve.tga": b"t", "Map.ini": b"Object X\r\nEnd\r\n"})
        self._source("Eleven", {"Eleven.map": b"m", "Eleven.tga": b"t"})
        twelve = ll.build(self.maps, "Twelve", "Twelve - Lend Lease Fix")
        eleven = ll.build(self.maps, "Eleven", "Eleven - Lend Lease Fix")
        self.assertIn("map.ini", os.listdir(twelve))
        self.assertTrue(self._read(twelve, "map.ini").startswith(b"Object X\r\nEnd\r\n"))
        self.assertEqual(self._read(eleven, "map.ini").decode("latin-1"), ll.fix_map_ini(None))

    def test_write_copy_takes_new_map_bytes(self):
        self._source("Src", {"Src.map": b"old", "Src.tga": b"t"})
        dst = mapcopy.write_copy(self.maps, "Src", "Out", b"new", None)
        self.assertEqual(sorted(os.listdir(dst)), ["Out.map", "Out.tga"])
        self.assertEqual(self._read("Out", "Out.map"), b"new")


@unittest.skipUnless(os.path.exists(map_path(CHINA01)) and os.path.exists(map_path("China02 Chaos Tank")),
                     "udr's China01/02 Chaos Tank not installed")
class TruckTest(unittest.TestCase):
    """China01's intro waits for the GLA nuke truck to drive into its blast area; on Vanguard the truck dies on the way
    and the intro stops on its last shot. The copy gets the Tao copy's spare truck (the user, 2026-12-22: "on kwai map
    lend lease fix mission 1 it stuck too, please fix like tao map")."""

    @classmethod
    def setUpClass(cls):
        cls.maps = tempfile.mkdtemp()
        for name in (CHINA01, "China02 Chaos Tank"):
            shutil.copytree(mapcopy.source_folder(ll.MAPS_DIR, name), os.path.join(cls.maps, name))
        cls.dst = ll.build(cls.maps, CHINA01, CHINA01 + ll.SUFFIX)
        cls.two = ll.build(cls.maps, "China02 Chaos Tank", "China02 Chaos Tank" + ll.SUFFIX)
        cls.after = cls.read(cls.dst, CHINA01 + ll.SUFFIX + ".map")
        with open(map_path(CHINA01), "rb") as f:
            cls.udr = mapfile.decompress_map(f.read())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.maps)

    @staticmethod
    def read(*parts):
        with open(os.path.join(*parts), "rb") as f:
            return f.read()

    def test_names(self):
        self.assertEqual(ll.truck_names().truck_scripts, ("LendLeaseFix_TruckArrived", "LendLeaseFix_TruckLateClock",
                                                        "LendLeaseFix_TruckLate", "LendLeaseFix_SpareTruck"))
        self.assertEqual(ll.truck_names().spare, "LendLeaseFix_SpareNukeTruck")

    def test_only_china01(self):
        self.assertEqual(play_as.TRUCK_MAPS & {src for src, _ in ll.COPIES}, {CHINA01})

    def test_the_copy_is_udrs_map_with_the_spare_truck(self):
        self.assertEqual(self.after, play_as.truck_fallback(ll.truck_names(), self.udr))

    def test_four_scripts_first_and_udrs_as_they_were(self):
        scripts, udr = list(mapfile.iter_scripts(self.after)), list(mapfile.iter_scripts(self.udr))
        self.assertEqual([(s.side, s.name) for s in scripts[:4]], [("(neutral)", n) for n in ll.truck_names().truck_scripts])
        self.assertEqual([(s.side, s.group, s.name, [shape_of(a) for a in s.actions]) for s in scripts[4:]],
                         [(s.side, s.group, s.name, [shape_of(a) for a in s.actions]) for s in udr])
        self.assertEqual(mapfile.placed(self.after), mapfile.placed(self.udr))
        self.assertEqual(mapfile.teams(self.after), mapfile.teams(self.udr))
        self.assertEqual(mapfile.waypoints(self.after), mapfile.waypoints(self.udr))
        self.assertEqual(mapfile.polygons(self.after), mapfile.polygons(self.udr))
        mapswap.check_chunks(self.after)

    def test_the_scripts_are_the_tao_copys_renamed(self):
        taos = {s.name.replace("PlayAsTao_", "LendLeaseFix_"): s
                for s in mapfile.iter_scripts(play_as.truck_fallback(tao.TAO_GENERAL, self.udr))
                if s.name in tao.TRUCK_SCRIPTS}
        rename = lambda shape: (shape[0], shape[1], [(t, i, r, s.replace("PlayAsTao_", "LendLeaseFix_"))
                                                     for t, i, r, s in shape[2]])
        for s in list(mapfile.iter_scripts(self.after))[:4]:
            with self.subTest(script=s.name):
                t = taos[s.name]
                self.assertEqual([[shape_of(c) for c in cl] for cl in s.conditions],
                                 [[rename(shape_of(c)) for c in cl] for cl in t.conditions])
                self.assertEqual([shape_of(a) for a in s.actions], [rename(shape_of(a)) for a in t.actions])
                self.assertEqual((s.oneshot, s.active, s.difficulties, s.delay),
                                 (t.oneshot, t.active, t.difficulties, t.delay))

    def test_sidecars_and_map_ini_as_before(self):
        src, out = os.path.join(self.maps, CHINA01), CHINA01 + ll.SUFFIX
        self.assertEqual(sorted(os.listdir(self.dst)), [out + ".map", out + ".tga", "map.ini"])   # udr's has no .wak
        self.assertEqual(self.read(self.dst, out + ".tga"), self.read(src, CHINA01 + ".tga"))
        self.assertEqual(self.read(self.dst, "map.ini").decode("latin-1"), ll.fix_map_ini(mapcopy.read_map_ini(src)))

    def test_other_copies_keep_udrs_map_as_it_is(self):
        self.assertEqual(self.read(self.two, "China02 Chaos Tank" + ll.SUFFIX + ".map"),
                         self.read(self.maps, "China02 Chaos Tank", "China02 Chaos Tank.map"))


class CopiesTest(unittest.TestCase):
    def test_every_tank_mission_where_lend_lease_can_be_bought_except_china10(self):
        # China04, 06 and 08 hide SCIENCE_V4ArtilleryDrop; China10's fix rides on its No Opinion Drain copy
        self.assertEqual([src for src, _ in ll.COPIES],
                         [f"China{n:02d} Chaos Tank" for n in (1, 2, 3, 5, 7, 9, 11, 12)])
        self.assertTrue(all(out == src + " - Lend Lease Fix" for src, out in ll.COPIES))


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos archive not installed")
class ChaosTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chaos = ll.load_chaos(CHAOS_DIR, GAME_DIR)

    def test_lend_lease_shares_its_type_with_the_plain_command_centers_cluster_mines(self):
        self.assertEqual(ll.power_type(self.chaos, "SuperweaponV4Paradrop"), "SPECIAL_CLUSTER_MINES")
        self.assertEqual(ll.power_type(self.chaos, "SuperweaponClusterMines"), "SPECIAL_CLUSTER_MINES")
        self.assertIn(("ModuleTag_18", "SuperweaponClusterMines"), ll.power_modules(self.chaos, "ChinaCommandCenter"))
        self.assertIn(("ModuleTag_18", "SuperweaponV4Paradrop"), ll.power_modules(self.chaos, "Tank_ChinaCommandCenter"))

    def test_check_chaos_passes_on_the_installed_mod(self):
        ll.check_chaos(self.chaos)

    def test_side_bar_lists_lend_lease_first(self):
        self.assertEqual(ll.side_bar_powers(self.chaos)[0], "SuperweaponV4Paradrop")

    def test_side_bar_of_another_general(self):  # Tao's, for build_play_as_tao.py
        self.assertEqual(ll.side_bar_powers(self.chaos, side_bar="Nuke_SpecialPowerShortcutChina")[0],
                         "SuperweaponClusterMines")

    def test_both_command_centers_clash_only_on_lend_lease_and_the_fix_clears_it(self):
        both = ["ChinaCommandCenter", "Tank_ChinaCommandCenter"]
        self.assertEqual(ll.side_bar_clashes(self.chaos, both),
                         [("SuperweaponV4Paradrop", "ChinaCommandCenter", "SuperweaponClusterMines")])
        self.assertEqual(ll.side_bar_clashes(self.chaos, both, removed={"ChinaCommandCenter": {"ModuleTag_18"}}), [])

    def test_check_chaos_refuses_a_chaos_without_the_clash(self):
        class Fake:
            pass
        fake = Fake()
        fake.ini = {k: dict(v) for k, v in self.chaos.ini.items()}
        sp = dict(fake.ini["SpecialPower"]["superweaponv4paradrop"])
        sp["lines"] = [line.replace("SPECIAL_CLUSTER_MINES", "SPECIAL_DEMORALIZE_OBSOLETE") for line in sp["lines"]]
        fake.ini["SpecialPower"]["superweaponv4paradrop"] = sp
        with self.assertRaises(ll.ChaosMismatch):
            ll.check_chaos(fake)


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos archive not installed")
class MapsTest(unittest.TestCase):
    """On each installed source map: every side that owns a China Command Center (plus the Tank Command Center it
    can build) has the Lend Lease clash before the fix and no side-bar clash at all after it."""

    @classmethod
    def setUpClass(cls):
        cls.chaos = ll.load_chaos(CHAOS_DIR, GAME_DIR)

    def check(self, name):
        with open(map_path(name), "rb") as f:
            buf = mapfile.decompress_map(f.read())
        ini = mapcopy.read_map_ini(mapcopy.source_folder(ll.MAPS_DIR, name))
        extra = ll.map_ini_powers(ini or "")
        owners = mapfile.team_owners(buf)
        objs = mapfile.placed(buf)
        sides = {owners.get(o.team, o.team) for o in objs if o.template in ("ChinaCommandCenter", "Tank_ChinaCommandCenter")}
        self.assertTrue(sides, name)
        hit = False
        for side in sides:
            mine = {o.template for o in objs if owners.get(o.team, o.team) == side} | {"Tank_ChinaCommandCenter"}
            before = ll.side_bar_clashes(self.chaos, mine, extra=extra)
            after = ll.side_bar_clashes(self.chaos, mine, removed={"ChinaCommandCenter": {"ModuleTag_18"}}, extra=extra)
            self.assertEqual(after, [], (name, side))
            hit |= ("SuperweaponV4Paradrop", "ChinaCommandCenter", "SuperweaponClusterMines") in before
        self.assertTrue(hit, name)
        ll.fix_map_ini(ini)                               # the map.ini takes the block

    def test_every_source_map(self):
        for name in [src for src, _ in ll.COPIES] + ["China10 Chaos Tank"]:
            if os.path.exists(map_path(name)):
                with self.subTest(name):
                    self.check(name)


if __name__ == "__main__":
    unittest.main()

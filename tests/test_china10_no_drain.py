"""Copies of udr's China10 Chaos Tank and China 10 Chaos Artillery General where the International Opinion meter no
longer drains (build_china10_no_drain.py). Each test class runs on its real map when it is installed."""
import os
import shutil
import tempfile
import unittest

import build_china10_no_drain as nd
import build_lend_lease_fix as ll
from tools import mapcopy, mapfile


def map_path(name):
    return os.path.join(mapcopy.source_folder(nd.MAPS_DIR, name), name + ".map")


def scripts(buf):
    return {(s.side, s.name): s for s in mapfile.iter_scripts(buf)}


def calls(s, action):
    return [a.params[0].str_value for a in s.actions + s.else_actions if a.name == action]


class NoDrainCase:
    SRC_NAME = ""

    @classmethod
    def setUpClass(cls):
        with open(map_path(cls.SRC_NAME), "rb") as f:
            cls.before = mapfile.decompress_map(f.read())
        cls.after, cls.changes = nd.stop_drain(cls.before)

    def test_the_ten_drain_scripts_run_on_no_difficulty(self):
        # ScriptEngine::executeScript returns early when the script is not flagged for the current difficulty
        old, new = scripts(self.before), scripts(self.after)
        drain = [k for k in old if k[1].startswith("Score Degradation-")]
        self.assertEqual(len(drain), 10)
        for key in drain:
            self.assertEqual(old[key].difficulties, (1, 1, 1), key)
            self.assertEqual(new[key].difficulties, (0, 0, 0), key)

    def test_nothing_else_lowers_the_meter(self):
        # the meter only goes down through SUB-Score-N; only the drain scripts call a SUB-Score-N
        old = scripts(self.before)
        lowering = {s.name for s in old.values()
                    if any(a.name == "DECREMENT_COUNTER" and "COUNTER-Score" in [p.str_value for p in a.params]
                           for a in s.actions + s.else_actions)}
        self.assertEqual(lowering, {"SUB-Score-1", "SUB-Score-2", "SUB-Score-5", "SUB-Score-10", "SUB-Score-15"})
        callers = {s.name for s in old.values() if set(calls(s, "CALL_SUBROUTINE")) & lowering}
        self.assertEqual(callers, {k[1] for k in old if k[1].startswith("Score Degradation-")})
        setters = {s.name for s in old.values()
                   if any(a.name == "SET_COUNTER" and a.params[0].str_value == "COUNTER-Score" and a.params[1].int_value <= 0
                          for a in s.actions + s.else_actions)}
        self.assertEqual(setters, set())

    def test_every_other_script_keeps_its_switch_and_difficulties(self):
        old, new = scripts(self.before), scripts(self.after)
        self.assertEqual(old.keys(), new.keys())
        for key in old:
            if key[1].startswith("Score Degradation-"):
                continue
            self.assertEqual((old[key].active, old[key].difficulties), (new[key].active, new[key].difficulties), key)

    def test_only_the_flag_bytes_change(self):
        self.assertEqual(len(self.before), len(self.after))
        diff = [i for i, (a, b) in enumerate(zip(self.before, self.after)) if a != b]
        self.assertEqual(len(diff), 10 * 3)
        self.assertEqual(len(self.changes), 10)

    def test_refuses_a_map_it_already_changed(self):
        with self.assertRaises(ValueError):
            nd.stop_drain(self.after)


TANK, ARTILLERY = (src for src, _out in nd.COPIES)


@unittest.skipUnless(os.path.exists(map_path(TANK)), "udr's China10 Chaos Tank map is not installed")
class TankNoDrainTest(NoDrainCase, unittest.TestCase):
    SRC_NAME = TANK


@unittest.skipUnless(os.path.exists(map_path(ARTILLERY)), "udr's China 10 Chaos Artillery map is not installed")
class ArtilleryNoDrainTest(NoDrainCase, unittest.TestCase):
    SRC_NAME = ARTILLERY


class BuildCase:
    """Builds the copy into a scratch Maps folder holding a copy of the real source folder."""
    SRC_NAME = ""

    @classmethod
    def setUpClass(cls):
        cls.maps = tempfile.mkdtemp()
        shutil.copytree(mapcopy.source_folder(nd.MAPS_DIR, cls.SRC_NAME), os.path.join(cls.maps, cls.SRC_NAME))
        cls.out = cls.SRC_NAME + nd.SUFFIX
        cls.dst = nd.build(cls.maps, cls.SRC_NAME, cls.out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.maps)

    def read(self, fn, folder=None):
        with open(os.path.join(folder or self.dst, fn), "rb") as f:
            return f.read()

    def test_copies_the_preview_and_the_wave_file_too(self):
        self.assertEqual(sorted(os.listdir(self.dst)), sorted([self.out + ".map", self.out + ".tga", self.out + ".wak",
                                                               "map.ini"]))
        src = os.path.join(self.maps, self.SRC_NAME)
        self.assertEqual(self.read(self.out + ".wak"), self.read(self.SRC_NAME + ".wak", src))


@unittest.skipUnless(os.path.exists(map_path(TANK)), "udr's China10 Chaos Tank map is not installed")
class TankBuildTest(BuildCase, unittest.TestCase):
    SRC_NAME = TANK

    def test_the_tank_copy_also_carries_the_lend_lease_side_bar_fix(self):
        src = self.read("map.ini", os.path.join(self.maps, TANK)).decode("latin-1")
        self.assertEqual(self.read("map.ini").decode("latin-1"), ll.fix_map_ini(src))


@unittest.skipUnless(os.path.exists(map_path(ARTILLERY)), "udr's China 10 Chaos Artillery map is not installed")
class ArtilleryBuildTest(BuildCase, unittest.TestCase):
    SRC_NAME = ARTILLERY

    def test_the_artillery_copy_keeps_its_map_ini(self):
        self.assertEqual(self.read("map.ini"), self.read("map.ini", os.path.join(self.maps, ARTILLERY)))


class CopiesTest(unittest.TestCase):
    def test_only_the_tank_copy_gets_the_lend_lease_fix(self):
        self.assertEqual(nd.LEND_LEASE_FIX, {"China10 Chaos Tank"})

    def test_both_china10_maps_get_a_copy_beside_the_original(self):
        self.assertEqual(nd.COPIES, (("China10 Chaos Tank", "China10 Chaos Tank - No Opinion Drain"),
                                     ("China 10 Chaos Artillery General",
                                      "China 10 Chaos Artillery General - No Opinion Drain")))


if __name__ == "__main__":
    unittest.main()

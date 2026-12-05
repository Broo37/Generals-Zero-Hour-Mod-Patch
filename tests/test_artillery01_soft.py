"""Softer copy of udr's China 01 Chaos Artillery General (build_artillery01_soft.py): the GLA's last-stand strikes and
build-up script off, its build-triggered waves never start, no Scud in its tank wave. Runs on the real map when
it is installed."""
import os
import unittest

import build_artillery01_soft as soft
from tools import mapfile
from tools.scout_mission import Mission

SRC = os.path.join(soft.MAPS_DIR, soft.SRC_NAME, soft.SRC_NAME + ".map")
HAVE_MAP = os.path.exists(SRC)


def scripts(buf):
    return {(s.side, s.name): s for s in mapfile.iter_scripts(buf)}


@unittest.skipUnless(HAVE_MAP, "udr's China 01 Chaos Artillery map is not installed")
class SoftenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(SRC, "rb") as f:
            cls.before = mapfile.decompress_map(f.read())
        cls.after, cls.changes = soft.soften(cls.before)

    def test_strikes_and_build_up_scripts_off(self):
        old, new = scripts(self.before), scripts(self.after)
        for name in ("big red button", "build up"):
            self.assertEqual(old[("GLA_1", name)].active, 1)
            self.assertEqual(new[("GLA_1", name)].active, 0)

    def test_every_other_script_keeps_its_switch_and_difficulties(self):
        old, new = scripts(self.before), scripts(self.after)
        self.assertEqual(old.keys(), new.keys())
        touched = {("GLA_1", "big red button"), ("GLA_1", "build up"), ("GLA_1", soft.TRIGGER)}
        for key in old.keys() - touched:
            self.assertEqual((old[key].active, old[key].difficulties), (new[key].active, new[key].difficulties), key)

    def test_wave_trigger_flagged_for_no_difficulty(self):
        # Team.cpp evaluateProductionCondition: a build condition not flagged for the AI's difficulty is always false
        self.assertEqual(scripts(self.before)[("GLA_1", soft.TRIGGER)].difficulties, (1, 1, 1))
        self.assertEqual(scripts(self.after)[("GLA_1", soft.TRIGGER)].difficulties, (0, 0, 0))

    def test_tank_wave_loses_only_the_scud(self):
        old = Mission("before", self.before).teams[soft.WAVE_TEAM].units
        new = Mission("after", self.after).teams[soft.WAVE_TEAM].units
        self.assertIn((soft.SCUD, 1), old)
        self.assertEqual(new, [u for u in old if u[0] != soft.SCUD])

    def test_only_the_switch_bytes_change(self):
        self.assertEqual(len(self.before), len(self.after))
        diff = [i for i, (a, b) in enumerate(zip(self.before, self.after)) if a != b]
        self.assertEqual(len(diff), 2 + 3 + 2)  # 2 scripts off, 3 difficulty flags, Scud min + max count 1 -> 0
        self.assertEqual(len(self.changes), 4)

    def test_refuses_a_map_it_already_softened(self):
        with self.assertRaises(ValueError):
            soft.soften(self.after)


if __name__ == "__main__":
    unittest.main()

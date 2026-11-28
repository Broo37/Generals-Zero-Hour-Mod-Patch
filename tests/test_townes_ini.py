import os
import re
import unittest

from tests.ini_blocks import blocks, chaos_ini_text, fields, renamed, strip_comments, weapon_sets
from tests.paths import HAVE_CHAOS_INI

ADDITIONS = os.path.join(os.path.dirname(__file__), "..", "mods", "townes-private", "map_additions.ini")
RAIL = "Lazr_AmericaVehicleTomahawk"  # Townes's Rail Artillery
# Chaos weapon -> our copy with AttackRange 350 (the game ignores a map.ini redefinition of an existing weapon)
WEAPONS = {"Lazr_ArtillaryRailgun": "PrivLazr_ArtillaryRailgun",
           "Lazr_ArtillaryRailgun_Infantry": "PrivLazr_ArtillaryRailgun_Infantry",
           "Lazr_ArtillaryRailgun_Building": "PrivLazr_ArtillaryRailgun_Building"}


class TownesAdditionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = open(ADDITIONS, encoding="latin-1").read()
        cls.text = strip_comments(cls.raw)

    def test_blocks_exact(self):
        self.assertEqual(sorted(blocks(self.raw, "Weapon")), sorted(WEAPONS.values()))
        self.assertEqual(sorted(blocks(self.raw, "Object")), [RAIL])

    def test_range_350(self):
        for w in WEAPONS.values():
            self.assertIn(("AttackRange", "350.0"), fields(blocks(self.raw, "Weapon")[w]), w)

    def test_weapons_defined_before_use(self):
        first_object = re.search(r"^Object\b", self.text, re.M).start()
        for w in WEAPONS.values():
            self.assertLess(re.search(rf"^Weapon\s+{w}\s*$", self.text, re.M).start(), first_object, w)

    def test_blocks_balanced(self):
        self.assertEqual(len(re.findall(r"^\s*(Weapon|Object|WeaponSet)\b(?!\s*=)", self.text, re.M)),
                         len(re.findall(r"^\s*End\s*$", self.text, re.M)))


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos INI archive not installed")
class TownesAgainstChaosTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = open(ADDITIONS, encoding="latin-1").read()
        chaos = chaos_ini_text()
        cls.chaos_w, cls.chaos_o = blocks(chaos, "Weapon"), blocks(chaos, "Object")

    def test_no_existing_weapon_redefined(self):
        self.assertEqual([w for w in blocks(self.raw, "Weapon") if w in self.chaos_w], [])

    def test_only_range_changed(self):
        ours = blocks(self.raw, "Weapon")
        for chaos_name, mine in WEAPONS.items():
            want = [(k, "350.0" if k == "AttackRange" else v) for k, v in fields(self.chaos_w[chaos_name])]
            self.assertEqual(fields(ours[mine]), want, mine)

    def test_rail_artillery_uses_copies(self):
        chaos_sets = weapon_sets(self.chaos_o[RAIL])
        self.assertEqual(len(chaos_sets), 2)  # normal and car-bomb
        ours = blocks(self.raw, "Object")[RAIL]
        self.assertEqual(weapon_sets(ours), renamed(chaos_sets, WEAPONS))
        self.assertEqual([t.strip() for t in ours if t.strip() and t.strip() not in ("WeaponSet", "End")
                          and "=" not in t], [])


if __name__ == "__main__":
    unittest.main()

import os
import re
import unittest

from tests.ini_blocks import blocks, chaos_ini_text, fields, renamed, strip_comments, weapon_sets
from tests.paths import HAVE_CHAOS_INI

ADDITIONS = os.path.join(os.path.dirname(__file__), "..", "mods", "tao-private", "map_additions.ini")
# Tao's siege guns (Chaos name -> our copy with AttackRange 350; the game ignores a map.ini redefinition of an
# existing weapon, so the copies are renamed and the units below are pointed at them)
WEAPONS = {w: "Priv" + w for w in [
    "Nuke_NukeCannonGun", "Crazy_Nuke_NukeCannonGun",                                   # Nuke Launcher, Nuke Site
    "NukeCannonAirburstMissileWeapon", "NukeCannonAirburstMissileWeaponUpgraded",       # Nuke Launcher
    "RadCannonGun", "RadCannonBarrageGun", "RadCannonGunUpgraded", "RadCannonBarrageGunUpgraded",  # Rad Cannon
    "MegaDeathGattlingNukeGunOfDOOOOOOM",                                               # Nuke Gattling Cannon
    "SiegeCannonGun", "SiegeCannonGunAuto"]}                                            # Inferno Cannon
UNITS = {"Nuke_ChinaNukeSite": 2, "Nuke_ChinaVehicleNukeLauncher": 4, "Nuke_ChinaVehicleHeavyArty": 4,
         "Nuke_ChinaVehicleTurboDeathGattlingNukeCannonOfDoom": 2, "Nuke_ChinaVehicleInfernoCannon": 4}  # WeaponSets
# Chaos units that also use one of the weapons but are not Tao's, so they keep Chaos's range
NOT_TAO = {"ChinaVehicleNukeLauncher": "plain China Nuke Cannon (shares the airburst missile)"}


class TaoAdditionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = open(ADDITIONS, encoding="latin-1").read()
        cls.text = strip_comments(cls.raw)
        cls.weapons = blocks(cls.raw, "Weapon")

    def test_blocks_exact(self):
        self.assertEqual(sorted(self.weapons), sorted(WEAPONS.values()))
        self.assertEqual(sorted(blocks(self.raw, "Object")), sorted(UNITS))

    def test_range_350(self):
        for w in WEAPONS.values():
            self.assertEqual([v for k, v in fields(self.weapons[w]) if k == "AttackRange"], ["350.0"], w)

    def test_range_above_minimum(self):
        # a copy whose range is not above its minimum range could never fire
        for w in WEAPONS.values():
            minimum = dict(fields(self.weapons[w])).get("MinimumAttackRange", "0")
            self.assertGreater(350.0, float(minimum), w)

    def test_weapons_defined_before_use(self):
        first_object = re.search(r"^Object\b", self.text, re.M).start()
        for w in WEAPONS.values():
            self.assertLess(re.search(rf"^Weapon\s+{w}\s*$", self.text, re.M).start(), first_object, w)

    def test_blocks_balanced(self):
        self.assertEqual(len(re.findall(r"^\s*(Weapon|Object|WeaponSet)\b(?!\s*=)", self.text, re.M)),
                         len(re.findall(r"^\s*End\s*$", self.text, re.M)))


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos INI archive not installed")
class TaoAgainstChaosTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = open(ADDITIONS, encoding="latin-1").read()
        chaos = chaos_ini_text()
        cls.chaos_w, cls.chaos_o = blocks(chaos, "Weapon"), blocks(chaos, "Object")

    def test_no_existing_weapon_redefined(self):
        self.assertEqual([w for w in blocks(self.raw, "Weapon") if w in self.chaos_w], [])

    def test_was_longer(self):
        for w in WEAPONS:
            self.assertGreater(float(dict(fields(self.chaos_w[w]))["AttackRange"]), 350.0, w)

    def test_only_range_changed(self):
        ours = blocks(self.raw, "Weapon")
        for chaos_name, mine in WEAPONS.items():
            want = [(k, "350.0" if k == "AttackRange" else v) for k, v in fields(self.chaos_w[chaos_name])]
            self.assertEqual(fields(ours[mine]), want, mine)

    def test_units_use_copies(self):
        ours = blocks(self.raw, "Object")
        for unit, count in UNITS.items():
            with self.subTest(unit=unit):
                chaos_sets = weapon_sets(self.chaos_o[unit])
                self.assertEqual(len(chaos_sets), count)  # an override clears inherited sets: all are repeated
                self.assertEqual(weapon_sets(ours[unit]), renamed(chaos_sets, WEAPONS))
                self.assertEqual([t.strip() for t in ours[unit] if t.strip()
                                  and t.strip() not in ("WeaponSet", "End") and "=" not in t], [])

    def test_every_user_covered(self):
        users = set()
        for name, body in self.chaos_o.items():
            for ws in weapon_sets(body):
                if any(k == "Weapon" and set(v.split()) & set(WEAPONS) for k, v in ws):
                    users.add(name)
        self.assertEqual(users, set(UNITS) | set(NOT_TAO))


if __name__ == "__main__":
    unittest.main()

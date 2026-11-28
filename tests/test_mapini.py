import os
import re
import unittest

from tests.ini_blocks import blocks, chaos_ini_text, fields, renamed, strip_comments, weapon_sets
from tests.paths import HAVE_CHAOS_INI

ADDITIONS = os.path.join(os.path.dirname(__file__), "..", "mods", "thrax-private", "map_additions.ini")

ECM = ["ChinaTankECM", "Infa_ChinaTankECM", "Nuke_ChinaTankECM", "Spec_ChinaTankECM", "Tank_ChinaTankECM"]
QUADS = ["GLAVehicleQuadCannon", "Demo_GLAVehicleQuadCannon", "Slth_GLAVehicleQuadCannon", "Salv_GLAVehicleQuadTank"]
LAUNCHER = "Chem_GLAVehicleScudLauncher"
# Chaos weapon -> (our copy, PrimaryDamage, SecondaryDamage). The game ignores a map.ini block that redefines a
# weapon that already exists, so the Scourge gets renamed copies and its WeaponSets point at them.
SCOURGE = {
    "Chem_SCUDLauncherGun": ("PrivChem_SCUDLauncherGun", "63.0", "13.0"),
    "Chem_SCUDLauncherGunPlusOne": ("PrivChem_SCUDLauncherGunPlusOne", "75.0", "25.0"),
    "Chem_SCUDLauncherGunPlusTwo": ("PrivChem_SCUDLauncherGunPlusTwo", "100.0", "40.0"),
}


class MergeTests(unittest.TestCase):
    def test_merge_keeps_chaos_first(self):
        from tools.mapini import merge_map_ini
        self.assertEqual(merge_map_ini(b"A\r\n", b"B\nC"), b"A\r\n\r\n\r\nB\r\nC")


class AdditionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = open(ADDITIONS, encoding="latin-1").read()
        cls.text = strip_comments(cls.raw)

    def test_objects_exact(self):
        objs = re.findall(r"^Object\s+(\S+)", self.text, re.M)
        self.assertEqual(sorted(objs), sorted(ECM + QUADS + [LAUNCHER]))
        self.assertNotIn("Chem_GLAVehicleQuadCannon", self.text)

    def test_every_object_gets_laser(self):
        objs = blocks(self.raw, "Object")
        for name in ECM + QUADS:
            b = "\n".join(objs[name])
            self.assertIn("AddModule", b)
            self.assertIn("PointDefenseLaserUpdate ModuleTag_PrivAntiMissile", b)
            self.assertIn("WeaponTemplate        = PrivAntiMissileLaser", b)
            self.assertRegex(b, r"PrimaryTargetTypes\s*=\s*BALLISTIC_MISSILE SMALL_MISSILE")

    def test_weapons_exact(self):
        self.assertEqual(sorted(blocks(self.raw, "Weapon")),
                         sorted(["PrivAntiMissileLaser"] + [c for c, _p, _s in SCOURGE.values()]))

    def test_weapons_defined_before_use(self):
        # WeaponSet and WeaponTemplate look a weapon up while the file is being read
        for name in list(blocks(self.raw, "Weapon")):
            defined = re.search(rf"^Weapon\s+{name}\s*$", self.text, re.M).start()
            used = [m.start() for m in re.finditer(rf"=\s*(PRIMARY\s+)?{name}\s*$", self.text, re.M)]
            self.assertTrue(used, name)
            self.assertLess(defined, min(used), name)

    def test_laser_weapon(self):
        m = re.search(r"^Weapon\s+PrivAntiMissileLaser\s*$(.*?)^End", self.text, re.M | re.S)
        self.assertIsNotNone(m)
        # Missile armor takes 50% from LASER, so 200 gives 100 per hit:
        # Scourge rocket (100 hp) in 1 hit, Nurgle missile (300 hp) in 3, as the spec says.
        self.assertRegex(m.group(1), r"PrimaryDamage\s*=\s*200\.0")
        # LASERED deaths make Scourge rockets fire SCUDMissileToxinLasered (200 dmg) next to our unit.
        self.assertRegex(m.group(1), r"DeathType\s*=\s*EXPLODED")
        self.assertNotRegex(m.group(1), r"DeathType\s*=\s*LASERED")
        self.assertRegex(m.group(1), r"LaserName\s*=\s*AvengerPointDefenseLaserBeam")
        self.assertNotIn("LaserBoneName", self.text)

    def test_blocks_balanced(self):
        # 'Weapon = PRIMARY x' inside a WeaponSet is a field, 'Behavior = x' opens a module block
        openers = len(re.findall(r"^\s*(?:(?:Object|Weapon|AddModule|WeaponSet)\b(?!\s*=)|Behavior\s*=)",
                                 self.text, re.M))
        ends = len(re.findall(r"^\s*End\s*$", self.text, re.M))
        self.assertEqual(openers, ends)


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos INI archive not installed")
class AgainstChaosTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = open(ADDITIONS, encoding="latin-1").read()
        cls.ours_w, cls.ours_o = blocks(cls.raw, "Weapon"), blocks(cls.raw, "Object")
        chaos = chaos_ini_text()
        cls.chaos_w, cls.chaos_o = blocks(chaos, "Weapon"), blocks(chaos, "Object")

    def test_no_existing_weapon_redefined(self):
        # The engine creates an unused copy for a map.ini Weapon block whose name already exists: no effect.
        self.assertEqual([w for w in self.ours_w if w in self.chaos_w], [])

    def test_scourge_copies(self):
        for chaos_name, (ours, primary, secondary) in SCOURGE.items():
            want = [(k, {"PrimaryDamage": primary, "SecondaryDamage": secondary}.get(k, v))
                    for k, v in fields(self.chaos_w[chaos_name])]
            self.assertEqual(fields(self.ours_w[ours]), want, ours)

    def test_launcher_uses_copies(self):
        chaos_sets = weapon_sets(self.chaos_o[LAUNCHER])
        self.assertEqual(len(chaos_sets), 6)  # None, crate 1, crate 2, and the three car-bomb sets
        self.assertEqual(weapon_sets(self.ours_o[LAUNCHER]),
                         renamed(chaos_sets, {c: o for c, (o, _p, _s) in SCOURGE.items()}))
        # nothing else in the override: the first WeaponSet clears the inherited ones, so all of them are repeated
        self.assertEqual([t.strip() for t in self.ours_o[LAUNCHER] if t.strip()
                          and t.strip() not in ("WeaponSet", "End") and "=" not in t], [])


if __name__ == "__main__":
    unittest.main()

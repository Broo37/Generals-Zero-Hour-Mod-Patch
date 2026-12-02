import os
import tempfile
import unittest

from tests.paths import CHAOS_INI_GIB, HAVE_CHAOS_INI
from tools import bigfile
from tools import tooltip_marks
from tools import avenger_reach as ar

WEAPONS = ("Weapon AvengerAirLaserOne\n  AttackRange = 100.0\nEnd\n\n"
           "Weapon AvengerPointDefenseLaserOne\n  PrimaryDamage = 100.0\n  AttackRange         = 100.0 \n"
           "  DelayBetweenShots = 333\nEnd\n\n"
           "Weapon AvengerPointDefenseLaserOneX\n  AttackRange = 100.0\nEnd\n")
ONE = ("Weapon", "AvengerPointDefenseLaserOne", "AttackRange", "100.0", "180.0")


def avenger(scan, weapon="AvengerPointDefenseLaserOne", name="AmericaTankAvenger"):
    return (f"Object {name}\n  Draw = W3DModelDraw ModuleTag_01\n  End\n"
            f"  Behavior = PointDefenseLaserUpdate ModuleTag_Laser_One\n    WeaponTemplate = {weapon}\n"
            f"    PrimaryTargetTypes = BALLISTIC_MISSILE SMALL_MISSILE\n" + (f"    ScanRange = {scan}\n" if scan else "")
            + "  End\nEnd\n")


class SetFieldTests(unittest.TestCase):
    def test_attack_range_changed_spacing_kept(self):
        got = ar.set_field(WEAPONS, *ONE)
        self.assertEqual(got, WEAPONS.replace("AttackRange         = 100.0 ", "AttackRange         = 180.0 "))

    def test_comment_and_crlf_kept(self):
        text = "Object AvengerPointDefenseLaserDecal\r\n  ShadowSizeX = 196 ;x\r\nEnd\r\n"
        self.assertEqual(ar.set_field(text, "Object", "AvengerPointDefenseLaserDecal", "ShadowSizeX", "196", "360"),
                         "Object AvengerPointDefenseLaserDecal\r\n  ShadowSizeX = 360 ;x\r\nEnd\r\n")

    def test_neighbours_untouched(self):
        got = ar.set_field(WEAPONS, *ONE).split("\n\n")
        self.assertEqual((got[0], got[2]), tuple(WEAPONS.split("\n\n")[i] for i in (0, 2)))

    def test_header_case_ignored(self):
        text = WEAPONS.replace("Weapon AvengerPointDefenseLaserOne\n", "weapon avengerpointdefenselaserone\n")
        self.assertIn("= 180.0", ar.set_field(text, *ONE))

    def test_missing_block_raises(self):
        with self.assertRaisesRegex(ValueError, "AvengerPointDefenseLaserTwo"):
            ar.set_field(WEAPONS, "Weapon", "AvengerPointDefenseLaserTwo", "AttackRange", "100.0", "180.0")

    def test_missing_field_raises(self):
        with self.assertRaisesRegex(ValueError, "ScanRange"):
            ar.set_field(WEAPONS, "Weapon", "AvengerPointDefenseLaserOne", "ScanRange", "100.0", "180.0")

    def test_commented_field_does_not_count(self):
        text = "Weapon AvengerPointDefenseLaserOne\n;  AttackRange = 100.0\nEnd\n"
        with self.assertRaisesRegex(ValueError, "AttackRange"):
            ar.set_field(text, *ONE)

    def test_repeated_field_raises(self):
        text = WEAPONS.replace("  DelayBetweenShots", "  AttackRange = 100.0\n  DelayBetweenShots")
        with self.assertRaisesRegex(ValueError, "AttackRange"):
            ar.set_field(text, *ONE)

    def test_repeated_block_raises(self):
        with self.assertRaisesRegex(ValueError, "AvengerPointDefenseLaserOne"):
            ar.set_field(WEAPONS + "\n" + WEAPONS, *ONE)

    def test_other_old_value_raises(self):
        text = WEAPONS.replace("= 100.0 ", "= 120.0 ")
        with self.assertRaisesRegex(ValueError, "120"):
            ar.set_field(text, *ONE)


class ScanTests(unittest.TestCase):
    def test_scan_above_reach_ok(self):
        self.assertEqual(ar.scan_problems([avenger("200.0")]), [])
        self.assertEqual(ar.laser_modules([avenger("200.0")]), [("AmericaTankAvenger", 200.0)])

    def test_scan_too_short(self):
        got = ar.scan_problems([avenger("200.0"), avenger("150.0", "AvengerPointDefenseLaserTwo", "Lazr_Avenger")])
        self.assertEqual(len(got), 1)
        self.assertIn("Lazr_Avenger", got[0])

    def test_scan_missing(self):
        self.assertEqual(len(ar.scan_problems([avenger(None)])), 1)

    def test_other_weapon_ignored_and_none_found(self):
        got = ar.scan_problems([avenger("100.0", "PDLTowerWeapon")])
        self.assertEqual(got, ["no object uses the Avenger lasers"])


FAKE_WEAPON = ("Weapon AvengerPointDefenseLaserOne\r\n  AttackRange = 100.0\r\nEnd\r\n"
               "Weapon AvengerPointDefenseLaserTwo\r\n  AttackRange = 100.0\r\nEnd\r\n")
FAKE_SYSTEM = "Object AvengerPointDefenseLaserDecal\r\n  ShadowSizeX = 196\r\n  ShadowSizeY = 196\r\nEnd\r\n"
AVENGER_INI = "Data\\INI\\Object\\USA\\Vanilla\\Vehicles\\Avenger.ini"


class BuildTests(unittest.TestCase):
    def setUp(self):
        import build_avenger_reach
        self.bar = build_avenger_reach
        self.tmp = tempfile.TemporaryDirectory()
        self.chaos = os.path.join(self.tmp.name, "49")
        os.mkdir(self.chaos)
        self.out = os.path.join(self.tmp.name, "dist", "!!ChaosAvengerReach.gib")

    def tearDown(self):
        self.tmp.cleanup()

    def gib(self, name, weapon=FAKE_WEAPON, scan="200.0", **extra):
        files = {ar.WEAPON_INI: weapon.encode("latin-1"), ar.SYSTEM_INI: FAKE_SYSTEM.encode("latin-1"),
                 AVENGER_INI: avenger(scan).encode("latin-1"), "Data\\Generals.str": b"x"}
        files.update(extra)
        bigfile.write_big(os.path.join(self.chaos, name), files)
        return files

    def test_build_writes_both_files(self):
        files = self.gib("!Shw_ini.gib")
        sources = self.bar.build(self.chaos, self.out)
        self.assertEqual(sources, {ar.WEAPON_INI: "!Shw_ini.gib", ar.SYSTEM_INI: "!Shw_ini.gib"})
        names = [n for n, _o, _s in bigfile.read_entries(self.out)]
        self.assertEqual(sorted(names), sorted([ar.WEAPON_INI, ar.SYSTEM_INI]))
        want = ar.patch_files({p: files[p] for p in (ar.WEAPON_INI, ar.SYSTEM_INI)})
        for p in names:
            self.assertEqual(bigfile.read_file(self.out, p), want[p])

    def test_earlier_archive_wins(self):
        self.gib("!Shw_ini.gib")
        patch = FAKE_WEAPON.replace("Two\r\n", "Two\r\n  ; Chaos patch copy\r\n")
        bigfile.write_big(os.path.join(self.chaos, "!0Shwpatch.gib"), {ar.WEAPON_INI: patch.encode("latin-1")})
        sources = self.bar.build(self.chaos, self.out)
        self.assertEqual(sources[ar.WEAPON_INI], "!0Shwpatch.gib")
        self.assertIn(b"Chaos patch copy", bigfile.read_file(self.out, ar.WEAPON_INI))

    def test_failure_writes_nothing(self):
        self.gib("!Shw_ini.gib", weapon=FAKE_WEAPON.replace("100.0", "120.0", 1))
        with self.assertRaisesRegex(ValueError, "120"):
            self.bar.build(self.chaos, self.out)
        self.assertFalse(os.path.exists(self.out))

    def test_low_scan_range_writes_nothing(self):
        self.gib("!Shw_ini.gib", scan="150.0")
        with self.assertRaisesRegex(ValueError, "ScanRange"):
            self.bar.build(self.chaos, self.out)
        self.assertFalse(os.path.exists(self.out))

    def test_tooltip_marks_lookup_unchanged(self):
        self.gib("!Shw_ini.gib")
        self.assertEqual(os.path.basename(tooltip_marks.source_archive(self.chaos)), "!Shw_ini.gib")


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos archive not installed")
class ChaosTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = {p: bigfile.read_file(CHAOS_INI_GIB, p) for p in (ar.WEAPON_INI, ar.SYSTEM_INI)}
        cls.objects = [bigfile.read_file(CHAOS_INI_GIB, n).decode("latin-1")
                       for n, _o, _s in bigfile.read_entries(CHAOS_INI_GIB)
                       if n.lower().startswith("data\\ini\\object\\") and n.lower().endswith(".ini")]

    def test_chaos_four_lines_changed(self):
        out = ar.patch_files(self.raw)
        self.assertEqual(sorted(out), sorted(self.raw))
        for path, new_values in ((ar.WEAPON_INI, ["180.0", "180.0"]), (ar.SYSTEM_INI, ["360", "360"])):
            self.assertEqual(len(out[path]), len(self.raw[path]), path)
            old = self.raw[path].decode("latin-1").splitlines(keepends=True)
            new = out[path].decode("latin-1").splitlines(keepends=True)
            self.assertEqual(len(old), len(new))
            changed = [(a, b) for a, b in zip(old, new) if a != b]
            self.assertEqual([b.split("=")[1].split()[0] for _a, b in changed], new_values, path)

    def test_chaos_scan_ranges(self):
        self.assertEqual(ar.scan_problems(self.objects), [])
        self.assertEqual(len(ar.laser_modules(self.objects)), 6)       # 3 Avengers x 2 lasers


if __name__ == "__main__":
    unittest.main()

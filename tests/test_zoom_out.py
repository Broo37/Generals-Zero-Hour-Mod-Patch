import os
import tempfile
import unittest

from tests.paths import CHAOS_INI_GIB, HAVE_CHAOS_INI
from tools import bigfile
from tools import zoom_out as zo

GAMEDATA = ("GameData\r\n"
            "  CameraHeight = 232.0\r\n"
            "  MaxCameraHeight = 390.0\r\n"
            "  MinCameraHeight = 150.0\r\n"
            "  EnforceMaxCameraHeight = No      ; Obey max camera height while scrolling?\r\n"
            "End\r\n")


class SetMaxHeightTests(unittest.TestCase):
    def test_value_changed_rest_kept(self):
        self.assertEqual(zo.set_max_height(GAMEDATA, 450.0),
                         GAMEDATA.replace("MaxCameraHeight = 390.0", "MaxCameraHeight = 450.0"))

    def test_spacing_comment_kept(self):
        text = "GameData\n  MaxCameraHeight     =   390.0 ; was 310\nEnd\n"
        self.assertEqual(zo.set_max_height(text, 420.0),
                         "GameData\n  MaxCameraHeight     =   420.0 ; was 310\nEnd\n")

    def test_value_without_decimal(self):
        self.assertIn("MaxCameraHeight = 450.0\n", zo.set_max_height("MaxCameraHeight = 390\n", 450.0))

    def test_name_case_ignored(self):
        self.assertIn("= 450.0", zo.set_max_height("  maxcameraheight = 390.0\n", 450.0))

    def test_enforce_line_untouched(self):
        got = zo.set_max_height(GAMEDATA, 450.0).splitlines()
        self.assertEqual(got[4], GAMEDATA.splitlines()[4])

    def test_commented_line_does_not_count(self):
        with self.assertRaisesRegex(ValueError, "0 times"):
            zo.set_max_height("GameData\n;  MaxCameraHeight = 390.0\nEnd\n", 450.0)

    def test_commented_copy_beside_real_line_ignored(self):
        text = GAMEDATA.replace("  MinCameraHeight", "//  MaxCameraHeight = 310.0\r\n  MinCameraHeight")
        self.assertIn("MaxCameraHeight = 450.0", zo.set_max_height(text, 450.0))

    def test_missing_line_raises(self):
        with self.assertRaisesRegex(ValueError, "MaxCameraHeight"):
            zo.set_max_height(GAMEDATA.replace("  MaxCameraHeight = 390.0\r\n", ""), 450.0)

    def test_repeated_line_raises(self):
        with self.assertRaisesRegex(ValueError, "2 times"):
            zo.set_max_height(GAMEDATA + "  MaxCameraHeight = 390.0\r\n", 450.0)

    def test_other_old_value_raises(self):
        with self.assertRaisesRegex(ValueError, "400"):
            zo.set_max_height(GAMEDATA.replace("390.0", "400.0"), 450.0)

    def test_height_above_ceiling_raises(self):
        with self.assertRaisesRegex(ValueError, "at most 450"):
            zo.set_max_height(GAMEDATA, 500.0)

    def test_height_not_above_chaos_raises(self):
        for h in (390.0, 300.0):
            with self.assertRaisesRegex(ValueError, "above 390"):
                zo.set_max_height(GAMEDATA, h)


class BuildTests(unittest.TestCase):
    def setUp(self):
        import build_zoom_out
        self.bzo = build_zoom_out
        self.tmp = tempfile.TemporaryDirectory()
        self.chaos = os.path.join(self.tmp.name, "49")
        os.mkdir(self.chaos)
        self.out = os.path.join(self.tmp.name, "dist", "!!ChaosZoomOut.gib")

    def tearDown(self):
        self.tmp.cleanup()

    def gib(self, name, text=GAMEDATA):
        bigfile.write_big(os.path.join(self.chaos, name),
                          {zo.GAMEDATA_INI: text.encode("latin-1"), "Data\\INI\\Weapon.ini": b"x"})

    def test_build_writes_one_file(self):
        self.gib("!Shw_ini.gib")
        self.assertEqual(self.bzo.build(self.chaos, self.out), "!Shw_ini.gib")
        self.assertEqual([n for n, _o, _s in bigfile.read_entries(self.out)], [zo.GAMEDATA_INI])
        self.assertEqual(bigfile.read_file(self.out, zo.GAMEDATA_INI),
                         GAMEDATA.replace("= 390.0", "= 450.0").encode("latin-1"))

    def test_height_option(self):
        self.gib("!Shw_ini.gib")
        self.bzo.build(self.chaos, self.out, 420.0)
        self.assertIn(b"MaxCameraHeight = 420.0", bigfile.read_file(self.out, zo.GAMEDATA_INI))

    def test_earlier_archive_wins(self):
        self.gib("!Shw_ini.gib")
        self.gib("!0Shwpatch.gib", GAMEDATA.replace("End", "  ; Chaos patch copy\r\nEnd"))
        self.assertEqual(self.bzo.build(self.chaos, self.out), "!0Shwpatch.gib")
        self.assertIn(b"Chaos patch copy", bigfile.read_file(self.out, zo.GAMEDATA_INI))

    def test_failure_writes_nothing(self):
        self.gib("!Shw_ini.gib", GAMEDATA.replace("390.0", "400.0"))
        with self.assertRaisesRegex(ValueError, "400"):
            self.bzo.build(self.chaos, self.out)
        self.assertFalse(os.path.exists(self.out))

    def test_too_high_writes_nothing(self):
        self.gib("!Shw_ini.gib")
        with self.assertRaisesRegex(ValueError, "at most 450"):
            self.bzo.build(self.chaos, self.out, 500.0)
        self.assertFalse(os.path.exists(self.out))

    def test_output_sorts_before_chaos_archives(self):
        names = ["!0Shwpatch.gib", "!Shw_ini.gib", os.path.basename(self.out)]
        self.assertEqual(sorted(names, key=str.lower)[0], os.path.basename(self.out))


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos archive not installed")
class ChaosTests(unittest.TestCase):
    def test_chaos_one_line_changed(self):
        raw = bigfile.read_file(CHAOS_INI_GIB, zo.GAMEDATA_INI)
        out = zo.patch(raw)
        self.assertEqual(len(out), len(raw))
        old = raw.decode("latin-1").splitlines(keepends=True)
        new = out.decode("latin-1").splitlines(keepends=True)
        self.assertEqual(len(old), len(new))
        changed = [(a, b) for a, b in zip(old, new) if a != b]
        self.assertEqual(len(changed), 1)
        self.assertEqual(changed[0][0].replace("390.0", "450.0"), changed[0][1])
        self.assertEqual(changed[0][1].split("=")[0].strip(), "MaxCameraHeight")


if __name__ == "__main__":
    unittest.main()

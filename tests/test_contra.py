"""Contra Cameo Names: the Contra reader and Contra's own tooltip lines (2026-12-03 design)."""
import os
import tempfile
import unittest

from tests.paths import CONTRA_DIR, GAME_DIR, HAVE_CONTRA, HD_CAMEOS_GIB
from tools import bigfile
from tools import cameo_names as cn
from tools import contra

STR = 'CONTROLBAR:X\n"Text"\nEND\n'
TANK = "Object Tank\n  MaxHealth = 100\nEnd\n"


def _arch(path, files):
    bigfile.write_big(path, {k: v.encode("latin-1") for k, v in files.items()})


class ReaderTests(unittest.TestCase):
    """Archives in the game's order, Default INI first, Data\\INI only (2026-12-03 design, Reader)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.contra = os.path.join(tmp.name, "Contra")
        self.game = os.path.join(tmp.name, "Game")
        os.makedirs(self.contra)
        os.makedirs(self.game)
        _arch(os.path.join(self.game, "INIZH.big"), {"Data\\INI\\Object\\Tank.ini": TANK})
        _arch(os.path.join(self.contra, "!Str.gib"), {"Data\\Generals.str": STR})

    def reader(self, hd=None):
        return contra.Contra(self.contra, hd, self.game)

    def test_first_archive_by_lower_case_name_wins(self):
        _arch(os.path.join(self.contra, "!A.gib"),
              {"Data\\INI\\CommandButton.ini": "CommandButton X\n  TextLabel = FromA\nEnd\n"})
        _arch(os.path.join(self.contra, "!!b.gib"),
              {"Data\\INI\\CommandButton.ini": "CommandButton X\n  TextLabel = FromB\nEnd\n"})
        r = self.reader()
        self.assertEqual(cn._first(r.ini["CommandButton"], "X", "TextLabel"), "FromB")
        self.assertEqual(r.command_button_ini(), b"CommandButton X\n  TextLabel = FromB\nEnd\n")

    def test_default_parsed_before_main(self):
        _arch(os.path.join(self.contra, "!Ini.gib"),
              {"Data\\INI\\CommandButton.ini": "CommandButton X\n  TextLabel = B\nEnd\n",
               "Data\\INI\\Default\\CommandButton.ini": "CommandButton X\n  TextLabel = A\nEnd\n"})
        self.assertEqual(cn._first(self.reader().ini["CommandButton"], "X", "TextLabel"), "B")

    def test_map_and_language_ini_ignored(self):
        _arch(os.path.join(self.contra, "!!Patch.gib"),
              {"Maps\\GC_X\\map.ini": "Object Tank\n  MaxSimultaneousOfType = 1\nEnd\n",
               "Data\\English\\Language.ini": "Language\n  UnicodeFontName = Arial\nEnd\n"})
        r = self.reader()
        self.assertEqual(cn._first(r.ini["Object"], "Tank", "MaxHealth"), "100")
        self.assertNotIn("Language", r.ini)

    def test_hd_gib_wins_mapped_images(self):
        path = "Data\\INI\\MappedImages\\TextureSize_512\\SAUserInterface512.INI"
        _arch(os.path.join(self.contra, "!!ContraXBeta2_Patch1.gib"),
              {path: "MappedImage SAChinook\n  Coords = Left:1 Top:1 Right:61 Bottom:49\nEnd\n"})
        hd = os.path.join(self.contra, "..", "!!ContraXBeta2_CameosHD.gib")
        _arch(hd, {path: "MappedImage SAChinook\n  Coords = Left:367 Top:393 Right:487 Bottom:489\nEnd\n"})
        self.assertEqual(cn._first(self.reader(hd).ini["MappedImage"], "SAChinook", "Coords"),
                         "Left:367 Top:393 Right:487 Bottom:489")

    def test_ini_archives_order(self):
        for name in ("!ContraXBeta2_INI.gib", "!!ContraXBeta2_Patch1.gib"):
            _arch(os.path.join(self.contra, name), {})
        hd = os.path.join(self.game, "!!ContraXBeta2_CameosHD.gib")
        _arch(hd, {})
        got = [os.path.basename(p) for p in contra.ini_archives(self.contra, hd, self.game)]
        self.assertEqual(got, ["!!ContraXBeta2_CameosHD.gib", "!!ContraXBeta2_Patch1.gib",
                               "!ContraXBeta2_INI.gib", "!Str.gib", "INIZH.big"])

    def test_ini_load_order_default_first(self):
        keys = ["data\\ini\\weapon.ini", "data\\ini\\commandbutton.ini", "data\\ini\\default\\weapon.ini",
                "data\\ini\\default\\commandbutton.ini"]
        self.assertEqual(contra.ini_load_order(keys),
                         ["data\\ini\\default\\commandbutton.ini", "data\\ini\\default\\weapon.ini",
                          "data\\ini\\commandbutton.ini", "data\\ini\\weapon.ini"])


@unittest.skipUnless(HAVE_CONTRA, "Contra X Beta 2 Patch 1 + HD Cameos not installed")
class ContraInstalledTests(unittest.TestCase):
    """The installed Contra X 10.0.2 Beta 2 Patch 1: stops when Contra changes what the add-on relies on."""

    @classmethod
    def setUpClass(cls):
        cls.contra = contra.Contra(CONTRA_DIR, HD_CAMEOS_GIB, GAME_DIR)

    def test_challenge_map_ini_not_read(self):           # Maps\GC_NukeGeneral\map.ini makes it a one-line stub
        self.assertGreater(len(cn._fields(self.contra.ini["CommandSet"]["nuke_chinadozercommandset"]["lines"])), 1)
        self.assertTrue(cn._first(self.contra.ini["Object"], "Boss_ChinaNuclearMissileLauncher", "EnergyProduction")
                        .startswith("-10"))

    def test_hd_picture_is_120_by_96(self):
        md = dict(cn._fields(self.contra.ini["MappedImage"]["sachinook"]["lines"]))
        self.assertEqual(self.contra.picture(md).size, (120, 96))

    def test_contra_text(self):
        self.assertIn("Countdown Timer: 5:45", self.contra.strings["controlbar:tooltipa10strike"])

    def test_select_all_entries(self):
        got = {e.button: e for e in cn.collect(self.contra)[0]}
        aurora, powers = got["AirF_SelectAurorasFromShortcut"], got["AirF_SelectSpecialPowersFromShortcut"]
        self.assertEqual(aurora.kind, "Aircraft")
        self.assertIsNotNone(aurora.hit)
        self.assertEqual((powers.name, powers.kind, powers.hit), ("Special Powers", "", None))


if __name__ == "__main__":
    unittest.main()

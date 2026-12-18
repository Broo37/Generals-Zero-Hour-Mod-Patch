import re
import tempfile
import unittest

from tests.paths import CRAZY_DIR, HAVE_CRAZY
from tools import crazy_mod as cm

NEED = "Crazy Mod sources not found"


def code_lines(text):
    return [l for l in (re.split(r";|//", x, maxsplit=1)[0].strip() for x in text.splitlines()) if l]


class CrazyReaderTest(unittest.TestCase):
    def test_missing_archive(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(cm.CrazyMismatch) as e:
                cm.Crazy(d)
        self.assertIn("00CrazyMod55.big", str(e.exception))


@unittest.skipUnless(HAVE_CRAZY, NEED)
class CrazyArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.crazy = cm.Crazy(CRAZY_DIR)

    def test_patch_wins(self):
        self.assertTrue(self.crazy.files["data\\ini\\weapon.ini"][0].endswith("00CrazyMod55.big"))

    def test_blocks_of_the_two_tanks(self):
        for name in ("chinatankubergattling", "tank_chinatankubergattling"):
            b = self.crazy.blocks[("object", name)]
            self.assertTrue(b.text.startswith("Object "), b.text[:40])
            self.assertEqual(code_lines(b.text)[-1].lower(), "end")

    def test_nested_blocks_stay_inside(self):
        kinds = {k for k, _ in self.crazy.blocks}
        self.assertFalse(kinds & {"draw", "behavior", "weaponset", "body", "conditionstate"}, kinds)
        text = self.crazy.blocks[("weapon", "ubergattlingtankgun")].text
        self.assertRegex(text, r"AttackRange\s*=\s*200")

    def test_strings(self):
        self.assertEqual(self.crazy.strings["object:leadbeam"], "Lead Beam")

    def test_read(self):
        self.assertTrue(self.crazy.read("Art\\W3D\\NVLeadBeam.w3d")[:4])


if __name__ == "__main__":
    unittest.main()

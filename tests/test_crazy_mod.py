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


_CHAOS = []


def chaos():
    """One Chaos reader for the whole module (it takes a while to read)."""
    if not _CHAOS:
        import os
        from tests.paths import CHAOS_INI_GIB, GAME_DIR
        from tools import cameo_names as cn
        _CHAOS.append(cn.Chaos(os.path.dirname(CHAOS_INI_GIB), GAME_DIR))
    return _CHAOS[0]


class FakeCrazy:
    """A Crazy stand-in built from INI text."""

    def __init__(self, text):
        self.blocks = {(b.kind.lower(), b.name.lower()): b for b in cm.split_blocks(text)}


@unittest.skipUnless(HAVE_CRAZY, NEED)
class ClosureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.crazy = cm.Crazy(CRAZY_DIR)
        cls.chaos = chaos()
        cls.blocks = cm.closure(cls.crazy, cls.chaos)
        cls.names = {b.name.lower() for b in cls.blocks}

    def test_roots_and_their_weapons(self):
        for n in ("chinatankubergattling", "tank_chinatankubergattling", "ubergattlingtankgun",
                  "tank_ubergattlingtankgun", "leadbeamlocomotor", "weaponfx_leadbeamgun", "ocl_chinaleadbeamfire",
                  "leadbeamfireloop"):
            self.assertIn(n, self.names)

    def test_chaos_names_not_copied(self):
        have = cm.chaos_names(self.chaos)
        self.assertEqual([b.name for b in self.blocks if b.name.lower() in have.get(b.kind.lower(), ())], [])

    def test_order(self):
        idx = [cm.ORDER.index(b.kind.lower()) for b in self.blocks]
        self.assertEqual(idx, sorted(idx))

    def test_closure_is_closed(self):
        self.assertEqual(cm.missing_refs(self.crazy, self.chaos, self.blocks), [])
        again = cm.closure(self.crazy, self.chaos, [b.name for b in self.blocks if b.kind.lower() == "object"])
        self.assertEqual({b.name.lower() for b in again} - self.names, set())

    def test_unknown_reference_stops(self):
        fake = FakeCrazy("Object PrivFakeTank\r\n  WeaponSet\r\n    Weapon = PRIMARY NoSuchGun\r\n  End\r\nEnd\r\n")
        self.assertIn("weapon nosuchgun (from PrivFakeTank)", cm.missing_refs(fake, self.chaos, list(fake.blocks.values())))
        with self.assertRaises(cm.CrazyMismatch) as e:
            cm.closure(fake, self.chaos, ["PrivFakeTank"])
        self.assertIn("nosuchgun", str(e.exception))

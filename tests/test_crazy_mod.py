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


@unittest.skipUnless(HAVE_CRAZY, NEED)
class ToughenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = cm.closure(cm.Crazy(CRAZY_DIR), chaos())
        cls.new = cm.toughen(cls.old)
        cls.by = {b.name.lower(): b for b in cls.new}

    def root_weapons(self, root):
        return {w.lower() for w in re.findall(r"^\s*Weapon\s*=\s*\S+\s+(\S+)", self.by[root.lower()].text, re.M)
                if w.upper() != "NONE"}

    def test_ranges_290(self):
        for root in cm.ROOTS:
            ws = self.root_weapons(root)
            self.assertTrue(ws)
            for w in ws:
                if w in self.by:
                    self.assertRegex(self.by[w].text, r"(?m)^\s*AttackRange\s*=\s*290\.0\b")

    def test_vision_290(self):
        for root in cm.ROOTS:
            self.assertRegex(self.by[root.lower()].text, r"(?m)^\s*VisionRange\s*=\s*290\b")

    def test_nothing_else_changes(self):
        for a, b in zip(self.old, self.new):
            changed = [(x, y) for x, y in zip(a.text.splitlines(), b.text.splitlines()) if x != y]
            self.assertEqual(len(a.text.splitlines()), len(b.text.splitlines()))
            for x, y in changed:
                self.assertRegex(x, r"^\s*(AttackRange|VisionRange)\s*=")
                self.assertRegex(y, r"^\s*(AttackRange\s*=\s*290\.0|VisionRange\s*=\s*290)\b")

    def test_wrong_old_value_stops(self):
        blocks = [b._replace(text=b.text.replace("200.0", "210.0")) if b.name.lower() == "ubergattlingtankgun"
                  else b for b in self.old]
        with self.assertRaises(cm.CrazyMismatch):
            cm.toughen(blocks)

    def test_object_ini_parses(self):
        from tools import cameo_names as cn
        text = cm.object_ini(self.new).decode("latin-1")
        ini = cn.parse_ini([text])
        self.assertIn("chinatankubergattling", ini["Object"])
        self.assertIn("tank_chinatankubergattling", ini["Object"])
        self.assertIn("ubergattlingtankgun", ini["Weapon"])
        self.assertLess(text.index("Weapon UberGattlingTankGun"), text.index("Object ChinaTankUberGattling"))
        self.assertTrue(text.startswith("; Crazy super tanks"))


@unittest.skipUnless(HAVE_CRAZY, NEED)
class UnlimitTest(unittest.TestCase):
    """The user, 2026-12-18: "make the gattling lord and lead beam has no max" (Crazy: MaxSimultaneousOfType = 1)."""

    @classmethod
    def setUpClass(cls):
        cls.old = cm.closure(cm.Crazy(CRAZY_DIR), chaos())
        cls.new = cm.unlimit(cls.old)
        cls.by = {b.name.lower(): b for b in cls.new}

    def test_no_limit_left(self):
        for root in cm.ROOTS:
            text = self.by[root.lower()].text
            self.assertNotIn("maxsimultaneousoftype", " ".join(code_lines(text)).lower(), root)
            self.assertRegex(text, r"(?m)^; \(Crazy super tanks: no build limit\) +MaxSimultaneousOfType = 1\b", root)

    def test_only_the_limit_lines_change(self):
        changed = []
        for a, b in zip(self.old, self.new):
            self.assertEqual(len(a.text.splitlines()), len(b.text.splitlines()))
            changed += [x for x, y in zip(a.text.splitlines(), b.text.splitlines()) if x != y]
        self.assertEqual(len(changed), len(cm.ROOTS))
        for x in changed:
            self.assertRegex(x, r"^\s*MaxSimultaneousOfType\s*=\s*1\b")

    def test_wrong_old_value_stops(self):
        for old, new in (("MaxSimultaneousOfType = 1", "MaxSimultaneousOfType = 2"),   # Crazy changed its limit
                         ("MaxSimultaneousOfType = 1", "; gone")):                     # or dropped it
            blocks = [b._replace(text=b.text.replace(old, new)) if b.name.lower() == "chinatankubergattling" else b
                      for b in self.old]
            with self.assertRaises(cm.CrazyMismatch):
                cm.unlimit(blocks)


@unittest.skipUnless(HAVE_CRAZY, NEED)
class UnheroTest(unittest.TestCase):
    """The user, 2026-12-18: "remove the hero tag and keep no limit": KindOf HERO draws a minimap crosshair on every
    one of the player's heroes (W3DRadar::drawIcons), with no limit that would be one per tank."""

    @classmethod
    def setUpClass(cls):
        cls.old = cm.closure(cm.Crazy(CRAZY_DIR), chaos())
        cls.new = cm.unhero(cls.old)
        cls.by = {b.name.lower(): b for b in cls.new}

    def kindof(self, block):
        lines = [l for l in code_lines(block.text) if re.match(r"(?i)KindOf\s*=", l)]
        self.assertEqual(len(lines), 1, block.name)
        return lines[0].split("=", 1)[1].split()

    def test_no_hero_tag(self):
        for root in cm.ROOTS:
            kinds = self.kindof(self.by[root.lower()])
            self.assertNotIn("HERO", kinds, root)
            self.assertIn("VEHICLE", kinds, root)

    def test_only_hero_leaves(self):
        changed = []
        for a, b in zip(self.old, self.new):
            self.assertEqual(len(a.text.splitlines()), len(b.text.splitlines()))
            changed += [(x, y) for x, y in zip(a.text.splitlines(), b.text.splitlines()) if x != y]
        self.assertEqual(len(changed), len(cm.ROOTS))
        for x, y in changed:
            self.assertEqual(x.split(), y.split() + ["HERO"])        # HERO was the last tag; nothing else moves

    def test_missing_or_double_hero_stops(self):
        for new in ("MP_COUNT_FOR_VICTORY", "MP_COUNT_FOR_VICTORY HERO HERO"):
            blocks = [b._replace(text=b.text.replace("MP_COUNT_FOR_VICTORY HERO", new))
                      if b.name.lower() == "chinatankubergattling" else b for b in self.old]
            with self.assertRaises(cm.CrazyMismatch):
                cm.unhero(blocks)


@unittest.skipUnless(HAVE_CRAZY, NEED)
class AssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.crazy = cm.Crazy(CRAZY_DIR)
        cls.have = cm.game_paths(chaos())
        cls.blocks = cm.closure(cls.crazy, chaos())
        cls.files = cm.assets(cls.crazy, cls.blocks, cls.have,
                              pictures=[cls.crazy.blocks[("mappedimage", "leadbeam")]])
        cls.lower = {p.lower() for p in cls.files}

    def test_models_shipped(self):
        for m in ("nvleadbeam", "nvleadbeam_d", "nvgattlrd", "nvgattlrd_d"):
            self.assertIn(f"art\\w3d\\{m}.w3d", self.lower)

    def test_assets_follow_models_inside_w3d(self):
        have_base = {p.rsplit("\\", 1)[-1] for p in self.have}
        ours = {p.rsplit("\\", 1)[-1] for p in self.lower}
        for p in self.lower:
            if not p.endswith(".w3d"):
                continue
            for name in cm.w3d_names(self.files[next(k for k in self.files if k.lower() == p)]):
                stem = name.split(".")[0]
                if name.endswith((".tga", ".dds")):
                    alts = {name, stem + ".tga", stem + ".dds"}
                    self.assertTrue(alts & (have_base | ours), f"{p} needs {name}")
                elif stem + ".w3d" in {k.rsplit('\\', 1)[-1] for k in self.crazy.files}:
                    self.assertTrue({stem + ".w3d"} & (have_base | ours), f"{p} needs {stem}.w3d")

    def test_sounds_shipped(self):
        for n in (1, 2, 3):          # LeadBeamFireLoop plays leadbeam1-3 (Crazy's leadbeamfireloop.wav is unused)
            self.assertIn(f"data\\audio\\sounds\\leadbeam{n}.wav", self.lower)

    def test_game_files_not_shipped(self):
        have_base = {p.rsplit("\\", 1)[-1] for p in self.have}
        self.assertEqual([p for p in self.lower if p.rsplit("\\", 1)[-1] in have_base], [])

    def test_cameo_sheet(self):
        self.assertIn("art\\textures\\leadbeam.tga", self.lower)

    def test_missing_file_stops(self):
        fake = cm.Block("Object", "PrivFake", "Object PrivFake\r\n  Model = NoSuchModelXYZ\r\nEnd\r\n")
        self.assertEqual(cm.assets(self.crazy, [fake], self.have), {})   # not a Crazy name: not ours to ship
        bad = cm.Block("AudioEvent", "PrivSnd", "AudioEvent PrivSnd\r\n  Sounds = nosuchwavxyz\r\nEnd\r\n")
        with self.assertRaises(cm.CrazyMismatch):
            cm.assets(self.crazy, [bad], self.have)

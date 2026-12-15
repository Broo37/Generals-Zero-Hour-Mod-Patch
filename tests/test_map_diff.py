"""tools/map_diff.py: what changed between two maps, section by section (the udr diff, 2026-12-15)."""
import os
import unittest

from tools import map_diff, mapcopy, mapfile

DATA = os.path.join(os.path.expanduser("~"), "Documents", "Command and Conquer Generals Zero Hour Data")
MAPS = os.path.join(DATA, "Maps")
MD = os.path.join(DATA, "Maps_backup_2026-12-15_md_pack")
HAVE_MAPS = os.path.isdir(os.path.join(MAPS, "China01 Chaos Tank")) and os.path.isdir(os.path.join(MD, "MD_CHI01"))


def load_buf(maps, name):
    with open(os.path.join(maps, name, name + ".map"), "rb") as f:
        return mapfile.decompress_map(f.read())


def dump_folder(maps, name):
    return map_diff.dump(load_buf(maps, name), mapcopy.read_map_ini(os.path.join(maps, name)))

A = {"sides": {"Player": ["faction=FactionChinaChooseAGeneral", "human=True"]},
     "scripts": {"Player: Intro": ["flags x", "THEN A()"], "Player: Gone": ["flags x"]}}
B = {"sides": {"Player": ["faction=FactionChinaTankGeneral", "human=True"]},
     "scripts": {"Player: Intro": ["flags x", "THEN A()", "THEN B()"], "Player: TechSetup C": ["flags x"]}}


class CompareTest(unittest.TestCase):
    def test_added_removed_changed(self):
        c = map_diff.compare(A, B)
        self.assertEqual(c["scripts"].added, ["Player: TechSetup C"])
        self.assertEqual(c["scripts"].removed, ["Player: Gone"])
        self.assertEqual(list(c["scripts"].changed), ["Player: Intro"])
        self.assertEqual(list(c["sides"].changed), ["Player"])
        self.assertEqual(set(c), set(map_diff.SECTIONS))  # every section present, empty ones too

    def test_same_dump_has_no_changes(self):
        c = map_diff.compare(B, B)
        self.assertFalse(any(x.added or x.removed or x.changed for x in c.values()))


class ReportTest(unittest.TestCase):
    def test_report_shows_only_changed_lines(self):
        r = map_diff.report(map_diff.compare(A, B), "MD_CHI01", "China01 Chaos Tank")
        self.assertIn("# China01 Chaos Tank vs MD_CHI01", r)
        self.assertIn("FactionChinaChooseAGeneral", r)
        self.assertIn("FactionChinaTankGeneral", r)
        self.assertIn("THEN B()", r)
        self.assertNotIn("THEN A()", r)  # an unchanged line of a changed script is not repeated
        self.assertIn("TechSetup C", r.split("##")[0])  # the summary names the added scripts

    def test_report_keeps_odd_characters(self):  # Review Focus 4
        odd = {"scripts": {"P: !fuck em ! | *x* #1 é": ["flags"]}, "map_ini": {"map.ini": ["; café | *"]}}
        r = map_diff.report(map_diff.compare({}, odd), "a", "b")
        self.assertIn("!fuck em ! | *x* #1 é", r)
        self.assertIn("; café | *", r)

    def test_changed_lines_starting_with_dashes_stay(self):  # only the ---/+++ header and @@ lines are dropped
        c = map_diff.compare({"map_ini": {"map.ini": ["--x", "keep"]}}, {"map_ini": {"map.ini": ["++y", "keep"]}})
        r = map_diff.report(c, "a", "b")
        self.assertIn("---x", r)
        self.assertIn("+++y", r)



@unittest.skipUnless(HAVE_MAPS, "udr's China01 or the MD_ backup not in the user's folders")
class DumpTest(unittest.TestCase):
    def test_map_against_itself_is_empty(self):
        d = dump_folder(MAPS, "China01 Chaos Tank")
        self.assertEqual(set(d), set(map_diff.SECTIONS))
        c = map_diff.compare(d, d)
        self.assertFalse(any(x.added or x.removed or x.changed for x in c.values()))

    def test_china01_against_its_base(self):
        c = map_diff.compare(dump_folder(MD, "MD_CHI01"), dump_folder(MAPS, "China01 Chaos Tank"))
        self.assertEqual(c["scripts"].added, ["(neutral): MapInit/TechSetup C"])
        self.assertEqual(c["scripts"].removed, [])
        old, new = c["sides"].changed["Player"]
        self.assertIn("faction=FactionChinaChooseAGeneral", old)
        self.assertIn("faction=FactionChinaTankGeneral", new)

    def test_every_script_gets_a_key(self):  # Review Focus 1
        buf = load_buf(MAPS, "GLA12 Chaos Stealth Ver2")
        self.assertEqual(len(map_diff.dump(buf, None)["scripts"]), len(mapfile.iter_scripts(buf)))

    def test_no_map_ini_is_an_empty_section(self):  # Review Focus 2
        self.assertEqual(dump_folder(MD, "MD_CHI05 Reborn")["map_ini"], {})
        c = map_diff.compare(dump_folder(MD, "MD_CHI05 Reborn"), dump_folder(MD, "MD_CHI05"))
        self.assertEqual(c["map_ini"].added, ["map.ini"])


if __name__ == "__main__":
    unittest.main()

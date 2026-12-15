"""tools/map_diff.py: what changed between two maps, section by section (the udr diff, 2026-12-15)."""
import unittest

from tools import map_diff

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


if __name__ == "__main__":
    unittest.main()

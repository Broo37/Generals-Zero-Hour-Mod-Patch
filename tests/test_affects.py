"""Cameo Names upgrade Affects line (docs/superpowers/specs/2026-12-17-cameo-names-affects-line-design.md)."""
import unittest

from tools import affects


class AffectsLineTests(unittest.TestCase):
    """The line: names A to Z when the whole line fits (cn.TIP_LINE_MAX, 58), else counts by kind (user pick B)."""

    def test_empty(self):
        self.assertEqual(affects.affects_line({}), "")

    def test_names_a_to_z(self):
        self.assertEqual(affects.affects_line({"Supply Center": "building", "Oil Derrick": "building"}),
                         "Affects: Oil Derrick, Supply Center")

    def test_boundary(self):                      # "Affects: " is 9 characters
        self.assertEqual(affects.affects_line({"x" * 49: "vehicle"}), "Affects: " + "x" * 49)     # 58: names
        self.assertEqual(affects.affects_line({"x" * 50: "vehicle"}), "Affects: 1 vehicle")       # 59: count

    def test_counts(self):
        names = {"Alpha Tank Destroyer": "vehicle", "Bravo Heavy Tank": "vehicle", "Charlie Gunship": "aircraft",
                 "Delta Rifleman": "soldier", "Echo Gun Tower": "building"}
        self.assertEqual(affects.affects_line(names), "Affects: 2 vehicles, 1 aircraft, 1 soldier, 1 building")

    def test_plurals(self):
        names = {f"Plane Number {i:02d}": "aircraft" for i in range(3)}
        names.update({f"Thing Number {i:02d}": "other" for i in range(2)})
        self.assertEqual(affects.affects_line(names), "Affects: 3 aircraft, 2 others")


if __name__ == "__main__":
    unittest.main()

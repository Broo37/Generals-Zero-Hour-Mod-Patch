import glob
import os
import unittest

from tools import layers
from tools import vanguard_mod

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs", "layers.md")


class Rules(unittest.TestCase):
    def test_homes_are_known(self):
        self.assertEqual(layers.bad_homes(), [])

    def test_switch_keys_skips_comments_and_short_lines(self):
        text = "# x\n\nAimCircles 0 1\nOnlyTwo 0\nskip A B\nskip A B C D\n# a b\n"
        self.assertEqual(layers.switch_keys(text), ["AimCircles"])

    def test_unsorted_ignores_case(self):
        homes = {"chaos zoom out": ("base", "")}
        self.assertEqual(layers.unsorted(["Chaos Zoom Out"], homes), [])
        self.assertEqual(layers.unsorted(["Chaos Zoom Out", "New Thing"], homes), ["New Thing"])

    def test_main_root_of_a_worktree(self):
        main = os.path.join("D:\\", "p", "game")
        self.assertEqual(layers.main_root(os.path.join(main, ".claude", "worktrees", "x")), main)
        self.assertEqual(layers.main_root(main), main)


class NothingUnsorted(unittest.TestCase):
    def test_every_switch_has_a_home(self):
        path = layers.switches_file(ROOT)
        if not os.path.isfile(path):
            self.skipTest("switches.txt is not on this machine")
        with open(path, encoding="utf-8") as f:
            keys = layers.switch_keys(f.read())
        self.assertGreater(len(keys), 100)
        self.assertEqual(layers.unsorted(keys, layers.SWITCHES), [], "add a line to tools/layers.py SWITCHES")

    def test_every_builder_has_a_home(self):
        found = [os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "build_*.py"))
                 if os.path.basename(p) != "build_layers.py"]    # the printer of this page itself
        self.assertEqual(layers.unsorted(found, layers.BUILDERS), [], "add a line to tools/layers.py BUILDERS")

    def test_every_addon_has_a_home(self):
        self.assertEqual(layers.unsorted(vanguard_mod.ADDON_NOTES, layers.ADDONS), [],
                         "add a line to tools/layers.py ADDONS")

    def test_no_home_for_a_builder_that_is_gone(self):
        gone = [name for name in layers.BUILDERS if not os.path.isfile(os.path.join(ROOT, name))]
        self.assertEqual(gone, [])


class Page(unittest.TestCase):
    def test_page_is_current(self):
        with open(PAGE, encoding="utf-8", newline="") as f:
            have = f.read().replace("\r\n", "\n").split("\n")
        want = layers.page().split("\n")
        for n, (a, b) in enumerate(zip(have, want), 1):
            self.assertEqual(a, b, "docs/layers.md line %d differs: run python build_layers.py" % n)
        self.assertEqual(len(have), len(want), "docs/layers.md: run python build_layers.py")

    def test_page_counts_add_up(self):
        rows = sum(len(getattr(layers, table)) for _, table in layers.TABLES)
        self.assertEqual(sum(layers.counts().values()), rows)
        self.assertEqual(layers.page().count("\n| ") - rows, len(layers.HOMES) + len(layers.ENGINE_SPOTS)
                         + len(layers.TABLES) + 2)


if __name__ == "__main__":
    unittest.main()

import collections
import os
import re
import tempfile
import unittest

from tests.paths import CHAOS_INI_GIB, HAVE_CHAOS_INI
from tools import bigfile
from tools import tooltip_marks as tm


class MarkTests(unittest.TestCase):
    def test_line_after_break(self):
        self.assertEqual(tm.mark(r'"Light Tank.\n \n Strong vs. Vehicles \n Weak vs. Infantry, Aircraft"'),
                         r'"Light Tank.\n \n + STRONG vs. Vehicles \n - WEAK vs. Infantry, Aircraft"')

    def test_start_of_string(self):
        self.assertEqual(tm.mark(r'"Strong vs. Structures \n \n Countdown Timer: 4:00"'),
                         r'"+ STRONG vs. Structures \n \n Countdown Timer: 4:00"')

    def test_spacing_kept_stray_quote_dropped(self):   # a stray quote ends the string in the engine: drop it
        self.assertEqual(tm.mark(r'"A\n  Strong vs. B \n\nWeak vs. C \n "Strong vs. D"'),
                         r'"A\n  + STRONG vs. B \n\n- WEAK vs. C \n + STRONG vs. D"')

    def test_missing_dot_added(self):
        self.assertEqual(tm.mark(r'"A\n Strong vs Tanks\n Weak vs Infantry, Aircraft"'),
                         r'"A\n + STRONG vs. Tanks\n - WEAK vs. Infantry, Aircraft"')

    def test_other_text_untouched(self):
        for s in (r'"A\n Effective against Infantry."', r'"A\n effective against both"', 'CONTROLBAR:StrongVs\n',
                  r'"Very Strong vs. tanks"', r'"A\n Weakness vs. none"'):
            self.assertEqual(tm.mark(s), s)

    def test_marking_twice_changes_nothing(self):
        once = tm.mark(r'"A\n Strong vs. B \n Weak vs C"')
        self.assertEqual(tm.mark(once), once)

    def test_leftovers(self):
        self.assertEqual(tm.leftovers(tm.mark(r'"A \n Strong vs. B \n Weak vs C"')), [])
        found = tm.leftovers(r'"Very Strong vs. tanks \n weak VS planes \n Weak versus ships"')
        self.assertEqual(len(found), 3)
        self.assertIn("Very Strong vs.", found[0])
        self.assertIn("weak VS", found[1])
        self.assertIn("Weak versus", found[2])

    def test_build_files(self):
        files, counts = tm.build_files(b'L\n"A \\n Strong vs. B \\n Weak vs C \xe9"\nEND\n')
        self.assertEqual(files, {"Data\\Generals.str": b'L\n"A \\n + STRONG vs. B \\n - WEAK vs. C \xe9"\nEND\n'})
        self.assertEqual(counts, {"Strong": 1, "Weak": 1})

    def test_build_files_refuses(self):
        with self.assertRaises(ValueError):
            tm.build_files(b'"Very Strong vs. tanks \\n Strong vs. B \\n Weak vs. C"')
        with self.assertRaises(ValueError):
            tm.build_files(b'"nothing to mark"')


    # Contra writes some Strong/Weak inside a sentence ("Armed with lasers. Strong vs. vehicles and infantry."): a
    # reader that asks (Contra, inline_ok) leaves those unmarked; a line start the marks miss still stops the build
    def test_inline_ok_allows_sentence_strong(self):
        raw = b'X\n"Armed with lasers. Strong vs. vehicles."\nEND\nY\n"Tank. \\n Strong vs. B"\nEND\n'
        with self.assertRaises(ValueError):
            tm.build_files(raw)
        files, counts = tm.build_files(raw, inline_ok=True)
        self.assertEqual(files["Data\\Generals.str"],
                         b'X\n"Armed with lasers. Strong vs. vehicles."\nEND\nY\n"Tank. \\n + STRONG vs. B"\nEND\n')
        self.assertEqual(counts, {"Strong": 1, "Weak": 0})

    def test_inline_ok_still_raises_on_line_start_variant(self):
        with self.assertRaises(ValueError):
            tm.build_files(b'"A \\n Strong versus X \\n Strong vs. B"', inline_ok=True)


class SourceArchiveTests(unittest.TestCase):
    def _arcs(self, d, names_with_str, others=()):
        for n in names_with_str:
            bigfile.write_big(os.path.join(d, n), {"Data\\Generals.str": b"x"})
        for n in others:
            bigfile.write_big(os.path.join(d, n), {"Art\\a.tga": b"x"})

    def test_first_in_load_order_wins(self):
        with tempfile.TemporaryDirectory() as d:
            self._arcs(d, ("!Shw_ini.gib", "!0Shwpatch.gib"), ("!ChaosArt.gib",))
            self.assertEqual(os.path.basename(tm.source_archive(d)), "!0Shwpatch.gib")

    def test_load_order_is_lower_case(self):   # FileSystem.cpp toPathKeyChar: "_" sorts before letters
        with tempfile.TemporaryDirectory() as d:
            self._arcs(d, ("!ShwPatch.gib", "!Shw_ini.gib"))
            self.assertEqual(os.path.basename(tm.source_archive(d)), "!Shw_ini.gib")

    def test_none_raises(self):
        with tempfile.TemporaryDirectory() as d:
            self._arcs(d, (), ("!ChaosArt.gib",))
            with self.assertRaises(FileNotFoundError):
                tm.source_archive(d)

    @unittest.skipUnless(HAVE_CHAOS_INI, "Chaos archive not installed")
    def test_chaos_v49(self):
        self.assertEqual(os.path.basename(tm.source_archive(os.path.dirname(CHAOS_INI_GIB))), "!Shw_ini.gib")


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos archive not installed")
class ChaosMarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orig = bigfile.read_file(CHAOS_INI_GIB, "Data\\Generals.str").decode("latin-1")
        cls.marked = tm.mark(cls.orig)

    def test_counts(self):   # tripwire: Chaos v49 as installed 2026-10-30
        self.assertEqual((self.orig.count("Strong vs"), self.orig.count("Weak vs")), (391, 366))
        self.assertEqual((self.marked.count(tm.STRONG), self.marked.count(tm.WEAK)), (391, 366))
        self.assertEqual(len(self.marked) - len(self.orig), 1528)   # 1529 for the marks, -1 for the RPD stray quote

    def test_nothing_left_unmarked(self):
        self.assertEqual(tm.leftovers(self.marked), [])

    RPD_STRAY = r'Structures.\n\n "Strong vs. Infantry'   # Chaos's only stray quote before a Strong/Weak line

    def test_only_the_marks_and_the_rpd_quote_change(self):
        self.assertEqual(self.orig.count(self.RPD_STRAY), 1)
        fixed = self.orig.replace(self.RPD_STRAY, self.RPD_STRAY.replace('"', ""))
        undo = self.marked.replace(tm.STRONG, "Strong vs").replace(tm.WEAK, "Weak vs")
        self.assertEqual(undo, re.sub(r"(Strong|Weak) vs\.", r"\1 vs", fixed))

    def test_rpd_upgrade_shows_its_lines(self):   # the engine reads a string up to its first unescaped quote
        shown = self.marked.split("CONTROLBAR:TooltipRPDMachineGunUpgrade", 1)[1].split('"')[1]
        self.assertTrue(shown.endswith(r"+ STRONG vs. Infantry \n - WEAK vs. Tanks, Structures"), shown)

    def test_structure_kept(self):
        for ch, removed in (('"', 1), ("\n", 0), ("\\", 0)):
            self.assertEqual(self.marked.count(ch), self.orig.count(ch) - removed, repr(ch))

        def eff(t):
            return len(re.findall(r"(?i)effective against", t))
        self.assertEqual(eff(self.marked), eff(self.orig))

    def test_strings_stay_under_engine_limit(self):   # GameText.cpp MAX_UITEXT_LENGTH
        self.assertLess(max(len(s) for s in self.marked.split('"')), 10 * 1024)


@unittest.skipUnless(HAVE_CHAOS_INI, "Chaos archive not installed")
class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import build_tooltip_marks
        cls.btm = build_tooltip_marks
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = os.path.join(cls.tmp.name, "out.gib")
        cls.source, cls.counts = build_tooltip_marks.build(os.path.dirname(CHAOS_INI_GIB), cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_archive_holds_only_the_text_file(self):
        self.assertEqual([e[0] for e in bigfile.read_entries(self.out)], ["Data\\Generals.str"])

    def test_text_file_is_chaos_marked(self):
        orig = bigfile.read_file(CHAOS_INI_GIB, "Data\\Generals.str")
        marked = tm.mark(orig.decode("latin-1"))
        out = bigfile.read_file(self.out, "Data\\Generals.str").decode("latin-1")
        self.assertTrue(out.startswith(marked))                  # then the Heavy Weapons Plant's labels (2026-12-08)
        self.assertEqual(self.counts, {"Strong": 391, "Weak": 366})
        self.assertEqual(os.path.basename(self.source), "!Shw_ini.gib")

    def test_plant_labels_appended(self):                   # Heavy Weapons Plant (2026-12-08): always in
        from tools import cameo_names as cn
        from tools import heavy_weapons_plant as hwp
        marked = tm.mark(bigfile.read_file(CHAOS_INI_GIB, "Data\\Generals.str").decode("latin-1"))
        before = cn.str_entries(marked)
        after = cn.str_entries(bigfile.read_file(self.out, "Data\\Generals.str").decode("latin-1"))
        labels = {k.lower(): v for k, v in hwp.labels(before).items()}
        # 2026-12-19 a plant for every general: the plants' 6 texts, the V4 tooltip, 16 Crazy unit names (the Angry
        # Mob's is Chaos's), 28 build-button and tooltip texts from Crazy, our 6 (OUR_TEXTS: + the strike beacon's
        # name, which no Generals.str had), the 3 copied buttons' 6; 2026-12-24 the Typhoon Truck's 3 (OUR_TEXTS)
        self.assertEqual(len(labels), 6 + 1 + 16 + 28 + 6 + 6 + 3 + 4)     # + its two mode buttons' 4 (2026-12-27)
        self.assertEqual({k: v for k, v in after.items() if k not in before}, labels)
        self.assertEqual({k: after[k] for k in before}, before)
        self.assertIn("+ STRONG vs. Structures", after["controlbar:privtooltipv4launcher"])

    def test_output_name_loads_before_chaos(self):
        name = os.path.basename(self.btm.DEFAULT_OUT)
        self.assertEqual(name, "!!ChaosTooltipMarks.gib")
        self.assertLess(name.upper(), "!0SHWPATCH.GIB")

    def test_failed_build_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            bigfile.write_big(os.path.join(d, "!Shw_ini.gib"), {"Data\\Generals.str": b'"nothing to mark"'})
            out = os.path.join(d, "out", "x.gib")
            with self.assertRaises(ValueError):
                self.btm.build(d, out)
            self.assertFalse(os.path.exists(out))


if __name__ == "__main__":
    unittest.main()

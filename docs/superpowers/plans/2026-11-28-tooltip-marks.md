# Chaos Tooltip Marks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A GenLauncher add-on that starts every "Strong vs" / "Weak vs" tooltip line in Chaos v49 with
`+ STRONG vs.` / `- WEAK vs.`.

**Architecture:** `tools/tooltip_marks.py` marks the text of Chaos's `Data\Generals.str` and refuses to build when a
line is left unmarked or nothing was marked. `build_tooltip_marks.py` reads that file from the installed Chaos
(read only) and writes `dist\!!ChaosTooltipMarks.gib` holding only the marked copy.

**Tech Stack:** Python 3.14, unittest, `tools/bigfile.py`. Not a git repo: no commits; the ledger records each task.

**Spec:** `docs/superpowers/specs/2026-11-28-tooltip-marks-design.md`

## Global Constraints

- Marks exactly `+ STRONG vs.` and `- WEAK vs.` (Latin-1 only; no other wording changes).
- A line start is: right after the string's opening `"`, or after a `\n` escape (backslash + n) followed by 0+ spaces
  and at most one stray `"` with 0+ spaces after it. `Strong vs` / `Weak vs` with or without a dot becomes the mark
  (dot added). Leading spaces and the stray quote stay. Every other byte stays the same.
- "Effective against ..." lines are not marked.
- Read and write `Generals.str` as Latin-1 (`decode("latin-1")` / `encode("latin-1")`): byte for byte, LF kept.
- Output `dist\!!ChaosTooltipMarks.gib`, one entry `Data\Generals.str`. Add-on name **Chaos Tooltip Marks**.
- Chaos's and the game's archives are only read, never written. Install waits for the user's go (UAC).
- Search with rg / the Grep tool only, never grep.
- Run tests with `python -I -m unittest discover -s tests -t .`; one file: add `-p test_tooltip_marks.py`, one class:
  add `-k ClassName`.

## Review Focus

1. A marked line longer than the tooltip width (8 pt Arial): the box must grow and wrap the line, never cut it
   (`ControlBarPopupDescription.cpp` resize path; in-game check 2).
2. Online play with someone who lacks the add-on: `Generals.str` must feed no game logic or CRC, so no mismatch.
3. The Rebel RPD upgrade string with a stray quote (`\n "Strong vs. Infantry \n Weak vs. ...`): marks must not
   move or add a quote, so the game shows it exactly as before plus the marks.
4. Load order: the archive name must sort before every Chaos archive that could carry `Generals.str`, and the build
   must read the copy the game reads (first in load order), not a hard-coded archive.
5. A future Chaos update with new wording ("strong VS", "Weak versus", mid-sentence "Strong vs."): the build must stop
   with the offending text, never ship half-marked.

---

### Task 1: Marking the text

**Files:**
- Create: `tools/tooltip_marks.py`
- Test: `tests/test_tooltip_marks.py` (classes `MarkTests`, `SourceArchiveTests`, `ChaosMarkTests`)

**Interfaces:**
- Produces:
  - `STRONG = "+ STRONG vs."`, `WEAK = "- WEAK vs."`, `STR_NAME = "Data\\Generals.str"`
  - `mark(text: str) -> str`: the rule in Global Constraints.
  - `leftovers(text: str) -> list[str]`: a short snippet (the hit plus up to 20 characters each side) for every
    case-insensitive `\b(strong|weak)\s+v(s|ersus)\b` that is not one of our marks.
  - `build_files(raw: bytes) -> tuple[dict[str, bytes], collections.Counter]`: `{STR_NAME: marked bytes}` and
    `Counter({"Strong": n, "Weak": m})`; raises `ValueError` (message lists the leftovers) if `leftovers` of the
    marked text is non-empty, or if nothing was marked.
  - `source_archive(chaos_dir: str) -> str`: path of the first `*.gib` in `chaos_dir`, in the game's load order
    (file names compared upper-case), that holds `STR_NAME`; `FileNotFoundError` if none.

- [ ] **Step 1: Write the failing tests** (Python raw strings: `r'\n'` is the file's backslash + n)

```python
class MarkTests(unittest.TestCase):
    def test_line_after_break(self):
        self.assertEqual(tm.mark(r'"Light Tank.\n \n Strong vs. Vehicles \n Weak vs. Infantry, Aircraft"'),
                         r'"Light Tank.\n \n + STRONG vs. Vehicles \n - WEAK vs. Infantry, Aircraft"')

    def test_start_of_string(self):
        self.assertEqual(tm.mark(r'"Strong vs. Structures \n \n Countdown Timer: 4:00"'),
                         r'"+ STRONG vs. Structures \n \n Countdown Timer: 4:00"')

    def test_spacing_and_stray_quote_kept(self):
        self.assertEqual(tm.mark(r'"A\n  Strong vs. B \n\nWeak vs. C \n "Strong vs. D"'),
                         r'"A\n  + STRONG vs. B \n\n- WEAK vs. C \n "+ STRONG vs. D"')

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
        self.assertIn("Very Strong vs.", found[0]); self.assertIn("weak VS", found[1]); self.assertIn("Weak versus", found[2])

    def test_build_files(self):
        files, counts = tm.build_files(b'L\n"A \\n Strong vs. B \\n Weak vs C \xe9"\nEND\n')
        self.assertEqual(files, {"Data\\Generals.str": b'L\n"A \\n + STRONG vs. B \\n - WEAK vs. C \xe9"\nEND\n'})
        self.assertEqual(counts, {"Strong": 1, "Weak": 1})

    def test_build_files_refuses(self):
        with self.assertRaises(ValueError):
            tm.build_files(b'"Very Strong vs. tanks \\n Strong vs. B \\n Weak vs. C"')
        with self.assertRaises(ValueError):
            tm.build_files(b'"nothing to mark"')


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
        self.assertEqual(len(self.marked) - len(self.orig), 1529)

    def test_nothing_left_unmarked(self):
        self.assertEqual(tm.leftovers(self.marked), [])

    def test_only_the_marks_change(self):
        undo = self.marked.replace(tm.STRONG, "Strong vs").replace(tm.WEAK, "Weak vs")
        self.assertEqual(undo, re.sub(r"(Strong|Weak) vs\.", r"\1 vs", self.orig))

    def test_structure_kept(self):
        for ch in ('"', "\n", "\\"):
            self.assertEqual(self.marked.count(ch), self.orig.count(ch), repr(ch))
        eff = lambda t: len(re.findall(r"(?i)effective against", t))
        self.assertEqual(eff(self.marked), eff(self.orig))

    def test_strings_stay_under_engine_limit(self):   # GameText.cpp MAX_UITEXT_LENGTH
        self.assertLess(max(len(s) for s in self.marked.split('"')), 10 * 1024)
```

Imports at the top: `collections, os, re, tempfile, unittest`, `from tests.paths import CHAOS_INI_GIB, HAVE_CHAOS_INI`,
`from tools import bigfile`, `from tools import tooltip_marks as tm`.

- [ ] **Step 2: Run to verify they fail**

Run: `python -I -m unittest discover -s tests -t . -p test_tooltip_marks.py`
Expected: ERROR, `ModuleNotFoundError: No module named 'tools.tooltip_marks'`

- [ ] **Step 3: Implement `tools/tooltip_marks.py`** with the Interfaces above. One `re.sub` with a pattern like
  `((?:\\n|")[ ]*(?:"[ ]*)?)(Strong|Weak) vs\.?` keeps group 1 and writes the mark. Module docstring: what the
  add-on does and why the marks are plain text (engine draws one color, one byte per letter).

- [ ] **Step 4: Run to verify they pass**

Run: `python -I -m unittest discover -s tests -t . -p test_tooltip_marks.py`
Expected: `Ran 17 tests` ... `OK`

- [ ] **Step 5: Full suite**

Run: `python -I -m unittest discover -s tests -t .`
Expected: `Ran 220 tests` ... `OK`

### Task 2: Build script, archive and install doc

**Files:**
- Create: `build_tooltip_marks.py`, `docs/tooltip-marks-install.md`
- Test: `tests/test_tooltip_marks.py` (class `BuildTests`)
- Output: `dist\!!ChaosTooltipMarks.gib`

**Interfaces:**
- Consumes: `tm.source_archive`, `tm.build_files`, `tm.STR_NAME` (Task 1); `bigfile.write_big`.
- Produces: `build_tooltip_marks.DEFAULT_OUT` (`<project>\dist\!!ChaosTooltipMarks.gib`),
  `build_tooltip_marks.CHAOS_DIR` (same value as in `build_cameo_names.py`),
  `build(chaos_dir: str, out_path: str) -> tuple[str, collections.Counter]` (source archive path, counts). Writes
  nothing when `build_files` raises.

- [ ] **Step 1: Write the failing tests**

```python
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
        self.assertEqual(bigfile.read_file(self.out, "Data\\Generals.str"),
                         tm.mark(orig.decode("latin-1")).encode("latin-1"))
        self.assertEqual(self.counts, {"Strong": 391, "Weak": 366})
        self.assertEqual(os.path.basename(self.source), "!Shw_ini.gib")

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
```

- [ ] **Step 2: Run to verify they fail**

Run: `python -I -m unittest discover -s tests -t . -p test_tooltip_marks.py -k BuildTests`
Expected: ERROR, `ModuleNotFoundError: No module named 'build_tooltip_marks'`

- [ ] **Step 3: Implement `build_tooltip_marks.py`** like `build_cameo_names.py`: docstring with usage
  `python -I build_tooltip_marks.py [--chaos <Chaos v49 folder>] [--out <file>]`, "rebuild after a Chaos update";
  `main()` prints `  source: <archive name>`, `  <n> Strong vs, <m> Weak vs lines marked`, `Wrote <out>`.

- [ ] **Step 4: Run to verify they pass**

Run: `python -I -m unittest discover -s tests -t . -p test_tooltip_marks.py`
Expected: `Ran 21 tests` ... `OK`

- [ ] **Step 5: Build**

Run: `python -I build_tooltip_marks.py`
Expected: `  source: !Shw_ini.gib`, `  391 Strong vs, 366 Weak vs lines marked`,
`Wrote ...\dist\!!ChaosTooltipMarks.gib` (about 809,800 bytes)

- [ ] **Step 6: Write `docs/tooltip-marks-install.md`** in the style of `docs/cameo-names-install.md`: what it does
  (with the Light Tank before/after), why plain marks (one color, Latin-1), rebuild command, archive contents and
  load order (`!!` before `!Shw_ini.gib`; it is the only add-on with `Data\Generals.str`; stale after a Chaos
  update), install (copy to `<game>\GLM\Shockwave Chaos Mod\Addons\Chaos Tooltip Marks\1\`, GenLauncherCfg.yaml item
  copied from "Chaos Cameo Names" with both `Name:` lines changed, backup first), in-game checklist:
  1 build button tooltip (GLA Scorpion) shows both marks; 2 a long line wraps cleanly (Chinook
  `- WEAK vs. Fighters, Anti-Air Units`); 3 power tooltip starting with the line (A-10 Strike) is marked;
  4 Rebel RPD upgrade shows its quote as before; 5 turning it off brings the plain text back; 6 online with a player
  without it: no mismatch. Results: the build line with byte size and hash, "not installed yet".

- [ ] **Step 7: Full suite**

Run: `python -I -m unittest discover -s tests -t .`
Expected: `Ran 224 tests` ... `OK`

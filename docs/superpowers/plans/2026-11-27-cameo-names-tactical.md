# Cameo Names "Tactical" (third look) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A third Chaos Cameo Names add-on whose captions use Rajdhani Bold, wrapping long names before shrinking them.

**Architecture:** One more painter in `tools/cameo_names.py` beside `paint` (Modern) and `paint_classic`, registered in
`PAINTERS`; `build_cameo_names.py` gets a third `--style` and output. Everything else (buttons, names, icons, sheets,
INI files) is shared with the other looks.

**Tech Stack:** Python 3.14, Pillow, unittest. Not a git repo: no commits; the ledger keeps "before" copies.

**Spec:** `docs/superpowers/specs/2026-11-27-cameo-names-tactical-design.md`

## Global Constraints

- Font `tools/fonts/Rajdhani-Bold.ttf` (sha256 `691470dd3286a14e9677940d0bf75796179841ba5215cbda1a2c8910a3226afd`,
  from github.com/google/fonts `ofl/rajdhani/`), licence `tools/fonts/OFL-Rajdhani.txt`. Both are in the session
  scratchpad folder `fonts3/`; copy, never re-download.
- Size 15 px; line limit `CELL[0] - 4` = 116 px (advance width); names as Chaos writes them (no upper-casing).
- White letters, 1 px black outline, strip black alpha 165, same `_badge` as the other looks.
- Wrap before shrink: one line at 15 px if it fits; else Modern's `_two_lines` split, at the largest size from 15 down
  to 8 at which every line fits (8 if none).
- Modern and Classic output must not change (Modern archive byte-identical to a rebuild before this change).
- Search with rg / the Grep tool only, never grep.
- Run tests with `python -I -m unittest discover -s tests -t .` (a single class: add `-p test_cameo_names.py -k Name`).

## Review Focus

1. A future name with one word too wide for a line (no space to wrap at): must shrink on one line, never clip.
2. A Latin-1 letter in a name that Rajdhani lacks: must not draw the "missing letter" box.
3. Descenders and commas (g, p, y, Burton's) on the bottom line: must stay inside the picture.
4. A two-line strip must not reach the icon badge top right.
5. Two looks switched on together: same INI bytes, so the game still shows one consistent look.

---

### Task 1: Tactical painter

**Files:**
- Create: `tools/fonts/Rajdhani-Bold.ttf`, `tools/fonts/OFL-Rajdhani.txt` (copies from the scratchpad)
- Modify: `tools/cameo_names.py` (new section after the Classic section, before `sheet_name`)
- Test: `tests/test_cameo_names.py` (new classes `TacticalTests`, `TacticalChaosNamesTests` after
  `ClassicChaosNamesTests`)

**Interfaces:**
- Produces: `TACTICAL_FONT` (path), `TACTICAL_PX = 15`, `tactical_fit(name: str) -> tuple[int, list[str]]`
  (pixel size, lines), `paint_tactical(img: Image, name: str, kind: str) -> Image` (RGB, `CELL`).

- [ ] **Step 1: Write the failing tests**

```python
class TacticalTests(unittest.TestCase):
    GRAY = (128, 128, 128)

    def test_wrap_before_shrink(self):
        self.assertEqual(cn.tactical_fit("Battlemaster"), (15, ["Battlemaster"]))
        self.assertEqual(cn.tactical_fit("Mother Of All Bombs"), (15, ["Mother Of", "All Bombs"]))
        self.assertEqual(cn.tactical_fit("Burton's Special Equipment"), (15, ["Burton's Special", "Equipment"]))
        self.assertEqual(cn.tactical_fit("Self Sustained Nuclear Reaction Warheads"),
                         (12, ["Self Sustained Nuclear", "Reaction Warheads"]))

    def test_one_long_word_shrinks_on_one_line(self):          # Review Focus 1
        word = "Antidisestablishmentarianism"                          # 190 px at 15, 112 px at 9
        self.assertEqual(cn.tactical_fit(word), (9, [word]))
        out = cn.paint_tactical(Image.new("RGB", (60, 48), (128, 0, 128)), word, "")
        bb = _white_box(out)
        self.assertTrue(bb[0] >= 1 and bb[2] <= cn.CELL[0] - 1, bb)

    def test_paint_tactical(self):
        out = cn.paint_tactical(Image.new("RGB", (60, 48), self.GRAY), "Nuke Cannon", "Vehicle")
        self.assertEqual((out.mode, out.size), ("RGB", cn.CELL))
        w, h = out.size
        self.assertEqual(out.getpixel((2, 2)), self.GRAY)                    # top left untouched
        self.assertLess(out.getpixel((1, h - 2))[0], 100)                    # dark strip
        bb = _white_box(out)                                                 # white letters, inside the strip
        self.assertTrue(bb and bb[1] >= h - 20 and bb[3] <= h - 1, bb)
        badge = [out.getpixel((x, y))[0] for x in range(w - 20, w) for y in range(0, 20)]
        self.assertGreater(max(badge), 240)
        self.assertLess(min(badge), 100)
```

`_white_box(img)`: a module-level test helper returning the bounding box (x0, y0, x1, y1; x1/y1 exclusive) of pixels
whose three channels are all > 200, built with `ImageChops.darker` on the channels and `point` + `getbbox` (fast).

```python
@unittest.skipUnless(HAVE_CHAOS, "Chaos archive not installed")
class TacticalChaosNamesTests(unittest.TestCase):
    # setUpClass: names = sorted({e.name for e in collect(Chaos(...))[0]})

    def test_every_name_fits(self):
        # lines Counter == {1: 655, 2: 228}; sizes Counter == {15: 876, 14: 3, 13: 2, 12: 1, 11: 1};
        # every line's getlength at its size <= cn.CELL[0] - 4

    def test_no_letter_clipped(self):                          # Review Focus 3 and 4
        # each name painted with kind "" on a (128, 0, 128) picture: _white_box(out) has x0 >= 1,
        # x1 <= CELL[0] - 1, y1 <= CELL[1] - 1 and y0 >= CELL[1] - 32 (two-line strip, below the badge)

    def test_every_character_has_a_letter(self):               # Review Focus 2
        # for every character in the names (except space): its rendered mask at 15 px is not empty and differs
        # from the mask of "" (Rajdhani's missing-letter glyph)
```

- [ ] **Step 2: Run them to verify they fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k Tactical`
Expected: errors, `module 'tools.cameo_names' has no attribute 'tactical_fit'` / `'paint_tactical'`.

- [ ] **Step 3: Copy the font files and implement `tactical_fit` and `paint_tactical`**

Layout of `paint_tactical`, as in the agreed preview: picture scaled to `CELL` with LANCZOS; `cap` = height of
"H" at the chosen size; line step `lh = cap + max(3, round(cap * .45))`; strip height `lh * len(lines) + 4`, black
alpha 165, full width, at the bottom; `_badge`; each line centred by advance width, its capital top at
`h - strip + 3 + i * lh`, white with `stroke_width=1` black. Cache the `ImageFont` per size (`functools.lru_cache`).

- [ ] **Step 4: Run them to verify they pass**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k Tactical`
Expected: all OK. Then the whole suite: `python -I -m unittest discover -s tests -t .` → OK (194 + 6).

### Task 2: Third add-on, rebuild, notes

**Files:**
- Modify: `tools/cameo_names.py` (`PAINTERS`), `build_cameo_names.py` (docstring, `TACTICAL_OUT`, `OUTS`, `--out`
  help), `tests/test_cameo_names.py` (`CameoBuildTests`), `docs/cameo-names-install.md`

**Interfaces:**
- Consumes: `paint_tactical` from Task 1.
- Produces: `PAINTERS["tactical"]`; `build_cameo_names.TACTICAL_OUT` = `dist\!!ChaosCameoNamesTactical.gib`;
  `OUTS == {"modern": DEFAULT_OUT, "classic": CLASSIC_OUT, "tactical": TACTICAL_OUT}`.

- [ ] **Step 1: Write the failing tests** in `CameoBuildTests`: `setUpClass` also builds
  `style="tactical"` into the temp folder (`cls.tactical_out`, `cls.tactical_entries`), then

```python
    def test_tactical_same_ini_files(self):                     # Review Focus 5
        for name in (self.BUTTONS, self.IMAGES):
            self.assertEqual(bigfile.read_file(self.tactical_out, name), bigfile.read_file(self.out, name), name)
        self.assertEqual(sorted(e[0] for e in bigfile.read_entries(self.tactical_out)), self.names)
        self.assertEqual(self.tactical_entries, self.entries)

    def test_tactical_sheets_differ(self):
        sheet = "Art\\Textures\\" + cn.sheet_name(0)
        data = bigfile.read_file(self.tactical_out, sheet)
        self.assertNotIn(data, (bigfile.read_file(self.out, sheet), bigfile.read_file(self.classic_out, sheet)))

    def test_tactical_stop_caption(self):
        # _cut("Command_Stop", self.tactical_out): _white_box inside the bottom 20 rows; top right 18x18 equals the
        # plain Chaos picture within 2 (no icon), as in test_classic_stop_caption
```

  and change `test_classic_output_name` into `test_look_output_names`: basenames `!!ChaosCameoNamesClassic.gib` and
  `!!ChaosCameoNamesTactical.gib`, and the three-key `OUTS` above.

- [ ] **Step 2: Run them to verify they fail**

Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k CameoBuild`
Expected: setUpClass error `KeyError: 'tactical'`.

- [ ] **Step 3: Implement** `PAINTERS["tactical"] = paint_tactical`; in `build_cameo_names.py` add `TACTICAL_OUT`,
  the third `OUTS` key, and docstring / help lines naming the third look ("Rajdhani Bold names on a dark strip").

- [ ] **Step 4: Run to verify they pass**, then the whole suite → OK (expected 203 tests).

- [ ] **Step 5: Rebuild the three archives.** Before: copy `dist\!!ChaosCameoNamesClassic.gib` to
  `dist\backup\!!ChaosCameoNamesClassic.2026-11-27.gib` and note the Modern archive's sha256. Then
  `python -I build_cameo_names.py --style modern|classic|tactical`.
  Expected: each prints `1779 buttons -> 1124 named pictures on 15 sheets`; Modern's sha256 unchanged.

- [ ] **Step 6: Preview** `previews/cameo-names-tactical-final.png` (throwaway script in the scratchpad): the three
  looks for Battlemaster, ICBM, Laser Cannon, Mother Of All Bombs, Spy Satellite, Burton's Special Equipment, at
  120x96 and at 88x70. Look at it before reporting.

- [ ] **Step 7: Install notes** (`docs/cameo-names-install.md`): three looks, the add-on folder
  `Addons\Chaos Cameo Names Tactical\1\`, "turn on only one", checklist row for the Tactical look in game; fix the
  stale lines (15 sheets, icons on powers/superweapons/upgrades). Installing is NOT part of this plan: it needs the
  user's go and a UAC prompt.

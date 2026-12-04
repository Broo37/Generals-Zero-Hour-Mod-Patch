# Cameo Names Tactical: Symbol Tooltip Font Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The Tactical look's tooltips draw in our own Comic Shanns font "CCN Tip Mono" (size 7), with icons before our own words and a real arrow for upgrades.

**Architecture:** A new `tools/tip_font.py` owns everything about the font: the icon table, the line rewrite
(`iconize`, `mark_icons`), the safety check, the cut-down renamed font file and the tooltip box copy. `cameo_names`
calls it only for `style == "tactical"`, on our own lines before they are joined to Chaos's text.
`build_cameo_names` writes the tactical extras (`!!!!!!ChaosTipFont.gib`, `CCNTipMono.otf`) next to the tactical
archive.

**Tech Stack:** Python 3.14, fontTools (new; `python -m pip install fonttools`, done 2026-12-03), Pillow, unittest.

**Spec:** `docs/superpowers/specs/2026-12-03-tactical-tip-font-design.md`

## Global Constraints

- Only `--style tactical` changes. Modern and Classic archives stay byte for byte as built before (`A150079B...`,
  `5EA65E93...`).
- Font family name `"CCN Tip Mono"`, PostScript name `CCNTipMono-Regular`, tooltip size `7`. Source
  `tools/fonts/ComicShannsMonoNerdFontPropo-Regular.otf` (from the user's `D:\Downloads\Compressed\ComicShannsMono.zip`).
  Keep its copyright and license records (name IDs 0, 13, 14): MIT requires the notice.
- Icon characters (spec table): `\xa4` arrow U+2192, `\xa6` STRONG U+F0D8, `\xa8` WEAK U+F0D7, `\xac` HP U+F004,
  `\xaf` Speed U+F0E4, `\xb4` Build U+F017, `\xb6` Range U+F05B, `\xb8` Dmg U+F1E2, `\xde` Research U+F0C3,
  `\xfe` Cooldown U+F254, `\xd0` Power U+F0E7. `\xb7` draws U+2022.
- Builder's call (spec "how the font is cut down"): Comic Shanns lacks 20 Latin-1 characters; the only one Chaos's
  text uses is `\xa9` (once): it draws fa-copyright U+F1F9, so the font draws every character Tactical's text uses.
- Only our lines get icons; Chaos's words never change. Tooltip Marks' `+ STRONG vs.` / `- WEAK vs.` are ours.
- Box: Ctrl Bar Pro's `Window\ControlBarPopupDescription.wnd` (512 wide at 1920: 682 px at the user's 2560). Size 7
  is `-MulDiv(int(7 * 2.0), 96, 72)` = 19 px em (`adjustFontSize`: factor 1 + (2560/800 - 1) * 0.7, capped at 2).
- Ctrl Bar Pro archive: `GAME_DIR\GLM\Shockwave Chaos Mod\Addons\Ctrl Bar Pro\1\!!!!!ControlBarPro SHW.gib`.
- Line endings: `tools/cameo_names.py`, `build_cameo_names.py` CRLF (Edit keeps it); new `tools/tip_font.py`, tests,
  docs LF. Search with `rg` / the Grep tool only, never `grep`.
- No commit and no install in this plan (user: "No commit and no install until you say").
- Tests: `python -I -m unittest discover -s tests -t .` (514 OK before this plan).

## Review Focus

- A Chaos text line that starts with one of our words ("Research ramjet-assisted shells.", "Power Required: 1")
  must keep its words: iconize runs on our lines only, and needs a number after the word (Task 1 test).
- A Chaos update that starts using one of the 11 characters: the build must stop, not draw an icon in Chaos's text
  (Task 1 `check_unused` test, called by the tactical build).
- A character Tactical's text uses that the font lacks would draw blank (Comic Shanns has no `·`, `©`): Task 2 test
  that the font maps every character of the built Generals.str (0x80-0x9F aside: zero width in every font).
- Icons widen lines: a line that fit Arial could wrap in the 682 px box. Task 2 test measures every one of our
  tactical lines with the font's own widths.
- Ctrl Bar Pro's box file changing shape (a fourth Arial text box, or none): `popup_wnd` must refuse unless exactly
  three `"Arial", SIZE: 8` fonts are found (Task 1 test).

---

### Task 1: `tools/tip_font.py`: icons, line rewrite, font file, tooltip box

**Files:**
- Create: `tools/tip_font.py` (LF)
- Create: `tools/fonts/ComicShannsMonoNerdFontPropo-Regular.otf`, `tools/fonts/ComicShannsMono-LICENSE.md`,
  `tools/fonts/ComicShannsMono-README.md` (copied from the zip; the README holds the Nerd Fonts icon licenses)
- Create: `tests/test_tip_font.py` (LF)
- Modify: `README.md` (requirements line: fontTools for the Tactical tooltip font)

**Interfaces:**
- Produces:
  - `FAMILY = "CCN Tip Mono"`, `SIZE = 7`, `SOURCE` (path above), `ARCHIVE = "!!!!!!ChaosTipFont.gib"`,
    `FONT_FILE = "CCNTipMono.otf"`, `WND_NAME = "Window\\ControlBarPopupDescription.wnd"`, `BOX_PX = 682`
  - `ICONS: dict[str, tuple[str, int]]`: key -> (character, source code point); keys `"arrow"`, `"strong"`,
    `"weak"`, `"HP"`, `"Speed"`, `"Build"`, `"Range"`, `"Dmg"`, `"Research"`, `"Cooldown"`, `"Power"`
  - `EXTRA = {"\xb7": 0x2022, "\xa9": 0xF1F9}` (characters Comic Shanns lacks, drawn with another of its glyphs)
  - `iconize(line: str) -> str`, `mark_icons(text: str) -> str`, `check_unused(text: str) -> None`
  - `popup_wnd(text: str) -> str`, `build_font(src: str = SOURCE) -> bytes`, `text_px(font: TTFont, text: str) -> int`

- [ ] **Step 1: Copy the source font and its license files** from
  `C:\Users\admin\AppData\Local\Temp\claude\88c88bbb1a10cc66\df2ae580-4705-4ebb-a352-10c94244cb95\scratchpad\comicshanns_zip\`
  (`ComicShannsMonoNerdFontPropo-Regular.otf`, `LICENSE.md` -> `ComicShannsMono-LICENSE.md`, `README.md` ->
  `ComicShannsMono-README.md`) into `tools/fonts/`.

- [ ] **Step 2: Write the failing tests** in `tests/test_tip_font.py`:

```python
from fontTools.ttLib import TTFont
from tools import tip_font as tf

class IconizeTests(unittest.TestCase):
    def test_numbers_line(self):
        self.assertEqual(tf.iconize("HP 500 \xb7 Speed 40 \xb7 Power -2 \xb7 Build 10s"),
                         "\xac HP 500 \xb7 \xaf Speed 40 \xb7 \xd0 Power -2 \xb7 \xb4 Build 10s")
    def test_target_lines(self):
        self.assertEqual(tf.iconize("Ground: Range 150 \xb7 Dmg 60 [30/s]"),
                         "Ground: \xb6 Range 150 \xb7 \xb8 Dmg 60 [30/s]")
        self.assertEqual(tf.iconize("Ground + Air: Range 175 \xb7 Dmg 45 [45/s]"),
                         "Ground + Air: \xb6 Range 175 \xb7 \xb8 Dmg 45 [45/s]")
        self.assertEqual(tf.iconize("Ground: Range 350 \xb7 Dmg 35 \xbb 53 [30 \xbb 45/s]"),
                         "Ground: \xb6 Range 350 \xb7 \xb8 Dmg 35 \xa4 53 [30 \xa4 45/s]")
    def test_lone_fields(self):          # weapon Range-only lines, a Dmg split onto its own line, times
        for plain, icons in (("Range 175", "\xb6 Range 175"), ("Range 225 \xbb 300", "\xb6 Range 225 \xa4 300"),
                             ("Dmg 120 [92/s]", "\xb8 Dmg 120 [92/s]"), ("Dmg 1.2", "\xb8 Dmg 1.2"),
                             ("Research 40s", "\xde Research 40s"), ("Cooldown 4:00", "\xfe Cooldown 4:00"),
                             ("Cooldown 7.5s", "\xfe Cooldown 7.5s"), ("Power +10", "\xd0 Power +10")):
            self.assertEqual(tf.iconize(plain), icons)
    def test_words_without_a_number_stay(self):
        for line in ("Inside: Missile Defender \xd72", "Power Required: 1", "Research ramjet-assisted shells.",
                     "Build concrete walls."):
            self.assertEqual(tf.iconize(line), line)

class MarkTests(unittest.TestCase):
    def test_mark_icons(self):
        self.assertEqual(tf.mark_icons("A\\n + STRONG vs. Tanks \\n - WEAK vs. Infantry"),
                         "A\\n \xa6 STRONG vs. Tanks \\n \xa8 WEAK vs. Infantry")
    def test_check_unused(self):
        tf.check_unused("HP \xb7 \xbb \xe9 \xd7 \xa9")                  # Chaos's own Latin-1: fine
        with self.assertRaisesRegex(ValueError, "\xa4"):
            tf.check_unused("Price \xa4 5")

class PopupTests(unittest.TestCase):
    WND = ('  FONT = NAME: "Times New Roman", SIZE: 14, BOLD: 0;\r\n' + '  X;\r\n'
           + '    FONT = NAME: "Arial", SIZE: 8, BOLD: 0;\r\n' * 3)
    def test_three_fonts(self):
        out = tf.popup_wnd(self.WND)
        self.assertEqual(out, self.WND.replace('"Arial", SIZE: 8', '"CCN Tip Mono", SIZE: 7'))
        self.assertIn('"Times New Roman", SIZE: 14', out)
    def test_refuses_other_shapes(self):
        for wnd in (self.WND.replace('"Arial", SIZE: 8', '"Arial", SIZE: 9', 1), self.WND + self.WND):
            with self.assertRaises(ValueError):
                tf.popup_wnd(wnd)

class FontTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = tf.build_font()
        cls.font = TTFont(io.BytesIO(cls.data))
        cls.src = TTFont(tf.SOURCE)
    def test_names(self):                 # every family / full / PostScript / unique / typographic record renamed
        n = self.font["name"]
        for i in (1, 4, 16):
            self.assertEqual({str(r) for r in n.names if r.nameID == i}, {tf.FAMILY})
        self.assertEqual({str(r) for r in n.names if r.nameID == 6}, {"CCNTipMono-Regular"})
        self.assertIn("Shannon Miwa", str(n.getName(0, 3, 1, 0x409)))   # MIT notice kept
    def test_slots(self):                 # each character draws its icon's glyph; · and © draw stand-ins
        got, src = self.font.getBestCmap(), self.src.getBestCmap()
        for ch, cp in list(tf.ICONS.values()) + list(tf.EXTRA.items()):
            self.assertEqual(got[ord(ch)], src[cp], hex(ord(ch)))
        for c in range(0x20, 0x7F):
            self.assertEqual(got[c], src[c])
    def test_small(self):
        self.assertLess(len(self.data), 200_000)
    def test_text_px(self):               # GDI widths at size 7 measured in the spike: 'a' 10-11 px, heart 18
        self.assertIn(tf.text_px(self.font, "a"), (10, 11))
        self.assertIn(tf.text_px(self.font, "\xac"), (17, 18, 19))
```

- [ ] **Step 3: Run them to verify they fail**

Run: `python -I -m unittest tests.test_tip_font -v`
Expected: ERROR, `ImportError: cannot import name 'tip_font'`.

- [ ] **Step 4: Implement `tools/tip_font.py`**
  - `iconize`: a field word (`ICONS` keys HP..Power) at the line start (after spaces), after `": "` or after
    `" \xb7 "`, followed by a space and a value (`[-+]?\d`), gets `<icon> ` before it; then `" \xbb "` becomes
    `" \xa4 "`.
  - `mark_icons`: `tooltip_marks.STRONG` -> `"\xa6 STRONG vs."`, `tooltip_marks.WEAK` -> `"\xa8 WEAK vs."`.
  - `check_unused`: `ValueError` naming every icon character found.
  - `popup_wnd`: replace `FONT = NAME: "Arial", SIZE: 8, BOLD: 0;` with the `FAMILY` / `SIZE` one; `ValueError`
    unless exactly 3 were found; every other byte unchanged.
  - `build_font`: `fontTools.subset` to ASCII 0x20-0x7E, the Latin-1 the source has, the icon and `EXTRA` code
    points (keep all name IDs, no layout features); then in every Unicode cmap subtable map each icon / `EXTRA`
    character to its source glyph; rename name IDs 1, 3, 4, 6, 16 (all platforms) and the CFF font name; return
    the saved bytes.
  - `text_px`: sum over characters of `round(advance * 19 / unitsPerEm)` (19 = size 7 at 2560 wide, see Global
    Constraints).

- [ ] **Step 5: Run them to verify they pass**

Run: `python -I -m unittest tests.test_tip_font -v`
Expected: all OK. Then the whole suite: 514 + the new tests OK.

- [ ] **Step 6: README requirements line** names fontTools ("for the Tactical tooltip font").

---

### Task 2: The Tactical build uses it

**Files:**
- Modify: `tools/cameo_names.py` (`tooltip_texts`, `build_files`) CRLF
- Modify: `build_cameo_names.py` (`build`, `main`, docstring, `CTRL_BAR_PRO`) CRLF
- Modify: `tests/paths.py` (`CTRL_BAR_PRO_GIB`, `HAVE_CTRL_BAR_PRO`), `tests/test_cameo_names.py`

**Interfaces:**
- Consumes: Task 1's `tip_font` names.
- Produces:
  - `tooltip_texts(chaos, entries, marked, iconize=None)`: `iconize` (a str -> str function) runs on each of the
    button's own lines before `tip_text`.
  - `build_files(chaos, style="modern")` for `"tactical"`: `check_unused(marked)` first, then
    `marked = mark_icons(marked)`, tips and science Cooldown lines through `iconize`. Other styles: unchanged.
  - `build(chaos_dir, game_dir, out_path, style="modern", ctrl_bar_pro=CTRL_BAR_PRO)`: for tactical also writes
    `<out dir>\!!!!!!ChaosTipFont.gib` (only `WND_NAME`: `popup_wnd` of Ctrl Bar Pro's copy, Latin-1 in and out)
    and `<out dir>\CCNTipMono.otf` (`build_font()`); `FileNotFoundError` when Ctrl Bar Pro's archive is missing.

- [ ] **Step 1: Write the failing tests**
  - `TooltipTextTests.test_iconize_only_our_lines` (fake data, no Chaos): a build button whose Chaos text has
    `"Research ramjet-assisted shells."` gets, with `iconize=tip_font.iconize`, its text unchanged and its lines
    iconized (assert the exact tip on the fixture's own numbers).
  - `CameoBuildTests` (add `HAVE_CTRL_BAR_PRO` to its skip; in `setUpClass` record `os.listdir(tmp)` after the
    classic build as `cls.before_tactical`):
    - `test_tactical_same_ini_files` becomes: BUTTONS, IMAGES, REDRAW and the entry list equal Modern's; the STR
      equals Modern's after a test-only reverse (strip `"<icon> "`, `\xa4` -> `\xbb`, `\xa6 STRONG` -> `+ STRONG`,
      `\xa8 WEAK` -> `- WEAK`), and differs before it.
    - `test_tactical_pins`: `Command_AmericaMRLSEmpRockets` last line
      `"Ground: \xb6 Range 350 \xb7 \xb8 Dmg 35 \xa4 53 [30 \xa4 45/s]"`; `Command_ConstructAmericaTankCrusader`
      contains `"\xa6 STRONG vs."` and `"\xac HP 500 \xb7 \xaf Speed 40 \xb7 \xb4 Build 10s"`;
      `Command_UpgradeAmericaBunkerBusters` ends `"\xde Research 40s"`; `Command_ShortcutNapalmStrike` ends
      `"\xfe Cooldown 3:00"`; `Command_ConstructAmericaAirfield` keeps `"Power Required: 1"` and ends
      `"\xac HP 1500 \xb7 \xd0 Power -1 \xb7 \xb4 Build 30s"`.
    - `test_tactical_font_draws_every_character`: every character of the tactical STR outside 0x80-0x9F is in
      the built `CCNTipMono.otf` cmap.
    - `test_tactical_lines_fit_box`: every one of our lines (the `test_no_tip_line_too_long` pattern, icons
      stripped for the match) measures `<= tip_font.BOX_PX` with `text_px`; at least 1300 checked.
    - `test_tip_font_archive`: `!!!!!!ChaosTipFont.gib` beside the tactical out holds only `WND_NAME`, equal to
      `popup_wnd` of Ctrl Bar Pro's copy; `cls.before_tactical` holds only the Modern and Classic archives (they
      write no extras).
    - `test_load_order`: `"!!!!!!chaostipfont.big" < "!!!!!controlbarpro shw.big"`.

- [ ] **Step 2: Run them to verify they fail**

Run: `python -I -m unittest tests.test_cameo_names -v 2>&1 | tail -30`
Expected: FAIL/ERROR in the new tests (`tooltip_texts() got an unexpected keyword argument 'iconize'`, no
`!!!!!!ChaosTipFont.gib`), and `test_tactical_same_ini_files` fails on its new reverse check.

- [ ] **Step 3: Implement** the Interfaces above in `cameo_names.py` and `build_cameo_names.py` (`main` prints the
  two extra paths for tactical; docstring: Tactical also writes the tooltip font archive and font).

- [ ] **Step 4: Run the whole suite**

Run: `python -I -m unittest discover -s tests -t .`
Expected: OK (514 + new).

---

### Task 3: Build and write it down

**Files:**
- Modify: `docs/cameo-names-install.md` (new section "Tactical tooltip font (2026-12-03)": what, the 11 icons,
  font install for the user, the second archive in the Tactical add-on folder; check 36; Results line),
  `docs/superpowers/specs/2026-12-03-tactical-tip-font-design.md` ("As built": counts, sizes, hashes)

- [ ] **Step 1: Build all three looks**

Run: `python -I build_cameo_names.py --style modern`, `--style classic`, `--style tactical`
Expected: Modern and Classic sha256 unchanged (`A150079B...`, `5EA65E93...`); tactical writes
`dist\!!ChaosCameoNamesTactical.gib`, `dist\!!!!!!ChaosTipFont.gib`, `dist\CCNTipMono.otf`.

- [ ] **Step 2: Mock check** with the scratchpad `font_preview.py` drawing (GDI, font loaded private) of three
  real Tactical tips from the built archive using the built `CCNTipMono.otf`: icons, `→`, `·` all visible, no box.

- [ ] **Step 3: Docs.** Install section steps (for later, user's go): copy the two Tactical files into
  `Addons\Chaos Cameo Names Tactical\1\`; install `CCNTipMono.otf` for the user (copy to
  `%LOCALAPPDATA%\Microsoft\Windows\Fonts`, `HKCU\...\Fonts` value `CCN Tip Mono (OpenType)`, `AddFontResource`).
  Check 36 (Tactical on): tooltips in Comic Shanns; Crusader `♥ HP 500 · ◔ Speed 40 · ◷ Build 10s`; EMP Rockets
  arrow `→`; STRONG / WEAK carets; `·` shows; no box; a Chaos tooltip with no lines of ours unchanged in words.

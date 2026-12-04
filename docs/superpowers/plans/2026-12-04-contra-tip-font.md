# Contra Tactical Tooltip Font (CCN Tip Code) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Contra Cameo Names' Tactical tooltips draw in "CCN Tip Code", a cut-down copy of Google Sans Code Nerd Font
Propo, with the same 11 icons Chaos's Tactical tooltips have.

**Architecture:** `tools/tip_font.py` already turns our tooltip lines into icon characters (shared `build_files`, so
Contra's Tactical text has them since the rebase) and builds Chaos's font. It gains a second font (family, PostScript
name, source, file, stand-ins) with Chaos's as the default, so Chaos's output stays the same. `build_contra_cameo_names`
puts Contra's Control Bar Pro tooltip box, renamed to the new font, inside the Tactical archive and writes the font
file next to it.

**Tech Stack:** Python 3.14, fontTools (font only), Pillow, unittest. Run tests with
`python -I -m unittest discover -s tests -t . -p <file>` (plain `-m unittest tests.x` cannot import under `-I`).

**Spec:** `docs/superpowers/specs/2026-12-04-contra-tip-font-design.md` (Chaos's original:
`docs/superpowers/specs/2026-12-03-tactical-tip-font-design.md`).

## Global Constraints

- Contra's Tactical look only. Chaos's three looks and `!!!!!!ChaosTipFont.gib` stay byte-identical to main
  (`.superpowers\contra-baseline-a0eebf5\`: Modern `A150079B`, Classic `5EA65E93`, Tactical `3EDD4800`, box
  `5CD4483F`). Contra's Modern and Classic stay byte-identical to the Task 6 build (hashes in the ledger).
- Font family `"CCN Tip Code"`, PostScript `CCNTipCode-Regular`, file `CCNTipCode.ttf`, size 7 (`tip_font.POINT` 14),
  Regular; subfamily (name ID 2) stays `Regular`.
- Source `tools/fonts/GoogleSansCodeNerdFontPropo-Regular.ttf` from `D:\Downloads\Compressed\GoogleSansCode.zip`, with
  `GoogleSansCode-OFL.txt` and `GoogleSansCode-README.md` beside it; OFL copyright (name 0) and license (13) records
  kept.
- The same icon characters (`tip_font.ICONS`); only our own lines carry them; Contra's text is never changed by this
  work.
- The box: `popup_wnd` of `!!ContraXBeta2_ControlBarPro.gib`'s `Window\ControlBarPopupDescription.wnd`, stored in
  `!!ContraCameoNamesTactical.gib` under the same name. The build stops if that archive is missing.
- fontTools is imported only inside `build_font` (Modern and Classic build without it).
- Searches with `rg` or the Grep tool, never `grep`. Game folders are read-only. Commits on branch
  `worktree-contra-cameo-names` only; install, merge and push only on the user's word.

## Review Focus

- The game asks Windows for "CCN Tip Code" at normal weight: a wrong subfamily or weight class would make Windows hand
  back a stand-in font. Expected: name ID 2 `Regular`, OS/2 weight 400 (Task 1 `test_code_names`).
- Both tooltip fonts installed for the user at once: family, PostScript name and file must all differ from CCN Tip
  Mono's (Task 1 `test_code_distinct_from_chaos`).
- Contra's Control Bar Pro archive missing (the add-on removed, or a Contra update renames it): the Tactical build must
  stop before it writes anything, not ship Contra's stock box (Task 2 `test_tactical_needs_control_bar_pro`).
- Modern or Classic picking up the box or the font file by accident (Task 2 `test_build_classic` additions).
- A Tactical line of ours wider than the box: Google Sans Code is about 9% wider than Comic Shanns. Expected: every one
  of our lines at most 672 px, the box's 682 less its 10 px margin (Task 2 `test_build_tactical`).

---

### Task 1: tip_font builds a second font, CCN Tip Code

**Files:**
- Create: `tools/fonts/GoogleSansCodeNerdFontPropo-Regular.ttf`, `tools/fonts/GoogleSansCode-OFL.txt`,
  `tools/fonts/GoogleSansCode-README.md` (copied from the zip's `GoogleSansCodeNerdFontPropo-Regular.ttf`, `OFL.txt`,
  `README.md`; the session scratchpad's `gsc-font\` holds the extracted copies)
- Modify: `tools/tip_font.py`
- Test: `tests/test_tip_font.py`

**Interfaces:**
- Produces: `tip_font.CODE_FAMILY = "CCN Tip Code"`, `CODE_POSTSCRIPT = "CCNTipCode-Regular"`,
  `CODE_SOURCE` (path of the `.ttf` above), `CODE_FILE = "CCNTipCode.ttf"`;
  `popup_wnd(text: str, family: str = FAMILY) -> str`;
  `build_font(src: str = SOURCE, family: str = FAMILY, postscript: str = POSTSCRIPT, extra: dict = EXTRA,
  origin: str = "Comic Shanns Mono Nerd Font Propo") -> bytes` (name ID 3 is `f"{family}: Cameo Names tooltips, from
  {origin}"`; the Chaos call with no arguments returns the same font as today).

- [ ] **Step 1: Copy the three font files** into `tools/fonts/` under the names above.

- [ ] **Step 2: Write the failing tests** in `tests/test_tip_font.py`:
  - `PopupTests.test_family`: `tf.popup_wnd(self.WND, family=tf.CODE_FAMILY)` equals `self.WND` with each `BOX`
    replaced by `'    FONT = NAME: "CCN Tip Code", SIZE: 14, BOLD: 0;\r\n    HEADERTEMPLATE = "[NONE]";\r\n'`.
  - New class `CodeFontTests`, `setUpClass`: `cls.data = tf.build_font(tf.CODE_SOURCE, tf.CODE_FAMILY,
    tf.CODE_POSTSCRIPT, {}, "Google Sans Code Nerd Font Propo")`, `cls.font = TTFont(io.BytesIO(cls.data))`,
    `cls.src = TTFont(tf.CODE_SOURCE)`.
    - `test_code_names`: name IDs 1, 4 and 16 are each exactly `{"CCN Tip Code"}`; 6 is `{"CCNTipCode-Regular"}`; 2 is
      `{"Regular"}`; no record 1, 3, 4, 6 or 16 contains `"GoogleSans"`; record 0 contains
      `"Google Sans Code Project Authors"` and 13 contains `"SIL Open Font License"`; `font["OS/2"].usWeightClass` is
      400; `"CFF " not in font` and `"glyf" in font`.
    - `test_code_slots`: for each `(ch, cp)` in `tf.ICONS.values()`, `got[ord(ch)] == src[cp]`; ASCII 0x20-0x7E and
      `\xb7`, `\xd7` map to the source's own glyphs.
    - `test_code_small`: `len(self.data) < 200_000`.
    - `test_code_text_px`: `tf.text_px(self.font, "a") == 11` and `tf.text_px(self.font, "\xac") == 18` (0.60 em and
      0.923 em at 19 px).
    - `test_code_distinct_from_chaos`: `CODE_FAMILY`, `CODE_POSTSCRIPT` and `CODE_FILE` differ from `FAMILY`,
      `POSTSCRIPT` and `FONT_FILE`.

- [ ] **Step 3: Run them and watch them fail**

  Run: `python -I -m unittest discover -s tests -t . -p test_tip_font.py`
  Expected: errors `module 'tools.tip_font' has no attribute 'CODE_FAMILY'` and `popup_wnd() got an unexpected keyword
  argument 'family'`.

- [ ] **Step 4: Implement** the constants and the new parameters in `tools/tip_font.py`. `build_font` renames the CFF
  table's names only when the font has one (`"CFF " in font`), so a TrueType source works. Update the module docstring
  (two fonts: Chaos's from Comic Shanns, Contra's from Google Sans Code).

- [ ] **Step 5: Run the file again**

  Run: `python -I -m unittest discover -s tests -t . -p test_tip_font.py`
  Expected: OK, the existing `FontTests` included (Chaos's font unchanged).

- [ ] **Step 6: Commit**

```powershell
git add tools/fonts/GoogleSansCodeNerdFontPropo-Regular.ttf tools/fonts/GoogleSansCode-OFL.txt tools/fonts/GoogleSansCode-README.md tools/tip_font.py tests/test_tip_font.py
git commit -m "Tip font: a second font, CCN Tip Code (Google Sans Code NF Propo), for Contra's Tactical look"
```

### Task 2: Contra's Tactical archive carries the box and the font

**Files:**
- Modify: `build_contra_cameo_names.py`
- Test: `tests/test_contra.py`, `tests/test_tip_font.py` (`ImportTests`)
- Docs: `README.md` (Contra section), `docs/contra-cameo-names-install.md`,
  `docs/superpowers/specs/2026-12-04-contra-tip-font-design.md` (new "As built")

**Interfaces:**
- Consumes: Task 1's `CODE_*`, `popup_wnd(text, family)`, `build_font(src, family, postscript, extra, origin)`;
  existing `tip_font.WND_NAME`, `tip_font.text_px`, `tip_font.BOX_PX`, `tip_font.ICONS`.
- Produces: `build_contra_cameo_names.ctrl_bar_pro_path(contra_dir: str) -> str` =
  `<parent of contra_dir>\Addons\Control Bar Pro\<basename of contra_dir>\!!ContraXBeta2_ControlBarPro.gib`;
  `build(contra_dir, hd_gib, game_dir, out_path, style="modern", ctrl_bar_pro=None)`. For `"tactical"` it reads the box
  first (before the Contra reader and the pictures), adds `{WND_NAME: popup_wnd(box, CODE_FAMILY)}` to the archive's
  files and writes `build_font(CODE_SOURCE, CODE_FAMILY, CODE_POSTSCRIPT, {}, "Google Sans Code Nerd Font Propo")` as
  `CODE_FILE` next to `out_path`. Other looks are unchanged.

- [ ] **Step 1: Write the failing tests**
  - `tests/test_contra.py`, `OutputNameTests.test_control_bar_pro_path`:
    `bcc.ctrl_bar_pro_path(r"X:\ZH\GLM\Contra\10.0.2 Beta 2 Patch 1")` (and the same with a trailing `\`) equals
    `r"X:\ZH\GLM\Contra\Addons\Control Bar Pro\10.0.2 Beta 2 Patch 1\!!ContraXBeta2_ControlBarPro.gib"`, and our
    Tactical output name sorts before `"!!contraxbeta2_controlbarpro.gib"` (lower case).
  - `ContraInstalledTests.test_tactical_needs_control_bar_pro`: `build(..., out, "tactical",
    ctrl_bar_pro=<tmp>\missing.gib)` raises `FileNotFoundError`, and neither `out` nor `CCNTipCode.ttf` exists after.
  - `ContraInstalledTests.test_build_classic` gains: `tip_font.WND_NAME` is not among the archive's names, and the temp
    folder holds only `classic.gib`.
  - `ContraInstalledTests.test_build_tactical` (builds `tactical.gib` in a temp folder):
    - the archive's `WND_NAME` text equals `tip_font.popup_wnd(<Control Bar Pro's copy>, tip_font.CODE_FAMILY)`, and
      each of its three `STATICTEXT` windows has `FONT` `NAME: "CCN Tip Code", SIZE: 14, BOLD: 0` and
      `HEADERTEMPLATE "[NONE]"`;
    - `CCNTipCode.ttf` sits next to it, and its character map has every character of the Tactical `Generals.str`
      from 0x20 up;
    - the `Generals.str` has `"\xac HP "` and no `"+ STRONG vs."` or `"- WEAK vs."` left;
    - every line of a `CCN_TIP:` text that holds an icon character (any of `tip_font.ICONS`) or starts with
      `Inside:` (after spaces) is at most `tip_font.BOX_PX - 10` px by `tip_font.text_px` with the built font; more
      than 900 such lines checked.
  - `tests/test_tip_font.py`, `ImportTests.test_modern_needs_no_fonttools`: also `import build_contra_cameo_names`.

- [ ] **Step 2: Run them and watch them fail**

  Run: `python -I -m unittest discover -s tests -t . -p test_contra.py -k control_bar_pro -k build_tactical -k build_classic`
  Expected: `AttributeError: ... 'ctrl_bar_pro_path'`, `TypeError: build() got an unexpected keyword argument
  'ctrl_bar_pro'`, and `test_build_tactical` failing on the missing `WND_NAME`.

- [ ] **Step 3: Implement** `ctrl_bar_pro_path` and the `build` change in `build_contra_cameo_names.py`; `main` prints
  `Wrote <folder>\CCNTipCode.ttf (install for your user)` for Tactical; the module docstring names the box and font.

- [ ] **Step 4: Run the Contra and tip font tests, then the whole suite**

  Run: `python -I -m unittest discover -s tests -t . -p test_contra.py`, then
  `python -I -m unittest discover -s tests -t .`
  Expected: OK both times.

- [ ] **Step 5: Rebuild and compare.** Build the three Contra looks (`python -I build_contra_cameo_names.py --style
  <look>`) and Chaos's three (`python -I build_cameo_names.py --style <look> --out .superpowers\tipcode-chaos\<look>.gib`).
  Expected: Contra Modern and Classic SHA-256 equal to the Task 6 values; Chaos's three looks and
  `!!!!!!ChaosTipFont.gib` equal to `.superpowers\contra-baseline-a0eebf5\`. Note the Tactical size and hash and the
  widest line of ours (px).

- [ ] **Step 6: Docs.**
  - `README.md` Contra section: Tactical's tooltips draw in its own Google Sans Code font with the Chaos Tactical icons
    (installed for your user).
  - `docs/contra-cameo-names-install.md`: a "Tactical tooltip font (2026-12-04)" section (the user's words, the 11
    icons, GenArial 8 today via Contra's `LabelSmall`, the box inside the Tactical archive and why that sort order
    works, fallback letters without the font); an install step for `dist\CCNTipCode.ttf` like Chaos's step 5 with
    `'CCN Tip Code (TrueType)'`; the next checklist number: Contra Tactical on, tooltips in Google Sans Code with heart
    HP, clock Build, crosshair Range, bomb Dmg, `→` on upgrade arrows, ▲ / ▼ STRONG / WEAK, `·` dots, nothing a box or a
    `¤ ¦ ¨` letter, no line of ours wraps; a Results line.
  - The spec's "As built": files, font size in bytes, widest line, hashes, test count.

- [ ] **Step 7: Commit**

```powershell
git add build_contra_cameo_names.py tests/test_contra.py tests/test_tip_font.py README.md docs/contra-cameo-names-install.md docs/superpowers/specs/2026-12-04-contra-tip-font-design.md
git commit -m "Contra Cameo Names Tactical: Google Sans Code tooltip font with the Chaos icons (box in the archive)"
```

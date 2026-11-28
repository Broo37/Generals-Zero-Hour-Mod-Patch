# Chaos Cameo Names Classic + Icons Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Star / lightning / up-arrow icons on General's Power, superweapon and paid-upgrade buttons in both looks,
and a second add-on `dist\!!ChaosCameoNamesClassic.gib` whose captions are Tiny5 pixel capitals on a dark band.

**Architecture:** `tools/cameo_names.py` classifies buttons into icon kinds in `collect()`, gains a classic painter
next to `paint()`, and `build_files()` takes a style. `build_cameo_names.py` gets `--style modern|classic`. The two
archives share every INI byte; only the picture sheets differ.

**Tech Stack:** Python 3, Pillow (TrueType with `fontmode = "1"`), unittest. Not a git repo: no commit steps.

**Spec:** `docs/superpowers/specs/2026-11-27-cameo-names-classic-design.md`

## Global Constraints

- Picture stays 120 x 96 (`CELL`); icon size 13% of height; icon badge top right exactly as in `paint()` today.
- Icon precedence: build kind (house/soldier/tank/jet), then "Superweapon", then "General", then "Upgrade", else none.
- Classic: Tiny5 at pixel size 8 (capitals 5 px), no smoothing, capitals only; laid out on a 60 x 48 grid, drawn at
  2x; line width incl. its 1 px right shadow <= 58; centred with x0 = (60 - w) // 2 (so >= 1); line step 6; last
  line's capitals end on grid row 46; band = black alpha 150 from grid row (top - 1) to the bottom.
- Chaos files are only read. Same internal file names in both archives. Text search: `rg`/Grep only, never grep.

## Review Focus

1. A character in a name that Tiny5 draws as nothing: every character used by Chaos names must draw pixels (Task 2).
2. A hand-break word that fits on a line must stay whole, no stray hyphen (Task 2: FORTIFICATION).
3. A 5-line name: caption must stay inside the picture and below the icon badge (Task 2, all Chaos names).
4. Both add-ons switched on by mistake: the two archives must have byte-identical INI files, so the game shows one
   consistent look (Task 3).
5. The power strip borrows the General's Powers picture at your level: hidden PURCHASE_SCIENCE buttons (MOAB) must
   carry the star too (Task 1).

---

### Task 1: Icon kinds (both looks)

**Files:** Modify `tools/cameo_names.py` (`icon_mask`, `collect`); test `tests/test_cameo_names.py`.

**Interfaces (produces):**
- `BUILD_KINDS = ("Building", "Infantry", "Aircraft", "Vehicle", "Other")`
- `icon_mask(kind, size)` also draws `"General"`, `"Superweapon"`, `"Upgrade"` (None for "", "Other").
- `collect(chaos)`: `Entry.kind` is a build kind for build buttons, else one of the three new kinds or "".

- [ ] **Step 1: Write the failing tests.** Extend `FAKE_INI`: `Object SWSite` (`KindOf = STRUCTURE FS_SUPERWEAPON`,
  a module line `SpecialPowerTemplate = SP_Nuke`); `SpecialPower SP_Nuke` (no RequiredScience); `SpecialPower SP_Para`
  (`RequiredScience = SCIENCE_Foo`); `Upgrade Up_Paid` (`BuildCost = 500`), `Upgrade Up_Free` (`BuildCost = 0`);
  buttons added to `TankSet`: `Cmd_Nuke` (SPECIAL_POWER, SP_Nuke), `Cmd_UpPaid` (PLAYER_UPGRADE, Up_Paid),
  `Cmd_UpFree` (OBJECT_UPGRADE, Up_Free); to `ShortSet`: `Cmd_Para` (SPECIAL_POWER_FROM_SHORTCUT, SP_Para); all with
  TextLabel/ButtonImage from the existing fake strings/pictures. Assert kinds: `Cmd_Nuke` "Superweapon", `Cmd_Para`
  "General", `Cmd_Sci` and `Cmd_SciNoName` "General", `Cmd_UpPaid` "Upgrade", `Cmd_UpFree` "", `Cmd_Stop` "",
  `Cmd_BuildTank` "Vehicle". Update `test_every_button_of_used_sets`, `test_general_powers_named_from_science`,
  `test_general_power_without_science_name_uses_its_label` and `test_unused_buttons_left_out` to the new kinds/list.
  `PaintTests.test_new_icons_drawn`: `paint(gray 60x48, "X", k)` for each new kind has a white pixel (>240) and a dark
  one (<100) in the top-right 20 x 20. Real data (`CameoBuildTests.test_collect_matches_list`): count build kinds as
  `sum(e.kind in cn.BUILD_KINDS)` == 745; `Counter` of the rest == {"Superweapon": 26, "General": 299, "Upgrade": 147};
  `Lazr_Command_CruiseMissile` and `Command_FireLaserUplinkCannonFromShortcut` "Superweapon";
  `Lazr_Command_ParadropFromShortcut`, `Lazr_Command_PurchaseScienceParadrop1`,
  `Command_FAKECOMMAND_PurchaseScienceMOAB`, `Airf_Command_PurchaseScienceB1Lancer` "General";
  `Command_SpySatelliteScanFromShortcut` and `Command_Stop` "".
- [ ] **Step 2: Run** `python -I -m unittest discover -s tests -t . -p test_cameo_names.py` - expect the new
  assertions to FAIL.
- [ ] **Step 3: Implement.** Superweapon powers = lowercase `SpecialPowerTemplate` values found in the lines of any
  Object whose `_first(..., "KindOf")` contains `FS_SUPERWEAPON`. General = `PURCHASE_SCIENCE`, or the button's
  SpecialPower has a `RequiredScience` (via `_first`) other than "None". Upgrade = PLAYER_UPGRADE/OBJECT_UPGRADE whose
  `_first(Upgrade, ..., "BuildCost")` parses to > 0. Icon shapes on the 0..1 grid (user-approved in the previews):
  star = 10-point polygon, centre (.5, .54), outer radius .5, inner .42 x outer, first point straight up; lightning =
  `[(.62,0),(.16,.58),(.46,.58),(.32,1),(.84,.38),(.54,.38),(.72,0)]`; up arrow =
  `[(.5,.02),(.95,.5),(.68,.5),(.68,.98),(.32,.98),(.32,.5),(.05,.5)]`.
- [ ] **Step 4: Run** the same command - expect OK.

### Task 2: Classic painter (Tiny5)

**Files:** Create `tools/fonts/Tiny5.ttf` (copy of the session's `scratchpad\dl_fonts\Tiny5.ttf`, from
google/fonts `ofl/tiny5`) and `tools/fonts/OFL.txt` (google/fonts `ofl/tiny5/OFL.txt`); modify `tools/cameo_names.py`;
test `tests/test_cameo_names.py`.

**Interfaces (produces):**
- `CLASSIC_FONT` (path to Tiny5.ttf), `CLASSIC_PX = 8`, `GRID = (60, 48)`, `LINE_STEP = 6`, `MAX_LINE = 58`,
  `BAND_ALPHA = 150`, `BREAKS = {"COUNTERMEASURES": 7, "FUNDAMENTALIST": 8, "COMMUNICATIONS": 7, "DECONSTRUCTION": 2,
  "FLAMETHROWER": 5, "SHARPSHOOTER": 5}` (index of the break inside the word).
- `classic_width(text: str) -> int`: grid columns from x=0 to the last lit column, plus 1 for the shadow.
- `classic_lines(name: str) -> list[str]`; `paint_classic(img, name, kind) -> Image` (RGB, `CELL`).
- `_badge(base_rgba, kind) -> base_rgba`: the icon badge, shared by `paint()` and `paint_classic()`.

- [ ] **Step 1: Write the failing tests.** `ClassicTests`: `classic_lines` gives `["BATTLEMASTER"]`,
  `["MOTHER OF", "ALL BOMBS"]`, `["SPY SATELLITE"]`, `["FORTIFICATION"]` (no hyphen), `["COUNTER-", "MEASURES"]`,
  `["DE-", "CONSTRUCTION"]`, `["RIDER 2 TEST |", "ANTI-INFANTRY", "GUN"]`; `classic_width("BATTLEMASTER") == 58`.
  `paint_classic(gray 60x48, "Nuke Cannon", "Vehicle")`: size CELL; pixel (2, 2) untouched gray; a white pixel and a
  black pixel in rows 84..93; pixel (0, 95) darker than gray (band); columns 0-1 hold no white (margin); badge as in
  `test_paint_size_strip_icon`. Real data (skipUnless HAVE_CHAOS, names from `collect`): every character used by any
  name except space draws pixels in Tiny5; for every name every line `classic_width <= 58`, the caption top grid row
  `48 - 1 - 6 * n + 1 >= 10` (below the badge), and the line counts are `{1: 358, 2: 447, 3: 70, 4: 7, 5: 1}`.
- [ ] **Step 2: Run** the cameo tests - expect FAIL (`classic_lines` missing).
- [ ] **Step 3: Implement.** `classic_lines`: capitals; split words on spaces, then after each "-"; a part wider than
  `MAX_LINE` splits at its `BREAKS` index with "-" appended to the first half, else (safety net) at the longest prefix
  that fits with "-"; greedy fill, parts of one word join without a space. `paint_classic`: picture LANCZOS to CELL;
  band and badge; each line rendered at grid scale into a "1" image with `fontmode = "1"`, offset so the top of "H" is
  row 0; white = lit pixels, shadow = (x+1, y) where not lit; drawn as 2 x 2 blocks, shadow first, white on top.
  Refactor the badge code out of `paint()` into `_badge` without changing `paint()`'s output.
- [ ] **Step 4: Run** all cameo tests - expect OK (the existing `PaintTests` prove `paint()` is unchanged).

### Task 3: Two styles in the build

**Files:** Modify `tools/cameo_names.py` (`build_files`), `build_cameo_names.py`; test `tests/test_cameo_names.py`.

**Interfaces:**
- Consumes `paint`, `paint_classic`. Produces `PAINTERS = {"modern": paint, "classic": paint_classic}`;
  `build_files(chaos, style="modern")`; `build(chaos_dir, game_dir, out_path, style="modern")`;
  `CLASSIC_OUT = dist\!!ChaosCameoNamesClassic.gib`; CLI `--style modern|classic` (default out per style).

- [ ] **Step 1: Write the failing tests.** In `CameoBuildTests.setUpClass` also build the classic archive into the
  same temp dir. `test_classic_same_ini_files`: both archives' `CommandButton.ini` and `CCN_CameoNames.ini` are
  byte-equal and the entry name lists are equal; `test_classic_sheets_differ`: sheet `CCN_Cameos_00.tga` bytes
  differ; `test_classic_stop_caption`: the classic `Command_Stop` picture has white and near-black pixels in rows
  84..93 and its top-right 18 x 18 matches the plain picture (same check as `test_stop_button_named_without_icon`);
  `test_output_names`: basename of `CLASSIC_OUT` is `!!ChaosCameoNamesClassic.gib`.
- [ ] **Step 2: Run** - expect FAIL. **Step 3: Implement.** **Step 4: Run all tests**
  `python -I -m unittest discover -s tests -t .` - expect OK.

### Task 4: Build, look, install, notes

- [ ] **Step 1:** `python -I build_cameo_names.py` and `python -I build_cameo_names.py --style classic`; both print the
  same button and picture counts.
- [ ] **Step 2:** Render `previews/cameo-names-classic-final.png` from both archives (Battlemaster, ICBM fire,
  Laser Cannon, Para Drop 1, MOAB, Spy Satellite, a paid upgrade, the 5-line name) and look at it: no clipped letters,
  icons as specified.
- [ ] **Step 3: Install** (game and GenLauncher closed, elevated copy, compare hashes): back up the installed modern
  archive to `dist\backup\!!ChaosCameoNames.2026-11-27.gib`; copy the modern archive over it; copy the classic one to
  `Addons\Chaos Cameo Names Classic\1\`; back up `GenLauncherCfg.yaml` and add a copy of the "Chaos Cameo Names" list
  item right after it with both `Name:` lines = `Chaos Cameo Names Classic` and the outer `IsSelected: false`.
- [ ] **Step 4:** Update `docs/cameo-names-install.md` (two add-ons, never both on, icons, new checklist rows) and the
  project memory.

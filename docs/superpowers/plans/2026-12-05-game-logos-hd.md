# Game Logos in HD Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** HD general badges (redrawn at 8x) and the sides' 388 px crests, made by one shared module, used by the Unit
Lookup page and exported as PNGs to `dist\logos\`.

**Architecture:**
- `tools/game_logos.py` holds pure image functions (recognise a symbol badge, redraw it, put a crest on a redrawn
  tile, crisp fallback) and thin Chaos readers (badge name, crest, HD badge).
- `Chaos.picture` learns to keep transparency and to look in `data\english\art\textures\`.
- `tools/unit_lookup.py` and a new `build_game_logos.py` consume the module.

**Tech Stack:** Python 3.14, Pillow, unittest.

**Spec:** `docs/superpowers/specs/2026-12-05-game-logos-hd-design.md`

## Global Constraints

- Work in the worktree `D:\PROJECTFILE\Project_AI\cnc-generals\.claude\worktrees\unit-lookup-design`, branch
  `unit-lookup-design`.
- **Tests:**
  - Full suite: `python -I -m unittest discover -s tests -t .`
  - One file: add `-p <file>`.
- **Line endings:** every file is stored byte for byte (`* -text`).
  - `tools/cameo_names.py`, `tools/unit_lookup.py` and `build_unit_lookup.py` are CRLF: edit them by script (LF in,
    CRLF out), never with a tool that rewrites line endings.
  - Tests, docs, DESIGN.md and `.impeccable/*` are LF.
  - New files: CRLF for `tools/*.py` and `build_*.py` (match their neighbours), LF for tests and docs.
  - Write bytes, never `write_text` (on Windows it writes CRLF).
- No Chaos or EA pictures in the repo: `dist\` stays git-ignored, and no picture bytes go in tests or docs.
- Search with `rg` or the Grep tool, never `grep`.
- Sizes from the spec:
  - HD badge 192x176 (8x the 24x22 source).
  - Page badge 96x88 (4x).
  - Page crest 96 px tall.
  - Exported crest 388 px, as the game has it.
- Symbol badge rule: at least 75% of the inner pixels (no outer 1-pixel bevel ring) are near-black (brightest channel
  below 40) or near their row's tile colour (sum of channel differences below 60). The row's tile colour is the
  median of that row's inner pixels whose brightest channel is at least 90.
- Crest picture names: USA `SAFactionLogoLg_US`, China `SNFactionLogoLg_China`, GLA `SUFactionLogoLg_GLA`.
- Export names: `badge-<Side>.png` (the PlayerTemplate's Side, e.g. `badge-AmericaLaserGeneral.png`,
  `badge-America.png`) and `crest-USA.png`, `crest-China.png`, `crest-GLA.png`.

## Review Focus

1. **A side's crest picture is missing** (another Chaos or game version): the side pill falls back to the base
   general's HD badge, and a base general's badge falls back to crisp pixels. Nothing crashes. Tested in Tasks 3
   and 4.
2. **A badge sheet is missing or the MappedImage points nowhere:** that general has no badge (None) and the page and
   export skip it. Tested in Tasks 3 and 5.
3. **A crest that is not square** (China's is 388x387): it is centred and fits inside the tile without stretching.
   Tested in Task 2.
4. **Existing pictures must not change:** RGB pictures from `Chaos.picture` stay byte-identical after the alpha
   change; the Cameo Names and Unit Lookup suites keep passing. Tested in Task 1.
5. **A badge with no tile-coloured pixels in a row** (the symbol spans the row): the row's colour comes from its
   neighbours, not from black. Tested in Task 2.

---

### Task 1: `Chaos.picture` keeps transparency and reads the english textures

**Files:**
- Modify: `tools/cameo_names.py` (`Chaos.picture`, about line 531)
- Test: `tests/test_game_logos.py` (new)

**Interfaces:**
- Produces: `Chaos.picture(md, alpha=False)`. With `alpha=True` it returns RGBA; otherwise RGB as today. It looks
  for `art\textures\<stem>.tga/.dds`, then `data\english\art\textures\<stem>.tga/.dds`, in each archive in order.

- [ ] **Step 1: Write the failing tests** in `tests/test_game_logos.py`, class `PictureTests`. Build a temporary
  folder holding one `.big` made with `tools.bigfile.write_big`, with a 4x4 RGBA TGA at
  `Data\English\Art\Textures\LogoSheet.tga` (left half opaque red, right half alpha 0). Make the Chaos by
  `cn.Chaos.__new__`, then set `_dirs=(tmp,)`, `_arch=None`, `_sheets={}`.
  - `test_reads_english_textures_with_alpha`:
    `chaos.picture({"Texture": "LogoSheet.tga"}, alpha=True)` is mode `"RGBA"`, size 4x4, `getpixel((0, 0)) ==
    (255, 0, 0, 255)` and `getpixel((3, 0))[3] == 0`.
  - `test_rgb_by_default`: the same call without `alpha` is mode `"RGB"`, and `getpixel((0, 0)) == (255, 0, 0)`.
  - `test_coords_crop_with_alpha`: with `Coords = "Left:2 Top:0 Right:4 Bottom:2"` and TextureWidth/Height 4, the
    crop is 2x2 and fully transparent.
- [ ] **Step 2: Run** `python -I -m unittest discover -s tests -t . -p test_game_logos.py`.
  Expected: FAIL (`KeyError ... not found`, or `picture() got an unexpected keyword argument 'alpha'`).
- [ ] **Step 3: Implement.** Cache sheets as RGBA, add the english path after `art\textures\`, crop, then
  `.convert("RGB")` unless `alpha`.
- [ ] **Step 4: Run** the step 2 command, then
  `python -I -m unittest discover -s tests -t . -p test_cameo_names.py` and
  `python -I -m unittest discover -s tests -t . -p test_unit_lookup.py`.
  Expected: all OK (the real-Chaos picture tests pass unchanged).
- [ ] **Step 5: Commit** `tools/cameo_names.py tests/test_game_logos.py`: "Chaos.picture: transparency on request,
  and Zero Hour's english textures".

### Task 2: HD badge image functions

**Files:**
- Create: `tools/game_logos.py` (CRLF)
- Test: `tests/test_game_logos.py`

**Interfaces:**
- Produces (all take and return PIL images; `k` defaults to 8):
  - `is_symbol_badge(img) -> bool`: the 75% rule from Global Constraints.
  - `tile_rows(img) -> list[tuple]`: each inner row's tile colour, a missing row filled by linear interpolation
    between its nearest known rows (nearest one at the ends).
  - `redraw_symbol_badge(img, k=8) -> Image` (RGBA, opaque):
    - Tile: the `tile_rows` strip blown up bicubic, plus four crisp bevel bands `k` px wide in the median colours of
      the top row, left column, right column and bottom row.
    - Symbol: the brightest-channel map of the inner pixels (the ring set to 255) blown up bicubic, a small blur
      (radius about k/5), and a cut at the midpoint of 40 and 90 with a soft edge about ±10 levels wide. It is filled
      with the median colour of the inner pixels darker than 40.
  - `tile_with_crest(img, crest, k=8) -> Image` (RGBA, opaque): the redrawn tile (same tile code, no symbol), with
    `crest` (RGBA) shrunk LANCZOS to fit inside the bevel keeping its aspect, centred, alpha-composited.
  - `crisp(img, k=8) -> Image`: NEAREST k-times, RGBA.
  - `hd_from(img, crest=None, k=8) -> Image`: `redraw_symbol_badge` if `is_symbol_badge`, else `tile_with_crest`
    when a crest is given, else `crisp`.

- [ ] **Step 1: Write the failing tests**, class `ImageTests`, with helpers in the test file:
  - `_symbol_badge()`: a 24x22 RGB image.
    - Inner rows fade from (0, 120, 185) at row 1 to (0, 60, 100) at row 20.
    - Bevel: top row and left column (250, 250, 250); right column and bottom row (75, 75, 75).
    - Symbol: a black (10, 10, 10) square at x 8-15, y 7-14.
  - `_full_row_badge()`: the same with row 10 black from x 1 to x 22.
  - `_noisy_badge()`: `random.Random(1)` colours, each channel from 90 to 255, so nothing is dark.
  - `_crest()`: an RGBA 100x99 (not square) image with an opaque red (220, 20, 20) disc in the centre, transparent
    corners.

  The tests:
  - `test_symbol_badge_recognised`: `is_symbol_badge(_symbol_badge())` is True; `_noisy_badge()` is False.
  - `test_redraw_size_symbol_and_tile`:
    - `out = redraw_symbol_badge(_symbol_badge())` has size (192, 176) and mode RGBA.
    - The symbol centre `(92, 84)` has max channel < 60.
    - The tile point `(32, 144)` is within a channel-difference sum of 30 of row 18's source colour.
    - Top-left bevel pixel `(3, 3)` has min channel >= 200.
  - `test_redraw_edge_is_soft`: along row y=84 from x=40 to 92, some pixel has a max channel strictly between the
    ink's and the tile's.
  - `test_row_without_tile_colour_uses_neighbours`: `tile_rows(_full_row_badge())[9]` (inner row 10) is within 30
    of the mean of rows 9 and 11, not black.
  - `test_noisy_badge_stays_crisp`: `hd_from(_noisy_badge()).convert("RGB")` equals
    `_noisy_badge().resize((192, 176), Image.NEAREST)` byte for byte.
  - `test_crest_on_tile`:
    - `out = hd_from(_noisy_badge(), crest=_crest())` has size (192, 176).
    - The centre `(96, 88)` is red: R > 150, G < 80.
    - `(3, 3)` is the top bevel colour.
    - The crest is not stretched: its red disc's width and height in the output differ by at most 3 px.
- [ ] **Step 2: Run** `python -I -m unittest discover -s tests -t . -p test_game_logos.py`.
  Expected: FAIL (`No module named 'tools.game_logos'`).
- [ ] **Step 3: Implement** the functions in `tools/game_logos.py` (module docstring: what the module is, that its
  pictures are never committed).
- [ ] **Step 4: Run** the step 2 command. Expected: OK.
- [ ] **Step 5: Commit** `tools/game_logos.py tests/test_game_logos.py`: "Game logos: HD general badges (tile
  redrawn, symbol re-cut) and crest tiles".

### Task 3: Chaos readers: badge name, crest, HD badge

**Files:**
- Modify: `tools/game_logos.py`, `tools/unit_lookup.py` (`badge_image` and `_BASE_SIDES` move out)
- Test: `tests/test_game_logos.py`

**Interfaces:**
- Consumes: Task 1's `Chaos.picture(md, alpha=...)`; Task 2's `hd_from`.
- Produces:
  - `BASE_SIDES = {"America": "USA", "China": "China", "GLA": "GLA"}`.
  - `CRESTS = {"USA": "SAFactionLogoLg_US", "China": "SNFactionLogoLg_China", "GLA": "SUFactionLogoLg_GLA"}`.
  - `badge_image(chaos, general) -> str | None`: moved unchanged from unit_lookup. `general` has `.template` and
    `.side`.
  - `side_logo(chaos, family) -> Image | None`: the RGBA crest. None when the MappedImage is missing or its sheet
    raises KeyError.
  - `hd_badge(chaos, general) -> Image | None`: None without a badge (or when its sheet is missing). The crest is
    passed only for a base side (`general.side in BASE_SIDES`).
  - `tools/unit_lookup.py` keeps working: `_BASE_SIDES = gl.BASE_SIDES` and `from tools.game_logos import
    badge_image` (or `gl.badge_image` at the one call site).

- [ ] **Step 1: Write the failing tests**, class `ChaosLogoTests`.
  - The fake: `cn.Chaos.__new__` with `ini` from `cn.parse_ini` and `picture = lambda md, alpha=False: ...`, which
    returns per Texture:
    - `Sym.tga`: `_symbol_badge()`.
    - `Crest.tga`: `_crest()`.
    - `Gone.tga`: raises KeyError.

    INI: two PlayerTemplates, `FactionGLA` (Side GLA, SideIconImage BadgeGLA) and `FactionGLAToxinGeneral` (Side
    GLAToxinGeneral, SideIconImage BadgeToxin). MappedImages: `BadgeGLA` and `BadgeToxin` on `Sym.tga`,
    `SUFactionLogoLg_GLA` on `Crest.tga`.

  The tests:
  - `test_side_logo`: `side_logo(chaos, "GLA")` is RGBA 100x99. `side_logo(chaos, "USA")` is None (no MappedImage).
    With `SUFactionLogoLg_GLA` on `Gone.tga` it is None.
  - `test_hd_badge`: both generals give 192x176. A General with SideIconImage on `Gone.tga` gives None, and so does
    one without SideIconImage.
  - `test_base_badge_gets_crest`: switch BadgeGLA to a noisy texture (`Noise.tga` -> `_noisy_badge()`). The GLA
    general's HD badge has a red centre; the Toxin general's (also switched to noise) is crisp, since it is not a
    base side.
  - `test_base_badge_without_crest_stays_crisp`: noisy BadgeGLA and no crest MappedImage: crisp.
  - Real Chaos, `@unittest.skipUnless(HAVE_CHAOS, ...)`, class `ChaosRealLogoTests`, generals from
    `ul.generals(chaos)`:
    - All 15 have an HD badge of 192x176.
    - `is_symbol_badge` on their 24x22 source is True for 12 and False exactly for Sides `America`, `China`, `GLA`.
    - `side_logo` for the 3 families is RGBA with height >= 380 and a transparent `(0, 0)`.
- [ ] **Step 2: Run** the test file. Expected: FAIL (`side_logo` / `hd_badge` not defined).
- [ ] **Step 3: Implement** in `tools/game_logos.py`. Patch `tools/unit_lookup.py` by script (CRLF): delete
  `badge_image`, import it from game_logos, and set `_BASE_SIDES = gl.BASE_SIDES`.
- [ ] **Step 4: Run** `-p test_game_logos.py` and `-p test_unit_lookup.py`. Expected: OK.
- [ ] **Step 5: Commit**: "Game logos: Chaos readers (badge, side crest, HD badge); unit_lookup uses them".

### Task 4: The Unit Lookup page shows the HD badges and crests

**Files:**
- Modify: `tools/unit_lookup.py` (`picture_uri`, `build_data`), `tests/test_unit_lookup.py` (`_fake`,
  `test_general_badges`, `test_general_without_badge`, `test_every_general_has_its_badge`)

**Interfaces:**
- Consumes: Task 3's `hd_badge`, `side_logo`.
- Produces: `data["generals"][i]["badge"]` is the index of a 96x88 picture. `data["sides"][family]` is the index of
  the crest at 96 px tall, or else the base general's HD badge (96x88). A family with neither is absent.
  `picture_uri(image, lossless=False)` accepts RGBA.

- [ ] **Step 1: Change the tests first:**
  - `_fake`'s `picture` becomes `lambda md, alpha=False:`, returning RGBA when `alpha`.
  - `test_general_badges`:
    - Decoded badge sizes are (96, 88); `data["sides"] == {"GLA": gla}` (no crest in the fixture: the base badge).
    - The `VP8L` line goes, unless Step 3 keeps lossless.
    - New `test_side_crest`: the same fixture plus `MappedImage SUFactionLogoLg_GLA` gives `data["sides"]["GLA"]`
      different from the GLA badge, with a decoded height of 96.
  - `test_every_general_has_its_badge` (real Chaos): every badge decodes to (96, 88); each side decodes to height
    96 and width at least 60.
- [ ] **Step 2: Run** `-p test_unit_lookup.py`. Expected: FAIL on the sizes.
- [ ] **Step 3: Implement** in `build_data`:
  - Badges: `picture_uri(gl.hd_badge(chaos, g).resize((96, 88), Image.LANCZOS), ...)`, keeping the existing dedupe
    by data address.
  - Sides: the crest from `gl.side_logo` shrunk to 96 px tall, else the base general's badge.
  - Format: build the real page both ways (lossless vs `quality=90`). Keep the smaller one unless it is visibly
    blotchy on a 4x zoom screenshot. Write the reason in `picture_uri`'s docstring.
  - Update `build_data`'s docstring ("sides": the side's crest, else its base general's badge).
- [ ] **Step 4: Run** `-p test_unit_lookup.py`, then the full suite. Expected: OK.
- [ ] **Step 5: Commit**: "Unit Lookup: HD general badges and the sides' crests".

### Task 5: Export `build_game_logos.py`

**Files:**
- Create: `build_game_logos.py` (CRLF, same shape as `build_unit_lookup.py`)
- Test: `tests/test_game_logos.py`

**Interfaces:**
- Consumes: `ul.generals(chaos)`, `gl.hd_badge`, `gl.side_logo`, `gl.CRESTS`.
- Produces:
  - `write_logos(chaos, out_dir) -> list[str]`: the written file names, sorted. Badges are 192x176 PNG and crests
    are PNG as the game has them. A general without a badge, or a side without a crest, is skipped.
  - `main()` with `--out` (default `dist\logos`), `--chaos` and `--game`. It prints the count and the folder.

- [ ] **Step 1: Write the failing tests**, class `ExportTests`:
  - `test_write_logos_fake`: a fake Chaos with the Task 3 INI plus the StartingBuilding, PlayableSide and
    DisplayName that `ul.generals` needs (reuse `_template` from test_unit_lookup if importable). In a temp dir it
    returns `["badge-GLA.png", "badge-GLAToxinGeneral.png", "crest-GLA.png"]`; each opens as PNG; the badges are
    192x176. With BadgeToxin on `Gone.tga`, `badge-GLAToxinGeneral.png` is skipped and nothing raises.
  - Real Chaos (skip unless HAVE_CHAOS): `write_logos` into a temp dir writes 18 files (15 badges + 3 crests).
- [ ] **Step 2: Run** the test file. Expected: FAIL (`No module named 'build_game_logos'`).
- [ ] **Step 3: Implement** `build_game_logos.py`. Its docstring says the pictures are Chaos's and EA's, built from
  the user's install, never committed.
- [ ] **Step 4: Run** the test file. Expected: OK.
- [ ] **Step 5: Commit**: "build_game_logos.py: the HD logo set as PNGs in dist\logos".

### Task 6: Docs, build, look

**Files:**
- Create: `docs/game-logos.md` (LF): what the set is, how to build it, the file names, where the pictures come from
  (the spec's recon in 5 lines), never committed, rebuild after a Chaos update.
- Modify:
  - `docs/unit-lookup.md`: the Me line, the card table's side pill (the side's crest), and a Results line with the
    new size and test count.
  - `DESIGN.md`: The Badge, Not Colour Rule now says HD badges (redrawn from the game's 24x22) and the crest in the
    side pill.
  - `.impeccable/design.json` (the same rule's body).
  - `.impeccable/surfaces/tools-unit-lookup-page-html.md` (the Sides line).

- [ ] **Step 1:** Build: `python -I build_unit_lookup.py` and `python -I build_game_logos.py`.
  Expected: 15 generals, 735 cards, and 18 logo files.
- [ ] **Step 2: Look.**
  - Draw a sheet of all 15 HD badges and 3 crests from `dist\logos\` into `.impeccable/review/hd-final.png` and
    read it: no mangled badge.
  - With Playwright at 320 wide on the served `dist`: the picker, a result row, a card's side pill and Fielded by.
    Check there's no sideways overflow on any card and no page errors.
- [ ] **Step 3:** Edit the docs listed above (LF, bytes).
- [ ] **Step 4:** Run the full suite. Expected: OK, count noted in the Results line.
- [ ] **Step 5: Commit**: "Game logos: docs, design rule, results".

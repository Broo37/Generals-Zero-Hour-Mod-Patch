# Chaos Cameo Names Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `dist\!!ChaosCameoNames.gib`: new 120 x 96 build-button pictures with name + kind icon for every
listed build button, a MappedImage file naming them, and Chaos's `CommandButton.ini` pointed at them.

**Architecture:** `tools/cameo_names.py` (read Chaos/base INI, collect entries, paint, lay out sheets, write INI,
patch CommandButton.ini) and `build_cameo_names.py` (CLI). Chaos's archives are only read.

**Tech Stack:** Python 3 stdlib, Pillow, unittest. Not a git repo: no commit steps.

**Spec:** `docs/superpowers/specs/2026-11-20-cameo-names-design.md`

## Global Constraints

- Picture 120 x 96; name font = 15% of height (two lines if one needs < 80% of that); icon = 13% of height.
- Chaos files are never written; only `Data\INI\CommandButton.ini` is copied, with only `ButtonImage` values changed.
- Archive `!!ChaosCameoNames.gib` (sorts before `!Shw_ini.gib`, so its CommandButton.ini wins).
- Text search: `rg` or the Grep tool only, never grep.

## Review Focus

1. A button defined twice in Chaos's file: both copies must be repointed, or the later one silently wins.
2. A ButtonImage line with a trailing comment or odd spacing: only the value changes, bytes elsewhere stay.
3. Neighbouring pictures bleeding into each other when the game filters the sheet: 2 px gap between cells.
4. A picture whose sheet is only in the base game (not Chaos): loader falls back to the game's archives.
5. Two buttons with one picture and different names: separate new pictures.

---

### Task 1: tools/cameo_names.py

**Files:** Create `tools/cameo_names.py`, `tests/test_cameo_names.py`.

**Interfaces (produces):**
- `CELL = (120, 96)`, `TEXT = 0.15`, `ICON = 0.13`, `SHEET = 1024`, `PITCH = (122, 98)`, `PER_SHEET = 80`
- `paint(img, name, kind) -> Image (RGB, CELL)`; `fit(draw, name, width, target) -> (font, lines)`
- `layout(keys) -> {key: (sheet_index, left, top)}`; `sheet_name(i) -> "CCN_Cameos_%02d.tga"`
- `mapped_images_ini(images: [(image_name, sheet_index, left, top)]) -> str`
- `patch_buttons(ini_bytes, {button: image}) -> bytes` (raises `KeyError` for a button not found)
- `tga_bytes(img) -> bytes` (24-bit, uncompressed, bottom-left origin like Chaos's)
- `collect(chaos_dir, game_dir) -> (entries, skipped)`; entry: `button, name, kind, picture, md`

- [ ] Step 1: tests (offline): `test_patch_changes_only_value`, `test_patch_both_copies`, `test_patch_missing_raises`,
  `test_layout_inside_and_apart`, `test_mapped_images_ini_parses`, `test_paint_size_strip_icon`,
  `test_no_icon_for_other`, `test_two_lines_only_when_needed`, `test_tga_header`.
- [ ] Step 2: run `python -I -m unittest discover -s tests -t . -p "test_cameo_names.py"` → ImportError.
- [ ] Step 3: implement. Step 4: same command → OK.

### Task 2: build_cameo_names.py

**Files:** Create `build_cameo_names.py`; extend `tests/test_cameo_names.py`.

- [ ] Step 1: tests against Chaos: `test_collect_matches_list` (641 distinct general/name/picture entries, skipped =
  the hidden carrier Raptor), `test_archive_entries`, `test_buttons_file_only_images_changed`,
  `test_every_image_inside_its_sheet`, `test_tao_nuke_cannon`.
- [ ] Step 2: run → fails (no module). Step 3: implement `build(chaos_dir, game_dir, out)`. Step 4: → OK.
- [ ] Step 5: full suite `python -I -m unittest discover -s tests -t .` → OK; `python -I build_cameo_names.py`.
- [ ] Step 6: write `docs/cameo-names-install.md`.

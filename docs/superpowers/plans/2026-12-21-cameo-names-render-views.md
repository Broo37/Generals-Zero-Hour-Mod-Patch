# Cameo Names Render Views Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `render_unit.py ... --views` also writes a labelled 6-view sheet per unit, so Codex gets more knowledge of
the unit (its back and far side) when it redraws a button picture.

**Architecture:** `tools/w3d_render.py` gains a `VIEWS` table and `views_sheet(parts, team, files)`, which calls the
existing `render` once per view and pastes the six pictures with labels. `render_unit.py` gets a `--views` flag.

**Tech Stack:** Python 3.14, numpy, Pillow 12.3 (`ImageFont.load_default(size=...)`), unittest.

**Spec:** `docs/superpowers/specs/2026-12-21-cameo-names-render-views-design.md`

## Global Constraints

- Views, in this order: `front-left` (35, 45), `back-left` (125, 45), `back-right` (215, 45), `front-right` (305,
  45), `left side, low` (90, 15), `top` (35, 89) — (azimuth, elevation) in degrees.
- Each view 600 x 480 on `BACKGROUND`, 3 columns x 2 rows, a 40 px label strip above each view: sheet 1800 x 1040 RGB.
- Labels name the side facing the camera; +X = the unit's front, +Y = its left (W3D axes).
- The button-angle picture `<name>.png` does not change; the sheet is extra: `<name>_views.png`.
- Tests: `python -I -m unittest discover -s tests -t . -p "test_w3d_render.py"`; one python at a time (memory).
- Search with `rg` only, never grep; worktrees only under `.claude\worktrees\`.

## Review Focus

- A label naming the wrong side (anti-goal): pinned by Task 1 `test_view_labels_follow_camera`, which renders a box
  with a differently coloured face per side through the real `render`.
- A view that draws nothing (every triangle a glow or cut away from that angle): `views_sheet` raises `W3DMismatch`
  naming the view, not a bare "nothing drawn" (Task 1 `test_views_sheet_names_failed_view`).
- `--own-art --views`: 17 sheets named `<slug>_views.png` next to `<slug>.png`; checked by the Task 2 run (no unit
  test: about 4 minutes).
- Soldiers (T-pose) and flat buildings at the low view: drawn as they are; framing per view; checked by eye on the
  Task 2 run (Walking Stuka, Air Support Center, Flak Trooper).

---

### Task 1: View table and sheet

**Files:** Modify `tools/w3d_render.py` (after `render`), `tests/test_w3d_render.py`

**Interfaces:**
- Consumes: `render(parts, team, files, size, ss, azimuth, elevation) -> Image`, `Mesh`, `Part`, `BACKGROUND`,
  `W3DMismatch`.
- Produces: `VIEWS: list[tuple[str, float, float]]` (label, azimuth, elevation) as in Global Constraints;
  `views_sheet(parts, team, files, size=(600, 480)) -> PIL.Image.Image` (RGB, (3 * w, 2 * (h + 40))).

- [ ] **Step 1: Write the failing tests** in a new `ViewTests` class (uses `wr.ArtFiles([])`, no Chaos needed):
  - helper `box()`: a closed box x, y in [-10, 10], z in [0, 20] as 5 untextured `Part`s built like `quad` (two
    triangles each): front x=+10 red (1,0,0), back x=-10 blue (0,0,1), left y=+10 green (0,1,0), right y=-10 magenta
    (1,0,1), top z=20 white (1,1,1).
  - `test_view_table`: `[v[0] for v in wr.VIEWS] == ["front-left", "back-left", "back-right", "front-right",
    "left side, low", "top"]` and the (azimuth, elevation) pairs as in Global Constraints.
  - `test_view_labels_follow_camera`: for each view, `wr.render(box(), (200, 200, 200), files, azimuth=a,
    elevation=e)`; count pixels per face colour (red: r > 100, g < 40, b < 40; blue, green alike; magenta:
    r > 100, b > 100, g < 40). For a label containing `front` red > 2000 and blue < 50; `back` the other way;
    `left` green > 2000 and magenta < 50; `right` the other way; `top` white (all > 200) is the largest count.
  - `test_views_sheet`: `wr.views_sheet(box(), (200, 200, 200), files)` is RGB (1800, 1040); every view's panel
    (column c, row r: x 600c..600c+600, y 40 + 520r .. 520r + 520) has > 5 % non-`BACKGROUND` pixels.
  - `test_views_sheet_names_failed_view`: `wr.views_sheet([], ...)` raises `W3DMismatch` whose text contains
    `front-left`.
- [ ] **Step 2:** run the file, expect the 4 new tests to fail (`VIEWS` / `views_sheet` missing).
- [ ] **Step 3: Implement** `VIEWS` and `views_sheet` in `tools/w3d_render.py`: per view `render(...,
  azimuth=a, elevation=e)`, a `W3DMismatch` re-raised as `W3DMismatch(f"view {label}: {e}")`; label in
  `ImageFont.load_default(size=26)`, colour (40, 40, 40), at (12, 6) of its strip.
- [ ] **Step 4:** run the file, expect all tests to pass.
- [ ] **Step 5: Commit** `Cameo Names render views: view table + 6-view sheet`.

### Task 2: `render_unit.py --views`, docs

**Files:** Modify `render_unit.py`, `tests/test_w3d_render.py`, `docs/cameo-names-install.md` (Real-model pictures
section, "The tool" bullet), `README.md` (Own build pictures bullet)

**Interfaces:**
- Consumes: `views_sheet`, `object_parts(chaos, obj, files)`, `team_colour(chaos, obj)`, `render`.
- Produces: `render_unit.main(argv)` accepts `--views`; per job also writes `<name>_views.png` and prints one line
  `<name> views -> <path>`.

- [ ] **Step 1: Write the failing test** `UnitTests.test_main_writes_views`: `main(["AmericaAirControl", "--views",
  "--out", tmp])` returns 0; `AmericaAirControl.png` is (600, 480) RGB and `AmericaAirControl_views.png` is
  (1800, 1040) RGB.
- [ ] **Step 2:** run, expect FAIL (`unrecognized arguments: --views`).
- [ ] **Step 3: Implement:** `--views` flag; `main` loads `parts = wr.object_parts(chaos, obj, files)` once per job
  and draws both pictures from it (`render` for `<name>.png`, `views_sheet` for the sheet).
- [ ] **Step 4:** run the file, expect PASS; then `python -I render_unit.py --own-art --views --out <scratchpad>\views`:
  17 `<slug>.png` + 17 `<slug>_views.png`, no error; open the Walking Stuka, Air Support Center and Flak Trooper
  sheets and check the labels by eye (front-left = the button picture's angle).
- [ ] **Step 5: Docs:** install doc tool bullet gains `--views` (6 labelled views; future Codex briefs pass the
  sheet as a reference picture, 1 style picture then); README sentence `render_unit.py ... --views` adds a 6-view
  sheet. Commit `Cameo Names render views: render_unit.py --views, docs`.
- [ ] **Step 6:** whole suite file by file; final review (one fresh reviewer); then STOP: merge / push on the user's
  go (nothing to install).

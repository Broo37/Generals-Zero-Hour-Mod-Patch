# Strike Spot Marks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Mark every strike spot (4 base + far) with a small amber bullseye from map start, all game.
**Architecture:** One extra marker type and picture in `tools/markers.py`; one one-shot script per map in
`tools/patch_strikes.py`; shipped by `build_private.py`.
**Tech Stack:** Python 3, Pillow, unittest. **Spec:** `docs/superpowers/specs/2026-11-26-strike-warnings-design.md` (Addendum).

## Global Constraints
- Spot marker type `PRIVStrikeSpot`, diameter 150, texture `PRIV_StrikeSpot` (512x512 RGBA, dashed amber
  `(255, 190, 40, 220)` ring at 250/256 of the half size + centre dot), KindOf includes FS_FAKE and INERT, no SELECTABLE,
  no particle system. Script `PRIV Spot Markers`: active, one-shot, CONDITION_TRUE. Marker names `PRIV Spot Base k`,
  `PRIV Spot Far k`, team `team`.
- Tests: `python -I -m unittest discover -s tests -t .`

## Review Focus
1. A wall built on a spot must not be blocked → KindOf INERT asserted (Task 1).
2. Maps with no superweapon group (none today) still mark base spots if they have powers → test covers every map (Task 2).

### Task 1: spot marker INI and picture (`tools/markers.py`, `tests/test_markers.py`)
- Produces: `SPOT_TYPE = "PRIVStrikeSpot"`, `SPOT_TEXTURE = "PRIV_StrikeSpot"`, `SPOT_DIAMETER = 150`, `spot_tga() -> bytes`,
  `spot_ini() -> str`.
- [ ] Failing tests `test_spot_ini_fields` (name, FS_FAKE + INERT + UNATTACKABLE, no SELECTABLE, no ParticleSysBone,
  ShadowTexture/ShadowSizeX/Y 150, Model NVMBuggy_m) and `test_spot_tga` (512x512 RGBA, centre dot opaque amber,
  ring pixels amber, some ring gaps transparent) → RED → implement → GREEN.

### Task 2: mark the spots at map start (`tools/patch_strikes.py`, `tests/test_patch_strikes.py`)
- Produces: `SPOTS_SCRIPT = "PRIV Spot Markers"`, `spot_marks(path, buf) -> [(name, Spot)]` (base spots k=0..3 with
  terrain height, then the unique far waypoints of the map's groups in order).
- [ ] Failing test `test_spot_marks_at_map_start` (every map: one active one-shot script; actions are exactly one spawn
  per `spot_marks` entry, type `PRIVStrikeSpot`, team `team`, at the base spot coordinates / far waypoint) → RED →
  implement → GREEN.

### Task 3: ship it (`build_private.py`, `tests/test_build.py`, docs)
- [ ] Failing test: `Art\Textures\PRIV_StrikeSpot.tga` in the archive; `PRIVStrikeSpot` defined in the marker INI;
  `test_marker_types_exist` also covers spot spawns → RED → implement → GREEN; update `docs/private-tweaks-install.md`;
  full suite; rebuild dist.

### Task 4: final review (fresh reviewer), fix Critical/Important with RED→GREEN, report.

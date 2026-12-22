# Heavy Weapons Plant parked vehicles Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The 5 USA plants show a 1.4x Fan Truck on the War Factory's crane pad; the 3 GLA plants show a SCUD
Launcher under the Arms Dealer's shed.

**Architecture:** A new `tools/hwp_parked.py` makes the two renamed, scaled, turned model copies and their Draw
module, reusing the missile's W3D helpers in `tools/hwp_missile.py` (made parameter-driven, output byte-identical).
`tools/heavy_weapons_plant.py` adds the module to the USA / GLA plant Objects and ships the two models.

**Tech Stack:** Python 3, numpy, unittest; tools/w3d_render.py, tools/bigfile.py, tools/crazy_mod.py.

**Spec:** `docs/superpowers/specs/2026-12-22-heavy-weapons-plant-parked-design.md`

## Global Constraints

- Models: `Art\W3D\PRIVHWFANT.w3d` from Crazy's `Art\W3D\AVFanTruck.w3d` (49,937 B, 18 pivots, 12 meshes, 1
  animation chunk, 27 names), scale 1.4, turn -90 deg about Z, box centre (36.0, 24.2), bottom 0.8;
  `Art\W3D\PRIVHWSCUD.w3d` from the game's `Art\W3D\UVScudLchr.w3d` (137,220 B, 49 pivots, 26 meshes, no
  animation, 55 names), scale 1.0, turn +90 deg, centre (29.6, 27.2), bottom 0.0.
- Rename only in name fields: 0x101 name (+4, 16 B), 0x1F container (+24, 16 B), 0x701 name (+8) and hierarchy
  name (+24, 16 B each), 0x704 sub-object name (+4, 32 B). Texture names untouched.
- Box centre / bottom measured on the default-shown parts (module hide lines applied), HEADLIGHT meshes left out.
- Module tag `ModuleTag_PRIVHWPParked`; NONE states as the missile's; SCUD default adds `ShowSubObject = TURRET` and
  `HideSubObject = TURRETUP01 TURRETUP02`.
- Body check: first W3DModelDraw's first state (DefaultConditionState or ConditionState = NONE) shows `ABWarFact`
  (USA) / `UBArmDeal` (GLA), else `ParkedMismatch`.
- The China missile model and every non-USA/GLA-plant file stay byte-identical to the installed build 216D6962.
- Search with `rg` / the Grep tool only, never grep. Commits: repo noreply identity + the session's attribution lines.

## Review Focus

1. The engine's hide/show by name on the renamed model: `TURRETUP01` must still hit `PRIVHWSCUD.TURRETUP01` (the
   name after the dot), or the SCUD shows three missiles. Pinned by a renderer test (w3d_render mirrors the engine).
2. The vehicle on the exit path: the footprint must stay clear of the units' lane (USA y = -30, GLA y = -15, about
   10 each side). Pinned by a test on the built copies' boxes.
3. A Chaos update changing a factory's body or the SCUD's default hide lines: the build must stop, not draw wrong.
   Pinned by body-check tests and a test comparing the module lines with Chaos's SCUD block.
4. The Fan Truck unit's own model must not change (the plant ships it for the unit). Pinned by a byte comparison
   with Crazy's file.
5. Night maps show the SCUD's headlight cones (engine behaviour, not tested); stealth (Slth) camouflage covers the
   whole drawable (engine behaviour, not tested): in-game checks.

---

### Task 1: The two model copies

**Files:**
- Create: `tools/hwp_parked.py`
- Modify: `tools/hwp_missile.py` (helpers take parameters; defaults keep the missile's output)
- Test: `tests/test_hwp_parked.py` (ModelTests)

**Interfaces:**
- Produces: `ParkedMismatch(ValueError)`; `Parked` namedtuple with fields `side source source_size old_name model
  path name_count pivots meshes animations scale turn spot bottom body show_hide from_crazy`; `FAN`, `SCUD`,
  `PARKED = {"USA": FAN, "GLA": SCUD}`; `source(parked, chaos, crazy) -> bytes`; `parked_model(parked, data) -> bytes`;
  `shown_parts(parked, data) -> [wr.Part]` (default-shown parts, headlight beams out).
- hwp_missile gains: `_scaled(data, scale=SCALE)`, `_turned(data, move, turn=NOSE_UP)`, `_One(data, path=MODEL_PATH)`.

- [ ] **Step 1: Write ModelTests** (both models, via `subTest`): `test_source_layout` (size, pivots, meshes,
  animation count, name count in name fields), `test_names` (no old name outside 0x30-texture chunks; hierarchy / HLOD
  / containers / sub-objects carry the new name; counts), `test_textures_kept` (texture name set equal to the
  source's; SCUD keeps `UVScudLchr.tga`), `test_no_animation` (no 0x200; Fan size = source - its anim chunk),
  `test_spot` (box centre of `shown_parts` = spot +-0.05, bottom = bottom +-0.05), `test_same_shape_turned` (every vertex
  = R_z(turn) (source x scale) + one offset), `test_root_pivot_untouched`, `test_mesh_bounds_scaled`,
  `test_off_the_exit_path` (Fan box y min > -20; SCUD y min > -5), `test_refuses_other_sources` (extra byte, own
  output, one name changed).
- [ ] **Step 2: Run** `python -I -m unittest discover -s tests -t . -p "test_hwp_parked.py"`. Expected: errors, no
  module `hwp_parked`.
- [ ] **Step 3: Implement** `tools/hwp_parked.py` model part; parameterize the 3 hwp_missile helpers.
- [ ] **Step 4: Run** test_hwp_parked.py and test_hwp_missile.py. Expected: all pass (missile output unchanged).
- [ ] **Step 5: Commit** "Heavy Weapons Plant parked: the Fan Truck and SCUD model copies".

### Task 2: On the USA and GLA plants

**Files:**
- Modify: `tools/hwp_parked.py` (module text, body check, insertion), `tools/hwp_missile.py` (shared insertion
  helper), `tools/heavy_weapons_plant.py` (`PARKED_PLANTS`, `plant_object`, `build_files`),
  `build_heavy_weapons_plant.py` (docstring, sources)
- Modify tests: `tests/test_hwp_missile.py` (W3DModelDraw counts and the build-before test know the parked module),
  `tests/test_hwp_every_general.py` (plant diff strips the parked block)
- Test: `tests/test_hwp_parked.py` (DrawTextTests, PlantTests)

**Interfaces:**
- Consumes: Task 1's `Parked`, `PARKED`, `parked_model`, `source`.
- Produces: `MODULE_TAG = "ModuleTag_PRIVHWPParked"`; `draw_lines(parked) -> tuple`; `draw_block(parked, eol) -> str`;
  `check_body(parked, text) -> None`; `add_draw(parked, text) -> str`;
  `heavy_weapons_plant.PARKED_PLANTS = ("USA", "AirF", "SupW", "Lazr", "Armor", "GLA", "Demo", "Slth")`.

- [ ] **Step 1: Write tests.** DrawTextTests: `test_draw_block_text` (exact lines for each), `test_show_hide_is_chaos`
  (SCUD lines = Chaos's GLAVehicleScudLauncher default-state Show/Hide lines), `test_one_missile_shows` (renderer with
  the module's hide lines: WEAPONA01 shown, WEAPONB01 / WEAPONC01 not), `test_add_draw` (placement, CRLF/LF, refusal),
  `test_check_body` (real USA WarFactory.ini and GLA ArmsDealer.ini pass; other body / no draw raise; the other
  side's body raises), `test_best_match_states` (the factories' state sets + sold / post-collapse sets). PlantTests:
  `test_parked_plants` (= the USA + GLA rows), `test_plants_carry_their_module` (each USA/GLA plant once, its side's;
  China none; W3DModelDraw count = Chaos's + 1), `test_other_body_stops` (USA and GLA), `test_models_shipped`
  (equal `parked_model(source)`; `AVFanTruck.w3d` byte-equal to Crazy's; no `UVScudLchr.w3d`),
  `test_against_the_build_before` (dist\backup\2026-12-22-hwp-before-parked: only the 8 plant files differ, by
  exactly the block; plus the 2 models).
- [ ] **Step 2: Run** test_hwp_parked.py. Expected: the new tests fail / error (no draw_block, no PARKED_PLANTS).
- [ ] **Step 3: Implement**; update the two existing test files.
- [ ] **Step 4: Run** test_hwp_parked.py, test_hwp_missile.py, test_hwp_every_general.py, test_heavy_weapons_plant.py.
  Expected: pass.
- [ ] **Step 5: Commit** "Heavy Weapons Plant parked: on the USA and GLA plants".

### Task 3: Build, preview, docs

**Files:**
- Create: `previews/heavy-weapons-plant-parked-built.png`
- Modify: `docs/heavy-weapons-plant-install.md` (section, table rows, Build line, checks 33-38), `README.md` (plant
  row)

- [ ] **Step 1:** Copy the installed build (worktree `dist\!!ChaosHeavyWeaponsPlant.gib`, 216D6962) to
  `dist\backup\2026-12-22-hwp-before-parked\` before building.
- [ ] **Step 2:** `python -I build_heavy_weapons_plant.py`. Expected: writes the archive, lists the 2 new models.
- [ ] **Step 3:** Render the built copies on their factories (from the built archive) into the preview PNG; look
  at it.
- [ ] **Step 4:** Docs: install doc section "Parked vehicles (2026-12-22)", table rows, Build line (size, sha256),
  checks 33-38; README row.
- [ ] **Step 5:** Full suite file by file. Expected: only the known `test_real_layout` failure.
- [ ] **Step 6: Commit** "Heavy Weapons Plant parked: built preview, install doc + checks 33-38".

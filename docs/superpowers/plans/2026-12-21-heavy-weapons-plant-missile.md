# Heavy Weapons Plant Missile Look Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The 4 China Heavy Weapons Plants show the V4's missile standing nose-up, 2.3x its size, in the War Factory's main hall roof, hidden while the plant is built, sold or rubble.

**Architecture:** A new `tools/hwp_missile.py` makes a renamed, scaled, turned and moved copy of Chaos's `AVTmhwk_M.w3d` (same byte size apart from the dropped animation chunk) and the INI text of a second `W3DModelDraw` module. `tools/heavy_weapons_plant.py` adds that module to the 4 China plant Objects and ships the model in the existing plant archive. Nothing else changes.

**Tech Stack:** Python 3 (`struct`, `numpy` for the bounding box), the repo's `tools/w3d_render.py` W3D reader, `unittest` against the installed Chaos v49.

**Spec:** `docs/superpowers/specs/2026-12-21-heavy-weapons-plant-missile-design.md`

## Global Constraints

- Read Chaos's archives only; never write them. The build writes nothing when Chaos differs (raise, don't skip).
- Model name `PRIVHWMSL` (9 letters, same length as `AVTMHWK_M`, so every rename keeps the file size), file `Art\W3D\PRIVHWMSL.w3d`. This replaces the spec's first `PRIVHWP_Msl` (my call while planning; the spec is updated).
- Size 2.3x; missile bottom at height 28; centred on (-4, -27) in the War Factory's model space.
- Plants that get it: `Tank`, `China`, `Infa`, `Nuke` (every `PLANTS` row with side China). USA and GLA plant files stay byte-identical.
- The flying V4 missile stays Chaos's: the archive never ships `AVTmhwk_M.w3d`.
- Tests: `python -I -u -m unittest discover -s tests -t . -p "<file>"`. Full suite ~20 min: run it in the background with output to a file.
- PowerShell tool only (the Bash tool refuses commands here). Searches with `rg`, never `grep` (put that rule in any subagent prompt).
- Public repo: never commit `dist\`; commit with the repo-local noreply identity and the attribution lines.

## Review Focus

1. **Selling a plant**: `BuildAssistant` sets PARTIALLY_CONSTRUCTED + ACTIVELY_BEING_CONSTRUCTED while it sinks, then SOLD alone while the scaffold stays (EA `BuildAssistant.cpp` ~line 217). The missile must be NONE in both, or it pops back at full height. Pinned in Task 2 `test_best_match_states`.
2. **Snow, night, damaged plants**: those must still show the missile (best match falls back to the default). Same test, over every flag set of Chaos's War Factory draw.
3. **The engine ignores the root pivot's own transform** (`HTreeClass::Base_Update`: `Pivot[0].Transform = root`). Our renderer applies it, so a turn put there would look right in the preview and wrong in game. Pinned in Task 1 `test_root_pivot_untouched`.
4. **A pink missile**: the texture must be the game's own `avtomahawk_m.tga`. Task 1 `test_texture_is_the_games`, plus the existing `test_every_model_texture_shipped`.
5. **Team colour and the shadow in game**: the missile has a HOUSECOLOR mesh, so `OkToChangeModelColor = Yes`. Its shadow is the engine's and no test can see it: in-game check rows in Task 3.

---

### Task 1: The missile model

**Files:**
- Create: `tools/hwp_missile.py`
- Create: `tests/test_hwp_missile.py` (class `ModelTests`)

**Interfaces:**
- Produces:
  - `MissileMismatch(ValueError)`
  - `SOURCE = "Art\\W3D\\AVTmhwk_M.w3d"`, `SOURCE_SIZE = 18091`, `OLD_NAME = b"AVTMHWK_M"`, `MODEL = "PRIVHWMSL"`, `MODEL_PATH = "Art\\W3D\\PRIVHWMSL.w3d"`, `NAME_COUNT = 15`, `SCALE = 2.3`, `SPOT = (-4.0, -27.0)`, `BOTTOM = 28.0`
  - `missile_model(data: bytes) -> bytes`
  - `chaos_source(chaos) -> bytes`: `SOURCE` from `w3d_render.ArtFiles.for_chaos(chaos)`, or `MissileMismatch` when it is missing

- [ ] **Step 1: Save the current plant build as the "before" archive** (Task 2's comparison uses it)

Run: `python -I build_heavy_weapons_plant.py`, then copy `dist\!!ChaosHeavyWeaponsPlant.gib` to `dist\backup\2026-12-21-hwp-before-missile\`.
Expected: sha256 starts `5E77DBE7` (the installed plant, cookie texture fix). If it differs, stop and find out why first.

- [ ] **Step 2: Write the failing tests** in `tests/test_hwp_missile.py`. `setUpClass` builds `cn.Chaos(CHAOS_DIR, GAME_DIR)`, `src = hwp_missile.chaos_source(chaos)`, `out = hwp_missile.missile_model(src)`. The helper `_parts(data)` runs `w3d_render.load_model(reader, "PRIVHWMSL")`, where `reader.read(path)` returns `data` for `art\w3d\privhwmsl.w3d` (case-blind).

```python
def test_source_layout(self):            # Chaos's missile as the build expects it
    self.assertEqual(len(self.src), 18091)
    self.assertEqual(len(re.findall(rb"(?i)avtmhwk_m", self.src)), 17)      # 15 + 2 in the animation chunk
def test_names(self):
    self.assertEqual(re.findall(rb"(?i)avtmhwk", self.out), [])
    self.assertEqual(len(re.findall(rb"PRIVHWMSL", self.out)), 15)
    # HLOD name == HLOD hierarchy name == hierarchy name == every mesh container == "PRIVHWMSL";
    # sub-objects == ["PRIVHWMSL." + m for m in ("BOX04", "BOX03", "BOX02", "BOX01", "HOUSECOLOR04", "WEAPONA01")]
def test_no_animation(self):
    self.assertNotIn(0x200, [c for c, *_ in wr.chunks(self.out)])
    self.assertEqual(len(self.out), 18091 - 2060)
def test_stands_in_the_bay(self):
    v = np.vstack([p.verts for p in _parts(self.out)])
    lo, hi = v.min(0), v.max(0)
    self.assertAlmostEqual((lo[0] + hi[0]) / 2, -4.0, delta=0.05)
    self.assertAlmostEqual((lo[1] + hi[1]) / 2, -27.0, delta=0.05)
    self.assertAlmostEqual(lo[2], 28.0, delta=0.05)
    self.assertAlmostEqual(hi[2], 28.0 + 2.3 * 27.68, delta=0.1)       # nose up: the long axis is z
    self.assertLess(max(hi[0] - lo[0], hi[1] - lo[1]), 2.3 * 4.4 + 0.1)
def test_root_pivot_untouched(self):     # pivot 0: translation (0, 0, 0), quaternion (0, 0, 0, 1)
def test_mesh_bounds_scaled(self):       # every mesh header Min/Max/SphCenter/SphRadius == source x 2.3
def test_texture_is_the_games(self):     # TEXTURE_NAME chunks == {"avtomahawk_m.tga"}, in crazy_mod.game_paths(chaos)
def test_refuses_other_sources(self):    # MissileMismatch for: src + b"\0"; missile_model(out); src with one name changed
```

- [ ] **Step 3: Run them and check they fail**

Run: `python -I -u -m unittest discover -s tests -t . -p "test_hwp_missile.py"`
Expected: ERROR, `No module named 'tools.hwp_missile'`.

- [ ] **Step 4: Implement `missile_model(data: bytes) -> bytes`** in `tools/hwp_missile.py`
  1. Check: `len(data) == SOURCE_SIZE`; 17 case-blind `OLD_NAME`; one hierarchy with 7 pivots; 6 meshes; one top-level `0x200`. Anything else: `MissileMismatch`.
  2. Drop the top-level `0x200` chunk. Replace `OLD_NAME` with `MODEL` (case-blind, same length), expecting exactly `NAME_COUNT`.
  3. Scale every `0x02` vertex, every pivot translation (`W3dPivotStruct`: 60 bytes, translation at +20, quaternion x y z w at +44), and each mesh header's Min (+76), Max (+88), SphCenter (+100) and SphRadius (+112) by `SCALE`.
  4. Turn nose-up: R = -90 degrees about Y (+X -> +Z), quaternion (0, -sqrt(0.5), 0, sqrt(0.5)). Apply it only to pivots whose parent is 0: new q = R*q, new t = R*t + T. Pivot 0 stays identity (Review Focus 3).
  5. T: read the turned, scaled model with `load_model` (T = 0), then T = (SPOT x - bbox centre x, SPOT y - bbox centre y, BOTTOM - min z), and write the pivots again.

  Pack fields in place with `struct.pack_into` on a `bytearray`. Every chunk keeps its size.

- [ ] **Step 5: Run the tests and check they pass**

Run: `python -I -u -m unittest discover -s tests -t . -p "test_hwp_missile.py"`
Expected: OK (8 tests).

- [ ] **Step 6: Commit**: `tools/hwp_missile.py`, `tests/test_hwp_missile.py`. Message: "Heavy Weapons Plant missile: the V4 missile model, renamed, 2.3x, nose-up in the hall roof".

### Task 2: The missile on the 4 China plants

**Files:**
- Modify: `tools/hwp_missile.py` (add `draw_block`, `add_draw`)
- Modify: `tools/heavy_weapons_plant.py` (`MISSILE_PLANTS`, `plant_object`, `build_files`)
- Modify: `build_heavy_weapons_plant.py` (docstring: the missile, `MissileMismatch`)
- Modify: `tests/test_heavy_weapons_plant.py` `test_plant_diff`, `tests/test_hwp_every_general.py` (the per-plant diff test near line 211): drop `draw_block(eol)` (both `"\r\n"` and `"\n"`) from the new text before diffing; every other expectation stays.
- Test: `tests/test_hwp_missile.py` (class `PlantTests`)

**Interfaces:**
- Consumes: `MODEL_PATH`, `missile_model`, `chaos_source` (Task 1)
- Produces:
  - `hwp_missile.MODULE_TAG = "ModuleTag_PRIVHWPMissile"`
  - `hwp_missile.draw_block(eol: str) -> str`: the exact text below, each line ending in `eol`
  - `hwp_missile.add_draw(text: str) -> str`: inserts `draw_block` before the Object's final column-0 `End`, using that line's line ending. `MissileMismatch` when there is no final `End`, or `MODULE_TAG` is already in the text.
  - `heavy_weapons_plant.MISSILE_PLANTS = ("Tank", "China", "Infa", "Nuke")`

```
  Draw = W3DModelDraw ModuleTag_PRIVHWPMissile
    OkToChangeModelColor = Yes
    DefaultConditionState
      Model = PRIVHWMSL
    End
    ConditionState = AWAITING_CONSTRUCTION PARTIALLY_CONSTRUCTED ACTIVELY_BEING_CONSTRUCTED
      Model = NONE
    End
    ConditionState = SOLD
      Model = NONE
    End
    ConditionState = RUBBLE
      Model = NONE
    End
  End
```

- [ ] **Step 1: Write the failing tests** (`PlantTests.setUpClass`: `files = hwp.build_files(chaos)`)

```python
def test_missile_plants_are_the_china_ones(self):
    self.assertEqual(hwp.MISSILE_PLANTS, tuple(p.key for p in hwp.PLANTS if p.side == "China"))
def test_china_plants_carry_the_module(self):    # draw_block in plant_ini(p) once iff p.key in MISSILE_PLANTS;
    # parsed Object p.object has 2 Draw modules for China, 1 otherwise
def test_best_match_states(self):
    # _best(states, bits) as EA SparseMatchFinder::findBestInfoSlow: most yes-matches, then fewest extra bits.
    # The missile states, from draw_block. For every flag set of Chaos's Tank_ChinaWarFactory Draw states, plus
    # {SOLD}, {SOLD, SNOW}, {PARTIALLY_CONSTRUCTED, ACTIVELY_BEING_CONSTRUCTED} (selling), {RUBBLE, NIGHT}:
    # model == "NONE" iff the set has SOLD, RUBBLE or a construction flag, else "PRIVHWMSL"
def test_model_shipped_flying_missile_not(self):
    self.assertEqual(self.files[hwp_missile.MODEL_PATH], hwp_missile.missile_model(hwp_missile.chaos_source(self.chaos)))
    self.assertFalse([k for k in self.files if k.lower().endswith("avtmhwk_m.w3d")])
def test_against_the_build_before(self):          # skipTest when dist\backup\2026-12-21-hwp-before-missile\ is missing
    # set(new) == set(old) | {MODEL_PATH}; every file byte-identical except the 4 China plant INIs;
    # for those: new text with draw_block(eol) removed == old text
def test_add_draw_refuses(self):                  # MissileMismatch: text without a final End; text already holding it
```

- [ ] **Step 2: Run them and check they fail**

Run: `python -I -u -m unittest discover -s tests -t . -p "test_hwp_missile.py"`
Expected: FAIL/ERROR in `PlantTests` (no `MISSILE_PLANTS`, no `draw_block`); `ModelTests` still OK.

- [ ] **Step 3: Implement** `draw_block`, `add_draw`, `MISSILE_PLANTS`. `plant_object(text, plant)` returns `hwp_missile.add_draw(<its current result>)` when `plant.key in MISSILE_PLANTS`. `build_files` adds `hwp_missile.MODEL_PATH: hwp_missile.missile_model(hwp_missile.chaos_source(chaos))`. Add the missile to the build script's docstring.

- [ ] **Step 4: Run the plant test files and check they pass**

Run, one at a time: `-p "test_hwp_missile.py"`, `-p "test_heavy_weapons_plant.py"`, `-p "test_hwp_every_general.py"`.
Expected: all OK (the existing texture test now also covers `PRIVHWMSL.w3d`).

- [ ] **Step 5: Commit** the 6 files. Message: "Heavy Weapons Plant missile: on the 4 China plants (hidden while built, sold or rubble)".

### Task 3: Build, preview, docs, suite

**Files:**
- Create: `previews/heavy-weapons-plant-missile-built.png`
- Modify: `docs/heavy-weapons-plant-install.md` (new section "Missile on the roof (2026-12-21)", "What the archive holds", checklist rows 26-31)
- Modify: `README.md` (only if its plant row describes the plant's look)

- [ ] **Step 1: Build** with `python -I build_heavy_weapons_plant.py`. Note the size and sha256 for the docs. Expected: the "before" archive plus 1 file; `test_against_the_build_before` passed in Task 2.

- [ ] **Step 2: Preview from the built archive.** Scratch script, not committed: `Tank_ChinaWarFactory` parts plus `load_model(<reader over the built archive and the game>, "PRIVHWMSL")`, `render(..., TEAM_COLOURS["China"])`, next to `tools/pictures/heavy_weapons_plant.png`. Save it as `previews/heavy-weapons-plant-missile-built.png` and look at it: the missile must stand in the hall roof like size C in `previews/heavy-weapons-plant-missile-sizes.png`.

- [ ] **Step 3: Docs.**
  - The section says what changed, why, the model numbers (2.3x, bottom 28, spot (-4, -27)), the hidden states and why SOLD is one of them, and the build's size and sha256.
  - Checklist rows:
    - 26: Kwai, build a plant: no missile while it builds, the missile when it is done
    - 27: damage it: the missile stays
    - 28: sell it: the missile goes at once and doesn't come back
    - 29: destroy it: no missile over the rubble
    - 30: a snow or night map: the missile is there, red team trim, no pink anywhere
    - 31: as plain China, Infantry and Tao: the same; the USA and GLA plants look as before

- [ ] **Step 4: Full suite in the background**

Run: `python -I -u -m unittest discover -s tests -t . > <scratchpad>\suite.txt 2>&1`
Expected: the last lines say OK, except the known `test_real_layout` (the Starting Base test add-on). Any other failure: fix it with a failing test first.

- [ ] **Step 5: Commit** the preview and docs. Message: "Heavy Weapons Plant missile: built preview, install doc + checks 26-31".

## After the tasks (on the user's word)

- One fresh reviewer on the most capable model reads the whole branch (the user's usual "native" method). Fix each finding with a failing test first, then rerun the suite.
- "do as usual": `git fetch`, merge into local main `--no-ff`, rebuild there byte-identical. No push until "push bro".
- "install bro": the plant archive into `Addons\Chaos Heavy Weapons Plant\1\` (no UAC). Generals Vanguard: `V016` swapped in place (not a `build_vanguard_chaos.py` refresh). Back up the old ones in `dist\backup\2026-12-21-before-missile\` and `...-vanguard-before-missile\`, compare sha256, run the 8-second Vanguard start check, then add a Results line.

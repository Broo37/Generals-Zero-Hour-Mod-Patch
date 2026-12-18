# Crazy Super Tanks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kwai's Heavy Weapons Plant builds Crazy Mod's Lead Beam (slot 2) and Gattlinglord (slot 3), range 290, one
of each at a time.

**Architecture:** A new reader `tools/crazy_mod.py` opens Crazy Mod's two archives and walks every block and file the
two tanks need. Blocks Chaos already has are skipped; the rest go into ONE new INI file in `Data\INI\Object\`. The
engine parses any block kind in any file (EA `INI.cpp` `theTypeTable`). The Heavy Weapons Plant add-on gains the
two units: buttons, button lists, labels, pictures, that file and Crazy's art/sound files. Cameo Names and Tooltip
Marks pick them up through the plant's existing `overlay()`.

**Tech Stack:** Python 3.13, unittest, `tools/bigfile.py`, `tools/cameo_names.py` (Chaos reader), Pillow.

**Spec:** `docs/superpowers/specs/2026-12-18-crazy-super-tanks-design.md`

## Global Constraints

- Crazy Mod source: `D:\PROJECTFILE\Project_AI\cnc-generals\sources\crazy-mod\` (`00CrazyMod55.big` wins over
  `CrazyMod.big` for the same path). Git-ignored. No Crazy file, text or picture is ever committed. Tests that need it
  skip with "Crazy Mod sources not found".
- Units: Lead Beam = `ChinaTankUberGattling`, Gattlinglord = `Tank_ChinaTankUberGattling` (Crazy's names kept).
- Plant slots: Lead Beam 2, Gattlinglord 3, on both `PRIV_Tank_HeavyWeaponsPlantCommandSet` and `...Upgrade`.
- New button names: `PRIV_Command_ConstructLeadBeam`, `PRIV_Command_ConstructGattlinglord`.
- New INI file: `Data\INI\Object\PRIVCrazyTanks.ini`; block order inside: AudioEvent, ParticleSystem, FXList,
  ObjectCreationList, Locomotor, Weapon, Armor, DamageFX, Object.
- Toughening: each tank's weapon AttackRange (Lead Beam 200.0, Gattlinglord 225.0) → 290.0; each tank's VisionRange
  150 → 290. Old values checked; anything else unchanged (cost 3000, BuildTime 20, MaxHealth 1750,
  MaxSimultaneousOfType 1).
- Name rule: a name Chaos/ZH already defines (same block kind) is Chaos's, never copied. A file path Chaos/ZH already
  has is never shipped. A referenced name in neither stops the build: `CrazyMismatch(ValueError)`, nothing written.
- Every build error is a `...Mismatch` raised before any file is written (the repo's rule).
- Use `rg` (or the Grep tool) for every search, never grep.

## Review Focus

1. A copied block names a Crazy-only block of another kind that the field patterns miss (e.g. an FXList inside an
   OCL's `FX =`). The token walk (Task 2) must find it, or the game fails to start. Test:
   `test_closure_is_closed` re-walks the output and finds nothing missing.
2. A copied W3D model needs another W3D (skeleton, animation) or a texture that only Crazy has. If it's not shipped,
   the tank is invisible or white. Test: `test_assets_follow_models_inside_w3d`.
3. Chaos's archives change (v50). The walk silently copies a block Chaos now has, or a name clashes. Test:
   `test_check_names_refuses_a_name_chaos_has` (plant `_check_names` covers our new names).
4. The upgraded plant list (after the Mines upgrade) lacks the new buttons, so the tanks vanish after an upgrade.
   Test: `test_both_plant_lists_have_the_tanks`.
5. Cameo Names / Tooltip Marks are built without the Crazy sources (another machine, wiped folder). The build must
   stop with a clear message, not ship a CommandSet naming missing buttons. Test: `test_missing_sources_stop_the_build`.

---

### Task 1: Crazy Mod reader

**Files:**
- Create: `tools/crazy_mod.py`
- Test: `tests/test_crazy_mod.py`
- Modify: `tests/paths.py` (add `CRAZY_DIR = r"D:\PROJECTFILE\Project_AI\cnc-generals\sources\crazy-mod"`, `HAVE_CRAZY`)

**Interfaces:**
- Produces:
  - `class CrazyMismatch(ValueError)`
  - `ARCHIVES = ("00CrazyMod55.big", "CrazyMod.big")`
  - `Block = namedtuple("Block", "kind name text")`: `kind` as written (`Weapon`), `text` = raw lines from the header
    line through its closing `End`, CRLF.
  - `class Crazy: __init__(self, folder)`, raises `CrazyMismatch` naming the missing archive.
    - `.files: {lower path: (archive, real name)}` (first archive wins).
    - `.blocks: {(kind lower, name lower): Block}` from every `data\ini\**.ini`; the first archive wins per file path;
      within the kept files, the first definition of a name wins.
    - `.read(path) -> bytes`.
    - `.strings: {label lower: text}` from Crazy's `Data\Generals.str` (use `cameo_names.str_entries`).

- [ ] **Step 1: Write the failing tests** (`@unittest.skipUnless(HAVE_CRAZY, "Crazy Mod sources not found")`):
  - `test_missing_archive`: `Crazy(empty temp dir)` raises `CrazyMismatch` containing `00CrazyMod55.big`.
  - `test_patch_wins`: `crazy.files["data\\ini\\weapon.ini"][0]` ends with `00CrazyMod55.big`.
  - `test_blocks_of_the_two_tanks`: `("object", "chinatankubergattling")` and `("object", "tank_chinatankubergattling")`
    are in `.blocks`; their text starts with `Object ` and its last code line is `End` (any case).
  - `test_nested_blocks_stay_inside`: no `.blocks` key has kind `draw`/`behavior`/`weaponset` (sub-blocks are not
    top-level). `("weapon", "ubergattlingtankgun")` text contains `AttackRange` and `200`.
  - `test_strings`: `crazy.strings["object:leadbeam"] == "Lead Beam"`.
- [ ] **Step 2: Run, expect failure** `python -I -m unittest discover -s tests -t . -p "test_crazy_mod.py"` →
  ImportError.
- [ ] **Step 3: Implement** the reader. Top-level kinds = the keys of EA's `theTypeTable` this mod uses (Object,
  ChildObject, Weapon, Locomotor, FXList, ObjectCreationList, ParticleSystem, AudioEvent, Armor, DamageFX,
  CommandSet, CommandButton, MappedImage, Upgrade, SpecialPower, Science). A header starts at column 0 (Crazy's files
  are vanilla-formatted). A block ends at the `End` that brings nesting back to 0: count sub-block openers, i.e.
  code lines whose first word is `Draw`, `Body`, `Behavior`, `ArmorSet`, `WeaponSet`, `LocomotorSet`,
  `ConditionState`, `TransitionState`, `DefaultConditionState`, `Prerequisites`, `UnitSpecificSounds`,
  `UnitSpecificFX`, `ClientUpdate`, `Turret`, `AltTurret`, `Nugget` names in FX/OCL, and so on. A simpler rule that
  passes the tests is fine: the block runs to the last `End` before the next column-0 header. `ChildObject X Parent`
  is stored as kind `object`.
- [ ] **Step 4: Run, expect pass.**
- [ ] **Step 5: Commit** `Crazy super tanks: Crazy Mod reader`.

### Task 2: The closure walk

**Files:**
- Modify: `tools/crazy_mod.py`
- Test: `tests/test_crazy_mod.py`

**Interfaces:**
- Consumes: `Crazy`, `Block`, `cameo_names.Chaos` (`.ini[kind]` keyed lower-case).
- Produces:
  - `ORDER = ("audioevent", "particlesystem", "fxlist", "objectcreationlist", "locomotor", "weapon", "armor", "damagefx", "object")`
  - `ROOTS = ("ChinaTankUberGattling", "Tank_ChinaTankUberGattling")`
  - `closure(crazy, chaos, roots=ROOTS) -> list[Block]`: Crazy-only blocks the roots need (roots included), sorted by
    `ORDER`, then by first-seen. CommandSet/CommandButton/MappedImage blocks are NOT included: Task 4 handles them.
  - `missing_refs(crazy, chaos, blocks) -> list[str]`: `"<kind> <name> (from <block>)"` for names referenced by a
    known field that neither Chaos nor the blocks define.

- [ ] **Step 1: Write the failing tests**
  - `test_roots_and_their_weapons`: the names in `closure(...)` include `chinatankubergattling`,
    `tank_chinatankubergattling`, `ubergattlingtankgun`, `tank_ubergattlingtankgun`, `leadbeamlocomotor`,
    `weaponfx_leadbeamgun`, `ocl_chinaleadbeamfire`, `leadbeamfireloop`.
  - `test_chaos_names_not_copied`: no block in the closure has `(kind, name)` in `chaos.ini[kind]`.
  - `test_order`: the kinds of the result appear in `ORDER` order.
  - `test_closure_is_closed`: `missing_refs(crazy, chaos, closure(...)) == []`. Also, walking the closure's own
    blocks as roots adds nothing new.
  - `test_unknown_reference_stops`: a fake Crazy whose object names `Weapon = PRIMARY NoSuchGun` →
    `missing_refs` reports `weapon nosuchgun`, and `closure` raises `CrazyMismatch` naming it.
- [ ] **Step 2: Run, expect failure.**
- [ ] **Step 3: Implement.**
  - Token walk: each code token of a block (split on whitespace, `=` and `:`) that names a Crazy block whose
    `(kind, name)` Chaos lacks joins the queue.
  - Field check for `missing_refs` (value names, not module tags): `Weapon = <slot> X`, `Locomotor = <set> X...`,
    `Armor = X`, `DamageFX = X`, `*FX = X` / `FXList = X`, `OCL = X` / `CreationList = X`, `ParticleSystem = X`,
    `ProjectileObject = X`, `ObjectNames = X`, `Sound*`/`Voice*`/`*Sound = X` (AudioEvent, or Chaos's AudioEvent/DialogEvent).
  - `closure` raises `CrazyMismatch` when `missing_refs` is non-empty.
- [ ] **Step 4: Run, expect pass.** Read the closure's block list once and note it in the commit message (count per kind).
- [ ] **Step 5: Commit** `Crazy super tanks: closure walk (<n> blocks)`.

### Task 3: Toughening and the Object file

**Files:**
- Modify: `tools/crazy_mod.py`
- Test: `tests/test_crazy_mod.py`

**Interfaces:**
- Produces:
  - `RANGE = 290.0`, `VISION = 290`
  - `OLD_RANGES = {"ChinaTankUberGattling": "200.0", "Tank_ChinaTankUberGattling": "225.0"}`
  - `toughen(blocks) -> list[Block]`: new list.
    - In every Weapon block named by a root's WeaponSets (`Weapon = <slot> X`), `AttackRange = <old>` → `290.0`.
    - In each root Object, `VisionRange = 150` → `290`.
    - `CrazyMismatch` when an expected line is missing or holds another value.
  - `OBJECT_INI = "Data\\INI\\Object\\PRIVCrazyTanks.ini"`
  - `object_ini(blocks) -> bytes`: comment line `; Crazy super tanks (Lead Beam, Gattlinglord) from Crazy Mod 0.55, private use: generated by build_heavy_weapons_plant.py (do not edit)`, then each block text, a blank line between them, CRLF, Latin-1.

- [ ] **Step 1: Failing tests**
  - `test_ranges_290`: after `toughen`, every weapon of each root's WeaponSets has `AttackRange = 290.0`.
  - `test_vision_290`: both root objects have `VisionRange = 290`.
  - `test_nothing_else_changes`: line-by-line diff of old vs new texts shows only those lines.
  - `test_wrong_old_value_stops`: a weapon with `AttackRange = 210.0` → `CrazyMismatch`.
  - `test_object_ini_parses`: `cameo_names.parse_ini([object_ini(...).decode("latin-1")])` contains both objects and
    `ubergattlingtankgun`, and the Weapon blocks come before the Object blocks in the text.
- [ ] **Step 2–4: run (fail), implement, run (pass).**
- [ ] **Step 5: Commit** `Crazy super tanks: range 290 and the Object file`.

### Task 4: Art and sound files

**Files:**
- Modify: `tools/crazy_mod.py`
- Test: `tests/test_crazy_mod.py`

**Interfaces:**
- Consumes: a set of lower-case file paths that Chaos/ZH already have. Build it from the `Chaos` reader's `_archives`
  (Chaos dir, game dir, Generals dir), all entries.
- Produces:
  - `game_paths(chaos) -> set[str]`
  - `assets(crazy, blocks, have, pictures=()) -> {real path: bytes}`. It ships:
    - every `art\w3d\<name>.w3d` that a block token names (Model, ModelNames, `A.B` animation → both parts);
    - repeated over the bytes of each shipped W3D, for names of other Crazy-only W3D/TGA/DDS files;
    - every texture named inside a shipped W3D;
    - `data\audio\sounds\<s>.wav` for each `Sounds = ...` token of a shipped AudioEvent;
    - the sheets of `pictures` (MappedImage `Texture =`).
    - It leaves out any path in `have`, and raises `CrazyMismatch` for a needed file found nowhere.

- [ ] **Step 1: Failing tests**
  - `test_models_shipped`: `art\w3d\nvleadbeam.w3d`, `nvleadbeam_d.w3d`, `nvgattlrd.w3d`, `nvgattlrd_d.w3d` are in the result.
  - `test_assets_follow_models_inside_w3d`: every W3D/TGA name found inside a shipped W3D is shipped or in `have`.
  - `test_sounds_shipped`: `data\audio\sounds\leadbeamfireloop.wav` is shipped.
  - `test_game_files_not_shipped`: no shipped path is in `have`.
  - `test_cameo_sheet`: with `pictures=[crazy.blocks[("mappedimage","leadbeam")]]`, `art\textures\leadbeam.tga` is shipped.
- [ ] **Step 2–4.**
- [ ] **Step 5: Commit** `Crazy super tanks: art and sound files`.

### Task 5: The plant builds them

**Files:**
- Modify: `tools/heavy_weapons_plant.py` (UNITS stays V4-only; add `CRAZY_UNITS`; extend `plant_sets`,
  `command_set_ini`, `command_buttons`, `mapped_images`, `labels`, `_check_names`, `build_files`, `overlay`; module docstring)
- Modify: `build_heavy_weapons_plant.py` (`--crazy`, default `paths`-style constant
  `CRAZY_DIR = r"D:\PROJECTFILE\Project_AI\cnc-generals\sources\crazy-mod"`; `build`/`preview` take it)
- Test: `tests/test_heavy_weapons_plant.py`

**Interfaces:**
- Consumes: Tasks 1–4.
- Produces:
  - `CrazyUnit = namedtuple("CrazyUnit", "slot button object text_label tip_label picture")`:
    - `CrazyUnit(2, "PRIV_Command_ConstructLeadBeam", "ChinaTankUberGattling", "CONTROLBAR:ConstructChinaTankLeadBeam", "CONTROLBAR:ToolTipChinaBuildLeadBeam", "LeadBeam")`
    - `CrazyUnit(3, "PRIV_Command_ConstructGattlinglord", "Tank_ChinaTankUberGattling", "CONTROLBAR:ConstructChinaTankGattlinglord", "CONTROLBAR:ToolTipChinaBuildGattlinglord", "SNEmpTank")`
  - Every function that took `chaos` now takes `(chaos, crazy)`: `build_files(chaos, crazy)`, `overlay(chaos, crazy)`.
    The callers in `build_cameo_names.py`, `build_tooltip_marks.py` and `tools/tooltip_marks.py` users are updated in
    Task 6.
  - Texts: Crazy's strings for each `text_label`, `tip_label`, and the two objects' `DisplayName` labels
    (`OBJECT:LeadBeam`, `OBJECT:Gattlinglord`), added only when Chaos lacks the label. Tooltip text: Crazy's
    words unchanged (the Tooltip Marks build adds its own marks).
  - Pictures: `LeadBeam` = Crazy's MappedImage block (its sheet shipped by Task 4); `SNEmpTank` = Chaos/ZH's own
    (not copied, since Chaos has it).
  - Button lists: our 2 buttons on slots 2 and 3 of both plant lists. Crazy's `ChinaTankLeadBeamCommandSet` and
    `Tank_ChinaTankUberGattDefaultCommandSet` are appended to the plant's CommandSet.ini copy when Chaos lacks them.
    Every button they name must exist in Chaos (`PlantMismatch` otherwise).
  - `build_files` adds `crazy_mod.OBJECT_INI` and `crazy_mod.assets(...)` to the archive.

- [ ] **Step 1: Failing tests** (skip without Crazy sources):
  - `test_both_plant_lists_have_the_tanks`: in the built CommandSet.ini, both plant lists hold slot 1 V4, 2
    `PRIV_Command_ConstructLeadBeam`, 3 `PRIV_Command_ConstructGattlinglord`, 13/14 as today.
  - `test_tank_buttons`: in the built CommandButton.ini, each button has `Command = UNIT_BUILD`, its `Object`, and its
    `TextLabel`, `DescriptLabel` and `ButtonImage` as in `CRAZY_UNITS`.
  - `test_unit_lists_copied`: the two Crazy unit lists are in the CommandSet.ini copy exactly once each, and every
    button any list names is defined in the CommandButton.ini copy.
  - `test_labels`: `labels(...)` has `OBJECT:LeadBeam` → `Lead Beam` and `CONTROLBAR:ConstructChinaTankGattlinglord`
    → `Gattlinglord`.
  - `test_check_names_refuses_a_name_chaos_has`: a Chaos reader copy whose `ini["Object"]` gains
    `chinatankubergattling` → `build_files` raises `PlantMismatch`.
  - `test_archive_has_object_file_and_models`: `build_files` keys include `Data\INI\Object\PRIVCrazyTanks.ini` and
    `Art\W3D\NVLeadBeam.w3d` (any case).
  - `test_missing_sources_stop_the_build`: `build(..., crazy_dir=<empty temp dir>)` raises `CrazyMismatch` and the out
    file does not exist.
  - Existing plant tests keep passing (update their `build_files(chaos)` calls).
- [ ] **Step 2–4.**
- [ ] **Step 5: Commit** `Crazy super tanks: the plant builds Lead Beam and Gattlinglord`.

### Task 6: Cameo Names, Tooltip Marks, preview, docs

**Files:**
- Modify: `build_cameo_names.py:55` (`heavy_weapons_plant.overlay(chaos, crazy_mod.Crazy(CRAZY_DIR))`), `build_tooltip_marks.py:33`
  (`append_labels(text, crazy)`), their tests where they call these.
- Modify: `docs/heavy-weapons-plant-install.md` (what the plant builds, sources folder, rebuild order, in-game
  checklist additions), `README.md` table row for the plant.
- Create: `previews/heavy-weapons-plant.png` (regenerate: `python build_heavy_weapons_plant.py --preview previews\heavy-weapons-plant.png`)
  — check first that the preview shows no Crazy picture that must not be committed. The repo is public: if the
  Lead Beam cameo appears in it, write the preview to `dist\` instead and say so in the doc.

- [ ] **Step 1: Failing test** in `tests/test_cameo_names.py`: `test_crazy_tanks_get_cameo_names`. With the overlay,
  `cn.collect(chaos)` has entries for both new buttons, named `Lead Beam` and `Gattlinglord`.
- [ ] **Step 2–4.**
- [ ] **Step 5: Full suite in the background**:
  `python -I -m unittest discover -s tests -t . > dist\test-crazy.txt 2>&1`. Expected last line `OK` (skips allowed).
- [ ] **Step 6: Build all three** (`build_heavy_weapons_plant.py`, `build_cameo_names.py --style modern/classic/tactical`,
  `build_tooltip_marks.py`). Each prints its archive; no Mismatch.
- [ ] **Step 7: Docs + commit** `Crazy super tanks: Cameo Names, Tooltip Marks, docs`.
- [ ] **Step 8:** Final review (one fresh reviewer on the whole branch), fix findings test-first, merge per "do as
  usual". Install only on the user's "install bro" (backup to `dist\backup\2026-12-18-crazy-super-tanks\`, hash check).

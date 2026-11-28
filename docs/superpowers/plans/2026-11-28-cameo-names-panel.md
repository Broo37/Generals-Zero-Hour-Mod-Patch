# Cameo Names Panel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Names (and the button icons) on the selected unit's big picture, the panel's upgrade pictures, build-queue
entries and passenger buttons, in all three Cameo Names looks, without copying any Chaos gameplay file.

**Architecture:** `collect_redraws` finds every Chaos picture shown as a portrait, unit picture or upgrade picture and
the one name + icon all its uses agree on. `build_files` paints those (reusing a button's cell when picture + name +
icon match) and writes `zz_CCN_Redraw.ini` in `MappedImages\HandCreated`, which redefines Chaos's own picture names to
point at our cells; the game reads that folder last and a later definition overwrites the earlier one.

**Tech Stack:** Python 3 standard library + Pillow, unittest; existing `tools/cameo_names.py`, `tools/bigfile.py`.

**Spec:** `docs/superpowers/specs/2026-11-28-cameo-names-panel-design.md`

## Global Constraints

- No Chaos gameplay file is copied or changed: the archive keeps exactly `CommandButton.ini`, `CCN_CameoNames.ini`,
  our sheets, plus the one new `Data\INI\MappedImages\HandCreated\zz_CCN_Redraw.ini`.
- "Never a wrong name": a picture gets a name only if all its uses agree on one non-empty name and one icon.
- Names come from Chaos's Generals.str with `&` removed and outer spaces stripped (as buttons). Icons: object kind
  (Building / Infantry / Aircraft / Vehicle / none for Other); upgrade = "Upgrade" if BuildCost > 0, else none.
- Every redraw block sets all five fields: Texture, TextureWidth = 1024, TextureHeight = 1024, Coords, Status = NONE.
- `CommandButton.ini` and `CCN_CameoNames.ini` stay byte-identical to what the build writes today; the three looks
  keep identical INI files (only sheets differ).
- Search with rg / the Grep tool only, never grep.

## Review Focus

- A picture used as one unit's portrait and another's unit picture (or an upgrade's) with different names: left unnamed
  (Task 1 `test_disagreeing_categories_left`).
- An `ObjectReskin` that inherits DisplayName / SelectPortrait from its parent: named from the parent's fields
  (Task 1 `test_reskin_inherits`).
- `UpgradeCameoN` naming an upgrade that does not exist, or an object whose picture has no MappedImage: ignored, no
  crash (Task 1 `test_missing_upgrade_and_picture_ignored`).
- A Chaos picture definition with `Status = ROTATED_90_CLOCKWISE`: our block must reset every field (Task 2
  `test_redraw_blocks_point_into_our_sheets`).
- A picture also used outside the four known fields (an `Animation` Image, a PlayerTemplate image) or by a skipped
  button: left unnamed (Task 1 `test_picture_used_elsewhere_left`, `test_skipped_button_picture_left`).

---

### Task 1: `collect_redraws`

**Files:**
- Modify: `tools/cameo_names.py` (new `Redraw`, `collect_redraws`; may extract `_used_sets`, `_used_objects`,
  `_clean`, `_paid` from `collect` / `_icon_kind` without changing their results)
- Test: `tests/test_cameo_names.py` (new `RedrawCollectTests`, own `FAKE_REDRAW_INI`; do not change `FAKE_INI`)

**Interfaces:**
- Produces: `Redraw = namedtuple("Redraw", "picture name kind md where")` — `picture` = Chaos's MappedImage name as
  defined, `md` = its fields dict (as `Entry.md`), `where` = sorted tuple from {"portrait", "unit", "upgrade"}.
- Produces: `collect_redraws(chaos, skipped=()) -> (list[Redraw], list[str])` — redraws sorted by picture (lower),
  and the sorted Chaos picture names left unnamed because their uses disagree.

Uses (each gives picture -> (name, kind)): for objects the player can have (built by a UNIT_BUILD / DOZER_CONSTRUCT
button of a used command set, or having a CommandSet field): `SelectPortrait` -> "portrait", `ButtonImage` -> "unit".
For upgrades named in those objects' `UpgradeCameo1`-`5` or bought by a PLAYER_UPGRADE / OBJECT_UPGRADE button of a
used set: Upgrade `ButtonImage` -> "upgrade". Disagreeing uses: `skipped` entries' pictures (name ""), and any picture
named by an INI field other than Object SelectPortrait / ButtonImage, Upgrade ButtonImage, CommandButton ButtonImage
(name ""). Pictures not in `MappedImage` and "None" values are ignored.

- [ ] **Step 1: Write the failing tests.** `FAKE_REDRAW_INI` with: Tank (CommandSet, DisplayName OBJECT:Tank,
  SelectPortrait PicTank_L, ButtonImage PicTank, UpgradeCameo1 Up_Armor, UpgradeCameo2 Up_Missing); a build button for
  Tank in Tank's set and a PLAYER_UPGRADE button for Up_Queue; Jeep and Jeep2 (CommandSets, names "Humm-Vee" /
  "Advanced Humm-Vee") sharing SelectPortrait PicHummer_L; Twin1 / Twin2 both "Twin" sharing PicTwin_L; Lonely (no
  CommandSet, never built, portrait PicLonely_L); BaseCar (no CommandSet, name "Car", portrait PicCar_L) and
  `ObjectReskin CarB BaseCar` whose only field is a CommandSet; Odd (CommandSet, name "Odd", ButtonImage PicShared)
  and Tank2 (CommandSet, name "Tank", SelectPortrait PicShared); `Animation A` with `Image = PicAnim` plus an object
  (CommandSet, name "Anim") with portrait PicAnim; Ghost (CommandSet, portrait PicGhost_L, no MappedImage for it).
  MappedImage blocks for every Pic* except PicGhost_L. Upgrades Up_Armor (DisplayName UPGRADE:Armor →
  "&Composite Armor ", BuildCost 2000, ButtonImage PicArmor), Up_Free (cost 0, ButtonImage PicFree, cameo of Jeep),
  Up_Queue (cost 500, ButtonImage PicQueue). Tests:

```python
def test_portrait_unit_and_upgrade_named(self):
    self.assertEqual(self.by_pic["PicTank_L"][1:3], ("Tank", "Vehicle"))
    self.assertEqual(self.by_pic["PicTank_L"].where, ("portrait",))
    self.assertEqual(self.by_pic["PicTank"].where, ("unit",))
    self.assertEqual(self.by_pic["PicArmor"][1:3], ("Composite Armor", "Upgrade"))   # & and spaces cleaned
def test_free_upgrade_has_no_icon(self):
    self.assertEqual(self.by_pic["PicFree"][1:3], ("Free Fix", ""))
def test_queue_upgrade_from_button(self):
    self.assertEqual(self.by_pic["PicQueue"].where, ("upgrade",))
def test_shared_with_different_names_left(self):
    self.assertIn("PicHummer_L", self.left); self.assertNotIn("PicHummer_L", self.by_pic)
def test_shared_with_same_name_named_once(self):
    self.assertEqual(self.by_pic["PicTwin_L"].name, "Twin")
def test_disagreeing_categories_left(self):
    self.assertIn("PicShared", self.left)
def test_reskin_inherits(self):   # CarB has only a CommandSet: portrait and name come from BaseCar (not used itself)
    self.assertEqual(self.by_pic["PicCar_L"][1:3], ("Car", "Vehicle"))
def test_unused_object_ignored(self):
    self.assertNotIn("PicLonely_L", self.by_pic); self.assertNotIn("PicLonely_L", self.left)
def test_picture_used_elsewhere_left(self):
    self.assertIn("PicAnim", self.left)
def test_skipped_button_picture_left(self):   # collect_redraws(chaos, [Entry(..., picture="PicTank", name="")])
    self.assertIn("PicTank", self.left_with_skipped)
def test_missing_upgrade_and_picture_ignored(self):
    self.assertNotIn("PicGhost_L", self.by_pic); self.assertNotIn("PicGhost_L", self.left)
```

  `setUpClass` builds a fake Chaos as `CollectTests` does (`Chaos.__new__`, `parse_ini([FAKE_REDRAW_INI])`, strings
  dict), calls `collect_redraws(chaos)` -> `by_pic = {r.picture: r}`, `left`, and once more with a skipped entry for
  `left_with_skipped`.

- [ ] **Step 2: Run, expect failure.**
  Run: `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k RedrawCollectTests`
  Expected: ERROR, `AttributeError: module 'tools.cameo_names' has no attribute 'collect_redraws'`.

- [ ] **Step 3: Implement `Redraw` and `collect_redraws(chaos, skipped=())` in `tools/cameo_names.py`** per the
  Interfaces block (a dict picture_lower -> set of (name, kind) plus a where-set; agreement = exactly one pair with a
  non-empty name). Reuse `_first` for inheritance and `chaos.kind` for icons.

- [ ] **Step 4: Run again, expect PASS;** then the whole file:
  `python -I -m unittest discover -s tests -t . -p test_cameo_names.py` — Expected: OK (existing tests unchanged).

- [ ] **Step 5: Commit** `tools/cameo_names.py tests/test_cameo_names.py` — "Cameo Names: collect unit-panel,
  queue and upgrade pictures to redraw".

### Task 2: Redraws in the add-on archive

**Files:**
- Modify: `tools/cameo_names.py` (`REDRAW_INI`, `mapped_images_ini(images, title=...)`, `build_files`), module docstring
- Modify: `build_cameo_names.py` (`build` returns 4 values; `main` prints redraw counts)
- Test: `tests/test_cameo_names.py` (`CameoBuildTests`)

**Interfaces:**
- Consumes: `collect_redraws(chaos, skipped)` from Task 1.
- Produces: `REDRAW_INI = "Data\\INI\\MappedImages\\HandCreated\\zz_CCN_Redraw.ini"`;
  `build_files(chaos, style) -> (files, entries, skipped, redraws, left)`;
  `build_cameo_names.build(...) -> (entries, skipped, redraws, left)`.

Cells: button keys first in today's order (so `CCN_CameoNames.ini` is unchanged), then each redraw key
`(picture.lower(), name, kind)` not already present, painted from `Redraw.md` with the look's painter. Redraw blocks:
`MappedImage <Redraw.picture>` at its key's cell. `main` prints e.g.
`  612 Chaos pictures named in place (portraits 401, unit pictures 140, upgrades 95; 455 new); 70 shared left as is`.

- [ ] **Step 1: Update and add tests in `CameoBuildTests`:** unpack 4 values from `build` (all three looks); add
  `REDRAW = cn.REDRAW_INI`; `test_archive_entries` expects `[BUTTONS, IMAGES, REDRAW] + sheets`;
  `test_classic_same_ini_files` / `test_tactical_same_ini_files` loop over `(BUTTONS, IMAGES, REDRAW)`. New:

```python
def test_redraw_blocks_point_into_our_sheets(self):   # every field reset, so a rotated Chaos picture is not rotated
    chaos_pics = set(cn.Chaos(CHAOS_DIR, GAME_DIR).ini["MappedImage"])
    for name, body in self.redraw.items():
        d = dict(fields(body))
        self.assertEqual(sorted(d), ["Coords", "Status", "Texture", "TextureHeight", "TextureWidth"], name)
        self.assertEqual((d["TextureWidth"], d["TextureHeight"], d["Status"]), ("1024", "1024", "NONE"), name)
        self.assertRegex(d["Texture"], r"^CCN_Cameos_\d\d\.tga$")
        self.assertIn(name.lower(), chaos_pics); self.assertFalse(name.startswith("CCN_"))
        # Coords: CELL-sized and inside 0..1024, as test_every_image_inside_its_sheet
def test_redraw_reuses_button_cells(self):   # same picture + name + icon as a button -> the very same cell
    for r in self.redraws: key equals some entry's (picture.lower(), name, kind) -> Texture/Coords equal that
        button's CCN image block
    self.assertEqual(cut of "SNNukeCan", cut of "CCN_SNNukeCan")     # Nuke Cannon: Vehicle
def test_shared_portrait_left(self):
    self.assertIn("SAHummer_L", self.left); self.assertNotIn("SAHummer_L", self.redraw)   # Humm-Vee / Advanced
def test_nuke_cannon_portrait_painted(self):   # SNNukeCan_L, a new cell: dark name strip, white icon top right
    same pixel checks as test_tao_nuke_cannon_picture on the "SNNukeCan_L" block
def test_redraw_counts(self):   # pinned after the first green run (ledger it); a Chaos update shows up here
    self.assertEqual((len(self.redraws), len(self.left), where-counter, new cells), (...observed...))
```

  `self.redraw = blocks(read_file(out, REDRAW).decode("latin-1"), "MappedImage")` in `setUpClass`; widen `_cut` to take
  a block dict. Keep every existing assertion.

- [ ] **Step 2: Run, expect failure.** `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k CameoBuildTests`
  Expected: errors (`build` returns 2 values / `cn.REDRAW_INI` missing).

- [ ] **Step 3: Implement** `REDRAW_INI`, the `title` parameter of `mapped_images_ini` (default = today's header,
  redraw header "; Chaos Cameo Names: Chaos pictures redrawn with their name (generated, do not edit)"), the new
  `build_files` flow, the 4-value `build` and the `main` summary; update the module docstring (Chaos's pictures are
  redrawn by name through `zz_CCN_Redraw.ini`; Chaos's files are still never written).

- [ ] **Step 4: Run, expect PASS** except `test_redraw_counts`: fill in the printed counts, ledger them as a ruling,
  rerun the file. Then the whole suite `python -I -m unittest discover -s tests -t .` — Expected: OK, 226 + new tests.

- [ ] **Step 5: Commit** `tools/cameo_names.py build_cameo_names.py tests/test_cameo_names.py` — "Cameo Names:
  redraw unit portraits, unit pictures and upgrade pictures with their name".

### Task 3: Build, docs, preview

**Files:**
- Modify: `docs/cameo-names-install.md`, `README.md` (Cameo Names row)
- Create: `previews/cameo-names-panel.png` (a few redrawn portraits + upgrade pictures, Modern / Classic / Tactical)
- Build: `dist\!!ChaosCameoNames.gib`, `dist\!!ChaosCameoNamesClassic.gib`, `dist\!!ChaosCameoNamesTactical.gib`
  (previous builds kept in `dist\backup\` with a `.2026-11-28-before-panel` suffix)

- [ ] **Step 1:** back up the three dist gibs, then `python -I build_cameo_names.py --style modern|classic|tactical`;
  Expected: each prints the button line (1779 buttons) and the redraw line with the counts pinned in Task 2.
- [ ] **Step 2:** preview image from the modern/classic/tactical archives (Nuke Cannon portrait, a paid upgrade
  picture, a build-queue picture); look at it before going on.
- [ ] **Step 3:** docs: what it does now (unit panel, upgrade pictures, build queue, passengers), what is inside
  (`zz_CCN_Redraw.ini` in HandCreated, read last), new checklist rows 16-20 (selected unit's name; upgrade pictures
  named and lit after buying; build queue; passengers in a Chinook / bunker; Humm-Vee portrait still plain), results
  line with sizes and sha256; README row mentions the unit panel.
- [ ] **Step 4:** full suite once more; commit docs + preview. Install waits for the user's go (UAC prompt).

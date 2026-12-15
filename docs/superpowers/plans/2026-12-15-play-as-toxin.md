# Play as Toxin Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Twelve copies `GLA01 Chaos Toxin` ... `GLA12 Chaos Toxin` of udr's Kassad missions where the player is Dr. Thrax, built into both Maps folders.

**Architecture:** One more `General` table (`build_play_as_toxin.py`) on `play_as.KASSAD_SOURCE`, plus three small additions to the shared builder `tools/play_as.py` (own clashes, per-map map.ini tags, a science rename ending on a step). Everything else is the Demolition set's machinery, unchanged.

**Tech Stack:** Python 3 stdlib, unittest; reads the installed Chaos v49 and udr's maps in the user's Maps folder.

**Spec:** `docs/superpowers/specs/2026-12-15-play-as-toxin-design.md`

## Global Constraints

- Search with `rg` or the Grep tool only, never `grep`/`egrep`/`fgrep`/`git grep`. Worktrees only under `cnc-generals\.claude\worktrees\`.
- udr's folders and Chaos's files are only read. New map folders only; nothing in Maps is overwritten or moved.
- The Tao, Infantry and Demolition copies (36 folders) must rebuild byte-identical; their tests stay unchanged.
- Copy names: `GLA0N Chaos Toxin` (`map_word="Toxin"`).
- Tests: `python -I -m unittest discover -s tests -t . -p "<file>"`; full suite `python -I -m unittest discover -s tests -t .` (about 600 s, run in the background with output to the scratchpad).
- Commits end with the session's attribution lines (`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_01RuKyLRpk1711PzXDbZ49Le`). No push.

## Review Focus

1. GLA06: its map.ini keeps all of udr's text and gets a block removing only `ModuleTag_12`, so the enemy's scripted Rebel Ambush works. Pinned by Task 2 `test_gla06_block_removes_only_the_sturmtiger`.
2. A `map_cc_tags` tag that is not in `cc_tags` (a RemoveModule naming a tag Chaos never checked makes the map fail to load) stops the build. Pinned by Task 1 `test_map_tags_must_be_checked_tags`.
3. The widened science check still refuses a rename that ends on neither Thrax's screen nor a step to it. Pinned by Task 1 `test_a_rename_to_neither_stops_the_build`.
4. GLA09: Kassad's enemy stays his; his global build locks get Thrax's copies right after (3 lines). Pinned by Task 2 `test_gla09_enemy_untouched` and `test_gla09_lock_lines`.
5. The 36 older copies come out byte-identical after the build change. Pinned by Task 2 Step 7 (scratch rebuild compared with Maps).

---

### Task 1: Thrax's table passes the Chaos checks

**Files:**
- Create: `build_play_as_toxin.py`, `tests/test_play_as_toxin.py`
- Modify: `tools/play_as.py` (`General`, `check_names`, `check_chaos`, module docstring), `tests/test_play_as.py` (`CopyNameTest`)

**Interfaces:**
- Produces: `General.own_clashes: list = []` (`[(his side-bar power, his own building, its other power)]`, Chaos's own, accepted on every map); `General.map_cc_tags: dict = {}` (`{source map: {tag: power}}`, each a non-empty subset of `cc_tags`, not a `no_fix` map); `build_play_as_toxin.TOXIN` and its module constants `TOXIN_FACTION`, `STAND_INS`, `LEFTOVERS`, `SCIENCES`, `CC_TAGS`, `EXPECTED_CLASHES`, `OWN_CLASHES`, `MAP_CC_TAGS`, `KEPT_SIDES`, `ACCEPTED_CLASHES`, `COPIES`, `main(argv=None)`.

- [ ] **Step 1: Write the failing tests** in `tests/test_play_as_toxin.py` (layout, helpers `gla_path`/`load_gla`/`gla_ini`/`kept_of`/`chaos`/`fake_chaos` and the `HAVE_GLA` skip as in `tests/test_play_as_demolition.py`, with `TOXIN` in place of `DEMOLITION`):

```python
class TableTest(unittest.TestCase):
    def test_table(self):
        g = TOXIN
        self.assertEqual((g.label, g.map_word, g.faction, g.prefix, g.own_cc, g.side_bar, g.script_prefix),
                         ("Toxin", "Toxin", "FactionGLAToxinGeneral", "Chem_", "Chem_GLACommandCenter",
                          "Chem_SpecialPowerShortcutGLA", "PlayAsToxin_"))
        self.assertIs(g.source, play_as.KASSAD_SOURCE)
        self.assertEqual(g.copies[0], ("GLA01 Chaos Stealth Ver2", "GLA01 Chaos Toxin"))
        self.assertEqual(COPIES, g.copies)
        self.assertEqual((g.twins, g.twin_lines, g.no_fix), ({}, {}, frozenset()))

    def test_thrax_names(self):
        self.assertEqual(STAND_INS, {"Slth_GLAInfantryHijacker": "GLAInfantryHijacker",
                                     "Slth_GLAInfantryRocketSniper": "Chem_GLAInfantryTunnelDefender",
                                     "Slth_GLAInfantryFundamentalist": "Chem_GLAInfantryToxinGrenadier"})
        self.assertEqual(TOXIN.leftovers, {"Slth_GLAVehicleUnderminer", "Slth_Command_ConstructGLATankUnderminer",
                                           "Slth_GLAMachineGunSite", "Slth_GLAVehicleAdvancedBiplane"})
        self.assertEqual(SCIENCES, {f"SCIENCE_RebelAmbush{n}": f"Chem_SCIENCE_RebelAmbush{n}" for n in (1, 2, 3)})
        self.assertEqual(TOXIN.kept_sides,
                         {"GLA09 Chaos Stealth Ver2": {"TheEnemy", "TheEnemySub1", "TheEnemySub2", "example"}})

    def test_side_bar_table(self):
        g = TOXIN
        self.assertEqual(g.cc_tags, {"ModuleTag_11": "SuperweaponRebelAmbush",
                                     "ModuleTag_12": "SuperweaponGLASturmtiger"})
        self.assertEqual(g.expected_clashes, [
            ("Chem_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush"),
            ("SuperweaponCropDustah", "Chem_GLACommandCenter", "SuperweaponGLASturmtiger"),
            ("SuperweaponCropDustah", "GLACommandCenter", "SuperweaponGLASturmtiger")])
        self.assertEqual(g.own_clashes, [("SuperweaponCropDustah", "Chem_GLACommandCenter", "SuperweaponGLASturmtiger")])
        self.assertEqual(g.map_cc_tags, {GLA[5]: {"ModuleTag_12": "SuperweaponGLASturmtiger"}})
        self.assertEqual(g.accepted_clashes, {
            GLA[5]: [("Chem_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush")],
            GLA[8]: [("Chem_SuperweaponRebelAmbush", "Slth_GLACommandCenter", "SuperweaponRebelAmbush"),
                     ("SuperweaponCropDustah", "Slth_GLACommandCenter", "SuperweaponGLASturmtiger")]})
```

`NamesTest` (skip unless `HAVE_CHAOS_INI`): mirror Demolition's `test_twin` (`Slth_GLABarracks` -> `Chem_GLABarracks`),
`test_stand_ins`, `test_leftovers`, `test_unknown_name_stops_the_build`, `test_installed_chaos_passes`
(`check_names` and `check_chaos` on `TOXIN`), plus:

```python
    def test_ambush_2_is_a_step_on_both_sides(self):
        thrax = "FactionGLAToxinGeneral"
        self.assertNotIn("Chem_SCIENCE_RebelAmbush2", play_as.promotion_sciences(chaos(), thrax))
        self.assertIn("Chem_SCIENCE_RebelAmbush2", play_as.renamable_sciences(chaos(), thrax))

    def test_a_rename_to_neither_stops_the_build(self):   # Review Focus 3
        gen = dataclasses.replace(TOXIN, sciences={**SCIENCES, "SCIENCE_RebelAmbush1": "SCIENCE_ArtilleryTraining"})
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "SCIENCE_ArtilleryTraining"):
            play_as.check_names(chaos(), gen)

    def test_without_own_clashes_the_check_stops(self):
        with self.assertRaisesRegex(play_as.PlayAsMismatch, "left after the fix"):
            play_as.check_chaos(chaos(), dataclasses.replace(TOXIN, own_clashes=[]))

    def test_map_tags_must_be_checked_tags(self):   # Review Focus 2
        for bad in ({GLA[5]: {"ModuleTag_99": "SuperweaponGLASturmtiger"}},
                    {GLA[5]: {"ModuleTag_12": "SuperweaponRebelAmbush"}},
                    {GLA[5]: {}},
                    {"GLA13 Chaos Stealth Ver2": {"ModuleTag_12": "SuperweaponGLASturmtiger"}}):
            with self.subTest(bad=bad), self.assertRaises(play_as.PlayAsMismatch):
                play_as.check_chaos(chaos(), dataclasses.replace(TOXIN, map_cc_tags=bad))
        with self.assertRaises(play_as.PlayAsMismatch):
            play_as.check_chaos(chaos(), dataclasses.replace(TOXIN, no_fix=frozenset({GLA[5]})))
```

In `tests/test_play_as.py` `CopyNameTest`: add `toxin.TOXIN` to `GENERALS`, `"GLA01 Chaos Toxin"` to the first
test's list, and rename `test_36_names_none_a_source_name` to `test_48_names_none_a_source_name` (48 distinct names).

- [ ] **Step 2: Run them to see them fail**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"`
Expected: `test_play_as_toxin` and `test_play_as` fail to import (`No module named 'build_play_as_toxin'`); the Tao,
Infantry and Demolition files pass.

- [ ] **Step 3: Implement**

- `tools/play_as.py`: add `own_clashes` and `map_cc_tags` to `General` (after `no_fix`, with comments as above).
  `check_names`: the rename's target may be in `renamable_sciences(chaos, gen.faction)` (screen or a step), message
  unchanged. `check_chaos`: after the fix, `left` must equal `list(gen.own_clashes)` (same message as now when it
  doesn't); new check, before the clash checks: every `map_cc_tags` key is in `gen.source.maps` and not in
  `gen.no_fix`, and its dict is non-empty with every `(tag, power)` pair in `cc_tags` (PlayAsMismatch naming the map
  and tag). Add Thrax to the module docstring's list of tables.
- `build_play_as_toxin.py`: Juhziz's file shape (docstring saying what each copy gets, constants, `TOXIN =
  play_as.General(...)`, `COPIES = TOXIN.copies`, `main`), values exactly as the tests above; `fix_comment` =
  `"; Play as Toxin (build_play_as_toxin.py): the plain GLA Command Center loses the powers that share a type with
  Thrax's side-bar Ambush and Acid Strike"`.

- [ ] **Step 4: Run the tests to see them pass**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"`
Expected: all OK (Tao, Infantry and Demolition counts unchanged).

- [ ] **Step 5: Commit** `tools/play_as.py build_play_as_toxin.py tests/test_play_as_toxin.py tests/test_play_as.py`,
  message "Play as Toxin: Thrax's table; own clashes, per-map map.ini tags, a rename may end on a step".

### Task 2: The twelve copies are right

**Files:**
- Modify: `tools/play_as.py` (`General.tags_for`, `General.fix_for`, `fix_map_ini`, `new_clashes`, `build`)
- Test: `tests/test_play_as_toxin.py`
- Create: `docs/play-as-toxin.md`

**Interfaces:**
- Consumes: Task 1's `TOXIN`, `General.own_clashes`, `General.map_cc_tags`.
- Produces: `General.tags_for(src: str) -> dict` (`map_cc_tags.get(src, cc_tags)`); `General.fix_for(src: str) -> tuple`
  (the block's lines for those tags; `fix` keeps returning the `cc_tags` block); `fix_map_ini(gen, text,
  add_block=True, tags=None)` (`tags` None means `gen.cc_tags`; the "already changes" check uses the same tags);
  `new_clashes` leaves out `gen.own_clashes`.

- [ ] **Step 1: Write the failing tests** in `tests/test_play_as_toxin.py`, mirroring Demolition's classes with
  `TOXIN`:
  - `SwapTest`: `test_player_side_is_the_human_side` (Demolition's `PLAYERS`), `test_refuses_its_own_output`,
    `test_change_counts_are_pinned` with `EXPECTED_CHANGES` = Demolition's table except
    `"GLA11 Chaos Stealth Ver2": {"faction": 3, "object": 24, "science": 3, "unlock": 1}`, totals `faction` 15,
    object+team_unit+param 596, unlocks `{GLA[0]: 1, GLA[2]: 1, GLA[10]: 1}`; `test_sides_that_become_yours` (GLA08
    `GLABase`, GLA11 `POWs` and `Late_Reinforcements`; GLA09's enemy sides stay Kassad); `test_gla09_enemy_untouched`
    (318 Kassad strings, 3 Kassad factions, the 5 lock params of "Byebye scuddy" and "grant sneak attack (H)" stay
    Kassad's); `test_no_kassad_left`; `test_only_planned_strings_change`; `test_rank_powers` with `OPENED =
    {GLA[0]: {"SCIENCE_MarauderTank"}, GLA[2]: {"SCIENCE_MarauderTank"}, GLA[10]: {"SCIENCE_MarauderTank"}}`;
    `test_grants_are_renamed_too`; `test_other_sides_sciences_untouched`; `test_stand_ins_where_udr_counts_them`
    (GLA10: 3 `GLAInfantryHijacker` of yours, 0 Kassad; GLA05: each Fundamentalist param becomes
    `Chem_GLAInfantryToxinGrenadier`).
  - `test_gla09_lock_lines` (Review Focus 4): `add_twins` on GLA09's swap adds exactly
    `[("lock", ..., "Chem_GLAScudStorm"), ("lock", ..., "Chem_GLABuildingAirpad"), ("lock", ..., "Chem_GLAScudStorm")]`
    (kinds and stripped new values, in that order), and no other map gets any added line.
  - `FixMapIniTest`: `fix_map_ini(TOXIN, None)` is the comment line + `Object GLACommandCenter` + `RemoveModule
    ModuleTag_11` + `RemoveModule ModuleTag_12` + `End`, CRLF; `fix_map_ini(TOXIN, None, tags=TOXIN.tags_for(GLA[5]))`
    removes only `ModuleTag_12`; a text whose `GLACommandCenter` block already names `ModuleTag_12` raises ValueError
    with those tags; `TOXIN.fix_for(GLA[0]) == TOXIN.fix`.
  - `SideBarTest`: for each map, `new_clashes` (with `fix_map_ini(TOXIN, ini, tags=TOXIN.tags_for(src))`) equals
    `ACCEPTED_CLASHES.get(src, [])`; and with the full block on GLA06 the result is `[]`.
  - `BuildTest` (scratch Maps folder holding copies of GLA01, GLA06, GLA07, GLA09; builds GLA01, GLA06, GLA09):
    Demolition's `test_the_copy_holds_the_sources_files_renamed`, `test_the_copy_is_the_swapped_map`,
    `test_rebuilding_gives_the_same_files`, `test_an_unaccepted_clash_stops_the_build` (GLA09 with
    `accepted_clashes={}`, message names `Slth_GLACommandCenter`, no folder written),
    `test_an_accepted_clash_that_stops_happening_stops_the_build` (GLA07 given GLA09's accepted list), plus
    `test_gla06_block_removes_only_the_sturmtiger` (Review Focus 1): the copy's map.ini starts with udr's whole map.ini
    text and its block is `fix_for(GLA[5])` (`RemoveModule ModuleTag_12` only), and
    `test_map_ini` for GLA01 and GLA09 (`fix_map_ini(TOXIN, udr's text)`).

- [ ] **Step 2: Run them to see them fail**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as_toxin.py"`
Expected: errors for `tags_for` / `fix_for` / the `tags` argument; `SideBarTest` and `BuildTest` fail on the own clash
(`SuperweaponCropDustah ... Chem_GLACommandCenter`).

- [ ] **Step 3: Implement** in `tools/play_as.py`: `tags_for`, `fix_for` (and `fix` built from the same helper),
  `fix_map_ini`'s `tags`, `new_clashes` skipping `gen.own_clashes`; `build` uses `gen.tags_for(src_name)` for the block
  and its "map.ini: ... without ..." line, and prints one line per own clash: `side bar: Chaos's own clash (every
  <label> game): <power> vs <object>'s <other>`.

- [ ] **Step 4: Run the tests to see them pass**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"`
Expected: all OK.

- [ ] **Step 5: Write `docs/play-as-toxin.md`**, the shape of `docs/play-as-demolition.md`: what each copy gets, the
  stand-in and leftover table, the Ambush renames, the side-bar section (both tags, GLA06's partial block and why, the
  own clash with the engine-source finding from the spec, GLA09's accepted clashes), build and Vanguard notes, tests,
  and an in-game checklist (each item ends `_pending_`):
  1. GLA01 Chaos Toxin: you are Thrax (Toxin buildings and units, Thrax's promotion screen).
  2. GLA01: Acid Strike, Sturmtiger and Ambush fire from the side bar (Acid Strike's side-bar clock may show the
     Sturmtiger's).
  3. GLA05: your Fundamentalists are Toxin Grenadiers; the infantry hunters come once you have 6.
  4. GLA06: the enemy's scripted ambush still happens; your side-bar Acid Strike works.
  5. GLA08: the GLA base handed to you is Thrax's.
  6. GLA09: Kassad's enemy base is his own; your SCUD Storm is locked and opened when udr's script says.
  7. GLA10: your starting hijackers are plain GLA Hijackers and can steal vehicles.
  8. GLA01 Chaos Toxin loads and plays on Generals Vanguard.

- [ ] **Step 6: Run the full suite** in the background, output to the scratchpad.
  Expected: `OK` (1234 + the new tests).

- [ ] **Step 7: Rebuild the 36 older copies into a scratch Maps folder and compare** (Review Focus 5): a scratchpad
  script copies the source folders (`China0N Chaos Tank`, `GLA0N Chaos Stealth Ver2`) into a temp folder, runs
  `play_as.build` for `TAO_GENERAL`, `INFANTRY`, `DEMOLITION` (after each module's `check_chaos`), and compares every
  file of each built folder with the same folder in `Documents\...\Maps`.
  Expected: `36 folders identical`.

- [ ] **Step 8: Commit** `tools/play_as.py tests/test_play_as_toxin.py docs/play-as-toxin.md`, message "Play as
  Toxin: per-map map.ini block, own clashes accepted, tests and doc".

### Task 3: Build into both Maps folders

**Files:**
- Modify: `docs/play-as-toxin.md` (as-built lines)

- [ ] **Step 1: Check nothing is there yet:** no `GLA?? Chaos Toxin` folder in
  `C:\Users\admin\Documents\Command and Conquer Generals Zero Hour Data\Maps` nor in
  `C:\Users\admin\Documents\GeneralsX\GeneralsZH\Maps`. Expected: none (if any exists, stop and ask).

- [ ] **Step 2: Build:** `python -I build_play_as_toxin.py`
  Expected: 12 "wrote ...\GLA0N Chaos Toxin" lines; GLA06's map.ini line says `without ModuleTag_12`; GLA09 says
  `kept Kassad's` and 3 lock lines; each map prints the own-clash line.

- [ ] **Step 3: Check one copy with the udr diff tool:** `python -I build_udr_diff.py --a "GLA01 Chaos Stealth Ver2" --b
  "GLA01 Chaos Toxin"` (writes to the scratchpad or reads its stdout). Expected: only the faction, `Slth_` -> `Chem_`
  names, the 3 Ambush science renames, the Marauder unlock and the map.ini block.

- [ ] **Step 4: Copy the 12 folders to Vanguard's Maps** and compare file hashes. Expected: 12 folders, all hashes equal.

- [ ] **Step 5: Run** `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"`. Expected: OK.

- [ ] **Step 6: Note the build in `docs/play-as-toxin.md`** (date, both Maps folders) and commit, message "Play as
  Toxin: built into both Maps folders".

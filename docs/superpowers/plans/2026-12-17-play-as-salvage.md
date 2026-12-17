# Play as Salvage Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Twelve copies of udr's Kassad missions, `GLA01 Chaos Salvage` ... `GLA12 Chaos Salvage`, where the player is
the Salvage General, built into both Maps folders.

**Architecture:**
- The Salvage `General` table (`build_play_as_salvage.py`) sits on the existing `play_as.KASSAD_SOURCE`.
- The shared builder `tools/play_as.py` gets one field, `General.his_sides`, for GLA02's two sides that udr already
  gave the Salvage faction. Empty, it changes nothing.
- `build_udr_diff._OURS` learns the new map word.

**Tech Stack:** Python 3 stdlib, unittest. The tests read the installed Chaos v49 and udr's maps in the user's Maps
folder.

**Spec:** `docs/superpowers/specs/2026-12-17-play-as-salvage-design.md`

## Global Constraints

- **Search and worktrees:** search with `rg` or the Grep tool only, never `grep`/`egrep`/`fgrep`/`git grep`. Create
  worktrees only under `cnc-generals\.claude\worktrees\`.
- **Read-only sources:** udr's folders and Chaos's files are only read. Write new map folders only; nothing in Maps is
  overwritten or moved.
- **Older copies stay untouched:** the 81 older play-as copies must rebuild byte-identical (Task 1 Step 6). Their tests
  stay unchanged, apart from the shared name lists (`CopyNameTest`, `test_every_play_as_copy_is_ours`).
- **Copy names:** `GLA0N Chaos Salvage` (`map_word="Salvage"`), GLA01-12.
- **Block:** every copy's map.ini removes `ModuleTag_MineTrap01` (`SuperweaponMineTrap`) from `GLACommandCenter`; no
  `no_fix`, no `map_cc_tags`.
- **Tests:**
  - one file: `python -I -m unittest discover -s tests -t . -p "<file>"`;
  - full suite: `python -I -m unittest discover -s tests -t .` (about 15 min; run it in the background with output
    to the scratchpad).
- **Commits:** end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_01RuKyLRpk1711PzXDbZ49Le`. Push and merge only as in "Finish" below.

## Review Focus

1. **`his_sides` lets through only what it names:** a his-faction side not in the table still stops the build, a named
   side that is missing or lacks his faction stops it, and the copy's own output still stops as "already swapped".
   Pinned by Task 1 `HisSidesTest`.
2. **Side-bar clashes:** with the block, each map's new clashes are exactly `ACCEPTED_CLASHES[map]` and no own clash is
   left. Pinned by Task 1 `SideBarTest`, `test_installed_chaos_passes`.
3. **Karl Gerat twins follow every Scud Storm line, and only those:** 11 twin lines, each right after a Soyuz Missile
   lock or Soyuz button removal; none on GLA07, 11, 12. Pinned by Task 1 `TwinTest`.
4. **No unbuildable thing reaches the player:** every `Salv_` object name the swap writes is his to build, and no copy
   names `Salv_GLAVehicleQuadCannon`. Pinned by Task 1 `test_every_salvage_name_is_his_to_build`.
5. **The 81 older copies are untouched:** the scratch rebuild in Task 1 Step 6 finds every file equal.

---

### Task 1: `his_sides`, the Salvage table and the twelve swapped maps

**Files:**
- Modify: `tools/play_as.py` (`General.his_sides`, `check_his`, `player_side`, `swap_edits`, `play_as`,
  `new_clashes`, `build`, `check_chaos`, the module docstring)
- Create: `build_play_as_salvage.py`, `tests/test_play_as_salvage.py`
- Modify: `tests/test_play_as.py` (`CopyNameTest`), `build_udr_diff.py` (`_OURS`), `tests/test_udr_diff.py`

**Interfaces:**
- Produces in `tools/play_as.py`:
  - `General.his_sides: dict = {}`, `{source map: frozenset(side names)}`;
  - `check_his(gen, buf, his) -> None`: raises `PlayAsMismatch` unless each side is on the map and has `gen.faction`;
  - `player_side(gen, buf, kept=frozenset(), idle=frozenset(), his=frozenset())`; `swap_edits`, `play_as` and
    `new_clashes` take the same trailing `his=frozenset()` and pass it on; `build` passes `gen.his_sides.get(src)`
    and prints `"{label} sides udr made, kept as they are: ..."` when non-empty.
- Produces in `build_play_as_salvage.py`: `SALVAGE: play_as.General`; constants `SALVAGE_FACTION`, `STAND_INS`,
  `LEFTOVERS`, `SCIENCES`, `CC_TAGS`, `EXPECTED_CLASHES`, `COMMENT`, `KEPT_SIDES`, `HIS_SIDES`, `TWINS`,
  `TWIN_BUILDER`, `TWIN_LINES`, `ACCEPTED_CLASHES`, `COPIES`; `main(argv=None)`.

- [ ] **Step 1: Write the failing tests.** File `tests/test_play_as_salvage.py`, in the layout of
  `tests/test_play_as_toxin.py`, with Demolition's `TwinTest`. Shared constants:

```python
V1 = ("SuperweaponV1Strike", "ChinaCommandCenter", "SuperweaponNapalmStrike")
PHOS = ("SuperweaponGlaPhosphorBombingRun", "AmericaCommandCenter", "SuperweaponCarrierAirstrike")
SCAV = ("SuperweaponGlaSalvageScavenging", "AmericaCommandCenter", "SuperweaponSuperSpectreGunship")
EXPECTED_CHANGES = {
    GLA[0]: {"faction": 1, "object": 31, "param": 3},
    GLA[1]: {"faction": 1, "object": 25, "team_unit": 1, "param": 3},
    GLA[2]: {"faction": 1, "object": 8, "param": 9},
    GLA[3]: {"faction": 1, "object": 17, "param": 3},
    GLA[4]: {"faction": 1, "object": 23, "param": 95},
    GLA[5]: {"faction": 1, "object": 67, "param": 43},
    GLA[6]: {"faction": 1, "object": 30},
    GLA[7]: {"faction": 2, "object": 19, "param": 4},
    GLA[8]: {"faction": 1, "object": 11},
    GLA[9]: {"faction": 1, "object": 48, "param": 44},
    GLA[10]: {"faction": 3, "object": 24},
    GLA[11]: {"faction": 1, "object": 11, "team_unit": 15, "param": 61},
}   # totals: faction 15, object + team_unit + param 595; no science, no unlock
```

  - **`TableTest`:**
    - `test_table`: `(label, map_word, faction, prefix, own_cc, side_bar, script_prefix)` == `("Salvage", "Salvage",
      "FactionGLASalvageGeneral", "Salv_", "Salv_GLACommandCenter", "Salv_SpecialPowerShortcutGLA",
      "PlayAsSalvage_")`; source is `KASSAD_SOURCE`; `copies[0] == ("GLA01 Chaos Stealth Ver2", "GLA01 Chaos
      Salvage")`, 12 copies; `no_fix`, `map_cc_tags`, `idle_sides`, `own_clashes` empty.
    - `test_salvage_names`: `STAND_INS` written out (the spec's 10); `LEFTOVERS` == Toxin's 4 plus
      `Slth_GLAMissileStation`; `SCIENCES == {}`; `KEPT_SIDES` == Toxin's; `HIS_SIDES == {GLA[1]:
      frozenset({"FauxPlayer", "FTWSTH"})}`; `is` checks.
    - `test_karl_gerat_table`: `TWINS == {"Salv_GLABaikonurMissile": "Salv_GLAKarlGeratSuperweapon",
      "Salv_Command_ConstructGLAScudStorm": "Salv_Command_ConstructGLAKarlGeratSuperweapon"}`, `TWIN_BUILDER ==
      "Salv_GLAInfantryWorker"`, `TWIN_LINES` == GLA01-06: 1, GLA08: 2, GLA09: 2, GLA10: 1.
    - `test_side_bar_table`: `CC_TAGS == {"ModuleTag_MineTrap01": "SuperweaponMineTrap"}`, `EXPECTED_CLASHES ==
      [("SuperweaponGlaSalvageScavenging", "GLACommandCenter", "SuperweaponMineTrap")]`, `ACCEPTED_CLASHES == {GLA[0]:
      [V1], GLA[7]: [PHOS, SCAV], GLA[9]: [PHOS, SCAV], GLA[11]: [PHOS, SCAV, V1]}`.
  - **`NamesTest`** (skip unless `HAVE_CHAOS_INI`): `test_twin` (`Slth_GLABarracks` -> `Salv_GLABarracks`,
    `Slth_Command_ConstructGLAScudStorm` -> `Salv_Command_ConstructGLAScudStorm`); `test_stand_ins` (a stand-in beats
    the `Salv_GLAVehicleQuadCannon` name); `test_leftovers`; `test_unknown_name_stops_the_build`;
    `test_installed_chaos_passes`; `test_scud_storm_button_builds_the_soyuz` (Chaos's `CommandButton` Object of
    `Salv_Command_ConstructGLAScudStorm` == `Salv_GLABaikonurMissile`); `test_no_own_clash`;
    `test_his_sides_must_be_source_maps` (`check_chaos` raises for a `GLA13 ...` key).
  - **`HisSidesTest`** (GLA02; Review Focus 1):
    - `test_without_his_sides_gla02_stops` ("already swapped");
    - `test_player_side_skips_his_sides` == `"Player"`;
    - `test_a_named_side_must_have_his_faction` (adding `PlyrGLA`, a plain GLA side, raises);
    - `test_a_named_side_must_be_on_the_map` (`NoSuchSide` raises);
    - `test_his_sides_stay_his` (after the swap, `FauxPlayer` and `FTWSTH` still have the Salvage faction and the
      player side has it too);
    - `test_the_intro_base_becomes_his`: the objects on `teamFTWSTH` after the swap are his (`Salv_GLACommandCenter`,
      `Salv_GLABarracks`, `Salv_GLASupplyStash`, 6 `Salv_GLAInfantryRebel`, 2 `Salv_GLAInfantryWorker`, 2
      `Salv_GLAVehicleTechnical`, plus udr's `FakeGLACommandCenter`); the `Quads Reinforcements` team lists
      `Salv_GLAVehicleQuadTank`.
  - **`SwapTest`** (all 12 maps, `kept` and `his` per map): `test_player_side_is_the_human_side` (Toxin's `PLAYERS`),
    `test_refuses_its_own_output`, `test_change_counts_are_pinned`, `test_sides_that_become_yours` (GLA02 adds
    `FauxPlayer`, `FTWSTH`; GLA08 `GLABase`; GLA11 `POWs`, `Late_Reinforcements`), `test_gla09_enemy_untouched`,
    `test_no_kassad_left`, `test_only_planned_strings_change`, `test_rank_powers` (no player science line changes),
    `test_no_kassad_science_left_where_he_has_his_own` (the Kassad-only names left in the player's science lines ==
    the dry run's set, expected `{SCIENCE_RebelAmbush1, 2, 3, SCIENCE_TechnicalTraining}`),
    `test_stand_ins_where_udr_counts_them` (GLA10's 3 player Hijackers plain; GLA05's Fundamentalist checks name
    `Salv_GLAInfantryShotgunner`; GLA02/05/06 player Cobras are Marauders; GLA01's 3 player Bomb Trucks are Scrap
    Cars), `test_every_salvage_name_is_his_to_build` (Review Focus 4).
  - **`TwinTest`** (Review Focus 3): `test_karl_twins_per_map` (== `TWIN_LINES`), `test_twins_sit_after_their_lines`,
    `test_gla09_lock_twins` (lock copies `Salv_GLABaikonurMissile`, `Salv_GLABuildingAirpad`, `Salv_GLABaikonurMissile`
    plus 2 twins), `test_no_twins_on_gla07_11_12`.
  - **`FixMapIniTest`**: `test_block` (the Mine Trap RemoveModule on `GLACommandCenter`, nothing else added).
  - **`SideBarTest.test_new_clashes_are_exactly_the_accepted_ones`** (Review Focus 2).
  - **`BuildTest`** (scratch Maps with copies of GLA01, GLA02 and GLA08): `test_the_copy_holds_the_sources_files_renamed`,
    `test_the_copy_is_the_swapped_map`, `test_map_ini` (udr's map.ini plus the block), `test_a_wrong_twin_count_stops_the_build`,
    `test_an_unaccepted_clash_stops_the_build` (GLA08 with `accepted_clashes={}`),
    `test_an_accepted_clash_that_stops_happening_stops_the_build` (GLA02 given `[V1]`), `test_rebuilding_gives_the_same_files`.
  - **`tests/test_play_as.py`:** `GENERALS` gets `salvage.SALVAGE`, the first list gets `"GLA01 Chaos Salvage"`, and
    the count test becomes `test_93_names_none_a_source_name` (93).
  - **`tests/test_udr_diff.py`:** `test_every_play_as_copy_is_ours` covers `build_play_as_salvage.SALVAGE`.

- [ ] **Step 2: Run them to see them fail.** `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"` and
  `-p "test_udr_diff.py"`. Expected: `No module named 'build_play_as_salvage'`; the other play-as files pass.

- [ ] **Step 3: Implement** `his_sides` in `tools/play_as.py` (per Interfaces), `build_play_as_salvage.py` (the shape of
  the Demolition and Toxin files, the values above, `COMMENT = "; Play as Salvage (build_play_as_salvage.py): the plain
  GLA Command Center loses the power that shares a type with his side-bar Scavenged Salvage"`), and `Salvage` in
  `build_udr_diff._OURS`.

- [ ] **Step 4: Run the tests to see them pass** (the two commands of Step 2). Expected: all OK. If a pinned count
  differs from the dry run, stop and find out why before changing the number.

- [ ] **Step 5: Run the full suite** in the background, output to the scratchpad. Expected: `OK`.

- [ ] **Step 6: Check the 81 older copies** (Review Focus 5): a scratch script runs `play_as.build` for every copy of
  the seven older generals with `mapcopy.write_copy` replaced by a comparison against the installed copy in the
  GenLauncher Maps folder (map bytes and map.ini text). Expected: 81 copies, 0 different, nothing written.

- [ ] **Step 7: Commit**, message "Play as Salvage: his_sides for GLA02, the Salvage General's table, tests".

### Task 2: Doc, and build into both Maps folders

**Files:**
- Create: `docs/play-as-salvage.md`
- Modify: the vault note `C:\Users\admin\Documents\Obsidian Vault\Game\Generals\Chaos - Plain USA, China, GLA vs the
  Generals.md` (the Salvage row), with the Edit tool.

- [ ] **Step 1: Write `docs/play-as-salvage.md`**, in the shape of `docs/play-as-toxin.md`: what each copy gets; the
  stand-in / leftover table; the Karl Gerat lines; GLA02's helper sides; rank powers (no renames; what stays); the
  side bar (block, accepted capture clashes); side effects (Bunker Bus is ground only; GLA01's Scrap Cars; GLA05's
  counter teams); safety checks; an in-game checklist. Check each power's display name in Chaos's `Generals.str`.
  Checklist (each item ends `_pending_`):
  1. GLA01 Chaos Salvage: you are the Salvage General (his buildings, units and promotion screen); your 3 starting
     Bomb Trucks are Scrap Cars.
  2. Any map: once your rank allows, his Scavenged Salvage fires from the side bar (the block), and so do his other
     side-bar powers.
  3. GLA02: the base you are handed is his, the Quad reinforcements are Quad Cannon Tanks, your Cobras are Marauders.
  4. GLA03: the Soyuz Missile and the Mega Man Cannon both stay unbuildable until udr's Scud Storm opens.
  5. GLA09: the enemy is still Kassad.
  6. GLA08: the GLA base you take over is his; GLA11: the POWs you free are his.
  7. GLA12: your starting army has Marauders and War Trucks; the mission loads and plays.
  8. GLA01 Chaos Salvage loads and plays on Generals Vanguard.

- [ ] **Step 2: Check nothing is there yet:** no `GLA?? Chaos Salvage` folder in either Maps folder. If any exists,
  stop and ask.

- [ ] **Step 3: Build:** `python -I build_play_as_salvage.py`. Expected: 12 "wrote ...\GLA0N Chaos Salvage" lines;
  each map prints the Mine Trap block; GLA02 prints its two Salvage sides; the accepted clashes print on GLA01, 08,
  10, 12; twin lines on GLA01-06, 08, 09, 10.

- [ ] **Step 4: udr diff** `python -I build_udr_diff.py --a "GLA02 Chaos Stealth Ver2" --b "GLA02 Chaos Salvage"` and
  the same for GLA05. Expected: only the faction, `Slth_` -> `Salv_` names and stand-ins, the Karl Gerat line, and the
  map.ini block.

- [ ] **Step 5: Copy the 12 folders to Vanguard's Maps** and compare file hashes. Expected: all equal.

- [ ] **Step 6: Run** the play-as tests. Expected: OK.

- [ ] **Step 7: Finish the docs and commit:** "As built" in the doc; the vault table's Salvage row; commit "Play as
  Salvage: doc, built into both Maps folders".

## Finish (after the final review)

1. Merge into local main with `--no-ff` (fetch first, because other chats push too), then run the full suite on the
   merged tree.
2. When the user says to push: push a branch, open a PR, merge it yourself with a merge commit, and fast-forward local
   main (the user's standing call from 2026-12-17).
3. Update the project skill (`references/play-as.md`: the Salvage set, `his_sides`) and push it to its private repo.
4. Ask before removing the worktree.

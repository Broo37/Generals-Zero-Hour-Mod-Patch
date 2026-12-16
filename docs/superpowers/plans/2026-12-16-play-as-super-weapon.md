# Play as Super Weapon Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Eleven copies `USA01 Chaos Super Weapon` ... `USA12 Chaos Super Weapon` (no USA10) of udr's Townes missions where the player is General Alexander, built into both Maps folders.

**Architecture:** Alexander's `General` table (`build_play_as_super_weapon.py`) on the existing `play_as.TOWNES_SOURCE`; the shared builder `tools/play_as.py` is not changed. `build_udr_diff._OURS` learns the new map word.

**Tech Stack:** Python 3 stdlib, unittest; reads the installed Chaos v49 and udr's maps in the user's Maps folder.

**Spec:** `docs/superpowers/specs/2026-12-16-play-as-super-weapon-design.md`

## Global Constraints

- Search with `rg` or the Grep tool only, never `grep`/`egrep`/`fgrep`/`git grep`. Worktrees only under `cnc-generals\.claude\worktrees\`.
- udr's folders and Chaos's files are only read. New map folders only; nothing in Maps is overwritten or moved.
- `tools/` stays unchanged, so the Tao, Infantry, Demolition, Toxin and Air Force copies (59 folders) rebuild byte-identical; their tests stay unchanged apart from the shared name lists (`CopyNameTest`, `test_every_play_as_copy_is_ours`).
- Copy names: `USA0N Chaos Super Weapon` (`map_word="Super Weapon"`); USA10 is not a source.
- No map.ini side-bar block on any map (`no_fix` = all 11); the only accepted clash is the Cruise Missile one on USA08 and USA09.
- Tests: `python -I -m unittest discover -s tests -t . -p "<file>"`; full suite `python -I -m unittest discover -s tests -t .` (about 13 min, run in the background with output to the scratchpad).
- Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_01RuKyLRpk1711PzXDbZ49Le`. No push.

## Review Focus

1. The side-bar clashes: exactly `("SuperweaponHyperSonicCruiseMissile", "AmericaCommandCenter", "SuperweaponCarrierAirstrike")` on USA08 and USA09 and none elsewhere; Chaos's own Cruise Missile / Carpet Bomb clash on his Command Center is the only one left after `cc_tags`. Pinned by Task 1 `SideBarTest` and `test_installed_chaos_passes`.
2. No copy's map.ini removes a module: the plain USA Command Center keeps all its powers for every side (USA08's scripted A-10 stings fire from one). Pinned by Task 1 `test_map_ini` (no `RemoveModule` in any built map.ini; USA01's and USA08's byte-identical to udr's).
3. USA09's map.ini: only the two `Object` header names change, to `SupW_AmericaCommandCenter` / `SupW_AmericaWarFactory`. Pinned by Task 1 `test_usa09_headers_move`.
4. A leftover is never placed, put in a team or created for anyone. Pinned by Task 1 `test_leftovers_are_never_placed_or_created`.
5. The 59 older copies are untouched: `git diff 5fe030d -- tools` is empty at the end of Task 1 (Step 6).

---

### Task 1: Alexander's table and the eleven swapped maps

**Files:**
- Create: `build_play_as_super_weapon.py`, `tests/test_play_as_super_weapon.py`
- Modify: `tests/test_play_as.py` (`CopyNameTest`), `build_udr_diff.py` (`_OURS`), `tests/test_udr_diff.py`

**Interfaces:**
- Consumes: `play_as.TOWNES_SOURCE`, `play_as.General`, `play_as.main`, `play_as.rename_ini_objects`, `play_as.new_clashes`, `play_as.build` (unchanged).
- Produces: `build_play_as_super_weapon.SUPER_WEAPON: play_as.General` and constants `SUPER_WEAPON_FACTION`,
  `TOWNES_MAPS`, `STAND_INS`, `LEFTOVERS`, `SCIENCES`, `CC_TAGS`, `EXPECTED_CLASHES`, `OWN_CLASHES`,
  `ACCEPTED_CLASHES`, `COMMENT`, `COPIES`, `main(argv=None)`.

- [ ] **Step 1: Write the failing tests.** `tests/test_play_as_super_weapon.py`, the layout of
  `tests/test_play_as_air_force.py` (helpers `usa_path`/`load_usa`/`usa_ini`/`chaos`, `USA` = the 11 source names,
  `HAVE_USA` skip; no idle sides, so no `idle=` arguments):
  - `TableTest.test_table`: `(label, map_word, faction, prefix, own_cc, side_bar, script_prefix)` ==
    `("Super Weapon", "Super Weapon", "FactionAmericaSuperWeaponGeneral", "SupW_", "SupW_AmericaCommandCenter",
    "SupW_SpecialPowerShortcutUSA", "PlayAsSuperWeapon_")`; `source is play_as.TOWNES_SOURCE`; `copies[0] ==
    ("USA01 Chaos Laser - Unlocked", "USA01 Chaos Super Weapon")`, 11 copies, none with "USA10";
    `(twins, twin_lines, kept_sides, idle_sides, map_cc_tags) == ({}, {}, {}, {}, {})`; `no_fix == frozenset(USA)`.
  - `test_alexander_names`: `STAND_INS == {"Lazr_AmericaTankPaladin": "AmericaTankPaladin",
    "Lazr_SCIENCE_Paradrop1/2/3": "SCIENCE_TurretParadrop1/2/3"}` (written out); `LEFTOVERS` == the Air Force set's 7;
    `SCIENCES == {"SCIENCE_SpectreGunshipSolo": "SCIENCE_SpectreGunship1", "...Solo2": "...2", "...Solo3": "...3"}`
    (written out); `is` checks that the General holds the module constants.
  - `test_side_bar_table`: `CC_TAGS == {"ModuleTag_22": "SuperweaponParadropAmerica", "ModuleTag_26":
    "SuperweaponA10ThunderboltMissileStrike", "ModuleTag_Hornet01": "SuperweaponCarrierAirstrike"}`;
    `OWN = ("SuperweaponHyperSonicCruiseMissile", "SupW_AmericaCommandCenter", "SuperweaponCarpetBomb")`;
    `EXPECTED_CLASHES == [("SuperweaponTurretParadrop", "AmericaCommandCenter", "SuperweaponParadropAmerica"),
    ("SupW_SuperweaponA10ThunderboltMissileStrike", "AmericaCommandCenter", "SuperweaponA10ThunderboltMissileStrike"),
    CRUISE, OWN]` with `CRUISE = ("SuperweaponHyperSonicCruiseMissile", "AmericaCommandCenter",
    "SuperweaponCarrierAirstrike")`; `OWN_CLASHES == [OWN]`; `ACCEPTED_CLASHES == {USA[7]: [CRUISE], USA[8]:
    [CRUISE]}`.
  - `NamesTest` (skip unless `HAVE_CHAOS_INI`): `test_twin` (`Lazr_AmericaCommandCenter` -> `SupW_AmericaCommandCenter`,
    `Lazr_AmericaInfantryCIAOfficer` -> `Supw_AmericaInfantryCIAOfficer`, `Lazr_AmericaTankCrusader` ->
    `SupW_AmericaTankCrusader`); `test_stand_ins`; `test_leftovers`; `test_unknown_name_stops_the_build`;
    `test_installed_chaos_passes` (`check_names`, `check_chaos`; Review Focus 1);
    `test_every_twin_is_his_to_build` (every `new_name` of a Townes object name on the maps that starts `SupW_` is in
    `unit_lookup.buildable(chaos, SimpleNamespace(template=SUPER_WEAPON_FACTION))`, 36 of them).
  - `SwapTest` (all 11 maps): `test_player_side_is_the_human_side` (the Air Force `PLAYERS`);
    `test_refuses_its_own_output`; `test_change_counts_are_pinned` with the dry run's counts:

```python
EXPECTED_CHANGES = {
    USA[0]: {"faction": 1, "object": 72, "param": 33, "science": 3},
    USA[1]: {"faction": 1, "object": 44},
    USA[2]: {"faction": 1, "object": 38, "param": 3},
    USA[3]: {"faction": 1, "object": 43, "team_unit": 45, "param": 34, "science": 2},
    USA[4]: {"faction": 1, "object": 56, "team_unit": 14, "param": 40},
    USA[5]: {"faction": 1, "object": 58, "team_unit": 3, "param": 19, "science": 1},
    USA[6]: {"faction": 1, "object": 39, "param": 58},
    USA[7]: {"faction": 1, "object": 33, "team_unit": 5, "param": 4},
    USA[8]: {"faction": 1, "object": 12, "team_unit": 22, "param": 5},
    USA[9]: {"faction": 1, "object": 9, "team_unit": 42, "param": 67},
    USA[10]: {"faction": 1, "object": 12, "param": 43},
}   # totals: faction 11, object + team_unit + param 853, science 6, no unlock
```

    `test_sides_that_become_yours` (only the human side has his faction, no side keeps Townes's);
    `test_no_laser_left`; `test_only_planned_strings_change`; `test_rank_powers` (12 renamed: 6 science renames, 3
    Paradrop stand-ins, 3 A-10 twins); `test_grants_are_renamed_too`; `test_superweapon_triggers` (the Air Force
    sets, with `cannon = "SupW_AmericaParticleCannonUplink"`); `test_no_added_lines`;
    `test_leftovers_are_never_placed_or_created` (Review Focus 4); `test_stand_ins_where_udr_counts_them` (every
    `Lazr_AmericaTankPaladin` -> `AmericaTankPaladin`, every `Lazr_AmericaTankCrusader` -> `SupW_AmericaTankCrusader`).
  - `MapIniTest`: `test_usa09_headers_move` (Review Focus 3, `SupW_` names); `test_other_maps_have_nothing_to_move`
    (the other 10 USA maps); `test_a_leftover_header_stops_the_build`; `test_a_stand_in_header_stops_the_build`
    (`Lazr_AmericaTankPaladin`); `test_a_second_block_stops_the_build` (`SupW_AmericaWarFactory`); `test_no_map_ini`.
  - `SideBarTest.test_new_clashes_are_exactly_the_accepted_ones` (Review Focus 1): per map, `new_clashes(chaos,
    SUPER_WEAPON, before, ini, after, renamed_ini) == ACCEPTED_CLASHES.get(src, [])`.
  - `BuildTest` (scratch Maps holding copies of USA01, USA03, USA08, USA09; builds USA01, USA08, USA09):
    `test_the_copy_holds_the_sources_files_renamed`; `test_the_copy_is_the_swapped_map`; `test_map_ini` (Review
    Focus 2: USA01's and USA08's map.ini byte-identical to udr's where udr has one, USA09's == `rename_ini_objects`
    of udr's, no built map.ini contains `RemoveModule`); `test_an_unaccepted_clash_stops_the_build` (USA08 with
    `accepted_clashes={}`, message names `AmericaCommandCenter`, no folder written);
    `test_an_accepted_clash_that_stops_happening_stops_the_build` (USA03 given `[CRUISE]`);
    `test_rebuilding_gives_the_same_files` (USA08).
  - `tests/test_play_as.py`: `CopyNameTest.GENERALS` gets `super_weapon.SUPER_WEAPON`, the first test's list gets
    `"USA01 Chaos Super Weapon"`, `test_59_names_none_a_source_name` becomes `test_70_names_none_a_source_name` (70).
  - `tests/test_udr_diff.py`: `test_every_play_as_copy_is_ours` covers `build_play_as_super_weapon.SUPER_WEAPON`.

- [ ] **Step 2: Run them to see them fail**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"` and `... -p "test_udr_diff.py"`
Expected: `No module named 'build_play_as_super_weapon'` import errors; the other play-as files pass.

- [ ] **Step 3: Implement** `build_play_as_super_weapon.py` (the Air Force file's shape; values as the tests;
  `fix_comment=COMMENT="; Play as Super Weapon (build_play_as_super_weapon.py)"`, unused: no block) and add
  `Super Weapon` to `build_udr_diff._OURS`.

- [ ] **Step 4: Run the tests to see them pass**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"` and `... -p "test_udr_diff.py"`
Expected: all OK. If a pinned count differs from the dry run, stop and find out why before changing the number.

- [ ] **Step 5: Run the full suite** in the background, output to the scratchpad. Expected: `OK`.

- [ ] **Step 6: Check the builder is untouched** (Review Focus 5): `git diff --stat 5fe030d -- tools`. Expected: empty.

- [ ] **Step 7: Commit** the files above, message "Play as Super Weapon: Alexander's table, tests".

### Task 2: Doc, and build into both Maps folders

**Files:**
- Create: `docs/play-as-super-weapon.md`
- Modify: the vault note `C:\Users\admin\Documents\Obsidian Vault\Game\Generals\Chaos - Plain USA, China, GLA vs the
  Generals.md` (Super Weapon row of the campaign table)

- [ ] **Step 1: Write `docs/play-as-super-weapon.md`**, the shape of `docs/play-as-air-force.md` (as corrected after
  its final review): what each copy gets; the stand-in / leftover table (his own Crusader, plain Paladin, Turret
  Paradrop); the ICBM-trigger table with "For Alexander"; rank powers (Spectre renames; Emergency Repair, Daisy Cutter,
  Leaflet Drop, MOAB, Pathfinder keep their names; udr's locks are switched off); USA10 left out; USA09's map.ini; the
  side bar (no block, why; the Cruise Missile clash on USA08/09; Chaos's own Carpet Bomb clash); safety checks; and an
  in-game checklist (each item ends `_pending_`):
  1. USA01 Chaos Super Weapon: you are Alexander (his buildings, units and promotion screen).
  2. Any map: once your rank allows, Turret Paradrop, A-10, Spectre, Hypersonic Cruise Missile, Daisy Cutter and the
     Particle Cannon fire from the side bar.
  3. USA02: your starting tanks are his Crusaders; USA04: your two gift tanks are plain Paladins.
  4. USA04: building a Particle Cannon starts the two enemy Scud Storms' countdowns.
  5. USA08: udr's A-10 strikes from the allied Command Center still come.
  6. USA09: your Command Center builds in about 20 s.
  7. USA12 loads and plays.
  8. USA01 Chaos Super Weapon loads and plays on Generals Vanguard.

- [ ] **Step 2: Check nothing is there yet:** no `USA?? Chaos Super Weapon` folder in
  `C:\Users\admin\Documents\Command and Conquer Generals Zero Hour Data\Maps` nor in
  `C:\Users\admin\Documents\GeneralsX\GeneralsZH\Maps`. Expected: none (if any exists, stop and ask).

- [ ] **Step 3: Build:** `python -I build_play_as_super_weapon.py`
  Expected: 11 "wrote ...\USA0N Chaos Super Weapon" lines; every map prints "no side-bar block (AmericaCommandCenter
  keeps ...)" and the own-clash line; USA09 prints the two moved Object blocks; USA08 and USA09 print the accepted
  Cruise Missile clash.

- [ ] **Step 4: Check one copy with the udr diff tool:** `python -I build_udr_diff.py --a "USA09 Chaos Laser -
  Unlocked" --b "USA09 Chaos Super Weapon"`. Expected: only the faction, `Lazr_` -> `SupW_` names and stand-ins, and
  the two map.ini header names.

- [ ] **Step 5: Copy the 11 folders to Vanguard's Maps** and compare file hashes. Expected: 11 folders, all equal.

- [ ] **Step 6: Run** `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"`. Expected: OK.

- [ ] **Step 7: Note the build** in the doc ("As built", date, both Maps folders, the udr diff result), set the vault
  table's Super Weapon row to the new set (`USA01-09, 11, 12 Chaos Super Weapon`, USA10 not needed) and its dates, and
  commit the doc, message "Play as Super Weapon: doc, built into both Maps folders".

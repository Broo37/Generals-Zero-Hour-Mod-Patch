# Play as Air Force Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Eleven copies `USA01 Chaos Air Force` ... `USA12 Chaos Air Force` (no USA10) of udr's Townes missions where the player is General Granger, built into both Maps folders.

**Architecture:** A new `play_as.TOWNES_SOURCE` and Granger's `General` table (`build_play_as_air_force.py`), plus two small additions to the shared builder `tools/play_as.py`: idle sides that already have the general's faction (USA12), and map.ini `Object` blocks of source things moved to the general's (USA09). Everything else is the Toxin set's machinery, unchanged.

**Tech Stack:** Python 3 stdlib, unittest; reads the installed Chaos v49 and udr's maps in the user's Maps folder.

**Spec:** `docs/superpowers/specs/2026-12-16-play-as-air-force-design.md`

## Global Constraints

- Search with `rg` or the Grep tool only, never `grep`/`egrep`/`fgrep`/`git grep`. Worktrees only under `cnc-generals\.claude\worktrees\`.
- udr's folders and Chaos's files are only read. New map folders only; nothing in Maps is overwritten or moved.
- The Tao, Infantry, Demolition and Toxin copies (48 folders) must rebuild byte-identical; their tests stay unchanged apart from the shared name lists (`CopyNameTest`, `test_every_play_as_copy_is_ours`).
- Copy names: `USA0N Chaos Air Force` (`map_word="Air Force"`); source map word `"Laser - Unlocked"`; USA10 is not a source.
- Names are Chaos's exact spelling (`canonical`); the engine matches map.ini `Object` names exactly.
- Tests: `python -I -m unittest discover -s tests -t . -p "<file>"`; full suite `python -I -m unittest discover -s tests -t .` (about 13 min, run in the background with output to the scratchpad).
- Commits end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_01RuKyLRpk1711PzXDbZ49Le`. No push.

## Review Focus

1. USA12's idle Air Force side: the "already swapped" check skips only a side the table names that has his faction and nothing on it; a named side with placed objects, scripts or script mentions stops the build. Pinned by Task 1 `test_a_busy_idle_side_stops_the_build` and `test_idle_side_must_have_his_faction`.
2. USA09's map.ini: only the two `Object` header names change (to Chaos's exact `AirF_AmericaCommandCenter` / `AirF_AmericaWarFactory`), every other byte of udr's text stays. Pinned by Task 2 `test_usa09_headers_move`.
3. The capture clashes: exactly the accepted ones on USA01, 02, 04, 06, 08, 09, 11, 12 and none elsewhere. Pinned by Task 2 `SideBarTest`.
4. A leftover is never placed, put in a team or created for anyone (a placed leftover would put a Laser unit on Granger's side). Pinned by Task 2 `test_leftovers_are_never_placed_or_created`.
5. The 48 older copies come out byte-identical after the builder change. Pinned by Task 2 Step 7.

---

### Task 1: Townes's source and Granger's table pass the Chaos checks

**Files:**
- Create: `build_play_as_air_force.py`, `tests/test_play_as_air_force.py`
- Modify: `tools/play_as.py` (`TOWNES_SOURCE`, `General.idle_sides`, `check_idle`, `player_side`, `swap_edits`, `play_as`, `new_clashes`, module docstring), `tests/test_play_as.py` (`SourceTest`, `CopyNameTest`), `build_udr_diff.py` (`_OURS`), `tests/test_udr_diff.py`

**Interfaces:**
- Produces: `play_as.TOWNES_SOURCE: Source`; `General.idle_sides: dict = {}` (`{source map: frozenset(side names)}`); `play_as.check_idle(gen, buf, idle) -> None` (PlayAsMismatch unless each idle side is on the map, has `gen.faction`, owns no placed object through its teams, has no scripts, and no script param names it or one of its teams); `player_side(gen, buf, kept=frozenset(), idle=frozenset())` (calls `check_idle` when `idle`, then ignores idle sides in the "already swapped" check); `swap_edits(..., kept=frozenset(), idle=frozenset())`, `play_as(chaos, gen, buf, gifts=(), kept=frozenset(), idle=frozenset())` and `new_clashes(..., kept=frozenset(), idle=frozenset())` pass `idle` to `player_side`; `build_play_as_air_force.AIR_FORCE` and its constants `AIR_FORCE_FACTION`, `TOWNES_MAPS`, `STAND_INS`, `LEFTOVERS`, `SCIENCES`, `IDLE_SIDES`, `ACCEPTED_CLASHES`, `COMMENT`, `COPIES`, `main(argv=None)`.

- [ ] **Step 1: Write the failing tests.** `tests/test_play_as_air_force.py`, layout of `tests/test_play_as_toxin.py`
  (helpers `usa_path`/`load_usa`/`usa_ini`/`idle_of`/`chaos`, `USA` = the 11 source names, `HAVE_USA` skip):
  - `TableTest.test_table`: `(label, map_word, faction, prefix, own_cc, side_bar, script_prefix)` ==
    `("Air Force", "Air Force", "FactionAmericaAirForceGeneral", "AirF_", "AirF_AmericaCommandCenter",
    "AirF_SpecialPowerShortcutUSA", "PlayAsAirForce_")`; `source is play_as.TOWNES_SOURCE`; `copies[0] ==
    ("USA01 Chaos Laser - Unlocked", "USA01 Chaos Air Force")`, 11 copies, none with "USA10"; `(twins, twin_lines,
    kept_sides) == ({}, {}, {})`; `(cc_tags, expected_clashes, own_clashes, map_cc_tags) == ({}, [], [], {})`;
    `no_fix == frozenset(USA)`.
  - `test_granger_names`: `STAND_INS == {"Lazr_AmericaTankCrusader": "AirForce_AmericaTankCrusader",
    "Lazr_AmericaTankPaladin": "AmericaTankPaladin", "Lazr_SCIENCE_Paradrop1/2/3": "SCIENCE_HALOdrop1/2/3"}` (written
    out); `LEFTOVERS` == the spec's 7 names; `SCIENCES` == `SCIENCE_SpectreGunshipSolo`/`Solo2`/`Solo3` ->
    `SCIENCE_SpectreGunship1/2/3` and `SCIENCE_EmergencyRepair1/2/3` -> `Early_SCIENCE_EmergencyRepair1/2/3`;
    `IDLE_SIDES == {"USA12 Chaos Laser - Unlocked": frozenset({"PlyrAmericaAirForceGeneral"})}`; the `is` checks
    that the General holds the module constants.
  - `test_accepted_clashes`: `HALO = ("SuperweaponHALOdrop", "GLACommandCenter", "SuperweaponRebelAmbush")`;
    `ACCEPTED_CLASHES == {USA01, 02, 04, 06, 08, 09, 11: [HALO], USA12: [HALO, ("SuperweaponHALOdrop",
    "Chem_GLACommandCenter", "Chem_SuperweaponRebelAmbush")]}` (order as `new_clashes` returns them; fix the order
    in the table, not in `new_clashes`, if the first run shows the other).
  - `NamesTest` (skip unless `HAVE_CHAOS_INI`): `test_twin` (`Lazr_AmericaCommandCenter` ->
    `AirF_AmericaCommandCenter`, `Lazr_AmericaWarFactory` -> `AirF_AmericaWarFactory`), `test_stand_ins`,
    `test_leftovers`, `test_unknown_name_stops_the_build` (`Lazr_NoSuchThing`), `test_installed_chaos_passes`
    (`check_names`, `check_chaos`), `test_no_side_bar_clash` (`lend_lease.side_bar_clashes(chaos,
    ["AmericaCommandCenter", "AirF_AmericaCommandCenter"], side_bar="AirF_SpecialPowerShortcutUSA") == []`).
  - `IdleSideTest` (skip unless `HAVE_USA`), on USA12 (`U12`):
    `test_player_side_skips_the_idle_side`: `player_side(AIR_FORCE, buf, idle=IDLE_SIDES[U12]) == "player0001"`;
    without `idle` it raises "already swapped";
    `test_idle_side_must_have_his_faction`: `idle={"PlyrAmericaAirForceGeneral", "player0001"}` raises naming
    `player0001` (a Laser side);
    `test_a_busy_idle_side_stops_the_build` (Review Focus 1): on `play_as.play_as(chaos, AIR_FORCE, buf,
    idle=...)[0]` (player0001 now Granger's), `check_idle(AIR_FORCE, swapped, {"player0001"})` raises naming
    `player0001`; `check_idle` with `{"NoSuchSide"}` raises "not on the map".
  - `tests/test_play_as.py`: `SourceTest.test_townes_source` (the spec's fields; `maps` = USA01-09, 11, 12;
    `(gifts, drain, truck_maps, upgrade_slots)` empty); `CopyNameTest.GENERALS` gets `air_force.AIR_FORCE`, the first
    test's list gets `"USA01 Chaos Air Force"`, `test_48_names...` becomes `test_59_names_none_a_source_name` (59).
  - `tests/test_udr_diff.py`: `test_every_play_as_copy_is_ours` covers `build_play_as_air_force.AIR_FORCE`.

- [ ] **Step 2: Run them to see them fail**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"` and `... -p "test_udr_diff.py"`
Expected: `No module named 'build_play_as_air_force'` import errors; the Tao, Infantry, Demolition and Toxin files pass.

- [ ] **Step 3: Implement**
  - `tools/play_as.py`: `TOWNES_SOURCE` after `KASSAD_SOURCE` (maps `tuple(f"USA{n:02d} Chaos Laser - Unlocked" for n
    in range(1, 13) if n != 10)`); `General.idle_sides` after `map_cc_tags`, commented; `check_idle` next to
    `player_side` (owners from `mapfile.team_owners`, placed from `mapfile.placed`, scripts from
    `mapfile.iter_scripts` (`s.side` and every condition/action param's `str_value`), faction from the
    `mapswap.string_refs` faction refs); the `idle` parameter through `player_side`, `swap_edits`, `play_as`,
    `new_clashes`; `build` passes `idle = gen.idle_sides.get(src_name, frozenset())` to `play_as` and `new_clashes`.
    `check_chaos`: every `idle_sides` key is one of the source's maps. Docstring: add Granger and Townes.
  - `build_play_as_air_force.py`: Toxin's file shape; values as the tests; `no_fix=frozenset(TOWNES_MAPS)`;
    `fix_comment` = `COMMENT` = `"; Play as Air Force (build_play_as_air_force.py)"` (unused: no block).
  - `build_udr_diff.py`: `_OURS` alternation gets `Air Force`.

- [ ] **Step 4: Run the tests to see them pass**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"` and `... -p "test_udr_diff.py"`
Expected: all OK.

- [ ] **Step 5: Commit** the files above, message "Play as Air Force: Townes's source, Granger's table, idle sides".

### Task 2: The eleven copies are right

**Files:**
- Modify: `tools/play_as.py` (`rename_ini_objects`, `build`), `tests/test_play_as_air_force.py`
- Create: `docs/play-as-air-force.md`

**Interfaces:**
- Consumes: Task 1's `AIR_FORCE`, `idle` parameters, `IDLE_SIDES`, `ACCEPTED_CLASHES`.
- Produces: `rename_ini_objects(chaos, gen, text) -> (str | None, [(old, new)])`: each `Object <name>` header line
  (line start, `Object` in any case, outside a comment) whose name has the source prefix gets `new_name`'s name, the
  rest of the text byte-identical; `None` -> `(None, [])`; PlayAsMismatch when the name is a leftover or the general's
  name already has an `Object` block in the text. `build` calls it on udr's map.ini before `fix_map_ini`, prints
  `map.ini: Object blocks moved to <label>'s: <old> -> <new>, ...` when it moved any, and `map.ini: no side-bar block
  needed` instead of the empty "keeps" line when `cc_tags` is empty.

- [ ] **Step 1: Write the failing tests** in `tests/test_play_as_air_force.py`:
  - `SwapTest` (all 11 maps, `idle=idle_of(src)`): `test_player_side_is_the_human_side` with `PLAYERS` = Player,
    Player, Player, ThePlayer, PlyrAmericaAirForce, ThePlayer, Player, The_Player, ThePlayer, PlyrPLAYER, player0001;
    `test_refuses_its_own_output`; `test_change_counts_are_pinned` with the dry run's counts:

```python
EXPECTED_CHANGES = {
    USA[0]: {"faction": 1, "object": 72, "param": 33, "science": 3},
    USA[1]: {"faction": 1, "object": 44},
    USA[2]: {"faction": 1, "object": 38, "param": 3},
    USA[3]: {"faction": 1, "object": 43, "team_unit": 45, "param": 34, "science": 4},
    USA[4]: {"faction": 1, "object": 56, "team_unit": 14, "param": 40},
    USA[5]: {"faction": 1, "object": 58, "team_unit": 3, "param": 19, "science": 2},
    USA[6]: {"faction": 1, "object": 39, "param": 58},
    USA[7]: {"faction": 1, "object": 33, "team_unit": 5, "param": 4},
    USA[8]: {"faction": 1, "object": 12, "team_unit": 22, "param": 5},
    USA[9]: {"faction": 1, "object": 9, "team_unit": 42, "param": 67},
    USA[10]: {"faction": 1, "object": 12, "param": 43},
}   # totals: faction 11, object + team_unit + param 853, science 9, no unlock
```

    `test_sides_that_become_yours` (only the human side gets Granger's faction; on USA12 the idle side keeps it and
    stays idle: `check_idle` passes on the copy); `test_no_laser_left` (only leftovers keep `Lazr_`);
    `test_only_planned_strings_change` (Toxin's); `test_rank_powers` (the player's `PLAYER_SCIENCE_AVAILABILITY`
    lines: a `SCIENCES` key becomes its value, a Paradrop stand-in becomes `SCIENCE_HALOdrop<n>`, availability kept,
    everything else unchanged); `test_grants_are_renamed_too`; `test_no_added_lines` (`add_twins` adds nothing on
    any map); `test_leftovers_are_never_placed_or_created` (Review Focus 4: no placed object or team unit has a
    leftover template, and no action whose name starts with `CREATE_` names one, on udr's maps; so the copies can't
    either); `test_stand_ins_where_udr_counts_them` (USA04: every placed or team `Lazr_AmericaTankPaladin` of udr's is
    an `AmericaTankPaladin` in the copy, and every `Lazr_AmericaTankCrusader` an `AirForce_AmericaTankCrusader`).
  - `MapIniTest`: `test_usa09_headers_move` (Review Focus 2): on udr's USA09 text, `rename_ini_objects` returns
    `[("Lazr_AmericaCommandCenter", "AirF_AmericaCommandCenter"), ("Lazr_AmericaWarFactory",
    "AirF_AmericaWarFactory")]` and a text equal to udr's with exactly those two names replaced (compare
    `text.replace(...)` of both); `fix_map_ini(AIR_FORCE, renamed, add_block=False) == renamed`, while
    `fix_map_ini` on udr's text raises PlayAsMismatch; `test_other_maps_have_nothing_to_move`: every other USA map's
    text comes back unchanged with `[]`, and so does every Kwai and Kassad source map.ini with Tao's and Toxin's
    tables; `test_a_leftover_header_stops_the_build` (`"Object Lazr_CelebrusTurret\r\nEnd\r\n"`);
    `test_a_second_block_stops_the_build` (`Object Lazr_AmericaWarFactory` and `Object AirF_AmericaWarFactory` in
    one text); `test_no_map_ini` (`(None, [])`); `test_comments_and_other_keys_stay`
    (`"; Object Lazr_AmericaWarFactory\r\nObjectCreationList Lazr_AmericaWarFactory\r\n"` comes back unchanged with
    `[]`).
  - `SideBarTest`: for each map, `new_clashes(chaos, AIR_FORCE, before, ini, after, renamed_ini, idle=...)` ==
    `ACCEPTED_CLASHES.get(src, [])` (Review Focus 3).
  - `BuildTest` (scratch Maps holding copies of USA01, USA03, USA09, USA12; builds USA01, USA09, USA12):
    `test_the_copy_holds_the_sources_files_renamed` (map.ini only where udr has one; USA12's
    `New Text Document.txt` not copied); `test_the_copy_is_the_swapped_map`; `test_map_ini` (USA01 byte-identical
    to udr's; USA09 == `rename_ini_objects(...)[0]`, holds no `Lazr_`); `test_an_unaccepted_clash_stops_the_build`
    (USA01 with `accepted_clashes={}`, message names `GLACommandCenter`, no folder written);
    `test_an_accepted_clash_that_stops_happening_stops_the_build` (USA03 given USA01's list);
    `test_rebuilding_gives_the_same_files` (USA12).

- [ ] **Step 2: Run them to see them fail**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as_air_force.py"`
Expected: `rename_ini_objects` missing; `BuildTest` stops on USA09's map.ini ("map.ini names Townes things").

- [ ] **Step 3: Implement** `rename_ini_objects` and the `build` changes above in `tools/play_as.py`.

- [ ] **Step 4: Run the tests to see them pass**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"`
Expected: all OK. If a pinned count differs from the dry run, stop and find out why before changing the number.

- [ ] **Step 5: Write `docs/play-as-air-force.md`**, the shape of `docs/play-as-toxin.md`: what each copy gets, the
  twin count and the stand-in / leftover table, the science renames, USA10 left out and why, the side-bar section
  (no block needed; the capture clash with the engine-source finding from the Toxin doc; the 8 maps), USA09's
  map.ini, USA12's idle side, the ICBM side effect, build and Vanguard notes, tests, and an in-game checklist (each
  item ends `_pending_`):
  1. USA01 Chaos Air Force: you are Granger (Air Force buildings and units, his promotion screen).
  2. USA01: the promotion screen's locks follow udr's mission (HALO Drop, A-10 and Spectre where udr locked
     Townes's Paradrop, A-10 and Spectre).
  3. Side bar: HALO Drop, A-10, Spectre, Carpet Bomb and the Particle Cannon fire from it.
  4. USA04: your Paladins are plain Paladins; Crusader spots and reinforcements are Sheridans.
  5. USA06 (or USA04): building a Particle Cannon wakes the enemy's superweapon as udr scripted.
  6. USA09: your Command Center builds in 20 s and the drone gun upgrade is there, as udr gave Townes.
  7. USA12 loads and plays (the idle Air Force side).
  8. USA01 Chaos Air Force loads and plays on Generals Vanguard.

- [ ] **Step 6: Run the full suite** in the background, output to the scratchpad.
  Expected: `OK`.

- [ ] **Step 7: Rebuild the 48 older copies into a scratch Maps folder and compare** (Review Focus 5): a scratchpad
  script copies each source folder (`mapcopy.source_folder`, so the China Tank originals come from their backup) into
  a temp Maps folder, runs `play_as.build` for `TAO_GENERAL`, `INFANTRY`, `DEMOLITION`, `TOXIN` (after each
  `check_chaos`), and compares every file of each built folder with the same folder in the user's Maps.
  Expected: `48 folders identical`.

- [ ] **Step 8: Commit** `tools/play_as.py tests/test_play_as_air_force.py docs/play-as-air-force.md`, message
  "Play as Air Force: map.ini Object blocks move to Granger's, capture clashes accepted, tests and doc".

### Task 3: Build into both Maps folders

**Files:**
- Modify: `docs/play-as-air-force.md` (as-built lines); the vault note
  `C:\Users\admin\Documents\Obsidian Vault\Game\Generals\Chaos - Plain USA, China, GLA vs the Generals.md` (Air Force
  row of the campaign table)

- [ ] **Step 1: Check nothing is there yet:** no `USA?? Chaos Air Force` folder in
  `C:\Users\admin\Documents\Command and Conquer Generals Zero Hour Data\Maps` nor in
  `C:\Users\admin\Documents\GeneralsX\GeneralsZH\Maps`. Expected: none (if any exists, stop and ask).

- [ ] **Step 2: Build:** `python -I build_play_as_air_force.py`
  Expected: 11 "wrote ...\USA0N Chaos Air Force" lines; USA09 prints the two moved Object blocks; every map prints
  "no side-bar block needed"; the 8 maps print their accepted clash lines.

- [ ] **Step 3: Check one copy with the udr diff tool:** `python -I build_udr_diff.py --a "USA09 Chaos Laser - Unlocked"
  --b "USA09 Chaos Air Force"`. Expected: only the faction, `Lazr_` -> `AirF_` names and stand-ins, and the two map.ini
  header names.

- [ ] **Step 4: Copy the 11 folders to Vanguard's Maps** and compare file hashes. Expected: 11 folders, all equal.

- [ ] **Step 5: Run** `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"`. Expected: OK.

- [ ] **Step 6: Note the build** in `docs/play-as-air-force.md` (date, both Maps folders), set the vault table's Air
  Force row to the new set (`USA01-09, 11, 12 Chaos Air Force`, USA10 not needed), and commit the doc, message
  "Play as Air Force: built into both Maps folders".

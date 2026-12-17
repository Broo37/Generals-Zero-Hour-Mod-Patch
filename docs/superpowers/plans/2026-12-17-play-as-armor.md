# Play as Armor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Eleven copies of udr's Townes missions, `USA01 Chaos Armor` ... `USA12 Chaos Armor` (no USA10), where the
player is the Armor General, built into both Maps folders.

**Architecture:**
- The Armor `General` table (`build_play_as_armor.py`) sits on the existing `play_as.TOWNES_SOURCE`.
- The shared builder `tools/play_as.py` is not changed.
- `build_udr_diff._OURS` learns the new map word.

**Tech Stack:** Python 3 stdlib, unittest. The tests read the installed Chaos v49 and udr's maps in the user's Maps
folder.

**Spec:** `docs/superpowers/specs/2026-12-17-play-as-armor-design.md`

## Global Constraints

- **Search and worktrees:** search with `rg` or the Grep tool only, never `grep`/`egrep`/`fgrep`/`git grep`. Create
  worktrees only under `cnc-generals\.claude\worktrees\`.
- **Read-only sources:** udr's folders and Chaos's files are only read. Write new map folders only; nothing in Maps is
  overwritten or moved.
- **Older copies stay untouched:** `tools/` stays unchanged, so the 70 older play-as copies rebuild byte-identical.
  Their tests stay unchanged, apart from the shared name lists (`CopyNameTest`, `test_every_play_as_copy_is_ours`).
- **Copy names:** `USA0N Chaos Armor` (`map_word="Armor"`). USA10 is not a source.
- **No block:** no map.ini side-bar block on any map (`no_fix` = all 11). The only clashes are the accepted ones in
  Task 1.
- **Tests:**
  - one file: `python -I -m unittest discover -s tests -t . -p "<file>"`;
  - full suite: `python -I -m unittest discover -s tests -t .` (about 10 min; run it in the background with output
    to the scratchpad).
- **Commits:** end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_01RuKyLRpk1711PzXDbZ49Le`. Push and merge only as in "Finish" below.

## Review Focus

1. **Side-bar clashes:** each map's new clashes are exactly `ACCEPTED_CLASHES[map]`, and nothing is left after
   `cc_tags` (no own clash). That means the B-52 clash on USA08/09 and the Artillery Barrage clash with captured
   GLA/China/Thrax Command Centers on 9 maps. Pinned by Task 1 `SideBarTest`, `test_installed_chaos_passes` and
   `test_no_own_clash`.
2. **No copy's map.ini adds a module removal:** each copy removes exactly the modules udr's map.ini removes (USA09's
   Strategy Center spy tag), none from `AmericaCommandCenter`, and holds no fix comment. Pinned by Task 1
   `test_map_ini`.
3. **No unbuildable twin reaches a map:** no copy names `Armor_AmericaVehicleTomahawk` or `Armor_AmericaVehicleDualM198`,
   and every `Armor_` name the swap writes for an object is his to build. Pinned by Task 1 `test_no_unbuildable_twin`
   and `test_every_armor_name_is_his_to_build`.
4. **Leftovers stay passive:** a leftover is never placed, put in a team or created for anyone. Pinned by Task 1
   `test_leftovers_are_never_placed_or_created`.
5. **The 70 older copies are untouched:** `git diff 6212b82 -- tools` is empty at the end of Task 1 (Step 6).

---

### Task 1: The Armor table and the eleven swapped maps

**Files:**
- Create: `build_play_as_armor.py`, `tests/test_play_as_armor.py`
- Modify: `tests/test_play_as.py` (`CopyNameTest`), `build_udr_diff.py` (`_OURS`), `tests/test_udr_diff.py`

**Interfaces:**
- Consumes (unchanged): `play_as.TOWNES_SOURCE`, `play_as.General`, `play_as.main`, `play_as.rename_ini_objects`,
  `play_as.new_clashes`, `play_as.build`.
- Produces:
  - `build_play_as_armor.ARMOR: play_as.General`;
  - constants `ARMOR_FACTION`, `TOWNES_MAPS`, `STAND_INS`, `LEFTOVERS`, `SCIENCES`, `CC_TAGS`, `EXPECTED_CLASHES`,
    `ACCEPTED_CLASHES`, `COMMENT`, `COPIES`;
  - `main(argv=None)`.

- [ ] **Step 1: Write the failing tests.** File `tests/test_play_as_armor.py`, in the layout of
  `tests/test_play_as_super_weapon.py`. Shared constants:

```python
B52 = ("SuperweaponB52CruisMissileStrike", "AmericaCommandCenter", "SuperweaponCarrierAirstrike")
ARTY_GLA = ("SuperweaponUSAArtilleryBarrage", "GLACommandCenter", "SuperweaponSkydiverBomb")
ARTY_CHINA = ("SuperweaponUSAArtilleryBarrage", "ChinaCommandCenter", "SuperweaponArtilleryBarrage")
ARTY_CHEM = ("SuperweaponUSAArtilleryBarrage", "Chem_GLACommandCenter", "SuperweaponSkydiverBomb")
```

  - **`TableTest`:**
    - `test_table`:
      - `(label, map_word, faction, prefix, own_cc, side_bar, script_prefix)` == `("Armor", "Armor",
        "FactionAmericaArmorGeneral", "Armor_", "Armor_AmericaCommandCenter", "Armor_SpecialPowerShortcutUSA",
        "PlayAsArmor_")`;
      - `source is play_as.TOWNES_SOURCE`;
      - `copies[0] == ("USA01 Chaos Laser - Unlocked", "USA01 Chaos Armor")`, 11 copies, none with "USA10";
      - twins, twin_lines, kept_sides, idle_sides and map_cc_tags are all empty;
      - `no_fix == frozenset(USA)`, `own_clashes == []`.
    - `test_armor_names`:
      - `STAND_INS` written out, 13 entries: Tomahawk -> `Armor_ArmericaVehicleHowitzer`, Comanche ->
        `Armor_AmericaVehicleLittleBird`, FireBase -> `AmericaFireBase`, ChronoSoldier ->
        `AmericaInfantryChronoSoldier`, Pathfinder -> `AmericaInfantryPathfinder`, `Lazr_SCIENCE_Paradrop1/2/3` ->
        `SCIENCE_CrusaderParadrop1/2/3`, `Lazr_SCIENCE_A10ThunderboltMissileStrike1/2/3` ->
        `SCIENCE_A10ThunderboltMissileStrike1/2/3`;
      - `LEFTOVERS` == the Super Weapon set's 7 plus `Lazr_AmericaVehicleDualM198` and `Lazr_AmericaJetStealthFighter`;
      - `SCIENCES == {}`;
      - `is` checks that the General holds the module constants.
    - `test_side_bar_table`:
      - `CC_TAGS == {"ModuleTag_Hornet01": "SuperweaponCarrierAirstrike"}`, `EXPECTED_CLASHES == [B52]`;
      - `ACCEPTED_CLASHES` == the dry run's, in its order: `{USA01: [ARTY_GLA], USA02: [ARTY_GLA], USA04: [ARTY_GLA],
        USA06: [ARTY_CHINA, ARTY_GLA], USA07: [ARTY_CHINA], USA08: [ARTY_GLA, B52], USA09: [ARTY_GLA, B52],
        USA11: [ARTY_GLA], USA12: [ARTY_CHEM, ARTY_GLA]}`. The keys are the source names `USA[i]`; USA03 and USA05
        are absent.
  - **`NamesTest`** (skip unless `HAVE_CHAOS_INI`):
    - `test_twin`: `Lazr_AmericaCommandCenter` -> `Armor_AmericaCommandCenter`, `Lazr_AmericaTankCrusader` ->
      `Armor_AmericaTankCrusader`, `Lazr_AmericaTankPaladin` -> `Armor_AmericaTankPaladin`;
    - `test_stand_ins` (a stand-in beats the existing `Armor_AmericaVehicleTomahawk` twin);
    - `test_leftovers` (`Lazr_AmericaVehicleDualM198` -> None);
    - `test_unknown_name_stops_the_build`;
    - `test_installed_chaos_passes` (`check_names`, `check_chaos`);
    - `test_no_own_clash`: `side_bar_clashes` with `CC_TAGS` removed == [].
  - **`SwapTest`** (all 11 maps):
    - `test_player_side_is_the_human_side` (the Super Weapon `PLAYERS`);
    - `test_refuses_its_own_output`;
    - `test_change_counts_are_pinned` with the dry run's counts:

```python
EXPECTED_CHANGES = {
    USA[0]: {"faction": 1, "object": 72, "param": 32, "unlock": 2},
    USA[1]: {"faction": 1, "object": 44},
    USA[2]: {"faction": 1, "object": 38, "param": 3},
    USA[3]: {"faction": 1, "object": 43, "team_unit": 45, "param": 34, "unlock": 2},
    USA[4]: {"faction": 1, "object": 56, "team_unit": 14, "param": 40, "unlock": 1},
    USA[5]: {"faction": 1, "object": 58, "team_unit": 3, "param": 19},
    USA[6]: {"faction": 1, "object": 39, "param": 56},
    USA[7]: {"faction": 1, "object": 33, "team_unit": 5, "param": 4},
    USA[8]: {"faction": 1, "object": 12, "team_unit": 22, "param": 5},
    USA[9]: {"faction": 1, "object": 9, "team_unit": 42, "param": 66},
    USA[10]: {"faction": 1, "object": 12, "param": 42},
}   # totals: faction 11, object + team_unit + param 848, unlock 5, no science
```

    - `test_sides_that_become_yours`, `test_no_laser_left`, `test_only_planned_strings_change`;
    - `test_rank_powers`: 6 names renamed (3 Crusader Paradrop + 3 A-10 stand-ins, USA01), 5 lines set to Available;
    - `test_unlocks_are_the_plain_a10_in_switched_off_scripts`: each unlock line names
      `SCIENCE_A10ThunderboltMissileStrike2/3`, in USA01 `Limit Player Rank`, USA04 `TechTree_Setup` and USA05
      `Setup_CommandBar`. Each such script is inactive, and no `ENABLE_SCRIPT` names it;
    - `test_no_townes_science_left_where_he_has_his_own`: the Townes-only names left in the player's science lines ==
      `{SCIENCE_AmericaMechAmbush, SCIENCE_Pathfinder, SCIENCE_SpectreGunshipSolo, ...Solo2, ...Solo3,
      SCIENCE_USALaserArtillary}`;
    - `test_superweapon_triggers` (the Super Weapon sets, with `cannon = "Armor_AmericaParticleCannonUplink"`);
    - `test_no_added_lines`;
    - `test_leftovers_are_never_placed_or_created` (Review Focus 4);
    - `test_stand_ins_where_udr_counts_them`: every Tomahawk -> Mammoth Mattress, every Comanche -> Missile Bird
      (including USA04 HillBase's two checks), every Paladin -> Mammoth, every Crusader -> Wraith;
    - `test_no_unbuildable_twin` (Review Focus 3);
    - `test_every_armor_name_is_his_to_build`: every `Armor_` object name the swap writes is in
      `unit_lookup.buildable(chaos, SimpleNamespace(template=ARMOR_FACTION))`, 32 of them (30 twins plus the two
      stand-ins);
    - `test_usa11_ambush_keeps_its_patriot_route`: in USA11's three `Use Rebel AmbushNN` scripts, one OR branch names
      `AmericaFireBase` and the other `Armor_AmericaPatriotBattery`.
  - **`MapIniTest`:**
    - `test_usa09_headers_move` (`Armor_` names);
    - `test_other_maps_have_nothing_to_move`;
    - `test_a_leftover_header_stops_the_build`;
    - `test_a_stand_in_header_stops_the_build` (`Lazr_AmericaFireBase`, whose stand-in has no prefix);
    - `test_a_second_block_stops_the_build` (`Armor_AmericaWarFactory`);
    - `test_no_map_ini`.
  - **`SideBarTest.test_new_clashes_are_exactly_the_accepted_ones`** (Review Focus 1).
  - **`BuildTest`** (scratch Maps holding copies of USA01, USA03, USA08 and USA09; builds USA01, USA08 and USA09):
    - `test_the_copy_holds_the_sources_files_renamed`, `test_the_copy_is_the_swapped_map`;
    - `test_map_ini` (Review Focus 2): USA01's and USA08's equal udr's byte for byte (or are absent), and USA09's ==
      `rename_ini_objects` of udr's. Then, for each built map.ini: RemoveModule lines == udr's, none on
      `AmericaCommandCenter`, and `fix_comment` absent;
    - `test_an_unaccepted_clash_stops_the_build` (USA08 with `accepted_clashes={}`: no folder written);
    - `test_an_accepted_clash_that_stops_happening_stops_the_build` (USA03 given `[B52]`);
    - `test_rebuilding_gives_the_same_files` (USA08).
  - **`tests/test_play_as.py`:** `GENERALS` gets `armor.ARMOR`, the first list gets `"USA01 Chaos Armor"`, and
    `test_70_names_none_a_source_name` becomes `test_81_names_none_a_source_name` (81).
  - **`tests/test_udr_diff.py`:** `test_every_play_as_copy_is_ours` covers `build_play_as_armor.ARMOR`.

- [ ] **Step 2: Run them to see them fail**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"`, then the same with `-p "test_udr_diff.py"`.
Expected: `No module named 'build_play_as_armor'` errors; the other play-as files pass.

- [ ] **Step 3: Implement** `build_play_as_armor.py` and add `Armor` to `build_udr_diff._OURS`.
  - Use the shape of the Super Weapon file, with the values the tests give.
  - Set `fix_comment=COMMENT="; Play as Armor (build_play_as_armor.py)"` (unused: there is no block).

- [ ] **Step 4: Run the tests to see them pass**

Run: the same two commands as Step 2.
Expected: all OK. If a pinned count differs from the dry run, stop and find out why before changing the number.

- [ ] **Step 5: Run the full suite** in the background, with output to the scratchpad. Expected: `OK`.

- [ ] **Step 6: Check the builder is untouched** (Review Focus 5): `git diff --stat 6212b82 -- tools`. Expected: empty.

- [ ] **Step 7: Commit** the files above, message "Play as Armor: the Armor General's table, tests".

### Task 2: Doc, and build into both Maps folders

**Files:**
- Create: `docs/play-as-armor.md`
- Modify: the vault note `C:\Users\admin\Documents\Obsidian Vault\Game\Generals\Chaos - Plain USA, China, GLA vs the
  Generals.md` (the Armor row of the campaign table)

- [ ] **Step 1: Write `docs/play-as-armor.md`**, in the shape of `docs/play-as-super-weapon.md`.
  - **Sections:**
    - what each copy gets;
    - the stand-in / leftover table (Wraith, Mammoth, Mammoth Mattress, Missile Bird, plain Fire Base / Chrono
      Soldier / Pathfinder, Crusader Paradrop, the plain A-10);
    - the ICBM-trigger table with "For the Armor General";
    - the USA11 ambush and USA04 HillBase notes;
    - rank powers (no renames; what stays; the 5 unlocks sit in udr's switched-off scripts);
    - USA10 left out; USA09's map.ini;
    - the side bar (no block; the B-52 clash on USA08/09; the Artillery Barrage capture clash);
    - safety checks;
    - an in-game checklist.
  - **Wording rule:** before writing a power's display name, check it in Chaos's `Generals.str`.
  - **Checklist** (each item ends `_pending_`):
    1. USA01 Chaos Armor: you are the Armor General (his buildings, units and promotion screen).
    2. Any map: once your rank allows, his A-10, Artillery Barrage, Crusader Paradrop, B-52 strike and Daisy Cutter
       fire from the side bar.
    3. USA02: your starting tanks are Wraiths. USA04: your two gift tanks are Mammoths.
    4. USA05: your helicopters are Missile Birds.
    5. USA04: building a Particle Cannon starts the two enemy Scud Storms' countdowns.
    6. USA11: once you have a War Factory, Barracks and a Patriot, the GLA Rebel Ambush comes.
    7. USA09: your Command Center builds in about 20 s.
    8. USA12 loads and plays, and USA01 Chaos Armor loads and plays on Generals Vanguard.

- [ ] **Step 2: Check nothing is there yet.** Look for a `USA?? Chaos Armor` folder in
  `C:\Users\admin\Documents\Command and Conquer Generals Zero Hour Data\Maps` and in
  `C:\Users\admin\Documents\GeneralsX\GeneralsZH\Maps`. Expected: none. If any exists, stop and ask.

- [ ] **Step 3: Build:** `python -I build_play_as_armor.py`
  Expected:
  - 11 "wrote ...\USA0N Chaos Armor" lines;
  - every map prints "no side-bar block (AmericaCommandCenter keeps ModuleTag_Hornet01 ...)";
  - USA09 prints the two moved Object blocks;
  - the accepted clashes print on the 9 maps.

- [ ] **Step 4: Check two copies with the udr diff tool:**
  - `python -I build_udr_diff.py --a "USA09 Chaos Laser - Unlocked" --b "USA09 Chaos Armor"`
  - the same for USA05.

  Expected: only the faction, `Lazr_` -> `Armor_` names and stand-ins (USA05: Missile Birds), and the two USA09
  map.ini header names.

- [ ] **Step 5: Copy the 11 folders to Vanguard's Maps** and compare file hashes. Expected: 11 folders, all equal.

- [ ] **Step 6: Run** `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"`. Expected: OK.

- [ ] **Step 7: Finish the docs and commit.**
  - Note the build in the doc ("As built", date, both Maps folders, the udr diff results).
  - Set the vault table's Armor row to the new set and its dates.
  - Commit the doc, message "Play as Armor: doc, built into both Maps folders".

## Finish (after the final review)

1. Merge into local main with `--no-ff` (fetch first, because other chats push too), then run the full suite on the
   merged tree.
2. When the user says to push: push a branch, open a PR, merge it yourself with a merge commit, and fast-forward local
   main. The merge is the user's standing call from 2026-12-17: "the repo is ours only so next time you can do auto
   merge".
3. Ask before removing the worktree.

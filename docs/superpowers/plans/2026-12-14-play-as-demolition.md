# Play as Demolition Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Twelve copies `GLA0N Chaos Stealth Ver2 - Demolition` of udr's GLA Stealth missions in the user's Maps
folder, played as Juhziz (Demolition General) instead of Kassad (Stealth General). They are built by the shared
`tools/play_as.py`, which learns a "from" general. The 24 Tao and Infantry copies stay byte for byte the same.

**Architecture:**
- `tools/play_as.py` gets a `Source` table (the "from" general).
  - `KWAI_SOURCE` holds today's module facts (the same objects).
  - `KASSAD_SOURCE` holds the GLA facts.
  - `General` points at a source and gains kept sides, leftovers, twins and no-fix maps.
- Three rules join the core, all no-ops on the China maps:
  - an owner rule that keeps strings belonging to kept sides (GLA09's Kassad enemy);
  - lock twins on maps with kept sides;
  - Karl Gerät twins next to udr's Scud Storm lines.
- `tools/mapswap.py` learns to copy a script action and insert it right after the original.

**Tech Stack:** Python 3.14 standard library, `unittest`. Tests read the installed Chaos v49 and the user's Maps
folder, and skip when either is missing.

**Spec:** `docs/superpowers/specs/2026-12-14-play-as-demolition-design.md`

## Global Constraints

- Branch `worktree-play-as-demolition`, worktree `.claude/worktrees/play-as-demolition`. Merge and push wait for the
  user.
- These stay unedited and green after every task: `tests/test_play_as_tao.py`, `tests/test_play_as_infantry.py`,
  `tests/test_lend_lease_fix.py`.
- The 24 copies `China0N Chaos Tank - Tao` / `- Infantry` built by the grown builder match the user's Maps folders
  byte for byte, all files (Task 6 proves it before anything is written to Maps).
- Never edit `tools/mapwrite.py`, Chaos's files, udr's folders, or the Tao or Infantry copies. Never touch other chats'
  files in the main checkout. New files use LF line endings.
- Kassad source: faction `FactionGLAStealthGeneral`, prefix `Slth_`, maps `GLA01 Chaos Stealth Ver2` ...
  `GLA12 Chaos Stealth Ver2`, own CC `Slth_GLACommandCenter`, side bar `Slth_SpecialPowerShortcutGLA`, plain CC
  `GLACommandCenter`, no gifts, drain, truck maps or upgrade slots.
- Juhziz:
  - names: label `Demolition`, faction `FactionGLADemolitionGeneral`, prefix `Demo_`, own CC `Demo_GLACommandCenter`,
    side bar `Demo_SpecialPowerShortcutGLA`, script prefix `PlayAsDemolition_`, power plant `None`;
  - stand-ins:
    - `Slth_GLAInfantryHijacker` → `GLAInfantryHijacker`
    - `Slth_GLAInfantryRocketSniper` → `Demo_GLAInfantryTunnelDefender`
    - `Slth_GLAInfantryFundamentalist` → `Demo_GLAInfantryFanatic`
  - leftovers: `Slth_GLAVehicleUnderminer`, `Slth_Command_ConstructGLATankUnderminer`, `Slth_GLAMachineGunSite`,
    `Slth_GLAVehicleAdvancedBiplane`;
  - science renames: `SCIENCE_RebelAmbush1/2/3` → `SCIENCE_TerroristAmbush1/2/3`.
- Juhziz's side bar:
  - plain-CC tags `{"ModuleTag_11": "SuperweaponRebelAmbush"}`;
  - expected clash before the fix: `[("Demo_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush")]`;
  - no side-bar block on `GLA06 Chaos Stealth Ver2`;
  - map.ini comment line: `; Play as Demolition (build_play_as_demolition.py): the plain GLA Command Center loses the power that shares a type with Juhziz's side-bar Terrorist Ambush`.
- Juhziz's kept sides: `{"GLA09 Chaos Stealth Ver2": {"TheEnemy", "TheEnemySub1", "TheEnemySub2", "example"}}`
  (`example` is a `FactionAmericaLaserGeneral` side: only presence is checked).
- Karl Gerät:
  - twins: `{"Demo_GLAScudStorm": "Demo_GLAKarlGeratSuperweapon", "Demo_Command_ConstructGLAScudStorm":
    "Demo_Command_ConstructGLAKarlGeratSuperweapon"}`; twin builder `Demo_GLAInfantryWorker`;
  - twin lines per map: GLA01-06 one each, GLA08 2, GLA09 2, GLA10 1; GLA07, 11 and 12 none (11 in all).
- Juhziz's accepted clashes:
  - GLA08, GLA10, GLA12: `("SuperweaponGLADemoParaBombing", "AmericaCommandCenter", "SuperweaponCarrierAirstrike")`
  - GLA06: `("Demo_SuperweaponRebelAmbush", "GLACommandCenter", "SuperweaponRebelAmbush")`
  - GLA09: `("Demo_SuperweaponRebelAmbush", "Slth_GLACommandCenter", "SuperweaponRebelAmbush")`
- Tests: `python -I -m unittest discover -s tests -t . -p "test_x.py"` (one file); whole suite without `-p`, redirected
  to a log in the scratchpad (it is slow), then read the tail.
- Text search: `rg` or the Grep tool only, never `grep`. Put this rule in every subagent prompt. A subagent that may
  create a git worktree creates it only under `<project>\.claude\worktrees\<name>`.
- Commit messages end with the two attribution lines from the session (Co-Authored-By, Claude-Session).

## Review Focus

1. **GLA09's owner rule missing a kept string.** The rule compares side and team names exactly, as the probe did.
   Expected: every string owned by a kept side stays: 3 Kassad factions plus 318 `Slth_` strings. Pinned in Task 3
   (`test_gla09_enemy_untouched`).
2. **A twin in the wrong place.** It could land after the wrong line, in the next script, or in the actions when the
   line is in the else-actions. Expected: right after its line, in the same list. Pinned in Task 4
   (`test_a_twin_lands_right_after_its_line`, `test_twins_sit_after_their_lines`).
3. **Tao or Infantry bytes changing through a general rule.** Candidates: the faction swap for every source side,
   `may_own`'s whole-side hand-over, `map_gifts`' new argument, new kinds in `KIND_ORDER`. Expected: no byte changes.
   Pinned by the three China suites after every task and by Task 6's byte proof.
4. **A side handed over whole whose things clash.** GLA01 `EastSideForces`, GLA08 `GLABase` and GLA12 `PlyrChina` are
   handed over by `PLAYER_TRANSFER_OWNERSHIP_PLAYER`. Expected: their placed things count for the player. Pinned in
   Task 5 (`test_sides_handed_over_whole`).
5. **GLA06's copy fixed by accident, or written without udr's map.ini.** Expected: its map.ini is udr's text exactly,
   and the block alone would remove its only clash. Pinned in Task 5 (`test_gla06_keeps_udrs_map_ini`,
   `test_gla06_clash_is_only_the_missing_block`).

---

### Task 1: The source table (no behavior change)

**Files:**
- Modify: `tools/play_as.py`, `build_play_as_tao.py`, `build_play_as_infantry.py`
- Test: `tests/test_play_as.py`

**Interfaces:**
- Produces:
  - `play_as.Source`, a frozen, keyword-only dataclass with fields: `label: str`, `faction: str`, `prefix: str`,
    `maps: tuple`, `own_cc: str`, `side_bar: str`, `plain_cc: str`, `gifts: dict`, `drain: set`, `truck_maps: set`,
    `upgrade_slots: tuple`.
  - `play_as.KWAI_SOURCE`: the same objects as the module constants (`gifts is GIFTS`, `maps is SOURCES`), because
    the Tao tests patch `GIFTS` in place.
  - `play_as.KASSAD_SOURCE`: the values in Global Constraints.
  - `General` becomes `@dataclasses.dataclass(frozen=True, kw_only=True)`, with new fields:
    - required: `source: Source`, `leftovers: set`;
    - with defaults: `power_plant: str | None = None`, `kept_sides: dict` (`{}`), `twins: dict` (`{}`),
      `twin_builder: str = ""`, `twin_lines: dict` (`{}`), `no_fix: frozenset = frozenset()`.
  - `General.copies` reads `source.maps`; `General.fix` names `source.plain_cc`.
  - `map_gifts(text, gifts=GIFTS)`.
  - Module constants `SOURCES, KWAI, CC, LEFTOVERS, GIFTS, DRAIN, TRUCK_MAPS, UPGRADE_SLOTS` stay, for the China
    tests.

- [ ] **Step 1: Write the failing tests** in `tests/test_play_as.py`, class `SourceTest`:

```python
    def test_kwai_source_is_the_module_facts(self):
        k = play_as.KWAI_SOURCE
        self.assertEqual((k.label, k.faction, k.prefix, k.own_cc, k.side_bar, k.plain_cc),
                         ("Kwai", "FactionChinaTankGeneral", "Tank_", "Tank_ChinaCommandCenter",
                          "Tank_SpecialPowerShortcutChina", "ChinaCommandCenter"))
        self.assertIs(k.maps, play_as.SOURCES)
        self.assertIs(k.gifts, play_as.GIFTS)
        self.assertEqual((k.drain, k.truck_maps, k.upgrade_slots), ({"China10 Chaos Tank"}, {"China01 Chaos Tank"}, (7, 9)))

    def test_kassad_source(self):
        s = play_as.KASSAD_SOURCE
        self.assertEqual((s.label, s.faction, s.prefix, s.own_cc, s.side_bar, s.plain_cc),
                         ("Kassad", "FactionGLAStealthGeneral", "Slth_", "Slth_GLACommandCenter",
                          "Slth_SpecialPowerShortcutGLA", "GLACommandCenter"))
        self.assertEqual(s.maps, tuple(f"GLA{n:02d} Chaos Stealth Ver2" for n in range(1, 13)))
        self.assertEqual((s.gifts, set(s.drain), set(s.truck_maps), s.upgrade_slots), ({}, set(), set(), ()))

    def test_china_tables_point_at_kwai(self):
        for gen in (tao.TAO_GENERAL, infantry.INFANTRY):
            with self.subTest(gen=gen.label):
                self.assertIs(gen.source, play_as.KWAI_SOURCE)
                self.assertEqual(gen.leftovers, {"Tank_ChinaIndustrialPlant"})
```

- [ ] **Step 2: Run them; they fail**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as.py"`
Expected: FAIL/ERROR with `AttributeError: ... 'KWAI_SOURCE'`.

- [ ] **Step 3: Add `Source`, `KWAI_SOURCE`, `KASSAD_SOURCE`, and the new `General` fields. Every function now reads the
"from" general's facts from `gen.source`:**
  - `new_name`:
    - the prefix test uses `gen.source.prefix`, raising `ValueError(f"not a {label} name: ...")`;
    - leftovers come from `gen.leftovers`;
    - the twin is `gen.prefix + name[len(source.prefix):]`.
  - `player_side`: `gen.source.faction`, still exactly one side. Task 3 changes the rule.
  - `_unlocks`: the source screen is `promotion_sciences(chaos, gen.source.faction)`; gifts come from
    `gen.source.gifts`.
  - `swap_edits`: the source prefix and `gen.source.gifts`.
  - `check_names`: source faction; the upgrade-slot check runs only when `gen.source.upgrade_slots` and
    `gen.power_plant` are set.
  - `_move_gifts`, `check_gifts`: `gen.source.gifts`.
  - `fix_map_ini`: `gen.source.plain_cc`; the "names a source thing" regex is built from `gen.source.prefix`.
  - `check_chaos`: `gen.source.plain_cc`.
  - `new_clashes`: the "before" side uses `gen.source.own_cc` and `gen.source.side_bar`.
  - `build`: `gen.source.drain`, `gen.source.truck_maps`, `map_gifts(src_ini, gen.source.gifts)`, and the printed
    `plain_cc`.
  - Messages say `gen.source.label` where they said "Kwai". Keep the substrings the China tests match: "none", the
    missing name, the old science name, the slot number, the clash names.
  - `build_play_as_tao.py` and `build_play_as_infantry.py` pass `source=play_as.KWAI_SOURCE,
    leftovers=play_as.LEFTOVERS`. Nothing else in them changes.

- [ ] **Step 4: Run the new tests and the China suites**

Run, each: `python -I -m unittest discover -s tests -t . -p "test_play_as.py"`, then `-p "test_play_as_tao.py"`,
`-p "test_play_as_infantry.py"` and `-p "test_lend_lease_fix.py"`.
Expected: all OK.

- [ ] **Step 5: Commit**

```bash
git add tools/play_as.py build_play_as_tao.py build_play_as_infantry.py tests/test_play_as.py
git commit -m "Play as Demolition: the 'from' general becomes a table (Kwai's facts unchanged, Kassad's added)"
```

### Task 2: Juhziz's table and the name checks

**Files:**
- Create: `build_play_as_demolition.py`, `tests/test_play_as_demolition.py`
- Modify: `tools/play_as.py`

**Interfaces:**
- Consumes: `Source`, `KASSAD_SOURCE`, and the new `General` fields from Task 1.
- Produces:
  - `build_play_as_demolition`:
    - names: `DEMO`, `STAND_INS`, `LEFTOVERS`, `SCIENCES`, `CC_TAGS`, `EXPECTED_CLASHES`, `KEPT_SIDES`, `TWINS`,
      `TWIN_LINES`, `NO_FIX`, `ACCEPTED_CLASHES`;
    - `DEMOLITION = play_as.General(...)`, `COPIES = DEMOLITION.copies`, `main(argv=None)`;
    - all values exactly as in Global Constraints. The module docstring follows `build_play_as_infantry.py` (what a
      copy gets, the usage line).
  - `play_as.renamable_sciences(chaos, faction) -> set`: the promotion screen's sciences plus every
    `PrerequisiteSciences` entry of them.
  - `play_as.check_twins(chaos, gen) -> None`. It raises `PlayAsMismatch` unless:
    - every `gen.twins` key and value is Chaos's exact spelling;
    - each CommandButton pair sits on `gen.twin_builder`'s CommandSet;
    - each button builds the object of the matching object pair.
  - `check_chaos` calls `check_twins` when `gen.twins` is set.
  - `check_names` accepts a rename whose old name is in `renamable_sciences(chaos, gen.source.faction)` and whose
    new name is on the general's screen.
- Test helpers in `tests/test_play_as_demolition.py`:
  - `gla_path(name)`, `load_gla(name)`, `gla_ini(name)` (like `map_path`, `load` and `ini_of` in
    `tests/test_play_as_tao.py`, for the GLA folders);
  - `HAVE_GLA` (Chaos installed and GLA01's map exists), `SKIP_GLA`;
  - `kept_of(src) = DEMOLITION.kept_sides.get(src, frozenset())`.

- [ ] **Step 1: Write the failing tests** in `tests/test_play_as_demolition.py`:
  - `TableTest.test_table`:
    - label, faction, prefix, `source is play_as.KASSAD_SOURCE`, own CC, side bar, `power_plant is None`, script
      prefix;
    - `copies[0] == ("GLA01 Chaos Stealth Ver2", "GLA01 Chaos Stealth Ver2 - Demolition")`; 12 copies;
    - `COPIES == DEMOLITION.copies`.
  - `TableTest.test_map_ini_block`: `play_as.fix_map_ini(DEMOLITION, None) == COMMENT + "\r\nObject GLACommandCenter\r\n  RemoveModule ModuleTag_11\r\nEnd\r\n"`.
  - `NamesTest` (skipped without Chaos):
    - `new_name(ch, DEMOLITION, "Slth_GLABarracks") == "Demo_GLABarracks"`; each stand-in maps as in the table;
    - `" Slth_GLAInfantryHijacker\r"` → `" GLAInfantryHijacker\r"`;
    - each leftover gives `None`;
    - `"Slth_NoSuchThing"` raises `PlayAsMismatch` naming it;
    - `"Tank_ChinaTankDragon"` raises `ValueError`.
  - `NamesTest.test_installed_chaos_passes`: `check_names` and `check_chaos` on `DEMOLITION` raise nothing.
  - `NamesTest.test_ambush_2_comes_in_as_a_prerequisite`:
    - `"SCIENCE_RebelAmbush2"` is not in `promotion_sciences(ch, "FactionGLAStealthGeneral")`;
    - it is in `renamable_sciences(ch, "FactionGLAStealthGeneral")`;
    - `SCIENCE_TerroristAmbush1/2/3` are all in `promotion_sciences(ch, DEMO)`.
  - `NamesTest.test_a_rename_from_neither_stops_the_build`: `dataclasses.replace(DEMOLITION, sciences={**SCIENCES,
    "SCIENCE_ArtilleryTraining": "SCIENCE_TerroristAmbush1"})` makes `check_names` raise `PlayAsMismatch` matching
    `SCIENCE_ArtilleryTraining`.
  - `NamesTest.test_a_lost_karl_gerat_button_stops_the_build`: copy Chaos the way `CheckNamesTest.fake` does in
    `tests/test_play_as_tao.py`. Drop the `Demo_Command_ConstructGLAKarlGeratSuperweapon` line from
    `Demo_GLAWorkerCommandSet`; `check_twins` raises matching that name.

- [ ] **Step 2: Run; they fail**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as_demolition.py"`
Expected: ERROR `No module named 'build_play_as_demolition'`.

- [ ] **Step 3: Write `build_play_as_demolition.py`, `renamable_sciences`, `check_twins`, and the `check_names` /
`check_chaos` changes.**

- [ ] **Step 4: Run the Demolition, play_as, Tao and Infantry tests**

Expected: all OK. (The Tao test that renames `SCIENCE_ArtilleryTraining` still fails the check: Artillery Training is
no prerequisite of any science on Kwai's screen, checked 2026-12-14.)

- [ ] **Step 5: Commit**

```bash
git add build_play_as_demolition.py tests/test_play_as_demolition.py tools/play_as.py
git commit -m "Play as Demolition: Juhziz's table; renames may come from a prerequisite; Karl Gerat names checked"
```

### Task 3: Player side, owner rule, every Kassad side

**Files:**
- Modify: `tools/play_as.py`
- Test: `tests/test_play_as_demolition.py`

**Interfaces:**
- Consumes: `DEMOLITION` and the test helpers from Task 2.
- Produces:
  - `player_side(gen, buf, kept=frozenset()) -> str`. The player is the first side in file order with the source's
    faction that is not kept. It raises `PlayAsMismatch`, in this order, when:
    1. a side already has `gen.faction` ("already swapped");
    2. a kept side is missing from the map (the message names it);
    3. there is no such side (the message contains "none");
    4. that side is not `scout_mission.player_side(scout_mission.sides_and_teams(MapFile(buf))[0], None).name` (the
       message contains "human").
  - `string_owners(buf) -> dict[int, frozenset]`: {string offset: owning sides}, per the spec's table:
    - a faction: its side;
    - an object: its team's owner (`mapfile.team_owners`);
    - a team unit: the team owner;
    - a parameter: the sides its line names (a side name, or a team's owner, compared exactly), else the script's
      side.
  - `is_kept(owners, kept) -> bool`. It raises `PlayAsMismatch` when `owners` holds a kept side and another side.
  - `GLOBAL_ACTIONS = {"TECHTREE_MODIFY_BUILDABILITY_OBJECT"}`.
  - `swap_edits(chaos, gen, buf, gifts=(), kept=frozenset())` and `play_as(chaos, gen, buf, gifts=(),
    kept=frozenset())`:
    - the player (for its science lines and unlocks) is `player_side(gen, buf, kept)`;
    - every non-kept side with the source faction gets `gen.faction` (on the China maps that is the player alone);
    - with `kept` set, a faction or source-prefixed string whose owners are kept stays;
    - with `kept` set, a source-prefixed parameter of a `GLOBAL_ACTIONS` line also stays (Task 4 twins it).
  - Unchanged when `kept` is empty.

- [ ] **Step 1: Write the failing tests** (class `SwapTest`, set up once over the 12 GLA maps with `kept_of(src)`):
  - `test_player_side_is_the_human_side`: `player_side(DEMOLITION, buf, kept_of(src))` per map equals
    `{01: "Player", 02: "Player", 03: "PlyrGLAChooseAGeneral", 04: "PLAYER", 05: "Player", 06: "Player",
    07: "PLAYER", 08: "PlyrGLA", 09: "ThePlayer", 10: "ThePlayer", 11: "PlyrGLA", 12: "ThePlayer"}`.
  - `test_refuses_a_missing_kept_side`: GLA09 with `kept_of | {"NoSuchSide"}` raises matching `NoSuchSide`.
  - `test_refuses_a_player_that_is_not_human`: GLA08 with `kept={"PlyrGLA"}` raises matching `human`.
  - `test_kept_rule`:
    - `is_kept(frozenset({"TheEnemy"}), K)` is True; `is_kept(frozenset({"ThePlayer"}), K)` is False;
    - `frozenset({"TheEnemy", "ThePlayer"})` raises `PlayAsMismatch`;
    - `K` is GLA09's kept set.
  - `test_change_counts_are_pinned`: `EXPECTED_CHANGES` per map, pinned from the first green run. Cross-check before
    pinning against the 2026-12-14 probes:
    - `faction` sums to 15;
    - `object + team_unit + param` sums to 596 (308 + 15 + 254 + 19 stand-ins);
    - `unlock` is GLA01 1, GLA03 1, GLA11 2, none elsewhere.
    - A different sum is a finding to explain before pinning.
  - `test_sides_that_become_yours`:
    - after the swap, `DEMO` sides are exactly the player's plus GLA08 `GLABase` and GLA11 `POWs` and
      `Late_Reinforcements`;
    - GLA09's `TheEnemy`, `TheEnemySub1`, `TheEnemySub2` keep `FactionGLAStealthGeneral`.
  - `test_gla09_enemy_untouched` (Review Focus 1):
    - on GLA09 every string with `string_owners` in the kept set is unchanged;
    - its `Slth_` strings number 318;
    - the five `TECHTREE_MODIFY_BUILDABILITY_OBJECT` lines in `ThePlayer`'s "Byebye scuddy" and "grant sneak attack
      (H)" keep udr's `Slth_` names.
  - `test_no_kassad_left`: after the swap, every `Slth_` string is kept on GLA09, sits in a GLA09 global line, or is
    a leftover.
  - `test_only_planned_strings_change`: as in `tests/test_play_as_infantry.py`: placed objects, owners, waypoints,
    polygons and script shapes are unchanged; the differing strings are exactly `changes`.
  - `test_rank_powers`, on the player's `PLAYER_SCIENCE_AVAILABILITY` lines:
    - each `SCIENCE_RebelAmbushN` line became `SCIENCE_TerroristAmbushN` with udr's availability, and none is left;
    - `SCIENCE_MarauderTank` is `Available` on GLA01, 03 and 11; `SCIENCE_BlackMarketNuke` is `Available` on GLA11;
    - every other availability is udr's.
  - `test_other_sides_sciences_untouched`: GLA09's kept sides' science lines are unchanged.
  - `test_stand_ins_where_udr_counts_them`: on GLA10 the player owns `GLAInfantryHijacker` and no
    `Slth_GLAInfantryHijacker` (count pinned from the run); GLA05's checks name `Demo_GLAInfantryFanatic` where udr's
    named the Fundamentalist.
  - `test_refuses_its_own_output`: `player_side` on a swapped map raises.

- [ ] **Step 2: Run; they fail** (`TypeError: ... unexpected keyword argument 'kept'` or wrong results)

- [ ] **Step 3: Implement `player_side`, `string_owners`, `is_kept`, `GLOBAL_ACTIONS` and the `swap_edits` /
`play_as` changes.** `tools/scout_mission.py` imports only `tools.mapfile`, so `play_as` may import it.

- [ ] **Step 4: Run the Demolition, play_as, Tao and Infantry tests.** Expected: all OK.

- [ ] **Step 5: Commit**

```bash
git add tools/play_as.py tests/test_play_as_demolition.py
git commit -m "Play as Demolition: the player is the first human Kassad side; GLA09's enemy stays Kassad"
```

### Task 4: Twin lines (GLA09's locks, the Karl Gerät)

**Files:**
- Modify: `tools/mapswap.py` (docstring: values change, and whole actions can be copied in), `tools/play_as.py`
- Test: `tests/test_mapswap.py`, `tests/test_play_as_demolition.py`

**Interfaces:**
- Consumes: `play_as(..., kept)`, `GLOBAL_ACTIONS`, `new_name` and `DEMOLITION.twins` from Tasks 1-3.
- Produces:
  - `mapswap.action_bytes(buf, action, values=None) -> bytes`:
    - the whole ScriptAction chunk of a parsed action (header included);
    - with each `{param index: new string}` of `values` replaced and the chunk size fixed;
    - replaces `play_as._raw_action`, so `truck_fallback` uses it.
  - `mapswap.insert_after(buf, inserts) -> bytes`:
    - `inserts` is `{action.type_offset: [chunk bytes, ...]}`; the chunks go right after that action, in order;
    - every chunk that holds the whole action (data start ≤ action header, data end ≥ action end, not the action
      itself) grows by the inserted length;
    - spliced from the end backwards; `{}` gives `bytes(buf)`.
  - `play_as.TWIN_ACTIONS = {"TECHTREE_MODIFY_BUILDABILITY_OBJECT": 0, "COMMANDBAR_REMOVE_BUTTON_OBJECTTYPE": 0}` (the
    param that names the thing).
  - `play_as.add_twins(chaos, gen, buf, kept=frozenset()) -> (bytes, [(kind, old, new)])`. It works on the swapped
    map:
    1. With `kept` set, each `GLOBAL_ACTIONS` line whose param 0 is a source name with a `new_name` gets a copy with
       that name (kind `"lock"`). This covers every script, kept sides' included.
    2. Each `TWIN_ACTIONS` line whose param (stripped) is a `gen.twins` key gets a copy with the twin's name
       (kind `"twin"`). That includes step 1's copies: the Karl copy goes after the lock copy.
    - Whitespace is kept, as in `_respace`.
    - It raises `PlayAsMismatch` when a `gen.twins` key sits in any other action (actions and else-actions only).
  - `KIND_ORDER` gains `"lock", "twin"` at the end.

- [ ] **Step 1: Write the failing tests**
  - `tests/test_mapswap.py`, class `InsertAfterTest`, on China01 (`HAVE_MAPS`). The line is the first action of the
    first script with ≥ 2 actions and a string param, at index `i`:
    - `test_action_bytes_is_the_chunk`: the bytes equal the map's slice at `type_offset - 10`; the size field equals
      `len - 10`.
    - `test_a_twin_lands_right_after_its_line` (Review Focus 2):
      - insert `action_bytes(buf, a, {i: "TwinValue"})` after it; `check_chunks` passes;
      - that script's action names are `[a.name] + [x.name for x in old actions]`;
      - the copy's param `i` is `"TwinValue"`; its other params match `a`'s;
      - every other script is unchanged (`script_shape`, minus that script).
    - `test_nothing_to_insert_gives_the_same_bytes`.
  - `tests/test_play_as_demolition.py`, class `TwinTest` (each map: `play_as` with `kept_of`, then `add_twins`):
    - `test_karl_twins_per_map`: the count of `"twin"` changes equals `TWIN_LINES.get(src, 0)` on all 12 maps (11 in
      all).
    - `test_twins_sit_after_their_lines`:
      - each `Demo_GLAKarlGeratSuperweapon` / `Demo_Command_ConstructGLAKarlGeratSuperweapon` line comes right after
        a line naming `Demo_GLAScudStorm` / `Demo_Command_ConstructGLAScudStorm`;
      - it is in the same script and the same list, with the same other params (int included).
    - `test_gla09_lock_twins`:
      - the `"lock"` changes are, sorted, `[("Slth_GLABuildingAirpad", "Demo_GLABuildingAirpad"),
        ("Slth_GLAScudStorm", "Demo_GLAScudStorm") × 2]`;
      - each comes right after udr's `Slth_` line, with udr's int (2, 2, 0);
      - the Underminer lines get no copy.
    - `test_a_stray_scud_storm_line_stops_the_build`: on swapped GLA01, put `Demo_GLAScudStorm` into an
      `OBJECTLIST_ADDOBJECTTYPE` line's string param with `mapswap.replace_strings`. `add_twins` raises
      `PlayAsMismatch`.
    - `test_china_maps_get_no_twins`: `add_twins(ch, INFANTRY, swapped China01)` returns the same bytes and `[]`.

- [ ] **Step 2: Run both files; they fail** (`AttributeError: ... 'action_bytes'`).

- [ ] **Step 3: Implement `action_bytes`, `insert_after`, `TWIN_ACTIONS`, `add_twins`, the `KIND_ORDER` kinds; switch
`truck_fallback` to `mapswap.action_bytes`.**

- [ ] **Step 4: Run `test_mapswap.py`, the Demolition, play_as, Tao and Infantry tests.** Expected: all OK (the Tao
truck tests prove `action_bytes` gives `_raw_action`'s bytes).

- [ ] **Step 5: Commit**

```bash
git add tools/mapswap.py tools/play_as.py tests/test_mapswap.py tests/test_play_as_demolition.py
git commit -m "Play as Demolition: twin lines: the Karl Gerat follows udr's Scud Storm locks; GLA09 keeps Kassad's"
```

### Task 5: Hand-overs, map.ini, clashes, the build

**Files:**
- Modify: `tools/play_as.py`
- Test: `tests/test_play_as_demolition.py`

**Interfaces:**
- Consumes: everything above.
- Produces:
  - `play_as.TRANSFER_SIDE = "PLAYER_TRANSFER_OWNERSHIP_PLAYER"` (params: the side handed over, the side that gets
    it). `may_own(chaos, buf, ini, side)` also counts objects placed on the teams of every side handed to `side` that
    way.
  - `fix_map_ini(gen, text, add_block=True)`. With `add_block=False`, the same checks and gift moves run, and the text
    comes back without the block (`None` stays `None`).
  - `new_clashes(chaos, gen, before, before_ini, after, after_ini, kept=frozenset())`.
  - `build(gen, maps, src_name, out_name, chaos)`:
    - `kept = gen.kept_sides.get(src_name, frozenset())`; `play_as(..., kept)` then `add_twins(..., kept)`;
    - it raises `PlayAsMismatch` (message contains "twin") when the count of `"twin"` changes differs from
      `gen.twin_lines.get(src_name, 0)`;
    - `fix_map_ini(..., add_block=src_name not in gen.no_fix)`; `new_clashes(..., kept)`;
    - print lines: twin counts, and for a no-fix map `map.ini: no side-bar block (<plain CC> keeps <tags>)`.
    - Everything else as today.

- [ ] **Step 1: Write the failing tests**
  - `test_sides_handed_over_whole` (Review Focus 4). Each set is the templates placed on the given side's teams:
    - GLA08: `GLABase`'s ⊆ `may_own(ch, buf, ini, "PlyrGLA")`, and not in `may_own(..., "PlyrNobody")`;
    - GLA01: `EastSideForces`' (`GLAVehicleTechnicalChassisTwo`, `...Three`) ⊆ `may_own(..., "Player")`.
  - `FixMapIniTest`:
    - a map.ini that already says `Object GLACommandCenter` / `RemoveModule ModuleTag_11` raises `ValueError`;
    - one naming `Slth_GLABarracks` outside a comment raises `PlayAsMismatch`;
    - `add_block=False` returns the text unchanged, and `None` for `None`.
  - `SideBarTest.test_new_clashes_are_exactly_the_accepted_ones`:
    - per GLA map, `new_clashes` equals `ACCEPTED_CLASHES.get(src, [])`, using the swapped and twinned map, the
      map.ini made with `add_block=src not in NO_FIX`, and `kept_of(src)`;
    - `sorted(ACCEPTED_CLASHES)` lists GLA06, 08, 09, 10, 12.
  - `SideBarTest.test_gla06_clash_is_only_the_missing_block` (Review Focus 5): GLA06 with `add_block=True` has no new
    clash.
  - `BuildTest`:
    - setup: a temp Maps folder holding copies of GLA01, 06, 07, 08, 09 and 12; build GLA01, 06, 08, 09, 12;
    - the copy holds the source's files renamed plus `map.ini`; `.tga` and `.wak` are byte copies;
    - the copy's map equals `add_twins(play_as(...))` of udr's map;
    - map.ini equals `fix_map_ini(DEMOLITION, udr's text)`;
    - `test_gla06_keeps_udrs_map_ini`: GLA06's map.ini text equals udr's exactly;
    - `dataclasses.replace(DEMOLITION, twin_lines={})` on GLA01 raises matching `twin` and writes no folder;
    - `accepted_clashes={}` on GLA08 raises matching `AmericaCommandCenter`;
    - an accepted clash on GLA07, which has none, raises;
    - rebuilding GLA09 gives the same bytes.

- [ ] **Step 2: Run; they fail.**

- [ ] **Step 3: Implement `TRANSFER_SIDE` in `may_own`, `add_block`, `new_clashes(kept)` and the `build` changes.**

- [ ] **Step 4: Run the Demolition, play_as, Tao, Infantry and lend-lease tests.** Expected: all OK.

- [ ] **Step 5: Commit**

```bash
git add tools/play_as.py tests/test_play_as_demolition.py
git commit -m "Play as Demolition: whole-side hand-overs, GLA06 without the block, the build"
```

### Task 6: Proof, the real build, docs

**Files:**
- Create: `docs/play-as-demolition.md`
- Modify (main checkout, not in git): `.claude/skills/cnc-generals-modding/references/chaos-facts.md` and
  `engine-facts.md`; memory `play-as-demolition.md` plus a `MEMORY.md` line.

- [ ] **Step 1: Byte proof for Tao and Infantry.** With a scratchpad script:
  - copy the 12 `China0N Chaos Tank` source folders into `<scratchpad>\proof_maps`;
  - run `python -I build_play_as_tao.py --maps <scratchpad>\proof_maps` and the same for `build_play_as_infantry.py`;
  - compare each of the 24 output folders with the user's Maps folder of the same name: same file names, and
    `filecmp.cmp(shallow=False)` on every file.

Expected: 24 folders, every file equal. Anything else stops the task: find the cause before going on.

- [ ] **Step 2: Hash before.** Record sha256 of every file in udr's 12 GLA folders, the 12 China sources and the 24
copies (JSON in the scratchpad).

- [ ] **Step 3: Real build.** Run `python -I build_play_as_demolition.py`.
Expected: 12 `GLA0N Chaos Stealth Ver2 - Demolition` folders written. The printed lines show the twin counts (GLA09:
3 lock, 2 twin), GLA06 without the block, and the accepted clashes.

- [ ] **Step 4: Hash after.** Expected: every recorded hash unchanged, plus the 12 new folders.

- [ ] **Step 5: Whole suite**, redirected to `<scratchpad>\suite-demolition.log`. Expected: OK (read the tail).

- [ ] **Step 6: Docs and notes.**
  - `docs/play-as-demolition.md`, like `docs/play-as-infantry.md`:
    - what a copy is and how to pick it;
    - per-map as-built lines from Step 3;
    - stand-ins and leftovers, rank powers, the side bar (GLA06 and the captured Command Centers);
    - the Karl Gerät, and GLA09 (kept enemy, lock twins);
    - the rebuild command, and the spec's 9-item in-game checklist.
  - `chaos-facts.md`: one entry for the Demolition copies, next to the Tao and Infantry ones.
  - `engine-facts.md`: `TECHTREE_MODIFY_BUILDABILITY_OBJECT` sets the lock on the building type for every player
    (`ScriptActions::doModifyBuildableStatus` → `GameLogic::setBuildableStatusOverride`).
  - Memory: a new note and its `MEMORY.md` line.

- [ ] **Step 7: Commit**

```bash
git add docs/play-as-demolition.md docs/superpowers/specs/2026-12-14-play-as-demolition-design.md docs/superpowers/plans/2026-12-14-play-as-demolition.md
git commit -m "Play as Demolition: doc, built into Maps"
```

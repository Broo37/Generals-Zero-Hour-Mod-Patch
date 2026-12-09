# Play as Tao Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Twelve copies `China0N Chaos Tank - Tao` of udr's China Chaos Tank missions in the user's Maps folder, where
the player is Tao (Nuke General) instead of Kwai, every side-bar power works, and China10's opinion meter is frozen.

**Architecture:**
- A new `tools/mapswap.py` finds every changeable string in a decompressed map: side factions, team unit types, placed
  object templates and script parameters. It replaces strings of any length and fixes the size of every chunk that
  holds them.
- `build_play_as_tao.py` decides the edits (Kwai → Tao names, stand-ins, Tao's science names), adds a `map.ini`
  block that removes three clashing powers from the hidden plain Command Center, and writes each copy through
  `tools/mapcopy.write_copy`.
- China10 first goes through `build_china10_no_drain.stop_drain`.

**Tech Stack:** Python 3 standard library, `unittest`. Tests read the installed Chaos v49 and the user's Maps
folder, and skip when either is missing.

**Spec:** `docs/superpowers/specs/2026-12-09-play-as-tao-design.md`

## Global Constraints

- Sources are `China01 Chaos Tank` … `China12 Chaos Tank` (all 12). Each copy is `<source> - Tao`. Read
  `Maps\<source>\` only; write `Maps\<copy>\` only.
- Faction `FactionChinaTankGeneral` becomes `FactionChinaNukeGeneral`. Exactly one side per map has the Kwai faction.
  Refuse a map that has none, more than one, or any `FactionChinaNukeGeneral` side.
- Every string whose stripped value starts with `Tank_` (any case) becomes `Nuke_<rest>` when Chaos has that name.
  Otherwise it uses the stand-in table. Write new names in Chaos's exact spelling (`chaos.ini[kind][lower]["name"]`).
- Stand-ins:
  - `Tank_ChinaTankOriginalEmperor` and `Tank_ChinaTankEmperor` become `Nuke_ChinaTankOverlord`.
  - `Tank_ChinaTankWarMaster` becomes `Nuke_ChinaTankDevastator`.
  - `Tank_ChinaSentryTower` becomes `Nuke_ChinaGattlingCannon`.
  - `Tank_Command_UpgradeChinaNuclearTanks` becomes `Command_UpgradeChinaFusionReactors`.
  - `Tank_Command_UpgradeChinaUraniumShells` becomes `Command_UpgradeChinaWGUraniumShells`.
- The only allowed leftover is `Tank_ChinaIndustrialPlant`. Any other `Tank_` string with no twin and no stand-in
  stops the build (`TaoMismatch`), and so does one that is not a Chaos name at all.
- Sciences change only in `PLAYER_SCIENCE_AVAILABILITY`, `PLAYER_GRANT_SCIENCE` and `PLAYER_ACQUIRED_SCIENCE` lines
  whose first parameter is the player's side:
  - `SCIENCE_ArtilleryBarrage1/2/3` become `Nuke_SCIENCE_ArtilleryBarrage1/2/3`.
  - `SCIENCE_ChinaCarpetBomb` becomes `Nuke_SCIENCE_ChinaCarpetBomb`.
  - `SCIENCE_ArtilleryTraining` becomes `SCIENCE_Nuke_ArtilleryTraining`.
- `map.ini` gets one block at the end: `Object ChinaCommandCenter` with `RemoveModule ModuleTag_17`, `ModuleTag_22` and
  `ModuleTag_28`, then `End`. The file keeps its own line endings. A map with no `map.ini` gets one holding just the
  block.
- Only `China10 Chaos Tank` also gets `build_china10_no_drain.stop_drain` (applied before the string swap).
- Never edit `tools/mapwrite.py` (another chat's uncommitted work), Chaos's files or udr's folders.
- New files use LF line endings. Tests run with `python -I -m unittest discover -s tests -t .` (one file: add
  `-p "test_x.py"`).
- Text search: `rg` or the Grep tool only, never `grep`. Put this rule in every subagent prompt.
- Commits go on branch `play-as-tao`. Merging into `main` and pushing wait for the user's word.

## Review Focus

1. **Spelling.** udr may write a Kwai name in another case than Chaos does. The new name must be Chaos's exact
   spelling. Test: `tao_name` with a lowercase input (Task 2).
2. **Whitespace.** A map string may carry a trailing `\r` or space, as some GLA maps do. The swap must keep that
   whitespace around the new name. Test: `tao_name("Tank_ChinaPowerPlant\r")` (Task 2).
3. **Other sides' science lines.** China05 grants sciences to `GLA_NE`, `GLA_SO`, `GLA_WE` and `PlyrGLA`. Those lines
   must not change. Test in Task 2.
4. **Unknown names.** A `Tank_` string that Chaos doesn't have (udr typo or removed unit) must stop the build and name
   the string. Test in Task 2.
5. **Rebuilding.** Building again into existing copy folders must give the same files. Test in Task 3.

---

### Task 1: `tools/mapswap.py` — find and replace map strings of any length

**Files:**
- Create: `tools/mapswap.py`
- Test: `tests/test_mapswap.py`

**Interfaces:**
- Consumes: `tools/mapfile.py`: `MapFile`, `Reader`, `_read_sides`, `iter_scripts`, `placed`, `team_owners`,
  `side_names`, `waypoints`, `polygons`.
- Produces:
  - `StrRef` (frozen dataclass): `kind: str` (`"faction" | "team_unit" | "object" | "param"`), `offset: int` (the
    u16 length prefix), `value: str`, `owner: str`, `action: str = ""`, `first: str = ""`.
    - `owner` is the side name for a faction, the owning side for a team unit, the object's `originalOwner` team for
      an object, and the script's side for a param.
    - For a param, `action` is the condition or action name and `first` is that call's first parameter string.
  - `string_refs(buf: bytes) -> list[StrRef]`, in file order.
  - `replace_strings(buf: bytes, edits: dict[int, str]) -> bytes`, keyed by `StrRef.offset`. Raises `ValueError` for
    an offset that is not a `string_refs` offset.
  - `check_chunks(buf: bytes) -> None`. Raises `ValueError` if any container chunk's children don't end exactly at
    the container's end, or the top-level chunks don't end at `len(buf)`.

Where strings live:
- `playerFaction` in each side dict.
- `teamUnitType1`…`teamUnitType7` in each team dict (dict type 3 values).
- The template string of each `Object` chunk (data offset + 20).
- Every non-position script parameter's string. Its length prefix is at `Param.int_offset + 8`. This covers
  conditions, actions and else-actions, in loose scripts and in groups.

Chunk nesting (for the fix-up and `check_chunks`):

| Chunk | Its children start |
|---|---|
| Top level | `MapFile.body` |
| `SidesList` | after the sides, build lists and teams (`_read_sides`) |
| `PlayerScriptsList`, `ScriptList`, `OrCondition`, `ObjectsList` | at the data start |
| `ScriptGroup` | after its name and 2 flag bytes (1 if version < 2) |
| `Script` | after 4 strings, 6 flag bytes and the i32 delay (as in `_read_script`) |

All other chunks are leaves. Apply edits from the highest offset down, and add each length change to every chunk
header that contains the edit.

- [ ] **Step 1: Write the failing tests** in `tests/test_mapswap.py`.
  - Use `@unittest.skipUnless(HAVE_CHAOS, ...)` with `bigfile.read_file(CHAOS_GIB, p)` for the maps in
    `tests.test_mapwrite.MAPS`, decompressed.
  - `test_no_edits_returns_the_same_bytes`: `replace_strings(buf, {}) == buf`.
  - `test_refs_read_back`: there is at least one ref of each kind. For every ref, the u16 at `offset` and the bytes
    after it decode (latin-1) to `ref.value`.
  - `test_longer_script_param`: replace the first non-empty `param` ref with `value + "XYZ"`.
    - `len` grows by 3 and `check_chunks` passes.
    - `iter_scripts` gives the same script names and flags in the same order, and the same params, except that one
      param, which now reads `value + "XYZ"`.
    - `placed`, `waypoints` and `polygons` are unchanged.
  - `test_shorter_object_template`: replace the first `object` ref with `"A"`. `placed()` is equal except that
    entry's template is `"A"`. Scripts and `team_owners` are unchanged.
  - `test_faction_and_team_unit_in_one_call`: edit one `faction` and one `team_unit` ref (if the map has a team unit;
    otherwise only the faction). `string_refs` of the result shows both new values. `side_names` and `team_owners`
    are unchanged.
  - `test_every_param_at_once`: append `"_"` to every non-empty `param` ref. Every param string in `iter_scripts`
    gains `"_"`, and `check_chunks` passes.
  - `test_unknown_offset_raises`: `replace_strings(buf, {5: "x"})` raises `ValueError`.

- [ ] **Step 2: Run them to see them fail.**
  Run: `python -I -m unittest discover -s tests -t . -p "test_mapswap.py"`
  Expected: an import error, because `tools.mapswap` doesn't exist yet.

- [ ] **Step 3: Implement `tools/mapswap.py`** with the interfaces above. Read dict entries the way
  `MapFile.read_dict` does, but keep each type 3 value's offset.

- [ ] **Step 4: Run the tests.** The same command must print `OK`.

- [ ] **Step 5: Commit.**
```bash
git add tools/mapswap.py tests/test_mapswap.py
git commit -m "mapswap: find and replace map strings of any length, fixing chunk sizes"
```

---

### Task 2: The Kwai → Tao swap (`build_play_as_tao.py`, swap part)

**Files:**
- Create: `build_play_as_tao.py` (constants and swap functions; the build and `main` come in Task 3)
- Test: `tests/test_play_as_tao.py`

**Interfaces:**
- Consumes:
  - from Task 1: `mapswap.string_refs`, `replace_strings` and `check_chunks`;
  - `build_lend_lease_fix.load_chaos()`, which returns `cameo_names.Chaos` with `.ini[kind][lower] = {"name",
    "lines", "parent"}`.
- Produces (module `build_play_as_tao`, imported as `tao` in tests):
  - Constants, holding the exact values from Global Constraints:
    - `MAPS_DIR` (same as `build_lend_lease_fix.MAPS_DIR`)
    - `SOURCES`; `SUFFIX = " - Tao"`; `COPIES` (12 `(source, source + SUFFIX)` pairs)
    - `KWAI = "FactionChinaTankGeneral"`, `TAO = "FactionChinaNukeGeneral"`
    - `STAND_INS: dict[str, str]`, `LEFTOVERS = {"Tank_ChinaIndustrialPlant"}`
    - `SCIENCES: dict[str, str]`
    - `SCIENCE_ACTIONS = {"PLAYER_SCIENCE_AVAILABILITY", "PLAYER_GRANT_SCIENCE", "PLAYER_ACQUIRED_SCIENCE"}`
    - `NAME_KINDS = ("Object", "CommandButton", "Science", "Upgrade", "CommandSet")`
  - `class TaoMismatch(Exception)`.
  - `canonical(chaos, name: str) -> str | None`: Chaos's exact spelling of `name`, searched in `NAME_KINDS`
    case-insensitively, or None.
  - `tao_name(chaos, raw: str) -> str | None`:
    - For a string whose stripped value starts with `Tank_`, return the Tao name with the original leading and
      trailing whitespace kept.
    - Return None for `LEFTOVERS`.
    - Raise `TaoMismatch` naming the string when it isn't a Chaos name or has no twin and no stand-in.
    - Strings that don't start with `Tank_` are not this function's job; callers only pass `Tank_` strings.
  - `player_side(buf) -> str`: the one side with `KWAI`. Raises `TaoMismatch` on zero or several `KWAI` sides, or on
    any `TAO` side ("already swapped").
  - `swap_edits(chaos, buf) -> tuple[dict[int, str], list[tuple[str, str, str]]]`: the edits plus `(kind, old, new)`
    for each.
  - `play_as_tao(chaos, buf) -> tuple[bytes, list[tuple[str, str, str]]]`: `replace_strings`, then `check_chunks`.
  - `check_names(chaos) -> None`:
    - Raises `TaoMismatch` unless every `STAND_INS` and `SCIENCES` value is a Chaos name, spelled exactly.
    - Raises unless slots 7 and 9 of `Nuke_ChinaPowerPlant`'s CommandSet are free, because udr's scripts put the two
      upgrade buttons there.

- [ ] **Step 1: Write the failing tests** in `tests/test_play_as_tao.py`. They skip unless `HAVE_CHAOS_INI` and
  `Maps\China01 Chaos Tank\China01 Chaos Tank.map` exist. Load Chaos once per class.
  - `TaoNameTest`:
    - `tao_name(ch, "Tank_ChinaTankDragon") == "Nuke_ChinaTankDragon"`.
    - Every `STAND_INS` key maps to its value.
    - `tao_name(ch, "tank_chinatankdragon") == "Nuke_ChinaTankDragon"` (Review Focus 1).
    - `tao_name(ch, "Tank_ChinaPowerPlant\r") == "Nuke_ChinaPowerPlant\r"` (Review Focus 2).
    - `tao_name(ch, "Tank_ChinaIndustrialPlant") is None`.
    - `tao_name(ch, "Tank_NoSuchThing")` raises `TaoMismatch`, and the message names it (Review Focus 4).
  - `CheckNamesTest`:
    - `check_names(ch)` passes.
    - A shallow copy of `ch` whose `ini["Object"]` lacks `"nuke_chinatankdevastator"` raises `TaoMismatch`.
  - `SwapTest`, one `subTest` per source in `SOURCES`. Swap each map once in `setUpClass` and keep
    `(before, after, changes)`.
    - `test_player_is_tao`: `after` has exactly one side with `TAO` and none with `KWAI`. That side has the same name
      as `player_side(before)`.
    - `test_no_kwai_left`: no `string_refs(after)` value (stripped) starts with `Tank_`, except
      `Tank_ChinaIndustrialPlant` in China06 only.
    - `test_new_names_are_chaos_names`: every `new` in `changes` that isn't a faction satisfies
      `canonical(ch, new.strip()) == new.strip()`.
    - `test_only_planned_strings_change`:
      - `placed`, `team_owners`, `waypoints` and `polygons` match before and after, except object templates.
      - Script names, flags, order and parameter counts match.
      - Every differing string is one listed in `changes`.
    - `test_other_sides_sciences_untouched`: in China05, every science line whose first param is `GLA_NE`,
      `GLA_SO`, `GLA_WE` or `PlyrGLA` has the same values before and after (Review Focus 3).
    - `test_player_sciences_use_tao_names`: in China02, no player-side `SCIENCE_ACTIONS` line still names a
      `SCIENCES` key, and at least one names `Nuke_SCIENCE_ArtilleryBarrage2`.
    - `test_handed_over_units_are_tao`:
      - China01 team `ExtraTanks2` objects are `Nuke_ChinaTankDragon` and `Nuke_ChinaTankDevastator`.
      - China03's object on team `Team Extra Dozer B` is `Nuke_ChinaVehicleDozer`.
      - China09 teams `Moe Riders` (`Nuke_ChinaInfantryTankHunter`) and `Mel Riders` (`Nuke_ChinaVehicleDozer`
        as `teamUnitType1`).
    - `test_upgrade_buttons`: China01's two `COMMANDBAR_ADD_BUTTON_OBJECTTYPE_SLOT` lines read
      `["Command_UpgradeChinaWGUraniumShells", "Nuke_ChinaPowerPlant", ""]` with int 7, and
      `["Command_UpgradeChinaFusionReactors", "Nuke_ChinaPowerPlant", ""]` with int 9.
    - `test_refuses_its_own_output`: `play_as_tao(ch, after)` raises `TaoMismatch`.
    - `test_change_counts_are_pinned`: `Counter(kind for kind, _o, _n in changes)` per map equals
      `EXPECTED_CHANGES[source]`, a dict in the test file. Fill it from the first green run, and list it in the task
      report so the reviewer can check it against the spec. China03 has many outpost team units, and China09 many
      rider teams.

- [ ] **Step 2: Run them to see them fail.**
  Run: `python -I -m unittest discover -s tests -t . -p "test_play_as_tao.py"`
  Expected: an import error.

- [ ] **Step 3: Implement the swap part of `build_play_as_tao.py`** with the interfaces above.
  - A `param` edit happens when the value starts with `Tank_`, or when it is a `SCIENCES` key in a
    `SCIENCE_ACTIONS` call whose `first == player_side`.
  - A `faction` edit happens for the player's side only.
  - `object` and `team_unit` edits happen when the value starts with `Tank_`, whoever owns it.
  - In the task report, list every script condition that checks a unit type the swap changed (for example
    `BUILT_BY_PLAYER Tank_ChinaCommandCenter` in China02). The spec asks to flag any such check whose logic changes.

- [ ] **Step 4: Run the tests.** The same command must print `OK`. Then fill `EXPECTED_CHANGES` and run again.

- [ ] **Step 5: Commit.**
```bash
git add build_play_as_tao.py tests/test_play_as_tao.py
git commit -m "Play as Tao: swap Kwai's names for Tao's in udr's China Chaos Tank maps"
```

---

### Task 3: Side-bar fix, China10 drain, and writing the copies

**Files:**
- Modify: `build_lend_lease_fix.py`. Add `side_bar=SIDE_BAR` as the last keyword parameter of `side_bar_powers` and
  `side_bar_clashes`, passed through, so Tao's side bar can be checked. The default keeps today's behavior.
- Modify: `build_play_as_tao.py` (add the parts below)
- Test: `tests/test_play_as_tao.py` (add classes)

**Interfaces:**
- Consumes:
  - from Task 2: `play_as_tao`, `check_names`, `player_side`, `TaoMismatch`, `COPIES`, `MAPS_DIR`;
  - `build_lend_lease_fix`: `power_modules`, `side_bar_clashes(..., side_bar=)`, `map_ini_powers`, `_object_blocks`;
  - `build_china10_no_drain.stop_drain`;
  - `tools.mapcopy`: `read_map_ini` and `write_copy`;
  - `tools.mapfile`: `placed` and `team_owners`.
- Produces:
  - `CC = "ChinaCommandCenter"`, `TAO_CC = "Nuke_ChinaCommandCenter"`, `SIDE_BAR = "Nuke_SpecialPowerShortcutChina"`.
  - `CC_TAGS = {"ModuleTag_17": "SuperweaponArtilleryBarrage", "ModuleTag_22": "Early_SuperweaponChinaCarpetBomb",
    "ModuleTag_28": "SuperweaponNapalmStrike"}`.
  - `EXPECTED_CLASHES`, the list
    `[("Nuke_SuperweaponArtilleryBarrage", CC, "SuperweaponArtilleryBarrage"), ("Nuke_SuperweaponChinaCarpetBomb",
    CC, "Early_SuperweaponChinaCarpetBomb"), ("SuperweaponNukeStrike", CC, "SuperweaponNapalmStrike")]`.
  - `DRAIN = {"China10 Chaos Tank"}`.
  - `FIX`, a tuple of lines: a `;` comment naming `build_play_as_tao.py` and the reason, then
    `"Object ChinaCommandCenter"`, `"  RemoveModule ModuleTag_17"`, `"  RemoveModule ModuleTag_22"`,
    `"  RemoveModule ModuleTag_28"`, `"End"`.
  - `fix_map_ini(text: str | None) -> str`. Same rules as `build_lend_lease_fix.fix_map_ini`: keep the line endings,
    and an empty input returns just the block. It raises `ValueError` when a `ChinaCommandCenter` block already names
    any `CC_TAGS` key. It raises `TaoMismatch` when the text names a Kwai thing anywhere, outside comments
    (`\bTank_\w+`, case-insensitive), because the spec says a map.ini naming Kwai must stop the build. No map.ini does
    today.
  - `check_chaos(chaos) -> None`. Raises `TaoMismatch` unless all of these hold:
    - `check_names` passes;
    - each `CC_TAGS` tag appears exactly once in `power_modules(chaos, CC)`, with its listed power;
    - `side_bar_clashes(chaos, [CC, TAO_CC], side_bar=SIDE_BAR) == EXPECTED_CLASHES`;
    - with `removed={CC: set(CC_TAGS)}` it is `[]`.
  - `build(maps: str, src_name: str, out_name: str, chaos) -> str`, returning the copy's folder.
    1. Decompress the map.
    2. Run `stop_drain` if `src_name in DRAIN`.
    3. Run `play_as_tao`.
    4. Run `fix_map_ini(read_map_ini(src))`.
    5. `write_copy(maps, src_name, out_name, new_map, ini)`.
    6. Print one line per change kind with counts, and `wrote <dst>`.
  - `main(argv=None)`: `--maps` (default `MAPS_DIR`); `chaos = load_chaos()`; `check_chaos(chaos)`; then `build` for
    each of `COPIES`.

- [ ] **Step 1: Write the failing tests** (add to `tests/test_play_as_tao.py`).
  - `FixMapIniTest`: mirror `tests/test_lend_lease_fix.py`'s `FixMapIniTest`:
    - The block is appended after the untouched text; CRLF stays CRLF and LF stays LF.
    - `None` gives the block alone.
    - Each of `RemoveModule ModuleTag_17/22/28` inside an existing `Object ChinaCommandCenter` block raises
      `ValueError`.
    - The same tag on another object is fine.
    - `"Object Tank_ChinaWarFactory\nEnd\n"` raises `TaoMismatch`. `"; Tank_ChinaWarFactory\n"` (a comment) does not.
  - `ChaosTest`: `check_chaos(ch)` passes. A copy of Chaos whose plain CC has `ModuleTag_17` holding another power
    raises `TaoMismatch`; build it like the fake Chaos in `test_lend_lease_fix.py`.
  - `SideBarTest`, one `subTest` per source, using the swapped map from Task 2 and the copy's `map.ini` text. Take the
    templates of every placed object whose team's owner is the player's side, plus `TAO_CC`.
    `lend_lease.side_bar_clashes(ch, those, removed={CC: set(CC_TAGS)},
    extra=lend_lease.map_ini_powers(ini), side_bar=SIDE_BAR)` is `[]`.
  - `BuildTest` (pattern: `BuildCase` in `tests/test_china10_no_drain.py`). Copy the real source folders
    `China01`, `China10`, `China11` (no map.ini) and `China12` (`Map.ini`, stray `China12 Chaos Tanka.map`) into a
    `tempfile.mkdtemp()` Maps folder, then call `build` for each.
    - The copy holds exactly the source's files named after the source folder (case-insensitive), renamed, plus
      `map.ini`. The `.tga` and `.wak` are byte-identical.
    - The copy's map decompresses, `player_side` raises `TaoMismatch` (already Tao), and the map equals
      `play_as_tao(ch, source)[0]`. For China10, it equals `play_as_tao(ch, stop_drain(source)[0])[0]`.
    - China10's ten `Score Degradation-` scripts have difficulties `(0, 0, 0)`.
    - The copy's `map.ini` equals `fix_map_ini(source map.ini or None)`.
    - Building China01 a second time into the same temp Maps folder gives byte-identical files (Review Focus 5).
  - `CopiesTest`: `COPIES[0] == ("China01 Chaos Tank", "China01 Chaos Tank - Tao")`, there are 12 entries, and
    `DRAIN == {"China10 Chaos Tank"}`.
  - In `tests/test_lend_lease_fix.py`, add one test: `side_bar_powers(ch, side_bar="Nuke_SpecialPowerShortcutChina")`
    starts with `"SuperweaponClusterMines"`. The default call is unchanged; the existing tests prove it.

- [ ] **Step 2: Run them to see them fail.**
  Run: `python -I -m unittest discover -s tests -t . -p "test_play_as_tao.py"`, then the same with
  `-p "test_lend_lease_fix.py"`.
  Expected: failures and errors for the missing names, and a `TypeError` for `side_bar=`.

- [ ] **Step 3: Implement** the `build_lend_lease_fix.py` parameter and the Task 3 parts of `build_play_as_tao.py`.

- [ ] **Step 4: Run both test files.** Both must print `OK`.

- [ ] **Step 5: Commit.**
```bash
git add build_play_as_tao.py build_lend_lease_fix.py tests/test_play_as_tao.py tests/test_lend_lease_fix.py
git commit -m "Play as Tao: side-bar fix, China10 opinion drain off, write the copies"
```

---

### Task 4: Build for real, docs, notes

**Files:**
- Create: `docs/play-as-tao.md`
- Modify (untracked, main checkout): `.claude/skills/cnc-generals-modding/references/chaos-facts.md`, in the
  "Campaign maps the user plays" section.
- Memory: a new `play-as-tao.md` note plus its `MEMORY.md` line.

- [ ] **Step 1: Dry run.** Copy the 12 source folders into a scratch Maps folder. Run
  `python -I build_play_as_tao.py --maps <scratch>`. Expected: 12 `wrote` lines and no exception.
  - Each copy's `.tga` and `.wak` match the source (compare sha256).
  - Each `map.ini` is the source text plus the block.

- [ ] **Step 2: Full suite.** `python -I -m unittest discover -s tests -t .` prints `OK`.

- [ ] **Step 3: Real build.** Run `python -I build_play_as_tao.py`. Expected: 12 `wrote ...\China0N Chaos Tank -
  Tao` lines. udr's 12 source folders are unchanged (compare file hashes before and after).

- [ ] **Step 4: Write `docs/play-as-tao.md`**, with the same sections as `docs/lend-lease-fix.md`:
  - what it is;
  - build and test commands;
  - the stand-in table and the rank-power table;
  - the side-bar fix;
  - the leftovers (China06 Industrial Plant);
  - the safety checks, and "rebuild after a Chaos update";
  - the in-game checklist from the spec, each item `_pending_`;
  - as built (change counts per map from Step 1, test count).

  Add one line to `chaos-facts.md` naming the copies. Write the memory note: status, where things are, in-game checks
  pending.

- [ ] **Step 5: Commit.**
```bash
git add docs/play-as-tao.md docs/superpowers/specs/2026-12-09-play-as-tao-design.md docs/superpowers/plans/2026-12-09-play-as-tao.md
git commit -m "Play as Tao: docs, design and plan"
```

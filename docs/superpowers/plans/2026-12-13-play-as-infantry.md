# Play as Infantry Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Twelve copies `China0N Chaos Tank - Infantry` of udr's China Chaos Tank missions in the user's Maps folder,
played as the Infantry General instead of Kwai, built by the Tao builder moved into a shared one, with the twelve Tao
copies unchanged byte for byte.

**Architecture:**
- `tools/play_as.py` gets today's `build_play_as_tao.py` logic. Every function takes a `General` table (frozen
  dataclass). Facts about udr's maps and Kwai stay module constants there.
- `build_play_as_tao.py` becomes the Tao table plus thin wrappers that keep every name and signature the Tao tests
  use. `build_play_as_infantry.py` is the Infantry table plus `main`.
- Two rules the Tao build never needed join the core:
  - a lock on a science that the gift move renames keeps udr's availability;
  - per-map accepted side-bar clashes.

**Tech Stack:** Python 3 standard library, `unittest`. Tests read the installed Chaos v49 and the user's Maps folder,
and skip when either is missing.

**Spec:** `docs/superpowers/specs/2026-12-13-play-as-infantry-design.md`

## Global Constraints

- Branch `worktree-play-as-infantry`, worktree `.claude/worktrees/play-as-infantry`. Merge and push wait for the user.
- `tests/test_play_as_tao.py` and `tests/test_lend_lease_fix.py` are not edited, and stay green after every task.
- The twelve Tao copies built by the moved builder match the `China0N Chaos Tank - Tao` folders in the user's Maps
  byte for byte (all files). Checked before the move on 2026-12-13: today's builder matches.
- Infantry: faction `FactionChinaInfantryGeneral`, prefix `Infa_`, suffix `" - Infantry"`, side bar
  `Infa_SpecialPowerShortcutChina`, own CC `Infa_ChinaCommandCenter`, power plant `Infa_ChinaPowerPlant`, script
  prefix `PlayAsInfantry_`.
- Infantry stand-ins, exact spelling:
  - `Tank_ChinaTankBattleMaster` → `ChinaTankBattleMaster`
  - `Tank_ChinaTankOriginalEmperor`, `Tank_ChinaTankEmperor`, `Tank_ChinaTankWarMaster` →
    `Infa_ChinaTankOverlord_PlayerVersion`
  - `Tank_ChinaSentryTower` → `Infa_ChinaGattlingCannon`
  - `Tank_Command_ConstructChinaVehicleHackerVan` → `Ifna_Command_ConstructChinaVehicleHackerVan`
  - `Tank_Command_UpgradeChinaNuclearTanks` → `Command_UpgradeChinaChainGuns`
  - `Tank_Command_UpgradeChinaUraniumShells` → `Command_UpgradeChinaBlackNapalm`
- Infantry science renames:
  - `SCIENCE_ChinaCarpetBomb` → `Early_SCIENCE_ChinaCarpetBomb`
  - `SCIENCE_Frenzy1/2/3` → `Early_SCIENCE_Frenzy1/2/3`
  - `SCIENCE_TankParadrop1/2/3` → `Infa_SCIENCE_InfantryParadrop1/2/3`
- Infantry plain-CC fix: `{"ModuleTag_20": "SuperweaponCashHack"}`. Expected clash before the fix:
  `[("Infa_SuperweaponCashHack", "ChinaCommandCenter", "SuperweaponCashHack")]`. map.ini comment line:
  `; Play as Infantry (build_play_as_infantry.py): the plain China Command Center loses the power that shares a type with the Infantry General's side-bar Cash Hack`.
- Infantry accepted clashes:
  - `"China05 Chaos Tank"` and `"China07 Chaos Tank"`:
    `[("Early_SuperweaponFrenzy", "GLACommandCenter", "SuperweaponMineTrap")]`
  - `"China12 Chaos Tank"`: `[("Early_SuperweaponFrenzy", "AmericaCommandCenter", "SuperweaponSuperSpectreGunship")]`
- Never edit `tools/mapwrite.py`, Chaos's files, udr's folders or the Tao copies. New files use LF line endings.
- Tests: `python -I -m unittest discover -s tests -t . -p "test_x.py"` (one file); whole suite without `-p`. The whole
  suite is slow (the map tests build copies): redirect it to a log in the scratchpad and read the tail.
- Text search: `rg` or the Grep tool only, never `grep`. Put this rule in every subagent prompt. A subagent that may
  create a git worktree creates it only under `<project>\.claude\worktrees\<name>`.
- Commit messages end with the two attribution lines from the session (Co-Authored-By, Claude-Session).

## Review Focus

1. **A patched Tao table that doesn't reach the core.** Tao tests patch `tao.SCIENCES` and `tao.GIFTS` in place
   (`mock.patch.dict`). The core must read the same dict objects at call time, with no lowercase copies made at
   import. Test: identity checks in Task 1. The existing Tao tests at lines 148, 690, 699, 760 and 850 exercise it.
2. **The gift-lock rule reaching too far.** Only a lock on a science that a gift *present in that map's map.ini*
   renames keeps udr's value. China02's hidden `Early_SCIENCE_ChinaCarpetBomb` has no gift there and must still open.
   Test in Task 3.
3. **Accepted clashes leaking across maps.** China05's accepted Frenzy clash must not excuse the same clash on
   another map, and must stop the build if it ever stops happening. Tests in Task 4.
4. **Chaos's odd spellings.** `Ifna_` (not `Infa_`) on the Hack Van button. A lowercase or space-padded udr string
   must come out in Chaos's exact spelling with its whitespace kept. Tests in Task 2.
5. **The Tao command line.** `python -I build_play_as_tao.py --maps <folder>` must still run and write the same files.
   Checked by the byte-proof step in Tasks 1 and 5.

---

### Task 1: Move the Tao builder into `tools/play_as.py`

**Files:**
- Create: `tools/play_as.py`, `tests/test_play_as.py`
- Modify: `build_play_as_tao.py` (whole file: the Tao table plus wrappers)

**Interfaces:**
- Produces, in `tools/play_as.py`:
  - `class PlayAsMismatch(Exception)`.
  - `@dataclass(frozen=True) class General` with these fields:
    - `label: str`, `faction: str`, `prefix: str`
    - `stand_ins: dict`, `sciences: dict`
    - `power_plant: str`, `own_cc: str`, `side_bar: str`
    - `cc_tags: dict`, `expected_clashes: list`, `fix_comment: str`, `script_prefix: str`
    - `accepted_clashes: dict` (default empty; `{source map: [(power, object, other power)]}`)

    Properties:
    - `suffix` (`" - " + label`) and `copies` (12 `(source, source + suffix)` pairs)
    - `truck_scripts`: `(p+"TruckArrived", p+"TruckLateClock", p+"TruckLate", p+"SpareTruck")`
    - `spare` (`p+"SpareNukeTruck"`), `arrived` (`p+"TruckArrived"`), `late` (`p+"TruckLate"`)
    - `fix`: `(fix_comment, "Object ChinaCommandCenter", *("  RemoveModule " + t for t in cc_tags), "End")`
  - Shared constants, moved from `build_play_as_tao.py` with their values unchanged:
    - `MAPS_DIR`, `SOURCES`, `KWAI`, `LEFTOVERS`
    - `SCIENCE_ACTIONS`, `UNLOCKED`, `NAME_KINDS`, `UPGRADE_SLOTS`
    - `CC`, `GIFTS`, `HAND_OVERS`, `DRAIN`
    - the truck names, numbers and `TRUCK_SPEC`, registered into `mapwrite.SPEC` at import as today
    - `KIND_ORDER`
  - Functions. Each body is today's, with Tao's names replaced by the table's fields:
    - `canonical(chaos, name)`
    - `new_name(chaos, gen, raw) -> str | None` (was `tao_name`; the twin is `gen.prefix + rest`)
    - `player_side(gen, buf) -> str`, `promotion_sciences(chaos, faction) -> set`, `map_gifts(text) -> list`
    - `swap_edits(chaos, gen, buf, gifts=()) -> (dict, list)`, `play_as(chaos, gen, buf, gifts=()) -> (bytes, list)`
    - `truck_fallback(gen, buf) -> bytes`
    - `check_names(chaos, gen)`, `check_gifts(chaos, gen)`, `check_chaos(chaos, gen)`
    - `fix_map_ini(gen, text) -> str`. The moved-gift comment is `" ; Play as " + gen.label + ": was " + udr's`.
    - `may_own(chaos, buf, ini, side) -> set`
    - `new_clashes(chaos, gen, before, before_ini, after, after_ini) -> list`
    - `build(gen, maps, src_name, out_name, chaos) -> str`, `main(gen, argv=None, description=None)`
- Produces, in `build_play_as_tao.py`:
  - `TAO_GENERAL = play_as.General(...)`, holding today's Tao values. Its `stand_ins` and `sciences` are the very dicts
    `STAND_INS` and `SCIENCES`.
  - `GIFTS` is `play_as.GIFTS` (the same object). `TaoMismatch = play_as.PlayAsMismatch`.
  - Every other name the Tao tests use keeps its value (`SUFFIX`, `COPIES`, `TAO`, `TAO_CC`, `SIDE_BAR`, `CC_TAGS`,
    `EXPECTED_CLASHES`, `FIX`, `TRUCK_SCRIPTS`, `SPARE`, `ARRIVED`, `LATE`, ...).
  - The old functions as one-line wrappers with the old signatures:
    - `tao_name(chaos, raw)`, `player_side(buf)`, `swap_edits(chaos, buf, gifts=())`, `play_as_tao(chaos, buf, gifts=())`
    - `truck_fallback(buf)`, `check_names(chaos)`, `check_gifts(chaos)`, `check_chaos(chaos)`, `fix_map_ini(text)`
    - `new_clashes(chaos, before, before_ini, after, after_ini)`, `build(maps, src_name, out_name, chaos)`,
      `main(argv=None)`
    - `canonical`, `promotion_sciences`, `map_gifts` and `may_own` re-exported.

- [x] **Step 1: Write the failing tests** in `tests/test_play_as.py`:

```python
import build_play_as_tao as tao
from tools import play_as

class TaoTableTest(unittest.TestCase):
    def test_tao_is_a_general(self):
        g = tao.TAO_GENERAL
        self.assertIsInstance(g, play_as.General)
        self.assertEqual((g.label, g.suffix, g.faction, g.prefix), ("Tao", " - Tao", "FactionChinaNukeGeneral", "Nuke_"))
        self.assertEqual(g.truck_scripts, ("PlayAsTao_TruckArrived", "PlayAsTao_TruckLateClock",
                                           "PlayAsTao_TruckLate", "PlayAsTao_SpareTruck"))
        self.assertEqual((g.spare, g.arrived, g.late),
                         ("PlayAsTao_SpareNukeTruck", "PlayAsTao_TruckArrived", "PlayAsTao_TruckLate"))
        self.assertEqual(g.accepted_clashes, {})
        self.assertEqual(g.fix[1:], ("Object ChinaCommandCenter", "  RemoveModule ModuleTag_17",
                                     "  RemoveModule ModuleTag_22", "  RemoveModule ModuleTag_28", "End"))

    def test_patches_of_the_tao_names_reach_the_core(self):   # Review Focus 1
        self.assertIs(tao.SCIENCES, tao.TAO_GENERAL.sciences)
        self.assertIs(tao.STAND_INS, tao.TAO_GENERAL.stand_ins)
        self.assertIs(tao.GIFTS, play_as.GIFTS)
        self.assertIs(tao.TaoMismatch, play_as.PlayAsMismatch)
```

Also add a test, skipped without Chaos (`tests.paths.HAVE_CHAOS_INI`), checking that
`play_as.new_name(chaos, tao.TAO_GENERAL, "Tank_ChinaTankDragon") == "Nuke_ChinaTankDragon"`.

- [x] **Step 2: Run it**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as.py"`
Expected: ERROR, `cannot import name 'play_as' from 'tools'`.

- [x] **Step 3: Implement** `tools/play_as.py` and the new `build_play_as_tao.py` as in Interfaces.
  - `tools/play_as.py` imports `build_china10_no_drain` and `build_lend_lease_fix`. The repo root is on `sys.path` in
    every entry point: the build scripts insert it, and tests run with `-t .`.
  - Lowercase lookups (`_STAND_INS`, `_SCIENCES`) are made inside the functions from the table's dicts, never at
    import (Review Focus 1).
  - Keep every docstring that says what a function does, now in the core.

- [x] **Step 4: Run the new and the old tests**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as*.py"`, then the same with
`-p "test_lend_lease_fix.py"`.
Expected: all OK. `git diff --stat tests/` shows only `tests/test_play_as.py`.

- [x] **Step 5: Byte proof.** Build the Tao copies into a scratch Maps folder with the moved builder and compare them
  with the user's (bash, from the worktree root):

```bash
S="<scratchpad>/tao_moved"; M="$USERPROFILE/Documents/Command and Conquer Generals Zero Hour Data/Maps"
rm -rf "$S" && mkdir -p "$S" && for n in 01 02 03 04 05 06 07 08 09 10 11 12; do cp -r "$M/China$n Chaos Tank" "$S/"; done
python -I build_play_as_tao.py --maps "$S" > "$S.log" 2>&1; echo build=$?
for n in 01 02 03 04 05 06 07 08 09 10 11 12; do d="China$n Chaos Tank - Tao"; diff -rq "$S/$d" "$M/$d" >/dev/null && echo "$n same" || echo "$n DIFF"; done
```

Expected: `build=0` and `01 same` … `12 same`.

- [x] **Step 6: Commit**

```bash
git add tools/play_as.py build_play_as_tao.py tests/test_play_as.py
git commit -m "Play as: move the Tao builder into tools/play_as.py with a table per general"
```

### Task 2: The Infantry table

**Files:**
- Create: `build_play_as_infantry.py`, `tests/test_play_as_infantry.py`

**Interfaces:**
- Consumes: Task 1's `play_as.General`, `new_name`, `player_side`, `check_names`, `check_chaos`, `fix_map_ini`,
  `promotion_sciences`, `main`.
- Produces:
  - `build_play_as_infantry.INFANTRY` (a `play_as.General` with the Global Constraints values), `INFA` (its faction),
    `COPIES` (`INFANTRY.copies`), `main(argv=None)`.
  - In `tests/test_play_as_infantry.py`, helpers imported (functions only, no TestCase classes) from
    `tests.test_play_as_tao`: `load`, `ini_of`, `chaos`, `map_path`, `factions`, `script_shape`, `team_dicts`,
    `shape_of`, `HAVE_MAPS`, `SKIP`.

- [x] **Step 1: Write the failing tests** (Chaos needed; skip without it):
  - `test_twins`: `new_name(ch, INFANTRY, "Tank_ChinaTankDragon") == "Infa_ChinaTankDragon"`, and the same for
    `Tank_ChinaInfantryRedguard` → `Infa_ChinaInfantryRedguard`.
  - `test_stand_ins`: each of the eight stand-ins in Global Constraints maps to its value.
  - `test_chaos_spelling_and_whitespace` (Review Focus 4):
    - `new_name(ch, INFANTRY, "tank_chinatankbattlemaster") == "ChinaTankBattleMaster"`
    - `new_name(ch, INFANTRY, " Tank_Command_ConstructChinaVehicleHackerVan\r") == " Ifna_Command_ConstructChinaVehicleHackerVan\r"`
  - `test_leftover`: `new_name(ch, INFANTRY, "Tank_ChinaIndustrialPlant") is None`.
  - `test_installed_chaos_passes`: `check_names(ch, INFANTRY)` and `check_chaos(ch, INFANTRY)` raise nothing.
  - `test_renames_go_from_kwais_screen_to_his`: every key of `INFANTRY.sciences` is in Kwai's
    `promotion_sciences`, and every value is in the Infantry General's.
  - `test_table`:
    - `INFANTRY.copies[0] == ("China01 Chaos Tank", "China01 Chaos Tank - Infantry")`, and there are 12 copies.
    - `INFANTRY.truck_scripts[0] == "PlayAsInfantry_TruckArrived"`.
  - `test_map_ini_block`: `fix_map_ini(INFANTRY, None)` equals the comment line, `Object ChinaCommandCenter`,
    `  RemoveModule ModuleTag_20` and `End`, each ending in `\r\n`.
  - `test_refuses_its_own_output`: a China01 swapped with `play_as.play_as(ch, INFANTRY, ...)` makes
    `player_side(INFANTRY, out)` raise `PlayAsMismatch`.
  - `test_refuses_a_map_ini_that_already_changes_tag_20`: `fix_map_ini(INFANTRY, ...)` raises `ValueError` on a map.ini
    whose `Object ChinaCommandCenter` block names `ModuleTag_20`. A `ModuleTag_17` line there is fine for Infantry.

- [x] **Step 2: Run them**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as_infantry.py"`
Expected: ERROR, `No module named 'build_play_as_infantry'`.

- [x] **Step 3: Implement `build_play_as_infantry.py`.** Use the Global Constraints values. The module docstring
  says what the copies get, like the Tao one, and names `docs/play-as-infantry.md`. `main` calls
  `play_as.main(INFANTRY, argv, __doc__.splitlines()[0])`.

- [x] **Step 4: Run them**

Run: the command from Step 2.
Expected: OK.

- [x] **Step 5: Commit** `build_play_as_infantry.py` and `tests/test_play_as_infantry.py`, message
  "Play as Infantry: the Infantry General's table".

### Task 3: The swap on udr's 12 maps, and the gift-lock rule

**Files:**
- Modify: `tools/play_as.py` (`_unlocks` and its call in `swap_edits`)
- Test: `tests/test_play_as_infantry.py`

**Interfaces:**
- Consumes: Task 2's `INFANTRY`. `play_as.play_as(chaos, gen, buf, gifts)` returns `(bytes, [(kind, old, new)])`.
- Produces: `play_as._unlocks(chaos, gen, buf, player, gifts=())`. It skips a lock whose science is a key of
  `GIFTS[g][1]` for a `g` in `gifts`.

- [x] **Step 1: Write the failing tests** in a `SwapTest` class. `setUpClass` swaps all 12 maps once with their
  `map_gifts`.
  - `test_change_counts_are_pinned`, with this table (from the 2026-12-13 dry run; China09's unlocks are 0 under the
    new rule):

```python
EXPECTED_CHANGES = {
    "China01 Chaos Tank": {"faction": 1, "object": 47, "param": 6},
    "China02 Chaos Tank": {"faction": 1, "object": 13, "team_unit": 4, "param": 7, "science": 2, "unlock": 3},
    "China03 Chaos Tank": {"faction": 1, "object": 18, "team_unit": 24, "param": 6, "science": 1, "unlock": 2},
    "China04 Chaos Tank": {"faction": 1, "object": 7, "team_unit": 8, "param": 9, "unlock": 4},
    "China05 Chaos Tank": {"faction": 1, "object": 26, "param": 6, "unlock": 1},
    "China06 Chaos Tank": {"faction": 1, "object": 14, "param": 2, "science": 4, "unlock": 4},
    "China07 Chaos Tank": {"faction": 1, "object": 29, "param": 2},
    "China08 Chaos Tank": {"faction": 1, "object": 12, "param": 6, "science": 7},
    "China09 Chaos Tank": {"faction": 1, "object": 102, "team_unit": 3, "param": 5, "science": 5, "gift": 6},
    "China10 Chaos Tank": {"faction": 1, "object": 24, "param": 6, "science": 3, "unlock": 4},
    "China11 Chaos Tank": {"faction": 1, "object": 32, "team_unit": 4, "param": 6, "unlock": 2},
    "China12 Chaos Tank": {"faction": 1, "object": 41},
}
```

  - `test_player_is_the_infantry_general`: the player's side reads `FactionChinaInfantryGeneral`; the other sides'
    factions stay.
  - `test_no_kwai_left`: no string starts with `Tank_` but China06's one `Tank_ChinaIndustrialPlant`.
  - `test_new_names_are_chaos_names`: every new object, team-unit and parameter name is `canonical` to itself.
  - `test_only_planned_strings_change`: compared with udr's map, the copy has the same `script_shape`, the same placed
    objects at the same positions, the same teams and the same waypoints. Compare the way the Tao `SwapTest` does.
  - `test_battlemasters_and_emperors`: on China07, the player's placed objects hold 4 `ChinaTankBattleMaster` and 6
    `Infa_ChinaTankOverlord_PlayerVersion`.
  - `test_upgrade_buttons`: on every map with udr's two `COMMANDBAR_ADD_BUTTON_OBJECTTYPE_SLOT` lines (9 maps), they
    name `Command_UpgradeChinaChainGuns` and `Command_UpgradeChinaBlackNapalm` on `Infa_ChinaPowerPlant`.
  - `test_hack_van_button`: China06's `COMMANDBAR_REMOVE_BUTTON_OBJECTTYPE` names
    `Ifna_Command_ConstructChinaVehicleHackerVan` on `Infa_ChinaPropagandaCenter`.
  - `test_kwai_locks_carry_over`:
    - China06: the player's locks on `Infa_SCIENCE_InfantryParadrop1/2/3` and `Early_SCIENCE_ChinaCarpetBomb` read
      `Hidden`.
    - China08: those on `Early_SCIENCE_Frenzy2/3` read `Hidden`.
  - `test_locks_kwai_never_felt_open`:
    - China04's player locks on `SCIENCE_NapalmStrike` read `Available`.
    - China02's player lock on `Early_SCIENCE_ChinaCarpetBomb` reads `Available` (Review Focus 2: no gift on China02).
  - `test_spy_post_gift_keeps_udrs_lock`, on China09:
    - the player's two locks name `SCIENCE_ChinaCarpetBomb` and read `Hidden`;
    - the two grants name `SCIENCE_ChinaCarpetBomb`;
    - udr's two spy-post buttons name `Command_ChinaCarpetBomb`;
    - the `PLAYER_ACQUIRED_SCIENCE` check names `Early_SCIENCE_ChinaCarpetBomb`.
  - `test_other_sides_sciences_untouched`: China05's grants to its GLA sides are byte-equal to udr's.

- [x] **Step 2: Run them**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as_infantry.py"`
Expected: FAIL in `test_change_counts_are_pinned` (China09 `unlock: 2`) and in `test_spy_post_gift_keeps_udrs_lock`
(`Available`). Any other failure is a finding: rule on it before Step 3.

- [x] **Step 3: Implement the gift-lock rule** in `play_as._unlocks`, and pass `gifts` from `swap_edits`.

- [x] **Step 4: Run them, then the Tao tests**

Run: the command from Step 2, then `-p "test_play_as_tao.py"`.
Expected: both OK (Tao's pinned China09 `unlock: 8` still holds).

- [x] **Step 5: Commit** `tools/play_as.py` and `tests/test_play_as_infantry.py`, message
  "Play as Infantry: the swap on udr's 12 maps; a gift's lock keeps udr's value".

### Task 4: Side bar, accepted clashes, China01's truck, the build

**Files:**
- Modify: `tools/play_as.py` (`build`: the accepted-clash check)
- Test: `tests/test_play_as_infantry.py`

**Interfaces:**
- Consumes: Tasks 1-3. `dataclasses.replace(INFANTRY, accepted_clashes=...)` makes test variants.
- Produces: `play_as.build`, which raises `PlayAsMismatch` before writing in two cases:
  - when `new_clashes(...) != gen.accepted_clashes.get(src_name, [])`;
  - with a message naming each unaccepted clash, or the accepted one that no longer happens.

  When there are accepted clashes, it prints one line listing them.

- [x] **Step 1: Write the failing tests**
  - `test_new_clashes_are_exactly_the_accepted_ones`: for each of the 12 maps, `new_clashes` on the swapped copy and
    its fixed map.ini equals `INFANTRY.accepted_clashes.get(src, [])`.
  - `test_an_unaccepted_clash_stops_the_build` (scratch Maps holding China05):
    - `build(replace(INFANTRY, accepted_clashes={}), maps, "China05 Chaos Tank", "China05 Chaos Tank - X", ch)`
      raises `PlayAsMismatch` matching `MineTrap`;
    - the folder `China05 Chaos Tank - X` does not exist.
  - `test_an_accepted_clash_that_stops_happening_stops_the_build` (Review Focus 3): with
    `accepted_clashes={"China01 Chaos Tank": [("Early_SuperweaponFrenzy", "GLACommandCenter", "SuperweaponMineTrap")]}`,
    building China01 raises `PlayAsMismatch`, and so does building China07 with only China05's entry.
  - `test_truck_scripts_are_taos_renamed`:
    - China01's Infantry copy has the four `INFANTRY.truck_scripts`, first on the neutral side, and none of Tao's names.
    - Each script's `shape_of` conditions and actions equal the Tao copy's, with `PlayAsTao_` replaced by
      `PlayAsInfantry_` in every string.
  - A `BuildTest` building China01, 05, 09, 10, 11 and 12 into a scratch Maps folder, as the Tao `BuildTest` does:
    - the files: map, `.tga`, `.wak` and `map.ini`;
    - each map equals `play_as` (+ `truck_fallback` on China01) of the source, after China10's `stop_drain`;
    - `map.ini == fix_map_ini(INFANTRY, source map.ini)`;
    - China09's map.ini holds
      `SpecialPowerTemplate = SuperweaponChinaCarpetBomb ; Play as Infantry: was Early_SuperweaponChinaCarpetBomb`;
    - China10's ten `Score Degradation-N` scripts read `(0, 0, 0)`;
    - building China01 again gives the same files.

- [x] **Step 2: Run them**

Run: `python -I -m unittest discover -s tests -t . -p "test_play_as_infantry.py"`
Expected: `test_an_accepted_clash_that_stops_happening_stops_the_build` fails (nothing raised), and the China05 and
China12 builds fail with "side-bar clashes Kwai did not have".

- [x] **Step 3: Implement the accepted-clash check** in `play_as.build`. The message keeps the clash list, so Tao's
  `assertRaisesRegex(..., "ChineeseSpyPost")` still matches.

- [x] **Step 4: Run** the Infantry, Tao and `test_play_as.py` files.
Expected: all OK.

- [x] **Step 5: Commit** `tools/play_as.py` and `tests/test_play_as_infantry.py`, message
  "Play as Infantry: accepted captured-CC clashes, China01 truck, build".

### Task 5: Docs, the full suite, and the real build

**Files:**
- Create: `docs/play-as-infantry.md`
- Modify: `docs/play-as-tao.md`. Add one line under "Build:": the logic lives in `tools/play_as.py`, shared with
  `build_play_as_infantry.py`.
- Not modified: `README.md`. The spec's file list names it, but its tables list add-ons; the Tao and Lend Lease
  mission copies aren't in it either. Ledger this as a ruling.

**Interfaces:**
- Consumes: everything above.

- [x] **Step 1: Write `docs/play-as-infantry.md`** with the shape of `docs/play-as-tao.md`:
  - build and test commands, links to the spec and plan;
  - what changes in each copy;
  - the stand-ins (with the Battle Fortress note), the rank-power renames and the lock rules;
  - the side-bar fix, China09's spy posts and the accepted captured-CC clashes;
  - China01's truck (point to the Tao doc for the story), the safety checks;
  - the spec's in-game checklist, each item marked `_pending_`;
  - "As built" with the counts table above.
  - Also say: Vanguard has its own Maps folder, filled by the Chaos-for-Vanguard build
    (`docs/vanguard-chaos-install.md`). The new copies reach Vanguard on its next build, or by copying the 12 folders.

- [x] **Step 2: Run the full suite** into a log; read its tail.

Run: `python -I -m unittest discover -s tests -t . > <scratchpad>/suite.log 2>&1; tail -5 <scratchpad>/suite.log`
Expected: `OK` (skips allowed). Report the test count.

- [x] **Step 3: Byte proof again** (Task 1 Step 5's commands, into a fresh scratch folder).
Expected: `01 same` … `12 same`.

- [x] **Step 4: Dry run, then the real build**
  1. Build the Infantry copies into a scratch Maps folder that holds copies of udr's 12 sources:
     `python -I build_play_as_infantry.py --maps <scratch>`. Every map prints its counts.
  2. Hash udr's 12 source folders in the user's Maps (SHA-256 of every file) into `<scratchpad>/udr-before.sha`.
  3. Run `python -I build_play_as_infantry.py`.
  4. Hash them again into `udr-after.sha` and compare.

Expected: the two hash lists are identical. The twelve `China0N Chaos Tank - Infantry` folders exist, and each copy
matches the dry run's byte for byte.

- [x] **Step 5: Commit** `docs/play-as-infantry.md`, `docs/play-as-tao.md` and the plan's ticks, message
  "Play as Infantry: doc, built into Maps".

After the merge, outside the worktree (the guard blocks those files from inside it):
- the `chaos-facts.md` bullet next to the Tao one;
- the memory note `play-as-infantry.md` and its `MEMORY.md` line.

# Tidy dozer menus (Tao + plain China) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tao's and plain China's dozer menus become a buildings page and a base defenses page, flipped with Kwai's
switch buttons. This is carried by the Heavy Weapons Plant add-on's CommandSet.ini copy.

**Architecture:** A new pure-text module, `tools/dozer_tidy.py`, rewrites the slot lines of four Chaos CommandSet
blocks from fixed tables. It checks Chaos first and stops (`TidyMismatch`) when Chaos is not v49 as expected.
`heavy_weapons_plant.command_set_ini` runs it on Chaos's text before the plant's own edits. No new buttons, strings or
objects.

**Tech Stack:** Python 3 stdlib, `unittest`, the repo's `tools.cameo_names.Chaos` reader, the real installed Chaos v49.

**Spec:** `docs/superpowers/specs/2026-12-19-dozer-menu-tidy-design.md` (read it first: the layout tables, the
computer-reach and hotkey tables, and the integration rule are all there).

## Global Constraints

- Work in a worktree at `.claude\worktrees\dozer-menu-tidy`, branch `dozer-menu-tidy`, made from `main`. Never put a
  worktree in a folder next to the project.
- Search with `rg` or the Grep tool only, never `grep`.
- Run tests as `python -I -m unittest discover -s tests -t . -p "<file>"`. `python -I -m unittest tests.x` fails.
  The full suite takes 10-13 minutes: run it in the background with output sent to a file.
- Use the PowerShell tool (the Bash tool fails on this machine).
- The four lists, their slots and buttons: exactly the spec's "The layout (approved)" tables.
- Chaos's CommandSet.ini text outside the four blocks' slot lines stays byte-identical. Header and `End` lines are
  untouched. New slot lines are written `f"{slot:>3}  = {button}"` (Chaos's own spacing, e.g. `" 13  = X"`), each
  ending with the line end of the block's first old slot line.
- Commits use the repo-local noreply identity and end with the session's two attribution lines. Never commit
  `dist\` or anything from Crazy Mod.
- Don't push and don't merge. Merging waits for the user ("do as usual" = merge into local main `--no-ff`), and
  should come after the `hwp-every-general` branch lands (spec, "Integration").

## Review Focus

1. **The game must still start:** every button the four lists name must exist. Task 1's
   `test_every_layout_button_exists`, and the existing retail-way test in `test_heavy_weapons_plant` after Task 2.
2. **The computer must keep building its defenses** (only Tao's Nuke Site may drop). Task 1's `test_computer_reach`.
3. **Hotkeys must land where the spec's table says.** The letter V must stay free on both page 1s for the coming
   plants. Task 1's `test_hotkeys`.
4. **Slot 12 must stay empty on both page 1s**, so the every-general plants can take it. Task 1's
   `test_layout_rules`.
5. **Cameo Names must not change:** the scroll buttons stay in use through Chaos's `Crazy_AmericaWarFactoryCommandSet`,
   and Kwai's switch buttons are already used. Task 3's byte-compare of the rebuilt looks against the current builds.

---

### Task 1: `tools/dozer_tidy.py`, the tables, the text rewrite and the Chaos checks

**Files:**
- Create: `tools/dozer_tidy.py`
- Test: `tests/test_dozer_tidy.py`

**Interfaces:**
- Produces:
  - `class TidyMismatch(ValueError)`
  - `PAGES: tuple[tuple[str, str, str], ...]` = `(("Nuke_ChinaVehicleDozer", "Nuke_ChinaDozerCommandSet",
    "Nuke_ChinaDozerCommandSet_Down"), ("ChinaVehicleDozer", "ChinaDozerCommandSet", "ChinaDozerCommandSet_Down"))`,
    each entry (dozer object, page 1, page 2)
  - `CHAOS_BEFORE: dict[str, dict[int, str]]`: Chaos v49's slots of the four lists, copied from the spec's survey,
    e.g. `CHAOS_BEFORE["ChinaDozerCommandSet"][15] == "Command_ConstructChinaFlameTowerScriptedOnly"`
  - `LAYOUTS: dict[str, dict[int, str]]`: the spec's four layout tables (empty slots are left out)
  - `SWAPS = {"Command_ChinaButtonCommandSetOneDown": "Command_ChinaSwitchToBaseDefenses",
    "Command_ChinaButtonCommandSetOneUp": "Command_ChinaSwitchToStructures"}`
  - `UPGRADES = {"Command_ChinaSwitchToBaseDefenses": "Upgrade_GLAWorkerFakeCommandSet",
    "Command_ChinaSwitchToStructures": "Upgrade_GLAWorkerRealCommandSet"}`
  - `DROPPED_REACH = {"Nuke_ChinaDozerCommandSet": {"nuke_chinanukesite"}}`
  - `def tidy(text: str) -> str`: Chaos's CommandSet.ini text with the four blocks' slot lines replaced by `LAYOUTS`
  - `def reach(chaos, slots: dict[int, str]) -> set[str]`: lower-case objects that the `DOZER_CONSTRUCT` buttons in
    `slots` build (slots 1-18)
  - `def check_chaos(chaos) -> None`: raises `TidyMismatch` on any spec "Build checks" failure that needs Chaos's data

- [ ] **Step 1: Write the failing tests**

  Synthetic tests (no Chaos needed). A helper `_text(blocks, eols)` builds a CommandSet.ini text from
  `CHAOS_BEFORE` in Chaos's format (`"CommandSet X"`, slot lines, `"End"`) with a chosen line end per block. It also
  puts an unrelated `CommandSet Other` block before and after the four.
  - `test_tidy_rewrites_only_the_four_blocks`:
    - `cn.parse_ini([tidy(t)])["CommandSet"]` slots equal `LAYOUTS` for all four;
    - both `Other` blocks are byte-identical;
    - each header and `End` line is unchanged.
  - `test_slot_line_format`:
    - Tao page 1's new text contains `"  1  = Nuke_Command_ConstructChinaPowerPlant\n"` and
      `" 13  = Command_ChinaSwitchToBaseDefenses\n"` when its first old slot line ended `"\n"`;
    - with `"\r\n"`, every new line of that block ends `"\r\n"`.
  - `test_refuses`: `tidy` raises `TidyMismatch` for each of these: a list missing; a list defined twice; one slot
    differing from `CHAOS_BEFORE`; a list without `End`; a comment or blank line inside a list.
  - `test_same_buttons`: for each `PAGES` entry, the set of buttons over both new pages equals the set over both old
    pages with `SWAPS` applied.
  - `test_layout_rules`:
    - page 2 slots are all within 1-14;
    - page 1 slots are within 1-18;
    - slot 12 is absent from both page 1s;
    - on all four pages, slot 13 is a `SWAPS` value and slot 14 is `"Command_DisarmMinesAtPosition"`.

  Real-Chaos tests (`@unittest.skipUnless(HAVE_CHAOS_INI, ...)`, `setUpClass` reads `cn.Chaos(CHAOS_DIR, GAME_DIR)`
  and the raw CommandSet.ini like `test_heavy_weapons_plant._chaos_text`):
  - `test_chaos_before_matches`: the real slots of the four lists equal `CHAOS_BEFORE`.
  - `test_tidy_real_text`:
    - the four lists in `parse_ini([tidy(raw)])` equal `LAYOUTS`;
    - every other CommandSet has the same `lines` as in Chaos;
    - `raw.count("\n")` minus the four blocks' old slot-line count, plus the new slot-line count, equals
      `tidy(raw).count("\n")`.
  - `test_every_layout_button_exists`: every `LAYOUTS` value is a key of `chaos.ini["CommandButton"]` (lower-case).
  - `test_pages_split`:
    - no page-1 slot 1-14 button builds an object with `FS_BASE_DEFENSE`, except `ChinaBuildingListeningPostTower`
      at plain China slot 11;
    - every page-2 build button's object has `FS_BASE_DEFENSE`, except `ChinaMineDispenser`.
  - `test_computer_reach`: for each page 1, `reach(after) == reach(before) - DROPPED_REACH.get(page1, set())`, and Tao's
    dropped set is exactly `{"nuke_chinanukesite"}`.
  - `test_hidden_slots_are_on_page_2`: every page-1 slot 15-18 object is in `reach(chaos, LAYOUTS[page2])`.
  - `test_switch_buttons_and_dozers`: `check_chaos(chaos)` runs without raising. Also, for each switch button, its
    `Upgrade` field equals `UPGRADES[button]`.
  - `test_hotkeys`: a first-wins map built from slots 1-14 in slot order (the letter after `&` in the button's
    `TextLabel` text, lower-case; the first button keeps a letter) gives exactly:
    - Tao page 1: `n` → `Nuke_Command_ConstructChinaNuclearResearchPlant`;
    - Tao page 2: `k` → `Nuke_Command_ConstructChinaBunker`, `t` → `Nuke_Command_ConstructChinaSpeakerTower`,
      `l` → `Command_ConstructChinaListeningPostTower`;
    - plain China page 1: `l` → `Command_ConstructChinaListeningPostTower`;
    - plain China page 2: `k` → `Command_ConstructChinaBunker`, `n` → `Command_ConstructChinaMineDispenser`,
      `l` → `Command_ConstructChinaListeningPostTower`;
    - `v` is in neither page-1 map.

- [ ] **Step 2: Run the tests and see them fail**

  Run: `python -I -m unittest discover -s tests -t . -p "test_dozer_tidy.py"`
  Expected: ERROR, `ModuleNotFoundError: No module named 'tools.dozer_tidy'`

- [ ] **Step 3: Implement `tools/dozer_tidy.py`**

  - `tidy` finds each block the way `heavy_weapons_plant.dozer_slot` does: the header by `_code(line).split() ==
    ["CommandSet", name]`, and the `End` in any case.
    - Every line between the header and `End` must match `^\s*(\d+)\s*=\s*(\S+)\s*$` on its code part, with nothing
      after a comment marker; otherwise raise `TidyMismatch`.
    - Compare those slots with `CHAOS_BEFORE`, then replace those lines with the `LAYOUTS` lines in slot order.
  - `check_chaos` checks:
    - each switch button's `Upgrade` (via `cn._fields`);
    - that each `PAGES` dozer object has a `CommandSetUpgrade` module whose `TriggeredBy` is the Fake upgrade and
      whose `CommandSet` is page 2, and one with the Real upgrade and page 1 (read the object's lines in order and
      pair each module's fields);
    - the reach rule (as in `test_computer_reach`);
    - that every `LAYOUTS` button exists.
  - A module docstring says why the tidy exists, with the spec path.

- [ ] **Step 4: Run the tests and see them pass**

  Run: `python -I -m unittest discover -s tests -t . -p "test_dozer_tidy.py"`
  Expected: `OK`

- [ ] **Step 5: Commit**

  ```powershell
  git add tools/dozer_tidy.py tests/test_dozer_tidy.py
  git commit -m "Dozer menu tidy: Tao + plain China lists like Kwai's (tables, text rewrite, Chaos checks)"
  ```

### Task 2: the plant add-on carries the tidy

**Files:**
- Modify: `tools/heavy_weapons_plant.py` (`command_set_ini`, around line 268; its docstring; the module docstring's
  paragraph on what CommandSet.ini carries)
- Modify: `build_heavy_weapons_plant.py` (the module docstring's CommandSet.ini sentence)
- Test: `tests/test_heavy_weapons_plant.py` (`test_command_set_diff`, `test_other_sets_unchanged`)

**Interfaces:**
- Consumes: `dozer_tidy.tidy(text) -> str`, `dozer_tidy.check_chaos(chaos)`, `dozer_tidy.LAYOUTS`
- Produces: `heavy_weapons_plant.command_set_ini(chaos, crazy=None)` returns Chaos's text, tidied, then with the plant
  slot, then the plant's lists, as before

- [ ] **Step 1: Change the two tests so they fail**
  - `test_command_set_diff`: compare `new[:cut - 1]` with `dozer_tidy.tidy(self.chaos_sets).splitlines()` instead of
    `self.chaos_sets`. The `+`/`-` diff stays exactly `["+  12  = PRIV_Command_ConstructHeavyWeaponsPlant"]`.
  - `test_other_sets_unchanged`: skip names in `{n.lower() for n in dozer_tidy.LAYOUTS}` as well as Kwai's dozer
    list. Add `test_tidied_sets`: those four in `self.ours["CommandSet"]` have slots equal to `LAYOUTS`.

- [ ] **Step 2: Run them and see them fail**

  Run: `python -I -m unittest discover -s tests -t . -p "test_heavy_weapons_plant.py"`
  Expected: FAIL in `test_command_set_diff` (the diff also shows the old Tao/China lines) and in `test_tidied_sets`.

- [ ] **Step 3: Implement**

  In `command_set_ini`, call `dozer_tidy.check_chaos(chaos)`, then
  `dozer_slot(dozer_tidy.tidy(_raw(chaos, COMMAND_SET_INI)))`. Update both docstrings: CommandSet.ini now also carries
  Tao's and plain China's tidy menus, and with the add-on off Chaos's order comes back.

- [ ] **Step 4: Run the plant, Cameo Names and Tooltip Marks tests**

  ```powershell
  python -I -m unittest discover -s tests -t . -p "test_heavy_weapons_plant.py"
  python -I -m unittest discover -s tests -t . -p "test_dozer_tidy.py"
  python -I -m unittest discover -s tests -t . -p "test_cameo_names.py"
  python -I -m unittest discover -s tests -t . -p "test_tooltip_marks.py"
  ```
  Expected: all `OK` (Cameo Names reads the plant's lists, but its set of used buttons does not change).

- [ ] **Step 5: Commit**

  ```powershell
  git add tools/heavy_weapons_plant.py build_heavy_weapons_plant.py tests/test_heavy_weapons_plant.py
  git commit -m "Heavy Weapons Plant: its CommandSet.ini carries the tidy Tao / plain China dozer menus"
  ```

### Task 3: build, prove Cameo Names unchanged, docs, skill note, full suite

**Files:**
- Modify: `docs/heavy-weapons-plant-install.md` (a new `## Tidy dozer menus: Tao and plain China (2026-12-19)`
  section after "Crazy super tanks"; checklist rows 14-17; a Results line)
- Modify: `README.md` (line 26 row and the "Chaos Heavy Weapons Plant" section near line 92: one sentence each)
- Modify: `.claude\skills\cnc-generals-modding\references\engine-facts.md`, section 2. This is the skill's own
  private repo, and it lives in the main checkout only: edit it from there, then fetch, commit and push in that repo.

- [ ] **Step 1: Build the plant and the three Cameo Names looks into a scratch folder, and byte-compare**

  ```powershell
  python -I build_heavy_weapons_plant.py --out "$env:TEMP\dozer-tidy\!!ChaosHeavyWeaponsPlant.gib"
  python -I build_cameo_names.py --style classic --out "$env:TEMP\dozer-tidy\classic.gib"   # and modern, tactical
  ```
  Check each script's `--help` for the exact out-path flag first. Then build the same four archives a second time,
  into `$env:TEMP\dozer-tidy\before\`, from a scratch script (in the scratchpad, not the repo). That script sets
  `dozer_tidy.tidy = lambda t: t` and `dozer_tidy.check_chaos = lambda c: None` before calling each build script's
  `build` function, so the tidy is the only difference. Expected:
  - every Cameo Names look's sha256 equals its "before" build;
  - the plant differs from its "before" build only in `Data\INI\CommandSet.ini`. Compare entry by entry with
    `tools.bigfile.read_entries` / `read_file`.

  If a Cameo Names look differs, stop and report which entries differ, before going on.

- [ ] **Step 2: Write the docs**
  - The install-doc section says what changed (the two figures' content as a short table: page 1 buildings / page 2
    defenses per general), why it lives in this add-on, the computer-reach line (Tao: Nuke Site only) and the
    hotkey table. Copy these from the spec.
  - Side effect: a map whose own `map.ini` sets these dozers' lists shows that map's lists instead (Vanguard's
    "Battle for Arthandir - Mission 4" mentions `Nuke_ChinaDozerCommandSet` / `Nuke_ChinaVehicleDozer`: read it and
    say what it does).
  - Checklist rows:
    - 14: skirmish as Tao: page 1 only buildings, the "Chinese Base Defenses" button flips, page 2 only defenses,
      "Chinese Structures" flips back, every building places;
    - 15: the same as plain China, plus a Listening Post on both pages;
    - 16: hotkeys: Tao N builds Research Plant, plain China L on page 1 builds Listening Post;
    - 17: skirmish against computer Tao and computer plain China: they still build bunkers, gattlings and speaker
      towers (and plain China a Listening Post).
  - The Results line: built, sizes and sha256 values, not installed.

- [ ] **Step 3: Write the skill note** (engine-facts.md section 2, two bullets)
  - The computer's dozer builds only what its current CommandSet holds (`BuildAssistant::isPossibleToMakeUnit`, all
    18 slots; `AISkirmishPlayer` via `canMakeUnit`; `buildObjectNow`). So page 1 slots 15-18 are the computer's
    hidden list. Moving a building off page 1 takes it from the computer.
  - Two buttons on one page with the same `&` letter: the first in slot order keeps the key
    (`HotKeyManager::addHotKey`); hidden slots have no hotkey.

  Then, in the skill repo: `git fetch`, then commit and push (noreply identity, the attribution lines).

- [ ] **Step 4: Run the full suite in the background**

  ```powershell
  python -I -m unittest discover -s tests -t . *> "$env:TEMP\dozer-tidy\suite.txt"
  ```
  Expected: the last lines read `OK` (or the known `test_real_layout` failure from the Starting Base test add-on,
  if it is still installed; name it in the report).

- [ ] **Step 5: Commit**

  ```powershell
  git add docs/heavy-weapons-plant-install.md README.md
  git commit -m "Dozer menu tidy: install doc section, checklist 14-17, README"
  ```

## After the plan (not tasks: they wait for the user)

- **One fresh reviewer for the whole branch** (native execution). Fix each finding with a test that fails first.
- **Merge** on "do as usual", after `hwp-every-general` has landed. Then move that branch's Tao and plain China
  plant rows to `Nuke_ChinaDozerCommandSet` 12 and `ChinaDozerCommandSet` 12 (no `replaces`), with their tests
  (spec, "Integration").
- **Install** on "install bro", in both places:
  - GenLauncher: the plant archive, after backing up the installed one to `dist\backup\<date>-before-dozer-tidy\`;
  - Vanguard: swap its plant archive in place. Find which `V0xx` it is by matching sha256 with the installed plant.
    Don't run a full `build_vanguard_chaos.py` refresh.
  - Then the user tests checks 14-17.

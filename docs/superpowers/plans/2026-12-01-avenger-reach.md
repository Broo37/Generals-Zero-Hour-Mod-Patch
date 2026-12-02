# Chaos Avenger Reach Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A separate add-on `dist\!!ChaosAvengerReach.gib` that gives every Avenger's two anti-missile lasers reach
180 (was 100) and draws its circle 360 wide (was 196).

**Architecture:** A pure tool (`tools/avenger_reach.py`) changes four numbers in Chaos's `Data\INI\Weapon.ini` and
`Data\INI\Object\System.ini` text and checks the Avengers' scan range; a build script reads each file from the Chaos
archive the game reads it from and writes both full copies into one archive, named `!!...` so it wins over Chaos.

**Tech Stack:** Python 3 stdlib, `unittest`, the repo's `tools/bigfile.py`.

**Spec:** `docs/superpowers/specs/2026-12-01-avenger-reach-design.md`

## Global Constraints

- Search with `rg` or the Grep tool only; never `grep`, `egrep`, `fgrep`, `git grep` (repeat this in any subagent prompt).
- Chaos's and the game's archives are only read, never written. `dist\` is never committed.
- Every byte of both files outside the four numbers stays Chaos's (line endings, spacing, comments, encoding latin-1).
- Values: `AvengerPointDefenseLaserOne` and `AvengerPointDefenseLaserTwo` `AttackRange` `100.0` -> `180.0`;
  `AvengerPointDefenseLaserDecal` `ShadowSizeX` and `ShadowSizeY` `196` -> `360`.
- A change that finds no line, more than one line, or another old value stops the build before anything is written.
- No commits unless the user asks. Run Python as `python -I`.

## Review Focus

1. A Chaos update changes one of the four old values: the build stops and names the block, field and value found (Task 1).
2. Chaos's line ends in CRLF or the line carries a trailing comment or spaces: kept exactly (Task 1).
3. A neighbouring block with the same field (`AvengerAirLaserOne AttackRange`) or a longer name starting the same
   (`AvengerPointDefenseLaserOneX`) is not touched (Task 1).
4. A Chaos patch archive that sorts earlier (`!0Shwpatch.gib`) starts carrying `Weapon.ini`: the build reads that
   copy, the one the game keeps (Task 2).
5. A new Chaos object uses the lasers with `ScanRange` 180 or less: the build stops (Task 1, Task 2).

---

### Task 1: The four changes and the scan check (`tools/avenger_reach.py`)

**Files:**
- Create: `tools/avenger_reach.py`
- Test: `tests/test_avenger_reach.py`

**Interfaces:**
- Produces:
  - `WEAPON_INI = "Data\\INI\\Weapon.ini"`, `SYSTEM_INI = "Data\\INI\\Object\\System.ini"`, `REACH = 180.0`.
  - `CHANGES`: tuple of `(path, kind, name, field, old, new)`, the four rows from Global Constraints
    (`old`/`new` as text: `"100.0"`/`"180.0"`, `"196"`/`"360"`).
  - `set_field(text: str, kind: str, name: str, field: str, old: str, new: str) -> str`: the block runs from the
    header line `<kind> <name>` (case-insensitive, whole name) to the next top-level header line; inside it exactly
    one `field = value` line whose first value token equals `old` as a number; only that token is replaced by `new`.
    Raises `ValueError` naming kind, name and field when the block is missing, the field is missing or repeated, or
    the value differs (message includes the value found).
  - `patch_files(raw: dict[str, bytes]) -> dict[str, bytes]`: applies every row of `CHANGES` to `raw[path]`
    (latin-1), returns the changed files under the same keys.
  - `scan_problems(object_texts: list[str]) -> list[str]`: for every `Behavior = PointDefenseLaserUpdate` module whose
    `WeaponTemplate` is one of the two lasers, `"<object>: ScanRange <value>"` if `ScanRange` is missing or not above
    `REACH`; also `"no object uses the Avenger lasers"` when none is found.

- [ ] **Step 1: Write the failing tests** (fake INI text):
  - `test_attack_range_changed_spacing_kept`: `"Weapon AvengerPointDefenseLaserOne\n  AttackRange         = 100.0 \nEnd\n"`
    -> same text with `180.0`, nothing else different.
  - `test_comment_and_crlf_kept`: `"Object AvengerPointDefenseLaserDecal\r\n  ShadowSizeX = 196 ;x\r\nEnd\r\n"` -> `360`, `;x` and `\r\n` kept.
  - `test_neighbours_untouched`: text holding `Weapon AvengerAirLaserOne` and `Weapon AvengerPointDefenseLaserOneX`, each
    with `AttackRange = 100.0`, around the real block: only the real block changes.
  - `test_missing_block_or_field_raises`, `test_repeated_field_raises`, `test_other_old_value_raises`
    (`AttackRange = 120.0`: message contains `120`).
  - `test_scan_problems`: an object whose module has `ScanRange = 200.0` gives `[]`; `150.0` gives one entry naming
    the object; text with no such module gives the "no object" entry.
  - On Chaos (`@unittest.skipUnless(HAVE_CHAOS_INI, ...)`, `tests.paths.CHAOS_INI_GIB`):
    `test_chaos_four_lines_changed`: `patch_files` on the archive's two files: each output has the same length as
    Chaos's, and exactly 2 lines differ in each, holding the new values; `test_chaos_scan_ranges`: every
    `Data\INI\Object\*.ini` text of the archive gives `scan_problems(...) == []`, and the module count is 6 (3 Avengers x 2).
- [ ] **Step 2: Run them to see them fail.** `python -I -m unittest tests.test_avenger_reach -v` -> errors, no module.
- [ ] **Step 3: Implement** the interfaces above in `tools/avenger_reach.py` (regex on lines; keep each line's
  own ending by working on `text.splitlines(keepends=True)`).
- [ ] **Step 4: Run them to see them pass.** Same command -> all OK.

### Task 2: Build script (`build_avenger_reach.py`)

**Files:**
- Create: `build_avenger_reach.py`
- Modify: `tools/tooltip_marks.py` (`source_archive` gains `name=STR_NAME`; callers unchanged)
- Test: `tests/test_avenger_reach.py`, `tests/test_tooltip_marks.py` (still green)

**Interfaces:**
- Consumes: `avenger_reach.CHANGES`, `patch_files`, `scan_problems`; `bigfile.read_entries/read_file/write_big`.
- Produces: `tooltip_marks.source_archive(chaos_dir, name=STR_NAME) -> path` (first `.gib` in lower-case name
  order holding `name`); `build(chaos_dir: str, out_path: str) -> dict[str, str]` (file -> source archive basename),
  raising before writing when a change fails or `scan_problems` is not empty (objects read from every
  `Data\INI\Object\...ini` in the archive holding `SYSTEM_INI`); `DEFAULT_OUT = dist\!!ChaosAvengerReach.gib`;
  `main()` with `--chaos` and `--out`, printing each source and the output path.

- [ ] **Step 1: Write the failing tests:**
  - `test_build_writes_both_files`: a temp Chaos folder with one fake `!Shw_ini.gib` (both files + one Avenger
    object with ScanRange 200) -> the output archive holds exactly `Data\INI\Weapon.ini` and
    `Data\INI\Object\System.ini`, equal to `patch_files` of the inputs.
  - `test_earlier_archive_wins`: add `!0Shwpatch.gib` with its own `Weapon.ini` -> that copy is the one patched.
  - `test_failure_writes_nothing`: fake `Weapon.ini` with `AttackRange = 120.0` -> `ValueError`, no output file.
  - `test_low_scan_range_writes_nothing`: ScanRange 150 -> `ValueError`, no output file.
- [ ] **Step 2: Run to see them fail.** `python -I -m unittest tests.test_avenger_reach -v`.
- [ ] **Step 3: Implement** `source_archive(..., name=...)` and `build_avenger_reach.py` (header docstring like
  `build_tooltip_marks.py`: usage, "Chaos's archives are only read", "rebuild after a Chaos update").
- [ ] **Step 4: Run** `python -I -m unittest discover -s tests -t .` -> all OK (the existing suite included).
- [ ] **Step 5: Build** `python -I build_avenger_reach.py` -> prints `Weapon.ini` and `System.ini` from `!Shw_ini.gib`
  and writes `dist\!!ChaosAvengerReach.gib`; note its size and sha256.

### Task 3: Install doc and README

**Files:**
- Create: `docs/avenger-reach-install.md`
- Modify: `README.md` (add-on table row; multiplayer note: Avenger Reach changes game files, so everyone needs it)

- [ ] **Step 1: Write the doc** in the Tooltip Marks layout: what it does (the four numbers table), why full file
  copies, rebuild commands, install (close GenLauncher and game; copy to
  `<game>\GLM\Shockwave Chaos Mod\Addons\Chaos Avenger Reach\1\`; back up `GenLauncherCfg.yaml` and add an item copied
  from "Chaos Tooltip Marks" with both `Name:` lines `Chaos Avenger Reach`; tick it in GenLauncher), undo, and the
  in-game checklist: 1 circle under an Avenger about twice as wide as before; 2 lasers fire at a missile about 180 away
  (Nurgle or Tomahawk); 3 Laser General's and Superweapon General's Avengers the same; 4 the Avenger's anti-air laser
  and tooltip Range 290 unchanged; 5 off in GenLauncher = old circle and reach; 6 online with a player without it:
  turn it off (mismatch). Empty `## Results`.
- [ ] **Step 2: Check** the README row renders in the table and the doc links resolve (`rg -n "avenger-reach" README.md docs`).

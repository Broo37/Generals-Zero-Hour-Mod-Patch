# Tooltip Damage (Cameo Names) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build tooltips of all three Cameo Names looks show the numbers on two lines,
`HP · Range · Dmg <per shot> [<per second>/s]` and `Speed · Build`.

**Architecture:** `tools/cameo_names.py` gets a `damage()` rule next to the existing number rules and a two-line
`numbers_lines()` that replaces `numbers_line()`; `tip_text()` appends the lines. The build scripts are unchanged;
the three looks are rebuilt.

**Tech Stack:** Python 3 stdlib, Pillow (existing), `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-01-tooltip-damage-design.md` (extends
`docs/superpowers/specs/2026-11-29-cameo-names-tooltip-numbers-attack-badge-design.md`).

## Global Constraints

- Search with `rg` or the Grep tool only; never `grep`, `egrep`, `fgrep`, `git grep` (repeat this in any subagent prompt).
- Damage field text: `Dmg <shot> [<per second>/s]`, or `Dmg <shot>` without per second. Fields joined by `DOT`
  (`" \xb7 "`). Line 1 order `HP`, `Range`, `Dmg`; line 2 `Speed`, `Build`. Empty lines are left out.
- Per shot: `PrimaryDamage`, whole number; one decimal when under 10 and not whole (`2.5`).
- Per second: delays in frames = ceil(float32(ms) x float32(30/1000)) as the engine (INI.cpp
  `parseDurationUnsignedInt`), at least 1 frame per shot; cycle = shot frames if `ClipSize` <= 0, else
  (ClipSize - 1) x shot frames + max(1, reload frames); value = damage x shots per cycle x 30 / cycle, rounded half up.
  `DelayBetweenShots = Min:a Max:b` -> mean of the two frame counts.
- No per second when `AutoReloadsClip` is `NO` or `RETURN_TO_BASE`, or Chaos's own time for one cycle is 0 (delay 0
  without a clip; (ClipSize - 1) x delay + reload = 0 with one).
- No `Dmg` when the weapon's `PrimaryDamage` >= 10000, or when it is under 1 and the built-in turret
  (`PayloadTemplateName`) has no weapon of 1 or more. Stubs (`BuildVariations`): only when all variations agree.
- Chaos's archives are only read. `dist\` is never committed. No commits unless the user asks. Run Python as `python -I`.

## Review Focus

1. A weapon with `DelayBetweenShots` missing (engine default 0) and no clip: per shot only, never a division by zero (Task 1).
2. Damage written with a trailing comment or as an integer (`PrimaryDamage = 60 ; x`): read as 60 (Task 1).
3. A turret whose own `PrimaryDamage` is also a stand-in: no `Dmg`, no loop between objects (Task 1).
4. A tooltip whose Chaos text ends without an indented last line: both lines start at column 0 (Task 2).
5. Every `CCN_TIP` text still under the engine's string limit and without a `"` (Task 2, existing Chaos test).

---

### Task 1: The damage rule (`damage()` and `numbers()`)

**Files:**
- Modify: `tools/cameo_names.py` (after `_unit_numbers`, around line 743; `numbers()` around 754)
- Test: `tests/test_cameo_names.py` (new `DamageTests` class; new fake weapons/objects passed as `extra` to `_fake_units`)

**Interfaces:**
- Produces: `damage(chaos, obj) -> str | None` for one non-stub object, e.g. `"80 [70/s]"`, `"100"`, `None`;
  `numbers(chaos, obj)` gains key `"Dmg"` (same stub rule as HP/Range/Speed), order HP, Range, Dmg, Speed, Build.

- [ ] **Step 1: Write the failing tests** with fake weapons (fields as named) on objects whose default WeaponSet fires them:
  - `Cannon` 60, delay 2000 -> `"60 [30/s]"`; `Burst` 80, delay 300, clip 2, reload 2000 -> `"80 [70/s]"`;
    `Rifle` 6, delay 85, clip 4, reload 700 -> `"6 [24/s]"`; `Mg` 5, delay 110 -> `"5 [38/s]"`;
    `Fast` 30, delay 100 -> `"30 [300/s]"` (float32 frames: 3, not 4); `Small` 2.5, delay 1000 -> `"2.5 [3/s]"`;
    `Spread` 10, `DelayBetweenShots = Min:100 Max:200` -> `"10 [67/s]"`; `NoDelay` 12, no delay line -> `"12"`; `Tick` 12, delay 1 -> `"12 [360/s]"`;
    `Commented` `PrimaryDamage = 60 ; x`, delay 2000 -> `"60 [30/s]"`.
  - `Jet` 100, clip 4, `AutoReloadsClip = RETURN_TO_BASE` -> `"100"`; `Once` 40, `AutoReloadsClip = No` -> `"40"`;
    `Blast` 300, clip 1, no delay, no reload -> `"300"`; `Kill` 20000 -> `None`.
  - Stand-in: an object firing `Flak` (0.0001) with `Behavior = OverlordContain` `PayloadTemplateName = CannonTurret`
    (an object firing `Cannon`) -> `"60 [30/s]"`; the same with a turret firing `Flak` -> `None`; `Tank` (fires `Gun`,
    no PrimaryDamage) -> `None`.
  - `numbers()`: a stub whose two variations fire `Cannon` has `"Dmg": "60 [30/s]"`; one firing `Cannon` and one
    `Burst` has no `"Dmg"`; key order `["HP", "Range", "Dmg", "Speed", "Build"]` where all are present.
- [ ] **Step 2: Run to see them fail.** `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k Damage`
  -> errors: `damage` not defined.
- [ ] **Step 3: Implement** `damage()` (reuse `now_set`, `hits`, `SLOTS`, `contains`, `_first`, `_number`; float32 via
  `struct`) and add `"Dmg"` to `_unit_numbers` / `numbers()`.
- [ ] **Step 4: Run to see them pass**, then the whole file:
  `python -I -m unittest discover -s tests -t . -p test_cameo_names.py` -> the old line tests still pass (they
  change in Task 2; fake `Gun` has no damage, so their lines are unchanged here).

### Task 2: Two lines in the tooltip

**Files:**
- Modify: `tools/cameo_names.py` (`numbers_line` -> `numbers_lines`, `tip_text`, `tooltip_texts`)
- Test: `tests/test_cameo_names.py` (`NumbersTests`, `test_tip_text_indents_like_the_last_line`, `tooltip_texts`
  test, the Chaos tests at ~1018 and ~1484)

**Interfaces:**
- Consumes: `numbers()` with `"Dmg"` (Task 1).
- Produces: `numbers_lines(chaos, obj) -> list[str]` (0 to 2 lines: `DOT`-joined `HP/Range/Dmg`, then
  `Speed/Build`, empty ones dropped); `tip_text(text: str, lines: list[str]) -> str` (each line after `\\n`, indented
  like the text's last line); `numbers_line` removed (no other callers: `rg -n numbers_line` shows only these).

- [ ] **Step 1: Change the tests first** to the two-line form:
  - Fake: `Tank` -> `["HP 1100 \xb7 Range 175", "Speed 20 \xb7 Build 20s"]`; `Spotter` -> `["HP 300 \xb7 Range 290",
    "Build 10s"]`; `MixStub` -> `["Build 12s"]`; `Odd` -> `["Build 30s"]`; an object with a `Cannon` WeaponSet, HP,
    locomotor and build time -> `["HP 400 \xb7 Range <its range> \xb7 Dmg 60 [30/s]", "Speed 30 \xb7 Build 10s"]`.
  - `tip_text("Tank.\\n - WEAK vs. Y", ["HP 1", "Speed 2"])` -> `"Tank.\\n - WEAK vs. Y\\n HP 1\\n Speed 2"`;
    `tip_text("Tank.", ["HP 1"])` -> `"Tank.\\nHP 1"`.
  - Chaos v49 (`numbers_lines`): Overlord `["HP 1100 \xb7 Range 175 \xb7 Dmg 80 [70/s]", "Speed 20 \xb7 Build 20s"]`;
    Avenger `["HP 300 \xb7 Range 290 \xb7 Dmg 30 [75/s]", "Speed 40 \xb7 Build 10s"]`; Airfield `["HP 1500", "Build 30s"]`;
    Air Force Airfield `["HP 2500", "Build 30s"]`; Ambulance (`AmericaVehicleMedic`) `["HP 240", "Speed 60 \xb7 Build 10s"]`;
    and line 1 ends with: Crusader `Dmg 60 [30/s]`, Gattling Tank `Dmg 15 [38/s]`, Ranger `Dmg 6 [24/s]`, Rebel
    `Dmg 5 [38/s]`, Hand of Nurgle `Dmg 150 [10/s]`, Tomahawk `Dmg 150 [23/s]`, Raptor `Dmg 100`; Terrorist and Battle
    Dozer (`AmericaVehicleBattleDozer`) have no `Dmg`.
  - The tooltip test at ~1484 reads the last two lines of each `CCN_TIP` text.
- [ ] **Step 2: Run to see them fail.** `python -I -m unittest discover -s tests -t . -p test_cameo_names.py` ->
  failures in the changed tests only.
- [ ] **Step 3: Implement** `numbers_lines`, the list form of `tip_text`, and `tooltip_texts` using them.
- [ ] **Step 4: Run** the whole suite `python -I -m unittest discover -s tests -t .` -> all OK.

### Task 3: Rebuild, docs

**Files:**
- Modify: `docs/cameo-names-install.md` (example at ~65, checklist row 23, new row for damage, Results),
  `README.md` (Cameo Names row: "HP, Range, Damage, Speed, Build time")

- [ ] **Step 1: Rebuild** the three looks: `python -I build_cameo_names.py`, `--style classic`, `--style tactical`;
  keep the old builds as `dist\backup\*.2026-12-01-before-damage.gib` first. Note sizes and sha256.
- [ ] **Step 2: Docs:** the example becomes the two-line form; row 23 expects Overlord's two lines; new row: Hand of
  Nurgle `Dmg 150 [10/s]`, Raptor `Dmg 100` (no per second), Terrorist no `Dmg`.
- [ ] **Step 3: Install** only on the user's go (UAC; close GenLauncher and the game; copy the three gibs into their
  `Addons\Chaos Cameo Names*\1\` folders; hashes must match).

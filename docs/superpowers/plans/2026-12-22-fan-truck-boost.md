# Fan Truck boost Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The plant's Fan Truck pushes 3x harder (ShockWaveAmount 10 -> 30), reaches and sees 300 (was 140 / 150),
and its wind no longer throws the player's own units.

**Architecture:** One new step in `tools/crazy_mod.py`, `boost_fan_truck(blocks)`, changes six lines in three copied
Crazy blocks, checking each old value (CrazyMismatch otherwise). `heavy_weapons_plant.crazy_blocks` calls it after
`toughen`. The three "against the build before" tests learn to expect it. Cameo Names is rebuilt (its tooltip
reads the plant's range).

**Tech Stack:** Python 3, unittest, the repo's BIG/INI tools; Crazy Mod source in `D:\PROJECTFILE\Project_AI\cnc-generals\sources\crazy-mod`.

**Spec:** `docs/superpowers/specs/2026-12-22-fan-truck-boost-design.md`. The user changed the range 200 -> 300 on
2026-12-22 ("push range to 300 bro"), so VisionRange is 300 too (the spec's rule: it sees as far as it shoots, like
the Crazy tanks' 290 / 290).

## Global Constraints

- Values (exact strings): `ShockWaveAmount` `10.0` -> `30.0` in `Weapon FanTruckGun` and
  `Weapon FanTruckMissileAmbientDamage`; `AttackRange` `140.0` -> `300.0` in `FanTruckGun` only (the ambient
  weapon's `AttackRange = 15.0` stays); `VisionRange` `150` -> `300` in `Object AmericaVehicleFanTruck`;
  `RadiusDamageAffects` {ALLIES, ENEMIES, NEUTRALS} (any order) -> `ENEMIES NEUTRALS` in both weapons.
- Spacing, comments and line ends of changed lines are kept; no other line changes; line counts stay.
- Search with `rg` / the Grep tool only, never grep. Worktree stays `.claude\worktrees\hwp-missile`.
- Commit with the repo-local noreply identity and the session's attribution lines. No merge, no push.

## Review Focus

1. A Crazy update that changes one of the six old values or adds a second such line: the build stops, nothing written.
2. The direct target is always hit (Weapon.cpp ignores the affects list for the primary victim): force-firing on your
   own unit still throws it; expected and documented, not a bug. (Final review: wrong premise. The gun's hit and the
   wind are fired at positions, so there is no primary victim and your own units never fly.)
3. The ambient weapon's own `AttackRange = 15.0` must not become 300 (it would fire at things 300 away from the
   invisible missile).
4. Cameo Names' Fan Truck tooltip must read "Range 300" after its rebuild; a stale Cameo Names install would still say 140.
5. The three before-build comparisons must still prove that nothing but these six lines changed in PRIVCrazyTanks.ini.

---

### Task 1: `boost_fan_truck` and its place in the build

**Files:**
- Modify: `tools/crazy_mod.py` (after `unhero`)
- Modify: `tools/heavy_weapons_plant.py` (`crazy_blocks`, after `toughen`)
- Test: `tests/test_crazy_mod.py` (new `FanTruckBoostTest`), `tests/test_hwp_every_general.py`,
  `tests/test_hwp_missile.py`, `tests/test_hwp_parked.py`

**Interfaces:**
- Produces: `crazy_mod.FAN_TRUCK = "AmericaVehicleFanTruck"`, `crazy_mod.FAN_WEAPONS = ("FanTruckGun",
  "FanTruckMissileAmbientDamage")`, `crazy_mod.boost_fan_truck(blocks) -> list[Block]` (same order, same length),
  and a test helper `tests.test_hwp_missile._fan_boosted(text) -> str` (the Object file text with each block
  boost_fan_truck changes swapped for its boosted text).

- [ ] **Step 1: Write the failing tests** in `tests/test_crazy_mod.py`, class `FanTruckBoostTest`
  (`old = cm.closure(cm.Crazy(CRAZY_DIR), chaos(), roots=(cm.FAN_TRUCK,))`, `new = cm.boost_fan_truck(old)`):
  - `test_push_30`: both FAN_WEAPONS have one code line `ShockWaveAmount = 30.0`.
  - `test_range_and_vision_300`: FanTruckGun `AttackRange = 300.0`; the ambient weapon still `AttackRange = 15.0`;
    the truck `VisionRange = 300`.
  - `test_only_enemies_and_neutrals`: both weapons' `RadiusDamageAffects` words == `["ENEMIES", "NEUTRALS"]`.
  - `test_nothing_else_changes`: equal line counts; exactly 6 changed lines, each old one matching
    `ShockWaveAmount|AttackRange|VisionRange|RadiusDamageAffects`; the ShockWaveAmount lines keep their
    `; represents the shockwave amount` comment.
  - `test_wrong_old_value_stops`: CrazyMismatch for each of: FanTruckGun `ShockWaveAmount = 10.0` -> `12.0`;
    truck `VisionRange = 150` -> `160`; ambient affects without ALLIES; a second `ShockWaveAmount` line in
    FanTruckGun; the truck block left out.
- [ ] **Step 2: Run** `python -I -m unittest discover -s tests -t . -p "test_crazy_mod.py"`.
  Expected: FAIL (`boost_fan_truck` / `FAN_TRUCK` not defined).
- [ ] **Step 3: Implement** `boost_fan_truck` with `_set_field` for the single-word values and a new
  `_set_words(block, field, old_words, new)` (CrazyMismatch unless exactly one `field =` code line and its words
  as a set equal `old_words`; keeps the prefix spacing and comment). CrazyMismatch when a named block is missing.
- [ ] **Step 4: Run** the same command. Expected: PASS.
- [ ] **Step 5: Write the failing build tests:**
  - `tests/test_hwp_every_general.py`, in the class reading the built Object file: `test_fan_truck_boosted`
    (parsed INI: fantruckgun ShockWaveAmount `30.0`, AttackRange `300.0`, RadiusDamageAffects `ENEMIES NEUTRALS`;
    ambient ShockWaveAmount `30.0`, AttackRange `15.0`; truck VisionRange `300`).
  - The baseline comparison there (old blocks equal new, but the Gattlinglord's two lines) expects the three Fan
    Truck blocks as `boost_fan_truck` gives them from the baseline's blocks.
  - `tests/test_hwp_missile.py` and `tests/test_hwp_parked.py` `test_against_the_build_before`:
    `crazy_mod.OBJECT_INI` must equal `_fan_boosted(old text)` (and differ from the old bytes).
- [ ] **Step 6: Run** the three files one by one. Expected: test_fan_truck_boosted and the three comparisons FAIL
  (build still 10 / 140 / 150).
- [ ] **Step 7: Call** `crazy_mod.boost_fan_truck` in `heavy_weapons_plant.crazy_blocks` right after `toughen`;
  docstrings of both modules and `build_heavy_weapons_plant.py` name the boost.
- [ ] **Step 8: Run** `test_crazy_mod.py`, `test_hwp_every_general.py`, `test_hwp_missile.py`, `test_hwp_parked.py`,
  `test_heavy_weapons_plant.py` one by one. Expected: all OK.
- [ ] **Step 9: Commit** "Fan Truck boost: 3x push, range and vision 300, only enemies fly".

### Task 2: Build, docs, full suite

**Files:**
- Modify: `docs/heavy-weapons-plant-install.md` (new section "Fan Truck boost (2026-12-22)", checks 40-43, archive
  notes), `README.md` (plant row), `docs/superpowers/specs/2026-12-22-fan-truck-boost-design.md` (range 300 note)

- [ ] **Step 1: Build** `python -I build_heavy_weapons_plant.py`; then the three Cameo Names looks and Tooltip Marks
  with their build scripts. Expected: plant written; Cameo Names' `CCN_TIP:PRIV_Command_ConstructFanTruck` ends
  `Ground: Range 300`; Tooltip Marks compared with the installed one (install it only if it differs).
- [ ] **Step 2: Docs.** Checks: 40 the truck throws enemy tanks far (a Crusader / Paladin lifts); 41 your own units
  next to the target stay put; 42 it fires from about twice as far as before, and its tooltip says Range 300;
  43 aircraft and most soldiers still don't fly (Chaos rule).
- [ ] **Step 3: Full suite** file by file (`suite_by_file.ps1`). Expected: only the known `test_real_layout` fails.
- [ ] **Step 4: Commit** "Fan Truck boost: built, install doc + checks 40-43".

Then: one fresh Opus reviewer on the branch since `1aa267d~1`, one fix pass, and install on the user's word
(plant + Cameo Names 3 looks into GenLauncher, Vanguard V016 + V017, hash checks, load check).

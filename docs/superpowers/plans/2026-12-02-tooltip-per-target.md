# Cameo Names: tooltip numbers per target Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build tooltips end with a unit line `HP · Speed · Build`, then one line per target (`Ground:`, `Air:` or
`Ground + Air:`), each `Range · Dmg` for the gun that hits that target.

**Architecture:** All in `tools/cameo_names.py`. The damage rules (`damage()` and helpers) gain a target argument
(`AIR = 0`, `GROUND = 1`, the index into `hits()`); a new `_target()` gives `(range, dmg text)` for one object and one
target; `numbers()` returns flat keys per target; `numbers_lines()` builds the new layout. The badge (`can_hit`) and
`tooltip_texts()` keep their shape.

**Tech Stack:** Python 3 stdlib, unittest. Run Python as `python -I`.

**Spec:** `docs/superpowers/specs/2026-12-02-tooltip-per-target-design.md` (and the damage rules in
`docs/superpowers/specs/2026-12-01-tooltip-damage-design.md`).

## Global Constraints

- Separator ` · ` is Latin-1 0xB7 (`DOT`); crew count `×` is 0xD7 (`"\xd7"`); Generals.str is Latin-1.
- `TIP_LINE_MAX = 58`: a longer target line splits before `Dmg`.
- Order: top line, then Ground, then Air; Range before Dmg; label text exactly `Ground: `, `Air: `, `Ground + Air: `.
- Keep: last weapon field wins (`_weapon`/`_last`), float32 frame rounding (`_frames`), `PLACEHOLDER_DAMAGE = 1.0`,
  `KILL_DAMAGE = 10000`, never `[0/s]`, `PreAttackDelay` rules.
- `tools/cameo_names.py` stays CRLF (check `d.count(b'\r\n') == d.count(b'\n')`); tests file is LF. Edit with the Edit
  tool only.
- No commits in this run (the user commits); every "Commit" step below means: leave the change in the working tree.
- Chaos's own tooltip text is never changed.

## Rulings (measured with a prototype on Chaos v49 before planning)

1. **Crew fills per target:** a target the unit's own guns give no Dmg for takes the crew's Dmg for that target, with
   the crew's Range (members agree) — so the Angry Mob loses its stand-in's Range 100 (spec), and the Humvee gains
   `Air: Range 175 · Dmg 40 [40/s] ×2`, the Special Weapons General's Listening Outpost `Ground: Range 175 · Dmg 40
   [40/s] ×2` (both match their
   badge).
2. **Built-in turret for an uncovered target:** when the unit's own set has no gun for a target, its built-in turret's
   line for that target (turret's own rules, no crew, one level) is used. Changes only GLA E100 (`Air: Range 370 ·
   Dmg 13 [75/s]`, flak platform) and the Special Weapons Gattling Tank (`Air: Range 350 · Dmg 10 [25/s]`).
3. **Stubs agree field by field per target** (Ground Range, Ground Dmg, Air Range, Air Dmg each), like today's fields.
4. **Split of a long line:** `"<Label>: Range R"` then `"Dmg …"`; with no Range, `"<Label>:"` then `"Dmg …"`.
5. Stand-in's job per target: own gun hitting that target, shot payload, turret's gun for that target, aura hitting
   that target, order-only gun hitting that target. The old "gun for part of the targets" step is removed.

## Review Focus

1. Build stub whose variations disagree on only one target → the other target's line stays (test in Task 2).
2. A unit with a Range but no Dmg for one target and a full line for the other → both lines, no merge (Task 2).
3. A crew whose members hit different targets (one kind air only) → per-target counts differ (Task 1).
4. Suicide unit whose blast weapon hits ground only → blast under Ground only (Task 1).
5. A damage-1 gun that creates objects but whose crew/turret could replace it → replacement wins (Task 1).

---

### Task 1: Damage per target

**Files:**
- Modify: `tools/cameo_names.py` (from `_attack_weapon` to `_dmg_text`, ~777-1003)
- Test: `tests/test_cameo_names.py` (`DamageTests`, `DAMAGE_WEAPONS`, `SECOND_ROUND_INI`)

**Interfaces:**
- Produces: `AIR, GROUND = 0, 1`; `TARGETS = (("Ground", GROUND), ("Air", AIR))`;
  `_gun(chaos, obj, t) -> str | None` (first real attack of `now_set` hitting `t`);
  `_creates_objects(chaos, weapon) -> bool` (`FireOCL` or `ProjectileDetonationOCL` set);
  `_aura(chaos, obj, t)`; `_stand_in_job(chaos, obj, stand_in, t)`;
  `_target(chaos, obj, t, crew=True, turret=True) -> (float | None, str | None)` (range, dmg text);
  `_crew_target(chaos, obj, t) -> (float | None, str | None)` (replaces `_crew_damage`);
  `damage(chaos, obj, t, crew=True) -> str | None` = `_target(...)[1]`.
  `_attack_weapon` is removed once unused (check with rg).

- [ ] **Step 1: Write failing tests.** `DamageTests.dmg(obj, t=cn.GROUND)` calls `cn.damage(self.chaos, obj, t)`;
  every existing assertion keeps its value (they are ground guns). Change `test_gun_for_part_of_the_targets_comes_last`
  to `test_each_target_has_its_own_gun`: `dmg("DummyAirGun")` is None, `dmg("DummyAirGun", cn.AIR) == "8 [120/s]"`;
  `dmg("AirGunCarrier") == "60 [30/s]"` (turret's ground gun), `dmg("AirGunCarrier", cn.AIR) == "8 [120/s]"`.
  New tests:
  - `test_air_gun_beside_a_ground_gun`: `_two_guns("GroundAndAir", "Cannon", "AirBurst")` → ground `"60 [30/s]"`,
    air `"8 [120/s]"`; `cn._target(chaos, "GroundAndAir", cn.AIR)[0]` is None (AirBurst has no AttackRange) and
    ground range 150.0.
  - `test_turret_covers_a_target_the_unit_does_not`: `_armed("TurretAir", "Cannon", _turret("AirTurret"))` with
    `_armed("AirTurret", "AirBurst")` → air `"8 [120/s]"`, ground `"60 [30/s]"`.
  - `test_damage_one_that_creates_objects_is_not_itself`: weapon `"OneOcl": "PrimaryDamage = 1.0\nDelayBetweenShots =
    1000\nAntiGround = No\nAntiAirborneVehicle = Yes\nProjectileDetonationOCL = OCL_Burst"` on `UOneOcl` → air None;
    `"FireOneOcl"` with `FireOCL = OCL_X` (ground) → None; `UOne` still `"1 [1/s]"`.
  - `test_crew_per_target`: member `UAirBurst` + `UCannon` spawned in `MixedSite` (SpawnNumber 2) → ground
    `"60 [30/s]"`, air `"8 [120/s]"`; `_crew_target(…, "Site", cn.GROUND) == (150.0, "60 [30/s] \xd73")`;
    `Squad` ground range None (UCannon 150 and UMg none disagree).
  - `test_crew_fills_a_target_the_unit_lacks`: `_armed("GroundGunBus", "Cannon", <TransportContain fire out,
    InitialPayload = UAirBurst 2>)` → air `"8 [120/s] \xd72"`, ground `"60 [30/s]"`.
  - `test_blast_under_the_targets_its_weapon_hits`: `dmg("Bomber") == "608"`, `dmg("Bomber", cn.AIR)` None.

- [ ] **Step 2: Run** `python -I -m unittest discover -s tests -t . -p test_cameo_names.py -k DamageTests` → FAIL
  (`damage()` takes no target).

- [ ] **Step 3: Implement** the Interfaces above. `_target` order: own gun `w = _gun(obj, t)`; if none and `turret`,
  the built-in turret's `_target(turret, t, crew=False, turret=False)` when it has a range or Dmg; range =
  `w`'s `AttackRange`; `KILL_DAMAGE` → blast; `> PLACEHOLDER_DAMAGE` → itself; stand-in job; crew (`_crew_target`,
  returns its own range); real damage-1 (not `KILL_GARRISONED`, not `_creates_objects`, has `/s`); else `(range,
  None)`. Docstrings name the Chaos cases.

- [ ] **Step 4: Run** the same command → PASS; CRLF check equal.

- [ ] **Step 5: Commit** — leave uncommitted.

### Task 2: The new lines

**Files:**
- Modify: `tools/cameo_names.py` (`_unit_numbers`, `numbers`, `NUMBER_LINES`, `numbers_lines`)
- Test: `tests/test_cameo_names.py` (`NumbersTests`, `DamageTests` line tests, `TooltipTextTests`)

**Interfaces:**
- Consumes: `_target`, `TARGETS` (Task 1).
- Produces: `numbers(chaos, obj) -> dict` with keys in order `HP, Speed, Build, Ground Range, Ground Dmg, Air Range,
  Air Dmg` (only readable ones; Range whole numbers, Dmg text); `TOP_LINE = ("HP", "Speed", "Build")`;
  `numbers_lines(chaos, obj) -> list[str]` (shape unchanged for `tooltip_texts`).

- [ ] **Step 1: Update/write failing tests** (keep each test's coverage):
  - `Tank` → `["HP 1100 \xb7 Speed 20 \xb7 Build 20s", "Ground: Range 175"]`; `Spotter` → `["HP 300 \xb7 Build
    10s", "Air: Range 290"]`; `TankB` Build 7.5s likewise; `Stub` `[... Build 12s, "Ground: Range 175"]`; `MixStub`
    `["Build 12s"]`; `Odd` `["Build 30s"]`; `LostLoco` `["Build 5s"]`; `numbers("Bike") == {"Ground Range": "175"}`;
    `numbers("Spearman") == {"Ground Range": "38"}`; `test_no_range_without_a_real_attack` unchanged.
  - `test_numbers_order_and_stubs`: `list(numbers("Full")) == ["HP", "Speed", "Build", "Ground Range", "Ground
    Dmg"]`; `DmgStub` `Ground Dmg` `"60 [30/s]"`; `DmgMix` has no `Ground Dmg` (and no `Ground Range`: UCannon 150,
    UBurst none).
  - `test_unit_line_then_one_line_per_target`: `Full` → `["HP 400 \xb7 Speed 20 \xb7 Build 10s", "Ground: Range 150
    \xb7 Dmg 60 [30/s]"]`; `UCannon` → `["Ground: Range 150 \xb7 Dmg 60 [30/s]"]`; `GroundAndAir` →
    `["Ground: Range 150 \xb7 Dmg 60 [30/s]", "Air: Dmg 8 [120/s]"]`.
  - `test_same_line_for_both_targets_merges`: weapon `"Both": AttackRange 175, PrimaryDamage 40, DelayBetweenShots
    1000, AntiAirborneVehicle Yes` on `UBoth` → `["Ground + Air: Range 175 \xb7 Dmg 40 [40/s]"]`; `TwoMatching`
    (`_two_guns` of a ground copy and an air copy with the same fields) → the same one line.
  - `test_range_without_dmg_kept`: new weapon `"OneSlowBoth"` (as `OneSlow` plus `AttackRange = 500.0`,
    `AntiAirborneVehicle = Yes`; Chaos's Hijacker Cannon) on `UOneSlowBoth` → `["Ground + Air: Range 500"]`.
  - Review focus 1: `HalfStub` (variations `GroundAndAir` and a copy whose air gun differs) keeps its Ground line.
  - Review focus 2: an object with a ground Range-only gun and an air full gun → two lines, no merge.
  - `test_long_line_splits_before_dmg`: `Mob` → `["HP 99999", "Ground:", "Dmg 60 [30/s] \xd72 + 5 [38/s] \xd72 +
    2.5 [3/s] \xd71 + 80 [70/s] \xd71"]` (crew Range disagrees: none); a crew whose members agree on a range and are
    too long → `"Ground: Range 150"`, `"Dmg …"`; `Site` stays one line `"Ground: Range 150 \xb7 Dmg 60 [30/s] \xd73"`.
  - `TooltipTextTests.test_one_text_per_build_button`: texts end `\\n HP 1100 \xb7 Speed 20 \xb7 Build 20s\\n Ground:
    Range 175` (and 7.5s).

- [ ] **Step 2: Run** `-k NumbersTests`, `-k DamageTests`, `-k TooltipTextTests` → FAIL.

- [ ] **Step 3: Implement** `_unit_numbers` (HP, Speed, then each target's range and Dmg via `_target`), `numbers`
  (field-wise stub agreement over the flat keys), `numbers_lines`: top line from `TOP_LINE`; per target the fields
  `Range`, `Dmg` present; equal non-empty Ground and Air → one `Ground + Air:` line; a line over `TIP_LINE_MAX` with a
  Dmg splits per ruling 4. Remove `NUMBER_LINES`.

- [ ] **Step 4: Run** the three filters → PASS; CRLF check.

- [ ] **Step 5: Commit** — leave uncommitted.

### Task 3: Chaos v49 expectations

**Files:** Test: `tests/test_cameo_names.py` (`ChaosUnitTests.test_numbers_on_chaos`)

- [ ] **Step 1: Rewrite the test to the new layout**, every unit it checks today still checked. Exact lines:
  Gattling `["HP 300 \xb7 Speed 40 \xb7 Build 8s", "Ground: Range 150 \xb7 Dmg 15 [38/s]", "Air: Range 350 \xb7 Dmg
  12 [30/s]"]`; Overlord `["HP 1100 \xb7 Speed 20 \xb7 Build 20s", "Ground: Range 175 \xb7 Dmg 80 [70/s]"]`; Avenger
  `[…Build 10s, "Air: Range 290 \xb7 Dmg 30 [75/s]"]`; Gun Battery `["HP 3000 \xb7 Build 30s", "Air: Range 420 \xb7
  Dmg 115 [54/s]"]`; ME262 `["HP 400 \xb7 Speed 190 \xb7 Build 20s", "Air: Range 430 \xb7 Dmg 8 [120/s]"]`; Missile
  Defender and Tunnel Defender `"Ground + Air: Range 175 \xb7 Dmg 40 [40/s]"`; Stinger Site `["HP 1000 \xb7 Build 15s",
  "Ground: Range 225 \xb7 Dmg 40 [32/s] \xd73", "Air: Range 400 \xb7 Dmg 30 [24/s] \xd73"]`; Battle Bus `"Ground + Air:
  Range 175 \xb7 Dmg 40 [40/s] \xd74"`; Angry Mob Ground without Range; Hijacker Cannon `"Ground + Air: Range 500"`;
  Flak Trooper `"Air: Range 400"`; Airfield `["HP 1500 \xb7 Build 30s"]`, Air Force Airfield `["HP 2500 \xb7 Build
  30s"]`; Humvee Air crew line; E100 and Spec Gattling Air turret lines; Marine Squad Nexus split.
- [ ] **Step 2: Run** `-k ChaosUnitTests` → PASS (Tasks 1-2 done), then the whole suite to a temp file → OK.
- [ ] **Step 3: Listing** `per_target_listing.txt` (old vs new lines for every tooltip object, summary counts).

### Task 4: Docs

- [ ] `docs/cameo-names-install.md`: the numbers-lines text and preview (~60-70), check 23, new check 33 with measured
  values.
- [ ] Spec: append `## As built`. README only if it shows the line layout.

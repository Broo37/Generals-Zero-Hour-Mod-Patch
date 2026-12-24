# Typhoon Truck Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A second unit on the five USA Heavy Weapons Plants, the Typhoon Truck: a copy of the boosted Fan Truck whose
gun throws enemies away from the truck in an arc. The old Fan Truck does not change.

**Architecture:** `tools/crazy_mod.py` gets `typhoon_truck(blocks)`, which adds two blocks made from the boosted Fan
Truck's (a weapon without its projectile, an object naming it). `tools/heavy_weapons_plant.py` gets one `CRAZY_UNITS`
row for it, a `DERIVED` table so the Crazy look-ups go to the Fan Truck, and a picture of its own on its own sheet.

**Tech Stack:** Python 3, unittest (`python -I -m unittest discover -s tests -t . -p "<file>"`), Pillow.

**Spec:** `docs/superpowers/specs/2026-12-24-fan-truck-arc-copy-design.md`

## Global Constraints

- Search with `rg` / the Grep tool only, never grep. Worktrees only under `.claude\worktrees\`.
- The old Fan Truck's blocks (`AmericaVehicleFanTruck`, `FanTruckGun`, `FanTruckMissile`,
  `FanTruckMissileAmbientDamage`), its button, texts and picture come out byte-identical to the installed build
  (plant `28532183...9F65AC92`).
- Names: object `PRIV_AmericaVehicleTyphoonTruck`, weapon `PRIVTyphoonTruckGun`, button
  `PRIV_Command_ConstructTyphoonTruck`, picture `PRIVHWP_TyphoonTruck` (+ `_L`), sheet `PRIVHWP_TyphoonTruck.tga`,
  labels `OBJECT:PRIVTyphoonTruck`, `CONTROLBAR:PRIVConstructTyphoonTruck`, `CONTROLBAR:PRIVToolTipTyphoonTruck`.
- Weapon values: no `ProjectileObject` line; `PrimaryDamageRadius` 5.0 -> 15.0; `ShockWaveTaperOff` 0.33 -> 1.0;
  everything else as the boosted `FanTruckGun` (range 300.0, push 30.0, `ENEMIES NEUTRALS`).
- Texts: name "Typhoon Truck"; tooltip "A Fan Truck with its fan aimed low: blows enemy units away from it in a long
  arc.  Cannot damage structures.\n \n Strong vs. tanks, light vehicles, infantry \n Weak vs. buildings, aircraft"
  (`\n` as two characters, Chaos's format).
- Slot 4 on the USA, AirF, SupW, Lazr and Armor plants.
- Builds stop (`CrazyMismatch` / `PlantMismatch`) when a source value is not the expected one.

## Review Focus

1. The engine reads a weapon name while it parses the object (`ORDER`): the new weapon must sit above the new object
   in `PRIVCrazyTanks.ini`. Pinned in Task 1.
2. A look's CommandButton.ini without the new button stops the game at load: every Cameo Names look built from this
   branch must define `PRIV_Command_ConstructTyphoonTruck`. Pinned in Task 2 (the overlay holds it).
3. Two units on one Crazy object: the Fan Truck's requirement swap and picture must not be applied twice or to the
   wrong block. Pinned in Task 2 (old blocks byte-identical).
4. The copy must not keep the Fan Truck's `DisplayName` (both would read "Fan Truck" in the game). Pinned in Task 1.
5. A direct target ignores `RadiusDamageAffects`: a force-fire at an own unit throws it. Not testable here; in the
   install doc's checks.

---

### Task 1: `crazy_mod.typhoon_truck`

**Files:**
- Modify: `tools/crazy_mod.py` (after `boost_fan_truck`)
- Test: `tests/test_crazy_mod.py` (new class `TyphoonTruckTest`, built like `FanTruckBoostTest`)

**Interfaces:**
- Consumes: `boost_fan_truck(blocks)`, `_set_field`, `Block`.
- Produces: `TYPHOON = "PRIV_AmericaVehicleTyphoonTruck"`, `TYPHOON_GUN = "PRIVTyphoonTruckGun"`,
  `TYPHOON_NAME = "OBJECT:PRIVTyphoonTruck"`, `typhoon_truck(blocks) -> list[Block]`: the blocks with the new weapon
  right after `FanTruckGun` and the new object right after `AmericaVehicleFanTruck`.

- [ ] **Step 1: failing tests** (on `typhoon_truck(boost_fan_truck(closure(..., roots=(FAN_TRUCK,))))`):
  `test_old_blocks_untouched` (every input block still there, same text, same order);
  `test_gun` (no `ProjectileObject` line; `PrimaryDamageRadius = 15.0`; `ShockWaveTaperOff = 1.0`;
  `AttackRange = 300.0`; `ShockWaveAmount = 30.0`; affects `ENEMIES NEUTRALS`; differs from `FanTruckGun` in exactly
  the header, 2 changed lines and 1 removed line);
  `test_truck` (header, `DisplayName = OBJECT:PRIVTyphoonTruck`, `Weapon = PRIMARY PRIVTyphoonTruckGun`; differs from
  the Fan Truck in exactly 3 lines);
  `test_order` (gun's index = FanTruckGun's + 1, truck's = Fan Truck's + 1, gun above truck);
  `test_wrong_source_stops` (radius not 5.0, taper not 0.33, no projectile line, two `Weapon = PRIMARY` lines, Fan
  Truck missing: `CrazyMismatch`).
- [ ] **Step 2:** run `-p "test_crazy_mod.py"`. Expected: the new tests fail (no attribute `typhoon_truck`).
- [ ] **Step 3:** implement.
- [ ] **Step 4:** run again. Expected: OK.
- [ ] **Step 5:** commit.

### Task 2: the unit on the USA plants

**Files:**
- Modify: `tools/heavy_weapons_plant.py`
- Create: `tools/pictures/typhoon_truck.png` (the user's pick of Codex's drawings, 600 x 480)
- Test: `tests/test_hwp_every_general.py`, `tests/test_hwp_missile.py`, `tests/test_hwp_parked.py`,
  `tests/test_heavy_weapons_plant.py`

**Interfaces:**
- Consumes: Task 1's names.
- Produces: `CRAZY_UNITS` row key `TyphoonTruck`; `DERIVED = {crazy_mod.TYPHOON: crazy_mod.FAN_TRUCK}`;
  `_USA_UNITS` ends `"FanTruck", "TyphoonTruck"`; `PICTURE_SOURCES["TyphoonTruck"]`; `OUR_TEXTS` holds the 3 labels.

- [ ] **Step 1: failing tests:** the built files have the object and the gun; the five USA twin lists have the button
  in slot 4 and the other plants' lists do not; CommandButton.ini defines the button (object, labels, picture);
  the images INI maps `PRIVHWP_TyphoonTruck` and `_L` onto `PRIVHWP_TyphoonTruck.tga`, which is in the archive;
  `labels()` holds the 3 texts; the object's `ButtonImage` / `SelectPortrait` are ours; the Fan Truck's block, gun,
  button and `PRIVHWP_FanTruck` rows are byte-identical to the installed plant's; the before-build comparisons
  accept exactly these additions.
- [ ] **Step 2:** run the four files. Expected: the new tests fail.
- [ ] **Step 3:** implement (`_crazy_object` resolves `DERIVED`; `crazy_blocks` roots without doubles, then
  `typhoon_truck` after the boost; own-sheet pictures generalised from the two plant sheets).
- [ ] **Step 4:** run the four files + `test_crazy_mod.py`. Expected: OK.
- [ ] **Step 5:** commit.

### Task 3: builds, docs

**Files:**
- Modify: `docs/heavy-weapons-plant-install.md` (section, archive table, checks, Results), `README.md`,
  `build_heavy_weapons_plant.py` (docstring)

- [ ] **Step 1:** build the plant, the Cameo Names looks and Tooltip Marks; compare each with the installed one: only
  the planned differences (plant: Object file + 2 blocks, CommandSet.ini 5 lines, CommandButton.ini 1 block, images
  INI 2 blocks, 1 sheet; looks: the new button, its pictures, 3 texts).
- [ ] **Step 2:** preview of the new button cut from the built Tactical look.
- [ ] **Step 3:** docs + README; commit.
- [ ] **Step 4:** full suite, file by file. Expected: only `test_vanguard_mod` `test_real_layout` fails (known).

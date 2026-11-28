# Tao Mission Tweaks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Range 350 for Tao's 11 siege guns on his challenge map only, via renamed weapon copies in that map's map.ini.

**Architecture:** Same as Townes: `mods/tao-private/map_additions.ini` holds renamed copies (`Priv<chaos name>`) of the
11 Chaos weapons with only `AttackRange = 350.0` changed, plus an `Object` override per unit that repeats all of
Chaos's WeaponSets with the names swapped. `build_private.py` appends it to Chaos's `maps\GC_NukeGeneral\map.ini`.

**Tech Stack:** Python 3 stdlib, unittest. Not a git repo: no commit steps.

**Spec:** `docs/superpowers/specs/2026-11-18-tao-mission-tweaks-design.md`

## Global Constraints

- Changes apply only to the Generals Challenge maps; nothing outside `maps\GC_NukeGeneral\map.ini` changes.
- Damage, reload, minimum range and every other weapon line stay identical to Chaos.
- Text search: `rg` or the Grep tool only, never grep.

## Review Focus

1. A Chaos unit that uses one of the 11 weapons but gets no override keeps range 500: test lists every user.
2. An override that drops a WeaponSet (CARBOMB, PLAYER_UPGRADE) loses that state's weapon: test compares all sets.
3. A copy whose range falls below its minimum range could never fire: test checks 350 > minimum.
4. A Chaos update that changes a weapon line makes the copy stale: test compares each copy with Chaos's.

---

### Task 1: Tao map.ini additions

**Files:**
- Create: `mods/tao-private/map_additions.ini`
- Create: `tests/test_tao_ini.py`
- Modify: `build_private.py` (`INI_MERGES`, docstring)
- Modify: `tests/test_build.py` (`test_entries`, `test_inis`)
- Modify: `docs/private-tweaks-install.md`

**Weapons** (Chaos name → copy, Chaos range): `Nuke_NukeCannonGun` 450, `Crazy_Nuke_NukeCannonGun` 500,
`NukeCannonAirburstMissileWeapon` 500 (min 200), `NukeCannonAirburstMissileWeaponUpgraded` 500 (min 200),
`RadCannonGun`, `RadCannonBarrageGun`, `RadCannonGunUpgraded`, `RadCannonBarrageGunUpgraded`,
`MegaDeathGattlingNukeGunOfDOOOOOOM`, `SiegeCannonGun`, `SiegeCannonGunAuto` (all 500). Copy = `Priv` + name.

**Units:** `Nuke_ChinaNukeSite` (2 sets), `Nuke_ChinaVehicleNukeLauncher` (4), `Nuke_ChinaVehicleHeavyArty` (4),
`Nuke_ChinaVehicleTurboDeathGattlingNukeCannonOfDoom` (2), `Nuke_ChinaVehicleInfernoCannon` (4).
`ChinaVehicleNukeLauncher` (plain China) also uses `NukeCannonAirburstMissileWeapon`: left unchanged (not Tao's).

- [ ] **Step 1: Write `tests/test_tao_ini.py`**: offline `test_blocks_exact`, `test_range_350`,
  `test_range_above_minimum`, `test_weapons_defined_before_use`, `test_blocks_balanced`; against Chaos
  `test_no_existing_weapon_redefined`, `test_only_range_changed`, `test_units_use_copies` (sets ==
  `renamed(chaos sets, WEAPONS)`, nothing but WeaponSets), `test_every_user_covered` (every Chaos Object whose
  WeaponSets name one of the 11 is in UNITS or the plain-China allow-list), `test_was_longer` (Chaos range > 350).
- [ ] **Step 2: Run** `python -I -m unittest discover -s tests -t . -p "test_tao_ini.py"`. Expected: errors, file missing.
- [ ] **Step 3: Write the additions file** from Chaos's raw blocks (each line verbatim except the name and
  `AttackRange = 350.0 ; Chaos: <n>`; Object WeaponSets verbatim with names swapped), weapons before objects.
- [ ] **Step 4: Run Step 2's command.** Expected: OK.
- [ ] **Step 5: Extend `tests/test_build.py`**: `TAO_INI = "maps\\GC_NukeGeneral\\map.ini"` in `test_entries`;
  in `test_inis` it starts with Chaos's bytes and holds `Weapon PrivSiegeCannonGunAuto` and
  `Object Nuke_ChinaVehicleNukeLauncher`. Run `-p "test_build.py"`. Expected: FAIL (entry missing).
- [ ] **Step 6: Add the merge to `INI_MERGES`.** Run `-p "test_build.py"`. Expected: OK.
- [ ] **Step 7: Full suite and build:** `python -I -m unittest discover -s tests -t .` → OK;
  `python -I build_private.py` → lists `GC_NukeGeneral` under map.ini additions.
- [ ] **Step 8: Docs:** a "Tao check" section in `docs/private-tweaks-install.md`.

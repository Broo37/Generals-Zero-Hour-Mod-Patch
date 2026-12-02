# Chaos Avenger Reach: install and test

Separate add-on for Shockwave Chaos v49. Every Avenger's two anti-missile lasers shoot down missiles out to 180
instead of 100, and the circle drawn under the Avenger grows to match:

| What | Chaos | Avenger Reach |
|---|---|---|
| Anti-missile laser 1 reach (`AvengerPointDefenseLaserOne`) | 100 | 180 |
| Anti-missile laser 2 reach (`AvengerPointDefenseLaserTwo`) | 100 | 180 |
| Circle width (`AvengerPointDefenseLaserDecal` `ShadowSizeX`) | 196 | 360 |
| Circle height (`ShadowSizeY`) | 196 | 360 |

All three Avengers use these lasers: the normal one (the Air Force General's build button makes it too), the Laser
General's and the Superweapon General's. It works in every game mode, so enemy AI Avengers get the longer reach as
well. The circle follows Chaos's own rule on its Point Defense Laser tower, "2x weapon range". Laser damage and fire
rate are unchanged (a Hand of Nurgle missile, 300 HP, still dies to 2 volleys), and Scud Storm missiles still cannot
be shot down.

Why: in the 2026-12-01 Generals Challenge match against Dr. Thrax, Hand of Nurgle salvos got past Avengers parked near
the base. With reach 100 a missile is stopped only if it passes within about 70 of an Avenger's side; with 180, about
165.

Design: `docs/superpowers/specs/2026-12-01-avenger-reach-design.md`. Code: `tools/avenger_reach.py`,
`build_avenger_reach.py`; tests: `tests/test_avenger_reach.py`.

## Why it carries whole Chaos files

Outside a mission's `map.ini`, the game refuses a second definition of a weapon that already exists (`Weapon.cpp`
`parseWeaponTemplateDefinition`), so the four numbers cannot be added on their own. The add-on carries full copies of
Chaos's `Data\INI\Weapon.ini` and `Data\INI\Object\System.ini` with only those four lines changed; `!!` sorts before
every Chaos archive, so the game keeps our copies. No other add-on carries these files.

## Rebuild (for example after a Chaos update)

```powershell
cd D:\PROJECTFILE\Project_AI\cnc-generals
python -I -m unittest discover -s tests -t . -p test_avenger_reach.py
python -I build_avenger_reach.py
```

After a Chaos update, rebuild and reinstall, or the old copies hide Chaos's new or changed weapons and system objects.
The build stops, writing nothing, if one of the four numbers is not where it expects it or no longer holds Chaos's
old value, or if an Avenger does not look for missiles further than 180 (the engine wants its `ScanRange`, 200 in
v49, above the laser's reach).

## Install

1. Close GenLauncher and the game.
2. Copy `dist\!!ChaosAvengerReach.gib` to `<game>\GLM\Shockwave Chaos Mod\Addons\Chaos Avenger Reach\1\`.
3. Back up `<game>\.GenLauncherFolder\GenLauncherCfg.yaml`, then add an item copied from "Chaos Tooltip Marks" with
   both `Name:` lines changed to `Name: Chaos Avenger Reach`.
4. In GenLauncher, select Shockwave Chaos Mod and turn on **Chaos Avenger Reach**.

Undo: turn it off in GenLauncher (or delete the `Chaos Avenger Reach` folder and its GenLauncherCfg.yaml item).

## In-game checklist

| # | Check | If it fails |
|---|---|---|
| 1 | Build an Avenger: the circle under it is about twice as wide as before | Add-on not on, or another archive's System.ini wins: tell Claude |
| 2 | Missiles (Hand of Nurgle, Dr. Thrax's Scourge launcher) are lasered down about 180 from an Avenger, roughly the circle's edge | Note what happens; tell Claude |
| 3 | The Laser General's and Superweapon General's Avengers do the same | Note which one |
| 4 | The Avenger's anti-air laser and its tooltip numbers (Range 290) are unchanged | Note what changed |
| 5 | Turning the add-on off brings back the small circle and reach 100 | — |
| 6 | Online with a player who lacks the add-on: turn it off first (changed weapons cause a mismatch) | — |

## Results

- 2026-12-01: built `dist\!!ChaosAvengerReach.gib` (2,366,908 bytes, sha256 `A05FF5AB...FF0025E`); exactly the four
  lines differ from Chaos v49 (Weapon.ini lines 1148/1167, System.ini 11874/11875); 356 tests pass. Installed the
  same day (hash matches) in `Addons\Chaos Avenger Reach\1\`, GenLauncherCfg.yaml item added and on (old config kept as
  `GenLauncherCfg.yaml.2026-12-01.bak`). Awaiting in-game checks 1-6.

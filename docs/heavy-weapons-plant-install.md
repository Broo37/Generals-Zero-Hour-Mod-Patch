# Chaos Heavy Weapons Plant: install and test

Separate add-on for Shockwave Chaos v49. The Tank General's (Kwai's) dozer gets a new building, the **Heavy Weapons
Plant**, which builds **V4 Launchers**. Before this add-on, V4s came only from the Lend Lease Artillery power, and
nothing Kwai builds reaches the GLA SCUD-type launchers (SCUD Launcher 550, Frog 510, Stalins Organ 500, Scourge 450;
Kwai's longest is the Gun Battery at 420). A V4 reaches 800 and one 900-damage missile kills any of them (180 HP).

| What | Value |
|---|---|
| Building | Heavy Weapons Plant: Kwai's War Factory body (door opens, the V4 drives out; repair pad, mines upgrade and Sell kept) |
| Price / build time | $2000 / 30 s (the War Factory is $2000 / 15 s) |
| Needs first | Industrial Plant (which itself needs the War Factory) |
| Limit | 1 plant per player; no limit on V4s |
| Power | uses 1, like the War Factory |
| Builds | V4 Launcher: Chaos's own unit, unchanged ($900, 15 s, 180 HP, range 800 / minimum 250, 900 damage, reload 20 s, 10 s with the Industrial Plant's Autoloader) |
| Where | wherever the player is Kwai and the add-on is on: skirmish, Generals Challenge as Kwai, udr's China01-12 Chaos Tank. Not the China 01-12 Artillery campaign (the player is the Artillery General there) |
| Computer Kwai | gets the button too, but never builds the plant (it is in no AI build list) |

More units later: one line per unit in `UNITS` (`tools/heavy_weapons_plant.py`), then rebuild this add-on, Cameo
Names (3 looks) and Tooltip Marks. Free slots on the plant's panel: 2-12.

Design: `docs/superpowers/specs/2026-12-08-heavy-weapons-plant-design.md`; plan:
`docs/superpowers/plans/2026-12-08-heavy-weapons-plant.md`. Code: `tools/heavy_weapons_plant.py`,
`build_heavy_weapons_plant.py`; tests: `tests/test_heavy_weapons_plant.py` (+ overlay tests in
`tests/test_cameo_names.py`, `tests/test_tooltip_marks.py`). Preview: `previews/heavy-weapons-plant.png`.

## What the archive holds

`dist\!!ChaosHeavyWeaponsPlant.gib` ("!!" beats Chaos's "!Shw_ini.gib"):

| Path | Content |
|---|---|
| `Data\INI\Object\China\Tank\Vehicles\Dozer.ini` | Chaos's Kwai dozer with only its two `CommandSet = Tank_ChinaDozerCommandSet` values renamed to `PRIV_Tank_ChinaDozerCommandSet` |
| `Data\INI\Object\PRIVHeavyWeaponsPlant.ini` | `PRIV_Tank_ChinaHeavyWeaponsPlant`: Chaos's War Factory block with the name, text, time, requirement, button lists, pictures changed and `MaxSimultaneousOfType = 1` added |
| `Data\INI\CommandSet\PRIVHeavyWeaponsPlant.ini` | the dozer's list (Chaos's + the plant on slot 12) and the plant's two lists (V4 on 1, Mines/EMP Mines 13, Sell 14) |
| `Data\INI\CommandButton\PRIVHeavyWeaponsPlant.ini` | the dozer's plant button and the V4 build button |
| `Data\INI\MappedImages\TextureSize_512\PRIVHeavyWeaponsPlant.ini` | `PRIVHWP_Plant`, `PRIVHWP_Plant_L`, `PRIVHWP_V4`: copies of Chaos's V4 pictures |

Why a dozer copy: the game refuses to start when a CommandSet name is defined twice (`ControlBar.cpp`
`parseCommandSetDefinition` throws `INI_INVALID_DATA`), so the dozer points at our own copy of its button list. The
engine loads every `.ini` in `Data\INI\CommandSet\` and `Data\INI\CommandButton\` after the main file, so the new files
sit next to Chaos's and Cameo Names' copies without replacing them.

The text (4 labels: `OBJECT:PRIVHeavyWeaponsPlant` "Heavy Weapons Plant", `CONTROLBAR:PRIVConstructHeavyWeaponsPlant`
"&Heavy Weapons Plant", `CONTROLBAR:PRIVTooltipHeavyWeaponsPlant` "Builds heavy long-range weapons. Power Required: 1",
`CONTROLBAR:PRIVTooltipV4Launcher` = Chaos's own V4 tooltip) lives in the Generals.str of **Cameo Names** (all 3 looks)
and **Tooltip Marks**, which always carry it. Cameo Names also names both buttons' pictures (and the plant's portrait)
and adds its numbers lines: the plant `HP 2000 · Power -1 · Build 30s · Max 1`, the V4 `HP 180 · Speed 30 · Build 15s`
and `Ground: Range 800 · Dmg 900 [43/s]`.

## Rebuild (for example after a Chaos update)

```powershell
cd D:\PROJECTFILE\Project_AI\cnc-generals
python -I -m unittest discover -s tests -t . -p test_heavy_weapons_plant.py
python -I build_heavy_weapons_plant.py
python -I build_cameo_names.py --style classic      # and modern / tactical, whichever look is installed
python -I build_tooltip_marks.py
python -I build_heavy_weapons_plant.py --preview previews\heavy-weapons-plant.png   # the buttons in the 3 looks
```

The dozer copy freezes Kwai's dozer at Chaos v49: after a Chaos update, rebuild and reinstall all of them. The build
stops, writing nothing (`PlantMismatch`), when Chaos's dozer, War Factory, button lists, V4, Industrial Plant or text
are not as expected, or when one of the new names already exists.

## Install

1. Close GenLauncher and the game.
2. Copy `dist\!!ChaosHeavyWeaponsPlant.gib` to `<game>\GLM\Shockwave Chaos Mod\Addons\Chaos Heavy Weapons Plant\1\`.
3. Copy the rebuilt Cameo Names look(s) and Tooltip Marks over their installed archives (keep the old ones in
   `dist\backup\`).
4. Back up `<game>\.GenLauncherFolder\GenLauncherCfg.yaml`, then add an item copied from "Chaos Cameo Names" with both
   `Name:` lines changed to `Name: Chaos Heavy Weapons Plant` (`DependenceName: Shockwave Chaos Mod` stays).
5. In GenLauncher, select Shockwave Chaos Mod and turn on **Chaos Heavy Weapons Plant** (with a Cameo Names look or
   Tooltip Marks on, or the plant's text shows as MISSING).

Undo: turn it off in GenLauncher. The extra labels and pictures in Cameo Names and Tooltip Marks are unused then.

## Side effects

- Kwai's dozer is frozen at Chaos v49 while the add-on is on (rebuild after a Chaos update).
- Without Cameo Names or Tooltip Marks on, the plant's name and tooltips show as MISSING.
- Maps whose map.ini gives Kwai's dozer its own button list (Avis Interitus P2) show the plant only after the Base
  Defenses toggle is used once (Chaos's toggle switches back to the normal list).
- Map.ini changes that add modules to Kwai's dozer (Cash Bounty, Wheel of Death) still work.
- Multiplayer: every player needs the same add-on (it changes game data).

## In-game checklist

Skirmish as Kwai, fresh game, Cameo Names Classic on:

| # | Check | If it fails |
|---|---|---|
| 1 | Dozer shows "Heavy Weapons Plant" (V4 picture, named), greyed with "Requires: Industrial Plant" until you have one | Add-on not on, or the game didn't start: tell Claude |
| 2 | It costs $2000 and builds in 30 s; a second one can't be started | Note what happens |
| 3 | The plant shows a V4 Launcher button ($900, 15 s, tooltip with numbers); the V4 drives out of the door | Note what happens |
| 4 | Base Defenses toggle and back: the plant button is still there | Note what happens |
| 5 | With the Industrial Plant's Autoloader, V4 reload drops from 20 s to 10 s | Note the times |
| 6 | A V4 fires at a SCUD Launcher your units can see (Listening Outpost as spotter) from 800 | Note the distance |
| 7 | Lend Lease Artillery still drops V4s; a computer Kwai never builds the plant | Note what happens |
| 8 | China01 Chaos Tank: the plant shows there too | Note the map |

## Results

- 2026-12-08: built `dist\!!ChaosHeavyWeaponsPlant.gib` (65,663 bytes, sha256 `EA300818...88C4F7D0`); Dozer.ini differs
  from Chaos v49 in exactly 2 lines, the plant file from WarFactory.ini in 8 changed + 1 added line. Cameo Names
  rebuilt: 1781 buttons (2 more), 917 Chaos pictures named in place (2 more: the plant's picture and portrait); Tooltip
  Marks rebuilt with the 4 labels. Not installed yet; preview waiting for the user's OK.

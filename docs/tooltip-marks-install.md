# Chaos Tooltip Marks: install and test

Separate add-on for Shockwave Chaos v49. In the tooltip shown when you hover a button, every "Strong vs" and
"Weak vs" line starts with a mark, so the two most useful lines stand out:

```
Light Tank.                         Light Tank.
Armed with a cannon.                Armed with a cannon.

Strong vs. Vehicles          ->     + STRONG vs. Vehicles
Weak vs. Infantry, Aircraft         - WEAK vs. Infantry, Aircraft
```

Only the marks are new; all other text stays as Chaos wrote it, except one stray quote mark that hid the Rebel RPD
upgrade's Strong/Weak lines (the game ends a text at its first quote mark), so those two lines now show. "Effective against ..." lines (tank shell buttons,
Flak Trooper) are not marked: they belong to the description, not the strong/weak summary.

Why plain marks and not color or symbols: the game draws a tooltip's whole description in one color, and reads its
text one byte per letter (`GameText.cpp` translateCopy), so only basic Latin letters exist there: no colors, no
emoji, no arrows. It works with any Cameo Names look (or none) and changes no gameplay: it is text only.

Since 2026-11-29 every Cameo Names look carries these marks too (in its own `Generals.str`, with a numbers line in
each build tooltip), so Tooltip Marks is only needed when you play without Cameo Names.

Design: `docs/superpowers/specs/2026-11-28-tooltip-marks-design.md`. Code: `tools/tooltip_marks.py`,
`build_tooltip_marks.py`; tests: `tests/test_tooltip_marks.py`.

## Rebuild (for example after a Chaos update)

```powershell
cd D:\PROJECTFILE\Project_AI\cnc-generals
python -I -m unittest discover -s tests -t . -p test_tooltip_marks.py
python -I build_tooltip_marks.py
```

The add-on carries a full copy of Chaos's `Data\Generals.str` (all game text). After a Chaos update, rebuild and
reinstall, or the old copy hides Chaos's new or changed text. The build stops, without writing anything, if Chaos
starts writing these lines differently ("Weak versus", "strong VS", a "Strong vs." in the middle of a sentence), and
shows the lines it could not mark. The tests also count the lines (391 Strong vs, 366 Weak vs in Chaos v49; all of them
show in game since the RPD quote fix, see check 4), so a Chaos update that changes them shows up as a failing test.

## What is inside `dist\!!ChaosTooltipMarks.gib`

- `Data\Generals.str`: Chaos's file with the marks (809,722 bytes; Chaos's is 808,194).

The build reads the copy the game reads: the first Chaos archive, in load order, that holds `Data\Generals.str`
(today `!Shw_ini.gib`). `!!` sorts before every Chaos archive, so the game keeps our copy. No other add-on carries
this file (Cameo Names, Private Tweaks, Range Rings and Ctrl Bar Pro do not).

## Install

1. Close GenLauncher and the game.
2. Copy `dist\!!ChaosTooltipMarks.gib` to `<game>\GLM\Shockwave Chaos Mod\Addons\Chaos Tooltip Marks\1\`.
3. Back up `<game>\.GenLauncherFolder\GenLauncherCfg.yaml`, then add an item copied from "Chaos Cameo Names" with
   both `Name:` lines changed to `Name: Chaos Tooltip Marks`.
4. In GenLauncher, select Shockwave Chaos Mod and turn on **Chaos Tooltip Marks**.

## In-game checklist

| # | Check | If it fails |
|---|---|---|
| 1 | Hover a build button (GLA Scorpion): `+ STRONG vs.` and `- WEAK vs.` lines | Add-on not on, or another archive's Generals.str wins: tell Claude |
| 2 | A long line wraps cleanly and the box grows (Chinook: `- WEAK vs. Fighters, Anti-Air Units`) | Note the button |
| 3 | A power tooltip that starts with the line is marked (A-10 Strike) | Note the button |
| 4 | Rebel RPD upgrade tooltip now ends with `+ STRONG vs. Infantry` / `- WEAK vs. Tanks, Structures` (a stray quote in Chaos's text hid these two lines; the add-on drops it) | Note what it shows |
| 5 | Turning the add-on off brings the plain Chaos text back | — |
| 6 | Online with a player who lacks the add-on: no mismatch | Tell Claude at once and turn it off for online games |

## Results

- 2026-12-08: Generals.str now always ends with the Chaos Heavy Weapons Plant add-on's 4 text labels
  (`docs/heavy-weapons-plant-install.md`; the V4 tooltip copied from Chaos's, marks included); every other entry is
  unchanged. Rebuild and reinstall it together with that add-on. Final review fix: the dozer button's label is
  "Hea&vy Weapons Plant" (hotkey V; H is Chaos's jump-to-Command-Center key). Not installed yet.
- 2026-11-28: the user reported the tooltip marks "working" in game (RPD-fix build, with the Classic Cameo Names
  look). Checks were not reported one by one; check 6 (online with a player who lacks the add-on) can only be seen
  in an online game.
- 2026-11-28: RPD stray-quote fix (user's call): the stray quote before the Rebel RPD upgrade's Strong/Weak lines is
  dropped, so all 391 / 366 marked lines show in game. Rebuilt `dist\!!ChaosTooltipMarks.gib` (809,764 bytes,
  sha256 `D8EF0883...9935BE`), 226 tests pass; previous build kept in `dist\backup\!!ChaosTooltipMarks.2026-11-28.gib`.
  Installed the same day on the second try (hash matches); awaiting in-game checks 1-6.
- 2026-11-28: installed (hash matches `dist\`) in `Addons\Chaos Tooltip Marks\1\`, GenLauncherCfg.yaml item added and
  on; old config kept as `GenLauncherCfg.yaml.2026-11-28b.bak`. Awaiting in-game checks 1-6.
- 2026-11-28: built `dist\!!ChaosTooltipMarks.gib` (809,765 bytes, sha256 `4C8B87C1...A56FAE`), 391 Strong vs and
  366 Weak vs lines marked from `!Shw_ini.gib`. 225 tests pass. Final review: "with fixes", both fixed (archive
  search now sorts names lower-case like the game; check 4 corrected). **Not installed yet.**

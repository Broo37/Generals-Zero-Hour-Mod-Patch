# Chaos Cameo Names: install and test

Separate add-on for Shockwave Chaos v49. Every unit and building button on the build bar shows the unit's name
along the bottom and a small kind icon in the top right (house = building, soldier = infantry, tank = vehicle,
jet = aircraft). Since 2026-11-23 (part 2) every other button of a selected unit or building (orders such as Attack
Move and Stop, skills, weapon switches, upgrades) and every button on the General's Powers screen shows its name
too (icons on those only since 2026-11-27, see below). Since 2026-11-26 the power shortcut strip at the screen edge
(superweapons and powers, e.g. ICBM, Laser Cannon, Spy Satellite) shows names too.

Since 2026-11-27 there are **three looks, one add-on each; turn on only one** in GenLauncher:

| Add-on | Archive | Look |
|---|---|---|
| Chaos Cameo Names | `!!ChaosCameoNames.gib` | Arial Narrow Bold names on a dark strip |
| Chaos Cameo Names Classic | `!!ChaosCameoNamesClassic.gib` | Tiny5 pixel capitals (old C&C cameo style) on a dark band |
| Chaos Cameo Names Tactical | `!!ChaosCameoNamesTactical.gib` | Rajdhani Bold names on a dark strip; long names go on two lines before they shrink |

All three carry the same icons, top right: house / soldier / tank / jet on build buttons, a **star** on General's
Powers (promotion screen, side strip, Command Center), a **lightning bolt** on superweapons, an **up arrow** on paid
upgrades. Orders, skills, weapon buttons, free menu buttons and building powers (Spy Satellite...) have none.
Turn on only one: they replace the same files, so the first one loaded wins.

It works in every game mode and changes no gameplay. Chaos's own pictures are untouched: the add-on brings its
own pictures and points the buttons at them.

Design: `docs/superpowers/specs/2026-11-20-cameo-names-design.md`, (Classic + icons)
`docs/superpowers/specs/2026-11-27-cameo-names-classic-design.md` and (Tactical)
`docs/superpowers/specs/2026-11-27-cameo-names-tactical-design.md`. Fonts, both SIL Open Font License:
`tools/fonts/Tiny5.ttf` (`tools/fonts/OFL.txt`) and `tools/fonts/Rajdhani-Bold.ttf` (`tools/fonts/OFL-Rajdhani.txt`).
Code: `tools/cameo_names.py`, `build_cameo_names.py`; tests: `tests/test_cameo_names.py`.

## Rebuild (for example after a Chaos update)

```powershell
cd D:\PROJECTFILE\Project_AI\cnc-generals
python -I -m unittest discover -s tests -t .
python -I build_cameo_names.py
python -I build_cameo_names.py --style classic
python -I build_cameo_names.py --style tactical
```

The add-on carries a copy of Chaos's `Data\INI\CommandButton.ini` (only the `ButtonImage` lines of build buttons
changed). After a Chaos update, rebuild and reinstall, or the old copy hides Chaos's new buttons.

## What is inside `dist\!!ChaosCameoNames.gib`

- `Art\Textures\CCN_Cameos_00.tga` ... `_14.tga`: 1024 x 1024 sheets, each picture 120 x 96 (1,779 buttons,
  1,124 pictures). `!!ChaosCameoNamesClassic.gib` and `!!ChaosCameoNamesTactical.gib` have the same files; only
  the sheets' pictures differ.
- `Data\INI\MappedImages\TextureSize_512\CCN_CameoNames.ini`: one `CCN_...` picture entry per new picture.
- `Data\INI\CommandButton.ini`: Chaos's file, the listed buttons pointed at the `CCN_...` pictures.

`!!` sorts before Chaos's `!Shw_ini.gib`, so the game keeps our `CommandButton.ini`. It shares no file with
Chaos Private Tweaks or Ctrl Bar Pro.

## Install

1. Close GenLauncher and the game.
2. Copy `dist\!!ChaosCameoNames.gib` to `<game>\GLM\Shockwave Chaos Mod\Addons\Chaos Cameo Names\1\`.
3. In GenLauncher, select Shockwave Chaos Mod and turn on **Chaos Cameo Names**. If it isn't listed, back up
   `<game>\.GenLauncherFolder\GenLauncherCfg.yaml` and add entries that copy the `Chaos Private Tweaks` ones with
   `Name: Chaos Cameo Names`.
4. Classic: copy `dist\!!ChaosCameoNamesClassic.gib` to `...\Addons\Chaos Cameo Names Classic\1\` and add a
   GenLauncherCfg.yaml item copied from "Chaos Cameo Names" (both `Name:` lines changed, outer `IsSelected: false`).
   Tactical: the same with `dist\!!ChaosCameoNamesTactical.gib`, `...\Addons\Chaos Cameo Names Tactical\1\` and
   `Name: Chaos Cameo Names Tactical`. To switch looks, turn one off and another on.

## In-game checklist

| # | Check | If it fails |
|---|---|---|
| 1 | Build bar buttons (dozer, barracks, war factory) show names and icons | Our `CommandButton.ini` isn't the one loaded: check the add-on is on |
| 2 | No button is blank | The game didn't load our picture sheets or picture file: note which button |
| 3 | GLA Stinger Site and Flak Trooper each show their own name | Shared pictures didn't split |
| 4 | Turning the add-on off brings Chaos's original pictures back | — |
| 5 | Select a unit: Attack Move, Guard and Stop ("STAHP") show names, with no icon | Part 2 buttons not loaded: note which |
| 6 | A unit with a skill or weapon switch (Burton, Jarmen Kell, a Scourge) shows the skill names | Note the button |
| 7 | General's Powers screen (after a promotion) shows names on its buttons | Note which general |
| 8 | Thrax's worker build bar (Barracks, Palace, SCUD Storm) shows names | Part 2 fix not loaded |
| 9 | The game runs as smoothly as before (15 sheets now instead of 6) | Tell Claude: sheets can be made smaller |
| 10 | Power shortcut strip at the screen edge (Laser General: ICBM, Laser Cannon, Spy Satellite) shows names | Note the general and button |
| 11 | After the MOAB upgrade the strip's Fuel Air Bomb shows "Mother Of All Bombs" (also China Neutron Bomb, GLA Anthrax Beta/Gamma) | Note the general and button |
| 12 | Icons: star on General's Powers (promotion screen and side strip), lightning on superweapons (ICBM, Laser Cannon), up arrow on paid upgrades | Note the button |
| 13 | Classic on (Cameo Names off): pixel capitals on a dark band, no letter cut at the edges, long names wrap | Note the button |
| 14 | Classic looks sharp enough at your resolution (pictures are drawn at 2x) | Tell Claude: band or size can change |
| 15 | Tactical on (the other two off): Rajdhani names, Mother Of All Bombs / Burton's Special Equipment on two lines at full size, no letter cut | Note the button |

- In multiplayer, every player needs the same add-on (it changes an INI file), or turn it off.

## Results

- 2026-11-28: all three installed (hashes match `dist\`): Modern updated in `Addons\Chaos Cameo Names\1\`, new
  `Addons\Chaos Cameo Names Classic\1\` and `Addons\Chaos Cameo Names Tactical\1\`. GenLauncherCfg.yaml got Classic
  and Tactical items, both off (Modern stays on); old config kept as `GenLauncherCfg.yaml.2026-11-28.bak`.
  Awaiting in-game checks 11-15.
- 2026-11-27: third look "Tactical" (Rajdhani Bold, user's pick) built: `dist\!!ChaosCameoNamesTactical.gib`, same
  1,779 buttons / 1,124 pictures / 15 sheets; 655 names on one line, 228 on two, 7 slightly smaller. Classic rebuilt
  with the review fix (a hyphenated word that fits stays whole: ALPHA / HUMM-VEE); old Classic build in
  `dist\backup\!!ChaosCameoNamesClassic.2026-11-27.gib`. Modern unchanged (same hash). 203 tests pass. Preview:
  `previews\cameo-names-tactical-final.png`. **Not installed yet**; checks 12-15 wait for the install.
- 2026-11-27: Classic look + star / lightning / up-arrow icons built (`dist\!!ChaosCameoNames.gib` and
  `dist\!!ChaosCameoNamesClassic.gib`, 1,779 buttons, 1,124 pictures, 15 sheets each; 193 tests pass). Preview:
  `previews\cameo-names-classic-final.png`. Old build in `dist\backup\!!ChaosCameoNames.2026-11-27.gib`.
  **Not installed yet**: the elevated copy's UAC prompt was cancelled; checks 12-14 wait for the install.
- 2026-11-27: General's Powers screen checked for Laser General: every visible button named (preview
  `previews\cameo-names-preview-6-laser-powers.png`). Found: a strip power with levels borrows the picture of its
  General's Powers button at your level (ControlBar.cpp copyImagesFrom), so after the MOAB / Neutron Bomb / Anthrax
  Beta+Gamma upgrades it showed Chaos's hidden, unnamed buttons. Those 4 now use their own TextLabel (their science
  has no DisplayName). 1,779 buttons, 1,110 pictures. Old build `dist\backup\!!ChaosCameoNames.2026-11-26.gib`. Strip
  drawing: `previews\cameo-names-preview-7-laser-strip.png`. Installed 2026-11-27 (hash matches); awaiting check 11.
- 2026-11-26 user (Laser General, skirmish): ICBM, Laser Cannon and Spy Satellite on the power shortcut strip had no
  name, because part 2 had left the strip out (guessed too small; with Ctrl Bar Pro its buttons are 75 x 60 vs 88 x 70
  on the command bar). Strip added: 81 buttons, 5 new pictures, still 14 sheets. Old build kept in
  `dist\backup\!!ChaosCameoNames.2026-11-23.gib`. Preview `previews\cameo-names-preview-5-strip.png`. Installed
  2026-11-26 (hash matches); awaiting in-game check 10.
- 2026-11-24, user playing Chaos's custom map campaign: part 2 works in game. The user didn't report checks 5-9 one
  by one, and no slowdown was mentioned. Thrax's worker build bar (check 8) has not been seen in game yet.
- 2026-11-23 part 2 built (old build kept in `dist\backup\!!ChaosCameoNames.2026-11-21.gib`). Preview:
  `previews\cameo-names-preview-4.png`. Installed 2026-11-23 (hash matches); awaiting in-game test of checks 5-9.
- 2026-11-21, user playing USA Air Force (Granger): names show on the build buttons. So the game loads our picture
  sheets and picture file, and our `CommandButton.ini` wins over Chaos's. Other generals not reported yet.

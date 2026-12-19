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

## Crazy super tanks (2026-12-18)

The plant also builds two units from the abandoned 2008-2010 **Crazy Mod** (by Jordan, v0.5 + 0.55 patch), asked for
by the user for Kwai "tougher like Chaos":

| Slot | Unit | Cost / time | Health | Weapon | Range | Limit |
|---|---|---|---|---|---|---|
| 2 | **Lead Beam** (`ChinaTankUberGattling`): huge gatling tank | $3000 / 20 s | 1750 | 13.5 per 75 ms vs vehicles, 18.5 vs infantry | 290 (Crazy: 200) | none (Crazy: 1 at a time) |
| 3 | **Gattlinglord** (`Tank_ChinaTankUberGattling`): Overlord body with twin gatlings, takes Chaos's bunker, gatling and speaker add-ons | $3000 / 20 s | 1750 | 80 armor-piercing per 0.5 s | 290 (Crazy: 225) | none (Crazy: 1 at a time) |

- Both see 290 too (Crazy: 150). Everything else is Crazy's, except one Crazy bug: both named an engine sound
  (`MassiveTankMovingLoop`) that exists nowhere, so that line is commented out (they drove silently in Crazy too).
- No build limit (the user, 2026-12-18: "make the gattling lord and lead beam has no max"): Crazy's
  `MaxSimultaneousOfType = 1` on both tanks is commented out (`crazy_mod.unlimit`), and the `Build Limit: 1` line of
  both Crazy tooltips is dropped (`heavy_weapons_plant.CRAZY_TIP_DROP`); Cameo Names' numbers line loses its `Max 1`.
- No hero tag (the user, same day: "remove the hero tag and keep no limit"): Crazy gave both tanks `KindOf ... HERO`,
  which draws a crosshair on the minimap for each of the player's heroes (`W3DRadar::drawIcons`, no option to switch
  it off) and lets the select-hero key pick them. `crazy_mod.unhero` drops that one tag. Nothing in Chaos's INI
  filters on it (its other `HERO` words are the heroic-veterancy weapon sets and `WeaponBonus`), so the fight is the same.
- **Private use only** (Crazy Mod's readme). The build reads Crazy's two archives from the git-ignored folder
  `D:\PROJECTFILE\Project_AI\cnc-generals\sources\crazy-mod\` (`00CrazyMod55.big`, `CrazyMod.big`, plus its
  Readme). Nothing from them is committed; the preview with their pictures goes to `dist\` only. Without that folder
  the plant, Cameo Names and Tooltip Marks builds stop (`CrazyMismatch`).
- How: the retail exe reads Weapon, Locomotor, FXList, OCL, ParticleSystem and audio from single files, but parses any
  block kind in any INI file (EA `INI.cpp` `theTypeTable`), and loads `Data\INI\Object\` whole. So
  `tools/crazy_mod.py` walks every block the two tanks need, skips what Chaos already has, and writes the rest (12
  blocks: 1 AudioEvent, 1 ParticleSystem, 2 FXList, 1 OCL, 1 Locomotor, 4 Weapon, 2 Object) into ONE new file,
  `Data\INI\Object\PRIVCrazyTanks.ini`, in that order (weapons before the objects that name them). Chaos's own Weapon.ini
  etc. are not copied. Also shipped from Crazy: 5 models (`Art\W3D\NVLeadBeam*`, `NVGattLrd*`), 4 textures (incl.
  the Lead Beam picture sheet `LeadBeam.tga`) and 3 sounds (`Data\Audio\Sounds\LeadBeam1-3.wav`). The Gattlinglord's
  pictures are our own `PRIVHWP_Gattlinglord` / `_L`, copies of Zero Hour's Emperor pictures (the Emperor's
  own names would cost Chaos's Original Emperor its Cameo Names labels). Crazy bugs fixed: the Lead Beam needed the
  generic China War Factory and Propaganda Center, which a Kwai player never has (now Kwai's own), and its portrait
  `LeadBeam_L` existed nowhere (it shows its button picture). The tanks' own button lists (`ChinaTankLeadBeamCommandSet`,
  `Tank_ChinaTankUberGattDefaultCommandSet`) are appended to the plant's CommandSet.ini copy.
- Design: `docs/superpowers/specs/2026-12-18-crazy-super-tanks-design.md`; plan:
  `docs/superpowers/plans/2026-12-18-crazy-super-tanks.md`; tests: `tests/test_crazy_mod.py` and
  `CrazyTanksPlantTests` in `tests/test_heavy_weapons_plant.py`.

## Tidy dozer menus: Tao and plain China (2026-12-19)

The user: "can we rearrange the menu of dozer for building? i see the kwai is neat if we compare to tao". Of Chaos
v49's 15 dozer/worker menus, 13 already have Kwai's two pages (buildings, then base defenses, with a flip button).
**Tao (Nuke General) and plain China** still had Chaos's older "Scroll down" list: page 1 mixed in 3 defenses, page 2
repeated 6 buildings. With this add-on on, both get Kwai's two pages and Kwai's own flip buttons ("Chinese Base
Defe&nses" / "Chi&nese Structures"):

| General | Page 1: buildings (top row / bottom row, left to right) | Page 2: base defenses (slot order) |
|---|---|---|
| Tao | Power Plant, Barracks, Supply Center, War Factory, Command Center, Nuclear Warfare Bunker, *Base Defenses* / Internet Center, Airfield, Propaganda Center, Nuclear Research Plant, Nuclear Missile, *(empty: plant spot)*, Clear Mines | Fallout Bunker, Gattling Cannon, Speaker Tower, Tank Bunker, Nuke Site, Listening Post, Gun Battery |
| plain China | Power Plant, Barracks, Supply Center, War Factory, Command Center, Listening Post, *Base Defenses* / Internet Center, Airfield, Propaganda Center, *(empty)*, Nuclear Missile, *(empty: plant spot)*, Clear Mines | Bunker, Gattling Cannon, Speaker Tower, Tank Bunker, Flame Tower, Listening Post, Gun Battery, Mine Dispenser |

- Buildings sit in Kwai's slots wherever Kwai has the same one; Tao's two tech buildings take Kwai's Industrial Plant
  and Radar Jammer slots. Defenses take Kwai's (and Infantry's) defense slots. Slot 12 of both page 1s stays empty
  for their Heavy Weapons Plant (the coming "plant for every general" round).
- Plain China's **Listening Post is on both pages** (the user's pick): its computer builds five defenses but only four
  hidden slots are free, and without it computer China would stop putting up Listening Posts (they spot stealth units).
- **Why in this add-on:** the exe reads one `Data\INI\CommandSet.ini`, and this add-on already ships it. So the tidy
  rides in its copy (`tools/dozer_tidy.py`, run by `heavy_weapons_plant.command_set_ini` before the plant's own line).
  With the add-on off, Chaos's old order comes back. No object, button or text changes: Kwai's two flip buttons grant
  the same upgrades (`Upgrade_GLAWorkerFakeCommandSet` / `...RealCommandSet`) both dozers already swap lists on.
- **The computer:** its dozer builds only what page 1 holds (slots 1-18; 15-18 are hidden, Chaos's "needed for AI"
  slots; `BuildAssistant::isPossibleToMakeUnit`), and it never flips pages. After the tidy, computer **Tao loses only
  the Nuke Site** (no script or map build list uses it); computer plain China can build exactly what it could.
- **Hotkeys** (letters unchanged; when two buttons on a page share a letter, the first in slot order gets the key, the
  other still works by clicking):

| Page | Letter | Key goes to | The other one (click) |
|---|---|---|---|
| Tao 1 | N | Nuclear Research Pla&nt | Chinese Base Defe&nses (same clash as Kwai's page 1) |
| Tao 2 | K / T / L | Fallout Bun&ker / Speaker &Tower / &Listening Post | Tank Bunker / Nuke Site / Clear Mines |
| plain China 1 | L | &Listening Post | C&lear Mines |
| plain China 2 | K / N / L | Bun&ker / Mi&ne Dispenser / &Listening Post | Tank Bunker / Chinese Structures / Clear Mines |

  V stays free on both page 1s (the plant's Hea&vy).
- The build stops (`TidyMismatch`) when Chaos's four lists are not exactly v49's, a flip button or a dozer's page swap
  changed, a button is missing, or the computer would lose more than Tao's Nuke Site.
- Design: `docs/superpowers/specs/2026-12-19-dozer-menu-tidy-design.md`; plan:
  `docs/superpowers/plans/2026-12-19-dozer-menu-tidy.md`; tests: `tests/test_dozer_tidy.py`, `test_tidied_sets` in
  `tests/test_heavy_weapons_plant.py`.

## What the archive holds

`dist\!!ChaosHeavyWeaponsPlant.gib` ("!!" beats Chaos's "!Shw_ini.gib"):

| Path | Content |
|---|---|
| `Data\INI\CommandSet.ini` | Chaos's whole file, byte for byte, but one line added to Kwai's dozer list (`12 = PRIV_Command_ConstructHeavyWeaponsPlant`) and, since 2026-12-19, the slot lines of Tao's and plain China's two dozer lists rewritten (see "Tidy dozer menus"), then the plant's two lists at the end (V4 on 1, Mines/EMP Mines 13, Sell 14) |
| `Data\INI\CommandButton.ini` | Chaos's whole file, byte for byte, then the dozer's plant button and the V4 build button at the end |
| `Data\INI\Object\PRIVHeavyWeaponsPlant.ini` | `PRIV_Tank_ChinaHeavyWeaponsPlant`: Chaos's War Factory block with the name, text, time, requirement, button lists, pictures changed and `MaxSimultaneousOfType = 1` added |
| `Data\INI\MappedImages\TextureSize_512\PRIVHeavyWeaponsPlant.ini` | `PRIVHWP_Plant`, `PRIVHWP_Plant_L`: the plant's own picture (top-left 120 x 96 of the sheet below); `PRIVHWP_V4`: a copy of Chaos's V4 picture |
| `Art\Textures\PRIVHWP_Plant.tga` | The plant's picture sheet: 128 x 128, 24-bit TGA, the picture at the top left, black around it; drawn from `tools\pictures\heavy_weapons_plant.png` |

The plant's picture (2026-12-08): the user asked for a new building picture drawn by Codex (its image generation
tool). Codex drew 3 (a launcher leaving a hangar; a missile on a rail with a gantry crane; a missile nose-up in a
rooftop bay between two red roofs); the user picked the third ("C"), the only one whose missile stays visible under
the Classic look's 3-line name. The repo keeps a 600 x 480 (5:4) copy as `tools\pictures\heavy_weapons_plant.png`;
the build scales it to 120 x 96. Cameo Names reads the sheet from this add-on's files (`Chaos.add_overlay`) and
draws its name on it like on Chaos's pictures. The V4 button keeps Chaos's V4 picture.

Why whole-file copies (2026-12-08 final review): the exe GenLauncher starts (`modded.exe`, retail 1.04 code) reads
button lists and buttons from the single files `Data\INI\CommandSet.ini` and `Data\INI\CommandButton.ini` only (EA's
`ControlBar.cpp` `ControlBar::init`); loading a `CommandSet\` / `CommandButton\` folder exists only in TheSuperHackers'
newer engine. A list cannot be defined twice either (`parseCommandSetDefinition` throws `INI_INVALID_DATA`), so the one
CommandSet.ini the game keeps (ours: "!!" sorts first) must hold Chaos's lists plus the plant. The plant object and
its pictures are new files in folders the exe loads whole (`Data\INI\Object\`, `MappedImages\TextureSize_512\`); the
picture sheet is found by its file name in `Art\Textures\`, like Chaos's.

**Cameo Names** also ships a CommandButton.ini and sorts before this add-on, so its copy wins: every Cameo Names look
(since 2026-12-08) is built from this add-on's copy and carries the plant's 2 buttons with Cameo Names' named pictures
(`CCN_PRIVHWP_Plant`, `CCN_PRIVHWP_V4`) and numbered tooltips. A list naming a button the winning CommandButton.ini
lacks stops the game at start (`ControlBar.cpp` `parseCommandSetDefinition`): so this add-on and an **older** Cameo
Names never go together. Install them together, always.

The text (4 labels: `OBJECT:PRIVHeavyWeaponsPlant` "Heavy Weapons Plant", `CONTROLBAR:PRIVConstructHeavyWeaponsPlant`
"Hea&vy Weapons Plant" (hotkey **V**: H is Chaos's "jump to Command Center" key), `CONTROLBAR:PRIVTooltipHeavyWeaponsPlant`
"Builds heavy long-range weapons. Power Required: 1", `CONTROLBAR:PRIVTooltipV4Launcher` = Chaos's own V4 tooltip,
marked) lives in the Generals.str of **Cameo Names** (all 3 looks) and **Tooltip Marks**, which always carry it. Cameo
Names also names both buttons' pictures (and the plant's portrait) and adds its numbers lines: the plant
`HP 2000 · Power -1 · Build 30s · Max 1`, the V4 `HP 180 · Speed 30 · Build 15s` and `Ground: Range 800 · Dmg 900 [43/s]`.

## Rebuild (for example after a Chaos update)

```powershell
cd D:\PROJECTFILE\Project_AI\cnc-generals
python -I -m unittest discover -s tests -t . -p test_heavy_weapons_plant.py
python -I build_heavy_weapons_plant.py
python -I build_cameo_names.py --style classic      # and modern / tactical, whichever look is installed
python -I build_tooltip_marks.py
python -I build_heavy_weapons_plant.py --preview dist\heavy-weapons-plant-crazy-tanks.png   # buttons, 3 looks (Crazy art: never commit)
```

The two whole-file copies freeze **every** button list and button at Chaos v49 while the add-on is on: after a Chaos
update, rebuild and reinstall all of them. The build stops, writing nothing (`PlantMismatch`), when Chaos's dozer list
(slot 12 taken, list missing or doubled), War Factory, its button lists, V4, Industrial Plant or text are not as
expected, or when one of the new names (picture sheet included) already exists; it also stops (`TidyMismatch`) when
Tao's or plain China's dozer lists are not v49's. No other add-on may ship `Data\INI\CommandSet.ini` (the test
`test_shared_paths_with_installed_addons` checks the installed ones; only Cameo Names may share CommandButton.ini).

## Install

1. Close GenLauncher and the game.
2. Copy `dist\!!ChaosHeavyWeaponsPlant.gib` to `<game>\GLM\Shockwave Chaos Mod\Addons\Chaos Heavy Weapons Plant\1\`.
3. Copy the rebuilt Cameo Names look(s) and Tooltip Marks over their installed archives (keep the old ones in
   `dist\backup\`). Every installed Cameo Names look must be the rebuilt one: an older one has no plant buttons and
   the game would not start with the plant on.
4. Back up `<game>\.GenLauncherFolder\GenLauncherCfg.yaml`, then add an item copied from "Chaos Cameo Names" with both
   `Name:` lines changed to `Name: Chaos Heavy Weapons Plant` (`DependenceName: Shockwave Chaos Mod` stays).
5. In GenLauncher, select Shockwave Chaos Mod and turn on **Chaos Heavy Weapons Plant** (with a Cameo Names look or
   Tooltip Marks on, or the plant's text shows as MISSING).

Undo: turn it off in GenLauncher. The extra buttons, labels and pictures in Cameo Names and Tooltip Marks are unused
then (no list names the 2 buttons, which is allowed).

## Side effects

- Every button list and button is frozen at Chaos v49 while the add-on is on (rebuild after a Chaos update).
- With an older Cameo Names (built before 2026-12-08) the game does not start: always install them together.
- Without Cameo Names or Tooltip Marks on, the plant's name and tooltips show as MISSING (the game still starts: the
  add-on's own CommandButton.ini then wins).
- Maps whose map.ini gives Kwai's dozer its own button list (Avis Interitus P2) show the plant only after the Base
  Defenses toggle is used once (Chaos's toggle switches back to the normal list).
- Map.ini changes that add modules to Kwai's dozer (Cash Bounty, Wheel of Death) still work.
- Tao's and plain China's dozers show the tidy two-page menu wherever the add-on is on (skirmish, challenge and
  campaign maps); with it off, Chaos's old scroll list comes back. Both Maps folders checked 2026-12-19:
  - "Battle for Arthandir - Mission 4" (Generals Vanguard) changes Tao's dozer (`Nuke_ChinaVehicleDozer`) only in
    looks and death (its draw modules and `ModuleTag_07`), not its lists: the tidy menu shows there too.
  - Avis Interitus P2, Bellum Calamitatis B and United Factions Missions 6-8 give plain China's dozer a whole list of
    their own, with no flip button. Those maps keep showing their own list, as before (Chaos's old pages never showed
    there either).
- The computer playing Tao no longer builds Nuke Sites (no script or map build list uses them).
- Multiplayer: every player needs the same add-on (it changes game data).

## In-game checklist

Skirmish as Kwai, fresh game, Cameo Names Classic on:

| # | Check | If it fails |
|---|---|---|
| 1 | Dozer shows "Heavy Weapons Plant" (its own picture: a missile nose-up between two red roofs, named), greyed with "Requires: Industrial Plant" until you have one; key **V** picks it; the built plant's portrait shows the same picture | Add-on not on, or the game didn't start: tell Claude; a blank or white picture: tell Claude |
| 2 | It costs $2000 and builds in 30 s; a second one can't be started | Note what happens |
| 3 | The plant shows a V4 Launcher button ($900, 15 s, tooltip with numbers); the V4 drives out of the door | Note what happens |
| 4 | Base Defenses toggle and back: the plant button is still there | Note what happens |
| 5 | With the Industrial Plant's Autoloader, V4 reload drops from 20 s to 10 s | Note the times |
| 6 | A V4 fires at a SCUD Launcher your units can see (Listening Outpost as spotter) from 800 | Note the distance |
| 7 | Lend Lease Artillery still drops V4s; a computer Kwai never builds the plant | Note what happens |
| 8 | China01 Chaos Tank: the plant shows there too | Note the map |
| 9 | The plant shows **Lead Beam** (slot 2) and **Gattlinglord** (slot 3), $3000 each, named pictures, greyed until you have a War Factory and a Propaganda Center; also after the plant's mines upgrade | Game didn't start or white buttons: tell Claude |
| 10 | Each tank drives out, looks right (not invisible, not white) and the Lead Beam's gun sound plays | Note which one |
| 11 | Both open fire at about 290 (the Emperor's range): put one next to an Emperor and attack the same target | Note the distance |
| 12 | No limit: you can queue and keep several Lead Beams and several Gattlinglords; their tooltips show no "Build Limit" or "Max"; no hero crosshair on the minimap | Note what happens |
| 13 | The Gattlinglord takes the bunker, gatling and speaker add-ons (buttons on its panel) | Note which fails |

Tidy dozer menus (2026-12-19), skirmish, plant add-on on:

| # | Check | If it fails |
|---|---|---|
| 14 | As **Tao**: the dozer's first page shows only buildings; "Chinese Base Defenses" (top right) flips to a page of only defenses; "Chinese Structures" flips back; every building and defense places | Game didn't start: tell Claude; note any missing building |
| 15 | The same as **plain China**; its Listening Post is on both pages | Note what is missing or doubled |
| 16 | Hotkeys: as Tao, N on page 1 builds the Nuclear Research Plant; as plain China, L on page 1 builds the Listening Post | Note what the key picks |
| 17 | Against a **computer Tao** and a **computer plain China**: they still put up bunkers, gattlings and speaker towers (and plain China a Listening Post) | Note which defense never appears |

## Results

- 2026-12-18 Crazy super tanks built (branch `worktree-crazy-super-tanks`), merged into local main, rebuilt there
  (byte-identical to the branch builds) and INSTALLED: `!!ChaosHeavyWeaponsPlant.gib` 4,997,656 bytes `FF35AEF0...22B4ED7E`,
  Cameo Names Modern 71,605,925 `650FDA75...E1ACB28A`, Classic 71,605,925 `039D81F0...7F550812`, Tactical 71,614,481
  `4EE47FEF...7EE3DA36`, Tooltip Marks 810,792 `4CE7DC61...A863F79C`; every installed file matches its build by sha256.
  The old 5 are in `dist\backup\2026-12-18-before-crazy-tanks\`; the tip font was unchanged. Generals Vanguard: only
  `V015`/`V016`/`V017` swapped in place (not a `build_vanguard_chaos.py` refresh, which would have moved the hand-placed
  `V024_StartingBaseTest.big`); old ones in `dist\backup\2026-12-18-vanguard-before-crazy-tanks\`; load check reached the
  menu in 8 s, no crash report. Suite on merged main: 1529/1530 (only `test_real_layout`, from the Starting Base test
  add-on). Checks 9-13 pending.
- 2026-12-18 no build limit + no hero tag (the user's two asks the same afternoon; branch `crazy-tanks-no-max`, merged
  into local main): the Object file differs from the build above in exactly 4 lines (2 `MaxSimultaneousOfType` lines
  commented, `HERO` gone from 2 `KindOf` lines); both Crazy tooltips lost their `Build Limit: 1` line and Cameo Names'
  numbers line its `Max 1`. INSTALLED: plant 4,997,718 bytes `31DB6548...AEC482B8`, Cameo Names Modern 71,605,837
  `7B7D749B...DFB14B5F`, Classic 71,605,837 `42ABF79A...00A00B0F`, Tactical 71,614,389 `4509A9EF...F9BB5D3F`, Tooltip
  Marks 810,756 `32EB166C...E61F70F7`; all match by sha256; old ones in `dist\backup\2026-12-18-before-no-limit\`.
  Vanguard: `V015`/`V016`/`V017` swapped again (old ones in `dist\backup\2026-12-18-vanguard-before-no-limit\`), load
  check menu in 8 s, no crash report. Suite on the branch: 1512/1513 (only `test_real_layout`). Check 12 now reads "no
  limit, no crosshair".
- 2026-12-19 tidy dozer menus BUILT on branch `dozer-menu-tidy` (not merged, not installed): plant 4,997,246 bytes
  `34A30945...97A235BD`. Built a second time with the tidy switched off: that plant is the installed one
  (4,997,718 `31DB6548...AEC482B8`) and differs from the tidy build only in `Data\INI\CommandSet.ini`; the three Cameo
  Names looks are byte-identical with and without the tidy (Classic and Modern 71,608,497, Tactical 71,617,049), so only
  the plant archive needs reinstalling (GenLauncher and Vanguard's plant `V0xx`). Checks 14-17 pending.

- 2026-12-08: built `dist\!!ChaosHeavyWeaponsPlant.gib` (65,663 bytes, sha256 `EA300818...88C4F7D0`); Dozer.ini differs
  from Chaos v49 in exactly 2 lines, the plant file from WarFactory.ini in 8 changed + 1 added line. Cameo Names
  rebuilt: 1781 buttons (2 more), 917 Chaos pictures named in place (2 more: the plant's picture and portrait); Tooltip
  Marks rebuilt with the 4 labels. Not installed yet; preview waiting for the user's OK.
- 2026-12-08 final review fix: the build above shipped its button lists and buttons in `CommandSet\` / `CommandButton\`
  folders the user's exe never reads (the plant would never have shown) and a dozer copy. Rebuilt with the whole-file
  copies: `dist\!!ChaosHeavyWeaponsPlant.gib` 1,235,275 bytes, sha256 `80A5B79B...FF8354059`; its CommandSet.ini differs
  from Chaos v49 by 1 added line before the plant's 2 lists. Cameo Names rebuilt (Modern/Classic 71,599,636 bytes,
  Tactical 71,607,948): the plant's 2 buttons now sit at the end of its CommandButton.ini with `CCN_` pictures and
  `CCN_TIP` tooltips; every list in the plant's CommandSet.ini names only buttons each look defines. Hotkey changed to
  V. Preview unchanged (pixel-equal). Not installed yet.
- 2026-12-08 own picture (Codex's drawing C, the user's pick): `dist\!!ChaosHeavyWeaponsPlant.gib` 1,284,457 bytes,
  sha256 `371CC827...4FCB5EDE23`, now with `Art\Textures\PRIVHWP_Plant.tga` (49,170 bytes). Cameo Names rebuilt
  (Modern 71,599,636 `282558D3...C765A7D2`, Classic 71,599,636 `3147F8C8...A16FF19D`, Tactical 71,607,948
  `AC1CDB28...033B43EA1`): the dozer button, the build-queue picture and the portrait show the new picture, named
  (checked by cutting them out of the built Classic archive). Tooltip Marks unchanged (810,233 bytes); the tip font
  differs only in its build date. 847 tests OK. Preview `previews/heavy-weapons-plant.png` redone. Not installed yet.
- 2026-12-08 INSTALLED (user: "install bro"), after the merge into main (903 tests OK there): the plant into
  `Addons\Chaos Heavy Weapons Plant\1\`, the 3 rebuilt Cameo Names looks and Tooltip Marks over the old ones (the old
  ones and GenLauncherCfg.yaml backed up in `dist\backup\2026-12-08-heavy-weapons-plant\`); GenLauncherCfg.yaml got the
  "Chaos Heavy Weapons Plant" entry (a copy of Chaos Cameo Names', off until the user turns it on). Every installed
  file matches its build by sha256. In-game checks 1-8 pending.

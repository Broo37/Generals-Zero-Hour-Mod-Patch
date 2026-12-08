# Chaos Heavy Weapons Plant: a Kwai building that builds V4 Launchers (design)

2026-12-08. New add-on for Shockwave Chaos v49, plus small changes to Cameo Names (3 looks) and Tooltip Marks.
Status: options approved by the user 2026-12-08 ("go with your pick bro"); this doc waits for their approval.

> **Revision 2026-12-08 (final review, user's pick "Plant ships CommandSet.ini" + hotkey "V").** The delivery in
> "How it is built" below (a Dozer.ini copy pointing at a renamed list, new files in `Data\INI\CommandSet\` and
> `Data\INI\CommandButton\`) does not work: the user's `modded.exe` (retail 1.04 code) reads only the single files
> `Data\INI\CommandSet.ini` and `Data\INI\CommandButton.ini`; folder loading is TheSuperHackers' engine only. As
> built instead: the add-on ships a copy of Chaos's whole CommandSet.ini (plus slot 12 on `Tank_ChinaDozerCommandSet`
> and the plant's 2 lists at the end) and of Chaos's whole CommandButton.ini (plus the plant's 2 buttons at the end);
> no Dozer.ini copy. Cameo Names' CommandButton.ini wins over ours, so every look is built from the plant's copy and
> carries the 2 buttons as normal Cameo Names buttons (`CCN_` pictures, `CCN_TIP` tooltips). Costs the user accepted:
> every button list and button is frozen at Chaos v49 while the plant is on, and the plant with an older Cameo Names
> stops the game at start (a list naming a missing button: `INI_INVALID_DATA`), so they are always installed together.
> The dozer button's hotkey is V ("Hea&vy Weapons Plant"): plain H is Chaos's "jump to Command Center" key.

> **Revision 2026-12-08 (the plant's own picture, user: "generate new image from codex", pick "C").** The plant's
> button and portrait no longer copy the V4 pictures (see Pictures below): they show a picture Codex drew (a missile
> nose-up in a rooftop bay between two red roofs), shipped by the add-on as `Art\Textures\PRIVHWP_Plant.tga` (128 x
> 128, the picture at 120 x 96 top left) from the repo's `tools\pictures\heavy_weapons_plant.png`. Cameo Names reads
> the sheet from the plant's files. The V4 build button keeps Chaos's V4 picture.

## Why

Chaos GLA SCUD-type launchers outrange everything the Tank General (Kwai) has: Kwai's longest gun is the Gun Battery
at 420, the SCUD Launcher reaches 550 (Scourge 450, Stalins Organ 500, Frog 510). Computer units ignore fog, so
blocking their vision does not help (engine-facts.md, AI targeting). Chaos already has a V4 Launcher for Kwai
(range 800, 900 damage, so one missile kills any 180-HP SCUD-type), but it only comes from the Lend Lease Artillery
power (Rank 3, 2 or 4 V4s every 4 min). The user wants a NEW building that builds V4s, not a button on the War
Factory, and later wants to add more units to the same building.

## What the user decided (my picks, approved as a set)

| Point | Decision |
|---|---|
| Look | Kwai's War Factory body (door opens, the V4 drives out, damaged looks work) |
| Building price | $2000, 30 s build *(note: I wrote "same as the War Factory"; the War Factory is $2000 / 15 s. Kept 30 s, flagged to the user)* |
| V4 price | unchanged: $900, 15 s |
| Needs first | Industrial Plant (which itself needs the War Factory) |
| Limit | 1 plant per player; no cap on V4s |
| Where | a GenLauncher add-on switch: on wherever the player is Kwai (skirmish, Generals Challenge as Kwai, udr's China01-12 Chaos Tank). Not the China 01-12 Artillery campaign (the player is the Artillery General there) |
| Future units | the plant is the place for them; give it a general name: **Heavy Weapons Plant** |
| Computer Kwai | never builds it (player-only) |

## Goals, non-goals, anti-goals

- Goals: Kwai's dozer gets a "Heavy Weapons Plant" button; the plant builds V4 Launchers; names, tooltips and the
  Cameo Names name/number lines work on both new buttons; adding a unit later = one button in the plant's list,
  one text entry, rebuild.
- Non-goals: other generals (Artillery General's dozer); computer players building or using it; Contra; the Unit
  Lookup page; changing the V4 itself (cost, weapon, text); new 3D art; multiplayer support beyond "everyone needs it".
- Anti-goals: the game failing to start (a duplicate CommandSet name throws INI_INVALID_DATA, verified in
  ControlBar.cpp parseCommandSetDefinition); anything Chaos-wide changing besides Kwai's dozer button list; the
  plant counting as a War Factory for limits or requirements; two add-ons shipping the same file path.

## Approaches

1. **A new add-on with its own INI files, plus a shared text/picture list used by Cameo Names and Tooltip Marks
   (picked; the only sensible way).** Details below.
2. `ObjectReskin` of the War Factory - ruled out: a reskin may only change Draw, Geometry and MaxSimultaneousOfType
   (ThingTemplate.cpp s_objectReskinFieldParseTable), so no new cost, name, buttons or requirements, and
   `isEquivalentTo` treats a reskin as its parent (the plant would count as a War Factory).
3. Redefining `Tank_ChinaDozerCommandSet` in a second file - ruled out: the game refuses to start (duplicate set).
4. Shipping a full copy of Chaos's CommandSet.ini or CommandButton.ini - ruled out: CommandButton.ini is already
   shipped by Cameo Names, and a whole-file copy of CommandSet.ini freezes every set in the game.
5. The plant add-on shipping its own Generals.str - ruled out: Cameo Names and Tooltip Marks already ship that one
   file; only one copy wins, so ours would either hide theirs or be hidden.

## How it is built

Add-on **Chaos Heavy Weapons Plant**, archive `dist\!!ChaosHeavyWeaponsPlant.gib` ("!!" beats Chaos's "!Shw_ini";
GenLauncher folder `Addons\Chaos Heavy Weapons Plant\1\`). Built by `build_heavy_weapons_plant.py` from the installed
Chaos; logic and all names/numbers in `tools/heavy_weapons_plant.py` (shared with Cameo Names and Tooltip Marks).

Files in the archive (all new paths except the dozer copy; no other add-on ships any of them):

| Path | Content |
|---|---|
| `Data\INI\Object\China\Tank\Vehicles\Dozer.ini` | Chaos's file, only two values changed: `CommandSet = Tank_ChinaDozerCommandSet` (object) and the same value in `CommandSetUpgrade ModuleTag_Defend02` (the "back from base defenses" switch) -> `PRIV_Tank_ChinaDozerCommandSet` |
| `Data\INI\Object\PRIVHeavyWeaponsPlant.ini` | `Object PRIV_Tank_ChinaHeavyWeaponsPlant`: Chaos's `Tank_ChinaWarFactory` block copied whole, then the changes listed below |
| `Data\INI\CommandSet\PRIVHeavyWeaponsPlant.ini` | `PRIV_Tank_ChinaDozerCommandSet` = Chaos's Kwai dozer set + slot 12; the plant's two sets |
| `Data\INI\CommandButton\PRIVHeavyWeaponsPlant.ini` | the two new buttons |
| `Data\INI\MappedImages\TextureSize_512\PRIVHeavyWeaponsPlant.ini` | the plant's own picture names (plain copies, see Pictures) |

The engine loads `Data\INI\CommandButton.ini` and then every `.ini` in `Data\INI\CommandButton\` (same for
CommandSet), buttons before sets (ControlBar::init, INI::loadFileDirectory, verified 2026-12-08), so the new files
load next to Chaos's and Cameo Names' copies without replacing them.

**Plant object** (changes to the copied War Factory block; everything else kept, incl. door timings, exit points,
repair pad, mines module, power use -1, 2000 HP, KindOf):

| Field | Value |
|---|---|
| name | `PRIV_Tank_ChinaHeavyWeaponsPlant` |
| DisplayName | `OBJECT:PRIVHeavyWeaponsPlant` |
| BuildCost / BuildTime | 2000 / 30.0 |
| Prerequisites | `Object = Tank_ChinaIndustrialPlant` |
| MaxSimultaneousOfType | 1 (added) |
| CommandSet | `PRIV_Tank_HeavyWeaponsPlantCommandSet` |
| CommandSetUpgrade (mines module, TriggeredBy Upgrade_ChinaMines) | -> `PRIV_Tank_HeavyWeaponsPlantCommandSetUpgrade` |
| SelectPortrait / ButtonImage | `PRIVHWP_Plant_L` / `PRIVHWP_Plant` |

**Button lists**

- `PRIV_Tank_ChinaDozerCommandSet`: every slot of Chaos's `Tank_ChinaDozerCommandSet`, read at build time, plus
  `12 = PRIV_Command_ConstructHeavyWeaponsPlant`. The build stops if slot 12 is no longer empty.
- `PRIV_Tank_HeavyWeaponsPlantCommandSet`: `1 = PRIV_Command_ConstructV4Launcher`, `13 = Command_UpgradeChinaMines`,
  `14 = Command_Sell` (the War Factory's own 13/14).
- `PRIV_Tank_HeavyWeaponsPlantCommandSetUpgrade`: same with `13 = Command_UpgradeEMPMines` (what the War Factory's
  upgrade set has on 13). Future units go in free slots 2-12 of both sets.

**Buttons**

- `PRIV_Command_ConstructHeavyWeaponsPlant`: `DOZER_CONSTRUCT`, Object = the plant, TextLabel
  `CONTROLBAR:PRIVConstructHeavyWeaponsPlant`, DescriptLabel `CONTROLBAR:PRIVTooltipHeavyWeaponsPlant`, ButtonImage
  `PRIVHWP_Plant`, border BUILD, sound like Chaos's other Kwai dozer construct buttons.
- `PRIV_Command_ConstructV4Launcher`: `UNIT_BUILD`, Object `Spec_ChinaVehicleV4Launcher`, TextLabel Chaos's
  `CONTROLBAR:ConstructChinaVehicleV4` ("V4 Lau&ncher"), DescriptLabel `CONTROLBAR:PRIVTooltipV4Launcher`,
  ButtonImage `PRIVHWP_V4`, border BUILD, sound MoneyWithdraw. (Chaos's unused `Command_ConstructChinaVehicleV4`
  shows water-transport text, and fixing it would need CommandButton.ini.)

**Text** (3 new labels; they go into the Generals.str of Cameo Names, all 3 looks, and of Tooltip Marks, always,
whether or not the plant add-on is on - unused labels cost nothing):

| Label | Text |
|---|---|
| `OBJECT:PRIVHeavyWeaponsPlant` | Heavy Weapons Plant |
| `CONTROLBAR:PRIVConstructHeavyWeaponsPlant` | &Heavy Weapons Plant (H is free on Kwai's dozer) |
| `CONTROLBAR:PRIVTooltipHeavyWeaponsPlant` | Builds heavy long-range weapons. \n \n Power Required: 1 (Chaos's War Factory tooltip style) |
| `CONTROLBAR:PRIVTooltipV4Launcher` | Chaos's own `CONTROLBAR:TooltipChinaBuildV4` text, copied at build time (text policy: Chaos's words kept) |

Tooltip Marks writes them as above (marks applied the usual way). Cameo Names writes them with its usual lines
under them (the build button numbers line: cost, HP, range, speed, build time; the "Requires" line is the game's own).

**Pictures.** The plant add-on defines `PRIVHWP_Plant`, `PRIVHWP_Plant_L` and `PRIVHWP_V4` as plain copies of
Chaos's V4 pictures (`SACTomahawk`, `SACTomahawk_L`), so the dozer shows a V4 picture for the plant and the panel
can't mix it up with the War Factory. Cameo Names defines the same three names again in its `zz_CCN_Redraw.ini`
(HandCreated loads after TextureSize_512, Image.cpp; a repeated MappedImage name overwrites), pointing at named cells
("Heavy Weapons Plant" with the build icon, "V4 Launcher" with its can-hit badge). A preview PNG of the cells is
shown to the user before installing.

**Cameo Names and Tooltip Marks integration.** `tools/heavy_weapons_plant.py` exposes the plant's INI texts and
labels. Cameo Names layers those INI texts over its Chaos reader so its usual rules find the two new buttons
(names, kind icon, can-hit badge, numbers), then writes them through the label + Redraw route above instead of
patching CommandButton.ini (the new buttons aren't in that file). Tooltip Marks appends the labels.

## Checks the build makes (stop with a `...Mismatch`, writing nothing)

- Chaos's Dozer.ini has exactly the two expected `CommandSet = Tank_ChinaDozerCommandSet` values and slot 12 of that
  set is empty; the War Factory block, its upgrade set (13 = `Command_UpgradeEMPMines`) and `Tank_ChinaIndustrialPlant`
  exist as expected; `Spec_ChinaVehicleV4Launcher` exists with its V4 weapon.
- None of the new names (object, sets, buttons, pictures, labels) already exists in Chaos or Zero Hour.
- The written archive differs from Chaos only where planned (Dozer.ini diff = 2 lines; plant block diff = the fields
  above).

## Tests (TDD, against the installed Chaos)

The checks above; the archive's file list; the INI parses with the repo's reader and every button/set/picture/label
the plant uses resolves (Chaos + plant + Cameo Names/Tooltip Marks outputs); no two add-ons in `dist\` ship the
same path; Cameo Names (3 looks) and Tooltip Marks contain the 4 labels and Cameo Names the 3 Redraw names; the
existing Cameo Names and Tooltip Marks tests still pass.

## Side effects to tell the user

- The dozer copy freezes Kwai's dozer at Chaos v49: rebuild after a Chaos update (the build stops if Chaos changed it).
- Cameo Names (3 looks) and Tooltip Marks get rebuilt and reinstalled with the plant's text. Without one of them on,
  the plant's text shows as MISSING.
- Maps whose map.ini gives Kwai's dozer its own button list (Avis Interitus P2) don't show the plant until the base
  defenses toggle is used once (Chaos's own toggle already switches back to the normal list there).
- Map.ini changes that add modules to Kwai's dozer (Cash Bounty, Wheel of Death) still work (overrides chain).
- Multiplayer: every player needs the same add-on.

## In-game checklist (for the user)

Skirmish as Kwai, fresh game, Cameo Names Classic on:
1. Dozer shows "Heavy Weapons Plant" (V4 picture, named), greyed with "Requires: Industrial Plant" until you have one.
2. It costs $2000 and builds in 30 s; a second one can't be started.
3. The plant shows a V4 Launcher button ($900, 15 s, tooltip with numbers); the V4 drives out of the door.
4. Base Defenses toggle and back: the plant button is still there.
5. With the Industrial Plant's Autoloader, V4 reload drops from 20 s to 10 s.
6. A V4 fires at a SCUD Launcher your units can see (Listening Outpost as spotter) from 800.
7. Lend Lease Artillery still drops V4s; a computer Kwai never builds the plant.
8. China01 Chaos Tank: the plant shows there too.

## Left to the builder

Exact sound names on the dozer button (copy a Kwai dozer construct button's), cell painting details (Cameo Names'
own rules), file/line-end formats (copy Chaos's), and where in the Cameo Names code the layering hooks in.

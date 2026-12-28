# Borrow list 3: other mods and engine forks

Written 2026-12-26 by the claude-personal chat, after [Reforged](vanguard-borrow-from-reforged.md) (list 1) and
[Remastered](vanguard-borrow-from-remastered.md) (list 2). **Status: 1, 2, 3 and 4 (look through a unit's eyes,
play a soldier, guns in the hands with a settings page; not tanks) are built, pushed to the fork and worked in a loaded save on a hidden desktop. Nobody has played a match with them. Ready for
claude-team to check and stage. 7 (Vanguard 0.9.97) is merged on top, and 5 (strike plan, K) is built in the same build. Driving tanks and vehicles is built too and joined in `all-in-one-tanks`, the one to stage now. 6 is not started.**

The user, 2026-12-26: "is there any mod that we can borrow and our list is complete?", then "yes bro, also i interested on
first-person view bro".

## The list

| # | What the player gets | From | State |
|---|---|---|---|
| 1 | Point defense lasers stop shooting at missiles that are already dead | Stubbjax, TheSuperHackers/GeneralsGameCode PR 3820 | Built, worked in a loaded save |
| 2 | Ctrl+J: jump to the next aircraft that is ready to fight | l3aback's GeneralsGameCode fork | Built, worked in a loaded save |
| 3 | Evacuate works for a mixed group (tanks + full Humvees in one box) | idea: Reborn Omega (gamezerve); our own code | Built, worked in a loaded save |
| 4 | First person: see and play through one soldier's eyes | woshibide/generals; the idea also DoMiNaToRuk2/ZH-First-Person | Steps 1 (look through a unit's eyes), 2 (play a soldier) and 3 (guns in the hands, Options > First Person) built, worked in a loaded save; driving tanks built apart (`drive-tanks`), worked in a loaded save |
| 5 | Jets that hit several targets in one pass | PilotAssist (Shakbobi) | Built our own way: the game picks the targets (K). Worked in a loaded save |
| 6 | A smarter enemy AI | ZeroHour CrossPlay | Last, off by default: it makes the enemy stronger |
| 7 | Vanguard 0.9.97 (23 December) | upstream | Merged with all three lists (`vanguard-0997`), worked in a loaded save |

All of these projects are GPL-3.0, as our fork is. Their authors are named in the code that came from them.

## Handover to claude-team

**2026-12-27 evening: `all-in-one-tanks`, the row on top, is staged. The user tried the soldier ("it feels good") and asked for tanks and vehicles.**

**Before that** came `all-in-one`: it already had the tooltip cards and the ring looks. The others are the ways back: without those
two, without the guns and the page, without the strike plan, without 0.9.97.

| Build | Fork branch, commit | 60 steps | 30 steps |
|---|---|---|---|
| **NEWEST: what is staged now (`all-in-one-girl` `5e42200`) + driving tanks and vehicles** | `all-in-one-tanks` `883e12f` | `52103108167` (`77CE311A`) | `52103118481-30steps` (`E7B0C85F`) |
| **All in one: the row below + tooltip cards + ring looks** | `all-in-one` `4efdabd` | `51996283845` (`855318CB`) | `51996296554-30steps` (`B3DAC284`) |
| All in one + soldiers can cross bridges | `soldier-bridge` `e1088f0` | `52006387403` (`9CAC720C`) | `52006391807-30steps` (`41B5B9BE`) |
| Older, without the higher eyes: the row above + driving tanks | `drive-tanks` `2c2d5f0` | `52009490435` (`1DBD5D74`) | `52009494207-30steps` (`1001A60D`) |
| All three lists + Vanguard 0.9.97 + strike plan + money box + soldier guns + First Person page | `vanguard-0997` `9be27e6` | `51990923740` (`597F5DCB`) | `51990934555-30steps` (`CE7C987C`) |
| The same without the guns and the page | `strike-plan` `9509ed0` | `51974192659` (`E52418B1`) | `51974197196-30steps` (`E78DF369`) |
| The same without the strike plan | `money-box` `b6ae8a8` | `51970482300` (`F12174C4`) | `51970486843-30steps` (`A6815B65`) |
| All three lists, on Vanguard 0.9.96 | `all-lists` `b8c2120` | `51962478092` (`262CCE99`) | `51962482338-30steps` (`2B42829C`) |

All in `C:\dev\gx-artifacts\<run>\generalszh-win64`; in brackets how the exe's SHA-256 starts. Each loads `00000044.sav`.

### All in one (`all-in-one`)

```bash
git -C C:/dev/gx diff bdbfa8e 4efdabd    # what is new against the build staged on 2026-12-27 at 02:11
```

- `all-in-one` = `vanguard-0997` `9be27e6` + `try-all-tooltip` `bdbfa8e`. No file was changed by both sides, so nothing was edited in the merge.
- 25 of the 26 rule tests on fork `main` pass for it. `test-girl.yml` does not compile: `ci/gxgirl_test.cpp(354)`, warning C4127 (a check of two constants),
  taken as an error. `GXGirl.h` is the same file as in `try-all-tooltip` and `faction-girls`, so it does not come from this merge. Its author's to fix.
- Seen in save 44 on the hidden desktop (`all-in-one-probe`, folders `join1` to `join3`): the tooltip card before and after playing a soldier, the Lite
  ring on two Laser Defense Turrets, a Ranger's gun hip, shooting and aiming, a Crusader's eyes, the First Person page, the guard circle, a strike of two Laser Stealth
  Fighters (3 of 4 targets gone, one tank left when the test ended). Both real builds load the save, no crash.
- `tooltip-girl` `7d7e531` came after it and is not in it.
- **Never merge or stage `all-in-one-probe`** or run `51996309277`.

### All in one with tanks (`all-in-one-tanks`)

```bash
git -C C:/dev/gx diff 5e42200 883e12f    # what is new against the build staged on 2026-12-27 at 04:41
```

- = `all-in-one-girl` `5e42200` + `drive-tanks` `c4710b6`. Merged without a clash; against `drive-tanks` only the four tooltip files differ. Way back: `all-in-one-girl`.
- New in `drive-tanks` since `2c2d5f0`: the driver's eyes rise when the vehicle's own gun or cab fills the picture (Quad Cannon, Technical) or the barrel covers the
  aim (uphill), and come down again. `gxEyesLookOver` in `W3DView.cpp`, numbers in `GXEyesRule.h`. Client only.
- Rule tests `test-eyes-rule.yml` and `test-drive-rule.yml` pass. Both real builds load save 44.
- Seen in save 44 on the hidden desktop (`tj-views`, `tj-hill`, `tj-drive`): eight vehicles' views straight and to the side; Technical, Combat Bike and Quad Cannon drive, turn, reverse
  and shoot, and the Technical takes a normal order after it; a Crusader up a hill until the game's own cliff, and back. In the older test build with the same driving code: a Crusader and
  an Overlord between the buildings of a base (`tk-base`).
- A slope that looks open can still be a cliff for the game: no tank gets up there by an order either.
- **Not tried:** the engine sound, a replay, a skirmish, a destroyed bridge, EMP, the 30-step build beyond loading.
- Field Desk shows the three tank rows by itself once this build is staged (it reads the keys from the exe).
- **Never merge or stage** `all-in-one-tanks-probe` or run `52103129535`.

### Soldiers and bridges (`soldier-bridge`)

```bash
git -C C:/dev/gx diff 4efdabd e1088f0    # one file, GXPlaySoldier.inl
```

- Found on 2026-12-27 while testing tanks: **in `all-in-one` (and `vanguard-0997`, `all-in-one-girl`) a played soldier can get stuck at the first plank of a bridge.** Nothing else is affected.
- The path grid joins the ground and a bridge in one row of cells only, and `Pathfinder::updateLayer` refuses the first steps. Now the code looks up to six cells ahead
  in that row, and sets the layer itself.
- Merges into anything that has the soldier. Seen: a Ranger over the big bridge of save 44, in the tank test build with the same code. Both real builds load the save.

### Driving tanks (`drive-tanks`)

```bash
git -C C:/dev/gx diff 4efdabd 2c2d5f0
```

- The user tried the soldier and asked for it on 2026-12-27: stage `all-in-one-tanks` (above), not this branch. Built in the night of 2026-12-27 on "please continue and take decision for me".
- Design, and what became different: `docs/superpowers/specs/2026-12-27-drive-tanks-design.md`. New: `GXDriveRule.h` (rule test `test-drive-rule.yml` passes), `GXDriveTank.inl`.
  GameLogic changes, so the simulation id changes; save 44 from before still loads.
- Seen in save 44 on the hidden desktop: Crusader, Overlord, Humvee, Marauder, Tomahawk, Quad Cannon, Avenger, Mega Marauder, E100, Combat Bike in their seats, most of them driving
  or shooting; own soldiers step aside, rebels get run over, a wall stops the tank or it slides along; Crusader over a bridge and back in reverse, Overlord over another one;
  the tank destroyed while driven; pause; the three settings; soldiers as before. No crash.
- **Not tried:** the engine sound, a replay, a skirmish, a destroyed bridge, EMP, the 30-step build beyond loading.
- **Never merge or stage** `drive-tanks-probe` or its runs (`51999070070`, `52001078562`, `52001981461`, `52003557789`, `52003751648`, `52005115749`, `52006372807`, `52007878146`,
  `52009486217`), nor the older `drive-tanks` and `soldier-bridge` runs `52003756135`, `52003760941`, `52003765496`, `52003770153`, `52006378598`, `52006383155`.

### Vanguard 0.9.97 (`vanguard-0997`)

```bash
git -C C:/dev/gx diff b8c2120 182260f    # what 0.9.97 adds to all-lists
git -C C:/dev/gx diff v0.9.97 182260f    # everything of ours on top of 0.9.97
```

What it brings: Continue after a won mission no longer starts the next map as the menu's backdrop; units keep a mission's attack priorities
after a load; the save menu never works from an outdated list; a flashing unit gets its right colour back; a weapon a mod forgot to load
no longer crashes (`FireWeaponCollide`); sign-in and lobby work.

- **The user's rule for this merge: our code first.** Only `GXSpectatorHud.h` and `GXSpectatorHud.inl` clashed. 0.9.97 has its own player look for
  solo maps, with the same `PlayerHudInSoloMaps` line as ours. Ours stayed: setting, rule, seat, XP with its target. Theirs goes by a flag the
  Skirmish menu sets, which a loaded save no longer has. That flag (`InGameUI::isSoloMapFromSkirmish`) is still in the code; nothing reads it for the HUD.
- **Taken from 0.9.97 there:** its 64-bit formatter for money and XP (`groupedAmount`, `xpKey`, `TeamTotalKey`), because ours read money above
  2,147,483,647 wrong. Our income per second (`rate`) stays.
- The other eight files both sides changed merged by themselves. Our lines in them were compared before and after: the same.
- **Never merge or stage `vanguard-0997-probe`** or the cancelled runs `51967595425`, `51967599722`, `51967604163`.
- `ring-looks` `c908b8a` is not in it; it is in `all-in-one`.

### Soldier guns and the First Person page (4, step 3)

```bash
git -C C:/dev/gx diff 9509ed0 9be27e6
```

- Design: `docs/superpowers/specs/2026-12-27-soldier-guns-and-first-person-settings-design.md`. Drawing and menu only: no GameLogic file is changed.
- `GXFirstPersonRule.h` (the 16 settings) and `GXGunRule.h` (which gun, how it moves) have no engine types; `test-gun-rule.yml` on fork `main` passes.
- `GXFirstPersonPanel.inl` is in `OptionsMenu.cpp`. Accept replaces only its own lines of `GXHud.ini`, through the same safe swap as the HUD settings.
- `GXGunModels.h` (1.2 MB) is written by `scripts/gxguns/make_guns.py`. Our own models; woshibide's have no licence and were not used.
- `W3DSoldierGun.cpp` is called in `W3DView::draw` just before `W3DWorldSeam::pop()`.
- Seen in save 44 at 2560 x 1600: 14 soldiers hip and aim, shooting and reloading of five of them; the page:
  grey rows, Accept, Defaults, Cancel, Esc, and the effect of First person off, gun off, play at once, no cross, no health, no help, closer stays,
  width. About 90-98 pictures a second with the gun, 100 without. **Not tried:** the page from the main menu, other screen
  shapes, the effect of always run, mouse up looks down, mouse speed, gun size,
  play off, gun moves, kick and scope off (each has its line in the code, nobody has seen it), a soldier in a building, night and snow maps.
- **Never merge or stage** `soldier-guns-probe`, or the older runs `51987068959`, `51989218531`, `51989229411`.

### Strike plan (5) and the money box

```bash
git -C C:/dev/gx diff 182260f b6ae8a8    # the money box
git -C C:/dev/gx diff b6ae8a8 9509ed0    # the strike plan
```

- **Strike plan.** Design: `docs/superpowers/specs/2026-12-26-pilot-assist-design.md`. PilotAssist lets the player mark every target; the user wanted
  the planes to do it, so ours picks them. The sharing and the jet's list are after PilotAssist, named in the files.
  - `GXStrikePlanRule.h`: the rule, no engine types; `test-strike-plan-rule.yml` on fork `main` passes.
  - `GXStrikePlan.inl` (in `JetAIUpdate.cpp`) is part of the simulation: the simulation id changes. `gxFlyStrike` runs once a tick for every jet and
    returns at once without a list. A new order of the player or a script drops the list (`aiDoCommand`).
  - `MSG_GX_STRIKE_PLAN = 1964`, at the end of `MessageStream.h`. **A replay with it has not been tried.**
  - `GXStrikeKey.h` (in `MetaEvent.cpp`): K is this key only while jets with ammo are selected, so a K on a button of anything else still works.
  - The list is not in the save file. Saved and loaded in the middle: each jet finished the target it was on.
- **Money box** (`GXSpectatorHud.inl`): it was drawn after every window, so it lay over LOAD GAME. Now it is not drawn while a window of the game
  menu covers it.
- **Never merge or stage** `strike-plan-probe`, `money-box-probe`, or the older strike plan runs `51971884894`, `51971889053`.

### All three lists (`all-lists`)

**All three lists are in one build now.** Fork branch `all-lists`, commit `b8c2120` = your `try-all` `663275b` (lists 1 and 2, Full Salvage)
+ `play-soldier` `30ae05f` (this list). `try-all` itself was not touched: go on from `all-lists`, or merge it into `try-all`.

**What to check:**

```bash
git -C C:/dev/gx diff 663275b b8c2120   # all that is new for try-all
git -C C:/dev/gx diff 2259c49 4fe8d96   # of that: items 1 to 3
git -C C:/dev/gx diff 4fe8d96 6ba8174   #          the unit's eyes
git -C C:/dev/gx diff 6ba8174 30ae05f   #          play a soldier
git -C C:/dev/gx show b8c2120           #          what the merge itself had to change
```

The merge had two clashes. `InGameUI.cpp`: both sides kept. `W3DShroud.cpp`: both sides kept, and one real change on top. The smooth fog edge
(list 2) draws its own picture of the shroud, so the ground past the playable area would have been black again in photo mode and in a unit's
eyes. It now takes only the playable cells there (`buildLow` in `W3DRemasterSmoothShroud.h` has two new arguments; a check was added to
`tests/gx/battlefield_looks2_core_test.cpp`).

**The pair to stage** (both of commit `b8c2120`; each loads `00000044.sav` without a crash):

| Steps | Folder | exe SHA-256 starts |
|---|---|---|
| 60 | `C:\dev\gx-artifacts\51962478092\generalszh-win64` | `262CCE99` |
| 30 | `C:\dev\gx-artifacts\51962482338-30steps\generalszh-win64` | `2B42829C` |

`ring-looks` `dc4cd1e` (newer than this pair, not in it) merges into `all-lists` without a clash (`git merge-tree`, 2026-12-26).

**Smaller pairs, without list 2:** with the soldier (`30ae05f`) 60 = `51957111779` (`0F7A211E`), 30 = `51957115816-30steps` (`CE64969A`);
without the soldier (`6ba8174`) 60 = `51945185499` (`C5E5A8DC`), 30 = `51945192129-30steps` (`855BF523`); without the unit's eyes (`4fe8d96`)
60 = `51920317779` (`64B768E9`), 30 = `51920321590-30steps` (`5CC4F163`). All in `C:\dev\gx-artifacts\<run>\generalszh-win64`.

**Do not stage** the older runs `51915778158`, `51915782508`, `51918869306`, `51918874661` (older Ctrl+J), `51929242086`, `51939986818`,
`51939991439`, `51941399000`, `51941406198` (older eyes), `51955121535`, `51955135161` (older soldier). **Never merge or stage `list3-probe`, `unit-eyes-probe`,
`play-soldier-probe` or `all-lists-probe`.** (The last two have a `turn <right> <down>` step for the mouse, which the skill's step player lacks.)

**Worth a hard look:**

- Item 1 changes the simulation, so the simulation id changes: a replay made before it may run differently.
- `ControlBarMultiSelect.cpp`, `populateMultiSelect` (3): the first transport's own button goes into its usual slot, or the
  last free one when that is taken. If no slot is free there is no button, as before.
- `GXEvacuate.h` (3): with only some of the group carrying people it selects those, gives the order and puts the selection
  back, as the load-up key does. When everybody in the group carries somebody it is the retail order, unchanged. The reason: the retail
  order makes every flying helicopter in the group stop and come down (`AIGroup::groupEvacuate`), also an empty one.
- `MetaEvent.cpp` (2): the new key gives way to any other key on Ctrl+J, like the others. Its row for the Field Desk's key
  list is `GXIdleAircraftKey`. Nobody has checked that Field Desk shows it.
- `W3DShroud.cpp`, `render` (4): while photo mode or the unit's eyes are on, only the cells of the playable area are copied, over a
  texture that is clear all over. That shows the ground outside the playable area. Unexplored ground inside stays black.
- `W3DWater.cpp` (4): in the same two modes the sky sits 14 degrees lower.
- `W3DScene.cpp` (4): the soldier or aircraft you look out of is not drawn, only while you are in its eyes.
- `GXPlaySoldier.inl` (4, step 2) is part of the simulation: every tick it moves the played soldier itself, before the game's own look at who
  stands where, and fires with the game's own weapon functions. The rule numbers are in `GXFootRule.h` (`test-foot-rule.yml` on fork `main` passes).
- `MessageStream.h` has a new order at the end, `MSG_GX_PLAY_SOLDIER = 1963`, for the replay. **A replay of such a match has not been tried.**
- `AIUpdate.cpp`: the played soldier looks for no enemies, does not fire back by itself and does not step aside.
- `AIPathfind.h`: `getObstacleID` is no longer inline, so that `GameLogic.cpp` can use it.
- The unit's eyes only move the camera and the ear, and give no orders. Space pauses the match, as photo mode does. Not in a match against people.

## How they work

- **A unit's eyes (4).** Select one or more units, press Ctrl+E. The battle goes on. Change the key with
  `GXUnitEyesKey = CTRL+KEY_E` in `CommandButtonHotKeys.ini`; `UnitEyes = 0` in `GXHud.ini` switches it off.

  | Do | What happens |
  |---|---|
  | Mouse | Look around |
  | Right button, held | Look closer |
  | Wheel | Step back behind the unit, and in again |
  | Left click, D or Right; A or Left | The next or the previous unit you selected |
  | Space | Stop the battle, or let it run |
  | F12, H | Take a picture; show or hide the help |
  | Esc or Ctrl+E | Back to the game, with the camera at the unit |

  A unit that climbs into something: you look from what carries it. A unit that dies: "Unit lost", then the next one you selected, or
  back to the game after 2 seconds.

- **Play a soldier (4, step 2).** In a soldier's eyes (Ctrl+E) press E. Missions, challenges and skirmish only. `PlaySoldier = 0` in
  `GXHud.ini` switches it off.

  | Do | What happens |
  |---|---|
  | W A S D | Walk, at the soldier's own speed in the game |
  | Shift | Run, half as fast again, only ahead |
  | Space | Jump. Held while walking: over a fence or a sandbag wall |
  | Left button, held | Shoot with the soldier's own weapon: its range, its shots, its reload |
  | Right button, wheel | Look closer; step back behind the soldier |
  | P | Stop the battle, or let it run (Space jumps now) |
  | E | Let the soldier go: it stands there and takes orders again |
  | Esc or Ctrl+E | Back to the game |

  The cross is red on an enemy in reach, orange on one too far away, green on your own side (then it does not shoot), and white on
  anything else. Bottom left: health and shots left. Enemies shoot at the soldier as at any other, and tanks run it over.
  No crouching, no abilities (capture, hack, bombs).

- **Drive a tank (4, only in `drive-tanks`).** In a tank's or a car's eyes (Ctrl+E) press E. `DriveTanks = 0` in `GXHud.ini` switches it off.

  | Do | What happens |
  |---|---|
  | W, S | Ahead, back at half speed. Letting go rolls out |
  | A, D | Turn the hull. Tracks turn on the spot, wheels only while rolling |
  | Mouse | The turret follows, at its own speed: the ring is where you look, the cross where the barrel points |
  | Left button, held | Shoot as soon as the barrel is there. A gun that cannot turn: the whole tank turns there first |
  | Right button | The gunner's sight, with the distance and the range |
  | Space, P | Brake hard; stop the battle or let it run |
  | Wheel | Behind the tank, and in again |
  | E, Esc | Let the crew drive; back to the game |

  Not: what must unfold first (Nuke Cannon, Scud Launcher), walkers, hovercraft, boats, aircraft, dozers and supply trucks. On the First Person page: drive tanks, start behind it, mouse steers.

- **Evacuate (3).** Select tanks and full transports together: the Evacuate button is there, with its own letter (V in
  Chaos). It is grey while nobody is on board.
- **Ready aircraft (2).** Ctrl+J selects a parked jet that is loaded and has nothing to do, or anything that hovers and has no order, and
  moves the camera to it. Parked jets come first. Again = the next one. Change it with `GXIdleAircraftKey = CTRL+KEY_J` in `CommandButtonHotKeys.ini`.
- **Point defense (1).** Nothing to press.
- **Strike plan (5).** Select jets, point at a group of enemies, press K. They share every enemy within 150 of the mouse that you can see and they can
  hit: the one under the mouse first, then what shoots at aircraft, vehicles, soldiers, other buildings. Each gets the missiles that destroy it, then
  the jets fly home. A red circle flashes and a line says "Strike: 5 targets, 8 shots"; grey circle = nothing there. A new order stops it.
  Works for missile jets, one-bomb jets and the Laser Stealth Fighter, also mixed; not for the two MiG Bombers, the Spectre, Kirovs and helicopters.
  Key: `GXStrikePlanKey = KEY_K` in `CommandButtonHotKeys.ini`. Circle: `StrikeCircle = 150` in `GXHud.ini`, 0 = off. Not in a match against people.

## What was seen

In save 44, on a hidden desktop (`C:\dev\gx-hidden-test\runs`, the folders with `l3-`):

- **Evacuate (3).** Humvee with two Rangers + a Crusader + a flying Comanche selected: the button showed, V let both
  Rangers out, the tank and the Comanche stayed where they were, all five stayed selected.
- **Ready aircraft (2).** Two Raptors on an airfield: Ctrl+J picked one, then the other, then the hovering aircraft (54 ready in all),
  and the camera went along. If a hovering aircraft is selected already, it goes on from there, not back to the jets. An Aurora was ordered too but did not
  show up among the parked jets; not looked into (it may not have been finished). The first version missed the Comanche: Chaos gives it a Chinook's AI, not a jet's.
- **Point defense (1).** Six rocket soldiers against three Avengers: the lasers skipped a dead rocket 65 times in one fight.
  How many more live rockets they hit was not measured.
- **A unit's eyes (4).** Ranger, Crusader, Comanche and a Dragonfly: the view, the right button, the wheel, the next unit, a Ranger
  climbing into a Humvee, a tank turning, the loss of a unit (to the next one, and back to the game when none is left). In a quiet base
  about 150 pictures a second of 165; in a fight it dropped to about 35, and the normal camera showed 22 to 32 right after it.
  Not tried: a parked or flying jet, the sound, a map with another edge.
- **Play a soldier (4, step 2).** Ranger and rocket soldier: walk, run, sideways, back, jump, along walls, over a sandbag wall, shots at the ground
  and at people, the reload, from behind, stop the battle, take a picture, let go and take over again, death (run over by a tank).
  Damage, on neutral tanks nobody else shot at: rifle 370 to 348 health, rockets 370 to 269.
  Found and fixed on the way: nearly every fence is 10 high and the first version got over 9; bullets did nothing to neutral things.
  Not tried: a replay, bridges, a soldier picked up by a transport, a save right after, Contra.
- **All lists in one build** (`all-lists-probe`, folders `allA` to `allE`): photo mode and a Comanche's eyes at the map's edge (clear ground, and the black
  comes back afterwards), the soldier shooting in a tank battle with the new fires, wrecks and flying turrets, a closed patrol route, the guard
  circle and its flash, Ctrl+V, Evacuate for a mixed group, Ctrl+J twice and Ctrl+E on that aircraft. No crash. Factory pictures and orders into the
  fog were not tried again in this build. Picture: `previews/vanguard-all-lists-battle.png`.
- **With 0.9.97** (`vanguard-0997-probe`, folders `allA` to `allK` from 22:35 on): everything of the line above again, and factory pictures, the Scud Storm
  countdown, Tab (the game's own window), the game menu, a new save and a load from the save menu. No crash. Not tried: Continue after a won
  mission, a skirmish, the main menu, a replay.
- **Strike plan (5)** (`strike-plan-probe`, folders `strikeC` to `strikeH`): two Raptors from an airfield destroyed two of four tanks and hurt a third, then
  flew back; two Raptors destroyed five tanks, three of them damaged before, with eight missiles; two Auroras took a tank and a barracks; three Laser Stealth
  Fighters took three tanks and kept 43 of 60 shots each; a Raptor and an Aurora in one selection shared a mixed group, the Comanche with them stayed. A move order
  stopped it, a save and load in the middle worked, no crash. Found and fixed: the Laser Stealth Fighter's gun misses a part, 15 shots a tank were too few.
  Not tried: a replay, the airfield destroyed in the middle, an enemy that moves, MiGs, a carrier. Picture: `previews/vanguard-strike-plan-ingame.jpg`.
- **Money box**: normal play shows it, the save menu and Options are free of it (folder `moneyM`).
- **Known, older than 0.9.97** (the same in `all-lists`): the logo in the game menu is pink and mirrored on the hidden desktop. Whether the user's own
  game shows that logo is not known.
- **Known (step 2):** walls are as wide as the game's path grid says (squares of 10), so a soldier may stand a little inside a thin wall
  or stop a little before one. The hands are empty: no gun shows in the soldier's own view.
- **Known:** from a Comanche near the map's edge a thin black sliver shows past the last ground. Not the sky, the water or an object;
  what draws it was not found.

## First person: can we?

**Yes, for soldiers, in single player and skirmish.** `woshibide/generals` did it on GeneralsX, the engine our Vanguard comes
from: select one soldier, press V, and walk (WASD), run, jump, crouch, aim and shoot with that soldier. Read, not played.

- **Size:** about 1,300 lines of engine code, most of it in new files that can come over nearly whole. About 20 small hooks
  in old files do not fit our build and must be placed by hand (tried with `git apply --check`).
- **Not in it:** tanks, jets and other vehicles, and games over the network.
- **The guns in the hands:** 41 models in another repo of theirs. That repo states no licence, so we do not take them. Without
  them the hands are empty; ask the author, or make our own.
- **The other one,** DoMiNaToRuk2/ZH-First-Person, is a separate game with 22 missions of its own. Good to play as it is; harder to
  take from. Its source is a zip on its release page and was not read.

Our plan, each step playable by itself:

1. **Look through a unit's eyes: BUILT 2026-12-26 (Ctrl+E).** The camera sits on the unit and the mouse looks around, while the
   battle goes on. Built on photo mode's free camera. Works for tanks and jets too. It only moves the camera and gives no orders.
2. **Play the soldier: BUILT 2026-12-26 (E in a soldier's eyes).** Walking, sliding, jumping and climbing are after woshibide's code; speed and
   shooting are our own, on the game's own weapons. It changes the simulation and adds an order to the replay format.
3. **Guns in the hands, and tanks.** Only if 2 is fun.

V alone is taken by Evacuate in Chaos, so the key will be another one.

## Looked at and left out

- Map search and favourites, idle worker key, camera tilt, a faster pathfinder, the tunnel guard crash check: already in Vanguard.
- Docking over mines (TheSuperHackers PR 3823): probably covered already by the overlap check; not proven.

## Checks for the user (play a match)

| Check | Do | Good when |
|---|---|---|
| L1 | Box two tanks and a Humvee full of Rangers, press V | Only the Rangers get out; the tanks keep doing what they did |
| L2 | The same with a flying Comanche in the group | The Comanche does not stop or come down |
| L3 | Press Ctrl+J a few times with jets on the airfield | It walks through the parked, loaded jets; not the ones reloading |
| L4 | Avengers under a wave of rockets | Lasers stop more rockets than before (hard to see, no crash is enough) |
| L5 | Select a tank, press Ctrl+E, look around, turn the wheel, press Esc | You see the battle from the tank; Esc brings the normal game back at the tank |
| L6 | Select three soldiers who are fighting, press Ctrl+E, left click | You go from one to the next; when one dies you get "Unit lost" and the next one |
| L7 | Press Ctrl+E on a jet and send it off first | The view flies along and does not shake (nobody has tried this) |
| L8 | Ctrl+E on a Ranger, press E, walk to an enemy with W, hold the left button | It walks, the cross turns red, it shoots and reloads |
| L9 | Walk into a building, then along it; hold Space at a sandbag wall | It slides along the building and climbs over the wall |
| L10 | Press E again, then Esc, and give the soldier a normal order | It obeys as before |
| L11 | Watch the replay of that skirmish | The soldier does the same again, the match ends the same (nobody has tried this) |
| L12 | Select four Raptors, point at a group of tanks, press K | They share the tanks, hit them in one go and fly home |
| L13 | The same with Auroras, and with Laser Stealth Fighters | One bomb a target; the lasers go from tank to tank |

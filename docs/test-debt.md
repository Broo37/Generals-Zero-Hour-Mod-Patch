# Test debt: what is built but not yet seen in a match

Last update: 2026-12-27. One line per thing. Tick the box when you have seen it; write a word next to it when it
looks wrong (or press F12 in the game: the diary gets a mark).

"Hidden test" means Claude saw it in a loaded save on the invisible desktop. That is not the same as your match.

## 1. Our Vanguard build, in the game now (try-all-ring-looks 7c5544f, 60 steps)

These are the ones that matter most: they are in the game you play today.

| # | Thing | What to look at | Hidden test | You |
|---|---|---|---|---|
| 1 | Objective list | Tab at the first caption; Alt+O or a click opens it; click a line with a blue time and the camera goes there | passed | seen 2026-12-26, "feeling okay" |
| 2 | Objective list: a second objective | When the mission gives a new main objective, the old one gets a tick | passed | [ ] |
| 3 | Objective list: switch off | Field Desk "Objective list" off, then no tab in the mission | not run | [ ] |
| 4 | Guard Close (Ctrl+G, then click) | Units guard the spot | passed | [ ] |
| 5 | Guard orders: never move | Field Desk "Guard orders" = never move; guarding units stay on their spot when enemies come | passed (stood still) | [ ] |
| 6 | Guard orders: never chase | Guarding units shoot but do not run after the enemy | NOT proven | [ ] |
| 7 | The plain Guard button | Unchanged when Guard orders is on "as the game does" | not run | [ ] |
| 8 | GLA girl | Notes for building done, under attack, unit lost, idle builder, rank up | passed | seen 2026-12-26 |
| 9 | China girl | One match as China: her face and notes | cannot be run | [ ] |
| 10 | USA girl + greeting at match start | Her greeting line in the first seconds | passed | [ ] |
| 11 | Girl voices | Not too loud, not too often | cannot be run (no sound) | [ ] |
| 12 | Her tips | "Money piling up" and "idle builders" cards: useful or annoying? | passed | [ ] |
| 13 | Victory report card | After a win: whole girl + time, lost, destroyed | passed | [ ] |
| 14 | Mission subtitles | The words of a mission voice line under the screen | passed | [ ] |
| 15 | EVA's words | "Unit lost" and the like as a line of text | passed | [ ] |
| 16 | Attack alerts | Edge arrow to the fight; Space goes there; second front is told | passed (arrow) | [ ] |
| 17 | Attack alert mark on the radar | Mark in the right spot on a map that is not square | not run | [ ] |
| 18 | Strike warnings | 60 s warning + red ring where the enemy power lands | not run | [ ] |
| 19 | Range rings | Select a unit: its ring; hold the key: all rings; ground and air colours | not run | [ ] |
| 20 | HUD row | Income per second, rank marks, pictures for words, power bar | not run | [ ] |
| 21 | Tooltips | A colour per part, small pictures | not run | checks 12-17 open |
| 22 | Mods list | MODS button on the main menu lists what is loaded | not run | checks 7-10 open |
| 23 | Keys list | Field Desk Keys page shows the game's real keys | not run | checks 1-5 open |
| 24 | Whole-game font | Font row in Field Desk changes the font in the game | not run | [ ] |
| 25 | Flight recorder | F12 makes a picture + a MARK line | passed | used 2026-12-26 |
| 26 | Full Salvage upgrade | Field Desk switch on; a GLA Black Market shows the button; buy it ($4000, 60 s): Technical, Marauder, Quad Cannon get full guns at once, new ones too; a Radar Van is unchanged | passed (effect + button; buying by click not tried) | [ ] |
| 27 | Field Desk Restart button | Bottom bar, right: press it, the window closes and a new one opens in a few seconds | Claude's own restart command works; the button itself not pressed | [ ] |
| 28 | Ring looks | Field Desk: Ring look Lite or Busy; your own rings have your side's look, enemy rings stay plain | passed (all six looks) | [ ] |
| 29 | Remastered effects, rounds 1 and 2 | Fire, scars, craters, turrets flying off, limp bodies, wind, tracers, round fog edge; switches on Field Desk's Battle effects page | passed (seen drawn) | [ ] |
| 29b | Reforged items | Pictures over busy factories, Ctrl+V load up, moving aim circles, right-click a building's dark picture in the fog, close a waypoint route on its first point for a patrol | passed (each seen once) | [ ] |
| 29c | Field Desk Aim circles row | Settings, Game screen, under Ring look: the row shows a small picture, a click opens it large; switch off, start a match, aim Guard: the game's plain circle; switch on: the moving gold circle | not possible hidden | [ ] |
| 29d | Tooltip cards (needs the tooltip build staged + Build pressed in Field Desk) | Hover a unit's build button in a factory: header with kind mark, name, stopwatch + time, money + cost; GND / AIR badges; four bars with a crown on the best; green tick / red cross lines. Switch "Tooltip cards" off in Field Desk, restart the game: the old tooltip. An upgrade's tooltip is unchanged | seen in a loaded save (5 units, 2026-12-27) | [ ] |
| 29e | Her comment on the tooltip card (needs the build with tooltip-girl staged) | Hover a unit's build button: your faction girl's explaining face and one line under the card; the line fits the unit (the crowned one is called the best; "cannot hit aircraft" where true). Switch "Her comment on the card" off in Field Desk, restart the game: the card without her | seen in a loaded save (USA girl, 5 units, 2026-12-27) | [ ] |
| 29f | Tooltip card size (needs a build with tooltip-tight staged; NOT staged yet) | Field Desk > Settings > Game screen > Tooltip card size: try Large, Tight, Compact, Small (restart the game after each). S1 each looks as named, nothing cut off; S2 an upgrade's or power's tooltip keeps its full width after a card was shown; S3 GND / AIR are a tank and a plane picture, the one it cannot hit is dim and struck through | [ ] |

Known small things, not fixed: the attack label at the left edge shows through the open objective list; two
alert labels can sit on top of each other; a transmission line has an empty square that reads like a job.

## 2. Built, not in your game yet (another chat checks and stages these)

Not your debt until they are staged. Listed so they are not forgotten.

| Thing | Where | State |
|---|---|---|
| From Zero Hour Reforged: orders into the fog, photo mode, patrol routes, moving aim circles and more | docs/vanguard-borrow-from-reforged.md | built, hidden test, not staged |
| From Zero Hour Remastered: 9 battlefield looks | docs/vanguard-borrow-from-remastered.md | built, hidden test, not staged |
| List 3: point defense fix, Ctrl+J ready aircraft, mixed Evacuate, look through a unit's eyes, play a soldier | docs/vanguard-borrow-list-3.md | built, hidden test, not staged |
| Chaos Vanguard Bar (sharp bottom bar) | branch vanguard-bar | test build, never seen |

Everything of the three lists is in one build with your tooltip cards and ring looks since 2026-12-27 (fork branch `all-in-one`, exe `855318CB`), so one staging
brings all of rows 70 to 92.

Your tests once they are staged. The codes (L, R, B) are the full checks in the document of each list.

| # | Thing | What to do and look at | Checks | Hidden test | You |
|---|---|---|---|---|---|
| 70 | Play a soldier | Select a Ranger, Ctrl+E, then E. Walk to an enemy with W, hold the left button: the cross turns red, it shoots and reloads | L8 | passed (hit a neutral tank) | [x] "feels good" (2026-12-27) |
| 71 | Play a soldier: walls | Walk along a building; hold Space at a sandbag wall and it climbs over | L9 | passed | [ ] |
| 72 | Play a soldier: let go | E, then Esc: the soldier takes normal orders again | L10 | let go passed, the order not tried | [ ] |
| 73 | Play a soldier: replay | Watch the replay of that match: the same moves, the same end | L11 | not run | [ ] |
| 74 | Play a soldier: is it fun? | Your word decides on step 3 (guns in the hands, tanks) | - | - | [x] "feels good" (2026-12-27) |
| 75 | A unit's eyes | Ctrl+E on a tank, on three fighting soldiers (left click = the next one), on a flying jet | L5-L7 | passed (the jet not tried) | [ ] |
| 76 | Evacuate, mixed group | Two tanks, a full Humvee and a flying Comanche selected, V: only the Rangers get out | L1, L2 | passed | [ ] |
| 77 | Ready aircraft | Ctrl+J a few times: walks through the loaded jets | L3 | passed | [ ] |
| 78 | Point defense | Avengers under a wave of rockets: no crash, more rockets stopped | L4 | passed | [ ] |
| 79 | Factory pictures | Pictures, bar and "x5" over your factories; superweapon countdown; frame rate | R1-R5 | passed (upgrade picture and frame rate not) | [ ] |
| 80 | Load up | Soldiers near a Humvee, Ctrl+V: they get in | R6-R8 | passed (Chinook not tried) | [ ] |
| 81 | Moving aim circles | Guard, powers, superweapons: right size, right colour, flash on the click | R9-R13 | passed (frame rate not) | [ ] |
| 82 | Orders into the fog | Click a dark enemy building with tanks: they go and attack it | R14-R17 | orders passed, the click not tried | [ ] |
| 83 | Patrol routes | Alt and three clicks, Alt-click the first point again: they go round | R18-R21 | passed (big groups, jets not) | [ ] |
| 84 | Photo mode | Ctrl+P: fly with the mouse and W A S D, F12, Esc | R22-R27 | passed (real mouse not) | [ ] |
| 85 | Battlefield looks | Scars, craters, wrecks, turrets, helicopter dust in a big battle; water map; snow map; frame rate | B1-B11 | mostly passed | [ ] |
| 86 | Busier enemy AI (off by default) | `BusierEnemyAI = 1` in a skirmish: the enemy keeps coming | B12 | not run | [ ] |
| 87 | Vanguard 0.9.97: Continue | Win a campaign mission, press Continue: the next mission starts, not the menu | - | not run | [ ] |
| 88 | Vanguard 0.9.97: saves | Save, load and overwrite in the game menu; load an old save (it warns about another build, that is normal) | - | save and load passed, overwrite not tried | [ ] |
| 89 | Game menu looks | Esc: is the logo on top pink and mirrored? In Save/Load: LOAD GAME is free now, no money box over it | - | money box fixed, logo seen pink | [ ] |
| 90 | Strike plan | Select jets, point at a group of enemies, press K: they share the targets, hit them in one go, fly home | L12, L13 | passed (replay, MiGs, moving enemies not tried) | [ ] |
| 91 | Soldier guns | Ctrl+E on a soldier: right gun, good size? E and shoot: kick, fire, reload. Right button: sights, on a Pathfinder the scope. Try a Ranger, a rebel, a Mini-Gunner, a rocket soldier | L12, L13 | passed (snow, night, buildings not tried) | [ ] |
| 92 | First Person page | Options, FIRST PERSON (top right), from the main menu and in a match: change mouse speed, gun size, always run, mouse up looks down; Accept; does it do what it says, and is it still set after a restart? | L12, L13 | passed in a match; main menu and those four not tried | [x] "on menu approved" (2026-12-27) |

All of these are in your game now (`all-in-one-tanks`, staged on 2026-12-27).

| # | Thing | What to do and look at | Checks | Hidden test | You |
|---|---|---|---|---|---|
| 93 | Soldier over a bridge (`soldier-bridge`) | Play a soldier, walk over a bridge and back. In `all-in-one` without this fix they can get stuck at the first plank | - | passed | [ ] |
| 94 | Drive a tank or a car | Ctrl+E on a Crusader, a Quad Cannon or a Technical, then E: W S A D, Space brakes, the mouse turns the turret, left button shoots, right button is the sight. Does the speed feel right? | - | passed | [ ] |
| 95 | Drive: sound | Do you hear the engine when it drives, and does it stop when the tank stops or you press E? | - | cannot be heard | [ ] |
| 96 | Drive: in your base | Between buildings, up a hill, over a bridge; does it get stuck? E gives it back to its crew | - | passed | [ ] |
| 97 | Drive: settings | Options > FIRST PERSON, bottom row: start behind it, mouse steers. Which do you like? | - | passed | [ ] |
| 99 | Drive: what you see | Quad Cannon, Technical, a tank going uphill: the eyes rise a little when your own gun hides the aim. Smooth, or does it bother you? | - | passed | [ ] |
| 98 | First person settings in Field Desk (`field-desk-first-person`) | Field Desk > Settings > First person: change Mouse speed, play, Options > FIRST PERSON shows the same; change a box there, ACCEPT, quit: Field Desk shows it | launcher tests passed | passed, both ways | [x] "on menu approved" (2026-12-27) |
| 100 | Building bar (`hud-pictures`, staged) | A dozer or worker puts something up: a bar with the time left in place of the percent; grey with a pause mark when nobody builds. Size and colours right? Does a GLA worker show it too? | rule test passed | passed with a dozer | [ ] |
| 101 | Queue over the radar | Order units in two factories, put up a building: pictures over the radar, soonest first. Click = camera there, right click = the newest is cancelled and paid back | rule test passed | passed (unit pictures, an upgrade cancelled) | [ ] |
| 102 | Pick a kind | Drag a square over mixed units: one picture a kind in the unit box. Click = only that kind stays, Shift+click = that kind leaves. Try it with an angry mob too | rule test passed | passed, not with a mob | [ ] |
| 103 | Superweapon pictures (`hud-pictures`, staged) | Top right: yours, allies and enemies under their own heading; time left, READY or OFF. Click one of yours = camera there. Size right? | rule test passed | passed (yours and enemies; no allies) | [ ] |
| 104 | Powers three a row (`hud-pictures`, staged) | Bottom right over the star button. Click and hotkeys work? Buy a new power: it goes on at the end, the others stay. F10 hides and brings it back | rule test passed | passed by mouse, 11 and 13 powers | [ ] |
| 105 | Select buttons (`hud-buttons`, not staged) | Right of the commands: army, soldiers, tanks, aircraft. Click = next one without an order, Shift+click = all of those, right click = everyone of the kind. Is the gold number right? Do guards stay out of it? | rule test passed | passed | [ ] |
| 106 | "!" button (`hud-buttons`, not staged) | Between the wrench and the chat button. In a fight it beats red; click = camera there, again within 3 seconds = the fight before | rule test passed | passed with one fight | [ ] |

## 3. Mission maps (in both Maps folders)

| # | Map set | What to look at | You |
|---|---|---|---|
| 30 | USA11 Chaos Laser - Soft | checks 7-8 | [ ] (1-6 passed) |
| 31 | USA11 Soft: Air Force, Super Weapon, Armor | Not played yet | [ ] |
| 32 | USA12 Chaos Laser - Soft | GLA waits 20 min, no toxin missile clock, 20 min between Scud Storm / Karl gun shots (checks 1-7 in docs/usa12-soft.md) | [ ] (you said "go build" for the other generals, no word on the single checks) |
| 32a | USA12 Soft: Air Force, Super Weapon, Armor (built 2026-12-26) | Not played yet. Restart the game, new match: the copy loads, and the same checks 1-7 | [ ] |
| 32b | GLA04 Chaos Stealth Ver2, a fresh game (win fix, docs/gla04-win-fix.md) | The sentry guns around the west Strategy Center still shoot and can be destroyed; the mission does not end while a real USA building stands | [ ] (old save: win banner shown 2026-12-26) |
| 32c | GLA04 Chaos Demolition, Toxin, Salvage (same win fix) | Not played yet: the win banner comes when the USA base is gone | [ ] |
| 33 | China06 plant swap, Infantry | The War Factory stands where the Kwai plant was (check 9) | [ ] (Tao passed) |
| 34 | Play as Tao (China Nuke) | checks 1-7 | [ ] (8 passed) |
| 35 | Play as Infantry | checks 1-8 | [ ] |
| 36 | Play as Demolition | checks 1-9 | [ ] |
| 37 | Play as Toxin | checks 1-8 | [ ] |
| 38 | Play as Air Force | checks 1-8 | [ ] |
| 39 | Play as Super Weapon | checks 1-8 | [ ] |
| 40 | Play as Armor | checks 1-8 | [ ] |
| 41 | Play as Salvage | checks 1-9 | [ ] |
| 42 | China Tank maps: side bar works (Lend Lease fix) | checks 1-4 | [ ] |
| 43 | Artillery China01 - Soft | No waves, no ambush, no Scud | [ ] |

The check lists are in docs/play-as-<general>.md and docs/lend-lease-fix.md. For a play-as set one mission is
enough to tick most of it: right general, right buildings, the mission can be won.

## 4. Units and pictures (Heavy Weapons Plant, Cameo Names; also on Vanguard)

| # | Thing | Checks | You |
|---|---|---|---|
| 50 | Heavy Weapons Plant (V4 building) | 1-8 | [ ] |
| 51 | Lead Beam + Gattlinglord on the plant | 9-21 | [ ] |
| 52 | Dozer menu tidy (Tao, plain China) | 22-25 | [ ] |
| 53 | Live names: power number on the badge | L1-L12 | [ ] (L13-L15 passed) |
| 54 | Cameo: low-power badge | 44-46 | [ ] |
| 55 | Cameo: shared pictures named | 49 | [ ] |
| 56 | Cameo: GLA Vehicle Crew picture | 50 | [ ] |
| 57 | Cameo: own art for 36 look-alike buttons | 51 | [ ] |
| 58 | Cameo: real-model pictures | 52 | [ ] |
| 59 | Cameo: stealth + seats | 38-42 | [ ] (badges seen) |
| 60 | Tooltip cooldown + power line | 34 | [ ] |
| 61 | Weapon button tooltips | 35 | [ ] |
| 62 | Avenger reach + damage lines | 31-33 | [ ] |
| 63 | Cameo names on the unit panel | 16-22 | [ ] |

The check lists are in docs/cameo-names-install.md and docs/heavy-weapons-plant-install.md.

## 5. GenLauncher only (parked: you moved to Vanguard)

Not worth a session unless you go back: Contra Cameo Names checks 15-20, strike warnings add-on, Thrax defense
checklist, zoom-out checks 4-6, Chaos for Vanguard flat bullets check 9.

## 6. Other

| Thing | Open |
|---|---|
| Unit Lookup phone page | phone checks 1-9 |
| Scout reports (China, Artillery, GLA Stealth) | do the reports match the missions? |
| USA11 Laser guide | does the guide's advice hold? |
| Apocalyptic 2.2 (own copy) | first start |
| Zero Hour Unbound | control bar squeeze fix |

## How to pay it down fast

1. One GLA or USA mission with Guard orders on "never chase": rows 4-7, 12-16.
2. One skirmish as China against a superweapon general: rows 9, 18, 19, 20.
3. Main menu + Field Desk, no match needed: rows 3, 22, 23, 24.
4. After the next staging, one USA skirmish with Rangers, tanks, a Humvee and jets: rows 70-72, 74-84, 90-92. Then watch its replay: row 73.

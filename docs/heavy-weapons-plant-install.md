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

Since 2026-12-19 **every general but Thrax, Leang and the Salvage General** has a plant too, building Crazy Mod units
of his side: see "A plant for every general" below.

More units later: one line per unit in `UNITS` or `CRAZY_UNITS` (`tools/heavy_weapons_plant.py`), then rebuild this
add-on, Cameo Names (3 looks) and Tooltip Marks.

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
  `Data\INI\Object\PRIVCrazyTanks.ini`, in load order (since 2026-12-19: sounds, particles, FX, locomotors, weapons,
  OCLs, armor, special powers, objects: every name the engine looks up while reading a block is defined above it; a
  weapon's OCLs are only names, found after loading). Chaos's own Weapon.ini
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

## A plant for every general (2026-12-19)

The user: "can we add too heavy weapon plant on each general bro?", then "on thrax, leang, salvage we leave it, the
rest will need heavy weapon plant". Each plant is a renamed copy of that general's own War Factory (USA, China) or
Arms Dealer (GLA): its door, rally point and Sell (the China ones also their mines upgrade) kept, **$2000 / 30 s, one
per player**, power like the factory it copies. Generals without Crazy units of their own build their side's (the
user's "option 1"); plain GLA builds the Cookie General's. Each Crazy unit is copied once and keeps Crazy's own
price, health and weapons; its requirements name every general's building that fits (one `Prerequisites` line with
several names = any of them).

| General | Button on | Needs first | Picture | Builds (each needs first) |
|---|---|---|---|---|
| Kwai (Tank) | dozer, slot 12 | Industrial Plant | missile between red roofs | V4 Launcher (War Factory), Lead Beam and Gattlinglord (War Factory + Propaganda Center), unchanged |
| plain USA, Granger (Air Force), Alexander (Super Weapon), Laser, Armor | dozer, slot 12 | Strategy Center | tank in a hangar (new, Codex, the user's pick "USA A") | **Battletank**, **Buzzsaw Paladin**, **Fan Truck** (War Factory) |
| plain China | dozer, slot 12 (page 1 of the tidied menu, see "Tidy dozer menus") | Propaganda Center | Kwai's | **Lead Beam** (War Factory + Propaganda Center), **Nunchaku Tank** (War Factory) |
| Infantry | dozer, slot 12 | Propaganda Center | Kwai's | **M.R.L.S.** (War Factory), **Propaganda Truck** (War Factory + Propaganda Center, no limit) |
| Tao (Nuke) | dozer, slot 12 (page 1 of the tidied menu) | Propaganda Center | Kwai's | **Gattling Nuke Cannon** (War Factory + Propaganda Center, no limit), **Major Nuker** (Barracks, no limit) |
| plain GLA | worker, slot 11 | Palace | cannon pickup under an awning (new, Codex, "GLA A") | **C.F.O.**, **Quad Cookie**, **Cookie Crawler** (Arms Dealer; the Crawler also Palace), **Jordan** (Palace) |
| Juhziz (Demolition) | worker, slot 11 | Palace | GLA A | **Terromahawk** (nothing else) |
| Kassad (Stealth) | worker, slot 10 | Palace | GLA A | **Combat Cycle Squad** (Arms Dealer), **Angry Mob** (Barracks + Palace) |

Until the dozer menu tidy merged (2026-12-20), plain China's plant sat on his dozer's second page (slot 12) and Tao's
on his second page's slot 11, in place of its repeat of Command Center: Chaos's first pages had no free slot that
shows. Hotkey **V** on the dozers ("Hea&vy"), **Y** on the GLA workers ("Heav&y": V is taken there). What changed from
Crazy, all in `tools/crazy_mod.py` / `tools/heavy_weapons_plant.py`:

- Requirements: Crazy's generic names (`ChinaWarFactory`...) become every general's matching building; the C.F.O.'s
  Airfield (no GLA general has one) becomes the Arms Dealer.
- No build limit on the Propaganda Truck, the Gattling Nuke Cannon and the Major Nuker (like Kwai's tanks); Crazy's
  "Build Limit: 1" tooltip line goes wherever it was (the Battletank's and the Gattling Nuke Cannon's tooltips).
- Cookie Crawler: built with the Cookie General's Doughball Wheels (the user: "built in bro, keep $1000"), so it runs
  at the wheels' speed and its upgrade button is gone.
- Copied button lists: the units' own lists come along (M.R.L.S. Ground Attack, the Propaganda Truck's speakers, the
  Major Nuker's strike beacon, with Crazy's two special powers); the Fan Truck's list drops Crazy's Scout / Hellfire
  Drone buttons, which in Chaos both buy the Battle Drone (it keeps Battle Drone, like Chaos's Paladin).
- The Battletank and Buzzsaw Paladin name Chaos's Paladin list, whose slot 2 is IR Smoke: a power Chaos gave its
  Paladin, not these tanks (a dead button). They get our copy without it, `PRIV_HWP_AmericaTankPaladinCommandSet`
  (Battle Drone, Attack Move, Guard, Stop; `LIST_TRIMS`).
- The Major Nuker's strike beacons are named "Nuclear Strike Beacon": their text (`OBJECT:NuclearStrikeBeacon`) was in
  no Generals.str, not even Crazy's, so they showed MISSING on hover.
- The plain USA War Factory has a second page (`..._Down`, opened by a page button). The plant's list keeps no page
  button, so that page folds into the plant's one list: both page-switch modules of the copy name the same list.
- Upgrade names Chaos lacks are dropped from the copied modules (an unknown upgrade name crashes the match the first
  time the module is checked); sounds Crazy names but never defines are dropped too; the Fan Truck's death effect
  points at Chaos's.
- Pictures: the units with Crazy pictures keep them (shipped with the add-on); the others copy a Chaos picture under
  our own name, so Cameo Names can name it. Crazy's Combat Cycle Squad picture, which its bikes share, says "Combat
  Cycle" with no icon: Cameo Names' shared pictures rule (merged the same day) names a picture whose users' names all
  start with one name. Before that merge it stayed unnamed.
- Texture names with a space (2026-12-20, the user's screenshot of a magenta C.F.O.): the C.F.O.'s, Quad Cookie's
  and Cookie Crawler's models name `Cookie Texture.tga`. The old name scan split it at the space and looked for
  `texture.tga`, which the build had on an allow-list as "missing in Crazy too". So the cookie texture never shipped,
  and the engine drew its missing-texture magenta instead (`missingtexture.cpp`, `0x7FFF00FF`). Texture names now
  come from the models' TEXTURE_NAME chunks, the allow-list is gone (a texture found nowhere stops the build), and
  `test_every_model_texture_shipped` checks every texture of every shipped model against its own chunk reader.

Two load-order traps the final review found (both fixed and pinned by `LoadOrderTests` in
`tests/test_hwp_every_general.py`, which replay the engine's order):

- The game reads the files directly in `Data\INI\Object\` (ours) before the ones in its subfolders (Chaos's; EA
  `INI::loadDirectory`). Chaos's GLA Arms Dealer file ends with `ObjectReskin GLAHoleArmsDealer GLAHole`; a copy of
  it in our plant file would load before `GLAHole` exists, and the engine throws (`ThingFactory`): the game would not
  start. Each plant file now holds only the factory's Object block (Chaos's own file still defines the hole).
- An OCL looks its weapons up while it is read (`INI::parseWeaponTemplate`: nothing is stored if the weapon is not
  loaded yet, and it is never looked up again). Crazy's `OCL_NukeCannonStrike` (the Major Nuker's strike) names
  `NukeCannonStrikeDamageWeapon`, so `PRIVCrazyTanks.ini` writes weapons before OCLs.

Design: `docs/superpowers/specs/2026-12-18-heavy-weapons-plant-every-general-design.md`; plan:
`docs/superpowers/plans/2026-12-19-heavy-weapons-plant-every-general.md`; tests: `tests/test_hwp_every_general.py`
(+ the widened plant, Crazy, Cameo Names and Tooltip Marks tests). Preview (Crazy art, `dist\` only):
`dist\hwp-every-general.png`; the plant picture drafts: `previews/hwp-plant-pictures-usa-gla.png`.

## Tidy dozer menus: Tao and plain China (2026-12-19)

The user: "can we rearrange the menu of dozer for building? i see the kwai is neat if we compare to tao". Of Chaos
v49's 15 dozer/worker menus, 13 already have Kwai's two pages (buildings, then base defenses, with a flip button).
**Tao (Nuke General) and plain China** still had Chaos's older "Scroll down" list: page 1 mixed in 3 defenses, page 2
repeated 6 buildings. With this add-on on, both get Kwai's two pages and Kwai's own flip buttons ("Chinese Base
Defe&nses" / "Chi&nese Structures"):

| General | Page 1: buildings (top row / bottom row, left to right) | Page 2: base defenses (slot order) |
|---|---|---|
| Tao | Power Plant, Barracks, Supply Center, War Factory, Command Center, Nuclear Warfare Bunker, *Base Defenses* / Internet Center, Airfield, Propaganda Center, Nuclear Research Plant, Nuclear Missile, *Heavy Weapons Plant*, Clear Mines | Fallout Bunker, Gattling Cannon, Speaker Tower, Tank Bunker, Nuke Site, Listening Post, Gun Battery |
| plain China | Power Plant, Barracks, Supply Center, War Factory, Command Center, Listening Post, *Base Defenses* / Internet Center, Airfield, Propaganda Center, *(empty)*, Nuclear Missile, *Heavy Weapons Plant*, Clear Mines | Bunker, Gattling Cannon, Speaker Tower, Tank Bunker, Flame Tower, Listening Post, Gun Battery, Mine Dispenser |

- Buildings sit in Kwai's slots wherever Kwai has the same one; Tao's two tech buildings take Kwai's Industrial Plant
  and Radar Jammer slots. Defenses take Kwai's (and Infantry's) defense slots. Slot 12 of both page 1s holds their
  Heavy Weapons Plant (Kwai's spot; see "A plant for every general").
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

  V stays free on both page 1s (the plant's Hea&vy). Keys that now pick something else than in Chaos's old menu:
  plain China page 1 **L** places a Listening Post (it was Clear Mines, still a click); Tao page 1 **K** builds the
  Nuclear Warfare Bunker (it was the Fallout Bunker, now page 2's K).
- The build stops (`TidyMismatch`) when Chaos's four lists are not exactly v49's, a flip button or a dozer's page swap
  changed, a button is missing, or the computer would lose more than Tao's Nuke Site.
- Design: `docs/superpowers/specs/2026-12-19-dozer-menu-tidy-design.md`; plan:
  `docs/superpowers/plans/2026-12-19-dozer-menu-tidy.md`; tests: `tests/test_dozer_tidy.py`, `test_tidied_sets` in
  `tests/test_heavy_weapons_plant.py`.

## Missile on the roof (2026-12-21)

The user: the plant should look like its button picture, not like a plain War Factory. Nothing in Chaos or Crazy Mod
looks like the pictures (Crazy's buildings reuse the normal models; Chaos's unused building models mostly lack their
textures), so the user picked "mix existing parts" over reusing another building or a brand-new model, and size C
(`previews/heavy-weapons-plant-look-options.png`, `previews/heavy-weapons-plant-missile-sizes.png`). Design
`docs/superpowers/specs/2026-12-21-heavy-weapons-plant-missile-design.md`, plan
`docs/superpowers/plans/2026-12-21-heavy-weapons-plant-missile.md`.

- **Which plants:** the 4 China plants (Kwai, plain China, Infantry, Tao: `MISSILE_PLANTS`). They all copy the China
  War Factory (`NBWarFact`) and share the button picture. The USA and GLA plants are unchanged.
- **The model:** `Art\W3D\PRIVHWMSL.w3d` (16,031 bytes) is built from Chaos's `Art\W3D\AVTmhwk_M.w3d` (the V4's
  missile, 18,091 bytes) by `tools/hwp_missile.py`:
  - every internal name `AVTMHWK_M` is renamed `PRIVHWMSL` (15 names, the same length);
  - the animation chunk is left out;
  - the model is made 2.3x bigger and stood nose-up, with its bottom at height 28 and centred on (-4, -27) in the War
    Factory's model space: the main hall's roof bay. Its tip is near 91; the hall roof is at 45.
  - The turn and the move are put on the pivots under the root, because the engine ignores the root pivot's own
    transform (EA `htree.cpp`, `HTreeClass::Base_Update`).
  - It keeps the game's own textures (`avtomahawk_m.tga`, `housecolor2.tga` for its team colour stripe).
  - The flying V4 missile is not touched: the archive doesn't ship `AVTmhwk_M.w3d`.
- **On the plant:** a second `Draw = W3DModelDraw ModuleTag_PRIVHWPMissile` (with `OkToChangeModelColor = Yes`) goes
  before the Object's final `End`. It shows the missile by default and `NONE` in these cases:
  - **while the plant is built** (the War Factory rises with `ADJUST_HEIGHT_BY_CONSTRUCTION_PERCENT`);
  - **when sold:** selling sinks the plant with the build-up flags, then keeps it a moment with `SOLD` alone (EA
    `BuildAssistant.cpp`). Without that state the missile would pop back up.
  - **as rubble**, and in the last frames after the collapse (`POST_COLLAPSE`: `StructureCollapseUpdate` clears
    `RUBBLE` then; the final review caught the missile flashing back there). The War Factory body itself still
    flashes for a frame or two then: Chaos's own glitch, unchanged.

  EA's `SparseMatchFinder` picks the state with the most matching flags, then the fewest extra ones, so damaged, snow
  and night plants fall back to the default and keep the missile (`test_best_match_states`).
- **The body it sits on:** the build stops (`MissileMismatch`) if a China factory's first Draw no longer shows
  `NBWarFact`, the body the spot and height were measured on (`check_body`).
- **Shadow:** the plant's `Shadow = SHADOW_VOLUME` covers the missile too, so it casts a real shadow. The missile never
  did in Chaos (the flying V4 uses a flat decal shadow); check 32 looks at it.
- **Build:** `dist\!!ChaosHeavyWeaponsPlant.gib` 18,347,827 bytes, sha256 `216D6962...2FFC0C0D`. That is the installed
  `5E77DBE7` plant plus the model, with the 4 China plant INI files each gaining the 18-line module. Every other file
  is byte-identical (`test_against_the_build_before`), so Cameo Names and Tooltip Marks need no rebuild.
- **Preview of the built file:** `previews/heavy-weapons-plant-missile-built.png`.
- **Tests:** `tests/test_hwp_missile.py`.

## Parked vehicles: USA and GLA (2026-12-22)

The user asked whether the USA and GLA plants have their own look too, picked the vehicles from three preview sheets
(`previews/heavy-weapons-plant-usa-gla-options.png`, `-more.png`, `-final.png`: "gla but with regular scud, usa with
fan truck") and took my pick of spot and size (B + E on the final sheet). Design
`docs/superpowers/specs/2026-12-22-heavy-weapons-plant-parked-design.md`, plan
`docs/superpowers/plans/2026-12-22-heavy-weapons-plant-parked.md`.

- **Which plants:** `PARKED_PLANTS`, i.e. the 5 USA plants (`USA`, `AirF`, `SupW`, `Lazr`, `Armor`) and the 3 GLA
  plants (`GLA`, `Demo`, `Slth`). The USA ones all copy a War Factory with body `ABWarFact`, the GLA ones an Arms
  Dealer with body `UBArmDeal`.
- **The models** (`tools/hwp_parked.py`, the missile's way):
  - `Art\W3D\PRIVHWFANT.w3d` (49,553 bytes) is built from Crazy Mod's `Art\W3D\AVFanTruck.w3d` (49,937 bytes, the file
    the plant ships for the Fan Truck unit, which stays as it is). It's 1.4x bigger and turned -90 degrees, with its
    box centred on (36.0, 24.2) and its wheels on the War Factory's crane pad (height 0.8). Its animation chunk (the
    fan spin) is left out.
  - `Art\W3D\PRIVHWSCUD.w3d` (137,220 bytes) is built from the game's `Art\W3D\UVScudLchr.w3d` at real size. It's
    turned +90 degrees, with its box centred on (29.6, 27.2) under the Arms Dealer's open shed, its wheels on the
    shed's floor (height 0.65; the floor is at 0.63: the final review found them sunk at 0.0).
  - Every tire stands on the factory's floor, at most 0.15 above it (`test_wheels_on_the_floor`).
  - Only the name fields are renamed (`AVFANTRUCK` -> `PRIVHWFANT`, 27 names; `UVSCUDLCHR` -> `PRIVHWSCUD`, 55;
    each the same length). The SCUD's texture is called `UVScudLchr.tga` after its model, and a blind rename would
    have left it pink.
  - Both keep the textures the game or the plant already has.
  - Both spots are on the lot and clear of the path new units take out of the door (`test_on_the_lot_off_the_exit_path`).
- **On the plant:** one more `Draw = W3DModelDraw ModuleTag_PRIVHWPParked` before the Object's final `End`
  (`OkToChangeModelColor = Yes`, the same `NONE` states as the missile: build-up, sold, rubble, post-collapse). The
  SCUD's default state carries its own `ShowSubObject = TURRET` / `HideSubObject = TURRETUP01 TURRETUP02` (copied from
  Chaos's `GLAVehicleScudLauncher`, a test compares them), so only its plain missile shows. Without those lines all
  three warheads would.
- **The War Factory's crane is left out** of the 5 USA plants: its whole Draw module (Chaos's `ModuleTag_03`, the one
  that starts with `Model = ABWarFact_A1`; `drop_draw`). The Fan Truck stands on the crane's pad, so the crane sat
  inside the truck with its yellow arm poking out of the roof, and while a unit is built (`ABWarFact_A3`) it swung
  out through the truck's side (found by the final review, replaying the crane's animation). The build stops if that
  module isn't there exactly once.
- **Fortified Structure on the GLA plants:** the upgrade switches the Arms Dealer to its fortified look
  (`UBArmDlEG`, 12 states: damage x snow x night), which adds a wooden spike barricade (`1BARICADEX01`) right across
  the parked SCUD's tail. Each of those 12 states gets `HideSubObject = 1BARICADEX01` after its Model line
  (`hide_in_body`); the sandbags and the barbed wire stay. Every `UBArmDlEG` model has that barricade
  (`test_fortified_barricade_hidden`). The build stops if no state shows a `UBArmDlEG` model, or one of them already
  shows or hides something. Kassad's camo net (`UBArmsDC`) is left as it is: it drapes over the SCUD like a net
  over a parked launcher.
- **Night:** a W3DModelDraw hides sub-objects named HEADLIGHT except at night (EA
  `W3DModelDraw::replaceModelConditionState`), so on a night map the parked SCUD has its headlights on. The beams are
  long: they reach about 30 past the back of the plant. A HideSubObject line can't switch them off (the engine shows
  them again after the state's own hide lines).
- **The body it sits on:** the build stops (`ParkedMismatch`) if the factory's first Draw doesn't show `ABWarFact` /
  `UBArmDeal` in its first state (`DefaultConditionState` on the War Factories, `ConditionState = NONE` on the Arms
  Dealers).
- **Build:** `dist\!!ChaosHeavyWeaponsPlant.gib` 18,524,605 bytes, sha256 `3D6318E6...3E6A5A20`. That is the installed
  `216D6962` plant plus the 2 models, and the 8 USA / GLA plant INI files changed:
  - each gains the module (18 lines for the Fan Truck, 20 for the SCUD);
  - the 5 USA files also lose the crane module;
  - the 3 GLA files also gain the 12 hide lines.

  Every other file is byte-identical (`test_against_the_build_before`), including the China missile and the Fan Truck
  unit's model, so Cameo Names and Tooltip Marks need no rebuild. (The first build, before the final review's
  fixes, was 18,538,479 bytes `8C9C8122...1B606BE1`; it was never installed.)
- **Preview of the built file:** `previews/heavy-weapons-plant-parked-built.png`.
- **Tests:** `tests/test_hwp_parked.py`.

## Fan Truck boost (2026-12-22)

The user asked "can you boost the power of make enemy unit flying?" about the Fan Truck unit, picked B (3x push) "and
add more range", then "push range to 300". Design `docs/superpowers/specs/2026-12-22-fan-truck-boost-design.md`, plan
`docs/superpowers/plans/2026-12-22-fan-truck-boost.md`.

- **How the throw works** (EA source):
  - The truck's gun (`FanTruckGun`) fires an invisible missile every frame. The missile blows a wind
    (`FanTruckMissileAmbientDamage`, radius 15) every frame along its path, and the gun's own hit adds one (radius 5).
  - `Object::attemptDamage` pushes everything a hit reaches, whatever the damage: sideways by ShockWaveAmount
    (tapered to 33% at the edge) and up by the same amount.
  - `PhysicsBehavior::applyShock` takes off the target's `ShockResistance` share, then divides by its `Mass`.
  - Flying aircraft and projectiles are never pushed.
  - A fall from higher than 40 deals (fall speed - that speed) x Mass damage, steep falls only (`PhysicsUpdate.cpp`).
- **Changes** (`crazy_mod.boost_fan_truck`, called after `toughen` in `heavy_weapons_plant.crazy_blocks`): 6 lines in
  `PRIVCrazyTanks.ini`, each old value checked (`CrazyMismatch` otherwise):
  - `ShockWaveAmount` 10.0 -> 30.0 in both weapons;
  - `RadiusDamageAffects` ALLIES ENEMIES NEUTRALS -> ENEMIES NEUTRALS in both weapons;
  - `FanTruckGun` `AttackRange` 140.0 -> 300.0 (the missile's own `AttackRange = 15.0` is unused: FireWeaponUpdate
    fires it at the missile's own spot, range ignored; left as Crazy wrote it);
  - `AmericaVehicleFanTruck` `VisionRange` 150 -> 300 (it picks targets it can see; its `ShroudClearingRange` was
    already 320).
- **Who flies:**
  - Kick per hit, against a Humvee today: Humvee (weight 50) 300%, Crusader (100) 150%, Paladin (150) 100%, Overlord
    (200) 75%.
  - In Chaos, 156 of 250 infantry types have `ShockResistance = 1.0` (Rangers, Rebels...), so they stay put. Bikes
    and Exo-Suits fly.
  - The player's own and allied units no longer fly, even when the truck is aimed at one of them: the gun's hit and
    the missile's wind are both fired at a position (Weapon.cpp `handleProjectileDetonation` / `forceFireWeapon`), so
    there is no direct target, which would ignore the list (final review 2026-12-22). Civilian cars still fly.
  - A thrown unit that lands upside down, past the map edge, on a cliff cell or in water (without a locomotor for it)
    is destroyed (`PhysicsBehavior::testStunnedUnitForDestruction`), so many thrown vehicles die when they come down.
    Only one that lands on a building's footprint could be left stranded.
- **Build:**
  - `dist\!!ChaosHeavyWeaponsPlant.gib` 18,524,591 bytes, sha256 `28532183...9F65AC92`. That is the `3D6318E6` plant
    with only `PRIVCrazyTanks.ini` changed, in those 6 lines.
  - Cameo Names shows the range on the Fan Truck's button, so its 3 looks were rebuilt. Each changed only in that
    tooltip, `Ground: Range 140` -> `Range 300`:
    - Modern 74,797,211 bytes `DE9177C7...97CF0D98`;
    - Classic 74,797,211 bytes `62B58E9C...FB4F7E08`;
    - Tactical 74,805,999 bytes `927BFD91...FF754860`.
  - Tooltip Marks and the Tactical tooltip box (`!!!!!!ChaosTipFont.gib`) came out byte-identical to the installed
    ones.
- **Tests:** `tests/test_crazy_mod.py` `FanTruckBoostTest`, `tests/test_hwp_every_general.py`
  `test_fan_truck_boosted`, and the before-build comparisons in `test_hwp_missile.py` / `test_hwp_parked.py`.

## Typhoon Truck (2026-12-24)

The user, after the boost: "the fan truck make enemy flying vertically, can we make it flying like parabole so it fly
opposite from fan truck?", then "go with 1 bro, can you make copied unit so the old fan truck still there bro?" and, on
the design, "YES BRO, you can make the new pic then with codex" (picked drawing B). Design:
`docs/superpowers/specs/2026-12-24-fan-truck-arc-copy-design.md`.

- **Why the Fan Truck throws straight up** (EA source): the push direction runs from the damage's *source object* to
  the victim (`WeaponTemplate::dealDamageInternal`). The Fan Truck's hit is the detonation of its invisible missile,
  so the source sits on the victim, and `Object::attemptDamage`, which adds an up push as big as the sideways one, has
  next to no sideways part to work with.
- **The Typhoon Truck** (`PRIV_AmericaVehicleTyphoonTruck`) is a copy of the built Fan Truck (boost and all) with its
  own name, its own picture and the gun `PRIVTyphoonTruckGun`: the boosted `FanTruckGun` without its
  `ProjectileObject` line, so the hit comes from the truck itself and the throw is truck -> victim plus the same push
  up: an arc of about 45 degrees away from the truck (the angle is the engine's). Also:
  - `PrimaryDamageRadius` 5 -> 15: what the missile's wind covered, so a group round the target flies together;
  - `ShockWaveTaperOff` 0.33 -> 1.0: the taper is measured over the truck-victim distance now, so without this every
    hit would get a third of the push.
  - **The brake comes off** (final review 2026-12-24, checked in the source). A vehicle that drove to a spot and
    stopped keeps the status `IS_BRAKING` until its next drive (`Locomotor.cpp`), and the physics move a braking
    object up and down only (`PhysicsBehavior::update`): it would still go straight up (this may also be part of why
    the Fan Truck throws straight up). So the gun's damage is `DamageType = STATUS` with
    `DamageStatusType = IS_BRAKING`: the victim's status helper sets that status for the damage amount in msec (next
    to nothing: one frame) and then clears it (`ActiveBody::attemptDamage`, `StatusDamageHelper`).
  - `DelayBetweenShots` 1 -> 60 msec (every 2nd frame, so the status is off between two hits) and `ShockWaveAmount`
    30 -> 60 (the same push per second).
  - Range 300, vision 300, price 800, 12 s, the Battle Drone button: as the Fan Truck.
  - Not measured, only estimated from the source: the arc can be very long (a light vehicle may leave the map, where
    the game destroys it); the heaviest tanks (weight 200 and up) barely lift. A 45 degree throw does no fall damage
    (the game wants a steep fall): victims die only by landing upside down, off the map, on a cliff, in water or on
    a building. The numbers to tune are `TYPHOON_PUSH` and `TYPHOON_DELAY` in tools/crazy_mod.py.
- **Own units:** units of the player's next to the target stay put (`RadiusDamageAffects = ENEMIES NEUTRALS`). A
  Ctrl force-fire at an own unit throws that one: a weapon's direct target ignores that list (the Fan Truck's hits
  have no direct target, the Typhoon Truck's do). If the truck dies with shots still on their way (up to 0.6 s),
  those throw whatever they reach straight up, own units too (no source: the engine skips the friend check).
- **The old Fan Truck is untouched:** its object, weapons, button, texts and picture rows are byte-identical to the
  build before (`test_against_the_build_before` in tests/test_hwp_missile.py and test_hwp_parked.py take the Typhoon
  Truck's additions out and compare).
- **On the plants:** slot 4 of the five USA plants, after the Fan Truck. Button
  `PRIV_Command_ConstructTyphoonTruck`, texts of our own ("Typhoon Truck"; the tooltip keeps Crazy's strong / weak
  lines), no hotkey (the Fan Truck has none).
- **Picture:** `tools/pictures/typhoon_truck.png` (Codex gpt-6.3-astra from a render of the real model, 2 drawings,
  the user picked B; brief and both drawings in the git-ignored `dist\own-art\typhoon\`), on its own sheet
  `Art\Textures\PRIVHWP_TyphoonTruck.tga` like the plants' pictures. Preview: `previews/typhoon-truck-built.png`.
- **In the code:** `crazy_mod.typhoon_truck` makes the 2 blocks; `heavy_weapons_plant.DERIVED` sends what is read
  from Crazy for the unit (requirements, button list) to the Fan Truck; `OWN_UNIT_PICTURES` puts its picture on its
  own sheet.
- **As built:** plant 18,583,225 bytes `06D59044`. Against the installed `28532183`: the Object file gains 2 blocks,
  CommandSet.ini 5 lines (slot 4), CommandButton.ini 1 button, the picture file 2 names, plus the sheet. A look ships
  the whole CommandButton.ini, so Cameo Names (Modern `795D04C8`, Classic `C83FAF9A`, Tactical `8531B28E`, Live `41B7CF21`, built on the
  build-only branch `typhoon-live` = `vanguard-live-names` + this branch: the new
  button, its picture cell, and the cells after it move along) and Tooltip Marks (`8DB4BCF3`: the 3 texts) are
  rebuilt and installed with it. A look built before this change does not define the button the plant's lists name:
  never install the plant without the look.

## Typhoon Truck camouflage (2026-12-27)

The user: "on typhoon truck can you add update camouflage skill?", then "can we also make typhoon truck attack without
losing it abilities on stealth? so it can attack and stealth too".

- **The upgrade is Chaos's own** `Upgrade_GLACamoNetting` (Type OBJECT: bought on the one truck, $500, 5 s, any
  side), with Chaos's button `Command_UpgradeGLACamoNetting` on slot 2 of the truck's own button list
  `PRIV_HWP_TyphoonTruckCommandSet` (= the Fan Truck's list + that slot). A new Upgrade can't be shipped.
- **Two modules at the end of the truck's block** (`crazy_mod.TYPHOON_CAMO`): a `StealthUpdate` (`InnateStealth = No`,
  `StealthDelay = 2500`, `StealthForbiddenConditions = TAKING_DAMAGE`) and a `StealthUpgrade` triggered by the
  upgrade. These are the GLA Radar Van's conditions: hidden while driving and while firing (no `ATTACKING`); shown
  when it is damaged, hidden again 2.5 s later. Detectors see it as any stealth unit.
- The Fan Truck has neither the modules nor the button. Only `CommandSet.ini` and the Object file change.
- The button's tooltip is Chaos's: "This structure gains camouflage." (kept: a text of our own would need a button
  of our own and every button-names look rebuilt).
- Cameo Names, rebuilt, would draw its stealth mark on the truck's two pictures (sheets 12 and 15); the installed
  looks only lack that mark. Not rebuilt.
- The camouflage-only build was never installed; the as-built numbers of the whole round are under the tank
  pictures below.

## Typhoon Truck: two attack modes (2026-12-27)

The user: "go with typhoon truck gets both modes bro, generate new attack icon mode with codex".

- **Two guns on the truck**, as Chaos's Dragon Tank carries its two: `Weapon = PRIMARY PRIVTyphoonTruckGun` (the arc)
  and `Weapon = SECONDARY FanTruckGun` (the Fan Truck's own gun: straight up), with
  `AutoChooseSources = SECONDARY NONE`, so the second fires only while its button has picked it. A new truck throws in
  an arc.
- **Two buttons of ours** (`heavy_weapons_plant.OWN_BUTTONS`, `Command = SWITCH_WEAPON`, the Dragon Tank's fields):
  `PRIV_Command_TyphoonArcMode` "Blow Away" (slot 3) and `PRIV_Command_TyphoonLiftMode` "Blow Up" (slot 4) on the
  truck's own list, after Battle Drone (1) and Camo Netting (2).
- **Their pictures** are Codex drawings (round 3, the "panic" pair, the user's pick 2026-12-27: the fan and a tank running in the air; the truck under a spinning tank, crewman and cow; briefs, prompts and the other drawings in
  `dist\own-art\typhoon-modes\`), one 128 x 128 sheet each: `PRIVHWP_TyphoonArc.tga`, `PRIVHWP_TyphoonLift.tga`.
- Cameo Names writes their names on them and leaves their tooltips ours (the guns only push: no numbers to add).
- **New buttons: every button-names look in use must be rebuilt and installed with the plant** (a list naming a
  button the look lacks stops the game at load), Tooltip Marks too (4 new texts).
- The Fan Truck is not touched.
- Not known until seen in game: whether a switch while the fan blows is instant.

## Super Tank and Buzzsaw Paladin: their own pictures (2026-12-27)

The user: "also generate new icon for buzzsaw paladin and battle tank bro, it still use paladin icon", then "make
the tanks funnier too". Both showed a copy of Chaos's Paladin picture. They now have a drawing each on its own
128 x 128 sheet (`OWN_UNIT_PICTURES`, as the Typhoon Truck: `PRIVHWP_Battletank.tga`, `PRIVHWP_BuzzsawPaladin.tga`;
sources `tools/pictures/super_tank.png`, `buzzsaw_paladin.png`). Codex drew them from renders of the real models
(briefs, prompts, renders and all 8 drawings in `dist\own-art\usa-tanks\`). The picture names in the game files do
not change, only where they point. Round 2 (bent, stretched tanks) was turned down ("look like a slop ... a normal
shape but still a meme"); the pictures in use are round 3, cropped tighter: the Super Tank with a crewman in a deck
chair, the Buzzsaw Paladin with a halved watermelon ("okay bro your pick").

- **As built, the whole round (camouflage, two modes, three pictures), 2026-12-27:** plant 18,782,964 bytes
  `CFF0D743`, Tooltip Marks `DFB7EC96`, Modern `8390F76B`, Classic `314407C4`, Tactical `48EAD6BB`, Live
  6,505,935 bytes `2542E64E`. Against the installed plant (`13944CF6`): 4 new sheets, +10 lines in
  `CommandButton.ini`, +4 in `CommandSet.ini`, +6 -2 in the picture names, +9 in `PRIVCrazyTanks.ini`. Tooltip
  Marks: the mode buttons' texts. Live: the same texts, the 2 buttons, their names.
- **Installed 2026-12-27** (the user: "install bro"): all six to the GenLauncher add-on folders, and the plant,
  Tooltip Marks and Live to Vanguard's V015 / V014 / V016; every hash matched. Before: 
  `dist\backup\2026-12-27-before-typhoon-modes`. Load check 2026-12-28 (our exe): the game reached its menu marker after 8 s, no crash report. Checks 48-55: open.

## What the archive holds

`dist\!!ChaosHeavyWeaponsPlant.gib` ("!!" beats Chaos's "!Shw_ini.gib"):

| Path | Content |
|---|---|
| `Data\INI\CommandSet.ini` | Chaos's whole file, byte for byte, but the slot lines of Tao's and plain China's two dozer lists rewritten (see "Tidy dozer menus") and each plant's button added to its general's dozer / worker list, then every plant's lists and the Crazy units' own lists at the end |
| `Data\INI\CommandButton.ini` | Chaos's whole file, byte for byte, then the plants' dozer buttons, the units' build buttons and the 3 copied Crazy buttons at the end |
| `Data\INI\Object\PRIVHeavyWeaponsPlant.ini` | `PRIV_Tank_ChinaHeavyWeaponsPlant`: Chaos's War Factory block with the name, text, time, requirement, button lists, pictures changed and `MaxSimultaneousOfType = 1` added |
| `Data\INI\Object\PRIVHeavyWeaponsPlant_<key>.ini` (11) | The other plants, the same way from each general's own War Factory / Arms Dealer (`USA`, `AirF`, `SupW`, `Lazr`, `Armor`, `China`, `Infa`, `Nuke`, `GLA`, `Demo`, `Slth`) |
| `Data\INI\Object\PRIVCrazyTanks.ini` | Every Crazy Mod block the 17 Crazy units need that Chaos lacks (sounds, particles, FX, OCLs, locomotors, weapons, special powers, the units), in load order; the Fan Truck's 6 boosted lines (see "Fan Truck boost"); the Typhoon Truck's 2 blocks made from the Fan Truck's (see "Typhoon Truck") |
| `Art\Textures\PRIVHWP_TyphoonTruck.tga` | The Typhoon Truck's own picture (button and portrait), a 128 x 128 sheet like the plants' |
| `Data\INI\MappedImages\TextureSize_512\PRIVHeavyWeaponsPlant.ini` | The 3 plant pictures (+ portraits) on our sheets; `PRIVHWP_V4` and the units' pictures (copies of Chaos pictures under our names, or Crazy's) |
| `Art\Textures\PRIVHWP_Plant.tga`, `PRIVHWP_PlantUSA.tga`, `PRIVHWP_PlantGLA.tga` | The plant picture sheets: 128 x 128, 24-bit TGA, the picture at the top left, black around it; drawn from `tools\pictures\heavy_weapons_plant.png`, `_usa.png`, `_gla.png` |
| `Art\W3D\`, `Art\Textures\`, `Data\Audio\Sounds\` | Crazy Mod's models, textures, button pictures and sounds the units use (private use) |
| `Art\W3D\PRIVHWMSL.w3d` | The China plants' roof missile: Chaos's V4 missile renamed, 2.3x, nose-up in the hall roof (see "Missile on the roof") |
| `Art\W3D\PRIVHWFANT.w3d` | The USA plants' parked Fan Truck: Crazy's model renamed, 1.4x, on the War Factory's crane pad (see "Parked vehicles") |
| `Art\W3D\PRIVHWSCUD.w3d` | The GLA plants' parked SCUD Launcher: the game's model renamed, under the Arms Dealer's shed (see "Parked vehicles") |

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
python -I -m unittest discover -s tests -t . -p "test_h*.py"      # the plant + every general
python -I build_heavy_weapons_plant.py
python -I build_cameo_names.py --style classic      # and modern / tactical, whichever look is installed
python -I build_tooltip_marks.py
python -I build_heavy_weapons_plant.py --preview dist\hwp-every-general.png   # all 33 buttons, 3 looks (Crazy art: never commit)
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
- Tao's and plain China's dozers: the plant sits on page 1, slot 12, of their tidied menus (below).
- Mission maps whose map.ini gives the dozers / workers their own lists show no plant button there: Desert Gauntlet
  v2; United Factions 5 and 6; Avis Interitus (P1, P2 Easy/Medium/Hard); Bellum Calamitatis A/B; TK-Part 01 / 05 /
  08. The play-as campaign copies are not affected.
- A computer player gets the button too but never builds a plant (no AI build list names it).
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

Every general (2026-12-19): skirmish, fresh game, $30k start, Cameo Names on:

| # | General | Check |
|---|---|---|
| 14 | Any USA general (try Granger and plain USA) | Dozer: "Heavy Weapons Plant" (tank-in-a-hangar picture), key V, greyed until a Strategy Center exists. The plant builds Battletank / Buzzsaw Paladin / Fan Truck (and, since 2026-12-24, Typhoon Truck), greyed until a War Factory exists. The Battletank's turrets and lasers work. |
| 15 | plain China | Plant on the dozer's **first page**, bottom row, next to Clear Mines (tidied menu). Lead Beam + Nunchaku Tank. |
| 16 | Infantry | M.R.L.S. (key R, its ground-attack button works) + Propaganda Truck (no limit, speakers button). |
| 17 | Tao | Plant on the **first page**, bottom row, next to Clear Mines (tidied menu). Gattling Nuke Cannon (no limit) + Major Nuker (walks out of the plant; strike beacon button). |
| 18 | plain GLA | Worker: key Y, pickup-under-an-awning picture. C.F.O. **takes off** from the plant; Quad Cookie; Cookie Crawler is fast (110) with ball wheels; Jordan walks out. The C.F.O.'s top disc is a chocolate-chip cookie, and no part of the C.F.O., Quad Cookie or Cookie Crawler is magenta (fixed 2026-12-20). |
| 19 | Juhziz | Terromahawk **takes off** from the plant and drops 2 terrorists. |
| 20 | Kassad | Combat Cycle Squad (8 bikes) + Angry Mob walk out. |
| 21 | Kwai | Unchanged: V4, Lead Beam, Gattlinglord as before. |

Tidy dozer menus (2026-12-19; numbered 14-17 on the branch), skirmish, plant add-on on:

| # | Check | If it fails |
|---|---|---|
| 22 | As **Tao**: the dozer's first page shows only buildings (and the plant); "Chinese Base Defenses" (top right) flips to a page of only defenses; "Chinese Structures" flips back; every building and defense places | Game didn't start: tell Claude; note any missing building |
| 23 | The same as **plain China**; its Listening Post is on both pages | Note what is missing or doubled |
| 24 | Hotkeys: as Tao, N on page 1 builds the Nuclear Research Plant and V the plant; as plain China, L on page 1 builds the Listening Post and V the plant | Note what the key picks |
| 25 | Against a **computer Tao** and a **computer plain China**: they still put up bunkers, gattlings and speaker towers (and plain China a Listening Post) | Note which defense never appears |

Missile on the roof (2026-12-21), skirmish, plant add-on on:

| # | Check | If it fails |
|---|---|---|
| 26 | As **Kwai**, build a plant: no missile while it rises; when it is done, a big white missile stands nose-up in the main hall's roof | Game didn't start or the plant is invisible: tell Claude; a missile floating while it builds: tell Claude |
| 27 | Let it get damaged (smoke, then heavy damage): the missile stays | Note when it goes |
| 28 | Sell it: the missile goes at once and doesn't come back while the plant sinks | Note if it pops back |
| 29 | Let it be destroyed: the missile goes at once; no missile over the rubble or at the very end (a 1-2 frame flash of the whole factory at the end is Chaos's own) | Note what is left |
| 30 | A snow or night map: the missile is there, with a band in your team colour round its lower body at the fins; no pink anywhere | Pink = a missing texture: tell Claude |
| 31 | As **plain China**, **Infantry** and **Tao**: the same missile; the USA and GLA plants look as before | Note which plant differs |
| 32 | The missile's shadow: a thin missile shape across the roof and the ground; no black streaks or flicker when you turn the camera | Tell Claude what it looks like (there is no cheap way to switch only the missile's shadow off: that would be a choice) |

Parked vehicles (2026-12-22), skirmish, plant add-on on:

| # | Check | If it fails |
|---|---|---|
| 33 | As **plain USA** (or any USA general), build a plant: no truck while it rises; when it is done, a big Fan Truck stands sideways on the crane pad, beside the door, with stripes in your team colour; the War Factory's little yellow crane is gone (on purpose) | Game didn't start or the plant is invisible: tell Claude; a truck floating while it builds: tell Claude |
| 34 | As **plain GLA**, build a plant: no truck while it goes up; when it is done, a SCUD Launcher stands sideways under the open shed, one missile lying flat on it, its wheels on the shed floor | Three missiles, or a truck sunk in the floor or floating: tell Claude |
| 35 | Build units from both plants: they leave by the door without driving through the parked truck, and nothing swings out of the Fan Truck while a unit is built | Note which plant |
| 36 | On the GLA plant, buy **Fortified Structure**: sandbags and barbed wire go up, but no wooden spikes through the SCUD's tail | Note what pokes through the truck |
| 37 | Sell one plant and let the other be destroyed: the truck goes at once and doesn't come back while it sinks, over the rubble or at the end | Note if it pops back |
| 38 | Granger (Air Force), Alexander (Super Weapon), Townes (Laser), the Armor general, Juhziz and Kassad: their plants show the same truck; a snow or night map: still there (the SCUD with its headlights on at night: long beams reaching past the back of the plant); no pink anywhere | Pink = a missing texture: tell Claude; beams you don't want: tell Claude |
| 39 | Kassad (Stealth): if his buildings go stealthy, the SCUD fades with the plant (it is part of the same building) | Note if the truck stays visible alone |

Fan Truck boost (2026-12-22), skirmish as any USA general, plant add-on and a Cameo Names look on:

| # | Check | If it fails |
|---|---|---|
| 40 | Build a Fan Truck and aim it at enemy tanks: Humvees and other light vehicles fly high and far, and Crusaders and Paladins lift too (an Overlord less) | Nothing flies, or the game didn't start: tell Claude |
| 41 | Put your own tanks right next to an enemy it is blowing at: they stay on the ground; even force-firing (Ctrl) at one of your own tanks doesn't throw it | Your units fly: tell Claude |
| 42 | It opens fire from about twice as far as before (300, an Overlord's gun reaches 175); its build button's tooltip ends "Range 300" | Tooltip says 140 = an old Cameo Names: tell Claude |
| 43 | Aircraft and most soldiers (Rangers, Rebels) still don't fly; bikes do. A thrown vehicle that lands upside down, on a cliff, in water or past the map edge blows up (the game's own rule) | Note a unit that gets stuck for good (one landing on a building could) |

Typhoon Truck (2026-12-24), Generals Vanguard, skirmish as any USA general:

| # | Do | If it fails |
|---|---|---|
| 44 | The plant's panel shows 4 buttons; the 4th is "Typhoon Truck" with its own picture (truck, storm sky, flying tank). Build one and a Fan Truck | Game didn't start, or the 4th button is missing: tell Claude |
| 45 | Aim the Typhoon Truck at enemy vehicles that are parked (they drove there and stopped) and at ones driving past: both fly away from the truck in an arc; enemies close round the target fly with it. The Fan Truck still throws straight up | Straight up, nothing flies, or they fly off the map every time: tell Claude; say roughly how far they land (the push is one number) |
| 46 | Your own units next to its target stay put; a Ctrl force-fire at one of your own units throws that one (known) | Own units near the target fly: tell Claude |
| 47 | Its tooltip reads "A Fan Truck with its fan aimed low..."; it has no "Range" line (Cameo Names lists no range for a weapon that only sets a status; its range is 300, like the Fan Truck's) | Note what it says |
| 48 | Select a Typhoon Truck: a second button "Camo Netting" ($500) sits next to Battle Drone. The Fan Truck has no such button | Button missing, or the game didn't start: tell Claude |
| 49 | Buy it: about 2.5 s later the truck turns see-through (hidden to the enemy); it stays so while driving | Never hides: tell Claude |
| 50 | Attack with it: it keeps blowing enemies away and stays see-through | It shows while firing: tell Claude |
| 51 | When something damages it, it shows, then hides again a few seconds after the last hit | Note what you see |
| 52 | Select a Typhoon Truck: two more buttons, "Blow Away" (the fan and a tank running in the air) and "Blow Up" (the truck under a spinning tank, crewman and cow) | Buttons missing, or the game didn't start: tell Claude |
| 53 | A new truck, or after "Blow Away": enemies fly away in an arc. After "Blow Up": they go straight up, like the Fan Truck's | The mode doesn't change the throw: tell Claude |
| 54 | Switch mode while the fan is blowing | Note whether it is instant or pauses |
| 55 | The USA plant's buttons for the Super Tank and the Buzzsaw Paladin show their own funny pictures, no longer the Paladin's; so do their portraits when selected | Still the Paladin picture: tell Claude |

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
- 2026-12-20 a plant for every general but Thrax, Leang and Salvage (branch `hwp-every-general`, with the final review's
  2 fixes and its 4 minors fixed) merged into local main as 9e76c99 (not pushed), together with Cameo Names shared
  pictures (Crazy's Combat Cycle Squad picture now says "Combat Cycle"). Rebuilt in main (byte-identical to the merge
  commit's build) and INSTALLED on the user's "install bro" (the first UAC prompt was cancelled): plant 18,209,145 bytes
  `1D60A033...AB90305A`, Cameo Names Modern 74,784,161 `2ACD6680...6982E391`, Classic 74,784,161
  `0BD72A19...89A4458D`, Tactical 74,792,949 `0323E929...B5C3FF6E`, Tooltip Marks 815,503 `74C0AB19...0C3BE4A8`;
  every installed file matches its build by sha256. Old ones in `dist\backup\2026-12-20-before-every-general\`; no
  font change (none reinstalled). Generals Vanguard: `V015`/`V016`/`V017` swapped in place (old ones in
  `dist\backup\2026-12-20-vanguard-before-every-general\`), load check menu in 8 s, no crash report. Suite on merged
  main: 1583/1584 (only `test_real_layout`). Checks 14-21 pending.
- 2026-12-19 tidy dozer menus BUILT on branch `dozer-menu-tidy` (before the plant for every general): plant 4,997,246
  bytes `34A30945...97A235BD`. Built a second time with the tidy switched off: that plant was then the installed one
  (4,997,718 `31DB6548...AEC482B8`) and differed from the tidy build only in `Data\INI\CommandSet.ini`; the three Cameo
  Names looks were byte-identical with and without the tidy (Classic and Modern 71,608,497, Tactical 71,617,049).
- 2026-12-20 tidy merged into local main on top of the plant for every general (not pushed); plain China's and Tao's
  plants moved to page 1 slot 12 of the tidied menus (they were on page 2). Rebuilt from the merge commit: plant
  18,208,721 bytes `D43ED4C8...24DDA503`, which differs from the installed every-general plant only in
  `Data\INI\CommandSet.ini` (the 4 dozer lists); Cameo Names Modern / Classic / Tactical and Tooltip Marks came out
  byte-identical to the installed ones (not reinstalled). Generals Vanguard: `V016` swapped (old one in
  `dist\backup\2026-12-20-vanguard-before-dozer-tidy\`), load check menu in 7 s, no crash report. GenLauncher: the
  first UAC prompt was cancelled; installed on the user's next "install bro" the same day, installed plant matches the
  build by sha256 (old one in `dist\backup\2026-12-20-before-dozer-tidy\`). Suite on the merged tree: 1602/1603 (only
  `test_real_layout`, from the Starting Base test add-on). Checks 22-25 pending.
- 2026-12-20 the user saw a magenta disc on the C.F.O. (the missing cookie texture, see "Texture names with a space").
  Fix BUILT on branch `cfo-texture-fix`: plant 18,329,970 bytes `5E77DBE7...554B8F2E` = the installed `D43ED4C8` plant
  plus `Art\Textures\Cookie Texture.tga` (121,209 bytes, Crazy's, a 203 x 199 24-bit TGA). The other 140 files are
  byte-identical, so Cameo Names and Tooltip Marks need no rebuild. Merged into local main (a97ed5d, not pushed),
  rebuilt there byte-identical and INSTALLED 2026-12-21 on the user's "okay bro please do": the GenLauncher plant and
  Generals Vanguard's `V016` both match the build by sha256 (old ones in `dist\backup\2026-12-21-before-cookie-texture\`
  and `...-vanguard-before-cookie-texture\`); Vanguard load check reached the menu in 8 s, no crash report. Check 18
  pending.
- 2026-12-21 roof missile (branch `hwp-missile`, 9a6d891, after the final review's fixes) INSTALLED on the user's
  "install bro", from the branch build (not merged yet): plant 18,347,827 bytes `216D6962...2FFC0C0D` into the
  GenLauncher add-on folder (no admin) and as Generals Vanguard's `V016`; both match the build by sha256 (old
  `5E77DBE7` ones in `dist\backup\2026-12-21-before-missile\` and `...-vanguard-before-missile\`). Cameo Names and
  Tooltip Marks unchanged (not reinstalled). Vanguard load check reached the menu in 8 s, no crash report. Suite on the
  branch: 1668/1669 (only `test_real_layout`). Checks 26-32 pending.
- 2026-12-21 the user, in game: "the new hwp is working". Check 26 PASSED (missile on the finished plant); 27-32 not
  reported one by one.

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
- 2026-12-22 parked vehicles (branch `hwp-missile`, 686299f, after the final review's 3 fixes) INSTALLED on the user's
  "go install bro", from the branch build (not merged yet): plant 18,524,605 bytes `3D6318E6...3E6A5A20` into the
  GenLauncher add-on folder (no admin) and as Generals Vanguard's `V016`; both match the build by sha256 (old
  `216D6962` ones in `dist\backup\2026-12-22-before-parked\` and `...-vanguard-before-parked\`). Cameo Names and
  Tooltip Marks unchanged (not reinstalled). Vanguard load check reached the menu in 9 s, no crash report. Suite on the
  branch: 1698 ran, only `test_real_layout` fails (known). Checks 33-39 pending.
- 2026-12-22 Fan Truck boost (branch `hwp-missile`, 60e1e7f, after the final review: 0 Critical / 0 Important, its
  wording findings on checks 41 and 43 fixed) INSTALLED on the user's "go install bro", from the branch build (not
  merged yet): plant 18,524,591 bytes `28532183...9F65AC92` into the GenLauncher add-on folder and as Vanguard's
  `V016`; Cameo Names Modern `DE9177C7`, Classic `62B58E9C`, Tactical `927BFD91` into their GenLauncher folders, and
  Tactical as Vanguard's `V017`; every copy matches its build by sha256 (old ones in
  `dist\backup\2026-12-22-before-fan-boost\` and `...-vanguard-before-fan-boost\`). Tooltip Marks and the Tactical
  tooltip box are byte-identical, so they were not reinstalled. Vanguard load check reached the menu in 8 s, no crash
  report. Suite on the branch: 1704 ran, only `test_real_layout` fails (known). Checks 33-43 pending.
- 2026-12-24 the user, after playing with the missile and the parked trucks: "looks ok to me". A general OK, with
  nothing reported wrong; checks 27-39 were not reported one by one. The same day, after trying the Fan Truck boost
  against the four checks: "ALL ok bro how hilarious this is". Checks 40-43 PASSED.
- 2026-12-24 Typhoon Truck (branch `hwp-missile`, dcd72f9, after the final review's brake fix) INSTALLED on the user's
  "install bro": plant `06D59044`, Tooltip Marks `8DB4BCF3`, Cameo Names Modern `795D04C8` / Classic `C83FAF9A` /
  Tactical `8531B28E` / Live `41B7CF21` (the look in use; built on `typhoon-live`) into their add-on folders, and the
  plant, Tooltip Marks and Live as Vanguard's `V015` / `V014` / `V016`; all 9 copies match by sha256 (old ones in
  `dist\backup\2026-12-24-before-typhoon\` and `...-vanguard-before-typhoon\`). The game was running and was closed
  first. Load check: Vanguard's own exe reached the menu in 13 s, our build in 8 s, no crash report. Suite on the
  branch: 1710 ran; besides `test_real_layout`, 4 map test files fail here because the branch is older than main's
  map renames (to be checked on main after the merge). Checks 44-47 pending.
- 2026-12-24 the user, in game on Vanguard after the four checks: "all checked ok bro". Checks 44-47 PASSED (how far
  the vehicles land was not reported).

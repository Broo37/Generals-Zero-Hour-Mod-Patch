# Chaos Cameo Names: install and test

Separate add-on for Shockwave Chaos v49. Every unit and building button on the build bar shows the unit's name
along the bottom and a small kind icon in the top right (house = building, soldier = infantry, tank = vehicle,
jet = aircraft). Since 2026-11-23 (part 2) every other button of a selected unit or building (orders such as Attack
Move and Stop, skills, weapon switches, upgrades) and every button on the General's Powers screen shows its name
too (icons on those only since 2026-11-27, see below). Since 2026-11-26 the power shortcut strip at the screen edge
(superweapons and powers, e.g. ICBM, Laser Cannon, Spy Satellite) shows names too. Since 2026-11-28 the pictures
outside the command bar are named too: the selected unit's big picture and the small upgrade pictures under it (bottom
right), a factory's build queue, and the units inside a transport or bunker.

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

It works in every game mode and changes no gameplay. Chaos's files are never changed: the add-on brings its own
pictures and points the buttons at them. For the unit panel, build queue and passengers it redraws Chaos's pictures
by name (a picture defined again in a later file replaces the earlier one), so no Chaos gameplay file is copied. A
picture Chaos shares between differently named units (Humm-Vee / Advanced Humm-Vee, Stinger Site / Flak Trooper,
101 in all, counting every unit you can select, also ones dropped by a General's Power) stays as Chaos drew it: no
name rather than a wrong one. A build stub without a name of its own (the Superweapon General's Chinook) shows the
name of the unit the factory makes; a tech building shows its name without the tooltip sentence ("Spy Satellite").

Design: `docs/superpowers/specs/2026-11-20-cameo-names-design.md`, (Classic + icons)
`docs/superpowers/specs/2026-11-27-cameo-names-classic-design.md`, (Tactical)
`docs/superpowers/specs/2026-11-27-cameo-names-tactical-design.md` and (unit panel, queue, passengers)
`docs/superpowers/specs/2026-11-28-cameo-names-panel-design.md`. Fonts, both SIL Open Font License:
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

The add-on carries a copy of Chaos's `Data\INI\CommandButton.ini` (only the `ButtonImage` lines of the listed
buttons and the `DescriptLabel` lines of build buttons changed) and of Chaos's `Data\Generals.str`. After a Chaos
update, rebuild and reinstall, or the old copies hide Chaos's new buttons and texts.

## Numbers in build tooltips (2026-11-29)

Every build button's tooltip (unit or building) ends with that button's own numbers, under the `- WEAK vs.` line:
first the unit (HP, Speed, Build time), then one line per target it can hit when built, ground first, each with
the Range and Damage of the gun it uses on that target (2026-12-02, the user's pick B):

```
Gattling Tank                                 $700
Anti-Air Tank.
...
+ STRONG vs. Infantry, Aircraft
- WEAK vs. Tanks
HP 300 · Speed 40 · Build 8s
Ground: Range 150 · Dmg 15 [38/s]
Air: Range 350 · Dmg 12 [30/s]
```

- `HP`: the unit's maximum health. `Speed`: its normal move speed. `Power` (2026-12-02): what it does to the power
  bar, `Power -10` uses ten, `Power +5` makes five; units count too (Chrono Soldier `Power -2`, Command Truck
  `Power +5`), and it shows even where Chaos's text already says "Power Required: 4" (the user's pick, so the numbers
  always read the same; Chaos's Laser Celebrus text says 5, it uses 4). `Build`: build time in seconds (one decimal
  when not whole, `Build 7.5s`). An unarmed unit or building has only this line (Airfield
  `HP 1500 · Power -1 · Build 30s`).
- `Ground:` / `Air:`: the first weapon of the unit that really attacks that target (a target designator or a
  healing tool does not count). When both would read the same there is one `Ground + Air:` line (Missile Defender
  `Ground + Air: Range 175 · Dmg 40 [40/s]`); a target the unit cannot hit when built has no line (Overlord: only
  `Ground:`; Avenger and Gun Battery: only `Air:`; the ME262's ground slot is an empty dummy, so only `Air:`). A
  built-in turret counts as the unit's own (E100's flak platform: `Air: Range 370 · Dmg 13 [75/s]`). Design:
  `docs/superpowers/specs/2026-12-02-tooltip-per-target-design.md`.
- `Inside:`: the soldiers a vehicle comes with, named with Chaos's names, without their damage (Humm-Vee
  `Inside: Missile Defender ×2` under its own `Ground:` gun; Battle Bus `Inside: RPG Trooper ×4`; Troop Crawler
  `Inside: Red Guard ×8`; one soldier has no `×1`, Anti-Air Car `Inside: Ambassador`). Their damage depends on who
  rides inside, so it is in their own tooltip, not the vehicle's.
- `Range`: that weapon's attack range (the Avenger's anti-air range, 290).
- `Dmg`: the damage of one shot of that same weapon, then [damage per second], counted in the game's 1/30 s steps
  with clips and reloads (Overlord: 80 per shell, 2 shells then a 2 s reload, 70 per second). Jets show one shot
  only (`Dmg 100`: they fly home to rearm). The aim some weapons take before firing is counted. The Avenger shows
  its laser turret's gun (`Dmg 30 [75/s]`), not its anti-air aiming stand-in; the Tank General's Emperor Overlord
  shows its real gun (`Dmg 90 [93/s]`), not the damage-1 dummy it lists first. Where Chaos hides the damage
  elsewhere, the tooltip finds it: in the shell (Grinder Cannon `Dmg 264 [48/s]`, 33 flechettes), in an aura
  (Microwave Tank `Dmg 10 [38/s]`), in a gun fired only on order (Field Gun `Dmg 380 [30/s]`). Units whose soldiers
  are part of them (spawned, back when killed) show the soldiers' gun times how many, per target, with the soldiers'
  Range when they all share one (Stinger Site `Ground: Range 225 · Dmg 40 [32/s] ×3` and
  `Air: Range 400 · Dmg 30 [24/s] ×3`; Angry Mob `Ground: Dmg 10 [16/s] ×8 + 25 [14/s] ×12`, no Range: stones,
  pistols and molotovs differ). Suicide units show their blast once, under the targets their bomb hits
  (Terrorist `Dmg 500`, Bomb Truck `Dmg 2000`). A Range with no `Dmg`: the Battle Dozer's crush, the Hijacker
  Cannon, the Guard Tower's airstrike call, and the Flak Trooper's air cannon (`Air: Range 400`: its damage comes
  from flak bursts it scatters at random, which cannot be counted). A beam or flame wall that keeps burning counts one hit, so the Big Laser Tank and the
  Harkonnen read low. Splash damage and armor are not counted: the STRONG / WEAK lines say what a unit is good
  against. Design: `docs/superpowers/specs/2026-12-01-tooltip-damage-design.md`.
- Base values only: no upgrades, veterancy or General's bonuses. A number Chaos does not give, or gives
  in a way that cannot be read, is left out, never guessed (buildings have no Speed, unarmed units no Range).
- Each button gets its own numbers, also where Chaos's buttons share one text (the Air Force General's Airfield
  shows HP 2500, the normal Airfield HP 1500).
- How: the archive carries `Data\Generals.str`: Chaos's text with Tooltip Marks' marks (and its Rebel RPD quote fix),
  byte for byte but for the 55 promotion-screen texts that get a `Cooldown` line (below), plus one new
  `CCN_TIP:<button>` text per build, power, upgrade and weapon button (1432 on Chaos v49: 745 build, 409 power, 143
  upgrade, 135 weapon), and its `CommandButton.ini` points each such button's `DescriptLabel` at that text (Summon
  the Balrog and the Battle Dozer's building weapon, which Chaos left without one, get one added: the only two added
  lines). A button with nothing to show keeps Chaos's own text, so no tooltip shows the engine's `MISSING` text.
- With Chaos Tooltip Marks also on, Cameo Names' copy of `Generals.str` wins (`!!chaoscameonames...` sorts before
  `!!chaostooltipmarks.gib`); its marks are included, so nothing is lost. Generals.str text is not part of the
  online game check.
- After a Chaos update, rebuild both add-ons: Cameo Names carries its own copy of Chaos's text.

## Cooldown and research in tooltips (2026-12-02)

The game's own tooltip adds only the name, the cost and "Requires: ...", so these times from Chaos's files were never
shown. Design: `docs/superpowers/specs/2026-12-02-tooltip-cooldown-research-power-design.md`.

```
Napalm Strike                     Bunker Busters             $1500
(Chaos's text)                    (Chaos's text)
Cooldown 3:00                     Research 40s
```

- `Cooldown` (the user's word): how long a power takes to come back (its `ReloadTime`), on every power button with
  a wait: command center, power strip, unit abilities (409 buttons). Under a minute it shows seconds
  (Booby Trap `Cooldown 7.5s`), from a minute up minutes (`Cooldown 1:00`, Nuke general's Artillery Barrage
  `Cooldown 10:00`). Each general's own: Napalm Strike `Cooldown 3:00`, the Spec general's `Cooldown 4:00`. Abilities
  with no wait (cleanup area, laser-guided missiles) get nothing.
- Chaos's own text already gives the time on 179 of these tooltips and agrees. On 9 it is out of date, and the line
  shows what the game really uses: B52 Cruise Missile 4:00 (text 3:00), Black Market Nuke 6:00 (5:00), Tech Lab Ambush
  3:00 (4:00), the early Leaflet Drop 5:10 (3:30), the Nuke general's Artillery Barrage 10:00 (5:00).
- Promotion screen (General's Powers): the text there belongs to the science, and one text is shared by every
  general with that power. It gets `Cooldown` only when all of them agree: 55 texts, which 112 of the 166 sciences
  you can pick use (levels 2 and 3 show level 1's power). Carpet Bomb (3:00 / 4:00), Leaflet Drop (3:30 / 5:10) and
  GPS Scrambler (4:00 / the Stealth general's 3:00) differ by general and stay as they are; the 48 sciences without
  a power (unit unlocks, bonuses) too.
- `Research`: an upgrade's time in seconds, like `Build` (143 buttons, `Research 40s` to `Research 120s`). Menu
  switches (taunt menus) have no time and get nothing. A bought upgrade shows Chaos's "already bought" text instead.
- Summon the Balrog has no tooltip text in Chaos; it now gets its numbers alone
  (`HP 5000 · Speed 50 · Build 100s`, `Ground: Range 45 · Dmg 4500 [1364/s]`).
- The 212 weapon switch / fire buttons the recheck left: see the next section.

## Weapon buttons in tooltips (2026-12-03)

A unit's weapon buttons (HE / EMP rockets, Anthrax Beta / Gamma, Flash-Bang, flares...) showed only Chaos's text,
so which weapon you switch to, how far it reaches and how hard it hits was not shown. Design:
`docs/superpowers/specs/2026-12-03-tooltip-weapon-buttons-design.md`.

```
Switches to EMP Rockets.                         Use Flash-Bang grenades.
Ground: Range 350 · Dmg 35 » 53 [30 » 45/s]      Range 175
```

- The same line as a build tooltip's target line: `Ground:` / `Air:` / `Ground + Air:`, Range, Dmg per shot
  [per second], for the weapon in the button's slot.
- Upgrades (user: "can you add changed like 35 -> 53 with mini arrow", then "» with spaces"): a number that changes
  from the unit as built to the unit fully upgraded shows both, `35 » 53` (crate level two over level one;
  veterancy never). It can go down too: the Plasma Tomahawk's upgrade swaps in the fuel-air missile,
  `Dmg 200 » 150 [24 » 9/s]`. Only upgrades the unit can really get count: a bought one needs Chaos's weapon-upgrade
  module, a salvage crate a unit that collects them (the Enforcer's unused upgrade set shows no arrow). 27 buttons
  have an arrow.
- Odd weapons (user: "Range only"): a weapon that aims but does not fire a plain attack (Flash-Bang, flares, mine
  shells, snipes) shows `Range 175` alone (19 buttons).
- One button is often used by several units, also vehicles that get it through their rider (Jarmen Kell on a combat
  bike); it shows only what all of them agree on (Tomahawk: two generals agree on `Ground + Air: Range 500 · Dmg 150`
  only). When they agree on nothing, or one unit's weapon gets no line, the button keeps Chaos's text alone: MBT HE
  Shells (MBT 300 / Command Tank 500 / E100 2020), the ECM tanks' disable, Jarmen's vehicle snipe (300 » 400 on foot,
  300 on a bike), the Exo Suit switches (five riders, five guns).
- Left as they are: dummies (hold fire, camouflage), "Detonate now" suicides, drops, and call-ins that reach anywhere
  (the carrier, the Tech Airport's paratroopers and air strike).
- 135 of the 212 buttons get a line. Three without Chaos text get the line alone (the Battle Dozer's building weapon
  `Ground: Dmg 400 [200/s]`: its Range rounds to 0 and is left out). Longest line 53 characters, so none wraps.
- `»` is Latin-1 0xBB; Generals.str cannot hold a real arrow (the engine reads it byte by byte). Check 35 asks
  whether it shows.

## Tactical tooltip font (2026-12-03)

The Tactical look only: its tooltips draw in **CCN Tip Mono** size 7, our own cut-down copy of Comic Shanns Mono
Nerd Font Propo (MIT, `tools/fonts/`), with icons before our own words. User: "can we use maple mono font on
tooltips?", "i need maple mono font for tooltip so we can use symbol bro", "let we use comicshans bro". Design:
`docs/superpowers/specs/2026-12-03-tactical-tip-font-design.md`.

- Generals.str holds one byte per character, so the font draws icons on 11 (14 since 2026-12-06: `¢` people Seats,
  `¥` fort Garrison, `§` lock Max) Latin-1 characters Chaos's text never
  uses (the build stops if it ever does): `¤` → (upgrade arrow), `¦` ▲ STRONG, `¨` ▼ WEAK, `¬` heart HP, `¯` gauge
  Speed, `´` clock Build, `¶` crosshair Range, `¸` bomb Dmg, `Þ` flask Research, `þ` hourglass Cooldown, `Ð` lightning
  Power. Comic Shanns has no `·` or `©`: the font draws them with its bullet and copyright icon.
- Only our lines change, icon + word (`♥ HP 500 · ◔ Speed 40 · ◷ Build 10s`, `Ground: ⌖ Range 350 · 💣 Dmg 35 → 53
  [30 → 45/s]`, `⚗ Research 40s`, `⧗ Cooldown 3:00`, `⚡ Power -1`); Chaos's words stay ("Power Required: 1").
  Widest of our lines 586 of the 672 px the game wraps at (the box's 682 less 10), so none wraps.
- Today's tooltips are **Comic Sans MS 8**, not Arial: each text box names Arial 8 but also the `LabelSmall` header
  template, whose font the game takes instead (Chaos's `HeaderTemplate.ini`). Size 7 was re-confirmed against it
  (23 px lines vs Comic Sans's 29; 75 of Chaos's lines wrap vs 72 today).
- The font switch is `!!!!!!ChaosTipFont.gib`: only `Window\ControlBarPopupDescription.wnd`, Chaos's Ctrl Bar Pro
  copy with its three text boxes set to `"CCN Tip Mono"` size 14 and no header template. A box without a template
  uses its own size as written (only templates scale with the screen), so 14 is size 7 already scaled for a screen
  2229 px wide or more; on a smaller screen the text stays that size. Six `!` sort before Ctrl Bar Pro's
  `!!!!!ControlBarPro SHW`, so it wins and nothing else changes order. With Tactical on, the box keeps Ctrl Bar Pro's
  layout even if Ctrl Bar Pro is off.
- The game asks Windows for the font by name: install `CCNTipMono.otf` for your user (Install, step 5). Without it
  Windows draws a stand-in font and the icons show as `¤ ¦ ¨...`.
- Modern and Classic are unchanged, byte for byte.

## What it can hit badge (2026-11-29)

Every picture of something that can attack gets a small badge top left (the kind icon stays top right, the
veterancy chevron is drawn top right too): a **jet tile above a tank tile**.

- Top tile = can hit **aircraft** (sky blue), bottom tile = can hit **ground** units and buildings (amber).
- **Filled** tile with a dark jet / tank: it can hit that now, as built.
- **Outlined** tile with a coloured jet / tank: only later: after an upgrade (Overlord: air later), with another
  rider (Combat Cycle), with veterancy, or with passengers / a garrison that may fire out (China Bunker, Troop
  Crawler).
- **Dim** gray jet / tank: it cannot hit that.
- No badge at all: it cannot attack (Dozer, Ambulance, power plants, the Command Truck, supply trucks), or a build
  stub whose random units disagree (the GLA Black Market Tank).

Where: build buttons, and the redrawn Chaos pictures (the selected unit's big picture, build queue, units inside a
transport or bunker), so a selected enemy shows its badge too. Not on upgrade pictures. A picture Chaos shares
between units that disagree on the badge keeps its name and icon without a badge (the Ranger's queue / passenger
picture, shared with Chaos's unarmed engineer also named "Ranger"). 13 such pictures no longer match their badged
build button, so they got cells of their own on Chaos v49 (539 new redraw cells became 552).

How it is decided (`can_hit` in `tools/cameo_names.py`), from the unit's own `WeaponSet` blocks:

- A weapon hits aircraft if `AntiAirborneVehicle = Yes`, ground if `AntiGround` is Yes (the engine's default when
  unset: `WeaponTemplate` in `Weapon.cpp` starts with ground only). Paratroopers (`AntiAirborneInfantry`), missiles,
  projectiles and mines do not count.
- Now = the set the unit is built with (`Conditions = None`, or a rider vehicle's starting rider); later = every
  other set. Sets used only when an enemy terrorist takes the vehicle over (`CARBOMB`) are ignored. A slot the set
  never fires on its own (`AutoChooseSources = <slot> None`, the fake buildings' self-destruct) does not count.
- Crew from birth counts as the unit's own: a built-in turret (`PayloadTemplateName`, the Avenger's anti-air laser
  turret) and starting gunners in a contain whose passengers may fire (`InitialPayload`: the Humvee's Missile
  Defender, the Battle Bus's Tunnel Defender, the Listening Outpost's Tank Hunters). Passengers or a garrison that
  may fire out add air and ground later, but only where infantry or vehicles may get in (`AllowInsideKindOf` empty or
  naming `INFANTRY` / `VEHICLE`, e.g. the Tank Bunker): a contain that holds only a built-in turret or what an upgrade
  puts there (the Armor General's Dozer and its energy shield, Paladin, Patriot) adds nothing.
- No damage threshold: Chaos's tiny-damage stand-ins count, because they stand for a real attack (the Avenger's
  anti-air `AvengerAirGunAirDummy`, damage 0.0001, aims its laser turret).

Weapons that do no harm do not count. The damage types ignored, with a Chaos example each:

| Damage type | Chaos example |
|---|---|
| `STATUS` | `AvengerTargetDesignator` (Avenger's target designator), the Command Truck's dummy weapon |
| `HAZARD_CLEANUP` | `AmbulanceCleanHazardWeapon` (Ambulance) |
| `HEALING` | `EmergencyRepairVehicleHealWeapon`, `EngineerBuildingRepairWeapon` |
| `DEPLOY` | `TroopCrawlerAssault` (Troop Crawler unloads its squad) |
| `DISARM` | `DozerMineDisarmingWeapon`, `WorkerMineDisarmingWeapon` |
| `SURRENDER` | `RangerFlashBangGrenadeWeapon`, `ColonelBurtonKnifeWeapon` (knocks out, does not kill) |
| `HACK` | `BlackLotusVehicleDisableHack`, `BlackLotusStealCashHack` |
| `SUBDUAL_*` (every one) | `SUBDUAL_VEHICLE`: `GLAJarmenKellVehiclePilotSniperRifle` (Jarmen Kell's vehicle-pilot shot); `SUBDUAL_BUILDING`: `MicrowaveTankBuildingDisabler`; `SUBDUAL_MISSILE`: `ECMTankMissileJammer`; `SUBDUAL_UNRESISTABLE`: `SturmtigerStunWeapon` |

Other Chaos damage types count as attacks. Of the doubtful ones, only `UNRESISTABLE` is on a buildable unit:
the Angry Mob's `GLAAngryMobNexusHarmlessWeapon`, a stand-in for the mob's own attack (ground), so it counts;
`KILL_PILOT` and `PENALTY` weapons are on no buildable unit's weapon set.

The same weapon rule picks the tooltip's `Range` (the first weapon of the built set that counts).

## Stealth badge and Seats / Garrison / Max (2026-12-06)

User: "what other recommended idea for cameo again bro?", then picked **Stealth badges** and **Seats and limits**,
the 2x2 block place, "Badge only" and Tactical icons. Design:
`docs/superpowers/specs/2026-12-06-cameo-names-stealth-seats-design.md`.

**Stealth badge**: a second tile column beside the can-hit badge, in all three looks:

- Top tile = an **eye** (green): it **sees stealthed units** (a stealth detector: Patriot, Radar Van, the Stealth
  General's Jarmen Kell, the China AA Jeep for aircraft...). A detector that only finds mines and demo traps (every
  Dozer and Worker, Colonel Burton) gets no eye: it does not reveal units.
- Bottom tile = a **ghost** (violet): it **can hide** (stealth: Colonel Burton, Jarmen Kell, the Stealth Fighter, the
  Stealth General's buildings, units in disguise).
- **Filled** tile with a dark icon = now, as built. **Outlined** tile with a coloured icon = only later: the Rebel's
  camo after the upgrade, the Strategy Center's eye after its battle plan, stealth from a General's Power. A Combat
  Cycle hides like the rider it starts with.
- No tile = it does not (no dim placeholders). A unit with a can-hit badge gets one 2x2 block (jet | eye over tank |
  ghost); one that cannot attack (Radar Van, Strategy Center) gets the eye / ghost column alone in the corner.
- Like the can-hit badge: on build buttons and the redrawn pictures (selected unit, queues, passengers); a picture
  Chaos shares between units that disagree keeps name and icon without stealth tiles (8 more such pictures got
  cells of their own: 552 new redraw cells became 560).

**Seats / Garrison / Max** at the end of the tooltip's top line (our line only; Chaos's text unchanged):

- `Seats 10`: how many fit in a transport or helicopter (Battle Bus 10, Helix 5, the Tank General's Helix 10, Star
  Lifter 12), and the Internet Center's 8 hackers. A Tunnel Network says `Seats 10 shared`: every tunnel of a
  player shares one space (`MaxTunnelCapacity` in Chaos's GameData.ini).
- `Garrison 5`: how many soldiers a building takes (China Bunker 5, Fire Base 4).
- `Max 1`: how many you may have at once (heroes, the Balrog, E-100 / Maus 3, Freedom Cannon 5). Superweapons that
  follow the game's "limit superweapons" setting show nothing.
- Left out on purpose: the Overlord's and Comanche's add-on slots, a slot that only holds a built-in turret, a
  Combat Cycle's rider, healing buildings (Barracks, Field Hospital).
- When the top line would pass 58 characters the new fields get a line of their own right under it, so nothing wraps.
- Tactical: an icon in front of each word (people = Seats, fort = Garrison, lock = Max), on the Latin-1 characters
  `¢ ¥ §` (14 icon characters now). The font file changes, so **install the new `CCNTipMono.otf` again** with the
  Tactical archives, or those three show as letters.
- How it is decided (`stealth_levels` and `capacity` in `tools/cameo_names.py`): eye = a `StealthDetectorUpdate`
  that can reveal infantry, vehicles or aircraft (not one whose `ExtraRequiredKindOf` limits it to `MINE` /
  `DEMOTRAP`; later when `InitiallyDisabled = Yes`); ghost = a `StealthUpdate` (`InnateStealth` defaults to Yes in the engine;
  later with `InnateStealth = No` plus a `StealthUpgrade`, or `GrantedBySpecialPower`; a rider vehicle takes its
  starting rider's, and without one its own). Seats from `TransportContain` / `HelixContain` / `InternetHackContain` `Slots`, Garrison from
  `GarrisonContain` `ContainMax`, counted only where infantry, vehicles or hackers may enter; Max from
  `MaxSimultaneousOfType`. A contain kind with no rule stops the build, so a Chaos update gets a decision instead
  of a wrong number.

## Low-power badge (2026-12-16)

User: "what cameo mod that can we do more bro?", picked the low-power badge (plus an upgrade "Affects" line and
power level numbers, planned separately); "on low power lets plan and do preview first bro"; their own idea "house
icon on top-right give the color ... for low power" and the pick **Yellow** (sky blue is already the "can hit
aircraft" tile). Design: `docs/superpowers/specs/2026-12-16-cameo-names-low-power-design.md`; preview
`previews/cameo-names-low-power.png`.

- The **top-right icon badge** (house, soldier, tank, jet) turns **yellow with a dark icon** on everything that
  **switches off when your power runs low**: Gattling Cannons, Patriots, Laser Turrets, Flame Tower, Gun Battery,
  Particle Cannon, Nuke Site, ICBM, Listening Post, Speaker Tower, even the Chrono Soldier. Everything else keeps
  the dark badge with the white icon (Fire Base, Bunker, power plants...). No new tile, no tooltip words.
- The rule, checked in the game's source: when your power is short, `Player::onPowerBrownOutChange` disables every
  object whose `KindOf` has `POWERED` (`DISABLED_UNDERPOWERED`): defenses stop, superweapon timers pause, and the
  game draws its "disabled" sign over them. Nothing else switches off, and no upgrade changes it, so there is no
  "later" version.
- Like the other badges: on build buttons and on the redrawn pictures (selected unit, build queue); a build stub
  follows the units its factory really makes, and a picture whose users disagree stays dark (the Missile Silo unit
  picture: 561 new redraw cells became 562).
- How it is decided: `low_power` in `tools/cameo_names.py`; painted by `_badge(..., power=True)`.
- As built 2026-12-16 (worktree `cameo-low-power`, commit 28876fe; 1371 tests pass): 1781 buttons -> 1153 named
  pictures, **38 with a low-power badge** (37 names). Compared picture by picture with a build of main: Generals.str,
  CommandButton.ini and CCN_CameoNames.ini byte for byte the same; zz_CCN_Redraw.ini only moves cells after the one
  new Missile Silo cell; every changed picture (91 button and redraw entries) differs only inside the top-right
  badge box. Modern 71,599,774 bytes (sha256 `01EBCECE...`), Classic 71,599,774 (`484BD01F...`), Tactical
  71,608,088 (`AD477767...`); the tooltip fonts are unchanged (no reinstall needed).
- Installed 2026-12-17 (user: "Merge + install"): merged into main as d9faa07 (its tree is the tested one), all
  three looks copied into their `1\` folders with one UAC (hashes checked), and Vanguard's
  `V017_!!ChaosCameoNamesTactical.big` (Tactical is the look on in GenLauncher) replaced by the new Tactical, only
  that file. Backups: `dist\backup\*.2026-12-17-before-lowpower.gib`. The installed Chaos archives dated from
  2026-12-08, so this install also brings check 43's napalm `Range 50`. Checks 44-46 pending.

## Affects line (2026-12-17)

User: "continue" after the low-power push = the second idea of the round; picks **B: names, or counts** and **an
icon** in Tactical. Design: `docs/superpowers/specs/2026-12-17-cameo-names-affects-line-design.md`; plan
`docs/superpowers/plans/2026-12-17-cameo-names-affects-line.md`; preview `previews/cameo-names-affects-line.png`.

- An upgrade's tooltip ends with one more line saying **which of your units it improves**:
  `Affects: Oil Derrick, Supply Center` (all names A to Z when they fit 55 characters), else counts by kind:
  `Affects: 6 vehicles, 1 aircraft, 1 soldier, 3 buildings`. In Tactical the line starts with a bullseye icon.
- Only upgrades bought once for your whole side (`PLAYER_UPGRADE`); per-unit upgrades (a drone on one Humvee) get
  no line. The units: everything a general that shows the button can have whose module has `TriggeredBy` naming
  the upgrade (looks-only and menu-swap modules left out, and a building that only hands out the upgrade's science,
  like the Command Center for Neutron Bomb: user "Leave them out" after the final review); if no unit has one, the
  units whose panel shows the upgrade's icon (`UpgradeCameo`: Nationalism, Supply Lines, Bunker Busters, Cobalt
  Bomb...). A button several generals share lists all of them. No line where nothing is found (Battle Drone Laser
  Point Defense, Neutron Bomb).
- How it is decided: `tools/affects.py` (`upgrade_reach`, `affects_line`), added in `tooltip_texts`; read from
  Chaos without the Heavy Weapons Plant overlay, so the tooltips are the same with the plant on or off.
- As built 2026-12-17 (worktree `cameo-affects-line`; 1381 tests, the one failure is `test_udr_diff`'s pair count,
  which counts the Armor copies main's `build_play_as_armor.py` knows and this branch does not): **109** upgrade
  tooltips gained the line (53 names, 56 counts). Compared with the installed low-power builds: every picture and
  image INI byte for byte the same; in `Generals.str` only those 109 tooltips changed, each the old text plus the
  Affects line; `CommandButton.ini` the same. Modern 71,603,264 bytes (sha256 `5AC366FA...`), Classic 71,603,264
  (`E1192E07...`), Tactical 71,611,796 (`4106CD7C...`); `!!!!!!ChaosTipFont.gib` unchanged. A fresh Opus review
  found no Critical issue; its one Important point (the Chaos length checks did not look at the new line) is fixed.
- **The Tactical font changed** (the bullseye): `CCNTipMono.otf` 125,512 bytes (`3AF8F042...`) must be installed
  again (close the game first), or the icon shows as `ª`.
- Installed 2026-12-17 (user: "Install + push"): merged into main as 3d53cd2; the three looks copied into their
  `1\` folders with one UAC (hashes checked), Vanguard's `V017_!!ChaosCameoNamesTactical.big` replaced by the new
  Tactical (only that file), and `CCNTipMono.otf` reinstalled for the user (old copy unloaded first; the installed
  file draws fa-bullseye at `ª`). Backups: `dist\backup\*.2026-12-17-before-affects.*`. Suite on the merged main:
  1422 tests, 1 failure, `test_udr_diff`'s pair count (68): another chat's 12 new "GLA0N Chaos Salvage" copies,
  which its `play-as-salvage` branch adds to the udr filter. Checks 47-48 passed 2026-12-19 ("on in game it works").

## Shared pictures that agree (2026-12-19)

User: "please check sturmtiger unit bro, the picture when select unit is not touched by you"; pick "Name agreed
pictures". Design: `docs/superpowers/specs/2026-12-19-cameo-names-shared-pictures-design.md`; preview
`previews/cameo-names-shared-pictures.png` (cut from the built archives).

- Why it was plain: the Sturmtiger tank and the Salvage General's Sturmtiger Emplacement share one portrait and one
  unit picture (`SUKingSturm_L`, `SUKingSturm`), and a shared picture was named only when every user agreed on the
  name **and** the icon.
- Now a shared picture is named when every user has a name and they agree: the same name, or one name that starts
  every other at a word boundary (`_agreed_name`: "Sturmtiger" for both). The kind icon only when every user agrees
  on it, else none. The badges keep their rule (only when every user agrees: the Spy Drone shows its eye and ghost).
  Still plain: names that differ (Humm-Vee / Advanced Humm-Vee, check 20), only the first words alike (SCUD
  Launcher / SCUD Position), a use without a name.
- As built 2026-12-19 (worktree `cameo-shared-names`, from local main 850d770 with the Crazy super tanks): **15 more
  pictures named** (935 redraws, 86 left; 15 new cells): the 2 Sturmtiger pictures, Spy Drone, Police Van, Convoy
  Truck, Demo Trap, Roach, Pak-43, Cobra. Compared picture by picture with the installed builds (2026-12-18): every
  one of the 2,075 old pictures has the same pixels, `Generals.str`, `CommandButton.ini` and `CCN_CameoNames.ini`
  byte for byte the same; only the 15 pictures added to `zz_CCN_Redraw.ini`. Modern 71,608,497 bytes (sha256
  `673B22F7...`), Classic 71,608,497 (`9F27FBEB...`), Tactical 71,617,049 (`AA821436...`). The fonts differ only in
  their build time (`head` table): no reinstall.
- Installed 2026-12-19 (user: "Merge + install", then "install bro" after the first UAC prompt was cancelled):
  merged into local main as e3bbdde (not pushed); Vanguard closed gently and its `V017_!!ChaosCameoNamesTactical.big`
  replaced; the three looks copied into their `1\` folders with one UAC (hashes checked). Backups:
  `dist\backup\*.2026-12-19-before-shared.*`. Suite on the merged main: 1521 tests, 1 failure, `test_vanguard_mod`'s
  `test_real_layout`: another chat's `!!!!StartingBaseTest.gib` (2026-12-17) in the Chaos Private Tweaks add-on
  folder now loads above Private Tweaks (not this round's). Check 49 pending.

## The Vehicle Crew's own picture (2026-12-19)

User: "bro vehicle crew from gla too bro"; pick "Crew only". Design:
`docs/superpowers/specs/2026-12-19-cameo-names-vehicle-crew-design.md`; preview `previews/cameo-names-vehicle-crew.png`.

- Why it was plain: Chaos draws the GLA Vehicle Crew (the soldiers that climb out of a destroyed GLA vehicle) with
  the Fundamentalist's pictures, which the Stealth General's Fundamentalist and the upgraded Worker also use. Three
  names, so no name fits the shared picture.
- Now the crew has its own copies, `CCN_GLAInfantryTankCrew_L` (portrait) and `CCN_GLAInfantryTankCrew` (unit
  picture), drawn with `Vehicle Crew`, the soldier icon and its can-hit badge (ground now, no air). Every look ships
  a copy of Chaos's `Data\INI\Object\GLA\Vanilla\Infantry\TankCrew.ini` (12,589 bytes, the crew its only object)
  whose `SelectPortrait` and `ButtonImage` lines name them; every other byte is Chaos's
  (`cameo_names.OWN_PICTURES` / `own_pictures`; a Chaos change to that file stops the build with
  `OwnPictureMismatch`). The Fundamentalist and the Worker keep the shared pictures, plain.
- **A copy freezes Chaos's file:** after a Chaos update rebuild Cameo Names (as before). No other archive ships that
  path (checked: GenLauncher add-ons, `dist`, Vanguard's mod folder and patch overlay); in Vanguard the Cameo Names
  archive (V017) loads after Chaos's INI (V008), so the copy wins there too.
- As built 2026-12-19 (worktree `cameo-vehicle-crew`, from local main b5cbb89): 937 redraws, 86 left, 580 new
  cells. Compared picture by picture with the installed builds: all 2,090 old pictures the same pixels,
  `Generals.str`, `CommandButton.ini` and `CCN_CameoNames.ini` byte for byte the same; new are the crew's 2
  pictures and `TankCrew.ini`. Modern 71,621,536 bytes (`4F097F3C...`), Classic 71,621,536 (`CDC2DCD5...`),
  Tactical 71,630,088 (`78E85922...`). Contra rebuilds byte for byte the same (no Contra reinstall); tip box the
  same; fonts not changed.
- INSTALLED 2026-12-20 (user: "go bro", then "install bro"; the first UAC prompt was cancelled). Main had moved on
  (Heavy Weapons Plant for every general, dozer menu tidy), so main was merged into the branch first (b170b73;
  redraw pin the sum: 965 redraws, 86 left, 593 new cells), then the branch into local main (2f2ebde, not pushed).
  Suite file by file on the merge: 1609 tests, 1 failure, the known `test_vanguard_mod.test_real_layout`
  (another chat's StartingBaseTest add-on). Rebuilt from the merge and compared picture by picture with the
  installed builds (the plant round's): all 2,139 pictures the same pixels, every other file byte for byte the
  same, new only the crew's 2 pictures and `TankCrew.ini`. Modern 74,797,194 bytes (`570DD0ED...`), Classic
  74,797,194 (`22CF6A39...`), Tactical 74,805,982 (`DB263035...`): copied into their `1\` folders with one UAC
  (hashes checked) and the Tactical look to Vanguard's `V017_!!ChaosCameoNamesTactical.big` (hash checked).
  Backups: `dist\backup\*.2026-12-20-before-crew.gib`. Contra, fonts and Tooltip Marks not touched. Check 50
  pending.

## Own build-button pictures (2026-12-20)

User: "is there any unit sharing same pic but different unit? i think you can generate with codex bro to make it
different"; picks "Build menu only", "Chaos art first", Codex model gpt-6.3-astra, the Demolition Jarmen Kell keeps
Chaos's "Ricardmen Kellos" meme picture, meme versions for the Walking Stuka (mech legs), Fire Drill (evacuation) and
Mega Man Cannon (human cannonballs), the Frog Rocket Launcher's first version. Design:
`docs/superpowers/specs/2026-12-20-cameo-names-own-button-art-design.md`; previews `previews/cameo-names-own-art.png`,
`previews/cameo-names-own-art-meme.png`; as built `previews/cameo-names-own-art-built.png`.

- **What changes:** 36 build buttons of 20 units that showed a differently named unit's picture (the Flak Trooper
  the Stinger Site's, the Command Tank the Battlemaster's, the Cruise Missile Silo the ICBM's...) are drawn from their
  own picture, with name, icon and badges as before. The unit the picture was drawn for keeps it. 18 pictures are
  Codex's (600 x 480 in `tools\pictures\ccn_<unit>.png`); the Fanatic takes Chaos's own `SUFanatic` and the Roach
  Chaos's unused `SRBrdm`. Table: `cameo_names.OWN_BUTTON_PICTURES`; a Chaos change to a listed button stops the
  build with `ButtonPictureMismatch`.
- **Not changed (by design, "Build menu only"):** the build queue and the selected unit's big picture keep Chaos's
  art (the Flak Trooper's portrait is still the Stinger Site's). Still shared on purpose: the Marker Cannon power
  (one power, two buttons) and the Demolition Jarmen Kell's meme picture.
- **Nothing new is shipped:** the Codex pictures are read by the build only and drawn onto our sheets like any
  Chaos picture; `CommandButton.ini` points the 36 buttons at their new cells.
- As built 2026-12-20 (worktree `cameo-own-art`, from origin/main b3741ff): 965 redraws, 86 left, 592 new cells (the
  Fanatic's unit picture now shares its button's cell); 1,174 button cells (was 1,176: the 5 Flak Trooper buttons
  were 4 cells on 3 Stinger pictures, now 2, with and without the Stealth General's ghost badge; every other unit
  one for one). Compared with the installed builds button by button: exactly the 36
  buttons look different; 11 other buttons' cells were renamed (`CCN_SUStinger_2` -> `CCN_SUStinger`) with the same
  pixels; all 965 redraw pictures the same pixels; `Generals.str` and every other file byte for byte the same (the
  redraw file only moved cells). Modern 74,797,211 bytes (`3F2CF4F5...`), Classic 74,797,211 (`87B3ECCE...`),
  Tactical 74,805,999 (`4AC071E8...`). Contra rebuilds byte for byte the same (no Contra reinstall); fonts and tip
  box not changed.
- Checked before install: suite file by file 1,618 tests, 1 failure, the known `test_vanguard_mod.test_real_layout`
  (another chat's StartingBaseTest add-on); one fresh reviewer: ready to merge, no Critical or Important findings.
- INSTALLED 2026-12-20 (user: "wait for the review then install", then "install bro"; the first UAC prompt was
  cancelled): the 3 looks copied into their `1\` folders with one UAC (hashes checked: `3F2CF4F5...`,
  `87B3ECCE...`, `4AC071E8...`) and the Tactical look to Vanguard's `V017_!!ChaosCameoNamesTactical.big` (hash
  checked). Backups: `dist\backup\*.2026-12-20-before-ownart.gib`. Contra, fonts and Tooltip Marks not touched.
  Check 51 pending.

## Real-model pictures (2026-12-21)

User: "bro when you create new art, are you reading the real texture and unit/building shape so you can more
sharply generate the new art?" (they were not: Codex drew from names and the shared picture, and guessed wrong on
several, such as a turret on the turretless Command Tank and an airbase for the Air Support Center office). Picks:
"Yes, make it a tool", "Redraw all 18" (Fire Drill is a power with no model: kept), "Codex poses them" (soldiers
render in a T-pose), then per unit on the preview. Design:
`docs/superpowers/specs/2026-12-21-cameo-names-real-model-art-design.md`; preview
`previews/cameo-names-real-model-art.png` (installed | real model | new).

- **The tool:** `tools/w3d_render.py` reads Chaos's W3D models (meshes, bones, separate skeletons for soldiers),
  their textures (Chaos, Zero Hour, then the original Generals folder, as the game does) and draws them with team
  colours from the button pictures' angle, 600 x 480. It draws only what the game shows by default: each Draw
  module's `HideSubObject` / `ShowSubObject` lines are applied the engine's way (`W3DModelDraw.cpp`
  `doHideShowSubObjs`: full or after-the-dot name, any case, plus every part on a bone below), and it says when a
  unit spawns another one it does not draw (the SCUD Position's launcher truck). All 2,126 default Chaos models
  load; a part it could not draw stops it with `W3DMismatch`. `python -I render_unit.py <Object> [...] --out <folder>`
  draws any Chaos unit or building (`<Object>.png`); `--own-art --out <folder>` draws the 17 own-art units
  (`<slug>.png`). Add `--views` for `<name>_views.png` too: the same parts from 6 labelled angles (front-left =
  the button angle, back-left, back-right, front-right, left side low, top; 2026-12-21) so a redraw also knows the
  unit's back and far side. A label names the unit's own sides that face you: "back-left" shows its back and its
  left side (front = the way it drives; seen from the front, its left side is on your right). Future Codex briefs pass that sheet as a reference picture (Codex takes 5: render, views
  sheet, installed picture, shared picture, 1 style picture). Needs numpy. Renders, Codex's pictures and prompts are
  in the git-ignored `dist\own-art\v3-real\`.
- **What changes:** Codex (gpt-6.3-astra) redrew the 17 from each render (keep the real shape and paint), the
  installed picture (keep the idea; the Walking Stuka's legs and the Mega Man Cannon's human cannonballs stay) and
  the old shared picture (stay different). The user took 13 new pictures: Advanced Humm-vee, Cruise Missile Silo,
  Laser Uplink Cannon, Air Support Center, Sentinel Tower, Ramjet Tank Hunter, Nuclear Warfare Bunker, Phosphorus
  Demo Trap, Angry Man, Frog Rocket Launcher, Mega Man Cannon, Anti-Tank Redoubt, SCUD Position. Kept: Flak
  Trooper, Command Tank, Immolator Cannon, Walking Stuka (and Fire Drill). Only `tools\pictures\ccn_<unit>.png`
  of those 13 change; no code or table change in the build.
- **Review fix (one fresh reviewer):** the first renders ignored the hide lines, so the SCUD Position looked like a
  missile on a rail in a fortified pit (in game: a SCUD truck parked in a sandbag ring), the Mega Man Cannon had camo
  nets and the Frog two raised turret pieces the game hides. After the fix only those 3 renders changed (the other
  14 pixel for pixel the same); the user had all 3 redrawn from the corrected renders: SCUD Position and Frog on the
  first try, the Mega Man Cannon on the third ("made the cannon the center of attention"). As built preview:
  `previews/cameo-names-real-model-art-built.png` (before | real look | now).
- As built 2026-12-21 (worktree `cameo-real-model`, from local main 13e6910): compared with the installed builds
  button by button, exactly the 20 buttons of the 13 units look different (5 Cruise Missile Silo and 4 Mega Man
  Cannon buttons, one each for the rest); no cell renamed; all 965 redraw pictures the same pixels; every other
  file byte for byte the same. Modern 74,797,211 bytes (`266AEBBB...`), Classic 74,797,211 (`588FFAEB...`),
  Tactical 74,805,999 (`DDED4FF2...`). Contra does not use these pictures (no Contra rebuild).
- Checked before install: suite file by file 1,650 tests, 1 failure, the known `test_vanguard_mod.test_real_layout`
  (another chat's StartingBaseTest add-on); one fresh reviewer: 1 Critical (the hide lines) + 1 Important (parts
  dropped silently) fixed with tests, 6 Minor deferred.
- INSTALLED 2026-12-21 (user: "wait for the review then install"; no UAC, the Addons folders are writable): the 3
  looks copied into their `1\` folders (hashes checked: `266AEBBB...`, `588FFAEB...`, `DDED4FF2...`) and the
  Tactical look to Vanguard's `V017_!!ChaosCameoNamesTactical.big` (hash checked). Backups:
  `dist\backup\*.2026-12-21-before-realmodel.*`. Contra, fonts and Tooltip Marks not touched. Check 52 pending.

## What is inside `dist\!!ChaosCameoNames.gib`

- `Art\Textures\CCN_Cameos_00.tga` ... `_21.tga`: 1024 x 1024 sheets, each picture 120 x 96 (1,779 buttons on
  1,151 pictures, 361 of them with a can-hit badge and 142 with a stealth badge, plus 560 pictures for the redraws;
  2026-12-06). `!!ChaosCameoNamesClassic.gib` and
  `!!ChaosCameoNamesTactical.gib` have the same files; only the sheets' pictures differ, and Tactical's
  `Generals.str` carries its tooltip font's icons (see "Tactical tooltip font").
- `Data\INI\MappedImages\TextureSize_512\CCN_CameoNames.ini`: one `CCN_...` picture entry per button picture.
- `Data\INI\CommandButton.ini`: Chaos's file, the listed buttons pointed at the `CCN_...` pictures and the build
  buttons' tooltips at their `CCN_TIP:...` texts; since 2026-12-08 followed by the Chaos Heavy Weapons Plant's 2
  buttons (named and numbered the same way), because the game reads only this one file.
- `Data\Generals.str`: Chaos's text with Tooltip Marks' marks, plus one `CCN_TIP:<button>` text per build button
  (its Chaos text and a numbers line), see "Numbers in build tooltips".
- `Data\INI\MappedImages\HandCreated\zz_CCN_Redraw.ini`: 915 of Chaos's own picture names (unit portraits, unit
  pictures, upgrade pictures) defined again on our sheets. The game reads `HandCreated` after the other picture
  folders and files by name ignoring case, and keeps the last definition (engine source `Image.cpp`,
  `INIMappedImage.cpp`), so these replace Chaos's. Picture files are not part of the online game check.

`!!` sorts before Chaos's `!Shw_ini.gib`, so the game keeps our `CommandButton.ini` and `Generals.str`. It shares no file with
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
5. Tactical's tooltip font (2026-12-03): also copy `dist\!!!!!!ChaosTipFont.gib` into
   `...\Addons\Chaos Cameo Names Tactical\1\`, and install `dist\CCNTipMono.otf` for your user (no UAC): right-click
   it, **Install**, or in PowerShell:

   ```powershell
   $dst = "$env:LOCALAPPDATA\Microsoft\Windows\Fonts\CCNTipMono.otf"
   New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
   Copy-Item dist\CCNTipMono.otf $dst -Force
   New-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts' -Name 'CCN Tip Mono (OpenType)' `
       -Value $dst -PropertyType String -Force | Out-Null
   Add-Type -Namespace CCN -Name Gdi -MemberDefinition `
       '[DllImport("gdi32.dll", CharSet = CharSet.Unicode)] public static extern int AddFontResourceW(string f);'
   [void][CCN.Gdi]::AddFontResourceW($dst)
   ```

   The registry line keeps it after a restart; the last line makes it usable now. Replacing it later: close the
   game first.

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
| 16 | Select a unit (Nuke Cannon, Construction Dozer): its big picture bottom right shows its name and kind icon | Our `zz_CCN_Redraw.ini` not read last: tell Claude |
| 17 | The small upgrade pictures under it show names (Composite Armor, Flex Tape!); bought ones light up as before | Note the unit |
| 18 | A factory's build queue (a few units queued) shows named pictures | Note the factory |
| 19 | Units inside a Chinook, Battle Bus or bunker show named pictures on their exit buttons | Note the transport |
| 20 | A shared picture stays plain: select an Advanced Humm-Vee (its big picture has no name) | Tell Claude if it shows a wrong name |
| 21 | A captured tech building (Oil Derrick, Spy Satellite) shows only its name on its big picture, no sentence | Note the building |
| 22 | A Sturmtiger dropped by the GLA General's Power, and the Ambassador inside an Anti-Air Car: their pictures stay plain | Tell Claude if a name shows |
| 23 | Overlord's build tooltip ends with two lines, `HP 1100 · Speed 20 · Build 20s` and `Ground: Range 175 · Dmg 80 [70/s]`, under its `- WEAK vs.` line | Our `Generals.str` isn't loaded: check the add-on is on |
| 24 | Air Force General's Airfield tooltip says `HP 2500` (the normal Airfield `HP 1500`) | Note the button |
| 25 | Tooltips still show the `+ STRONG vs.` / `- WEAK vs.` marks; no tooltip shows `MISSING` | Note the button |
| 26 | Badges: Ranger ground; Missile Defender both; Gun Battery air; Avenger air only; Overlord ground with outlined air | Note the button |
| 27 | Battle Bus and Humvee filled both (they come with a gunner inside); China Bunker outlined both; Troop Crawler outlined ground | Note the button |
| 28 | No badge on the Dozer, Ambulance or a power plant | Note the button |
| 29 | Select an enemy unit: its big picture shows its badge | Note the unit |
| 30 | A veteran unit's build button / queue picture: chevron top right, badge top left, both visible | Tell Claude if they overlap |
| 31 | Damage: Hand of Nurgle `Dmg 150 [10/s]`, Raptor `Dmg 100` (no per second), Avenger `Dmg 30 [75/s]`; no `Dmg` on the Dozer | Note the button |
| 32 | Hidden damage: Tank General's Emperor Overlord `Dmg 90 [93/s]`, Stinger Site `Dmg 40 [32/s] ×3` (the `×` shows, not a box), Angry Mob `Dmg 10 [16/s] ×8 + 25 [14/s] ×12` on one line, Terrorist `Dmg 500`, Grinder Cannon `Dmg 264 [48/s]` | Note the button |
| 33 | One line per target: Gattling Tank `Ground: Range 150 · Dmg 15 [38/s]` then `Air: Range 350 · Dmg 12 [30/s]` under `HP 300 · Speed 40 · Build 8s`; Missile Defender one line `Ground + Air: Range 175 · Dmg 40 [40/s]`; Stinger Site `Ground: Range 225 · Dmg 40 [32/s] ×3` and `Air: Range 400 · Dmg 30 [24/s] ×3`; Airfield one line `HP 1500 · Power -1 · Build 30s` (Power since check 34's build); ME262 (Salvage General) only `Air: Range 430 · Dmg 8 [120/s]`; Flak Trooper `Air: Range 400` with no `Dmg`; Humm-Vee its own `Ground: Range 150 · Dmg 15 [56/s]` then `Inside: Missile Defender ×2`; Battle Bus only `Inside: RPG Trooper ×4` under its top line (the × shows, not a box); no line cut off or wrapped | Note the button and the line |
| 34 | Cooldown, research and power: Napalm Strike on the power strip ends with `Cooldown 3:00`; promotion screen A10 Strike (levels 1-3) ends with `Cooldown 4:00`, Carpet Bomb has no Cooldown; Bunker Busters `Research 40s`; Particle Cannon `HP 7000 · Power -10 · Build 60s`; Power Plant `Power +5`; Booby Trap `Cooldown 7.5s`; GPS Scrambler `Cooldown 4:00`; Summon the Balrog (Mordor) shows its numbers; no line wrapped | Note the button and the line |
| 35 | Weapon buttons: Lockdown MRLS EMP Rockets ends with `Ground: Range 350 · Dmg 35 » 53 [30 » 45/s]` (the `»` shows, not a box); Ranger Flash-Bang ends with `Range 175`; Scourge Anthrax Beta `Ground: Range 450 · Dmg 125 » 200 [22 » 36/s]`; MBT HE Shells shows Chaos's text only; no line wrapped | Note the button and the line |
| 36 | Tactical on: tooltips draw in Comic Shanns (CCN Tip Mono 7) with icons: Crusader `♥ HP 500 · ◔ Speed 40 · ◷ Build 10s` and `⌖ Range 150 · 💣 Dmg 60`, its STRONG / WEAK lines start with ▲ / ▼; EMP Rockets `35 → 53`; Napalm Strike `⧗ Cooldown 3:00`; Bunker Busters `⚗ Research 40s`; Airfield keeps `Power Required: 1` then `⚡ Power -1`; the `·` dots show; nothing is a box or a `¤ ¦ ¨` letter; no line of ours wraps | Still Comic Sans with `¤ ¦ ¨` letters: the box file did not win (GenLauncher did not link `!!!!!!ChaosTipFont`, or a header template still applies), tell Claude. Another plain font with `¤ ¦ ¨` letters: the font is not installed for your user |
| 37 | After the first rebuild from 2026-12-05 on: the Air Control Center's Air Superiority upgrade button (the Air Force, Super Weapon and Laser generals build the Air Control Center from the dozer's defenses; picture `OfficersClub`) shows a gold eagle medal under its name, not a black square. The picture reader now also looks in Zero Hour's `EnglishZH.big` (for the HD logos, `docs/game-logos.md`), which wins over the original Generals' `Textures.big`, as in the game | Still black: tell Claude |
| 38 | Stealth badge: the Stealth General's Jarmen Kell build button has one block top left: the jet / tank tiles, then a filled green eye (top) and a filled violet ghost (bottom); Colonel Burton the ghost only (no eye: his detector only finds mines and traps); the Rebel an outlined violet ghost and no eye; the Patriot Missile System a filled eye beside its jet | Note the button and what shows |
| 39 | No can-hit badge: the Strategy Center shows an outlined green eye alone in the corner, the Radar Van a filled eye over an outlined ghost; the Construction Dozer and the Cold Fusion Reactor have no tiles | Note the button |
| 40 | Select Colonel Burton or Jarmen Kell (yours or an enemy's): the big picture bottom right shows the same tiles | Tell Claude |
| 41 | Tooltip top lines: Battle Bus ends with `· Seats 10`, China Bunker `· Garrison 5`, Air Force General's Colonel Burton `· Max 1`, Tunnel Network `· Seats 10 shared`, Helix `· Seats 5`, Internet Center `· Seats 8 · Max 1`, Summon the Balrog `· Max 1`; Barracks, Overlord and Comanche no `Seats`, Particle Cannon no `Max`; nothing wraps | Note the button and the line |
| 42 | Tactical on, after installing the new `CCNTipMono.otf`: people icon before `Seats`, fort before `Garrison`, lock before `Max`; no `¢ ¥ §` letters | Letters: the new font is not installed (close the game, install it again) |
| 43 | After the first rebuild from 2026-12-09 (Unit Wiki branch): the Dragon Tank's napalm spray button (`Command_ChinaDragonTankUnignitedNapalmSpray`) tooltip ends with `Range 50`. The shared INI reader now also reads Chaos's indented `Weapon` blocks, as the game does, and that is the only change in the built add-ons | Note the tooltip |
| 44 | Low-power badge: the China Gattling Cannon, Patriot Missile System and Particle Cannon build buttons have a **yellow** house top right with a dark house; the Fire Base, China Bunker and every power plant keep the dark badge with the white house | Note the button and its colour |
| 45 | The Chrono Soldier's build button has a yellow soldier badge; other soldiers stay dark | Note the button |
| 46 | Select your own Gattling Cannon: its big picture bottom right has the same yellow badge. With power short (sell a power plant), the yellow ones are the ones that stop | Tell Claude |
| 47 | Affects line: as any USA general, hover the Strategy Center's Supply Lines upgrade: the tooltip ends `Research 30s` then `Affects: Oil Derrick, Supply Center`; nothing wraps | Note the button and the last lines |
| 48 | Tactical on, after installing the new `CCNTipMono.otf`: China's Chain Guns tooltip (War Factory or Industrial Plant) ends with a bullseye then `Affects: 6 vehicles, 1 aircraft, 1 soldier, 3 buildings` | An `ª` letter: the new font is not installed (close the game, install it again) |
| 49 | Shared pictures: as any GLA general, drop a Sturmtiger (General's Power) and select it, or as the Salvage General select a Sturmtiger Emplacement: its big picture bottom right says `Sturmtiger`, no icon top right | Note which one and what shows |
| 50 | Vehicle Crew: as any GLA general, lose a Technical, Rocket Buggy or Marauder (53 GLA vehicles drop a crew) and select the crew that climbs out: its big picture says `Vehicle Crew` with the soldier icon; a Stealth General's Fundamentalist still shows the plain picture | The crew still plain, or a unit missing (tell Claude at once) |
| 51 | Own build pictures: any GLA general's Barracks shows the Flak Trooper as a soldier with a twin flak gun (the Stinger Site keeps its picture); any China general's War Factory shows the Command Tank with a radar dish, not the Battlemaster; the Air Force General's dozer defenses show the Air Support Center (planes over an airbase) and the Sentinel Tower as two different pictures. The queue and the built unit's big picture still show Chaos's art | A button blank or still the shared picture: note which |
| 52 | Real-model pictures (after the 2026-12-21 install; replaces 51's Air Support Center and Sentinel Tower looks): the Air Force General's dozer shows the Air Support Center as a grey office building with a radio mast and a plane overhead, and the Sentinel Tower as a round stone watchtower with a blue flag; the plain GLA worker's base defenses show the SCUD Position as a SCUD truck parked in a sandbag ring, missile raised; the plain GLA, Toxin, Demolition or Salvage worker's Mega Man Cannon is a big brown-and-green mortar in a sandbag pit firing three little men; the Tank General's Barracks shows the Ramjet Tank Hunter as a red-helmeted soldier kneeling and firing. Each looks like the unit you then build | A button blank, or a picture that does not look like the built unit: note which |

- In multiplayer, every player needs the same add-on (it changes an INI file), or turn it off.

## Results

- 2026-12-19 user: "on in game it works" (the Affects line, installed 2026-12-17): checks 47-48 passed. Same message:
  "please check sturmtiger unit bro, the picture when select unit is not touched by you" -> the shared pictures round
  (`docs/superpowers/specs/2026-12-19-cameo-names-shared-pictures-design.md`).
- 2026-12-08, Heavy Weapons Plant (`docs/heavy-weapons-plant-install.md`): every look now always carries that
  add-on's 4 text labels and its 2 buttons. The reader layers the plant's INI files over Chaos
  (`Chaos.add_overlay`). Final review fix: the user's exe reads one CommandButton.ini only, and ours wins, so ours is
  now built from the plant's copy (Chaos's file + the plant's 2 buttons at the end): the 2 buttons get `CCN_` pictures
  (`CCN_PRIVHWP_Plant`, `CCN_PRIVHWP_V4`) and `CCN_TIP` tooltips like Chaos's own. Chaos's part of CommandButton.ini
  is byte-equal with and without the plant. 1,781 buttons (2 more), 1,434 `CCN_TIP` texts (2 more), 917 redraws (2
  more: the plant's picture and portrait, 561 new cells). **Install it only together with the plant's rebuilt
  archive, and never run the plant with an older Cameo Names**: the plant's button lists name 2 buttons an older
  CommandButton.ini lacks, and the game would not start. Not installed yet.
- 2026-12-06, stealth badge + Seats / Garrison / Max: "what other recommended idea for cameo again bro?" -> picked
  "Stealth badges" and "Seats and limits", "C: 2x2 block", "Badge only", "Add icons". Built in the worktree
  `.claude\worktrees\cameo-stealth-seats` (its own `dist\`), not installed yet: 1,779 buttons on 1,151 pictures (was
  1,132), 361 with a can-hit badge, 142 with a stealth badge; 915 redraws with 560 new cells (was 552). 146 tooltips
  gain the new fields (78 Seats, 22 Garrison, 63 Max), all on the top line; against main's `dist\` build every other
  tooltip is unchanged. The final review (fresh reviewer) caught two stealth rules, fixed before install: detectors
  that only find mines and demo traps (every Dozer and Worker, Colonel Burton) no longer get the eye (user: aircraft-
  and infantry-only seers keep it, "Keep eye"), and a rider vehicle without a starting rider uses its own stealth.
  Modern 71,597,185 bytes (sha256 `E9379600...`), Classic 71,597,185 (`E8F7E93D...`), Tactical 71,605,479
  (`5F1D34A4...`); `!!!!!!ChaosTipFont.gib` unchanged (`5CD4483F...`); `CCNTipMono.otf` 125,356 bytes (3 new icons:
  install it again with Tactical). 778 tests pass. Preview: `previews/cameo-names-stealth-seats.png`.
  Installed 2026-12-07 ("continue to install bro"): merged into main (a72879d, 781 tests), rebuilt there with the
  same archive hashes, all three looks copied into their `1\` folders with one UAC (hashes checked) and the new
  `CCNTipMono.otf` installed for the user (old one unloaded first; a new process finds "CCN Tip Mono"). Backups:
  `dist\backup\*.2026-12-07-before-stealth.*`. Checks 38-42 pending.

- 2026-12-03, Tactical tooltip font: "can we use maple mono font on tooltips?" -> "i need maple mono font for
  tooltip so we can use symbol bro" -> "let we use comicshans bro"; size 7, all four symbol sets, icon + word,
  "tactical only for now". Maple Mono NF's icons draw as boxes in the game's text drawing and Generals.str holds no
  character above 255, so CCN Tip Mono puts 11 icons on unused Latin-1 characters. Modern and Classic unchanged
  (sha256 `A150079B...`, `5EA65E93...`); Tactical 71,600,044 bytes (`3EDD4800...`), plus `!!!!!!ChaosTipFont.gib`
  12,835 bytes (`5CD4483F...`) and `CCNTipMono.otf` 127,632 bytes (its hash changes with every build: a timestamp).
  Final review: the boxes' `LabelSmall` header template (Chaos: Comic Sans MS 8) would have won over our font, so the
  box file now drops it and names size 14; the user re-picked size 7 against the real Comic Sans ("7"). 580 tests
  pass. Installed 2026-12-04 ("Install now"): both archives into `Chaos Cameo Names Tactical\1\` (hashes checked),
  the font for the user (a new process finds "CCN Tip Mono" by name); Tactical is the look on. Check 36 passed
  2026-12-05 ("tooltip with symbol is a success"): GenLauncher links the second archive from the add-on folder and
  the game finds the per-user font.

- 2026-12-03, weapon buttons: "go next round bro, weapon buttons"; upgrades "can you add changed like 35 -> 53 with
  mini arrow like my exampel?" -> "» with spaces"; odd weapons "Range only". 135 of the 212 weapon switch / fire
  buttons get their weapon's line (27 with an arrow, 19 Range only); 1432 tooltips with numbers or times. The final
  review found 5 wrong lines, fixed before install: `Dmg 10` on the Tech Airport call-ins, downgrade arrows on the
  Enforcer from an upgrade set it never gets, and vehicles that carry a button through their rider (Jarmen Kell's
  bike, the Exo Suit) were not counted. Chaos's text and every earlier tooltip unchanged (diff against the installed
  build: 0 changed, 135 added, one added `DescriptLabel`). 514 tests pass. Rebuilt all three looks, 71,592,076 bytes
  each (sha256 Modern `A150079B...`, Classic `5EA65E93...`, Tactical `0BF46CE3...`); backups
  `dist\backup\*.2026-12-03-before-weapons.gib`. Installed 2026-12-03 into all three Addons folders (one UAC,
  hashes match). Check 35 pending.

- 2026-12-02, cooldown, research and power: "nice idea bro, go 1,2,3 bro, also please make recheck if there is button
  that overlook bro". Power in the top line everywhere (user's pick, even where Chaos already says "Power
  Required"), `Cooldown 3:00` on 409 power buttons and 55 promotion texts, `Research 40s` on 143 upgrade buttons,
  Summon the Balrog's numbers-only tooltip. The recheck left 212 weapon switch / fire buttons for the next round.
  The final review found the GPS Scrambler buttons name three powers; the game reads the first, and so does the
  tool now (`Cooldown 4:00`; its promotion text left as is, 4:00 / 3:00 by general). 427 tests pass. Rebuilt all
  three looks, 71,573,897 bytes each (sha256 Modern `CDDAF511...`, Classic `D8EFDBDC...`, Tactical `868ABF89...`);
  backups `dist\backup\*.2026-12-02-before-cooldown.gib`. Installed 2026-12-02 into all three Addons folders (one
  UAC, hashes match). Check 34 pending.

- 2026-12-02, one line per target: "is damage to shoot air unit is different damage to shoot ground unit?" -> "yes bro
  add the air gun too, redesign the word again bro" -> pick B: `HP · Speed · Build`, then `Ground:` / `Air:` /
  `Ground + Air:` lines with Range and Dmg (built on the personal account). Before install the user turned down
  soldiers' damage on a vehicle ("i look at humvee not inside"): starting passengers now show as
  `Inside: Missile Defender ×2`, without damage (17 tooltips). 413 tests pass. Rebuilt all three looks, 71,493,345
  bytes each (sha256 Modern `1048C0FC...`, Classic `EBFE1B28...`, Tactical `5716847D...`); installed 2026-12-02 into
  all three Addons folders (one UAC, hashes match). Check 33 pending.

- 2026-12-02, second round: "you have already re check that unit which doesnt have dps but it can attack?" A survey
  found 69 attackers without `Dmg`; the user took groups 1-3 ("yes bro do the work first and we install it together
  with overlord fix"). Now read: the gun behind a stand-in (shell payload, aura, gun fired on order, anti-air-only
  gun), crews (`×` head counts), suicide blasts, real damage-1 guns; weapon fields given twice read the engine's way
  (last line). 70 of 795 build objects changed, 60 tooltips in the game (the other 10 are on no button). Rebuilt all
  three looks, 71,487,010 bytes each (sha256 Modern `3935FD0B...`, Classic `DE29ADA6...`, Tactical `8C448F40...`);
  398 tests pass. Installed 2026-12-02 into all three Addons folders together with the Emperor fix (one UAC
  prompt, hashes match); awaiting checks 31-32. The installed build before both is kept as
  `dist\backup\*.2026-12-02-before-emperor.gib`.

- 2026-12-02: first in-game look at check 31: "the overlord special for tank china general no dps". The Tank
  General's Emperor Overlord had no `Dmg` (a damage-1 dummy gun listed before its real gun). Fixed: a stand-in now
  takes the next gun of the same set that hits the same targets; it shows `Dmg 90 [93/s]`. Only this tooltip changed
  (1 of 795 build objects; `Generals.str` differs in that one entry). Built 71,486,167 bytes each (sha256 Modern
  `0D97A712...`, Classic `C6929451...`, Tactical `05778F78...`), 369 tests; installed with the second round above.

- 2026-12-01: damage added to the build tooltips, numbers now on two lines (user's pick C, first line HP, Range,
  Dmg; per second in brackets). After the final review (damage-1 placeholders left out, no `[0/s]`, the aim before
  firing counted) rebuilt all three looks, 71,486,151 bytes each (sha256 Modern `3613B4D8...`, Classic
  `8F8E1246...`, Tactical `EB48E411...`); 744 build tooltips, 408 with `Dmg`, 385 of them with per second.
  368 tests pass. Old builds kept as `dist\backup\*.2026-12-01-before-damage.gib`. Installed 2026-12-02 into all three Addons folders (one UAC prompt, hashes match); awaiting check 31.

- 2026-11-30: tooltip numbers and the can-hit badge checked in game (Tactical look): "tooltip and attack badge work
  wonderfully". Checks 23-30 passed.
- 2026-11-29: numbers in build tooltips + "what it can hit" badge (plan
  `docs/superpowers/plans/2026-11-29-cameo-names-tooltip-numbers-attack-badge.md`). All
  three looks: 71,479,711 bytes each, 22 sheets; 1,779 buttons on 1,132 pictures (351 with a badge), 915 Chaos
  pictures named in place (446 portraits, 433 unit pictures, 102 upgrades; 552 new pictures), 101 shared left
  plain; 744 build tooltips with numbers. Can-hit over the objects of every build button: units 255 ground /
  110 both / 29 ground + air later / 8 both later / 9 ground later / 6 air / 81 none; buildings 24 ground /
  16 air / 14 both later / 6 ground + air later / 10 both / 176 none. 320 tests. sha256:
  Modern `0ADB101E...6871D767`, Classic `B0733567...967686DC`, Tactical `1779B13B...DA7990DF`. Previous builds in
  `dist\backup\*.2026-11-29-before-badge.gib`. Preview `previews\cameo-names-badge.png`. Installed 2026-11-29 into
  all three add-on folders (one admin prompt; installed files' sha256 match the build). Checks 23-30 are next.
- 2026-11-29: the user saw "Cold Fissusion" and "Bush Wookie" on unit panel pictures. Those are Chaos's own unit
  names (the unit's DisplayName, 179 differ from the build button's name, mostly jokes); the user chose to keep them
  ("if that the jokes, we adapt to jokes") and Chaos's spelling too, but to tidy Chaos's slips ("just correct the
  stray dot or symbol"). Our bug: the line-break code in "Crate \n Drop" was drawn as the two characters `\n`. Now a
  stray end dot goes (166 taunt buttons "Taunts.", Scout Car, Launch Smoke Grenades, Ambulance / Stryker Repair Crew,
  the taunt menu buttons; "B.L.T." keeps its dots), the leftover "Rider N Test |" label goes (5 Technical rider
  buttons show Anti-Infantry Gun ... Flak Cannon), and the space before the colon goes (2 doctrine upgrades). 21
  pictures changed per look, the other 2,018 pixel-identical; the Ambulance Repair Crew upgrade picture now reuses its
  button's cell (539 new pictures). 259 tests. sha256: Modern `F24689A2...1784084F`, Classic `71FDFE92...D5C2E11E`,
  Tactical `6E7649BD...BD95711E`. Previous builds in `dist\backup\*.2026-11-29-before-tidy.gib`. Preview
  `previews\cameo-names-tidy.png`. Installed 2026-11-29 into all three add-on folders (one admin prompt; installed
  files' sha256 match the build). To check in game: the taunt buttons say "Taunts", a Technical's rider buttons say
  Anti-Infantry Gun ... Flak Cannon.
- 2026-11-28: unit panel, build queue and passengers (user's request with a screenshot of the unit panel; plan
  `docs/superpowers/plans/2026-11-28-cameo-names-panel.md`). All three looks rebuilt after the final review's two
  fixes (every selectable unit counts; tooltip sentences cut): 67,334,185 bytes each, 21 sheets; 915 Chaos pictures
  named in place (446 portraits, 433 unit pictures, 102 upgrade pictures), 540 new pictures, 101 shared pictures
  left plain. Buttons unchanged (`CommandButton.ini` and `CCN_CameoNames.ini` byte-identical to the previous build).
  sha256: Modern `4D493098...AA9D4258`, Classic `C6EAF248...CEA4D10E`, Tactical `5ECD788C...D24F3C32`. Previous
  builds in `dist\backup\*.2026-11-28-before-panel.gib`. Preview:
  `previews\cameo-names-panel.png`. Installed 2026-11-28 into all three add-on folders (one admin prompt; installed
  files' sha256 match the build). The user had the **Tactical** look switched on in their last game. Checks 16-22
  are next.
- 2026-11-28 (after a laptop restart fixed a GenLauncher crash unrelated to the add-ons): the user reported Cameo
  Names "working" in game. GenLauncher had linked the **Classic** look for that game (13:09), so Classic is the look
  in use. Checks were not reported one by one.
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

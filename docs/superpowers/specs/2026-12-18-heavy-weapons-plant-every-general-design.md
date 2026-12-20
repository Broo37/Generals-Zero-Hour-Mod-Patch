# A Heavy Weapons Plant for every general (Crazy Mod units): design

Date: 2026-12-18. Status: **approved by the user, 2026-12-19 ("approved bro")**; built 2026-12-19 (branch
`hwp-every-general`, plan `docs/superpowers/plans/2026-12-19-heavy-weapons-plant-every-general.md`; as built:
`docs/heavy-weapons-plant-install.md`).

## Intent

Kwai already has a **Heavy Weapons Plant** (`tools/heavy_weapons_plant.py`, installed 2026-12-08). It builds the V4
Launcher and two Crazy Mod tanks, the Lead Beam and the Gattlinglord, with no build limit and no hero tag
(`docs/superpowers/specs/2026-12-18-crazy-super-tanks-design.md`). The user plays these and wants the same idea for
the other generals: each general gets his own plant, which builds the **Crazy Mod** units for his side.

The user's calls, in chat on 2026-12-18:
- "on thrax, leang, salvage we leave it, the rest will need heavy weapon plant". So there are **11 new plants**:
  plain USA, Air Force (Granger), Super Weapon (Alexander), Laser (Townes), Armor, plain China, Infantry, Nuke (Tao),
  plain GLA, Demolition (Juhziz) and Stealth (Kassad). Kwai's plant stays as it is.
- "option 1". Generals Crazy gave no unit of their own (Granger, Alexander, Townes, Armor, plain GLA) **share their
  side's Crazy units**: every USA plant builds the USA Crazy units, and plain GLA builds Crazy's Cookie General units.
- "your pick bro" on how to build it: approach A below.
- Earlier: "add gattling nuke cannon for tao". It goes in Tao's plant.

The rules are the same as for Kwai's tanks. Private use only: nothing from Crazy Mod is ever committed. Only the
human builds these units (the plants are in no AI build list). Multiplayer is out of scope.

## What each plant builds

| Plant of | Units (Crazy's names and numbers) | Where Crazy had them |
|---|---|---|
| Kwai (exists) | V4 Launcher, Lead Beam, Gattlinglord: **unchanged** | (as built) |
| plain China | **Lead Beam** (`ChinaTankUberGattling`, the same object Kwai builds), **Nunchaku Tank** (`ChinaTankNunchaku`, $800, melee) | plain China War Factory / Command Center |
| Infantry | **M.R.L.S.** (`Infa_ChinaVehicleMRLS`, $900, rockets range 380), **Propaganda Truck** (`Infa_ChinaVehiclePropagandaTruck`, $900, transports, heals and reinforces troops) | Infantry War Factory |
| Nuke (Tao) | **Gattling Nuke Cannon** (`Nuke_ChinaVehicleGattlingNukeLauncher`, $2500, 850 HP, range 450, 400 damage × 6 per clip), **Major Nuker** (`Nuke_ChinaInfantryMajorNuker`, $1500, a radiation sprayer soldier who places Nuke Cannon strike beacons) | Nuke War Factory / Barracks |
| plain USA, Air Force, Super Weapon, Laser, Armor | **Battletank** (`AmericaTankSuper`, $5000, 1750 HP, 6 cannons, a microwave turret and a Tomahawk turret, 4 point-defense lasers), **Buzzsaw Paladin** (`AmericaTankPaladinBuzzSaw`, $1100, melee), **Fan Truck** (`AmericaVehicleFanTruck`, $800, blows units away, no damage) | plain USA War Factory (the Battletank had **no** button in Crazy) |
| plain GLA | **C.F.O.** (`Cook_GLAVehicleCFO`, $1200, hovering gunship), **Quad Cookie** (`Cook_GLAVehicleQuadCannon`, $800), **Cookie Crawler** (`Cook_GLAVehicleBattleBus`, $1000, carries 6 infantry, Doughball Wheels built in: speed 110), **Jordan** (`Cook_GLAInfantryJarmenKell`, $1500, kills anything in one shot at range 275) | Crazy's Cookie General |
| Demolition (Juhziz) | **Terromahawk** (`Demo_GLAJetTerromahawk`, $500, a cruise missile that drops 2 terrorists) | an America Airfield list (Crazy's oddity) |
| Stealth (Kassad) | **Combat Cycle Squad** (`Slth_GLAVehicleBikeSquad`, $2500, 8 bikes), **Angry Mob** (`Slth_GLAInfantryAngryMobNexus`, $800) | Stealth Arms Dealer / Barracks |

On every unit, as the user chose for Kwai's tanks:
- **no build limit**: Crazy's `MaxSimultaneousOfType = 1` is commented out where present (Propaganda Truck, Major
  Nuker, Gattling Nuke Cannon).
- **no hero tag**: `KindOf HERO` is removed where present. None of the new units has it today; the build checks.
- The "Build Limit: 1" line is removed from every tooltip that has it.

Otherwise each unit keeps **Crazy's own numbers** (cost, health, damage, range, vision). Kwai's range-290 toughening
was a request for his two tanks only. Infantry units (Major Nuker, Angry Mob, Jordan) come out of the plant too, so
all the general's Crazy units are in one place (my call).

## Approaches considered

How the work is shared out between the plants and the units (the user took my pick, A):

- **A (chosen): one plant per general, one copy of each unit.** Each general's plant is a renamed copy of his own
  vehicle factory, the way Kwai's copies his War Factory. A unit built by several generals (the Battletank, by 5)
  exists once. Its requirements accept the matching building of any of those generals. Chaos already shares
  upgrade names across a side (`Upgrade_AmericaCompositeArmor` is the one Composite Armor for every USA general),
  so Granger's armor upgrade reaches his Battletank too.
- B: the same plants, with a separate copy of each shared unit per general (5 Battletanks). Rejected: it gains
  nothing, because the upgrades are shared anyway, and it means 5 times the objects, names and tooltips to keep right.
- C: one plant per side, built by all of that side's generals. Rejected: it has to copy one general's factory, so
  every other general gets that general's building and buttons.

The add-on itself is forced. Only one add-on may ship `Data\INI\CommandSet.ini`
(`docs/superpowers/specs/2026-12-08-heavy-weapons-plant-design.md`), so every new plant and unit goes into the
existing Heavy Weapons Plant add-on. A separate add-on would lose its button lists.

Which units go where (the user picked option 1 of 3):
1. **Chosen:** share within the side.
2. Skip the five generals with no Crazy units of their own.
3. Give those five a Chaos unit instead.

## The plants

Each plant is that general's vehicle factory copied and renamed, like `plant_object` does for Kwai today:

| Plant of | Copies (Chaos object, file) | Dozer list, slot | Requires (my call) |
|---|---|---|---|
| plain USA | `AmericaWarFactory` (usa\vanilla\buildings\warfactory.ini) | `AmericaDozerCommandSet` 12 | `AmericaStrategyCenter` |
| Air Force | `AirF_AmericaWarFactory` | `AirF_AmericaDozerCommandSet` 12 | `AirF_AmericaStrategyCenter` |
| Super Weapon | `SupW_AmericaWarFactory` | `SupW_AmericaDozerCommandSet` 12 | `SupW_AmericaStrategyCenter` |
| Laser | `Lazr_AmericaWarFactory` | `Lazr_AmericaDozerCommandSet` 12 | `Lazr_AmericaStrategyCenter` |
| Armor | `Armor_AmericaWarFactory` | `Armor_AmericaDozerCommandSet` 12 | `Armor_AmericaStrategyCenter` |
| plain China | `ChinaWarFactory` | **`ChinaDozerCommandSet_Down` 12** (second page) | `ChinaPropagandaCenter` |
| Infantry | `Infa_ChinaWarFactory` | `Infa_ChinaDozerCommandSet` 12 | `Infa_ChinaPropagandaCenter` |
| Nuke (Tao) | `Nuke_ChinaWarFactory` | **`Nuke_ChinaDozerCommandSet_Down` 11, replacing that page's repeat of Command Center** (the user's pick, 2026-12-19) | `Nuke_ChinaPropagandaCenter` |
| plain GLA | `GLAArmsDealer` | `GLAWorkerCommandSet` 11 | `GLAPalace` |
| Demolition | `Demo_GLAArmsDealer` | `Demo_GLAWorkerCommandSet` 11 | `Demo_GLAPalace` |
| Stealth | `Slth_GLAArmsDealer` | `Slth_GLAWorkerCommandSet` 10 | `Slth_GLAPalace` |

The slots were read from Chaos v49 on 2026-12-18. The build checks each one is still free and stops otherwise.

**Only slots 1-14 show on screen.** Chaos's `Window\ControlBar.wnd` (in `!Shw_wnd.gib`) has `ButtonCommand01`-`14`
and nothing more, and the engine skips a slot with no window. Chaos fills slots 15-18 only for the computer player
(its own comments say "Needed for AI"). Builder check and recon, 2026-12-18. So every plant button must sit in slot
1-14, and the build refuses anything higher.

Tao's two dozer pages use every slot from 1 to 14. Six buttons on his second page repeat a button on his first
page: Internet Cafe (1), Air Field (3), Propaganda Center (5), Speaker Tower (7), Nuclear Missile (9) and Command
Center (11). The user picked Command Center (2026-12-19): the plant takes page 2's slot 11, and Command Center stays
on page 1's slot 12. The build checks that page 2's slot 11 still holds `Nuke_Command_ConstructChinaCommandCenter`
and that page 1 still has it, and stops otherwise.

- **Like Kwai's:** $2000, 30 s, one per player, named "Heavy Weapons Plant". The requirement is the general's
  tech building (Strategy Center / Propaganda Center / Palace). Those are the same tier as Kwai's Industrial Plant:
  $2000-2500, 45-60 s, each needs the factory first.
- **Panel:** the units, plus the copied factory's Sell button. China plants also keep the factory's Mines button,
  in both its normal and its upgraded list, as Kwai's does. Other factory buttons (TOW Missile, Sentry Drone Gun,
  Scorpion Rocket, Chain Guns...) stay on the factory only.
- **Every button list the copied factory names gets a plant twin**: the plain China War Factory has four
  (normal / Upgrade / BMProduction variants). The copied object's `CommandSet` lines and its `CommandSetUpgrade`
  modules point at the twins.
- **Hotkey:** Kwai's label is "Hea&vy Weapons Plant" (V, the user's pick). V is already taken on the Laser, Armor,
  plain GLA, Demolition and Stealth dozer pages. Those plants get a second label with a letter that is free on each
  of those pages. The build checks that no hotkey clashes on any page the plant button is on.
- **Picture:** the China plants reuse Kwai's plant picture (`PRIVHWP_Plant`), which has red pagoda roofs and a V4
  rocket. The USA and GLA plants each get a new picture (the user's pick, 2026-12-19):
  - Codex draws a USA plant and a GLA plant in the same style as Kwai's: isometric, on grass, the side's building
    look.
  - Masters go in `tools\pictures\` next to `heavy_weapons_plant.png`.
  - The user picks from previews in `previews\` **before** the pictures are built in, as on 2026-12-08.
  - Each picture gets its own sheet and names (button + portrait), cut like Kwai's: 120 x 96 at the top left of a
    128 x 128 TGA.
  - All 5 USA plants share the USA picture; the 3 GLA plants share the GLA picture.
- **Tooltip:** Kwai's says "Builds heavy long-range weapons." The others say "Builds heavy weapons.". The power
  line follows the copied factory (GLA Arms Dealers use no power).

## The units: how they are copied

The Crazy reader and the walk that gathers every block a unit needs (`tools/crazy_mod.py`) carry over. What changes:

- **Roots per unit, not one fixed pair.** `ROOTS`, `OLD_RANGES`, `PICTURE_FIELDS`, `PREREQUISITES` and the
  `unlimit` / `unhero` checks become per-unit data. Kwai's two tanks keep exactly their current treatment
  (toughening, pictures, requirements). His plant's output must stay as it is, apart from the shared
  CommandSet.ini / CommandButton.ini gaining the new lists.
- **Requirements:** each Crazy building requirement becomes the same building of every general whose plant builds
  the unit. Names on one `Object =` line count as "any one of them", as Chaos's own Strategy Center line does
  (`AmericaWarFactory AmericaAirfield`). Examples:
  - The Battletank needs any of the 5 USA War Factories.
  - The Lead Beam needs `Tank_ChinaWarFactory ChinaWarFactory`, then `Tank_ChinaPropagandaCenter ChinaPropagandaCenter`.
  - The Cookie units' `Cook_GLAArmsDealer` / `Cook_GLAPalace` become `GLAArmsDealer` / `GLAPalace`. The C.F.O.'s
    `Cook_GLAAirfield` becomes `GLAArmsDealer`, because plain GLA has no airfield.
  - Science (promotion) requirements are dropped: the Buzzsaw Paladin's `SCIENCE_PaladinTank` belongs to plain USA
    only. The plant is the gate.
- **The requirements must be swapped before the walk.** Otherwise the walk follows `Cook_GLAPalace` and pulls in
  Crazy's whole Cookie base (palace, arms dealer, workers...). The 2026-12-18 recon saw exactly this.
- **Names Crazy uses but nobody defines.** The 2026-12-18 recon found:
  - `NoSound`: Crazy's empty placeholder, in about 35 sound fields.
  - `MajorNukerVoiceFear`.
  - The Fan Truck's death effect `OCL_AmericanPOWTruckDeathEffect`, which Chaos removed with the POW truck.

  Sound lines naming them are dropped, as `DROP_LINES` already does for `MassiveTankMovingLoop`. For the Fan
  Truck's death effect the builder picks Chaos's closest truck death effect, or drops the line.
- **Upgrade names Chaos lacks:** the Battletank and Buzzsaw Paladin name `Upgrade_AmericaScoutDrone` /
  `Upgrade_AmericaHellfireDrone`. Chaos has neither, and no button sells them. Verified in source on 2026-12-18:
  - `Module.cpp` `UpgradeMuxData::getUpgradeActivationMasks` throws `INI_INVALID_DATA` on an unknown name in
    `TriggeredBy` / `ConflictsWith`. That is a crash in game, the first time the module is checked.
  - Upgrade blocks can't be shipped in our Object file: `GameEngine.cpp` creates `TheUpgradeCenter` after
    `TheThingFactory`.

  So remove the modules triggered only by such upgrades, and the unknown names from `ConflictsWith`; they could
  never fire in Chaos anyway. The builder also checks that the `UpgradeCameoN` lines naming them are safe, or drops
  them. A test covers every copied block: every upgrade name must exist in Chaos. Kwai's two tanks pass today
  (checked 2026-12-18).
- **Unit abilities that live in Crazy-only blocks** (builder check, 2026-12-18). Four units' own button lists name
  buttons Chaos lacks:

  | Unit | Button | Needs |
  |---|---|---|
  | Major Nuker | `Command_MajorNukerFireNuclearStrikeBeacon` (his strike beacon) | SpecialPower `NukeCannonStrike` |
  | M.R.L.S. | `Infa_Command_ChinaMRLSGroundAttack` | SpecialPower `MRLSGroundAttack` |
  | Propaganda Truck | `Infa_Command_ActivateSpeakers` | nothing new |
  | Cookie Crawler | `Cook_Command_UpgradeGLADoughballWheels` | Upgrade `Cook_Upgrade_GLADoughballWheels` |

  My call:
  - **Port the two powers and the three buttons behind them.** `GameEngine.cpp` creates `TheSpecialPowerStore`
    (line 550) before `TheThingFactory` (564), so SpecialPower blocks can ride in our Object file ahead of the
    objects. The walk learns to follow `SpecialPowerTemplate =` and the buttons' `SpecialPower =` lines. The
    buttons and the units' own lists go into the plant's CommandButton.ini / CommandSet.ini, and so into every
    Cameo Names look.
  - **The Cookie Crawler's Doughball Wheels come built in** (the user's pick, 2026-12-19: "built in bro, keep
    $1000"). In Crazy the upgrade is $500 / 10 s, OBJECT type, "+25% speed for this unit". An Upgrade block can't
    ride in the Object file (`TheUpgradeCenter` is created after `TheThingFactory`). A whole `Upgrade.ini` copy
    would take one of the last 3 of the 128 upgrade slots (Chaos uses 122 + 3 veterancy) and freeze one more Chaos
    file. So, on our copy of `Cook_GLAVehicleBattleBus`:
    - `Locomotor = SET_NORMAL CookieCrawlerLocomotor` (speed 90) becomes `CookieCrawlerLocomotorPlus25` (speed 110,
      damaged 70 as before). The `SET_NORMAL_UPGRADED` line goes.
    - The first draw module's models change to the ball-wheel ones: `UVBttlBusCK` → `UVBttlBusCKU`, `_D` →
      `CKU_D`, `_D1` → `CKU_D1`, in every condition state, each old name checked. The second draw module only
      shows with `USER_1`, which nothing sets any more, so it never draws. It may stay or go (builder's call).
    - The `LocomotorSetUpgrade` and `ModelConditionUpgrade` modules that name `Cook_Upgrade_GLADoughballWheels`
      go, and so does the upgrade button in the Crawler's own list.
    - Its price stays Crazy's $1000 (the user).
  - `_crazy_sets`' rule stays: "a Crazy list may only name buttons that Chaos has, or that we ship".
- **Files:** models, textures and sounds as `assets()` does today. One known gap: the C.F.O.'s model names
  `texture.tga`, which exists nowhere, not even in Crazy. Allow that one name (Crazy shipped it that way) and
  record it.
- **Pictures:** each unit uses Crazy's picture. If a Crazy unit names a Chaos picture another unit already uses,
  it gets a copy under our own name, as the Gattlinglord does with `PRIVHWP_Gattlinglord`. Otherwise Cameo Names
  drops its labelled redraw.
- **Text:** Crazy's own names and tooltips (the Chaos text policy applies: keep the jokes and the spelling, e.g.
  `<<ANGRY M0B>>`, tidy only stray line-break codes). The C.F.O. has an empty tooltip in Crazy, so it gets a short
  one of ours in Crazy's style.
- **Kept as Crazy has it** (the user's private game): Jordan's 99999 one-shot weapon, and the mob and squad
  "nexus" objects with 99999 health (that is how mobs work in the game).

## Risks to check (the user tests in game)

- **Battletank:** it had no button in Crazy, and nobody knows why. Its files are complete. It is built on the
  Overlord's draw and contain modules; the Overlord draw crash in GenLauncher is guarded by `MSS\OverlordFix.asi`.
  If it fails the load check or misbehaves in game, it drops out and the other USA units stay.
- **Flying units from a ground factory:** the C.F.O. and the Terromahawk use `JetAIUpdate`, and no GLA general
  has an airfield.
  - In retail-compatible code (`JetAIUpdate.cpp`, `RETAIL_COMPATIBLE_CRC`), a jet whose producer has no parking
    place passes the "await runway" step.
  - The C.F.O. has `NeedsRunway = No` and reloads its own clips, so it behaves like a helicopter.
  - The Terromahawk is one-way by design: it drops its terrorists and then takes out-of-ammo damage.
  - Taking off from a plant is unverified in game. If either can't take off, it drops out.
- **Infantry from a vehicle factory** (Major Nuker, Angry Mob, Jordan, Combat Cycle Squad nexus): expected to work
  (production doesn't care about the unit kind). This is on the in-game checklist.

## Goals, non-goals, anti-goals

- Goal: as each of the 11 generals, the user builds the plant from his dozer or worker and builds every unit listed
  above, each one looking, sounding and fighting as in Crazy Mod, with no limit and no hero crosshair.
- Non-goals: Thrax, Leang, Salvage; AI use; multiplayer; changing any unit's numbers; Chaos units in the new plants;
  the V4 outside Kwai's plant.
- Anti-goals:
  - The game fails to start, in GenLauncher or Vanguard.
  - Kwai's plant or his three units change.
  - Any Chaos list other than the 11 dozer lists changes.
  - Any Crazy file lands in git.

## Install and test (as usual)

- Tests against the real installed Chaos and the real Crazy archives. They skip with a clear message when
  `sources\crazy-mod\` is absent. Every unit row, every plant row, and Kwai's output unchanged.
- Rebuild the plant add-on, Cameo Names (3 looks) and Tooltip Marks, and install them together (GenLauncher, UAC
  copy + SHA-256). Then swap the Vanguard archives in place and run its load check. Keep the old files in
  `dist\backup\`.
- In-game checklist per general: build the plant, find its button (Tao and plain China: second dozer page), build each unit, and
  watch the flyers take off and the infantry walk out.

## Left to the builder

- Data layout (one table of plants, one table of units with the plants that build them). How to split
  `heavy_weapons_plant.py` / `crazy_mod.py` cleanly. Object and button names (`PRIV_...`, no clashes, checked).
- Whether all plants go in one Object file or one per plant.
- The second hotkey letter(s).
- The Fan Truck death-effect pick. The C.F.O.'s tooltip wording.
- The order of the work. Doing the plants first (no new units) and then the units side by side is fine.

## Answered by the user (2026-12-19, after the builder check)

- Tao's plant button replaces page 2's repeat of Command Center (slot 11).
- The USA and GLA plants get new Codex pictures, picked from previews before building.
- The Cookie Crawler gets its Doughball Wheels built in (speed 110, ball-wheel model, no upgrade button) and stays
  at $1000.

## Calls I made (for the user to check)

- Each plant requires the general's Strategy Center / Propaganda Center / Palace (the same tier as Kwai's
  Industrial Plant).
- Crazy's own numbers on every new unit. Kwai's range-290 toughening is not applied to them.
- Infantry come out of the plant, not the Barracks.
- Plain China builds the Lead Beam again (it was his in Crazy) and the Nunchaku Tank.
- The plant panel keeps only Sell, plus Mines on China plants.
- The Buzzsaw Paladin's Paladin promotion requirement is dropped.
- The Major Nuker's strike beacon and the M.R.L.S. ground attack are ported.
- Plain China's plant button goes on his second dozer page, slot 12. Slot 17 on page 1 never shows.

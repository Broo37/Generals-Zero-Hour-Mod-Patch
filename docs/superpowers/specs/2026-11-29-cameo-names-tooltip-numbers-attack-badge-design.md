# Cameo Names: numbers in build tooltips + "what it can hit" badge (design)

2026-11-29. Two comfort features for the Chaos Cameo Names add-on (all three looks: Modern, Classic, Tactical), from
the user's "find recommendation what mod should we do more for comfort play" list: idea 2 (numbers in tooltips) and
idea 4 (first a hotkey letter, replaced by the user's own idea: "symbol that indicate the unit cant attack/can attack
ground unit/can attack air unit/can attack both"). Build part 1 first (user: "continue idea 2 first").

## Why

The user wants to play comfortably: decide what to build, and read a fight, at a glance. Chaos's build tooltips say
what a unit is in words only ("Armed with a long range sniper rifle"); no tooltip has real numbers. Nothing on a
button says whether a unit can shoot aircraft.

## Goals

1. **Part 1, tooltip numbers.** Every build button (unit or building) of a command set some object uses gets one more
   line at the end of its tooltip with that object's own numbers, e.g. `HP 1100 · Range 175 · Speed 20 · Build 20s`.
2. **Part 2, attack badge.** Every picture of something that can attack (build buttons, and the Chaos unit pictures
   Cameo Names already redraws: unit panel portrait, build queue, passengers) gets a small badge top left: a jet tile
   above a tank tile, lit for what it can hit.

## Non-goals

- Numbers after upgrades, veterancy or general bonuses (base values only); damage, DPS, vision, armor.
- Numbers on upgrade, power or order buttons; tooltips of enemy units (tooltips exist only on your own buttons).
- A badge on upgrade pictures, or on anything that can attack only through a special power (no weapon).
- Changing Chaos's wording or spelling ([[chaos-text-policy]] in memory: keep jokes and spelling; tidy only slips).

## Anti-goals (a failure even if it works)

- A tooltip number that is wrong for the button it is on (the Air Force General's Airfield is 2,500 HP, the normal
  one 1,500: they share one Chaos tooltip text today).
- A tooltip that shows the engine's "MISSING" text.
- A badge on things that cannot attack (166 buildings and 107 units would be noise; user: "on unit that cant attack
  skip the tag").
- A badge mistaken for the kind icon (top right, white: what the unit *is*).

## Constraints (facts, checked)

- A tooltip = name (`TextLabel`) + cost (engine) + description: `TheGameText->fetch(DescriptLabel)`
  (ControlBarPopupDescription.cpp). Numbers must be text inside the description string.
- Generals.str is read one byte per letter (Latin-1 only, no colours, no emoji; see tools/tooltip_marks.py).
  `·` (0xB7) is Latin-1.
- When two archives hold the same file, the game keeps the first in load order: archive names sorted lower-case
  (tools/tooltip_marks.py `source_archive`). `!!chaoscameonames*.gib` sorts before `!!chaostooltipmarks.gib`, so with
  both add-ons on, Cameo Names' copy of `Data\Generals.str` wins. Only one archive's `CommandButton.ini` counts too
  (Cameo Names' already wins over Chaos's).
- Chaos v49: 744 build buttons with a tooltip, 437 distinct tooltip texts; 112 texts are used by more than one object,
  and in 47 of them (172 buttons) HP, Speed or Range differ.
- The engine draws one overlay on build, queue and passenger buttons: the veterancy chevron (`SSChevron1L/2L/3L`,
  stretched over the button; the chevron is at x 89-117, y 2-45 of 120 x 96, i.e. top right). The top left is free.
- MappedImages are not in the online CRC; CommandButton.ini already differs (install doc: in multiplayer every player
  needs the same add-on). Generals.str text is not in the CRC.

## Approaches considered

Part 1 (how a button gets its own numbers):

- A. Append the line to each shared Chaos text inside Tooltip Marks, only where every object using it agrees. No
  coupling, but 172 buttons (23%) get some or no numbers.
- B. A text per button: Tooltip Marks writes the texts, Cameo Names repoints `DescriptLabel`. All exact, but Cameo
  Names on with Tooltip Marks off shows "MISSING" tooltips.
- **C (chosen, user: "go C bro").** Cameo Names carries both files: its own `Data\Generals.str` (Chaos's text with
  Tooltip Marks' marks and fix, plus one new text per build button) and `CommandButton.ini` pointing each build button
  at its text. All exact, the two files always ship together. Tooltip Marks stays as the light, text-only add-on for
  players without Cameo Names; with both on, Cameo Names' copy wins (marks included).

Part 2 (badge look), drawn on real pictures in rounds (mockups in the session scratchpad, not kept):
word tag GND/AIR, sky/ground split square, arc & bar, corner tab, underline, target slots; then five takes on
target slots (refined, lock-on brackets, lit tiles, **sky over ground**, hostile red). **Chosen: sky over ground**
(user: "i like F4 bro, it easier with top for sky bottom for ground").

## Part 1: tooltip numbers

- **Buttons:** the build buttons `collect()` already finds (Command `UNIT_BUILD` or `DOZER_CONSTRUCT`, in a command
  set some object or PlayerTemplate uses) whose `DescriptLabel` text exists in Chaos's Generals.str.
- **Numbers, read from the button's object** (follow the object's parent for `ObjectReskin` / `ChildObject`, as
  `_first` does):
  - `HP`: the body's `MaxHealth`.
  - `Range`: `AttackRange` of the PRIMARY weapon in the default `WeaponSet` (the one with `Conditions = None`, else
    the first) if it counts as an attack (part 2's rule), else of the first counted SECONDARY / TERTIARY weapon there
    (Avenger: its PRIMARY only marks targets, so Range 290 from its anti-air weapon); none counted, no Range.
  - `Speed`: `Speed` of the `Locomotor = SET_NORMAL <name>` template. Units only in practice.
  - `Build`: `BuildTime` in seconds; a build stub's own `BuildTime` (the factory uses the stub's).
  - A number that cannot be read is left out, never guessed. A build stub with `BuildVariations` takes HP, Range and
    Speed only if all variations agree on it.
- **Format:** whole numbers; `Build` keeps one decimal when not whole (`Build 7.5s`). Fields joined by ` · `
  (0xB7), in the order HP, Range, Speed, Build. The line goes after Chaos's text on a line of its own (`\n` + line),
  i.e. right under the `- WEAK vs.` line, as in the mockup the user agreed to:

  ```
  Overlord Tank                                $2000
  Super Heavy Tank.
  ...
  + STRONG vs. Vehicles, Structures
  - WEAK vs. Infantry, Aircraft
  HP 1100 · Range 175 · Speed 20 · Build 20s
  ```

- **Files in each Cameo Names archive:**
  - `Data\Generals.str`: Chaos's file from `tooltip_marks.source_archive`, through `tooltip_marks.build_files` (marks
    + the RPD quote fix, same errors on unmarked lines), then one new entry per button appended at the end in Chaos's
    format (label line, quoted text, `END`, in the file's own line ending: LF in Chaos v49, which has no final
    newline). Label: `CCN_TIP:<CommandButton name>`. Text: the marked text of the button's original `DescriptLabel`,
    plus the numbers line (indented like the text's last line).
  - `CommandButton.ini`: as today, and each of those buttons' `DescriptLabel` value replaced with its new label
    (every definition of the button; error if a button has no `DescriptLabel` line). A button with no readable number
    keeps its label and gets no entry.
- **Tooltip Marks add-on:** unchanged.

## Part 2: attack badge

- **Can hit, per object** (own weapons only; read the object's `WeaponSet` blocks):
  - A weapon hits air if `AntiAirborneVehicle = Yes`; hits ground if `AntiGround` is Yes (engine default for an
    unset field: confirm from Weapon.cpp `WeaponTemplate`; expected Yes for AntiGround, No for the rest).
    `AntiAirborneInfantry` (paratroopers), missiles, projectiles and mines do not count. `Weapon = ... NONE` is no
    weapon.
  - **Only real attacks count** (builder check, 2026-11-29: Chaos has many weapons that do no harm). A weapon does not
    count if its `DamageType` only marks, cleans, heals, disables or deploys: `STATUS` (Avenger's target designator,
    the Command Truck's dummy), `HAZARD_CLEANUP` (Ambulance), healing / repair, `DEPLOY`, `DISARM`, `SURRENDER`,
    `HACK`, `SUBDUAL_*`, and any other such type the builder finds, each listed in the install doc. A weapon slot the
    set never fires on its own (`AutoChooseSources = <slot> None`) does not count (the Fake buildings'
    `SuicideWeapon`). There is no damage threshold: Chaos's tiny-damage stand-ins count, because they stand for a real
    attack (Avenger's anti-air `AvengerAirGunAirDummy`, damage 0.0001, aims its laser turret: the Avenger is air only).
  - **Now:** the weapons of the default set (`Conditions = None`, else the first set).
  - **Later:** the weapons of every other set (upgrades, salvage, veterancy) except sets whose `Conditions` include
    `CARBOMB` (only when an enemy terrorist takes the vehicle over: China Supply Truck, Bullfrog), and air + ground if
    passengers may fire out: `PassengersAllowedToFire = Yes` (Battle Bus) or a `GarrisonContain` (China Bunker, GLA
    Palace, Tank Bunker).
  - **Crew from birth** (plan-time finding, below): a built-in turret (`PayloadTemplateName`) and starting passengers
    who may fire out (`InitialPayload` in such a contain) count as the unit's own (their now as now, their later as
    later); a rider vehicle (`RiderChangeContain` with `InitialPayload`) fires its rider's weapon set from the start.
    A contain that holds only its built-in turret (no `INFANTRY` in `AllowInsideKindOf`) adds no passengers' later.
  - Each tile is `now`, `later` (not now, but later) or `off`. If both tiles are `off`, there is no badge.
  - A build stub with `BuildVariations` takes the badge its variations agree on (only the random Black Market Tank
    disagrees today: no badge).
- **Where:** the build button pictures of `collect()` entries whose object can attack, and redraw pictures (`portrait`
  and `unit` uses of `collect_redraws`). The badge joins the cell key: (picture, name, kind, badge). Name and kind
  icon keep today's agreement rule; the badge needs its own agreement: a redraw picture whose uses agree on name and
  icon but not on the badge keeps its name and icon with no badge (about 45 pictures named today would otherwise go
  plain, e.g. the Ranger portrait, shared with Chaos's unarmed engineer also named "Ranger").
- **Drawing** (same in all three looks; the kind icon is drawn the same way in all three today, `_badge`), at CELL
  size 120 x 96:
  - Box: black at alpha 150, radius 4.5, at (1, 1), 19 x 35 (two 15 px tiles, 2 px padding, 1 px between).
  - Top tile = air, jet = `icon_mask("Aircraft")`; bottom tile = ground, tank = `icon_mask("Vehicle")`; silhouette
    11 px, centred in its tile.
  - `now`: tile filled, radius 2.5, air (94, 200, 255) / ground (242, 169, 59); silhouette near-black (10, 10, 12).
  - `later`: tile outline 1.3 px in that colour, silhouette in that colour.
  - `off`: no tile, silhouette dim (86, 86, 92).
  - Drawn 4x and scaled down (as `icon_mask`), after the name strip, so it never covers the name; must not overlap
    the strip in any look (Classic's tallest name, 5 lines, is the closest case).

## Checks the build must pass

- Tests: the number rules on a fake INI (HP, Range only when the weapon can hit, Speed from SET_NORMAL, Build
  decimals, missing number left out, variations agree / disagree); the `CCN_TIP` entries and the repointed
  `DescriptLabel`; every build button's tooltip text resolves (no missing label); the 172 shared-text buttons get
  their own object's numbers (Airfield vs Air Force Airfield); load order: each Cameo Names archive name sorts before
  `!!ChaosTooltipMarks.gib`; marks still present in the Cameo Names copy.
- Badge rules on a fake INI (now / later / off, upgrade set, CARBOMB set ignored, passengers and garrison,
  AntiAirborneInfantry ignored, STATUS / HAZARD_CLEANUP and never-auto-chosen slots ignored, tiny-damage stand-in
  counted, no badge when unarmed, badge disagreement keeps name and icon); on Chaos v49: Avenger air only with Range
  290, Ambulance / Command Truck / Fake Command Center / China Supply Truck no badge and no Range, China Bunker
  outlined both, Battle Bus and Humvee filled both (they come with a gunner inside), Ranger build button ground;
  counts pinned from the first build (the recon before the real-attack
  rule was units 235 ground / 116 both / 2 air / 107 unarmed / 40 later, buildings 55 / 11 / 12 / 166; expect
  changes); badge never overlaps the name strip in any look; pixels: a lit tile's colour at its centre, no badge on
  the Dozer.
- In game (install doc checklist): numbers line on Overlord and on the Air Force General's Airfield (2,500 HP);
  marks still there; no "MISSING" tooltip; badge on Ranger button (ground), Missile Defender (both), Gun Battery
  (air), Avenger (air only), Overlord (ground + outlined air), Battle Bus and Humvee (filled both), China Bunker
  (outlined both), Troop Crawler (outlined ground), none on Dozer, Ambulance, power plant; an enemy unit's portrait shows its badge; a veteran build button shows its chevron
  top right, badge top left.

## Calls made without the user (check these)

- Numbers line format `HP 1100 · Range 175 · Speed 20 · Build 20s` ("Build" added to the agreed mockup's "20s").
- The badge also goes on redrawn pictures (unit panel portrait, queue, passengers), so a selected enemy shows it.
- A unit that cannot attack now but can later (Troop Crawler; an empty China Bunker) keeps the badge, outlined. (The
  Battle Bus was in this list; Chaos's Battle Bus comes with a Tunnel Defender inside, so it is filled: plan-time
  finding 1.)
- Real-attack rule, CARBOMB sets ignored, garrisons count as passengers, badge disagreement keeps the name (all from
  the builder check).

## Plan-time findings (2026-11-29, checked on Chaos v49 with a throwaway prototype)

1. **Crew from birth.** The rule as first written gave the Avenger an outlined ground tile: Chaos's Avenger carries
   its anti-air laser turret as a built-in passenger (`OverlordContain`, `PayloadTemplateName =
   AmericaTankAvengerLaserTurret`, `PassengersAllowedToFire = Yes`), and "passengers fire" meant air + ground later.
   Units also come with gunners (`InitialPayload`: the Humvee's Missile Defender, the Battle Bus's Tunnel Defender, the
   Listening Outpost's Tank Hunters) or riders (Combat Bike, Exo Suit). The crew rule in part 2 counts these as the
   unit's own. It changes 37 of 744 buildable objects, all toward what they really hit: Avenger air only, Paladin
   ground only, airships ground only, Humvee / Battle Bus / Listening Outposts filled both, Exo Suits and Combat Bikes
   ground now, Radar Van none.
2. **Car-bomb sets are dropped before the default set is chosen.** The Armor General's Supply Truck has only a
   `CARBOMB` set; read literally, that set would be its default (ground now, Range 5). It gets no badge and no Range.
3. Chaos's Generals.str uses LF line ends and no final newline (the design first said CRLF).
4. Chaos v49 has no object with two weapon sets of the same `Conditions`, so which one wins is not decided here.
5. No Classic name with a badge has 5 lines (the two 5-line names are upgrades); 4 lines leave the band at y 46,
   below the badge box (y 1-36).

## Left to the builder

Code structure and names inside tools/cameo_names.py (or a new module), test names, how a weapon set is read from an
object's lines, the exact escaping when appending to Generals.str, and the preview picture for the install doc.

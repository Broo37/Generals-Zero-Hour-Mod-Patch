# Cameo Names: damage in the build tooltip's numbers line (short design)

## Intent

The user asked "can we add damage too in tooltip mark?" (2026-12-01), after asking how much damage the Hand of
Nurgle's missile does. Build tooltips already end with a numbers line from Cameo Names
(`HP 1100 · Range 175 · Speed 20 · Build 20s`, spec `2026-11-29-cameo-names-tooltip-numbers-attack-badge-design.md`,
where damage was a non-goal). This adds damage to that line, so units can be compared at a glance.

## Goals

- Every build button whose unit or building has a real attack gets `Dmg <per shot> [<per second>/s]`.
- The numbers become two lines (user's pick C, 2026-12-01, "go with C bro but change the order of first line to
  hp - range - dmg"): line 1 `HP · Range · Dmg` (the fight), line 2 `Speed · Build` (moving and building), e.g.

  ```
   - WEAK vs. Infantry
   HP 1100 · Range 175 · Dmg 80 [70/s]
   Speed 20 · Build 20s
  ```

  One long line (58 characters with damage) would just fit at the user's 2560x1600 but wrap at an uncontrolled spot
  on smaller screens. Each line is indented like Chaos's last line; a line with nothing to show is left out
  (Airfield: `HP 1500` / `Build 30s`).
- All three Cameo Names looks (they share one `Generals.str`).
- Per second in square brackets, the user's call ("can you change to bracket [] ?", 2026-12-01); Chaos's own
  tooltips already use brackets (`1 Star General [1]`, 202 in its Generals.str), so the font has them.

## Non-goals

- Splash damage (`SecondaryDamage`), armor, damage types (the `+ STRONG vs.` / `- WEAK vs.` lines cover what a unit
  is good against), upgrades, veterancy, general bonuses, a Gattling's spin-up, a unit's second weapon. Base values
  only, like the other numbers. (`PreAttackDelay` was a non-goal too; the final review moved it in, see below.)
- Tooltip Marks alone (no numbers line there), upgrade / power / order buttons, enemy units.

## Approaches

1. **Both numbers, per shot and per second (picked: user "the damage is your pick bro").** Per shot alone makes a
   Rebel (5) look twelve times weaker than a Crusader (60) though it deals more per second; per second alone hides
   one-big-hit units (Hand of Nurgle 150 every 15 s, Tomahawk).
2. Per shot only: shortest, misleading for fast-firing guns.
3. Per second only: misleading for artillery and jets.

## Rules

- **Weapon:** the one the Range number already uses (first real attack in the set the unit is built with). If its
  `PrimaryDamage` is under 1 (a Chaos stand-in, e.g. the Avenger's `AvengerAirGunAirDummy`, 0.0001), use the same
  rule on the built-in turret (`PayloadTemplateName`): Avenger `AvengerMissileWeapon` 30, Laser Avenger 10,
  Superweapon Avenger 13. A stand-in with no turret: no `Dmg` (16 buttons, e.g. Nexus squads' harmless weapons).
- **Left out** when `PrimaryDamage` is 10000 or more: suicide and instant-kill tricks whose number means nothing
  (terrorists, bomb trucks, the Battle Dozer's crush stand-in, Flying Demo Trap's 999999 reveal; 18 buttons).
- **Per shot:** `PrimaryDamage`, a whole number; one decimal when under 10 and not whole.
- **Per second:** damage x shots per clip / time for one clip, with every delay rounded up to whole 1/30 s game frames
  as the engine does (INI.cpp `parseDurationUnsignedInt`, Weapon.cpp `parseShotDelay`), at least 1 frame per shot;
  `ClipSize 0` = no reload; `DelayBetweenShots = Min:a Max:b` uses the mean; rounded to a whole number.
- **Per second left out** (per shot only, e.g. `Dmg 100`) when the clip does not reload on its own
  (`AutoReloadsClip = NO` or `RETURN_TO_BASE`: jets fly home to rearm) or Chaos gives no time between shots and no
  reload (24 buttons).
- **Build stubs** (`BuildVariations`): `Dmg` only when all variations agree, like the other numbers.

## Expected values on Chaos v49 (tests)

Crusader `Dmg 60 [30/s]`, Overlord `Dmg 80 [70/s]`, Gattling Tank `Dmg 15 [38/s]`, Ranger `Dmg 6 [24/s]`, Rebel
`Dmg 5 [38/s]`, Hand of Nurgle `Dmg 150 [10/s]`, Tomahawk `Dmg 150 [22/s]`, Raptor `Dmg 100`, Avenger
`Dmg 30 [75/s]`, Terrorist and Battle Dozer no `Dmg`. Survey of 733 build objects: 387 both, 24 per shot only, 18
left out, 304 no attack. (The per-second numbers I first showed the user used unrounded delays: Rebel was 45, the
engine's frames make it 38.)

## Changes from the final review (2026-12-01)

- **Damage 1 is a placeholder too** (`PLACEHOLDER_DAMAGE`): Chaos also writes `PrimaryDamage = 1` for stand-ins
  ("minimal damage becouse the officer cannot be killed"; the Tank General's Emperor `Tank_OverlordTankGun_Dummy`,
  Microwave Tanks' `KILL_GARRISONED` building clearers, the Grinder Cannon, Big Laser Tank, Desert Fly). They
  showed `Dmg 1`; now the turret rule applies to 1 or less, else no `Dmg`. Cost: the Infantry General's Red Guards,
  whose real gun does 1, lose their `Dmg`.
- **Never `[0/s]`:** a per second that rounds to 0 is left out (the Grinder Cannon, Hijacker Cannon showed `[0/s]`).
- **The aim before firing counts** (`PreAttackDelay`, Weapon.cpp `getPreAttackDelay`): added to the cycle before every
  shot (default `PER_SHOT`), once a clip (`PER_CLIP`, every shot without a clip), not at all for `PER_ATTACK` (once a
  target). Without it 64 per-second numbers were too high, 10 by 1.5x or more (Pop-up Patriot 168 vs about 55).
  Tomahawk becomes `Dmg 150 [22/s]`.

## In-game fix (2026-12-02)

- User: "the overlord special for tank china general no dps". The Tank General's Emperor Overlord
  (`Tank_ChinaTankOriginalEmperor`) fires `Tank_OverlordTankGun_Dummy` (damage 1) from PRIMARY and its real gun
  `Tank_OverlordTankGun` (90, 2 shells, 1.6 s reload) from SECONDARY, and has no turret, so it lost its `Dmg`.
- Rule now (`_real_gun`): a stand-in's job goes first to another weapon of the same set that hits everything the
  stand-in hits and does more than 1, then to the built-in turret as before. The Emperor shows `Dmg 90 [93/s]`; the
  ME262 keeps no `Dmg` (its stand-in is a ground weapon, its cannons are anti-air only); the Desert Fly keeps its ball
  turret's `2.5 [38/s]` (its own second gun is anti-air only). Only this one of 795 build objects changed.

## Second in-game round (2026-12-02): attackers without Dmg

- User: "okay bro so you have already re check that unit which doesnt have dps but it can attack?" A survey of all
  795 build objects found 69 that attack from the start but showed no `Dmg`. My proposal, groups 1 to 3, the user
  took ("yes bro do the work first and we install it together with overlord fix"); 5 special ones stay without
  (Guard Tower's airstrike call, Hijacker Cannon, Stryker Medic's gas, Fancy Limo; the Underminer got a number after
  all, below).
- **1. The unit's own gun, hidden behind a stand-in** (`_stand_in_job`, in this order):
  1. another gun of the set that hits everything the stand-in hits (the Emperor, above);
  2. what the stand-in's shot carries (`_shot_payload`), with the stand-in's timing: its `ProjectileDetonationWeapon`
     and, on its projectile, the death weapons that start active plus each `FireWeaponUpdate` weapon counted once.
     Grinder Cannon `264 [48/s]` (33 flechettes x 8), EMP MiG Bomber `100`, Nuke MiG Bomber `320`, Big Laser Tank
     `8 [34/s]` and Harkonnen Flamethrower `1.3 [19/s]` (beam and flame wall burn for a while: minimums), Desert Fly
     `60 [1800/s]` (each bullet bursts for 20 + 40, one bullet a frame; it showed its ball turret's `2.5 [38/s]`);
  3. the built-in turret (as before);
  4. an aura, a `FireWeaponUpdate` on the unit itself: Microwave Tanks `10 [38/s]`;
  5. a gun fired only on the player's order (`AutoChooseSources = <slot> NONE`, kept apart as `WeaponSet.ordered`)
     that hits everything: Field Gun `380 [30/s]`, Underminer `3200 [286/s]`. After the others, so the Desert Fly's
     bombs on order do not hide its machine gun;
  6. last, a gun for part of the targets: ME262 `8 [120/s]` (a ground dummy, anti-air cannons; also no Range).
- **2. Crews** (`_crew`, only when the unit has no Dmg of its own): what a `SpawnBehavior` keeps replacing, its
  `SpawnTemplateName`s taken in turn up to `SpawnNumber` (squads, Stinger / Mortar / AT / PakGun / MG Sites, Scud
  Position, Sturmtiger Bunker; a `OneShot` spawn is a unit of its own, so the Tank General's Supply Center does not
  get its armed truck), and starting passengers of a contain they fire out of (Battle Bus, Balloon, Listening
  Outposts). Shown as each kind of gun with its head count, the user's `Dmg 40 [20/s] ×3`: Stinger Site
  `40 [32/s] ×3`, Battle Bus `40 [40/s] ×4`, Marine Squad `5.5 [64/s] ×6 + 40 [40/s] ×4`; one lone member without
  `×1` (Scud Position `400 [31/s]`). Members' own crews are not followed (one level). `×` is Latin-1 0xD7, like the
  middle dot.
- **3. Suicide units** (Range weapon of `KILL_DAMAGE` or more): the blast once, no per second (`_blast`): death
  weapons that start active (`FireWeaponWhenDeadBehavior` with `StartsActive = Yes`; a `RequiredStatus` only when the
  starting rider gives it) plus the most any `SlowDeathBehavior`'s weapons do. Terrorist `500`, Bomb Truck `2000`,
  Combat Bike `700`, Scrap Car `900`, Chicken `75`. Still none: Battle Dozer (crush), Acid Truck and UltraFrosty (an
  object-creation death), Nuke Convoy Truck (its `TaoBunkerNukeWeapon` does not exist in Chaos).
- **Real damage-1 guns**: a damage-1 stand-in nothing replaces counts as itself when it does at least 1 a second and
  is not a garrison clearer (`KILL_GARRISONED`): Red Guard `1 [5/s]`, GLA Power Plant's windmill `1 [10/s]`; the
  Hijacker Cannon (1 every 15.5 s) and the Stryker Medic's gas stay without. This undoes the final review's cost.
- **Weapon fields given twice**: the engine keeps the last line; the reader took the first. 8 Chaos weapons repeat a
  field with another value; on the tooltips: SEALs `25 [375/s]` -> `25 [231/s]` (ClipSize 0 then 8),
  Tomahawk `150 [22/s]` -> `150 [20/s]` (PreAttackDelay 250 PER_SHOT then 841 PER_CLIP), the Big Laser Tank's delay.
- **Long lines**: a fight line over 58 characters puts Dmg on a line of its own (only the Armor General's Marine
  squad, three kinds of gun, 67 characters; the next longest is 55). A safeguard: that squad is on no button.
- 70 of 795 build objects changed (with the Emperor above); 60 tooltips in the game. The other 10 (the Marine Squads,
  the Infantry General's four squad Nexus units, the Engineer's Stinger Site) are on no command set Chaos uses, so
  no player can build them; the squads I listed in the survey were mostly these.

## Left to the builder

Where the field is computed in `tools/cameo_names.py` (`numbers()` / `numbers_line()`), the float32 frame rounding,
test names, the install doc's checklist rows and preview text, rebuilding the three looks and the install
(UAC, the user's go).

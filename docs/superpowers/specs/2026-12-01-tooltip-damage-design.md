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

## Left to the builder

Where the field is computed in `tools/cameo_names.py` (`numbers()` / `numbers_line()`), the float32 frame rounding,
test names, the install doc's checklist rows and preview text, rebuilding the three looks and the install
(UAC, the user's go).

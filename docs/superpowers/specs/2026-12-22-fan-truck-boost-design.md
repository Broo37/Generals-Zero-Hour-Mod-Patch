# Fan Truck boost: 3x push, range 300, only enemies fly (design, 2026-12-22)

Short design (a small change). Branch `hwp-missile`, on top of the parked-vehicle look, so one install carries both.

## Intent

The user, 2026-12-22: "bro fan truck as unit can you boost the power of make enemy unit flying?", then picked
"B bro and add more range bro". B = 3x push. The Fan Truck (Crazy Mod's, built at the five USA Heavy Weapons
Plants) should throw enemy vehicles much harder, and from farther away.

## How it works today (read from the built plant add-on and the engine source)

- `Weapon FanTruckGun` (the Fan Truck's only weapon): AttackRange 140, PrimaryDamage 0.00001, ShockWaveAmount 10,
  radius 5 at the target, fires every frame, `RadiusDamageAffects = ALLIES ENEMIES NEUTRALS`. Its projectile
  `FanTruckMissile` (no model) fires `Weapon FanTruckMissileAmbientDamage` every frame along its path:
  ShockWaveAmount 10, radius 15, same affects list.
- The push is applied by `Object::attemptDamage` (Object.cpp), not by the damage dealt: the force is
  ShockWaveAmount x taper. Its up part equals the sideways part. `PhysicsBehavior::applyShock` scales it by
  (1 - ShockResistance), then `applyForce` divides it by Mass. Anything flying (`isAirborneTarget`) and projectiles
  are never pushed.
- Landing hurts (PhysicsUpdate.cpp): a fall faster than one from height 40 deals (fall speed - that speed) x Mass x
  1.0 damage, steep falls only.
- Weapon.cpp skips the firer and the missile's producer unless AFFECTS_SELF is set. An ally is skipped only when
  ALLIES is missing from the list; a direct target would always be hit, but the Fan Truck's gun hit and wind are both
  fired at a position, so it has none (final review 2026-12-22: own units never fly, even when aimed at).
- In Chaos, 156 of 250 infantry types have `ShockResistance = 1.0` (Rangers, Rebels...), so no push lifts them.
  Vehicle weights: Humvee 50, Crusader 100, Paladin 150, Overlord 200. The Gattlinglord copy weighs 5000.

## Approaches (shown to the user)

| | Push | Effect (kick vs a Humvee today) |
|---|---|---|
| A | 2x (20) | Crusader 100%, Paladin 67% |
| **B (picked)** | **3x (30)** | **Crusader 150%, Paladin 100%, Overlord 75%** |
| C | 2x + twice the blast area | as A, more units per shot |

The user picked B and asked for more range. Risk noted to them: light vehicles fly far and may land on cliffs or
inside buildings and get stuck. (Final review 2026-12-22: the engine destroys a thrown unit that lands upside down,
past the map edge, on a cliff cell or in water, `PhysicsBehavior::testStunnedUnitForDestruction`; only a landing on a
building's footprint could strand one.)

## The design

- `FanTruckGun` and `FanTruckMissileAmbientDamage`: `ShockWaveAmount` 10.0 -> 30.0.
- `FanTruckGun`: `AttackRange` 140.0 -> **300.0**. My first call was 200, because it outranges every normal tank
  (150-175); the user changed it the same day: "push range to 300 bro".
- `AmericaVehicleFanTruck`: `VisionRange` 150 -> **300** (my call: it only picks targets it can see, so it needs
  to see as far as it shoots, like the Crazy tanks' 290 / 290; its ShroudClearingRange is already 320).
- Both weapons: `RadiusDamageAffects = ALLIES ENEMIES NEUTRALS` -> `ENEMIES NEUTRALS` (my call, offered to the
  user and not refused: with 3x push your own tanks near the target would be thrown too; civilian cars still fly).
- Radii, taper, damage, rate of fire and the truck's own weight stay.
- The build checks every old value first and stops with `CrazyMismatch` if Crazy Mod's file is not as expected,
  like `toughen` / `unlimit` / `unhero` in `tools/crazy_mod.py`.
- Cameo Names shows "Ground: Range 140" on the Fan Truck button. It reads the plant, so its 3 looks (and
  Vanguard's V017) are rebuilt and reinstalled to show 200. Tooltip Marks is rebuilt and compared; install it only
  if it changed.

## Non-goals

- No change to Chaos's own units (their ShockResistance, weight), so infantry stays push-proof; no other Crazy unit.
- No damage added to the Fan Truck; the tooltip text (Crazy's, "Strong vs. ... infantry") stays as written.

## Left to the builder

- Where the tweak lives (`crazy_mod.py` function called from `heavy_weapons_plant.crazy_blocks`), tests in
  `tests/test_crazy_mod.py` against the real Crazy source, install doc checks, README line.

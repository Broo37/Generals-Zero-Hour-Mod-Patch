# Typhoon Truck: a Fan Truck copy that throws in an arc (short design)

2026-12-24. Follows the Fan Truck boost (`2026-12-22-fan-truck-boost-design.md`).

## What the user asked

After trying the boosted Fan Truck ("ALL ok bro how hilarious this is"): "the fan truck make enemy flying vertically,
can we make it flying like parabole so it fly opposite from fan truck?" Then, on my options: "go with 1 bro, can you
make copied unit so the old fan truck still there bro?"

So: a second unit next to the Fan Truck. The old Fan Truck stays exactly as it is now (3x push, straight up). The copy
throws enemies away from itself in an arc.

## Why the Fan Truck throws straight up (verified in the EA source)

- `WeaponTemplate::dealDamageInternal` (Weapon.cpp): the push direction is the victim's position minus the position of
  the damage's *source object*.
- The Fan Truck's gun fires an invisible missile (`FanTruckMissile`). The hit is the missile's detonation, so the
  source is the missile, which sits on the victim: the direction is close to zero or points down.
- `Object::attemptDamage` (Object.cpp): the direction is normalised and scaled by `ShockWaveAmount` times the taper,
  then its up part is replaced by the force's whole length ("up force equal to the lateral force"). With next to no
  sideways part, the throw is straight up.
- A weapon without a `ProjectileObject` deals its damage itself (after distance / `WeaponSpeed` frames), so the source
  is the truck: the direction is truck -> victim, flat, and the throw is that push plus an equal up push: about 45
  degrees, away from the truck.
- The taper uses the direction's length (now the truck-victim distance) over `ShockWaveRadius`; `ShockWaveRadius` is
  used for nothing else.

## Approaches

1. **Push from the truck** (the user's pick): the copy's gun has no projectile. Predictable: the direction is the
   truck-victim line by definition. Costs: the missile's wind along its flight path is gone (the circle round the
   target grows instead), and a Ctrl force-fire at one of the player's own units throws that one unit, because the
   direct target of a weapon ignores `RadiusDamageAffects`.
2. The same, with the push fading with distance (`ShockWaveRadius` 300, taper 0.33): weaker at range than today.
3. Keep the missile and make it arrive flat: the direction would depend on where it clips the victim. Not predictable.

The angle is the engine's (up push = sideways push); no INI value changes it.

## The design

- **Old Fan Truck:** no change at all (object, weapon, button, tooltip, picture).
- **New unit:** object `PRIV_AmericaVehicleTyphoonTruck`, a copy of the built (boosted, picture-swapped) Fan Truck
  block with three changes: its name, `DisplayName` and its weapon. Same model, health, price (800), build time
  (12 s), requirement, vision 300, button list (Battle Drone).
- **Its weapon:** `PRIVTyphoonTruckGun`, a copy of the boosted `FanTruckGun` with:
  - the `ProjectileObject` line gone (the push now comes from the truck);
  - `PrimaryDamageRadius` 5 -> 15 (what the missile's wind covered, so a group still flies together);
  - `ShockWaveTaperOff` 0.33 -> 1.0 (full push at every distance; otherwise every hit would count as "at the edge" and
    get a third);
  - range 300, push 30, `RadiusDamageAffects = ENEMIES NEUTRALS` as on the boosted gun.
- **Name:** "Typhoon Truck" (my call; the user may rename it). Texts of our own: `OBJECT:PRIVTyphoonTruck`,
  `CONTROLBAR:PRIVConstructTyphoonTruck`, `CONTROLBAR:PRIVToolTipTyphoonTruck` = "A Fan Truck with its fan aimed low:
  blows enemy units away from it in a long arc.  Cannot damage structures.\n \n Strong vs. tanks, light vehicles,
  infantry \n Weak vs. buildings, aircraft" (Crazy's strong / weak lines kept).
- **Button:** `PRIV_Command_ConstructTyphoonTruck`, slot 4 on the five USA plants (plain USA, Air Force, Super Weapon,
  Laser, Armor), right after the Fan Truck.
- **Picture:** `PRIVHWP_TyphoonTruck` (+ `_L`), a drawing of its own (Codex, the user's ask on approving: "you can make
  the new pic then with codex"), on its own sheet like the plants' pictures; Cameo Names writes the name on it.
- **Rebuilt and installed together:** the plant, every Cameo Names look in use and Tooltip Marks (a look ships the
  whole CommandButton.ini, and a button list naming a button the look lacks stops the game at load).

## Final review, 2026-12-24

The direction is not the whole story: a vehicle that drove to a spot and stopped keeps `OBJECT_STATUS_BRAKING`, and a
braking object is moved up and down only. The gun therefore also clears that status (STATUS damage `IS_BRAKING`, one
frame), fires every 2nd frame (`DelayBetweenShots` 60) and pushes 60 instead of 30. The arc's length and the lift of
the heaviest tanks are estimates until seen in game. Details: docs/heavy-weapons-plant-install.md, "Typhoon Truck".

## Not in this change

- Any change to the old Fan Truck or to the parked truck on the USA plants.

## Checks the user runs (Vanguard)

- The USA plant shows both buttons; both build.
- Fan Truck: enemies still go straight up.
- Typhoon Truck: enemies fly away from it in an arc; a group near the target flies together; own units next to the
  target stay put; a Ctrl force-fire at an own unit throws that one.
- Tooltip and name on the new button; "Range 300".

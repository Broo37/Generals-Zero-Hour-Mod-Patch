# Chaos for Vanguard: flat bullets - design

## Intent

On Generals Vanguard, Chaos's machine-gun and autocannon bullets fly up into the sky and come back down onto the
target, while the hit lands normally (user, 2026-12-11, China02 Chaos Tank - Tao: "my battle master is damaged by
enemy rebel, the bullet of rebel is going up but the effect bullet on my battlemaster is doing normal so it look
weird"). In GenLauncher the same bullets fly straight. The user picked option 1 of the plan (2026-12-12, "yes bro
go"): flatten them in the Chaos for Vanguard build only, and keep the Railgun Artillery's arc ("nope bro i like
that", 2026-12-11).

Success: on Vanguard, a Rebel's RPD bullets go straight from the gun to the Battlemaster, as in GenLauncher. The
Railgun Artillery still shoots its high arc. GenLauncher is not touched.

## Root cause (checked in Vanguard 0.9.93's source and log)

- Vanguard runs **60 logic ticks a second** (`generals-stderr.log`: `[GXFPS] cap=165 ... tick=60`), retail 30.
  INI speeds are per second and become per tick (`INI::parseVelocityReal`), so a projectile moves half as far per
  tick.
- `DumbProjectileBehavior::calcFlightPath` makes the flight a Bezier curve. Its two middle control points stand
  `FirstHeight` and `SecondHeight` above the higher end (or the highest ground between), at `FirstPercentIndent` /
  `SecondPercentIndent` along the line. It cuts the curve into `ceil(length / speed per tick)` points
  (`BezierSegment::getSegmentPoints`, t = i/(n-1)). The projectile moves one point per tick and detonates at the
  last.
- Chaos fires most bullets as invisible projectiles lobbed 300 above both ends: the Rebel's
  `GLARebelRPDMachineGun` fires `GenericMachinegunProjectile` (no model, a lens-flare particle; `FirstHeight 300`,
  `SecondHeight 300`, 0% / 100%) at `WeaponSpeed 9999`. A 175-long shot:

| | Points drawn | Heights |
|---|---|---|
| GenLauncher, 30 ticks | 2 | gun 10, target 5 |
| Vanguard, 60 ticks | 4 | 10, 210, 209, 5 |
| Vanguard, flattened | 2 | 10, 5 |

  Vanguard draws the bullet between those points, so it flies about 210 up and back down. The damage is applied
  when it detonates on the target, so the hit is normal.
- `Lazr_RailGunBeam` (Railgun Artillery, `FirstHeight 100`, `SecondHeight 300`) has a 600 range: at that range 30
  ticks draw its arc too, so GenLauncher shows it. That arc is Chaos's design.

## Design

The fixes archive (`V0nn_VanguardFixes.big`, the last one, which wins) carries the object file with these
projectiles' `FirstHeight` and `SecondHeight` set to 0. Each changed line keeps its old value in a comment:
`FirstHeight = 0 ; Chaos for Vanguard: flat bullet, was 300`.

Which projectiles (worked out at build time from the files the mod serves, `flat_bullet_fix`):

1. A **bullet**: every weapon that fires it draws a short shot (60, or the weapon's range if shorter) as 2 points
   at 30 ticks. Slow shells (mortars, artillery: speed 150-300) draw many points at 30 ticks; their arc is meant to
   show, so they stay.
2. **Seen in the sky on Vanguard**: some weapon, at some distance up to its range (every 25), still draws 2 points
   at 30 ticks but draws a point more than 40 above the higher end at 60 ticks.
3. Not in `KEEP_ARCS` (`Lazr_RailGunBeam`).

Model: flat ground, muzzle 10 high, target middle 5 high; `ScaleWeaponSpeed` weapons use the engine's speed for the
distance. Objects are searched under `Data\INI` only; weapons in every INI file the mod serves, map.ini files too.

Result on Chaos v49 with the user's add-ons: **36 projectiles**, in two files: `WeaponTracerObjects.ini` (edited
copy) and `WeaponObjects_ChaosForVanguard.ini` (the copy the fixes archive already moves; `WeaponObjects.ini`
stays empty). Among them: `GenericMachinegunProjectile` (65 weapons) and its heroic twin (32), autocannons,
helicopter and aircraft guns (A-10, Spectre, Comanche), ZSU-57, Gattling, flak, shotguns, Krait and Vulcan guns.

Refusals (`VanguardMismatch`): a projectile defined twice, or one that inherits its lob from another object
(`ChildObject` / `ObjectReskin`), since flattening the parent changes every object built on it. Neither happens in
Chaos v49.

## Effects

- Look: bullets fly straight from the gun to the target, as GenLauncher draws them.
- Damage, range, who can be hit: unchanged. The bullet reaches the target sooner (1 tick, 1/60 s, instead of 3,
  1/20 s); GenLauncher takes 1/30 s.
- A DumbProjectile detonates at the end of its path, on a bridge layer change, or when it collides with an object
  (`DumbProjectileBehavior::update`, `projectileHandleCollision`); the ground itself does not stop it, so a flat
  path across a hill does not end early. Most of the 36 have `KindOf NO_COLLIDE`, which never collides
  (`PartitionData::collidesWith`). Four have only `PROJECTILE` (the GLA airship autocannon, the two Krait guns,
  TestLeechShell); their weapons reach 150, so a flat shot is 2 points at 60 ticks, gun and target, with no point
  in between to bump into anything (as at 30 ticks in GenLauncher).
- Game data changes: an online game on Vanguard needs the same build on every player. GenLauncher is not touched.

## Not done

- No change to the weapons (doubling `WeaponSpeed` would restore 30-tick sampling too, but touches about 200
  weapon blocks).
- Range bonuses (garrisoned 135%) are not modelled; they only make flattening more fitting.

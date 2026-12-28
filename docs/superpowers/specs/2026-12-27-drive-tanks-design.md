# Drive tanks in first person (plan, 2026-12-27)

The user: "bro plan for the tanks". **Built 2026-12-27 on fork branch `drive-tanks` `c4710b6`, in `all-in-one-tanks` `883e12f`, handed over to be staged.** Next step of first person after the soldier guns
(`vanguard-0997` `9be27e6`). Waits for the user's word after the soldier test. What became different is at the end.

## What the player gets

Ctrl+E on a tank, then E: the keys drive it, the mouse turns the turret, the left button fires. Missions, challenges and skirmish,
as with soldiers.

| Key | Does |
|---|---|
| W / S | Ahead / back. Letting go rolls out with the tank's own brakes |
| A / D | Turn the hull. A tank on tracks also turns on the spot; wheels only turn while rolling |
| Mouse | Where the turret should point |
| Left button | Fire, as soon as the barrel is on the spot and the gun is loaded |
| Right button | Gunner's sight: closer, with lines and the distance |
| Space | Hard brake |
| Wheel | Behind the tank, and back in |
| E / Esc | Let the tank go / leave |

**Two marks on the screen.** A small ring is where the mouse points, a cross is where the barrel really points. A Crusader's turret (180
degrees a second) keeps up; an Overlord's (60) trails behind. The cross is red on an enemy in reach, orange when too far, green on a friend.

## How it works

**Driving: the player sets speed and turn, the game's physics moves the tank.** Three ways were compared:

| Way | For | Against |
|---|---|---|
| Give the game's driver a point ahead to go to | Least code | Most tanks cannot go back at all (`CanMoveBackwards` is missing on Crusader, Overlord ...); steering is woolly |
| Set the place by hand, as for soldiers | Full control | No crushing (`checkForOverlapCollision` needs a real speed), no track marks, no tilt, no push |
| **Set speed and turn in `PhysicsBehavior`, let it move the tank** (pick) | Crushing, hills, tilt, tracks and dust stay the game's own; going back works | Walls need a check of our own |

- Top speed, speeding up, braking and turning come from the tank's own `Locomotor`, wounds and upgrades counted. Back = half speed.
- Walls: before each tick the cells under the hull at its next place are checked (`Pathfinder`, the width the game itself uses for that tank).
  Blocked = slide along or stop; a tank that stands in a blocked cell already may always drive out.
- Enemy soldiers get crushed as usual. Own soldiers in the way are told to step aside, as the game does for its own tanks.
- **Turret:** its angle is turned with its own `TurretTurnRate` (`TurretAI::friend_turnTowardsAngle`, every second tick at 60, like the rest).
  The turret's own brain is off while the player has it, or it would aim and fire by itself. Let go = back on.
- **No turret, or one that does not turn** (Tomahawk, Marauder main gun): the shot goes off when the hull points there. The mark
  shows it.
- **Fire:** `shoot()` of `GXPlaySoldier.inl` with one more condition: the barrel is within about 2 degrees of the spot.
- Passengers (Humvee, Battle Bus) and a gun on top (Overlord's Gattling) go on shooting by themselves.
- The order is the soldier's message with the same five values, so nothing new in `MessageStream.h`. GameLogic changes: the
  simulation id changes, saves from before still load.

New: `GXDriveRule.h` (pure: speeding up, braking, turning, wheels against tracks; with a rule test), `GXDriveTank.inl` beside
`GXPlaySoldier.inl`. `gxFootCan` / `gxFootOrder` / `gxFootUpdate` hand vehicles over to it.

## Which vehicles (Chaos v49, own count, copies per general included)

About 300 armed vehicles. In: tracks (111), four wheels (165), motorbikes (7). About 250 of all armed ones have a turret.
**Later, not in the first build:** guns that must unfold first (Nuke Cannon, Scud Launcher: 13), walkers (9), hover (5), planes and helicopters.
Dozers, supply trucks and other vehicles without a gun can be driven, they just do not shoot.

## New rows on the First Person page

| Row | Normal |
|---|---|
| Drive tanks | on |
| Start behind the tank | off: the commander's seat, over the turret |
| Tank goes where you look | off: A and D turn it. On: W drives to where the mouse points, easier |

## Order of work

1. **Drive, turret, fire** and the two marks. A Crusader, an Overlord, a Humvee, a Technical, a Marauder and a Tomahawk on the
   hidden desktop: walls, hills, a bridge, crushing, going back, stop at the map's edge, tank dies while driven.
2. **Gunner's sight, the three settings, health and shots, key help.** Then both real builds, a load test, merge, handover.

## As built: what became different

- The place is set by our code each tick after all, and the same speed is handed to the physics. That way crushing, tilt, tracks and dust stay the game's, and walls stay ours.
- Chaos marks its biggest tanks (Mega Marauder, E100) as DRONE so that snipers cannot take the crew. DRONE is allowed; only what follows another unit (`SlavedUpdate`) is not.
- Where the gun cannot turn (Marauder, Mega Marauder, bikes) the eyes sit over the model, at most 12 higher, and the hull turns to the spot while the button is held.
- Dozers and supply trucks cannot be driven.
- Bridges needed the most work: one row of cells joins them with the ground. See `cellOf` in `GXPlaySoldier.inl`; the soldier had the same fault.
- At an even speed the physics has the tank exactly at our next place already. Layer and goal must be told all the same.
- Units that the test tool makes show a muzzle flame until their first shot. Tanks from the factory do not. It is the tool, not the build.

- The eyes rise when the own gun or cab is in the way, or the barrel covers the aim, and come down again after 1.5 seconds (`GXEyesRule.h`).

## Risks

- A tank stuck between buildings. Always a way out: E gives it back to the game, which drives it free.
- Bridges and slopes for wide tanks (Overlord): tested first, not last.
- A replay with a played soldier was never tried (row 73 of `docs/test-debt.md`); a driven tank is the same message.
- The user has not played the soldier in a match yet. What feels wrong there will be wrong here too.

# USA11 - Soft (Laser, Air Force, Super Weapon, Armor)

Softer copies of USA11. The Laser one came first: the user asked for it on 2026-12-24 after many lost matches, played it
and called it good on 2026-12-25, then asked for the same for the other USA generals. Those three are made from our
play-as copies of udr's map (`docs/play-as-air-force.md`, `play-as-super-weapon.md`, `play-as-armor.md`).

| Read from (never changed) | Soft copy |
|---|---|
| `USA11 Chaos Laser - Unlocked` (udr's) | `USA11 Chaos Laser - Soft` |
| `USA11 Chaos Air Force` | `USA11 Chaos Air Force - Soft` |
| `USA11 Chaos Super Weapon` | `USA11 Chaos Super Weapon - Soft` |
| `USA11 Chaos Armor` | `USA11 Chaos Armor - Soft` |

Build: `python -I build_usa11_soft.py` (writes all four into both Maps folders). Run it again after a play-as set is
rebuilt.

## What the copies change

All four get exactly the same changes: the play-as copies keep udr's script names, placed objects and map.ini, and only
name the played general's own units and buildings (15 scripts, 9 placed starting units, the player's teams).

| Change | How |
|---|---|
| Rebel Ambush never fires | 3 "Use Rebel Ambush" + 6 "Re-enable" scripts flagged for no difficulty |
| Hunting groups and city wake at minute 10, not 5 | the Easy and Hard clock scripts now hold the Normal value (600 s) |
| Vehicle-wave clocks hold the Normal values (360 s, 300 s) | same; udr's scripts that use them are subroutines nobody calls, so they may never have run |
| Karl gun never fires; no Anthrax Bomb, Skydiver Bomb, Sneak Attack | "karl on  !" flagged for no difficulty |
| 3 ICBMs no longer send every GLA unit | "ALL OUT !" flagged for no difficulty (only Townes has the ICBM, so it matters only on the Laser copy) |
| Scud Storm countdown starts at minute 20 only | the "player has seen it" branch asks about an object that does not exist |
| Home derricks (OilDerrik_01, OilDerrik_13): no booby trap, 3 Demo Traps gone | the booby-trap action names a missing team; the traps' template name is unknown to the game |
| Centre and lower bridges gone, north bridge kept | their end points lose the bridge-point flags |
| Airships are not sent at the player | Airship slot min/max 0 in the two attack teams that had one |
| The GLA builds no more than 3 Flying Scud Launchers, Scud Launchers, Dragonflies, Balloons | `MaxSimultaneousOfType = 3` in the copy's map.ini |

Every map change is the same size as what it replaces (79 tests over the four maps, `tests/test_usa11_soft.py`).

**The cap of 3** (read in the Vanguard source, 2026-12-25):

- The AI obeys it: `AIPlayer::startTraining` -> `ProductionUpdate::queueCreateUnit` -> `BuildAssistant::canMakeUnit` ->
  `Player::canBuildMoreOfType`. A team with a unit it can't make is skipped (`AIPlayer::isPossibleToBuildTeam`), so
  nothing waits for it. One GLA side (`PlyrGLA`) builds all of these units, so it is 3 on the map.
- **Ground Scud Launchers are the exception.** Units a script creates skip the cap: udr's tunnel guards bring 8 at the
  start (4 on Hard), and 3 more stand in the GLA base. So there are up to 11 from the start, and the GLA builds none
  until fewer than 3 are left. The waves that need one do not come before that.

## In-game checklist (Vanguard, start from the Skirmish menu, after restarting the game)

For each copy you play:

1. The copy is in the list and loads, and you play its general.
2. Centre and lower bridges are gone; the north bridge is there.
3. A dozer or Ranger takes both home derricks and nothing blows up.
4. No Rebel Ambush once you have a Barracks, a War Factory and your defense: Laser Defense Turret (Laser), Advanced
   Patriot Missile System (Air Force), EMP Patriot System (Super Weapon), Phalanx (Armor). A Fire Base counts too.
5. No hunting group and no city attack before minute 10.
6. Never more than 3 Flying Scud Launchers / Dragonflies / Balloons at once; no Airship comes over. (Ground Scud
   Launchers: see "The cap of 3".)
7. Attacking the Scud Storm or Karl gun starts no Karl countdown and no bombs on the base.
8. The mission can still be won.

Results:

- `USA11 Chaos Laser - Soft` (user, Vanguard, 2026-12-25): "the soft map is good"; asked about the two unknowns, "bridge
  gone scud capped". So checks 1 and 2 **passed**, and the Scud part of check 6 **passed**. Later that day, asked about the home
  derricks, no ambush with a Laser Defense Turret, nothing before minute 10 and no Airship coming over: "on that all
  working". So checks 3, 4, 5 and the Airship part of 6 **passed**. No word yet: the Dragonfly / Balloon cap, check 7
  (no Karl countdown), check 8 (the win).
- `USA11 Chaos Air Force - Soft`, `USA11 Chaos Super Weapon - Soft`, `USA11 Chaos Armor - Soft`: built 2026-12-25,
  _not played yet_.

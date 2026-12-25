# USA11 Chaos Laser - Soft

A softer copy of udr's "USA11 Chaos Laser - Unlocked", asked for by the user on 2026-12-24 after many lost matches.
The original is only read. Build: `python -I build_usa11_soft.py` (writes the copy into both Maps folders).

## What the copy changes

| Change | How |
|---|---|
| Rebel Ambush never fires | 3 "Use Rebel Ambush" + 6 "Re-enable" scripts flagged for no difficulty |
| Hunting groups and city wake at minute 10, not 5 | the Easy and Hard clock scripts now hold the Normal value (600 s) |
| Vehicle-wave clocks hold the Normal values (360 s, 300 s) | same; udr's scripts that use them are subroutines nobody calls, so they may never have run |
| Karl gun never fires; no Anthrax Bomb, Skydiver Bomb, Sneak Attack | "karl on  !" flagged for no difficulty |
| 3 ICBMs no longer send every GLA unit | "ALL OUT !" flagged for no difficulty |
| Scud Storm countdown starts at minute 20 only | the "player has seen it" branch asks about an object that does not exist |
| Home derricks (OilDerrik_01, OilDerrik_13): no booby trap, 3 Demo Traps gone | the booby-trap action names a missing team; the traps' template name is unknown to the game |
| Centre and lower bridges gone, north bridge kept | their end points lose the bridge-point flags |
| Airships are not sent at the player | Airship slot min/max 0 in the two attack teams that had one |
| At most 3 Flying Scud Launchers, Scud Launchers, Dragonflies, Balloons | `MaxSimultaneousOfType = 3` in the copy's map.ini |

Every map change is the same size as what it replaces (17 tests, `tests/test_usa11_soft.py`).

## Not known until played

- Whether the game loads the map with the two bridges unmarked, and what waves aimed at them do.
- Whether the AI obeys the cap of 3 (read in BuildAssistant::canMakeUnit; the AI's own queue call was not in the
  source copy at hand).

## In-game checklist (Vanguard, start from the Skirmish menu, after restarting the game)

1. "USA11 Chaos Laser - Soft" is in the list and loads.
2. Centre and lower bridges are gone; the north bridge is there.
3. A dozer or Ranger takes both home derricks and nothing blows up.
4. Barracks + War Factory + Laser Defense Turret: no Rebel Ambush.
5. No hunting group and no city attack before minute 10.
6. Never more than 3 Flying Scud Launchers / Scud Launchers / Dragonflies / Balloons at once; no Airship comes over.
7. Attacking the Scud Storm or Karl gun starts no Karl countdown and no bombs on the base.
8. The mission can still be won.

Result (user, Vanguard, 2026-12-25): "the soft map is good"; asked about the two unknowns, "bridge gone scud capped". So check 1 and 2 PASSED, and the Scud part of check 6 PASSED (the AI obeys MaxSimultaneousOfType). Checks 3, 4, 5, 7, 8 and the Dragonfly / Balloon / Airship part of 6: no word yet.

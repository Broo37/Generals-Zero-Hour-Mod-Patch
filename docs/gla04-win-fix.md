# GLA04: the mission ends when the USA base is gone

The user, 2026-12-26, on GLA04 Chaos Stealth Ver2: "already destroyed the usa bases but the win banner doesnt show".

## Why it never ended

- udr's win check on GLA04 waits until the USA Air Force player owns **no building at all**.
- udr's map buys the Sentry Gun Defense upgrade on the Strategy Center at the west edge. Chaos then lays a ring of ten
  sentry guns around it, and each gun counts as a building.
- One gun of the ring lands past the map edge. In the user's saves it stood at x = -11 (the map starts at 0): all ten
  guns at minute 58, only that one at minute 89. Nothing can target or hit an object off the map.

## The fix

Three lines at the end of the map's `map.ini`: the sentry gun no longer counts as a building on this map.

- The mission ends when the real USA buildings are gone. Leftover sentry guns don't matter.
- The guns still stand, shoot and die as before.
- **It works on a game already saved.** A save doesn't hold map.ini; the game reads it again from the map's folder when
  the save is loaded. That is why udr's own folder is changed in place here, not a copy of it.

`python -I build_gla04_win.py` changes the four GLA04 folders in a Maps folder (udr's Stealth original, and the
Demolition, Toxin and Salvage copies), and `--maps` picks the folder. The old `map.ini` files go to
`Maps_backup_2026-12-26_gla04_map_ini` next to it; copy them back to undo. `tools/play_as.py` adds the same lines when
the copies are built again.

`--tag` also writes udr's map as it was to `GLA04 Chaos Stealth Ver2 (PROBLEM)`, so the mission list shows which one
never ends. Done in the Vanguard Maps folder only.

## Installed (2026-12-26)

Both Maps folders, the four GLA04 folders, same `map.ini` hashes in both. The tagged folder is in Vanguard's Maps.

## Checks in the game

No hidden engine test was run (the game was open at install time); check 1 is the user's own load of the save.

1. Load the save made before the fix (USA base destroyed, minute 89): the win banner comes about 14 seconds later.
2. A fresh GLA04 game: the sentry guns around the west Strategy Center still shoot and can be destroyed.
3. A fresh GLA04 game does not end while a real USA building stands.

Results:

- Check 1 PASSED 2026-12-26: the user loaded save 46 on udr's GLA04 Chaos Stealth Ver2 and the win banner showed.
- Checks 2 and 3: no word yet. The Demolition, Toxin and Salvage copies have not been played with the fix.

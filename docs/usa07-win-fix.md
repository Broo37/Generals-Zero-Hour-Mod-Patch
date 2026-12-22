# USA07: the mission ends when the GLA's buildings are gone

The user, 2026-12-22, on USA07 as the Laser General: "i already wipe out the GLA but it still not completed and the GLA
faction still can use it general abilities".

## Why it never ended

- udr's win check on USA07 waits until both GLA players own **no building**, and have no Mega Marauder and no airship.
- Chaos puts a hidden helper inside every Command Truck. It counts as a building and nothing can hurt it.
- udr's map gives the northern GLA player **nine** Command Trucks. Every truck still alive is one "building" more.
- A truck can also leave the map: in the user's save one stood 76 units past the edge, where no unit can target it.
- The same trucks fire the Rebel Ambush and the Anthrax Bomb, so the "dead" GLA kept using its general powers.

## The fix

Three lines at the end of the map's `map.ini`: the hidden helper no longer counts as a building on this map.

- The mission ends when the real buildings, the Mega Marauders and the airships are gone. Leftover trucks don't matter.
- The trucks themselves are unchanged: they still drive, build and fire their powers until you kill them.
- Nothing else on USA07 counts buildings; your own defeat doesn't either.
- **It works on a game already saved.** A save doesn't hold map.ini; the game reads it again from the map's folder when
  the save is loaded. That is why udr's own folder is changed in place here, not a copy of it.

`python -I build_usa07_win.py` changes the four USA07 folders in a Maps folder (udr's Laser original, and the Air Force,
Super Weapon and Armor copies), and `--maps` picks the folder. The old `map.ini` files go to
`Maps_backup_2026-12-22_usa07_map_ini` next to it; copy them back to undo. `tools/play_as.py` adds the same lines when
the copies are built again.

## The other missions

All 193 maps in the Maps folder were scanned for an enemy who gets a Command Truck while a win check counts his
buildings. Besides USA07:

- China03, China07 and China08 of the Artillery set use another check ("nothing left that others need to be built"),
  which the helper also blocks, so their Command Trucks have to die too. China07 asks for that by name. All the trucks
  start inside the map there, so nothing was changed.

## In-game checks

1. Load the USA07 Laser save `00000034`: the win should start about 5 seconds after the game runs.
2. A fresh USA07 game: the mission does not end while a real GLA building still stands.

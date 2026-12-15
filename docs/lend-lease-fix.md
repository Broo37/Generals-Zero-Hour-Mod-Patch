# China Chaos Tank - Lend Lease Fix

Copies of udr's China Chaos Tank missions where **Lend Lease Artillery works from the side bar** (2026-12-08, the
user's pick: "fixed the copies bro"). udr's own maps are left as they are.

Build: `python -I build_lend_lease_fix.py` writes eight folders into
`Documents\Command and Conquer Generals Zero Hour Data\Maps`:
`China01`, `02`, `03`, `05`, `07`, `09`, `11` and `China12 Chaos Tank - Lend Lease Fix`.
China10's fix is in its **No Opinion Drain** copy (`python -I build_china10_no_drain.py`), the one the user plays.
Tests: `tests/test_lend_lease_fix.py`, `tests/test_china10_no_drain.py`.

## The bug

As the Tank General on these maps, the Lend Lease Artillery button on the side bar showed no cooldown clock, could be
clicked, but never dropped the V4s. The same button on the Tank Command Center's own panel worked.

Cause (checked in the engine source, TheSuperHackers/GeneralsGameCode):

- The side bar picks the building that fires a power by the power's **type**, not by the power itself
  (`Player::findMostReadyShortcutSpecialPowerOfType`).
- Chaos gives Lend Lease Artillery (`SuperweaponV4Paradrop`) the type `SPECIAL_CLUSTER_MINES`.
- Every China Chaos Tank map gives the player a plain China Command Center (hidden off the map edge; on China12 a
  visible one). Its Cluster Mines (`ModuleTag_18`, `SuperweaponClusterMines`) has the same type.
- When the side bar picks that building, there is no Lend Lease in it: no clock
  (`ControlBar::getCommandAvailability`), and the target click is refused
  (`ActionManager::canDoSpecialPowerAtLocation`).
- No other Tank side-bar power clashes like this on these maps (the tests check all 11 side-bar powers).

## The fix

Each copy's `map.ini` gets one block at the end:

```ini
Object ChinaCommandCenter
  RemoveModule ModuleTag_18
End
```

On that map only, the plain China Command Center has no Cluster Mines, so the side bar can only pick the Tank
Command Center. The map, preview and wave files are byte-for-byte udr's; China11 had no `map.ini`, so its copy gets
one with just this block.

Nobody loses a power they could use:

- On these maps every plain China Command Center is the player's, except China03's intro outpost, which blows up in
  the intro.
- The Tank General can't buy Cluster Mines. China10 and China11 (Easy/Normal) grant it by script, but there the
  building is off the map. On China12 the visible one's Cluster Mines button stays hidden, as before.
- Chaos is not touched, so AI Kwai still drops V4s at his own base entrances everywhere else. A global fix would
  change that. It is option B, not built: the user's "wait my call" rule.

China04, 06 and 08 hide the Lend Lease science, so they get no copy.

## Safety checks

- The build refuses to run (`ChaosMismatch`) unless the installed Chaos still has the clash and `ModuleTag_18` is
  still Cluster Mines. A `RemoveModule` of a tag that is gone stops the map loading
  (`ThingTemplate::parseRemoveModule` throws `INI_INVALID_DATA`).
- A `map.ini` that already changes `ModuleTag_18` on `ChinaCommandCenter` is refused, so a copy is never fixed
  twice.
- **After a Chaos update, rebuild** (both scripts). The copies carry the fix as it was built.
- Before the first real build, a dry run into a scratch folder showed two things. The maps, previews and wave files
  matched udr's byte for byte. Each `map.ini` was udr's plus the block. The China10 No Opinion Drain copies matched
  the installed ones (the Tank one plus the block). The rebuild also brings the `.wak` wave file the first build of
  those copies left out.

## In-game checklist

Start the game again so the new maps show in the list (Skirmish).

1. `China05 Chaos Tank - Lend Lease Fix` (or any copy you're on), as the Tank General, any difficulty. Buy Lend
   Lease Artillery (rank 3). Its side-bar button shows the 4:00 clock, and once ready a click on the ground drops
   the V4s. _pending_
2. Same map: the Tank Command Center's own Lend Lease button counts down together with the side bar's. _pending_
3. `China10 Chaos Tank - No Opinion Drain`: the meter still stays put, and Lend Lease works from the side bar.
   _pending_
4. Artillery Barrage from the side bar still works (it never clashed). _pending_

## As built (2026-12-08)

- 8 copies plus China10 No Opinion Drain rebuilt (the Artillery copy only gained its `.wak`).
- 848 tests OK (17 new in `test_lend_lease_fix.py`, 5 new in `test_china10_no_drain.py`). At commit time, 889 OK
  on main (with the Heavy Weapons Plant merged) plus only this fix's files.
- Shared copy helper `tools/mapcopy.py`: copies `<map>.map`, `.tga` and `.wak` under the new name and writes
  `map.ini` with its own line endings kept. It leaves backups and udr's stray `China12 Chaos Tanka.map` behind.

## One map per mission (2026-12-15)

The user's call ("can we have the fixed lend lease only so there is only one map each"; picked "move + update
tools", and "keep No Drain only" for China10): udr's originals `China01`, `02`, `03`, `05`, `07`, `09`, `10`, `11`
and `China12 Chaos Tank` moved out of the game's list into `Maps_backup_2026-12-15_china_tank_originals`, next to
each Maps folder (GenLauncher's `Documents\Command and Conquer Generals Zero Hour Data` and Vanguard's
`Documents\GeneralsX\GeneralsZH`). The game now lists one China Chaos Tank map per mission: the Lend Lease Fix copy,
China10's No Opinion Drain copy, and udr's own China04, 06 and 08 (no Lend Lease clash there, no copy).

The builds still read udr's originals: `tools/mapcopy.source_folder(maps, name)` gives `Maps\<name>`, else the same
folder in a backup next to Maps (`mapcopy.BACKUPS`). The Lend Lease Fix, No Opinion Drain, play-as (Nuke, Infantry),
Scout Report and udr diff builds and their tests read through it (`tests/test_mapcopy.py`); copies are still written
into Maps. To put an original back in the game, move its folder from the backup into Maps.

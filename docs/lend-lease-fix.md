# China Chaos Tank - Lend Lease Fix

Copies of udr's China Chaos Tank missions where **Lend Lease Artillery works from the side bar** (2026-12-08, the
user's pick: "fixed the copies bro"). udr's own maps are left as they are, in a backup folder next to Maps.

Build: `python -I build_lend_lease_fix.py` writes eight folders into
`Documents\Command and Conquer Generals Zero Hour Data\Maps`:
`China01`, `02`, `03`, `05`, `07`, `09`, `11` and `China12 Chaos Tank` (named `... - Lend Lease Fix` until 2026-12-23,
see "Plain names" below).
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
Command Center. The map, preview and wave files are byte-for-byte udr's (apart from China01's map, below); China11
had no `map.ini`, so its copy gets one with just this block.

Nobody loses a power they could use:

- On these maps every plain China Command Center is the player's, except China03's intro outpost, which blows up in
  the intro.
- The Tank General can't buy Cluster Mines. China10 and China11 (Easy/Normal) grant it by script, but there the
  building is off the map. On China12 the visible one's Cluster Mines button stays hidden, as before.
- Chaos is not touched, so AI Kwai still drops V4s at his own base entrances everywhere else. A global fix would
  change that. It is option B, not built: the user's "wait my call" rule.

China04, 06 and 08 hide the Lend Lease science, so they get no copy.

## China01's nuke truck (2026-12-22)

The user: "on kwai map lend lease fix mission 1 it stuck too, please fix like tao map". It was the same stop as the
Tao copy's (docs/play-as-tao.md, "China01's nuke truck"). The intro waits for the GLA nuke truck to drive into its
blast area, and on Vanguard the truck dies on the way. Vanguard's log of the user's run (`generals-stderr-prev.log`,
same fixed seed 1282539513) shows the Tao copy's sign: roads in view until about 60 s, then none until the user quit
about 4.5 minutes in. That means the camera was parked on the intro's last shot.

The copy now gets the same four once-only neutral scripts as the Tao and Infantry copies (`play_as.truck_fallback`),
named `LendLeaseFix_*` (`play_as.TruckNames`, `build_lend_lease_fix.TRUCK_PREFIX`). When the truck is gone before it
gets there, a spare truck appears in the blast area once udr's last camera move has started, and udr's own detonation
lines run. A truck still not there 20 s into that move is deleted, which brings the spare too. China01's copy map is
therefore written uncompressed with 4 more scripts. Every other copy keeps udr's map byte for byte.

As built: a scratch rebuild changed only the China01 copy's `.map`; its `map.ini` and `.tga` stayed byte for byte.
It went into both Maps folders (SHA-256 `F4F6FB36FADAD260...`) on 2026-12-22. Tests: 8 new (`TruckTest` in
`test_lend_lease_fix.py`, `TruckNamesTest` in `test_play_as.py`). Full suite: 1718 run, 1 failure, which is
environmental: `test_vanguard_mod...test_real_layout`, from another chat's `V015_!!!!StartingBaseTest.big` in
Vanguard's mod folder; it fails on main too.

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

1. `China05 Chaos Tank` (or any copy you're on), as the Tank General, any difficulty. Buy Lend
   Lease Artillery (rank 3). Its side-bar button shows the 4:00 clock, and once ready a click on the ground drops
   the V4s. _pending_
2. Same map: the Tank Command Center's own Lend Lease button counts down together with the side bar's. _pending_
3. `China10 Chaos Tank - No Opinion Drain`: the meter still stays put, and Lend Lease works from the side bar.
   _pending_
4. Artillery Barrage from the side bar still works (it never clashed). _pending_
5. `China01 Chaos Tank`, fresh game (a save made before 2026-12-22 keeps the old map): the intro
   gets past the parade. The nuke goes off, the screen flashes white, the camera pans over the ruins and you get
   control of your base. Either udr's truck or the spare sets the nuke off; both look the same.
   **Passed 2026-12-23** (user, on our Vanguard build; the game log shows a fresh start of this map).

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

The builds still read udr's originals. `tools/mapcopy.source_folder(maps, name)` gives `Maps\<name>`, else the same
folder in a backup next to Maps (`mapcopy.BACKUPS`). The Lend Lease Fix, No Opinion Drain, play-as (Nuke, Infantry),
Scout Report and udr diff builds and their tests read through it (`tests/test_mapcopy.py`); copies are still written
into Maps.

## Plain names (2026-12-23)

The user: "please rename the kwai map no lend lease fix bro, also we use vanguard so the lend lease fix is no more
problem isnt it bro?" The eight copies now have udr's own names (`China01 Chaos Tank`, ...) in both Maps folders; only
the names changed, every file is byte for byte the same. China10 keeps `- No Opinion Drain`, which is a different change.

The fix stays inside the copies:

- Our own Vanguard build fires the exact power from the side bar (`docs/vanguard-exe-fix.md`), so there the `map.ini`
  block is no longer needed, and it does no harm. The official Vanguard and GenLauncher's game still have the bug.
- China01's spare nuke truck is needed on every Vanguard, ours too: that intro stop is in the map, not the side bar.

A folder in Maps can now have the same name as udr's original in the backup, so the tools read the backup first
(`mapcopy.source_folder`, `build_udr_diff.SEARCH`), and `mapcopy.write_copy` stops (`SourceInTheWay`) instead of writing
over an original that is still in Maps. To put an original back in the game, move our copy out of Maps, then **copy** the
folder from the backup into Maps; the builders keep reading the one in the backup.

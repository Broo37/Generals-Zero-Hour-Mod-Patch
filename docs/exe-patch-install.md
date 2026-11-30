# Overlord Fix add-on and Engine Fix (patched modded.exe): install, undo, checks

GenLauncher starts Chaos with `modded.exe` (the 2006 Zero Hour 1.04 exe with its LAN port moved, so mod games don't
mix with normal ones). The Engine Fix is that same exe with 37 bytes changed:

| Patch | What it does |
|---|---|
| `overlord` | Stops a crash in the Overlord tank and truck drawing: the game copied a vehicle's colour flash to the unit riding on it (a turret, pods, a bunker) even when the vehicle had none. EA's Overlord aircraft drawing already had this check; the tank and truck now do the same. Chaos uses these for the Avenger's laser turret, the Warhog's missile pods, the radar van and more. Crash seen 2026-11-28 14:02. Drawing only, so it can't put a multiplayer game out of sync. |
| `4gb` | Lets the game use 4 GB of memory instead of 2 GB (64-bit Windows), so the fog-of-war fix in `dxvk.conf` has room in long matches. |

Design: [docs/superpowers/specs/2026-11-29-exe-patch-design.md](superpowers/specs/2026-11-29-exe-patch-design.md).

> **With GenTool, use the Overlord Fix add-on instead.** GenTool (`d3d8.dll`, installed by GenLauncher) gives a black
> screen (menu music, no picture) with any changed `modded.exe`, even the `overlord` patch alone (2026-11-29). The
> [Overlord Fix add-on](#overlord-fix-add-on-overlordfixasi) makes the same `overlord` change in memory and leaves the
> exe file alone. The patched exe below is only for a game without GenTool.

## Overlord Fix add-on (OverlordFix.asi)

The game's sound system (Miles) loads every `.asi` file in the game's `MSS` folder when the game starts, about a
second before the game loads GenTool. The add-on:

1. Checks that the running game is GenLauncher's original `modded.exe`: the timestamp, the size and every byte it
   will change. If anything differs, it changes nothing.
2. Makes the `overlord` patch's 4 edits in memory. The exe file on disk is never changed.
3. Waits for GenTool, then 60 s more, and checks that the edits are still in place.

It has to act before GenTool: once GenTool runs, it guards the game's code and refuses changes (it hooks Windows'
VirtualProtect, VirtualProtectEx and NtProtectVirtualMemory; seen 2026-11-30). The add-on doesn't get around that
guard. If GenTool is already running, the add-on logs "too late" and changes nothing.

Code: `tools/overlord_asi.py` (a small 32-bit DLL assembled byte by byte, since there is no C compiler here). Tests:
`tests/test_overlord_asi.py`, which loads test builds into 32-bit PowerShell.

### Build

```powershell
python -I build_overlord_asi.py   # -> dist\OverlordFix.asi; reads the game's modded.exe for the bytes it checks
```

### Install (game closed, admin PowerShell)

```powershell
$g = "C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
Copy-Item "D:\PROJECTFILE\Project_AI\cnc-generals\dist\OverlordFix.asi" "$g\MSS\OverlordFix.asi" -Force
```

Keep GenLauncher's original `modded.exe`. The add-on refuses a patched one.

### Undo (game closed, admin PowerShell)

```powershell
$g = "C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
Remove-Item "$g\MSS\OverlordFix.asi"
```

### Log and checks

Each game start writes a new `%TEMP%\OverlordFix.log`. A good start:

```text
OverlordFix loaded; patching before d3d8.dll starts
Overlord fix applied (4 edits)
re-checked 60 s after d3d8.dll loaded: fix still in place
```

Other last lines:

| Last line | Meaning |
|---|---|
| `d3d8.dll was already running, too late to patch; game left unchanged` | GenTool loaded first. Nothing changed. |
| `game exe is not the one this fix is for (or is already fixed); game left unchanged` | Not GenLauncher's original `modded.exe` (another version, or the patched exe). Nothing changed. |
| `could not unlock game code; stopped` | Windows refused the edit. Nothing changed. |
| `... fix NOT in place any more (something put the old code back)` | Something restored the old code after the fix was applied. |
| `d3d8.dll not loaded after 600 s; fix stays on, not re-checked` | No GenTool. The fix stays on. |

In-game checks:

1. The menu shows normally (no black screen), and the log ends "fix still in place". Passed 2026-11-30 23:16.
2. Matches with Overlord-style units on screen: no crash. The crash was rare, so it takes several matches to show.
3. Any crash: send `Documents\Command and Conquer Generals Zero Hour Data\ReleaseCrashInfo.txt`.

Online with GenTool: take the add-on out first. GenTool is also an anti-cheat, and it might treat changed game code as
a cheat.

## Patched exe: build

```powershell
python -I build_exe_patch.py                  # both patches -> dist\modded.exe
python -I build_exe_patch.py --only overlord  # or just one
```

The build refuses any exe that isn't GenLauncher's `modded.exe` (sha256 `4EA7E86B...C887`), and rebuilds from the
original bytes when the game's copy is already patched.

## Patched exe: install (game and GenLauncher closed, admin PowerShell)

```powershell
$g = "C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
if (-not (Test-Path "$g\modded.exe.orig")) { Copy-Item "$g\modded.exe" "$g\modded.exe.orig" }
Copy-Item "D:\PROJECTFILE\Project_AI\cnc-generals\dist\modded.exe" "$g\modded.exe" -Force
```

## Patched exe: undo

```powershell
$g = "C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
Copy-Item "$g\modded.exe.orig" "$g\modded.exe" -Force
```

Or delete `modded.exe`: GenLauncher downloads the original when the file is missing (it never checks the contents
of an existing one, so it won't undo the patch by itself).

## Patched exe: in-game checks

1. GenLauncher starts Chaos as before.
2. GenTool still works: its overlay shows, and the Insert key opens its menu. With Ctrl Bar Pro, the map still
   shows behind the edges of the command bar (GenTool's full viewport).
3. A match with Overlord-style units on screen (Avenger, Warhog, radar van, Overlord), using the idle-worker
   button now and then: no crash. The old crash was rare, so this only proves itself over several matches.
4. One long match (an hour or more): no new kind of crash.
5. Any crash: send `Documents\Command and Conquer Generals Zero Hour Data\ReleaseCrashInfo.txt`.

Online play is untested: the overlord change can't desync, but whether GenTool's online checks mind a changed exe
is unknown.

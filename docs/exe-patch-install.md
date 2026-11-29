# Engine Fix (patched modded.exe): install, undo, checks

GenLauncher starts Chaos with `modded.exe` (the 2006 Zero Hour 1.04 exe with its LAN port moved, so mod games don't
mix with normal ones). The Engine Fix is that same exe with 37 bytes changed:

| Patch | What it does |
|---|---|
| `overlord` | Stops a crash in the Overlord tank and truck drawing: the game copied a vehicle's colour flash to the unit riding on it (a turret, pods, a bunker) even when the vehicle had none. EA's Overlord aircraft drawing already had this check; the tank and truck now do the same. Chaos uses these for the Avenger's laser turret, the Warhog's missile pods, the radar van and more. Crash seen 2026-11-28 14:02. Drawing only, so it can't put a multiplayer game out of sync. |
| `4gb` | Lets the game use 4 GB of memory instead of 2 GB (64-bit Windows), so the fog-of-war fix in `dxvk.conf` has room in long matches. |

Design: [docs/superpowers/specs/2026-11-29-exe-patch-design.md](superpowers/specs/2026-11-29-exe-patch-design.md).

## Build

```powershell
python -I build_exe_patch.py                  # both patches -> dist\modded.exe
python -I build_exe_patch.py --only overlord  # or just one
```

The build refuses any exe that isn't GenLauncher's `modded.exe` (sha256 `4EA7E86B...C887`), and rebuilds from the
original bytes when the game's copy is already patched.

## Install (game and GenLauncher closed, admin PowerShell)

```powershell
$g = "C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
if (-not (Test-Path "$g\modded.exe.orig")) { Copy-Item "$g\modded.exe" "$g\modded.exe.orig" }
Copy-Item "D:\PROJECTFILE\Project_AI\cnc-generals\dist\modded.exe" "$g\modded.exe" -Force
```

## Undo

```powershell
$g = "C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
Copy-Item "$g\modded.exe.orig" "$g\modded.exe" -Force
```

Or delete `modded.exe`: GenLauncher downloads the original when the file is missing (it never checks the contents
of an existing one, so it won't undo the patch by itself).

## In-game checks

1. GenLauncher starts Chaos as before.
2. GenTool still works: its overlay shows, and the Insert key opens its menu. With Ctrl Bar Pro, the map still
   shows behind the edges of the command bar (GenTool's full viewport).
3. A match with Overlord-style units on screen (Avenger, Warhog, radar van, Overlord), using the idle-worker
   button now and then: no crash. The old crash was rare, so this only proves itself over several matches.
4. One long match (an hour or more): no new kind of crash.
5. Any crash: send `Documents\Command and Conquer Generals Zero Hour Data\ReleaseCrashInfo.txt`.

Online play is untested: the overlord change can't desync, but whether GenTool's online checks mind a changed exe
is unknown.

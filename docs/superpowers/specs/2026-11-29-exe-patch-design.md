# Engine Fix: byte patches for GenLauncher's modded.exe (short design)

Approved 2026-11-29: the user asked "on engine fix is there anything we can do?", I offered three options, they chose
option 1 with the 4 GB switch ("yes bro go on").

## Why

- **Overlord crash** (2026-11-28 14:02, 53 min into a game): the game copies a vehicle's colour-flash settings to the
  unit riding on it (an Overlord's turret or bunker), but a vehicle that never flashed has no such settings, and the
  copy reads from an empty pointer. EA's own `W3DOverlordAircraftDraw` checks for that (`if ( env )`);
  `W3DOverlordTankDraw` and `W3DOverlordTruckDraw` don't, and TheSuperHackers' current source still lacks the check.
  Chaos uses these draws for the Avenger laser turret, Warhog pods, radar van and more (see memory `game-crashes`).
- **4 GB memory:** `dxvk.conf` (`d3d9.textureMemory = 0`, the fog-of-war crash fix) keeps more textures mapped, and
  the exe can only use 2 GB. Setting the large-address-aware flag lets a 32-bit game use 4 GB on 64-bit Windows.

## Approaches

| | How | Verdict |
|---|---|---|
| **1** | **Byte-patch our copy of `modded.exe`** | **Chosen.** Small, exact, reversible; drawing-only change can't desync. |
| 2 | Run Chaos on the GeneralsOnline engine already in the game folder | Unknowns: GenLauncher can't start it, GenTool is made for the old exe |
| 3 | Build our own exe from TheSuperHackers' source | Big toolchain, user declined custom builds before |

## Design

- **Input:** GenLauncher's `modded.exe`, sha256 `4EA7E86BAFFBC94946F6E2F89F698812159B34B89876822DE329AF19BC28C887`
  (the 2006 1.04 exe with 5 bytes changed, 8086 -> 8087). Any other file: refuse, write nothing. A file already
  carrying our patches is recognised and rebuilt from the original bytes.
- **Patch `overlord`**, same shape in both draws. The original
  `mov eax,[esi+68h] / test eax,eax / je skip` (7 bytes) becomes a short jump into the 13 bytes of nop padding after
  the same function, which does `mov eax,[esi+68h] / test eax,eax / je skip / jecxz skip / jmp copy`. ECX holds the
  vehicle's envelope (`mov ecx,[eax+68h]` just before), so the copy runs only when both exist, as in the aircraft draw.
  After `skip` the code reloads ECX (`mov ecx,esi`), so the new path leaves nothing behind.

  | Draw | site | padding (cave) | skip | copy |
  |---|---|---|---|---|
  | W3DOverlordTankDraw | 0x7C048D | 0x7C0503 | 0x7C04EE | 0x7C0494 |
  | W3DOverlordTruckDraw | 0x7C21FD | 0x7C2273 | 0x7C225E | 0x7C2204 |

- **Patch `4gb`:** PE Characteristics 0x010F -> 0x012F (IMAGE_FILE_LARGE_ADDRESS_AWARE). The header checksum is 0
  (unused) and stays 0.
- **Output:** `dist\modded.exe`, same size, only those bytes differ. `build_exe_patch.py` with `--only` to build
  one patch alone.
- **Install:** back up the original as `<game>\modded.exe.orig`, copy the patched file over `modded.exe` (one admin
  prompt, game closed). **Undo:** copy `.orig` back; or delete `modded.exe` and GenLauncher downloads the original
  (it only downloads when the file is missing and never checks its contents: GenLauncher source,
  `MainWindow.xaml.cs` `CheckModdedExe`).

## Not in scope

- The 2026-11-26 crash at 0x81A375: a small "mark as used, return pointer" function called on an empty object; the
  crash report with the caller is gone, so a patch would be a guess.
- Fog of war / alt-tab: `dxvk.conf` covers it. Coloured tooltip lines: a feature, needs a source build.

## Risks (in-game checks)

- GenTool might check the exe: confirm its overlay and Ctrl Bar Pro's full viewport still work.
- Old code can mishandle addresses above 2 GB: play one long match with the 4 GB patch.
- Online: untested; the overlord change is drawing only, so it can't desync, but GenTool's online checks are unknown.

## Left to the builder

Names of helpers, the test layout, the install doc wording.

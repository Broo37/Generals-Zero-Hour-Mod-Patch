# Chaos Zoom Out: install and test

Separate add-on for Shockwave Chaos v49, built as a test. The camera can rise to 450 above the ground instead of
Chaos's 390, so about 1.3x more ground fits on screen. The game starts every match at the highest camera
(`W3DView::setZoomToDefault`: "default zoom has to be max"), so each match opens at 450. Scrolling in works as before,
down to 150.

| What | Chaos | Zoom Out |
|---|---|---|
| Highest camera (`GameData` `MaxCameraHeight`) | 390 | 450 |

Why a test: the worry is FPS. Zooming out does not add game work (the game runs every unit on the map at any camera
height), and the ground is always drawn as the same 129 x 129 tile patch. What grows is the number of units, trees,
smoke and shadows drawn on screen, about 1.3x. Chaos locks the game at 30 FPS (`FramesPerSecondLimit = 30`). Extra
drawing only matters if a frame takes longer than that, and then the whole game slows down.

Why 450 and not higher: the far edge of the screen spans about 96 tiles at 390, 111 at 450 and 124 at 500 (2560x1600,
50 degree view, pitch 37.5). The drawn ground patch is 129 tiles wide, so above 450 hilly maps could show blank far
corners.

Code: `tools/zoom_out.py`, `build_zoom_out.py`; tests: `tests/test_zoom_out.py`.

## Why it carries a whole Chaos file

The engine reads `Data\INI\GameData.ini` as one whole file, so the number cannot be added on its own. The add-on
carries a full copy of Chaos's `Data\INI\GameData.ini` with only that line changed. `!!` sorts before every Chaos
archive, so the game keeps our copy. No other add-on carries this file.

## Rebuild (for example after a Chaos update)

```powershell
cd D:\PROJECTFILE\Project_AI\cnc-generals
python -I -m unittest discover -s tests -t . -p test_zoom_out.py
python -I build_zoom_out.py                 # or --height 420 for a smaller step
```

After a Chaos update, rebuild and reinstall, or the old copy hides Chaos's new or changed game settings. The build
stops, writing nothing, if `MaxCameraHeight` is missing, repeated, or no longer Chaos's 390, or if the height asked for
is not above 390 and at most 450.

## Install

1. Close GenLauncher and the game.
2. Copy `dist\!!ChaosZoomOut.gib` to `<game>\GLM\Shockwave Chaos Mod\Addons\Chaos Zoom Out\1\`.
3. Back up `<game>\.GenLauncherFolder\GenLauncherCfg.yaml`, then add an item copied from "Chaos Avenger Reach" with
   both `Name:` lines changed to `Name: Chaos Zoom Out`.
4. In GenLauncher, select Shockwave Chaos Mod and turn on **Chaos Zoom Out**.

Undo: turn it off in GenLauncher (or delete the `Chaos Zoom Out` folder and its GenLauncherCfg.yaml item).

## FPS counter for the test

DXVK draws an FPS number in the top-left corner of the game when `<game>\dxvk.conf` ends with:

```ini
[modded.exe]
dxvk.hud = fps
```

The `[modded.exe]` line keeps the counter off GenLauncher's own window (GenLauncher also draws through DXVK). It must
stay last in the file, because every line after it applies to the game only. To remove the counter, delete those
lines and the comment above them.

## In-game checklist

| # | Check | If it fails |
|---|---|---|
| 1 | A match opens higher than before: more ground on screen | Add-on not on, or another archive's GameData.ini wins: tell Claude |
| 2 | The FPS number shows top left in the game, not on GenLauncher | Note where it shows |
| 3 | In a big fight with lots of units and smoke on screen, the FPS stays at 30 | Note the lowest number and the map; scroll in and see if it recovers |
| 4 | The far corners of the screen show ground, also on hilly maps (no blank patches) | Note the map and spot |
| 5 | The mouse wheel still zooms in as close as before | — |
| 6 | Turning the add-on off brings back the old height | — |
| 7 | Online with a player who lacks the add-on: turn it off first (a changed game file can cause a mismatch) | — |

## Results

- 2026-12-02: built `dist\!!ChaosZoomOut.gib` (19,262 bytes, sha256 `4501AEC2...E806105D`); exactly one line differs
  from Chaos v49 (GameData.ini line 58, `MaxCameraHeight = 390.0` -> `450.0`); 388 tests pass. Installed the same day
  (hash matches) in `Addons\Chaos Zoom Out\1\`, GenLauncherCfg.yaml item added and on (old config kept as
  `GenLauncherCfg.yaml.2026-12-02.bak`). FPS counter added to `dxvk.conf` for `modded.exe` only (old file kept as
  `dxvk.conf.2026-12-02.bak`). Awaiting in-game checks 1-7.
- 2026-12-03: the user played a Chaos map with China's Tank General at 450 and reports the FPS is okay (check 3; no
  lowest number noted). Checks 4-7 not reported yet.
- 2026-12-03: FPS counter removed at the user's request: the DXVK number clashed with GenTool's own top-left text.
  `dxvk.conf` restored from `dxvk.conf.2026-12-02.bak` (hash checked; only the crash fix line remains). The Zoom Out
  add-on stays on.

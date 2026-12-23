# Our own Vanguard build: side-bar buttons fire their own power, player HUD in missions

An offline copy of Generals Vanguard 0.9.96 with two changes, next to the installed one (2026-12-22, the user's pick:
"plan B and we kill the online one", and a PR to Vanguard's developer as well). The installed Vanguard is not changed.

## The bug

The side bar looks for the building that fires a button by the power's **kind** (`Enum`), and Chaos gives several powers
the same kind. When you own a building with another power of that kind, the side bar can pick that one: the button looks
ready, shows no clock, and a click does nothing.

- Laser General, USA07: **Executioner** has the same kind as Cluster Mines, which the captured Abandoned Chinese HQ has.
- Tank General: **Lend Lease Artillery**, same kind again (our copies of udr's Kwai missions work around it, per map).
- Vanguard also adds side-bar buttons for buildings of other factions, and picks those by kind too, so it can show dead
  buttons (Communications Download, Battleship Bombardment).

## The fix

`tools/vanguard_exe/sidebar-power-fix.patch`, on top of Vanguard's 0.9.96 source (commit `95560b4`). The side bar now
looks for a building that has **that exact power**. It is used wherever the side bar picks a building: showing the
button, its clock, the "x2 ready" number, the click, the target cursor and the aim circle.

- Only screen and button code changes. Vanguard's own simulation id is the same before and after (`0x6F0DE24F`).
- Checked on Chaos's files: every power on every general's side bar is on at least one building or truck, so no working
  button disappears.
- No online play with this build: any self-built Vanguard is refused by the official one, with or without the fix.
- GenLauncher's game (EA's exe) still has the bug; the map copies stay the only fix there.

## The player HUD in mission maps

Vanguard's player look (income per minute, power, cash, rank) shows in skirmish games only. A mission map has one start
position, so Vanguard starts it as a single-player game, and the look is refused there on purpose, because campaign
scripts hide parts of the bar. Reported as Vanguard issue #8.

`tools/vanguard_exe/player-hud-solo-maps.patch` adds a line for `Documents\GeneralsX\GeneralsZH\GXHud.ini`:

    PlayerHudInSoloMaps = 1

- Off when the line is missing or 0. The installed Vanguard ignores the line.
- It covers maps started from the Skirmish menu. The real campaign and the Generals Challenge keep the normal bar.
- A mission has no lobby seats, which is where the HUD takes its players from, so the local player gets the first row.
- No PLAYERS tab and no Tab board there: nobody else to list, and Tab and the Communicator button keep the briefing.
- Display code only; the simulation id is still `0x6F0DE24F`.

## Finding the hiccup when a unit enters a bunker or a Humvee

Not found yet. In the source, the step that puts a unit inside does only small things (hide it, drop it from its group
and the map grid, play a sound, change the building's model). The desktop shortcut **Vanguard (record hiccup)** starts
the same game with Vanguard's own timing lines on, in `Documents\GeneralsX\GeneralsZH\generals-stderr.log`: `[GXTICK]` is
the time of every simulation tick, `[GXGFX]` and `[GXPACE]` the average and worst frame of each second. A slow tick means
game logic (such as a route search); a slow frame with normal ticks means drawing or sound.

First recording, 2026-12-22 (save `00000033`, 8.2 minutes, soldiers sent into a bunker and a Humvee; the user saw no
hiccup this time):

- 29,483 ticks: median 3.7 ms, 99% under 7.8 ms, 40 over 33 ms, the worst 73.7 ms. A tick has 16.7 ms.
- The slow ones are game logic, not drawing (drawing stayed under 13 ms in those seconds). They come exactly 40 ticks
  (0.67 s) apart: twice at 236 s, twice at 311 s, twice at 491 s, and for 18 s in a row from 363 s to 381 s.
- So going inside is not slow by itself: ten entries would give ten slow spots, and before 363 s there are two.
- **It is not the player's soldiers.** The same save run for the same 8 minutes with no orders at all (no window, a copy,
  sound off) has the same slow ticks at the same frames (219122 and 219162), and its own long run at 417-428 s: 28
  ticks over 33 ms, the worst 53 ms, again 40 ticks apart. So it comes from the computer players or the map.
- Which unit, and whether it is a route search, is not known. `GX_PATHTRACE` would show the searches, but a normal
  build drops it (`GXEnvAllowList.h`); it needs a build with `GX_TEST_INSTRUMENTS`, or one that prints the slow object.

## Build and set up

GitHub compiles it, in the fork `Broo37/GeneralsVanguard` (public):

1. `main` = Vanguard's source plus one file, `.github/workflows/build-win64.yml` (copy in `tools/vanguard_exe/`).
   `sidebar-power-fix` and `player-hud-solo-maps` = Vanguard's source plus that one change only, so each can be a PR.
   `my-build` = both together: the one to build and play.
2. Start a build: `gh workflow run build-win64.yml -R Broo37/GeneralsVanguard -f ref=my-build`.
   With `-f target=g_gameengine` it compiles the original Generals engine library instead (nothing to download).
3. Download it: `gh run download <run id> -R Broo37/GeneralsVanguard -D C:\dev\gx-artifacts\<run id>`.
4. Close our build if it is running, then
   `powershell -File tools\vanguard_exe\stage.ps1 -Build C:\dev\gx-artifacts\<run id>\generalszh-win64`.
   It fills `C:\dev\GeneralsX-run` and makes the desktop shortcut **Vanguard (side-bar fix)**, which starts
   Shockwave Chaos the way Vanguard's launcher does.
5. Check it with no window:
   `powershell -File tools\vanguard_load_check.ps1 -OutDir <scratch> -Exe C:\dev\GeneralsX-run\generalszh.exe`, and
   again with `-Save <name>.sav` to load a save.

Both games share the same maps, saves, options and mods (`Documents\GeneralsX\GeneralsZH`). A save made by the other one
asks "made by a different build, load it anyway?" first: Yes.

**After a Vanguard update:** the launcher updates only the installed game. Apply both patches to the new release's source,
build and stage again, until Vanguard ships them; then delete the shortcut and `C:\dev\GeneralsX-run`.

## In-game checks

Load check passed 2026-12-22 (no window): main menu in 8 s, save `00000034` in 11 s, no crash. The checks below need
the user's eyes.

1. USA07 save `00000034`: the Executioner on the side bar shows the same clock as on the Command Truck, and fires when
   it is ready. **The clock passed 2026-12-22** (the user, on the build of fork commit `51c2407`, whose side-bar files
   are the same as on `sidebar-power-fix`). **It fired the same day** in `00000033`: ready 479 s after loading,
   the log has the target click at 484 s and 11 new objects right after it. The user clicked it on the side bar
   ("sidebar bro"). **Check 1 passed.**
2. China02 as Tao: no dead Communications Download or Battleship Bombardment button.
3. Any general: normal side-bar powers still show, count down and fire.
4. Any mission map from the Skirmish menu: the economy row with income per minute, power and rank shows on the bar; Tab
   and the Communicator button still open the briefing; a scripted cutscene still hides the bar.
   **The row passed 2026-12-22** (the user's screenshot, save `00000031`: income, power, cash, XP and rank stars). Tab,
   the Communicator and a cutscene were not reported.
5. A skirmish game: the HUD looks the same as in the installed Vanguard.
6. Hiccup: play **Vanguard (record hiccup)**, send single soldiers into a bunker and a Humvee, then read the log.

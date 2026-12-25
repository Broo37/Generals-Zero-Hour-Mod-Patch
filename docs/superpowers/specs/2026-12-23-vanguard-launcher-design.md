# A small launcher for our own Vanguard build (design)

Date: 2026-12-23. For the user's PC only. Working name: **Chaos Desk** (the user may rename it).

## Why

Our own Vanguard build (`C:\dev\GeneralsX-run`, `docs/vanguard-exe-fix.md`) is started by a desktop shortcut that runs
`play-chaos.cmd`: no window, always Shockwave Chaos, and the add-ons are whatever GenLauncher had switched on at the last
package build. The official `GeneralsXLauncher.exe` has a mod picker and settings, but its PLAY starts the official exe,
so none of our engine changes (second side-bar column, tooltip colours, MODS list). The user wants, in their words, to
"pick the mod, see the detail of mod, enable and disable addon or patch like the real launcher", plus game settings.

Picked 2026-12-23: option A ("lets do smallest bro, A"), Python + pywebview ("go with python pywebview"), this PC only.

## What the user gets

One window, opened from a desktop shortcut, with our own look (not the official launcher's design or name):

```
+--------------------------------------------------------------------+
| CHAOS DESK                          our build  2244d4e  id 6F0DE24F|
+----------------------+---------------------------------------------+
| MOD                  | Shockwave Chaos 49                          |
|  (o) Shockwave Chaos | 23 archives, 2.1 GB, built 2026-12-23       |
|  ( ) Zero Hour       |                                             |
|  ( ) <other folders> | ADD-ONS                    [ Apply changes ]|
|                      |  [x] Chaos Cameo Names Tactical             |
| [ Open mod folder ]  |      Names and icons on the buttons, ...    |
| [ Open maps folder ] |  [ ] Chaos Cameo Names Classic   (one look) |
|                      |  [x] Chaos Heavy Weapons Plant              |
|                      |      New building with Crazy Mod tanks ...  |
|                      |  ...                                        |
|                      | VANGUARD PATCHES                            |
|                      |  [x] ControlBar Pro                         |
|                      |  [ ] Generals Vanguard UI layouts           |
|                      |  [=] Community patch, core INI   (required) |
+----------------------+---------------------------------------------+
| [ Game settings ]                                        [  PLAY  ]|
+--------------------------------------------------------------------+
```

1. **Pick the mod.** Every folder in `Documents\GeneralsX\GeneralsZH\Mods`, plus "Zero Hour" (no mod). The choice is
   remembered.
2. **Mod details.** Name, number of archives, size, when it was built, and its rows from `gxmodlist.txt` (group, name,
   what it changes): the same list the in-game MODS button shows. A mod folder without that file shows its archive names.
3. **Add-ons on and off** (Shockwave Chaos only). Every add-on folder under GenLauncher's
   `GLM\Shockwave Chaos Mod\Addons`, with its note. Switching marks the page "changes not applied"; **Apply changes**
   rebuilds the Chaos-for-Vanguard package with that set, showing the builder's log lines, then refreshes the details.
4. **Vanguard patches on and off.** The optional archives of our copy's `GeneralsXPatch` folder (ControlBar Pro and its
   two 1440 archives, UI layouts, unit pips, emblems, side buttons), switched the way the official launcher does it:
   `name.big` <-> `name.big.off`. Required archives are shown locked on.
5. **PLAY.** Starts our exe exactly as `play-chaos.cmd` does today (`-mod <folder> -useCwd`, working folder = the Zero
   Hour folder, `CNC_GENERALS_ZH_PATH` set), without `-mod` for "Zero Hour", then closes the window.
6. **Game settings.** A button that opens the official launcher. Its Graphics, HUD and Keybinds pages write files in
   `Documents\GeneralsX\GeneralsZH` that our build reads too.
7. **Build line.** Commit and exe hash from `C:\dev\GeneralsX-run\BUILD.txt`, so the user sees which test build is staged.

## Goals, non-goals, anti-goals

- Goal: everything above works without a console window and without admin rights.
- Goal: nothing is changed while the game runs: Apply, the patch switches and PLAY are refused with one plain sentence
  while a `generalszh.exe` is running.
- Non-goal: our own Graphics, HUD, Keybinds, Benchmark, Maps browser, Diagnostics or Uninstall pages (options B and C,
  declined for now).
- Non-goal: updating anything. The official launcher keeps updating the official install; new builds of ours are still
  staged by `tools\vanguard_exe\stage.ps1`.
- Non-goal: add-on switches for mods other than Shockwave Chaos; running on another PC.
- Anti-goal: touching the official install (`AppData\Local\Programs\GeneralsVanguard`) or GenLauncher's files; looking
  like, or being named like, the official launcher; a half-built mod folder after a failed Apply.

## Approaches

| | Trade-off |
|---|---|
| A. Small launcher of our own for mod, add-ons, patches, PLAY; the official launcher for settings (picked) | Days of work; two windows for two jobs |
| B. A plus our own Graphics / camera pages | About double; must follow Vanguard's settings files |
| C. Full copy of the official launcher | Weeks; Keybinds, Benchmark and HUD preview redo what already works for our build |

Shell: Python + pywebview (picked) over Tauri (Rust not installed, a compile per change, and the add-on logic is
Python anyway) and .NET (plain look, also has to start Python). The page is HTML/CSS/JS, so it could move to Tauri later.

## How (decided)

- **Add-on choice belongs to the launcher.** Today `build_vanguard_chaos.py` reads which add-ons are on from
  GenLauncher's yaml. The launcher keeps its own list in `%LOCALAPPDATA%\ChaosDesk\settings.json` (first run: copied from
  the yaml) and builds with `vm.chaos_archives(GAME_DIR, <that list>)`. GenLauncher's yaml is never written.
  `build_vanguard_chaos.py` without arguments keeps reading the yaml, as now. (Claude's call.)
- **Apply = the existing builder**, called in-process on a worker thread: `chaos_archives`, `chaos_loose_files`,
  `vanguard_fixes`, `emoji_files`, `write_caption_font`, `build` with a `log` callback that feeds the page. The fixes
  archive depends on the add-on set, so there is no cheaper "hide one archive" switch. (Claude's call.)
- **The three Cameo Names looks exclude each other** (they ship the same file paths): switching one on switches the
  other two off. (Claude's call.)
- **Patch switches** rename inside `C:\dev\GeneralsX-run\GeneralsXPatch` only. Which are optional comes from that
  folder's `optional.txt` / `required.txt`. `stage.ps1` mirrors the folder from the official install; it must keep the
  launcher's on/off choices when it stages a new build.
- **Files.** Pure logic (no window, no pywebview import) in `tools/chaos_desk.py`, tested with unittest against temp
  folders: mod list, details, add-on list and state, exclusive group, patch list and rename, the PLAY command line,
  "is the game running". The window in `tools/chaos_desk_app/` (`app.py` + `ui/`), a thin bridge over that module.
  A shortcut "Chaos Desk" on the desktop starts it with `pythonw`; the old "Vanguard (side-bar fix)" shortcut stays.
- **Look.** Our own dark design, made with the frontend-design skill at build time; the user sees a picture before it
  is wired up.

## Left to the builder

- How the page talks to Python (pywebview's `js_api`) and how log lines stream.
- The known `PermissionError` on `Fonts\CCNCaption.otf` in a real package build: find the cause first (systematic
  debugging); Apply cannot ship until a real build runs clean.
- What "built" date and size show for a mod folder; wording of every message.
- Whether Apply should also run the maps sync `build_vanguard_chaos.py` does (default: no, a separate button later).

## Checks

- Unit tests for `tools/chaos_desk.py` (every item in "Files" above, plus: no Mods folder, an empty mod folder, a mod
  folder without `gxmodlist.txt`, an add-on in the saved list that no longer exists, a patch name in `optional.txt`
  with no file, game running).
- A real Apply on the user's PC with the game closed: the mod folder afterwards equals what `build_vanguard_chaos.py`
  would write for the same add-on set (same archive hashes).
- By the user: pick Chaos and Zero Hour and PLAY each; switch an add-on off, Apply, see it gone in the in-game MODS
  list, switch it back; switch ControlBar Pro off and on; Game settings opens the official launcher.

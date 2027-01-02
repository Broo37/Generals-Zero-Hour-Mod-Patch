# Field Desk: a small launcher for our own Vanguard build

Renamed on 2026-12-23 (the user's pick): it was first called Chaos Desk, and the files, the settings folder
(`%LOCALAPPDATA%\ChaosDesk`) and the older notes below keep that name.

Not an add-on. A window of our own (Python + pywebview, this PC only) that picks the mod, shows what is in it,
switches Chaos's add-ons and Vanguard's optional patches, and starts **our own Vanguard build**
([vanguard-exe-fix.md](vanguard-exe-fix.md)). Game settings stay with Vanguard's own launcher: the "Game settings"
button opens it, and our build reads the same settings files.

Design: [specs/2026-12-23-vanguard-launcher-design.md](superpowers/specs/2026-12-23-vanguard-launcher-design.md).

## Start it

Desktop shortcut **Field Desk** (icon `tools\chaos_desk_app\field-desk.ico`: since 2027-01-02 a folding table with a map under three gold stars on a blue badge) (made by `tools\chaos_desk_app\make_shortcut.ps1`), or:

```powershell
pythonw -I tools\chaos_desk_app\app.py
```

Needs Python with `pywebview` (`python -m pip install pywebview`) and the staged build in `C:\dev\GeneralsX-run`.

## What each part does

| Part | What it does | What it changes on disk |
|---|---|---|
| Play with | Zero Hour (no mod) or a folder of `Documents\GeneralsX\GeneralsZH\Mods` | `%LOCALAPPDATA%\ChaosDesk\settings.json` |
| In this mod | The rows the in-game MODS list shows (`gxmodlist.txt`); archives the list does not name come last, under Other | nothing |
| Add-ons (Chaos only) | Every folder of GenLauncher's `GLM\Shockwave Chaos Mod\Addons`. One look of Cameo Names at a time | only `settings.json`, until Apply |
| Apply changes / Build again | Rebuilds the Chaos-for-Vanguard package with the chosen add-ons, with the functions `build_vanguard_chaos.py` uses, and prints that script's warnings at the end. It does **not** copy maps (the script does). With no switch changed the button says "Build again": use it after an add-on was rebuilt. About 8 seconds here when little changed | the mod folder `Mods\Shockwave Chaos` |
| Vanguard patches | The optional patch archives of **our copy** (`C:\dev\GeneralsX-run\GeneralsXPatch`): `name.big` <-> `name.big.off`. Required ones are shown locked | that folder only |
| Graphics | The game's own graphics settings: screen size, window mode, renderer, smooth edges, detail and its rows, Vanguard's water and ground looks | `Options.ini` in the game's settings folder (one line per click); the window mode in `settings.json` |
| Game settings (now "Sound, keys, updates: Vanguard's launcher") | Opens Vanguard's own launcher | nothing |
| Play | Starts `C:\dev\GeneralsX-run\generalszh.exe -mod <folder> -useCwd` in the Zero Hour folder, then closes | nothing |

Rules it keeps:

- **Nothing is changed while `generalszh.exe` runs** (ours or the official one): the page says "Close the game first."
  When it cannot find out whether the game runs, it acts as if it does.
- **The official install and GenLauncher's files are only read.** GenLauncher's choice of add-ons is read once, at
  the first start, and taken as what the package already holds; from then on the choice is Chaos Desk's own.
  Switching an add-on here does not switch it in GenLauncher.
- Play uses the add-ons from the last finished Apply; the page says so while changes wait.
- **An Apply that did not finish** (it failed, or the window was closed half way) is remembered in `settings.json`
  (`applying`): the change stays pending whatever the switches say, and Play refuses Chaos with "The last Apply did
  not finish. Press Apply changes first." until an Apply ends with "Done.".
- An add-on folder without exactly one version folder holding an archive is shown locked, "not installed"
  (today: Classic Cameos for SW).
- The add-on switches are Chaos Desk's own record. Running `build_vanguard_chaos.py` by hand builds from
  GenLauncher's choice instead, and Chaos Desk does not notice: press Build again afterwards.
- A patch switched here stays switched when the build is staged again: `stage.ps1` remembers which optional
  archives were on and off before it mirrors the folder.

## Things to know

- Apply removes every archive of the mod folder that the package does not hold. On 2026-12-23 that is one file,
  the hand-placed `V024_StartingBaseTest.big` (shown under Other). Private Tweaks ships its own
  `!!!!StartingBaseTest.gib`, with different content, and Apply writes that one instead.
- The patch switches are for our copy. The official install keeps its own switches (Vanguard's launcher).
- `Classic Cameos for SW` has no description yet (`ADDON_NOTES` in `tools/vanguard_mod.py`).

## Files

| File | What it is |
|---|---|
| `tools/chaos_desk.py` | All the logic; every folder is a parameter (tests: `tests/test_chaos_desk.py`) |
| `tools/chaos_desk_app/app.py` | The window and the `Api` the page calls (tests: `tests/test_chaos_desk_app.py`) |
| `tools/chaos_desk_app/ui/` | The page. Opened in a browser it draws `sample.js` (`?state=pending`, `busy`, `refused`) |
| `tools/chaos_desk_app/make_shortcut.ps1` | The desktop shortcut |
| `previews/chaos-desk-*.png` | The look, from sample data |

## As built (2026-12-23)

- Apply into a scratch folder with GenLauncher's 7 add-ons: 8 s (7 s when nothing changed). All 24 archives it
  shares with the installed mod folder have the same SHA-256.
- The window was opened once on real data: Shockwave Chaos, 25 archives, 11 add-ons (7 on), 11 patches, build
  `2244d4e`. Play, Apply and the switches were not pressed in that check.
- Vanguard's `optional.txt` and `required.txt` start with a byte-order mark; without reading it away two patches
  showed as missing.

- One fresh reviewer read the whole change: no Critical finding, 9 Important. Fixed with tests: a double click
  could start two builds or two games; a half-built folder was invisible; Apply could not rebuild; a folder error
  during the half-second poll could freeze the page; the real window could draw the sample data when the bridge was
  slow; Apply skipped the script's warnings; a failed `tasklist` read as "not running"; a not-installed add-on was
  offered. The shortcut pointing into the worktree is not fixed, only warned about (rerun the script after a merge).

## Checks for the user

User, 2026-12-23: opened it from the shortcut and pressed Play; the game started and the window closed (first half of
check 4). The MODS list and the other checks are not reported yet.


1. The shortcut opens the window; Shockwave Chaos is picked, 7 add-ons are on.
2. Switch Chaos Zoom Out off: "Changes not applied yet" shows and Apply turns orange. Switch it on again: both go.
3. Switch Cameo Names Classic on: Tactical goes off by itself. Apply (game closed): the lines run, it ends with
   "Done.", and the rows under "In this mod" show Classic.
4. Play: the game starts with Chaos, the window closes, the menu's MODS list shows the same add-ons.
5. With the game running, open Chaos Desk and press Apply or a patch switch: "Close the game first.", nothing changes.
6. Switch a Vanguard patch off, play, and see the difference; switch it on again.
7. Game settings opens Vanguard's own launcher.

## Game screen box (2026-12-23)

Three choices for how our build draws the player HUD (details in `docs/vanguard-exe-fix.md`, "Our own HUD look"):

- **Pictures instead of words**: on / off.
- **Power bar**: Old bar, Usage bar, No bar.
- **Your picture in the emblem box**: Choose picture (PNG, JPG, WebP, BMP, GIF) / Remove picture.

They are written to the game's own settings folder (Documents\GeneralsX\GeneralsZH: `GXHud.ini`, and
`Textures\GXOwnPicture.tga`), never to the official install or GenLauncher. Every other line of `GXHud.ini` is kept.
Like every change here they are refused while the game runs, and they show from the next time the game starts.

## Ours apart from Vanguard's (2026-12-23)

- Left list: "Our mods" are the mod folders our tools built (they hold `gxmodlist.txt`); "From Vanguard" is plain
  Zero Hour and every other folder of the Mods folder.
- Sheet: under "Ours" the add-ons, the Game screen box and what is in the mod; under "From Vanguard" its patches.
- The Game screen box shows an example of the row for the current choice (six drawings in `ui\examples`, made from
  one of the user's screenshots: words or pictures, each with the old bar, the usage bar or no bar). The caption says
  it is a drawing.

## Range rings and Font rows (2026-12-23)

Two more rows in the Game screen box, for features of our own Vanguard build. Both write a small file next to
`GXHud.ini` (`Documents\GeneralsX\GeneralsZH`), read by the game once at its start, and both are refused while the
game runs.

| Row | File | What is written |
|---|---|---|
| Range rings (switch) | `GXRings.ini` | `Rings = On` / `Rings = Off`. No file = on |
| Font for the whole game | `GXFont.ini` | `FontFile = <full path>`; "Game default" leaves the value empty. Other lines (`Keep`, `Face`) are kept |

The Font row: "Choose folder" opens a folder dialog; the `.ttf` / `.otf` files of that folder (not its sub-folders,
no `.ttc`) show as buttons, plus "Game default". The folder is remembered in the launcher's settings (`font_folder`).
The font contract is in `docs/vanguard-font-file.md` on branch `vanguard-font`.

## Faction colours switch (2026-12-23)

A second switch in the Game screen box, under "Pictures instead of words": it writes `PlayerHudTheme = 1` / `0` in
`GXHud.ini`. Our build then tints the command panel in the player's faction colour (USA blue, China red, GLA green),
frames the bar in it, and ends the economy row with a plate: faction crest, the general's lobby badge, name and title.
Fork branch `faction-theme`; the crest and the badge are the game's own pictures, so the mod folder needs nothing new.

## Pick-one groups, the Live look and the Names row (2026-12-24)

- The add-on list is drawn in groups: "Button names: one at a time" (the Cameo Names looks, now also
  `Chaos Cameo Names Live`), "Bottom bar: one at a time" (`Ctrl Bar Pro`, `Chaos Vanguard Bar`), then "On together"
  for everything else. Switching one of a group on switches the others of that group off (`chaos_desk.GROUPS`).
- `Chaos Cameo Names Live` needs a game build that draws the names itself. Field Desk looks for the bytes
  `GXNames.ini` in the staged `generalszh.exe` (`build_has`); without them the row says "needs a newer game build"
  and cannot be switched on.
- Game screen has a Names row: "Names on buttons", "Badges on buttons" and "Name size" (60 to 160 percent). They
  write `Names`, `Badges` and `NameSize` to `GXNames.ini` in the game's settings folder. `NameFont` is left to the
  file (empty = the bundled font).
- Not seen in the real window yet; the page was checked with sample data (`previews\field-desk-groups.png`).

## Strike warnings row (2026-12-24)

Game screen has a "Strike warnings" switch and an "Early warning" choice (30, 60, 90 or 120 seconds). They write
`Strikes = On/Off` and `WarnSeconds` to `GXStrikes.ini` in the game's settings folder; no file means on with 60
seconds. The game build needs the strike warnings (fork branch `strike-warn`). Page checked with sample data only.

## Flight recorder (2026-12-24)

Game screen has a "Flight recorder" switch (a launcher setting, on unless switched off). With it on, Play starts the
game with `GX_REC=1` (our `[GXREC]` diary lines: first-time lines of the new features, a screenshot after each, a
MARK line for the player's screenshot key, timing of our own drawing), `GX_GFX=1` (Vanguard's own once-a-second
frame split, `[GXGFX]`) and `GX_HITCH=100`. The lines go to `generals-stderr.log` in the game's settings folder;
before each Play the last session's log is copied to `FlightRecorder\session-<time>.log` (newest 20 kept).
The recorder's pictures land in the game's Screenshots folder. The `[GXREC]` lines need a build with the fork branch
`flight-rec`; the `[GXGFX]` lines work with any Vanguard build.

## Graphics box (2026-12-24)

Design `docs/superpowers/specs/2026-12-24-field-desk-graphics-design.md`, plan beside it in `plans/`. The box sits
under "From Vanguard", above the patches. Look: `previews/field-desk-graphics.png` (sample data).

| Group | Rows | Written |
|---|---|---|
| Screen | Screen size (dropdown: the monitor's sizes, 800 x 600 or larger, plus the current one) | `Resolution = W H` |
| | Window: Borderless / Window / Fullscreen | not a file key: `display_mode` in Field Desk's `settings.json`; Play adds nothing / `-win` / `-fullscreen` |
| | Max FPS: Screen / 120 / 90 | not a file key: `max_fps` in `settings.json`; Play adds nothing / `-fps 120` / `-fps 90` |
| | Cool card: off / on | not a file key: `cool_card` in `settings.json`; Play starts the scheduled task "Field Desk cool card" (`tools/cool_card.py`: 1300 MHz until the game is over; Windows asks for permission once, when it is switched on). To remove the task: `schtasks /delete /tn "Field Desk cool card"` as administrator |
| | New renderer: Classic / Native | `GXRenderer = classic` / `native` |
| | Smooth edges: Off / 2x / 4x / 8x | `AntiAliasing = 0` / `2` / `4` / `8` |
| Detail | Detail: Low / Medium / High / Very high / Custom | `StaticGameLOD` |
| | Ten switches, Particles, Textures | `UseShadowVolumes`, `UseShadowDecals`, `UseCloudMap`, `UseLightMap`, `ShowSoftWaterEdge`, `ShowTrees`, `ExtraAnimations`, `HeatEffects`, `DynamicLOD`, `BuildingOcclusion`, `MaxParticleCount`, `TextureReduction` |
| Water and ground | Seven switches | `GXWaterRA3`, `GXWaterLive`, `GXWaterClear`, `GXGround`, `GXFogInterpolation`, `GXFxLight`, `GXLookGovernor` |

- Switches are written `yes` / `no`. One line changes per click; every other line of `Options.ini` stays, also
  `GXDisplayMode` (Vanguard's launcher's own note) and keys we do not know.
- The Detail rows only count with Detail = Custom: with a preset they are greyed ("Pick Custom to change").
  Switching to Custom first writes `TextureReduction` (the file's 0, 1 or 2, else 0), then `StaticGameLOD`: without
  that line the game's default is -1.
- Fullscreen guard: with Window = Fullscreen and a screen size the monitor does not list, the row warns and Play
  refuses ("Pick a screen size your monitor has."). When Windows lists no sizes at all, nothing is refused.
- Never written: `GXGraphicsBackend`, `GXDisplayMode`, `IdealStaticGameLOD`, `Gamma`, `FPSLimit`, `gxgraphics.txt`
  (the game's own note of its graphics route; its first line is shown under the box).
- Left to Vanguard's launcher: sound, keys, camera, network, updates. `GXGraphics.ini` (remastered look, shadow map,
  upscaler) is a second round.
- As the other rows: refused while the game runs or without the settings folder.
- Checked: 113 launcher tests; the page with sample data in a browser (plain and `?state=fullscreen`); the reader on
  the real settings folder gave 2560 x 1600, native, 2x, Custom, particles 2500, route `dxvk vulkan-ok`. The real
  window and the game were not opened.

Checks for the user:

1. The Graphics box shows your real values: 2560 x 1600, Borderless, Native, Smooth edges 2x, Detail Custom.
2. Switch Moving water on, Play, look at a map with water; switch it off again.
3. Pick Detail High: the Custom rows grey out. Pick Custom again: your old switches are back.
4. With the game running, change a row: "Close the game first.", nothing changes.
5. Open Vanguard's launcher afterwards: it shows the same graphics values (its Window choice is its own note and
   may differ from ours).

### Speed and extras (round two, 2026-12-24)

Design `docs/superpowers/specs/2026-12-24-field-desk-graphics-round2-design.md`. A fourth group in the Graphics box,
after Water and ground, for the settings Vanguard keeps in a second file, `GXGraphics.ini` (same folder, same
`Key = value` format, read once at game start). Look: `previews/field-desk-graphics-extras.png` (sample data).

| Row | Control | Written to `GXGraphics.ini` |
|---|---|---|
| Upscaler | Off / Simple / FSR | `GXUpscaler = off` / `bilinear` / `fsr1` |
| Upscale level | Full size 100 % / Quality 67 % / Balanced 59 % / Performance 50 % / Fastest 33 % | `GXUpscaleQuality = native` / `quality` / `balanced` / `performance` / `ultra` |
| Upscale sharpness | 0 / 20 / 40 / 60 / 80 / 100 | `GXUpscaleSharpness` |
| Sun shadow map | switch | `GXShadowMap = on` / `off` |
| Smooth leaf and fence edges | switch | `GXAlphaToCoverage = yes` / `no` |

- Switching the upscaler on while the level is the game's hidden default (`custom` with `GXRenderScale`) first
  writes `GXUpscaleQuality = quality`. A `custom` already in the file shows as "Custom (NN %)" until a level is picked.
- **Native really runs (2026-12-29):** the game starts in the old Zero Hour folder, whose `dxvk.conf` holds
  `d3d9.textureMemory = 0` (a crash fix for the old 32-bit game). Native refuses an option it does not know and fell back to
  Classic without a word. On Native, Play now gives the game its own file (`DXVK_CONFIG_FILE`, next to `settings.json`); the
  old game's file is not touched, and Classic starts as before. The row says what the last game really ran on (`renderer_ran`,
  from the game's log).
- Level and sharpness are greyed while the upscaler is Off; Sun shadow map while New renderer is Classic; Smooth leaf
  edges while New renderer is Classic or Smooth edges is Off.
- An upscaler this build cannot run (`dlss`, `fsr3`, ...) shows as "Off (this build cannot run dlss)".
- These rows never touch `Options.ini`, and the round-one rows never touch `GXGraphics.ini`.
- Left out: `GXRemastered` (the remastered look is not drawn yet in the game source), `GXFrameGen` and `GXReflex`
  (not in this build), `GXRenderScale` (the levels cover it).
- Checked: 120 launcher tests; the page with sample data (plain and `?state=upscaled`). Not checked in game: whether
  the upscaler also works on the Classic renderer, and how much FPS each level gives.

Checks for the user:

1. Upscaler FSR + Balanced, play a heavy map: FPS up, picture a bit softer, bars and text as sharp as before.
2. Upscale level Fastest: clearly blurry world. Back to Quality.
3. Sun shadow map on (New renderer Native): shadows look different; say if you like it and what FPS does.
4. Upscaler Off again: the picture is exactly as before.

## Mods and Settings pages (2026-12-24)

Design `docs/superpowers/specs/2026-12-24-field-desk-settings-page-design.md`. The user: "the settings is mixed with
mod bro i rather have setting outside the mods because it is global setting for game". Page only: no Python change,
nothing saved differently. Look: `previews/field-desk-settings-page.png` (sample data). **Lines above that place a
box "under Ours / From Vanguard" on one sheet describe the older layout.**

| Page | Left list | Sheet |
|---|---|---|
| Mods (opens here every start) | Our mods / From Vanguard, the two folder buttons | The mod's name and facts, Add-ons (Chaos only, with the build log and "Build again"), In this mod |
| Settings | Graphics / Game screen / Patches, one shown at a time | Graphics (with Speed and extras); Game screen (HUD rows and example, your picture, range rings, strike warnings, attack alerts, shortcut letter, zoom-out, flight recorder, font, names); Vanguard patches |

- The switch (Mods / Settings) is at the top beside the title; Build and Play stay in the footer of both pages.
- While a build is waiting and Settings is open, the Mods button carries an orange dot.
- The footer button that opens Vanguard's launcher is now "Vanguard's launcher", caption "Sound, keys, updates".
- The "Ours" / "From Vanguard" lines on the sheet are gone.
- The open page and section live in the page's script, so a redraw (every click, the half-second poll while
  building) keeps them. They are not saved: the window opens on Mods.
- Without the settings folder the Graphics section says "The game's settings folder was not found."
- For looking at a page in a browser: `?state=normal&page=settings&section=screen` (also `graphics`, `patches`).
- Checked: 120 launcher tests (unchanged); the four pages with sample data. The real window was not looked at by me.

Checks for the user:

1. Field Desk opens on Mods: only the mod list, Add-ons and "In this mod".
2. Settings shows Graphics; the left list switches to Game screen and Patches; every row still shows your values.
3. Change one setting, switch to Mods and back: it kept the value, and you are still on Settings while you work.
4. Play works from both pages.

## New look: "The usual" (2026-12-24)

The page was redrawn as a dark game launcher. Nothing a click saves has changed; every row is still there.

- **Top bar:** the name, **Library**, the build line, and a gear. The gear opens Settings; pressing it again, or
  **Back to Library**, goes back. The amber dot beside Library still means "changes not built yet".
- **Library:** the mods on the left (Our mods / From Vanguard), each with a small picture. On the right the picked
  mod's own picture, its name and one line of facts. Chaos has two tabs, **Add-ons** (the three groups, as before)
  and **In this mod** (the list of what the folder holds). Another mod shows the list only; Zero Hour shows neither.
- **Settings:** Graphics, Game screen and Patches, one at a time, picked on the left.
- **Bottom bar, on every page:** Play, then one line that says what will start ("Shockwave Chaos with 7 add-ons /
  Borderless, 2560 x 1600. Everything is built.") or, in amber, why Play is off (building, changes not built, no game
  build staged, a fullscreen size the monitor lacks). Then Build and Vanguard's launcher.
- **Pictures:** `chaos_desk.mod_picture(folder)` cuts the mod's own menu or loading picture out of its archives
  (first of `PICTURE_NAMES`: main menu backdrop, load page, title screen), cuts the game's 1024 x 1024 sheet down to
  its 800 x 600 picture, and keeps a JPEG in `%LOCALAPPDATA%\ChaosDesk\pictures` until the folder's archives change.
  Zero Hour's picture comes from the game folder. A mod with no such picture gets a plain panel with its name. No
  game picture is in the repository; the browser preview (`?state=...`) uses drawn stand-ins.
- **Font:** Roboto, bundled in `ui/fonts` (SIL Open Font License, its text is `ui/fonts/OFL.txt`); the window needs no internet.
- The window now opens at 1300 x 900 (smallest 900 x 620).
- The direction is written down in `.impeccable/surfaces/tools-chaos-desk-app-ui-index-html.md`; the brief is
  `docs/superpowers/specs/2026-12-24-field-desk-new-look-brief.md`. Maps and Saves pages are not built.
- Older sections above still describe the olive look and the former page names in places.

Browser preview states added: `?state=many` (12 mods, a long name), `plain` (Zero Hour), `nobuild`; `&tab=contents`.

User checks (new look):

1. Field Desk opens dark, with Chaos's own picture behind its name and small pictures in the mod list.
2. The bottom bar reads what will start; after an add-on switch it turns amber and Play is off until Build.
3. The gear opens Settings; Back to Library returns; Play and Build are on both pages.
4. Pick Zero Hour: its own picture, no tabs, Build gone, Play starts plain Zero Hour.

Result 2026-12-24: the user looked at the real window and reported all four new-look checks okay.

## Build progress (2026-12-24)

While a build runs the page shows what is going on:

- In the Add-ons tab: the step in plain words ("Reading the chosen add-ons", "Making the fixes for Vanguard",
  "Copying V014_x.big", "Already up to date: ...", "Writing ...", "Checking the result"), "Step n of m", a bar, and
  **Show details** for the builder's own lines. When the build ends the lines stay open, so a "Stopped: ..." shows.
- On every page: a thin bar along the top of the bottom bar, and the same step in its amber line.
- The count is 3 reading steps plus one per archive (`apply_addons(..., progress=)`; the state key is `progress`,
  None when no build runs). Archives written at the end (fixes, loose files, pictures) show their name but do not
  move the bar, so it rests just short of full until "Checking the result".

User check: press Build (or Build again) and watch the step text and bar move; Show details opens the lines.

## Keys page (2026-12-24)

A second page in the top bar, **Keys**, lists the keys and key combinations the game really has. It is locked until
**Edit keys** is pressed (see "Change keys" below), so it also opens while the game runs.

- **Where the list comes from:** our game build writes its final key table to `<user data>\GXKeyList.txt` at every
  start (fork branch `key-list`). Field Desk reads that file (`chaos_desk.read_key_list`, `keys_page`). Contract:
  UTF-8, header `# GXKeyList 1`, then `# mod=...`, then nine tab-separated fields per row (source, action, key,
  mods, transition, usable, category, name, description); see
  `docs/superpowers/specs/2026-12-24-field-desk-keys-page-design.md`, Part 1.
- **Rows:** key caps, the name (the mod's own words; a plain name from `KEY_PLAIN_NAMES` when the mod gives none),
  the description. Runs fold ("Ctrl + 0-9, Create Team"), BEGIN_/END_ pairs become one "Hold" row, actions without a
  key are listed folded at the end, DEMO_/DEBUG_/CHEAT_ records are hidden, a key set in `GXUserKeys.ini` carries
  "changed by you". Sections: Camera, Saved views, Groups, Selecting, Orders, Screen, Chat and beacons, Speed and
  replay, Vanguard extras, Our build, Other.
- **The first line says what you are looking at:** "Keys of <mod>, as the game had them at its last start (...)";
  in amber "This list is from <mod>. Start the game with <picked mod> to refresh it."; "Start the game once to fill
  this list." (no file yet); "This game build cannot list its keys yet. Stage a newer build." (the staged exe does
  not hold the bytes `GXKeyList.txt`).
- The search box filters by key or text as you type.
- Page checked with sample data only (`?state=normal&page=keys`, `&keys=none|old|nobuild`, `&find=group`) until the
  game build with `key-list` is staged.

User checks (Keys page):

1. With the new game build staged: start Chaos once, close it, open Field Desk -> Keys shows "Keys of Shockwave
   Chaos".
2. F10 and F11 carry "changed by you"; Caps Lock (range rings) is under Our build.
3. Type "group" in the search box: only the four group rows stay.
4. Pick Zero Hour in Library, open Keys: it says the list is from Shockwave Chaos.
5. With the game running, the Keys page still opens and shows the list.

### Change keys (2026-12-28, branch `field-desk-keys`)

Asked by the user: "locked first; if I want to edit, I must press a button to edit; the button will be a save button if
there is an edit, if not a cancel button". No new game build is needed: the game reads both key files at every start.

- **One button:** Edit keys -> Cancel (nothing changed) -> Save (as soon as something changed). **Undo all** and an Undo
  on each row take changes back; the button is Cancel again when none is left. Nothing is written before Save. A refused
  Save ("Close the game first.") keeps the changes on the page.
- **A key:** Change on its row, press the new key. The page checks it at once: free, taken (Swap the two / Take it, the
  other gets no key), or not possible, with the reason. "Back to X" gives the normal key.
- **A build button's letter:** the Build buttons box shows one menu of the picked mod at a time, with the game's
  pictures. Click a picture, press a letter; Backspace takes the letter away. Two buttons on one letter are amber: the
  game gives the letter to the first only. **Fix it for me** gives the others a free letter (their own name's letters
  first, letters that do something alone such as S last); **Fix all of them** does it for every menu of the mod (96 of
  826 in Chaos 49 with our add-ons, 0 left after it). A letter belongs to the button, so it changes in every menu that has it.
- **Use my keys** (the on/off switch): off takes our lines out of the game's files, the changes are kept for later.
- **Fixed on purpose:** Ctrl/Alt/Shift alone, the number row (groups) and F1-F8 (saved views), Esc, the two "a step" camera turns, Caps Lock (range
  rings). Vanguard's added keys (Guard Close, Load up ...) need Ctrl, Alt or Shift: the game does not take them alone.

Code: `tools/chaos_desk_keys.py` (rules, clashes, the two files), `tools/chaos_desk_menus.py` (the mod's menus, letters,
pictures; kept in `%LOCALAPPDATA%\ChaosDesk\menus`), `ui/app.js` from "the Keys page". What it rests on:

- `GXUserKeys.ini`: a `CommandMap` block merges into the action's record, so only `Key` and `Modifiers` are written; the
  last block wins. **An unknown action name there stops the game from starting**, so a name is written only when the
  staged exe holds it as a whole word, and the file is replaced in one step.
- `CommandButtonHotKeys.ini`: `<button> = <letter>` or `none`; `GXGuardCloseKey = CTRL+KEY_G` and its kind; the idle
  worker goes there as `GXIdleWorkerKey` because that line beats every CommandMap block.
- Ours is a marked section at the end of each file; every other line stays (Vanguard's launcher writes both files). Play
  puts the section back when another program dropped it.
- Actions the engine fills in itself (FPS, time scale, pause, screenshots, idle worker ...) cannot be left without a key.

User checks (Change keys):

6. Keys -> Edit keys: the button says Cancel; change Scatter to Ctrl+D: it says Save. Undo: Cancel again.
7. Save, start a match: Ctrl+D scatters the selected units, X does nothing.
8. Build buttons -> your general -> Construction Dozer -> Fix it for me -> Save: in the game the amber button now has a key.
9. Use my keys off: the normal keys are back in the next match. On: yours again.

## Button icons and colours (2026-12-24)

User: "on the UI can you add symbol on button? also build button has no color". Every named button now carries a
line drawing before its words, and a colour that says what the button does. Built in the field-desk-app chat (the
user's go for this one change). No Python change; no click does anything new.

| Colour | Means | On |
|---|---|---|
| Blue | Go, or the thing you are on | Play; the icon of the open page, tab and settings section; the gear when Settings is open |
| Amber | Building | Build (outline when there is nothing to build, filled when changes wait, a turning mark while building), Build again |
| Green | On | Switches (as before) |
| Red | Takes something away | Remove picture |
| Slate | Opens something outside Field Desk | Open mod folder, Open maps folder, Choose picture, Choose folder, Vanguard's launcher |

- `ui/icons.js` holds the drawings (our own fixed table, 24 x 24, one line weight) and `window.setIcon(span, name)`.
  A button carries `<span class="ic" data-icon="name"></span>`; `data-size` sets the pixels (17 when left out).
- Classes on `.quiet`: `out` (slate), `make` (amber), `danger` (red).
- Build and Show details keep their words in a `.label` span, because `app.js` changes those words; the icon swaps
  with them (hammer / turning mark, arrow down / up).
- Dismiss is now a cross with the word as its hover label and accessible name.
- Choice buttons (Old bar / Usage bar ...) and font buttons have no icon: the picked one keeps its blue border.
- The Keys page's group icons (`KEY_ICONS` in `app.js`) are unchanged.
- Checked with sample data in a browser at 1300 x 900 (normal, changes waiting, building, refused, Settings):
  `previews/field-desk-button-icons.png`, `previews/field-desk-button-icons-settings.png`. Not yet seen by the user
  in the real window (Field Desk must be restarted first).

## Hide while the game runs, come back after (2026-12-24)

The user asked whether the launcher closes on Play and why it is gone after the game; they picked "hide, then come
back".

- **Play** starts the game as before. Only when the start worked, the window hides (it used to close for good). A
  refused or failed Play leaves the window where it is, with its message.
- **A watcher** (`chaos_desk.wait_for_game_over`) waits until the game is over: seen running, or 30 s without it for
  a game that never came up, and then gone on two checks in a row, one check every 2 s. While the process Field Desk
  started is alive only that process is asked, which costs nothing; the task list is read only after it has ended.
- **Back:** the window shows again in front and reads its state fresh (`window.fieldDeskRefresh`), so the Keys page
  and the rest are up to date.
- **Never without a launcher:** an error in the watcher shows the window; a window that cannot hide, or cannot show
  again, closes as it did before, so the desktop shortcut opens a new one.
- While hidden nothing is written and nothing is built.
- The desktop shortcut pressed while Field Desk is hidden opens a second copy. Its Play is refused ("The game is
  already running."); when the game ends the first one comes back too, so one of the two can be closed.
- Not covered: if Windows cannot be asked for its task list at all, Field Desk reads that as "still running" (it
  never changes anything on a guess) and stays hidden; the shortcut opens a fresh copy.

Checked 2026-12-24: 149 launcher tests; hide, show and the fresh read tried on a small real test window. Play itself
was not pressed.

User checks:

1. Play: the Field Desk window disappears and the game starts. Quit the game: Field Desk is back within a few seconds.
2. Open Keys after that: the time in the first line is the time of that game start.

User, 2026-12-24: hide on Play and the return after the game work ("okay bro its work"). Check 2 (the Keys time) was not named.

## Add-on preview pictures (2026-12-25)

User: "on our addons can we add image preview? is this will making the app heavy?", then "you build it here". Each
add-on row can show a small picture; a click opens it large (Esc, the cross, or a click on the dark closes it).

- **Where a picture comes from:** a file named `preview.png` / `.jpg` / `.jpeg` / `.webp` in the add-on's own folder
  (`<ZH>\GLM\Shockwave Chaos Mod\Addons\<Name>\`) wins; else the table `ADDON_PICTURES` in `tools/chaos_desk.py`
  (add-on name -> a file under `previews/`). Today the table covers the four button-name looks, Heavy Weapons Plant
  and Vanguard Bar. An add-on with neither shows an empty dashed box.
- **Two of the table's files are not in the repository** (`previews/vanguard-live-names-1-compare.png`,
  `previews/vanguard-bar-theme-4-mix.png`): the repo is public and they show game art, so they stay on this PC,
  untracked. On another checkout those two add-ons simply show no picture.
- **Weight:** nothing is read when Field Desk opens. The state only says `"picture": true / false` per add-on. The
  page asks `Api.addon_picture(name, large)` once per add-on when the list is first drawn (small: at most 480 px
  wide, 17 to 96 KB each today, about 320 KB for all six) and once more when a picture is opened (at most 1600 px
  wide). The shrunk copies are kept as `addon-*.jpg` beside the mod pictures in `%LOCALAPPDATA%\ChaosDesk\pictures`
  and made again when the source file changes. Nothing goes into the built mod or to the game.
- A name that is not a plain add-on folder name, a missing folder, or a file that is not a picture gives no picture
  and no error.
- `?view=1` on the sample page opens the large view (for looking at it in a browser).
- Checked with sample data in a browser (list at 1300 px, large view) and the real files through
  `cd.addon_picture` (sizes above). Not yet seen by the user in the real window.

- **Screenshot wanted (user, 2026-12-25):** Avenger Reach, Private Tweaks and Tooltip Marks wait for the user's
  in-game screenshots: their row shows a dashed box with "Screenshot wanted" (set `ADDON_WANTED`, state key
  `wanted`) until a `preview.png` is in their folder. Zoom Out, Classic Cameos for SW and Ctrl Bar Pro are skipped on
  the user's word: no box, no picture.

User checks: (1) Library -> Add-ons: six rows show a picture, three say "Screenshot wanted", three show nothing; (2) click a picture: it opens
large and sharp, Esc closes it; (3) Field Desk opens as fast as before.

## Faction girls

**Aim circles** (Game screen, under Ring look; asked 2026-12-27): a switch for the moving aim circles of our build (guard spot, powers, area weapons; the game: GameClient/GXAimCircle.h). Writes AimCircles in GXHud.ini (on unless 0); the game reads it at the start of a match. The row has a preview picture before its switch (small, a click opens it large): `SETTING_PICTURES` in tools/chaos_desk.py names a file under previews/ per row, `Api.setting_picture(name, large)` gives it shrunk like an add-on's picture, and a row whose file is not on this PC has no picture (game pictures are not in git). Needs a build with the Reforged items (try-all 663275b or newer). Checks, open: A1 the row shows the small picture and a click opens it large; A2 switch off, start a match, aim Guard: the plain circle; A3 switch on: the moving gold circle.

**Tooltip cards** (Game screen; asked 2026-12-27): a switch for the new look of a unit's or building's tooltip on our build (the game: GameClient/GXTooltipCard.h + GXTooltipDraw.h, fork branch tooltip-window). The card has a header in the player's colour (kind mark, name, stopwatch + build time, money mark + cost), GND and AIR badges in the colours of the can-hit badge, four bars (Armour, Attack per second, Range, Speed) with a crown on the best of the buttons shown, then the description and green tick / red cross lines for strong and weak. The numbers are read from the Cameo Names tooltip text; build time and cost are the live ones. Writes TooltipCard in GXHud.ini (on unless 0); the game reads it once at its start. The new pictures (stopwatch, kind marks, crown: CCNEmojiCard.tga in the emoji archive, CARD_EMOJI_NAMES in tools/vanguard_mod.py) reach the game with the next Build. Upgrades, powers and other buttons keep the coloured text tooltip. Seen in a loaded save on the hidden desktop (2026-12-27, five units of a Laser war factory); the game shows no tooltip while a mission caption types. Checks, open: T1 hover a unit's build button: the card; T2 the crown sits on the right bars; T3 switch off, restart the game: the old tooltip; T4 an upgrade's tooltip is unchanged.

**Her comment on the card** (Game screen, under Tooltip cards; asked 2026-12-27): the player's faction girl says one line about the unit at the foot of its tooltip card, next to her explaining face (a sixth face, `explain`: `GIRL_FACES`, pictures GXGirl_<side>_explain.tga; without it her calm face shows). The line is picked from the card's own numbers (the game: GameClient/GXTooltipSay.h, fork branch tooltip-girl): hardest hitter, toughest, longest reach, no weapon, air only, ground and air, fastest, ground only, or a plain line, with a tail when a crowned unit cannot hit aircraft; each girl has her own words (Commander / General / Boss). A building gets a line only for what its weapon does. Writes TooltipGirl in GXHud.ini (on unless 0); off, the faction girls off, or no girl for the side: no strip. Seen in a loaded save on the hidden desktop (2026-12-27, USA girl, five units). Checks, open: C1 hover a unit's build button: her face and a line under the card; C2 the line fits the unit (the crowned one is called the best); C3 switch off, restart the game: the card without her.


**Tooltip card size** (Game screen, a choice under the switches; asked 2026-12-28: "it is too big on my screen", "can be chosen in field desk so the largest one still can be chosen later"): Large, Tight, Compact or Small, written as `TooltipCardSize = 0` to `3` in GXHud.ini (`card_size` / `set_card_size`; the game: fork branch `tooltip-tight`, GameClient/GXTooltipCard.h `sizeOf`). Large is the first card. Tight is as wide with the same letters and less room: a thinner header with GND / AIR in it, closer rows, the description as one paragraph, a smaller picture of the girl. Compact is also narrower (80%) with the bars in pairs. Small has smaller letters too (66% wide). Without the line the game takes Compact, and so does Field Desk for a line the game cannot read. GND / AIR are pictures alone in every size, as on the unit's button. The choice is locked while Tooltip cards is off. A build from before `tooltip-tight` ignores the line. Seen in a loaded save on the hidden desktop, all four sizes (previews/vanguard-tooltip-tight-3-ingame.png, not in git); not seen by the user. Checks: S1 each size looks as its name says and nothing is cut off; S2 another tooltip (an upgrade, a power) keeps its full width after a card was shown; S3 Large is the card as it was, but for the GND / AIR pictures.

**Build tabs** (Game screen, above Selected units; asked 2026-12-29: "can you change tab building, ground units, flying units into symbol"): Symbols (`BuildTabs = 2` in GXHud.ini, also without the line): a house, a soldier, a tank, a jet, and in gold how many are being made; the name shows under the mouse. Words (`1`): the first look. No Off: the tabs are always there since 2026-12-31. Needs a build with fork branch `spark-tabs`; an older one always shows words.

**Selected units** (Game screen, under Objective list; asked 2026-12-29: "if too many kind we cannot choose the hidden one, maybe we can make it like starcraft"): the box at the bottom right while units of several kinds are selected. Every unit (`PickTypes = 2` in GXHud.ini, also without the line): a small picture for each unit with a health bar, tanks first, then aircraft, then soldiers, up to 36 a page on a 1440p screen, page numbers at the left, the mouse wheel turns them; click keeps that unit, Ctrl+click its kind, Shift+click takes it out, Ctrl+Shift+click its kind out. Each kind (`1`): one picture a kind with its count, with pages from ten kinds on. Off (`0`): the first unit only. Needs a build with fork branch `pick-units`; an older one reads 2 as 1.
**Paths on the rows that take one** (asked 2026-12-28: "can you show the path on option who need path"): Your picture in the emblem box, Her pictures, Font for the whole game (Game screen) and the notes folder (Maps) show the file or folder under the row, the whole path. Field Desk keeps where the emblem picture and the girls' pictures were taken from (settings picture_file, girls_folder; state paths); for ones set before it kept that, the row shows the game's own copy (Textures\GXOwnPicture.tga, the Textures folder). No path while nothing is chosen. Check: P1 choose a picture, a girls folder and a font folder: each row shows the place you picked, and still does after a restart.

**Open folder beside each of those paths** (asked 2027-01-02: "on setting that has folder location add go to location too"): the path line of Your picture in the emblem box, Your picture as USA / China / GLA, Her pictures, Font for the whole game and the notes folder (Maps) ends with an "Open folder" button. The page sends only the row's word (`open_folder("picture" | "picture-usa" | "girls" | "font" | "notes")`); the program looks the path up itself (`Api._shown_folder`), and for a picture it opens the folder the file is in. A place that was moved or deleted since gives "That folder is not there." Check: O1 each of those rows with a path opens the right folder in Explorer.

**Objective list** (Game screen; asked 2026-12-25, preview previews/vanguard-objectives-1.png picked 2026-12-26): a mission tells its objectives, hints and radio messages only as captions that are gone after a few seconds. The game now keeps them for the match in a list on the left: a tab "OBJECTIVES" (shown once the mission has told something, with a yellow dot when something new came in) that opens by a click or Alt+O (GXPlayObjectivesKey in CommandButtonHotKeys.ini) into three parts, Mission, Transmissions and Hints, newest first, each line with the match time it was told, and the side's girl with a line of her own on top (when the girls are on). Read only. The switch writes Objectives in GXHud.ini (on unless 0). Three things the game does not know are worked out, and can be wrong: *kind* comes from the words before the caption's colon (objective/goal, hint/tip, everything else is a transmission); *done* is ticked by a caption that says "complete" (the objective with the same words, else the oldest open one), by a newer main objective (the ones before it), and by winning; *where* is the place the map pointed at (a radar ping or a camera move of a script) at most 8 seconds before the caption or 5 after it: only such a line has its time in blue and can be clicked (the camera goes there and the radar pings). Not shown during a film; not kept in a saved game (a loaded game starts with an empty list); at most 24 lines, radio messages are forgotten first. Needs try-all d9e8150 or newer. In-game checks, all open: O1 a mission's first caption: the tab appears with the yellow dot; O2 click the tab and Alt+O: opens and folds, clicks on it select nothing behind it; O3 the lines are sorted into the right parts; O4 a line with a blue time: click, the camera goes to a place that fits; O5 a second main objective ticks the first; O6 switch off: no tab.

**Full Salvage upgrade** (Game screen; asked 2026-12-26): a new upgrade on the GLA Black Market, every GLA general's and the Salvage general's Scrap Yard. When it is bought, every vehicle of yours that can use salvage crates gets its full salvage level at once (the last weapons and the last armour two crates would give), and so does every such vehicle you build or capture afterwards. Off unless switched on. The switch writes FullSalvageUpgrade in GXHud.ini and copies the button's picture (tools/pictures/gx_full_salvage.png, drawn by Codex) to Textures\GXFullSalvage.tga in the game's settings folder; price and time are the lines FullSalvageCost (4000) and FullSalvageSeconds (60) of the same file, changed by hand for now. The game has no INI way to give a salvage level, so the effect, the upgrade and the button are in our build (Common/GXFullSalvage.h): the button takes the Black Market's first free slot, whatever add-on changed that menu, and its words are in the code because the string file belongs to the mod. The computer never buys it. A saved game with the upgrade loads with the switch off too. For matches against the computer: a LAN or online match would go out of step with a player whose game has no such button. Needs a build with fork branch full-salvage. In-game checks, all open: S1 a GLA Black Market shows the button with its picture, name and price; S2 buy it: a Technical, a Marauder and a Quad Cannon standing around get their full guns at once; S3 one built afterwards comes out with full guns; S4 a vehicle that cannot use salvage (Scud Launcher of the plain GLA, a Radar Van) is unchanged; S5 switch off: no button.

**Her tips** (Game screen, with the faction girls): two pieces of advice and a report. *Money piling up*: when your cash has been at 10,000 or more for a minute she says so in a note, again only after it dropped under that and climbed back, at most every three minutes, and not for a side with no builder and no production building. *Idle builder*: when a dozer or worker has had nothing to do for half a minute (the game's own idea of idle, the one behind its idle-worker button) she says so, with the count when there are several, at most every two minutes; Space goes to the one standing longest. Neither in a match's first two minutes, over a film, after the win or in a replay. *Report*: at a victory she stays twelve seconds and a small card under her bubble shows the match's length, units and buildings lost, enemy units and buildings destroyed (the player's own score sheet). The switch writes Tips in GXGirl.ini; by hand the numbers can be changed there too (TipMoney, TipMoneySeconds, TipIdleSeconds; 0 switches one off). Each girl has two lines of her own for both tips. In-game checks, all open: P1 sit on 10,000+ for a minute after minute two: the MONEY PILING UP note; P2 leave a dozer alone for half a minute: IDLE BUILDER, and Space goes to it; P3 win a skirmish or mission: her report card is readable before the score screen; P4 Her tips off: neither note, the report stays.

**Her place** (Faction girl page; asked 2027-01-02: "the position girl bubble chat sometimes got overlapped by subtitles and i think girl position can be adjusted too", then "the space between map and hud then hud with unit portrait at right can we utilized it?"). Two things. *She keeps off the words*, always, no switch: while spoken mission lines, EVA's words or a typed mission caption would lie on the whole girl, her bubble or her report card, all three slide up and stand just above the words, and back about 0.7 seconds after the words are gone; each part is asked alone, so a short line that passes under her bubble moves nobody. *Her place*, three choices: Above the bar (as before), Right corner (the free corner between the command bar and the unit box) and Left corner (between the minimap and the command bar). In a corner her bubble sits over her head and wraps to the corner's width, her report stands on the bubble; the spoken words end above her there. A bar with no free corner (a narrow screen, another bar) puts her above the bar. The choice writes Place = Bar / Right / Left in GXGirl.ini; without the line she stands above the bar. Her small notes at the top right do not move. Needs a build with fork branch girl-place (which holds girl-clear, the keeping off). In-game checks, all open: P5 Above the bar, a promotion while somebody talks for two rows or more: she stands above the words; P6 Right corner, a promotion: she stands in the corner beside the unit box, bubble over her head, nothing of the bar covered; P7 Right corner, win a match: her report is readable over her; P8 Left corner: the same beside the minimap.

**Her reminders** and **A kind word after a defeat** (Faction girl page; asked 2027-01-02, "are we have enhancement or QoL mod for girls?", then "take decision for me bro"). *Reminders*, notes with her explaining face: promotion points that could buy something, 45 seconds after they came, again only when more come; a power on the side bar that has been ready for 90 seconds, by its name, or several in one note ("5 POWERS ARE READY"), a note of powers at most every three minutes, each again only after it was used (scans, repairs, cash and the like are never told: the strike warnings' own list of harmless powers); a barracks, war factory or airfield with an empty queue for 90 seconds that could start a unit right now (not with every unit at its limit, a full airfield or less than 2,000 in cash), with the count when there are several, each told once until it has built something; Space goes to the one standing longest. Never in a match's first two minutes, over a film, while a strike box shows, or within 45 seconds of another reminder or 20 of a tip; points and factories wait three times as long while her last UNDER ATTACK note is under 25 seconds old (not for good: some matches are one long fight). The switch writes Reminders in GXGirl.ini; the numbers can be changed there by hand (RemindPointsSeconds, RemindPowerSeconds, RemindFactorySeconds, RemindFactoryMoney; 0 seconds switches one off). *After a defeat* the whole girl stays twelve seconds with a kind word and the same report card as at a victory, also when an ally fights on; the notes about everything blowing up are left out then. The switch writes Comfort in GXGirl.ini. Each girl has two lines of her own for all four; Field Desk brings an older lines part of GXGirl.ini up to date when it starts. Needs a build with fork branch girl-reminders. In-game checks, all open: R1 leave a promotion point for a minute: PROMOTION POINT TO SPEND; R2 leave a power ready for a minute and a half: its name IS READY, once; R3 leave a war factory idle with money: FACTORY IDLE, and Space goes to it; R4 lose a match: her card is readable before the score screen; R5 both switches off: nothing of it.

**Rows left out** (2026-12-25, the user's call): the add-on list does not show Chaos Zoom Out (Zoom-out height on the Game screen does it) and Classic Cameos for SW (never installed); their folders stay, and one that is switched on still shows so it can be switched off (`ADDON_HIDDEN`). The Bottom bar cards are the two bar add-ons only: the card for the mod's own bar is gone, and with neither picked the game shows the mod's own bar.

**Mission subtitles** (Game screen): what the voices in a mission say, written at the bottom of the screen in our Vanguard build. The game's text file already holds the words of 902 mission lines (and of the Generals Challenge taunts); the English ones carry a mark that tells the retail game to hide them, and the switch shows them anyway: white on a dark strip above the command bar, up to three lines at once, each for as long as it takes to read. Only speech a map plays through its scripts and that has words in the text file: in udr's Chaos missions that is nearly every line of missions 8 to 12 and almost none of missions 1 to 7 (their voice files have no written words anywhere in the game; 3033 of 6845 speech uses over all mission maps). Screen only, nothing of the match changes. Written as Subtitles in GXHud.ini, read at each match's start; the game's diary says `[GXSUB] subtitles 1`. In-game checks, all open: T1 switch on, China08 Chaos Tank (or any mission 8 to 12): the intro's voice has its words on the screen, in step with the voice; T2 a long line wraps and stays long enough to read; T3 the words do not sit on the command bar, the side bar or the map's own yellow captions; T4 switch off: no words. **EVA's words too** (asked 2026-12-25): a second switch under it, usable only with Mission subtitles on, writes SubtitlesEva in GXHud.ini. EVA's everyday calls then show as well, in every kind of match: 96 of Chaos's 106 EVA sounds have words in the game's text (not the Chaos level-up calls and the soldier voices that stand in for EVA). The same words still on the screen stay longer instead of showing twice. Needs try-all b3ee8eb or newer. Checks: T5 both on, skirmish: "Unit lost" and "Low power" show as text when EVA says them; T6 EVA's switch off: mission lines only.

**Subtitle box** (Game screen, under EVA's words too; asked 2027-01-02: "in-game subtitle need design too box, its only word
now"): the typed mission caption (`InGameUI::militarySubtitle`, bare words until now) and the spoken lines (a plain dark
strip until now) sit on one kind of plate: a dark body with a thin frame, a coloured bar at the left, a corner mark, and a
small tag on top that says who speaks: TRANSMISSION for the typed caption (in the caption's own colour), RADIO for a
mission voice (amber), EVA for the base computer (blue). The caption's plate has its full size from the first letter.
`SubtitleBox = 1 / 0` in `GXHud.ini`, on without the line; off = as before. Needs a game build with the fork branch
`subtitle-box` in it. In-game checks, open: B1 a mission's typed caption sits on its plate and the plate does not cover the
objectives tab; B2 a spoken mission line says RADIO and EVA's line says EVA; B3 switch off: bare words again.

**Skip scenes with Space** (Game screen, under Missions; asked 2026-12-30, idea from Zero Hour Reforged): while a mission
plays a scene with its own units and the black bars, Space runs it to its end at up to 20 times the speed, with voices and
sounds off, and stops where the map gives the controls back. "Space: skip" stands in the corner meanwhile. Every script of
the scene still runs, so nothing of the mission is missing. Not in replays, LAN or online matches; full screen films still end
with Esc. `SceneSkip = 1 / 0` in `GXHud.ini`, on without the line. Needs a game build with the fork branch `scene-skip` in it.

**Automatic saves** (Game screen, under Missions; 2026-12-31): the game saves itself every 3, 5 or 10 minutes of play, in
missions and in skirmishes against the computer. Three files of their own, `AutoSave1.sav` to `AutoSave3.sav`, the oldest is
written over; the player's own saves are never touched. They stand in the game's Load list and on the Saves page as
"Auto-save 45:12, <map>". Not during a scene, with a menu open, after the end, or in replays, LAN or online matches.
`AutoSaveMinutes = 5` in `GXHud.ini`, by hand 0 (off) to 60, 5 without the line. Needs a game build with the fork branch
`auto-save` in it.

**Quick save and quick load** (Game screen, under Automatic saves; asked 2027-01-01): Ctrl+S saves the match at once,
without the menu; Ctrl+L goes back to that save. The first Ctrl+L only asks ("press again"), a second one within 4 seconds
loads. One file of its own, `QuickSave.sav`, shown in the Load list as "Quick save 45:12, <map>"; the player's own saves are
never touched. Saving works in the moments the automatic save may save; going back also works while paused and after a lost
match. Not in replays, LAN or online matches. `QuickSave = 1 / 0` in `GXHud.ini`, on without the line; the keys are
`GXQuickSaveKey` and `GXQuickLoadKey` on the Keys page, and a key a mod already uses keeps it. Needs a game build with the
fork branch `quick-save` in it. In-game checks, open: Q1 Ctrl+S in a mission shows "Quick save" with the time; Q2 Ctrl+L
twice goes back to that moment; Q3 one Ctrl+L alone changes nothing; Q4 the quick save stands in the Load list.

**Guard orders** (Game screen): how your own units guard in our Vanguard build, three choices. *As the mod made it*: the Guard button chases, as always. *Never chase*: the Guard button gives the Guard Close order (the game's guard without pursuit), on every unit, also the many that have no Guard Close button. *Never chase, never move*: as before, and a guarding unit stays on its spot, fires at what its biggest gun reaches from where it stands and lets everything else be (the game's own guard area is 1.8 times the unit's sight, not its gun range). The last one changes game rules, so the game never applies it in a LAN or online match; a unit that must touch its target is left out. Written as GuardNoChase and GuardHoldGround in GXHud.ini, read when the game starts. Apart from the row, Ctrl+G (GXGuardCloseKey in CommandButtonHotKeys.ini) arms Guard Close for any selection that can guard. In-game checks, all open: K1 Ctrl+G then a click on a unit without the button: it guards and does not chase; K2 Never chase: the plain Guard button behaves the same; K3 Never chase, never move: an artillery unit on guard fires at an enemy inside its gun range and outside its sight, and a tank on guard does not drive to an enemy it sees but cannot reach; K4 back on As the mod made it: Guard chases again.

**Escorts keep up** (Game screen; asked 2026-12-30, idea from Zero Hour Unbound): units you order to guard a moving unit
drive beside it, at its speed, and still stop for an enemy in their guard area. Off: they drive to where it was, stop, and
set off again, as the game always did. `GuardEscort = 1 / 0` in `GXHud.ini`, on without the line. Your units only; not for
jets, not for guards of a building, not in LAN or online matches. Units set to never move (Guard orders) still go along
with a unit that drives away, as they did before. Needs a game build with the fork branch `escort-guard` in it.

**Online play** (Game screen, The whole game; asked 2026-12-31, "our own exe without the original owner"): off without the line.
Off: the game asks Vanguard's servers for nothing (sign-in, relay, relay list, Discord status) and the Online button on the main
menu is grey; a match in the local network should still work (not tried). `OnlinePlay = 1` in `GXHud.ini`: as Vanguard has it. Needs a game build
with the fork branch `comrade-and-conquest` in it (that build is also called Comrade and Conquest in its menu line, window and
file details). The button "Vanguard's launcher" shows only while that launcher is installed. The files the game keeps beside its
exe and the patch archives the mod folder is built against come from our own copy, `C:\dev\comrade-base`.

**The last settings of Vanguard's launcher** (asked 2026-12-31, so that launcher is not needed any more). Game screen, Camera:
*Closest zoom* (`MinCameraHeight`, 50 to 200, 100 is normal) and *Ground drawn farther* (`TerrainDrawDistanceScale`, 100% to
200%, 105% is normal; costs FPS), both in `Options.ini`, which wins over `SagePatch.ini`. Controls: *Zoom-out limit while
scrolling* (`EnforceMaxCameraHeight`). Sound: *Battle in the main menu* (`ShellMapSoundVolumeScale`). Those two exist only in
`SagePatch.ini`, where one line of the GameData block is changed. That file's `KeyboardScrollSpeedFactor` does nothing: the game
puts `ScrollFactor` of `Options.ini` over it, and that is the row *Scroll speed*.

**Lines on the map** (Game screen, under Aim circles; asked 2027-01-01, the builder's line seen in Zero Hour Reforged):
*Builder lines* (`BuilderLines = 1 / 0`): dashes in your colour from each of your builders to the site it is on its way to,
gone when it builds. *Aircraft lines* (`AirLines`, 0 off, 1 the selected ones and the one under the mouse, 2 all in sight): a
line straight down to the ground with a mark there. *Aircraft mark* (`AirLineLook`, 0 ring, 1 scope, 2 brackets, 3 arrow; 3 without
the line; the arrow points where it is heading). *Order lines* (`OrderLines = 1 / 0`): dashes along the ground from your
selected units to where they go; green move, orange attack-move, red attack, gold guard, blue get in, dock or repair. All in
`GXHud.ini`, on without their line (aircraft: 1). Display only. Need a game build with the fork branch `unit-lines` in it.

**Remove a rally point** (Game screen, under Capture bar; asked 2027-01-01): retail can only move a rally point. Select a
building that has one and give the rally point click on its own flag (within 14 map units, less than a tank's length): the
point is gone and new units stop at the door again. A click beside the flag moves it as always. The line "Rally point
removed: <building>" confirms it. `RallyRemove = 1 / 0` in `GXHud.ini`, on without the line. Not in LAN or online matches.
Needs a game build with the fork branch `rally-remove` in it. In-game checks, open: Y1 the flag goes after the click; Y2 the
next unit stops at the door; Y3 a new rally point can be set afterwards.

**Capture bar** (Game screen; asked 2026-12-31, idea from Zero Hour Reforged): a building that is being captured shows a bar
with the time left, like the one on a building that is being put up, filled with the capturer's colour. For your captures and
for captures of your buildings; there the edge blinks red. `CaptureBar = 1 / 0` in `GXHud.ini`, on without the line. Needs a
game build with the fork branch `capture-bar` in it. **Wrecks stay** (Battle effects, same day and source): Off, 50, 150 or
300 burnt out vehicles and aircraft stay for the match, then the oldest sinks. `WrecksStay = 150`, by hand 0 to 500; not in
LAN or online matches. Needs the fork branch `wrecks-stay`.

**Groups all fire** (Game screen; asked 2026-12-30, idea from Zero Hour Unbound): each vehicle you send to attack finds its
own free spot in range, at the outer edge of it, so the back of a big group fires too. A target that drives is chased as before. Off: it stops behind the front row,
as the game always did. `GroupsAllFire = 1 / 0` in `GXHud.ini`, on without the line. Your vehicles only (infantry already
fires from the back), not in LAN or online matches. Needs a game build with the fork branch `all-fire` in it.

**Fair eyes** (Game screen; asked 2027-01-01): enemy units pick only targets that their own side can see, as your units do.
Without it the game asks the fog only for people, so the computer's idle units, turrets, attack-moves and guards take
targets they cannot see. A unit may still go after whoever hit it in the last ten seconds. A mission's own orders (attack
this, hunt) are not touched. `FairEyes = 1 / 0` in `GXHud.ini`, OFF without the line. Only for computer players at war with
you, not in LAN or online matches. Needs a game build with the fork branch `fair-eyes` in it. In-game check, open: a
mission's defenders are not too passive.

**Rebuild what I lost** (Game screen; asked 2027-01-01): a building you lose leaves a see-through picture of itself with its
price. Ctrl+R sends free builders to put everything back: power first when it is low, then command centers, then defences; Ctrl+R again
stops. Right click a price to forget that one. Nothing is sent where an enemy stands or where it was just lost.
`RebuildLost = 1 / 0` in `GXHud.ini`, on without the line; the key is `GXRebuildKey` on the Keys page. Not in LAN or online
matches; the list is forgotten when a save is loaded. Needs a game build with the fork branch `rebuild-lost` in it.

**Orders in a row** (Missions and orders; asked 2027-01-01, from a Reddit wish list): an order given with Shift held waits until the
units are done with the one before: move, attack move, attack, force attack, guard, go in, repair, heal, supplies, a dozer's
repairs and half built sites, up to 12 for each unit. A group goes on together; on a plain move the ones that are stuck are
waited for 5 seconds. A guard has no end: in the middle of a list the
units go to its spot and then on. Jets land and reload between two targets. Number 1 is what the units do now. The Attack Move
and Guard keys work with Shift held. An order whose target is gone is
left out. An order without Shift, or Stop, ends the list. Numbers and lines on the ground show the list of what is selected.
Shift + right click on your own transport or depot works with the alternate mouse only: with the classic mouse that click adds
to the selection. `OrderQueue = 1 / 0` in `GXHud.ini`, on without the line. Not kept in a save. Not in LAN or online matches.
Needs a game build with the fork branch `order-queue` in it.

**Build more with Shift** (Missions and orders; asked 2027-01-01): hold Shift while placing a building to place several; each is paid
when it is placed and the same builder puts them up in that order; letting go of Shift ends the placing. On a unit's build
button (and its key) Shift queues 5 and Ctrl fills the queue (the game asks for 20, a factory's queue holds 9), as far as the
money goes; a right click with the same keys takes them back out. An order you
give that builder by hand ends its list; the sites stay, paid. Both are two of Vanguard's Pro Rules, which only the
Skirmish and lobby screens have; this row brings them to missions and the Challenge too, without the other rules.
`ShiftBuild = 1 / 0` in `GXHud.ini`, on without the line. It is not kept in a save. Not in LAN or online matches. Needs a game
build with the fork branch `shift-orders` in it.

**One rally point for all** (Missions and orders; asked 2027-01-02): hold Shift while you set a factory's rally point, with the
order click on the ground or with the Set Rally Point button, and every building of yours that trains soldiers, tanks or
aircraft gets it: barracks, war factories and airfields, also bunkers, airpads and propaganda centers. One line on the screen
says for how many; a factory that has no way there keeps its old point. Supply centers, command centers and other buildings
are left alone, and with one of those selected Shift changes nothing. Without Shift: only the selected factory, as before.
`RallyAll = 1 / 0` in `GXHud.ini`, on without the line. Not in LAN or online matches. Needs a game build with the fork branch
`rally-all` in it. User checks, all open: (1) Shift: new units of every building that trains soldiers, tanks or aircraft go
to the one spot, also from a bunker, an airpad or a propaganda center; (2) without Shift only the selected factory's point
moves; (3) a supply center keeps its own point, its trucks do not drive to the front.
**Rally into bunkers** (asked 2027-01-02, idea from Reforged): a factory's rally point on a bunker, a garrison, a tunnel or a
parked transport sends its new units in. The click
needs the Alternate Mouse (orders on the right button): with the classic mouse that click selects the building, and Chaos has no
Rally Point button. `RallyInside = 1 / 0` in `GXHud.ini`, on without the line. Not in LAN or online matches.
Needs a game build with the fork branch `rally-inside` in it.

**Repeat production** (Game screen; asked 2027-01-01): Alt + click on a unit's build button, on the bar or in the build
tabs, and its factory keeps making that unit: whenever none of it is left in the queue, one more is ordered at the usual
price and time. A green frame and the word REPEAT mark the button. Alt + click again, or taking the unit out of the queue,
stops it; with no money, a full queue or full parking places it waits. `RepeatBuild = 1 / 0` in `GXHud.ini`, on without the
line. Not in LAN or online matches; forgotten when a save is loaded. Needs a game build with the fork branch `repeat-build`
in it. In-game checks, open: R1 a War Factory keeps making a tank while money lasts; R2 it waits at $0 and goes on when
money comes; R3 Alt + click again stops it and the unit in the making still comes out; R4 the same from a build tab.

**Low supply warning** (Game screen, under Full Salvage upgrade; asked 2027-01-01): retail only speaks when a supply truck
finds its pile empty. Every two seconds the game looks at the supply piles within 450 map units of your own supply centres
and says once, with a radar ping on the pile, when one has $3,000 or less left, and once more when it has run out. The
first look in a match or after a load is silent. It only reads the match, so nothing in it changes, and it also runs in LAN
and online matches. `SupplyWarn = 1 / 0` in `GXHud.ini`, on without the line. Needs a game build with the fork branch
`supply-warn` in it. In-game checks, open: W1 the line comes when a pile you harvest gets low; W2 the second line when it
is empty; W3 no line for a pile far from your supply centres.

**News feed** (Game screen, under Capture bar; asked 2027-01-02, the user picked look C of `previews\vanguard-news-feed-mock-1.png`
and kept the girl's cards): every line the game tells the player (they all pass `InGameUI::addMessageText`) becomes a slim
row at the left under the objectives tab: a kind by its words (danger red, warning amber, good news green, news blue, a
coloured line is chat), a headline when the line has one ("Rally point removed: War Factory"), a count when it repeats. A
radar ping of the same moment gives the row its place: a click moves the camera there, and the newest such row says SPACE
(the game's own key for the last alert). The newest danger is a banner at the top centre. The NEWS tab opens the last 16
lines with their match time. Lines the girl tells with a card of her own (low power, no money) are left to her.
`NewsFeed = 1 / 0` in `GXHud.ini`, on without the line; off = the plain white lines. Needs a game build with the fork
branch `news-feed` in it. In-game checks, open: N1 an attack on your base shows the red banner, and a click on it goes
there; N2 chat and mission lines still arrive; N3 the NEWS tab lists what you missed.

**Unit stances** (Game screen, under Capture bar; asked 2027-01-02, the last of the comfort list): with own units that can
fight selected, a chip of three parts stands over the right end of the economy row. FREE FIRE is the game as it was. STAND
GROUND: the unit shoots what comes in reach but is left out when friends run after an attacker (the game's retaliation).
HOLD FIRE: it takes no target by itself, and lets go of the one it has; an attack the player orders still goes. The lit
part is the selection's stance; a mixed selection has its stances underlined. A click sends the order `MSG_GX_STANCE`, so a
replay plays it again. Missions, challenge and skirmish only. Not saved: a loaded game starts with every unit on free
fire. No key yet (the key file is changed by several waiting branches). `UnitStances = 1 / 0` in `GXHud.ini`, on without
the line; off = no chip. Needs a game build with the fork branch `unit-stances` in it. In-game checks, open: S1 units on
HOLD FIRE let an enemy pass, and shoot again on FREE FIRE; S2 units on STAND GROUND stay when a neighbour is shot; S3 the
chip does not sit on the build tabs.

**Promotion speed** (Game screen; asked 2026-12-30, same source): your kills and special abilities give 50, 100, 150, 200,
300 or 500 percent of the general's points. `PromotionSpeed = 100` in `GXHud.ini`; by hand any number from 50 to 500. The
computer's points, points a mission gives, the highest rank a mission allows, and LAN or online matches stay as they were.
Needs a game build with the fork branch `promotion-speed` in it.

**Favourite maps have no row** (user, 2026-12-31): the star in the game's map lists is always there. The stars are kept in
`FavouriteMaps.txt` beside `GXHud.ini`. Build a36c236 still needs its line `FavouriteMaps = 1` there; later builds do not.

**Simulation steps** (Game screen): 60 a second (our build's usual, smoother) or 30 (the original game's, lighter
in big fights). It is a compile-time setting, so the choice is between two exes of one commit: `stage.ps1 -Build
<60 build> -Build30 <30 build>` keeps both in `<run>\steps\60` and `\30` (each with its `BUILD.txt`; the 30 one
carries a `steps  : 30` line) and the row copies the picked exe and its `BUILD.txt` over the game's own, hash
checked, only while the game is closed. The exe keeps its name. A build staged without `-Build30` shows one
choice. A save made at 60 loads at 30 (vgd-mod-meetings' test); a 60 and a 30 game refuse each other online.

Game screen has three switches and one row for the faction girls (our build, branch `faction-girls`; design in
`docs/superpowers/specs/2026-12-25-vanguard-faction-girls-design.md`).

- **Faction girls**: on or off. Off leaves the strike box exactly as it was.
- **Good news too**: off keeps the warnings and drops buildings ready, upgrades, rank, own superweapon, the greeting.
- **Her own voice**: on writes each girl's own lines (`tools/chaos_desk_voices.py`: two for each of the 14 moments,
  as `Line.<Moment>.<side> = ...`) between two marked comment lines of `GXGirl.ini`; off takes that part out again
  and all three share the game's built-in lines. Lines you wrote yourself outside the marks stay. The game reads
  8191 bytes of the file, so the switch refuses a file that would grow past 8000.
- **Her pictures, Choose folder**: takes every file named `<side>_<face>.png` from the folder (`usa`, `china`, `gla`;
  `calm`, `happy`, `worried`, `panic`, `angry`), fits each into a 512 x 512 see-through square and writes it as
  `Textures\GXGirl_<side>_<face>.tga` in the game's own folder. Other files are left out and named in the row.
  A missing face falls back to the nearest one the side has; with no picture the cards show without a face.

The switches are lines in `GXGirl.ini` (`Girls`, `GoodNews`), the file that also holds her own lines
(`Line.<Moment> = ...`, UTF-8), which the switches never touch. Nothing changes while the game runs.

### Faction girls: in-game checks (staged 2026-12-25, try-all b1e1112, exe 59BDBB18; load checks OK)

Play as a USA general (only USA has stand-in pictures), both switches on. None seen in game yet.

- G1 fresh skirmish: about 3 s in, the whole girl with a speech bubble near the bottom right, about 5 s.
- G2 a dozer finishes a building: a note at the right edge, her face, green headline, her line.
- G3 attacked, low power or no money: an amber or red note there; never more than 3 notes.
- G4 enemy superweapon warning: the strike box with her face at the left and her line between the two rows.
- G5 Faction girls off: no notes, no girl, the strike box as it was.

The flight recorder writes a `girl.card` line for every card (kind, moment, whose girl) into the game diary.

## One window, Saves page, bottom-bar picker (2026-12-25)

User picked three next steps ("3,4,5 bro", then "yes bro go build bro"). Built in the field-desk-app chat on branch
`field-desk-next`, merged by the builder chat.

**One window at a time.** `app.first_copy()` runs before the window is made: a named Windows mark
(`Local\FieldDesk.OneWindow`) says whether a Field Desk is already open. If so the second start ends, after bringing
the open window to the front. A window hidden because the game runs stays hidden (it returns by itself); a window
hidden with no game running is shown, which also covers the case where the watcher never saw the game end. Any
failure lets the second copy open: a second window is better than none. Fixed 2026-12-25: two starts in the same
second both opened (seen for real, two chats restarted it at once), because the second found the mark but no window
yet; it now waits up to ten seconds for the first one's window.

**Saves page (read only).** Top bar -> Saves. `cd.saves_page(user_dir)` lists `<user data>\Save\*.sav`, newest
first, with what the game wrote in each file's first block (`cd.read_save`: the name typed when saving, the map, the
time; "between missions" for a mission save). Only the first 2 KB of a file are read, once per file. A file that
cannot be read is listed under its file name with "could not be read". A search box, the count, and "Open saves
folder" (`open_folder("saves")`). No load and no delete: loading stays in the game's own Load menu. The old
GenLauncher saves folder is not shown.

**Bottom-bar picker.** The "Bottom bar" group of the add-on list is three cards instead of two switches: Chaos's own
bar (= no bar add-on), Ctrl Bar Pro, Chaos Vanguard Bar; the picked one is marked. It is the same pick-one rule as
before (`cd.BARS`, `toggle_addon`), so Build is needed afterwards as for any add-on. Page only: table `PICKERS` in
`ui/app.js`. It changes no key: F10 (hide the game's bar) and F11 (hide the readouts) work with every choice.

**Mod column on Saves (user, 2026-12-25: "add which mod from it save as column").** A save does not say which mod
it was made with (checked: no mod path in the file, and mod unit names appear only in some saves). So Field Desk
notes every Play (`cd.note_play` -> `plays.json` beside the settings: time and mod, the last 500). A save made after
a noted Play, within a day of it, shows that mod for sure. An older save shows a guess from a word in its name or map
("chaos" -> Shockwave Chaos, "contra" -> Contra X) with "probably" under it, or "not known". A game started from
Vanguard's own launcher is not noted, so a save from such a session can show the mod of the Play before it.

Checked with sample data in a browser (Saves page, the cards) and the real Save folder through `cd.saves_page` (53
saves, all read). Not yet seen by the user in the real window.

User checks: (1) with Field Desk open, click the desktop shortcut: no second window, the open one comes forward;
(2) Saves lists your saves with their real names, newest first, and "laser" in the box filters them; (3) Add-ons ->
Bottom bar shows three cards, picking another one asks for Build; (4) F10 and F11 still work in game.

## Maps page (2026-12-25)

User: "CONTINUE next task bro" after 3/4/5; the Maps page was the one left that I had recommended. Built in the
field-desk-app chat on branch `field-desk-maps`. Read only.

- Top bar -> Maps. `cd.maps_page(user_dir, saves)` files every folder of `<user data>\Maps` (`cd.map_row`): a Chaos
  campaign map ("China01 Chaos Tank", "USA 07 Chaos Laser - Unlocked") goes to its set ("China: Tank"), with its
  mission number and what was changed as a tag; a folder with "mission" in its name or a "[Coop]" one goes to "Other
  missions"; the rest to "Skirmish and other maps". "General", the "Artility" spelling and "Ver2" are tidied out of
  the set's name.
- Each row: mission, tag, how many saves the map has and the date of the last one (matched by map name against the
  Saves page's rows), and a folder button (`Api.open_map(name)`, plain folder names of Maps only).
- Buttons All / China / USA / GLA / Other missions / Skirmish and other, and a search box; the count says how many
  show.
- The dated `Maps_backup_*` folders are not shown: they sit beside Maps, not in it.
- My calls: no map pictures yet (201 folders; they would want the lazy loading the add-on pictures skipped); no
  "play this map" (the game has no way in from outside that I know of).
- Checked with sample data in a browser and the real folder through `cd.maps_page`. Not yet seen by the user.

User checks: (1) Maps shows your sets, twelve rows each; (2) "tank 07" in the box leaves the China Tank mission 07
rows; (3) the folder button opens that map's folder; (4) a map you have saves on shows their number and date.

## Batch of 2026-12-25: Sound, Controls, map pictures, Screenshots page

User: "lets build on the next task, build all and test by me at the last of all task". Built in the field-desk-app
chat on branch `field-desk-batch`; my picks, no design round.

- **Settings, Sound** (`cd.option_settings` / `cd.set_option`, `Api.set_option`): sliders for MusicVolume, SFXVolume
  ("Sound effects"), SFX3DVolume ("Battle sounds"), VoiceVolume, MoneyTransactionVolume in the game's own
  Options.ini. Written when the slider is let go; an absent key shows "Game's own". Refused while the game runs,
  like every other settings row.
- **Settings, Controls**: Mouse (UseAlternateMouse, UseRightMouseScrollWithAlternateMouse, UseDoubleClickAttackMove,
  cursor capture in a match = the two `CursorCaptureEnabledIn...Game` keys), Scrolling (ScrollFactor 5 to 200, edge
  scroll = both `ScreenEdgeScrollEnabledIn...App` keys, DrawScrollAnchor, MoveScrollAnchor), Units (Retaliation), On
  screen (RenderFpsFontSize, SystemTimeFontSize, GameTimeFontSize as Off / Small / Medium / Large / Very large = 0,
  5, 8, 12, 16; ShowMoneyPerMinute), Files (JpegQuality 50 to 95, ArchiveReplays). Keys and defaults read in
  OptionPreferences.cpp and GlobalData.cpp; the words for the anchor rows and "size 0 = off" are my reading, not
  seen in game.
- **Maps page pictures** (`cd.map_picture`, `Api.map_picture`): each row shows the map's own small picture (the .tga
  beside the .map, else the game's MapPreviews cache), asked only when the row scrolls into view and kept as a JPEG
  in the picture cache. A click shows it larger. Real folder: 193 of 201 maps have one (the 8 UNITEDFACTIONS maps
  have none), 0.6 s for all the first time.
- **Screenshots page** (`cd.shots_page`, `cd.shot_picture`, `Api.shot_picture`, `Api.open_shot`,
  `open_folder("shots")`): the game's Screenshots folder as tiles by day, newest first, with time and size; a
  click shows a large one (1920 wide) with "Open the file"; small tiles are 420 wide, made on first sight (about
  0.1 s each) and cached. Read only: nothing is deleted from here.
- Checked with sample data in a browser and the real folders through the `cd` functions. Not yet seen by the user.

User checks: (1) Settings has Sound and Controls; the rows show what the game has now (music 70, right-click orders
on, FPS counter Small); (2) move Music to 40, start a match: quieter music; put it back; (3) Maps rows show small
map pictures, a click shows one larger; (4) Screenshots shows your pictures by day; a click opens one large, "Open
the file" opens it in the PC's viewer; (5) with the game running a Sound change says to close the game first.

Review of the batch (a fresh reviewer, 2026-12-25) and what was fixed: every settings write now goes through one
lock, and a row with two keys is written in one go (six rows written at once used to lose some and raise "could not
write"); a pair reads each key with the game's own default (edge scroll: window off, fullscreen on); a picture that
could not be read answers None, so the page asks again (three tries) instead of keeping a grey box; each picture is
made in a temp file of its own; a slider keeps the keyboard focus and is not rebuilt while it is held; a map picture
clicked before it loaded now fills in; no game folder means no Maps or Screenshots page. Left as is: nothing ever
clears the picture cache (it grows slowly).

## Replays page and cache tidy (2026-12-25)

User: "next task bro" with my list used up; my pick. Built in the field-desk-app chat on branch `field-desk-replays`.

- Top bar -> Replays. `cd.replays_page(user_dir, map_names)` lists every `.rep` in `Replays` (the last match, which
  the game overwrites; tagged "Last match") and `ArchivedReplays` (the dated copies), newest first: when it was
  played, the map (with its real folder name's capitals), who it was against ("2 Hard, 1 Brutal computers",
  "1 other player"), how long it ran (end time minus start time in the file's head), its size.
- `cd.read_replay` reads the times at bytes 6 and 10 and finds the match's set-up line by its own words
  ("M=..;..;S=..;"), so every header kind (GENREP, GENR12, GENR14, our build's GENS34) reads the same. A map name
  comes percent-coded ("%5Bcoop%5D") and is decoded.
- "Open replays folder" opens ArchivedReplays. Read only; watching is done from the game's Replay menu.
- Real folder: 8 replays, all read.
- Cache tidy: `cd.prune_pictures` runs when Field Desk starts and removes the map and screenshot pictures our cache
  made more than 45 days ago (they are made again when wanted) and stale temp files. Add-on pictures stay.
- Also fixed here: the picture cache could still answer "not readable" when two askers met on one picture (a test
  failed about one run in four after the batch); one picture is made at a time now, 25 runs clean.

User checks: (1) Replays lists your matches with map, opponents and length; (2) the newest one in Replays is tagged
"Last match"; (3) "Open replays folder" opens the folder.

## Mission notes on the Maps page (2026-12-25)

User: "next task bro"; my pick. Built in the field-desk-app chat on branch `field-desk-guides`.

- The user keeps scout reports and guides as .md notes: one folder per campaign set ("China Chaos Tank"), one note
  per mission ("China02 - Scout Report.md", "China 02 Artillery - Scout Report.md", "USA11 Laser - Trip Wires and
  Guide.md"). Maps -> "Choose notes folder" picks the folder that holds those set folders (settings `guides_dir`).
  Nothing is hard-coded: the notes live beside private notes, so the user points at the folder, and Field Desk reads
  only the names in it (`cd.map_guides`), never a note's text.
- A map with a note gets a book button (`Api.open_guide`): amber for its own note; grey when the note was written for
  the set the map was copied from (`cd.GUIDE_BASE`: China play-as sets -> Tank, GLA -> Stealth, USA -> Laser; the
  Artillery campaign never borrows). That table is my reading of where the play-as sets came from.
- The note opens in Obsidian when the PC knows `obsidian://` links (`cd.has_obsidian`, `cd.guide_link`), else with
  whatever opens .md files.
- Matching checked against the real note names (as test data); the real folder itself was not read by me. Not yet
  seen by the user.

User checks: (1) Maps -> Choose notes folder -> pick the Generals notes folder: the line says how many notes were
found; (2) China Tank missions show an amber book, China Nuke the grey one; (3) a click opens the right note.

## Screenshots: move one to the Recycle Bin (2026-12-25)

User: "next task" (my pick; the Screenshots folder holds 423 MB). Built on branch `field-desk-bin`.

- The large view of a screenshot has "Move to Recycle Bin". The first click only changes the button to "Click again
  to move it"; the second moves the file (`cd.recycle`: SHFileOperationW with FOF_ALLOWUNDO, no Windows dialog) and
  closes the view. Windows keeps the file in the bin until the bin is emptied. The view opens with the Close button
  in focus, so Enter never starts a removal.
- `cd.remove_shot` / `Api.remove_shot(name)` take a plain file name of Screenshots only (the same check as
  `open_shot`). This is the one thing in Field Desk that removes a user's file; nothing else on these pages does.
- Tried for real on a scratch file only (it landed in the Recycle Bin); never on a real screenshot.

User checks: (1) open a screenshot you do not want, press Move to Recycle Bin twice: it leaves the page; (2) it is in
the Windows Recycle Bin and can be restored from there.

Later the same day (from vanguard-mod-manager's read): on a drive without a Recycle Bin (a network share, some
removable drives) Windows would have removed the file for good. `cd.has_bin` now asks Windows first
(SHQueryRecycleBinW on the drive) and `cd.recycle` refuses with "That folder has no Recycle Bin, so the picture
stays"; FOF_WANTNUKEWARNING is set as well, so Windows asks before any removal for good.

## Mission ticks, backup, several screenshots at once (2026-12-25)

User: "your pick bro go build bro" on my ideas 1, 2 and 3. Built on branch `field-desk-progress`.

- **Mission ticks** (Maps): each row has a round tick button; ticked = green check, and the set's head says "10 of
  12 done". The ticks are the user's own (`done.json` beside our settings: `cd.load_done` / `cd.set_done`,
  `Api.set_map_done`): the game keeps no record of a win for a mission started from its Skirmish menu that I know of.
  Nothing in the Maps folder is touched.
- **Backup** (Saves, under the list): "Back up saves and settings" copies the Save folder and every .ini file of the
  game's user folder into `<Documents>\GeneralsX\Field Desk backups\<date time>` (`cd.backup_user`, `Api.backup`).
  Nothing is changed or removed, and an older backup is never written over. The line beside it says what the last
  backup was; "Open backups folder" opens the folder. Restoring is by hand (copy the files back with the game
  closed); there is no restore button.
- **Pick several** (Screenshots): "Pick several" turns clicks on the tiles into picks; the bar says how many and how
  large, and "Move to Recycle Bin" (two clicks, like the single one) moves them all (`cd.remove_shots`,
  `Api.remove_shots`). If some could not be moved the message says how many went and how many stayed.
- Checked with sample data in a browser; the backup and the ticks only on test folders. Not yet seen by the user.

User checks: (1) tick a mission you have beaten: green check, the set's head counts it, still there after a restart
of Field Desk; (2) Saves -> Back up saves and settings: the line names the new folder, Open backups folder shows it
with Save and the .ini files inside; (3) Screenshots -> Pick several, click a few, Move to Recycle Bin twice: they
leave the page and are in the Windows Recycle Bin.

## Play time, Disk space, links to a map (2026-12-25)

User: "continue next task until completed bro" = the three ideas left on my list. Built on branch `field-desk-more`.

- **Play time** (Library, under the mod's facts): "Played 6 h 13 min in the last 7 days, 41 h 15 min in all (31
  sessions)". Each Play was already noted in `plays.json`; now the end of the game is noted too
  (`cd.note_play_end`, called when the hidden window comes back), and `cd.play_time` adds the sessions up per mod
  (state key "played"). Only sessions whose end Field Desk saw are counted: none from before this day, none started
  from Vanguard's own launcher, none where Field Desk was closed while the game ran. A session counts for 24 h at
  most. The line is hidden until a mod has one timed session.
- **Disk space** (Settings, last section): Screenshots, Maps, Saved games, Replays (both folders), Backups, the
  game diary and logs, our picture cache; a bar, the size, the file count and "Open folder" each, largest first,
  and a total (`cd.storage`, `Api.storage`: asked for when the section opens, not part of every state). Read only.
  On this PC the count takes well under a second.
- **Links to a map**: on Saves the map name under a save, and on Replays the map name, are underlined when that map
  is in the Maps folder; a click opens the Maps page with that row marked and in view (`mapFolder`, `goMap`,
  `mapLink` in app.js; page only, no new Api method).
- Checked with sample data in a browser; `cd.storage` on the real folders. Not yet seen by the user.

User checks: (1) press Play, play a little, quit: the Library line under the mod's name shows the time played;
(2) Settings -> Disk space: seven rows, Screenshots the largest (about 460 MB on 2026-12-25), Open folder opens the right folder; (3) Saves:
click an underlined map name -> the Maps page shows that mission marked; the same from Replays.

User, 2026-12-25, after trying the window with the ticks, backup, several screenshots, play time, Disk space and
map links in it: "i have check bro very good" (said in general, not row by row). Merged into main and pushed the same day (6b836ee).

Review (a fresh reviewer read 08eea96..e3e7513; nothing could lose saves, settings or screenshots, and no name from
the page escapes its folder). Its six findings, all fixed with tests:
1. A backup that failed half-way left a dated folder that read as "Last backup". Now it is copied as
   `<date time>.part` and renamed when whole; on a failed copy the .part folder is removed and the message says no
   backup was made. `cd.backups` does not count a .part folder.
2. "Move to Recycle Bin" for several pictures cleared the picks before the answer, so a refusal left a stale bar.
   The picks now stay until the pictures are really gone.
3. / 4. `plays.json` and `done.json`: a damaged record is left out by itself (NaN, a missing key, an end before the
   start); a file that cannot be read at all is kept as `<name>.bad` before a new one is written, never written over.
5. The swap of a note file is tried again (5 times, 50 ms apart) when a reader holds it for a moment.
6. A game that never came up no longer counts as a session (`wait_for_game_over` now returns whether it saw the
   game). Known and left: `plays.json` keeps the last 500 Plays, so "in all" covers those.

## First person page (2026-12-27)

Asked: "i want it setting sync too in field desk app". Settings has an eighth section, **First person**: the rows of the
game's own page (Options > First Person), with the same names, texts, limits and grey rows, and a Defaults button. Look:
`previews/field-desk-first-person.png` (sample data).

- Both sides read and write the same lines of `GXHud.ini`, so there is nothing to copy over. Field Desk writes only while the
  game is closed; what is changed in the game shows here when the window comes back, gets the focus, or the section is opened.
- `FIRST_PERSON` in `tools/chaos_desk.py` is the one table. A test compares it with the game's `GXFirstPersonRule.h` in the fork's
  worktrees (the one with the most rows), and is skipped on a PC without the fork.
- Only the rows whose key is in the staged game file are shown (`first_person_keys`): `all-in-one-girl` has 16, a build with
  `drive-tanks` 19. A game without the page: "This build of the game has no first person view."
- A value is read as the game reads it: no line or no number = the game's own, else kept inside the limits.

Checked: the 262 launcher tests; the page by clicks with sample data in a browser; and in the running game on the hidden desktop:
five values written by Field Desk stood on the game's page, two boxes changed there and accepted were read back, every
other line of the file was still there. Not seen yet in the real Field Desk window.

User checks: (1) Settings > First person: every row there; (2) change Mouse speed, start the game, Options > FIRST PERSON shows it;
(3) change a box there, ACCEPT, quit: Field Desk shows it.

## Battle effects page (2026-12-26)

Asked: "can each feature that cost fps got radio button on our field desk?" Settings has a seventh section, **Battle
effects**: one row for each look of the fork branches `battlefield-looks` and `battlefield-looks-2`, in four parts (Blasts,
Wrecks and bodies, Wind and ground, Fog and weather), and "All of them": as the game has them, or all off. Rows with more than
off and on are a line of buttons: Camera shake, Round fog edge, Rain. All of them write GXHud.ini, never while the game runs.

- `BATTLE_LOOKS` in `tools/chaos_desk.py` is the one table (part, key, the game's own value, choices, icon, name, note, cost).
  A new effect is a new line there; the page needs no change. Its values must stay in step with the game's
  (`GXBattlefieldLooks.h` in the fork). `ui/sample.js` holds a copy for looking at the page in a browser.
- "All off" leaves the camera shake alone: it costs nothing.
- Blowing sand and snow is locked while Wind is off, because the game needs the wind for it.
- Not on the page: `BusierEnemyAI` (it changes the match, not the look), `WindStrength`, `BattleScarsSeconds`, `BattleScarsMax`.
- The cost is in words, not percent. The same scene ran at 103 to 134 FPS from run to run, and lower while other work ran on
  the PC. What the runs agreed on: Better snow costs the most (snow maps only), then Turrets fly off and Wind; the rest is
  small; all of them together about a fifth of the frame rate in a staged big fight.
- **Skidding planes** (`PlaneSkid`, fork branch `plane-skid`, 2026-12-31): on without its line, as its neighbours. An older game
  build does not know the line. The rules are in `GXPlaneSkid.h` in the fork.
- **Big 3D explosions** (`BigBlasts`, fork branch `big-blasts`, 2027-01-01): OFF without its line, and "All of them" leaves it
  off, as the 3D toxin fog. Fuel air bombs and the MOAB; Native renderer only, on another one the classic blasts stay.
  No cost in words: with the battle frozen it ran as fast as the old fire or faster (374 against 366 FPS, 340 against 254).
- **Big 3D nukes** (`BigNukes`, fork branch `big-nukes`, 2027-01-02): OFF without its line, "All of them" leaves it off. The
  Nuclear Missile (also the mega and the cobalt one); Native renderer only. Nuke Cannons and nuclear deaths have their own row, the next one.
  The radiation hurts as before, but its orange haze is faint until the smoke clears (12 to 17 s after the blast).
  With the battle frozen 3.7 s after the blast: 359 FPS against 293 with the old look.
- **Small 3D nukes** (`SmallNukes`, fork branch `small-nukes`, 2027-01-02): OFF without its line, "All of them" leaves it off. Five
  sizes: nuclear tanks that die, nuclear carpet bombs and the Rad Cannon; the Nuke Cannon, the nuclear MiG and a dying
  reactor; the nuclear general's own cannon and Helix; the nuclear bomb truck; a dying missile silo. Native renderer only. The neutron shell keeps its look.
  The radiation's yellow glow is faint until the smoke clears; it hurts as before. At most 16 at once, the rest look classic.
  Twelve at once, battle frozen: about 163 FPS against 245 right after the blasts, 218 against 302 with the mushrooms standing.
  A save loaded while a mushroom stands shows what is left of the old one.
- **Fire blasts in 3D** (`FireTrucks`, fork branch `fire-trucks`, 2027-01-02): OFF without its line, "All of them" leaves it off. The
  fuel air bomb's fire cloud, smaller and quicker, for five of Chaos's effect lists. The GLA bomb truck (it always carries toxin:
  its fire and green smoke become the cloud, the poison field on the ground stays), and what Chaos blows up with the plain bomb truck lists:
  oil derricks, refineries, artillery platforms, war fortresses, civilian buildings and props, a Scud Storm, a few weapons.
  Trucks with anthrax keep their blue blast (the colour tells the upgrade), the Demolition general's truck is nuclear (row above).
  Native renderer only. At most 8 at once; more than 40 above the ground (a bridge) it keeps the old look.
- "Soft fog of war" on the Graphics page is Vanguard's own (the fog fades in time); "Round fog edge" here is the fog's shape.

Needs a game build with those branches; an older one does not know the lines and ignores them.

User checks: (1) Settings -> Battle effects: every row there, switches work; (2) New fire off, start the game: the old flames
are back; (3) All off, then As the game has them: all back, only Rain off; (4) while the game runs a click says to close it first.

## Icons on the Settings rows (2026-12-25)

Every row in the six Settings sections has its own small icon in the strip on its left: 20 px, the same line drawings
and the same grey-blue as the side menu. The on/off switches of the Settings rows moved to the right, where the other
rows have their dropdown or buttons. The Library's add-on list keeps its switches on the left. No Python change.

- `ROW_ICONS` in `ui/app.js` is the one table: row name -> drawing in `ui/icons.js`. A new row needs a line there;
  without one it gets a dot. A test checks that every drawing named in the table exists.
- Patches come from files, so they share one icon (`PATCH_ICON`). Disk space goes by the row's `kind` (screenshots,
  maps, saves, replays, backups), or by its name where it has none (the diary and logs, the picture cache, the total).
- In `ui/app.js`: `flipRow` is a switch row on Settings, `switchRow` the one on the Library, `rowHead` starts a row of
  buttons that is not in a list.
- Checked with sample data in a browser, all six sections, at 1280 and 900 wide; the switches by mouse and by Tab,
  Space and Enter; the other pages came out the same as before, pixel for pixel. Not yet seen in the real window
  (Field Desk must be restarted first).

User checks: (1) Settings -> each of the six sections: every row has an icon that fits; (2) switches still work, now on
the right; (3) other pages unchanged.

**Restart** (bottom bar; asked 2026-12-26): closes Field Desk and opens it again, so it reads its own code and the game's settings files anew. The button starts a second copy with `--restart`; that copy asks the open window to close (as its close button does), waits until it is gone and opens. The same from outside, for Claude after a code change: `tools\chaos_desk_app\restart.ps1`. It does nothing while the game runs (the window is hidden then and comes back by itself), and the button is off while a build runs. Check, open: R1 press Restart: the window closes and a new one opens within a few seconds, on the Mods page.

**Ring look** (Settings, under Range rings; asked 2026-12-26 through the vgd-mod-meetings chat): Classic / Lite / Busy, one line `Look = ...` in `GXRings.ini` beside `Rings` and `Dashes` (the other lines stay). It needs a game build with fork branch `ring-looks`; older builds ignore the line. Lite and Busy are drawn from `GXRingLooks.txt` and `Textures\GXRing_*.tga` in the user folder (made by `build_vanguard_ring_looks.py` on branch vanguard-ring-looks); without them the row says so and the game draws Classic. Checks, open: K1 pick Busy, play USA: your own rings have the USA look, an enemy's ring is the plain line. K2 Classic again: as before.

## Faction logo and your picture (asked 2026-12-28)

Settings, Game screen, a group of its own. All of it shows from the next start of the game; no Build is needed.

- **Faction logo**: Default (the logos the game came with) / New, flat / New, metal. A new set is written to the user's
  `Textures` folder (`GXLogo_<side>.tga`, `GXLogoSmall_<side>.tga`) and `PlayerLogoLook = 0 / 1 / 2` to `GXHud.ini`. The
  drawings are ours: `tools/pictures/faction_logo_<look>_<side>.png`. The big one is shaped for the screen size in
  `Options.ini` when the look is chosen: after a change of screen size, choose the look again. This replaces the add-on
  "Chaos Faction Logos" (branch `faction-logos`); leave that one off, or Default shows its logos.
- **General icon** (asked 2026-12-29): the badge at the right end of the money row above the bottom bar, also on the score screen: Default / New, flat /
  New, metal. `PlayerGeneralLook = 0 / 1 / 2`, files `GXGeneral_<general>.tga` (48 pixels inside a 64 square) from
  `tools/pictures/general_icon_<look>_<general>.png`, our own drawings of the twelve generals' symbols; a plain side
  wears our faction logo. Needs a game build with the fork branch `general-icons` in it.
- **Challenge medals** (asked 2026-12-29): the twelve round medals on the map of the Generals Challenge menu: Default /
  New, flat / New, metal. `PlayerMedalLook = 0 / 1 / 2`, files `GXMedal_<general>.tga`, `..._over.tga` (under the mouse)
  and `..._picked.tga` (96 pixels inside a 128 square), made from the general icons above, with a white or a blue glow
  (the menu's map is gold: a gold one is lost on it).
  The game's own medals are 40 pixels on every screen; the new ones fill the menu's own place for them, which grows with
  the screen. Needs a game build with the fork branch `general-medals` in it.
- **General portrait** (asked 2026-12-30): Default / HD photo / Anime. `PlayerPortraitLook = 0 / 1 / 2`. The twelve
  generals on the match loading screen, in the Generals Challenge menu, on its versus screen (still pictures and a
  "VS" of our own, `GXPortrait_versus.tga`: the game's are movies, and the 64-bit Windows build has no player for them, so
  on Default that screen stays empty) and after a win or a loss there. Files `GXPortrait_<general>.tga`, `..._lost.tga`,
  `..._won.tga` (1024 square) and `..._small.tga` (512, for the menu). The mod gives Armor and Salvage their front picture for
  a loss and a win too; ours have a pose for each, which the game finds by the front picture's name. The game's own are 331 pixels wide and get stretched with the screen, so faces are 16 to 30% too wide on
  a 16:10 one; ours keep their shape and leave out a strip at the bottom instead. The two sets are remakes of the game's
  own photos: they are on the player's PC in `%LOCALAPPDATA%\ChaosDesk\portraits\<hd|anime>\` with `preview.jpg` for the
  row, never in this public repository; without them the row says so and changes nothing. Needs a game build with the
  fork branch `general-portraits` in it.
- **Both generals at the end** (asked 2026-12-31): off / on. `PlayerBothGenerals = 0 / 1`. The win and loss screen of the
  Generals Challenge shows the enemy alone; on, the player's own general stands at the left of the enemy, each in the
  pose of the one who won or lost and turned to look at the other, the winner in a gold frame, the loser a little darker, the names
  below. Works with every choice of General portrait. In Chaos nobody fights against Ironside or Deathstrike, so this is
  the only place where their win and loss poses show. Its picture is `both.jpg` beside `preview.jpg`. Needs a game build
  with the fork branch `both-generals` in it.
- **Skirmish medals** (asked 2026-12-29: the game's own Battle Honors ask for 100 to 10,000 wins, and a mission started from
  the Skirmish menu counts for none of them, since the game takes a lobby with only you in it for a practice match):
  Default / New, flat / New, metal. `PlayerHonorLook = 0 / 1 / 2`. Twelve medals with a bronze, a silver and a gold step:

  | Medal | For | Bronze / silver / gold |
  |---|---|---|
  | Eye in the Sky, Red Button, Storm Bringer | American, Chinese, GLA superweapons fired | 1 / 5 / 15 |
  | Pride of the USA, of China, of the GLA | Wins as any general of that side | 1 / 5 / 10 |
  | Every General | Wins with different generals | 3 / 7 / 12 |
  | Fortress | Base defenses built | 10 / 50 / 100 |
  | Tank Factory | Tanks and other vehicles built | 50 / 200 / 500 |
  | Air Wing | Aircraft built | 20 / 100 / 250 |
  | Tank Hunter | Enemy units destroyed | 500 / 2000 / 5000 |
  | Base Breaker | Enemy buildings destroyed | 20 / 100 / 250 |

  Everything but the wins counts in a lost match too. The counts are in `GXHonors.ini` beside `GXHud.ini` and only run
  while the row is not on Default; the wins and losses at the left of the badges are then ours too (they start from the
  game's own). `SkirmishStats.ini`, the game's file, is never written. Pictures: `GXHonor_<medal>_<step>.tga` (224 pixels
  inside a 256 square), put together from `tools/pictures/honor_<look>_<medal>.png`, the faction logos and the three rims
  `honor_rim_<look>_<step>.png`, our own drawings. Needs a game build with the fork branch `skirmish-honors` in it.
- **Your picture in the emblem box** is the picture for every side; **Your picture as USA / China / GLA** shows only while
  playing that side (`PlayerPictureUSA` and so on, `GXOwnPicture_<side>.tga`).
- **Logo with your picture**: Corner badge (`PlayerPictureLogo = 1`, the game's own) / Behind the picture (`2`) / No logo
  (`0`). Behind shows only where the picture is see-through.
- Needs a game build with the fork branch `logo-look` in it; an older one ignores the lines.

## What's new page

Nav button "What's new": the things that came with the newest builds, newest day first, each with what to try and when it
is right. The user ticks Works or Problem (with a note); the ticks stay in `news_ticks.json` beside the settings. "Show its
switch" goes to the row on the Settings page. The number on the nav button is what is not tried yet.

The list is `tools/chaos_desk_app/whats_new.json`: one row a thing (`id`, `day`, `title`, `try`, `right`, `setting` = the
exact name of a Settings row, or empty). **A chat that stages a build adds its rows at the top.** Never reuse or rename an
id: the user's ticks hang on it. Look: `previews/field-desk-whats-new.png` (sample data).

**Kinds and the comfort list** (asked 2027-01-02: "are we have quality of life and comfort list zone that old zero hour generals dont have?", then "yes bro go"): every row has `kind` = `comfort` (a comfort the old game does not have), `play` (a new way to play), `look` or `fix` (`cd.NEWS_KINDS`; the page's words are `NEWS_KINDS` in app.js, a test keeps the two the same). A strip over the list filters: All, Comforts, New ways to play, Looks, Fixes, each with its count; a kind with no rows has no button. Under All each row wears its kind as a tag. A row with a `setting` also shows what that Settings row stands on now (On, Off, or the picked choice), read from the Settings page itself. **A chat that adds a row gives it a kind**: a test fails on a shipped row without one and names its id. The sorting of the first 60 rows is field-desk-app's own call (31 comfort, 8 play, 14 look, 7 fix); the user has not gone through it. Check: N1 What's new, Comforts: only comforts show, the lead counts them, and On / Off beside a name matches its switch in Settings.

## Report a problem

Settings, Game screen, under Flight recorder: "Pack a report" writes `ProblemReports\problem-<date>-<time>.zip` in the game's
user folder and opens that folder. Inside: `generals-stderr.log` and its `-prev` (of a diary over 32 MB only the end),
`ReleaseCrashInfo*.txt`, every `.ini` and `GX*.txt` of the user folder, `BUILD.txt`, the newest save, Field Desk's
`settings.json` and a `report.txt` that lists them. It only reads the game's files and sends nothing anywhere; it also
works while the game runs. Look: `previews/field-desk-report-a-problem.png` (sample data).

## Report to Claude

Settings > Game screen > Report to Claude. The user types what went wrong; Field Desk packs a problem report
(`cd.problem_report`) and lays it out as plain files in a folder beside the zip (`cd.claude_case`): the zip's files,
`words.txt`, `diary-tail.txt` (the last 400 lines of the diary), `pc.txt` and the three newest screenshots. Then one
Claude Code run starts in that folder (`cd.claude_ask`: `claude -p`, model sonnet, allowed tools Read, Grep and Glob
only, 10 minutes at most) and its answer is shown in the row and kept as `answer.md` in the folder. The run uses the
account Field Desk was started with and a little of its plan (a first real run: 31 seconds, about $0.45). Nothing is
sent anywhere else. A modding chat can be pointed at the folder: `answer.md` has a "For the modding chat" part.

## The game's name in the top bar (2027-01-02)

The user: "on field desk can we add too the comrade and conquest title". The mark at the top left now reads
COMRADE AND CONQUEST with "Field Desk" small under it. In a window narrower than 1120 px the name stands on two
lines without the small line, so it takes the room the old mark took. The window's own title and the shortcut stay
"Field Desk" (`cd.APP_NAME`: the one-window check and `restart.ps1` find the window by it, and by its WinForms class:
the Windows taskbar keeps hidden windows with the same title, and Restart once asked one of those to close, so the old
Field Desk stayed open, 2027-01-02). `restart.ps1` says whether it really restarted. The tabs no longer wrap.

User checks: (1) the top left reads COMRADE AND CONQUEST, Field Desk under it; (2) make the window narrow: the name
goes to two lines and the tabs stay on one line.

Later the same day, the user: "add its logo too in field desk". The game's crest (our own drawing, the one in the
exe's icon; `ui/crest.png`, 128 px) stands left of the name, 40 px, 32 px in a narrow window. So that the build's
number stays whole beside it, the note loses " from <branch>" under 1480 px and "Our build" under 1340 px; the whole
line is in its hint. User check: (3) the crest stands left of the name and the build number at the right is whole.

## Settings tidy: smaller pages, More lines, what you use (2027-01-02)

The user: "we need to review all the setting we have made because i think it already have too many setting". Settings had
about 150 rows, 57 of them on one page. No row was removed or renamed.

**Smaller pages.** The page Game screen is six pages now. Where an older note in this file says "Game screen", look here:

| Page | Id | Groups of the old page |
|---|---|---|
| Top bar and pictures | `screen` | Top bar; Faction logo and your picture |
| Rings and warnings | `rings` | Rings and aiming; Warnings |
| Faction girl | `girl` | Faction girl |
| Buttons and tooltips | `buttons` | Command buttons; Tooltips |
| Missions and orders | `missions` | Missions; Camera, orders and upgrades |
| The whole game | `whole` | The whole game |

The first one keeps the id `screen`, so `?section=screen` and code that opens it still land somewhere. The side menu has
three headings: The game's own, Our build's extras, This PC. The pages and their order are `SECTIONS` in `ui/app.js`; each
has a button `section-<id>` and a box `settings-<id>` in `ui/index.html`. In a low window the side menu scrolls.

**More lines.** Rows that are set once and then left alone stand behind "More (n)" at the end of their group, closed at
every start: the table `SET_ONCE` in `ui/app.js`, drawn by `foldRows` after every draw. Pointing at the line names the
rows behind it. The search and "Show its switch" open the fold before they jump.

**What you use** (`usage`, under This PC). Field Desk counts what is changed, opened and searched on the Settings pages, so
that real numbers can say later which rows nobody needs. The table shows every row, least used first; a click on a column's
head sorts by it. Rows that are always on (engine fixes, a required patch) stand at the end and are in none of the three
numbers; Disk space has no settings and is left out. It only shows: nothing is hidden or removed by it.

- The counts are in `usage.json` beside the settings (`cd.note_use`, `cd.load_usage`), on this PC only. No report packs it.
- A press on a row's control counts as a change, also one that is refused because the game is open, and a file box that is
  then cancelled. For "Report a problem" and "Report to Claude" it means the button was used. Not counted: a press on the
  choice that is already on, and a look at a row's picture.
- A page counts when it is opened from the side menu (not the one Settings opens with, not a jump from the search).
- A search counts once, when a hit is clicked or the box is left with words in it; the last 200 are kept.

**For a chat that adds a row:** a new row of our build goes into one of the six pages (or Battle effects, First person). A
row that is set once goes into `SET_ONCE` too. The counter, the search and the table need nothing: they read the page.

For a look in a browser: `?state=normal;page=settings;section=<id>`, `;more=1` opens the More lines, `;usage=none` is the
counter before its first count.

User checks: (1) the side menu shows the new pages and every old row is still somewhere; (2) More opens and closes;
(3) change a few rows, search once, then What you use shows the counts; (4) the search box still jumps to the right row.

## A better Field Desk logo (2027-01-02)

The user: "field desk logo we use is first version can we make better version". Codex drew three options in the
finish of the game's crest (sheet: `previews/field-desk-logo-options.png`, not in git); the user left the pick to
Claude: B, the commander's desk (a folding table with a map, three gold stars, blue badge), because it says "field
desk" and its blue is told apart from the red crest in the taskbar. `field-desk.ico` holds the drawing at 256 to 64
pixels and a simplified one (no map details) at 48 to 16. `ui/desk.png` (64 px, the simplified one) stands before
the words "Field Desk" in the top bar. The shortcut reads the same .ico file, so it needs no new shortcut.
Sources and briefs are in the git-ignored `dist\field-desk-logo`.

User checks: (1) the desktop shortcut and the taskbar show the new blue logo (Windows may show the old one until
its icon cache refreshes); (2) the small logo stands before "Field Desk" in the top bar.

# Chaos for Vanguard

Plays Shockwave Chaos v49 on **Generals Vanguard** (wh1ter0se.dev/generals, the 60-tick, high-FPS Zero Hour
engine build, 0.9.93 on this PC) instead of GenLauncher. `build_vanguard_chaos.py` copies Chaos and the Chaos
add-ons switched on in GenLauncher into Vanguard's Mods folder. The GenLauncher setup is not touched.

```powershell
python -I build_vanguard_chaos.py --dry-run   # show what it would copy
python -I build_vanguard_chaos.py             # build / refresh (no admin)
```

Output: `Documents\GeneralsX\GeneralsZH\Mods\Shockwave Chaos\` (about 1.03 GB: 21 `.big` files and a note). Re-run after a Chaos update,
after rebuilding one of our add-ons, or after switching add-ons in GenLauncher; it copies only what changed and
removes archives of add-ons switched off. To remove it, delete that folder.

## Why it is not a plain copy (verified in Vanguard's source, commit 083c673)

| Vanguard rule | What the builder does |
|---|---|
| A mod folder mounts only `*.big` (never `.gib`), and the launcher refuses `.BIG` and subfolders | copies each `.gib` to a lower-case `.big` at the folder's top |
| Mod archives load in filename order and the **last** one wins a file (`loadMods`, overwrite=TRUE); GenLauncher's game folder lets the **first** win | names them `V001_...` (GenLauncher's loser) to `V020_...` (its winner, e.g. `!!!!!!ChaosTipFont`) |
| Names starting `!`, `340_`, `500_` look like patch archives to the launcher | every name starts `V` + number |
| A loose file beats every archive, looked up in the mod folder first, then the game folder | nothing loose goes in the mod folder (see the launcher rows) |
| Mod archives load after Vanguard's own patch overlay (community patch, ControlBar Pro, HD models) | nothing: the mod beats them where both hold a file |
| Launcher: a mod folder with `.big` files **and** loose files is listed as "cannot start: it holds loose files but no game" (`.txt` is fine) | Chaos's 10 own loose movies (intro, Generals Challenge background, 8 general portraits) go into `V021_ChaosLooseFiles.big`, numbered last so it wins as loose files do in GenLauncher. Its other 41 loose movies are left out: the game folder already holds the same files, and Vanguard reads them from there. Vanguard opens movies through its file system (`FFmpegVideoPlayer::open`), so an archive works |
| Launcher, at PLAY: refuses while a loose file in the game folder would cover a mod archive's file ("Move them out of ...") | the builder prints any such file and exits 1. On this PC: `Data\Scripts\MultiplayerScripts.scb`, `Scripts.ini`, `SkirmishScripts.scb` (EA's AI scripts; `Scripts.ini` is the community patch's), which would replace Chaos's AI. Moved 2026-12-09 to `<game folder>\Data_Scripts_backup_2026-12-09\` (admin). GenLauncher hides these 3 itself on every mod start (renames them `.GLR`), so Chaos and Contra in GenLauncher don't change; plain Zero Hour in GenLauncher now uses the copies inside the game's archives. To undo, move them back |

## Unknowns (test in game)

- **60 ticks a second.** Vanguard says unit speeds, physics, superweapons and AI timers behave as at 30.
  Whether every Chaos INI timing and map-script timer (our 30 s strike warnings, the 20-minute truce) keeps
  its real-time length is not stated anywhere.
- Vanguard's patch files that Chaos does not override stay in (e.g. HD models of vanilla objects Chaos kept).
- Movies from an archive: verified in source, untested on screen (Shockwave intro at start, the Generals
  Challenge background and the 8 Chaos general portraits).
- The launcher's messages (from 0.9.93's exe): "holds loose files but no game", "holds no .big files and no
  Zero Hour folder", ".big files are inside a subfolder", "archives end in .BIG", "Files in your game folder
  would replace the mod's own". The first one showed up as "Shockwave Chaos (cannot start)" in the Mod list.

## In-game checklist

1. Open the Vanguard launcher, pick **Shockwave Chaos** under Mod, PLAY.
2. Main menu: the Shockwave intro / Chaos menu, not vanilla Zero Hour.
3. Skirmish vs one Hard AI as Tao: AI builds and attacks (Chaos AI scripts), Cameo Names Tactical on the
   build buttons, Ctrl Bar Pro bottom bar, the camera zooms out to 450 (Chaos Zoom Out).
4. One Generals Challenge map: money, truce caption and a 30 s strike warning clock; time it against a watch.
5. Report back: what looked wrong, and the FPS.

## As built (2026-12-09)

21 archives: 13 Chaos + Zoom Out, Tooltip Marks, Cameo Names Tactical + its tip font, Avenger Reach, Private
Tweaks, Ctrl Bar Pro, and `V021_ChaosLooseFiles.big` (Chaos's 10 own movies, checked byte for byte against
Chaos's loose copies). No loose files. The first build (same day) wrote 54 loose files (51 movies + Chaos's
winning copies of the 3 AI scripts); the launcher listed it as "Shockwave Chaos (cannot start)", and moving
those files aside made it selectable, but PLAY then named the 3 game-folder script files. A rebuild removes
the old loose files itself (they are listed in the old note). Not yet tested in game.

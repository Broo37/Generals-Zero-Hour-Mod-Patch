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

**Maps.** Vanguard has its own Maps folder (`Documents\GeneralsX\GeneralsZH\Maps`); it copied GenLauncher's maps
once, when it was installed. The build also copies every file of GenLauncher's map folders that Vanguard lacks or
holds different, so our changed mission copies (`- Warned`, `- Lend Lease Fix`, `Chaos Nuke`, ...) reach Vanguard
too. A file it replaces is first moved to `Documents\GeneralsX\GeneralsZH\Maps_backup_<date time>\`; nothing is
deleted, maps only Vanguard has (Battle for Arthandir) stay, and each game keeps its own `MapCache.ini`. Re-run
after building a mission copy. First run (2026-12-09): 50 files, the 12 `China0N Chaos Tank - Tao` copies (made
after Vanguard's import; named `China0N Chaos Nuke` since 2026-12-15) and 12 files Vanguard's own import had left
out: the `.map` and `.tga` of United Factions Missions 7 and 8 (folders nested one level deeper, names with square
brackets). After it, all 1,563 GenLauncher map files are in Vanguard's Maps, byte for byte.

## Why it is not a plain copy (verified in Vanguard's source, commit 083c673)

| Vanguard rule | What the builder does |
|---|---|
| A mod folder mounts only `*.big` (never `.gib`), and the launcher refuses `.BIG` and subfolders | copies each `.gib` to a lower-case `.big` at the folder's top |
| Mod archives load in filename order and the **last** one wins a file (`loadMods`, overwrite=TRUE); GenLauncher's game folder lets the **first** win | names them `V001_...` (GenLauncher's loser) to `V020_...` (its winner, e.g. `!!!!!!ChaosTipFont`) |
| Names starting `!`, `340_`, `500_` look like patch archives to the launcher | every name starts `V` + number |
| A loose file beats every archive, looked up in the mod folder first, then the game folder | nothing loose goes in the mod folder (see the launcher rows) |
| Mod archives load after Vanguard's own patch overlay (`GeneralsXPatch\`: community patch, ControlBar Pro, HD models), so the mod beats it where both hold a file | the HD art and UI archives stay (cosmetic); the community patch's rules archive is dealt with in the next rows |
| Vanguard always mounts the community patch's `500_900_CommunityPatch_CoreINI.big` (the launcher calls it required). It blanks the 44 retail `Data\INI\Object\*.ini` and ships every object again in its own subfolders (`Object\Faction\...`). When a mod archive serves a **non-empty** file at one of those 44 paths, `INI::loadFileDirectory` loads **only the top level** of `Data\INI\Object` (meant for retail-layout mods). Chaos serves all 44 (34 are `;blank` stubs) and keeps 747 unit files in subfolders, so the first build lost most Chaos units: Generals Challenge maps were refused as "damaged" (`map.ini`: `Object Tank_ChinaCommandCenter`), and our China 01 Artillery copy crashed (`Object GLAVehicleTechnical`) | the last archive, `V022_VanguardFixes.big`, empties those 44. The 10 with real content (`CivilianBuilding`, `WeaponObjects`, `System` ...) move to `<name>_ChaosForVanguard.ini`, which sorts right after the old name, so the load order stays the same (the build checks this) |
| With the subfolders loading, the patch's own split files would define 1,845 objects a second time (Vanguard stops the load at a duplicate) | the same archive empties every file of the patch archive that Chaos lacks (2,135), or puts back the base game's copy where Zero Hour has one (`AIData.ini`, `Weather.ini`), which is what GenLauncher's game reads. A simulation of the final unit files (3,798 objects): 0 duplicates |
| `GameEngine::init` reads `Data\INI\GameData.ini` **before** it mounts a mod (stock `-mod` does the same), so the community patch's values were used: sell refund 50% (Chaos 0%), Hard AI firing 20% faster, your units at 80% health on Hard and 150% on Easy, different veterancy and frenzy bonuses, the stock menu map | `Data\INI\Weather\ChaosGameData.ini` in the same archive sets Chaos's lines again for every field that differs (Weather loads after the mod). Camera fields are left to Vanguard's own `SagePatch.ini` (the launcher's camera setting, max height 310 now), so Chaos Zoom Out's 450 doesn't apply here. Far sight comes from `MaxCameraHeight = 450` in Vanguard's own `Options.ini` (read after `SagePatch.ini`): the log shows `[GXCAMLIMIT] setting=450.0 max=570.0` (the max takes a widescreen allowance, x1.27 at 2560x1600), and the player saw it in game 2026-12-10 after rolling the wheel out |
| Vanguard reads INI numbers with `std::from_chars` / fast_float (`INIScanNumber.h`) and stops loading on a whole number beyond 64 bits; retail's `sscanf("%u")` wrapped it modulo 2^32. With the unit subfolders loading, Chaos's HellStorm (`RecenterTime = ` 32 nines) crashed the third build at start: "Error parsing INI file '.../defences/hellstorm.ini'" | the fixes archive carries an edited copy with retail's value, `4294967295` ("never recenter"). The builder checks every INI file the mod serves (map.ini files too) and stops on any other number Vanguard can't read, so a new case gets a decision, not a guess. 1 found in Chaos + add-ons |
| Vanguard plays only the EA logo movie at start (`Intro.cpp`; the second, "sizzle" movie needs the environment variable `GX_INTRO=1`). Chaos plays its intro, `Shw_Intro.bik`, as the sizzle movie and sets the EA logo to `none`, so on Vanguard you saw only the still loading picture | the fixes archive carries an edited `Data\INI\Video.ini`: `EALogoMovie` (and `...640`) play `Shw_Intro`, and the sizzle slots are `none`, so the intro plays once even with `GX_INTRO=1`. Skip it with Esc or a click, as before |
| Vanguard draws the build tooltip's name, cost and description in `UnicodeFontName` from `Data\English\Language.ini` at 12 points, whatever font the tooltip box names (`ControlBar::overrideTooltipGadgetFont`, GeneralsX issue 153). Chaos sets that to Comic Sans MS, so the Tactical look's CCN Tip Mono never loaded and its icons showed as `¦ ¨ ¬ ¯ ´ ¶ ¸` (seen 2026-12-09) | when the tooltip box's three text boxes name their own font (no header template: the Tactical tip font add-on), the fixes archive carries Chaos's `Language.ini` with `UnicodeFontName` set to that font. With Ctrl Bar Pro's or Chaos's own box (LabelSmall, Comic Sans MS) nothing changes. The text is 12 points instead of the add-on's 14. Vanguard tries this name as a spare font only after Arial Unicode MS and Arial (`W3DGameFont.cpp LoadUnicodeFallbackFont`), so other text keeps its fonts |
| Vanguard runs **60 logic ticks a second** (log: `[GXFPS] ... tick=60`), retail 30, and INI speeds become per tick (`INI::parseVelocityReal`). A DumbProjectile flies a Bezier curve cut into `ceil(length / speed per tick)` points, one per tick (`DumbProjectileBehavior::calcFlightPath`). Chaos fires most bullets as invisible projectiles lobbed 300 above both ends at `WeaponSpeed 9999`: at 30 ticks a shot is 2 points (gun, target), so the lob never shows; at 60 it is 3 or 4, and Vanguard drew the bullet flying about 200 up into the sky and back down onto the target (seen 2026-12-11: a Rebel's RPD on a Battlemaster). The hit itself was normal | the fixes archive sets `FirstHeight` and `SecondHeight` to 0 for every such bullet (`flat_bullet_fix`, design `docs/superpowers/specs/2026-12-12-vanguard-flat-bullets-design.md`): 36 projectiles (machine guns, autocannons, helicopter and aircraft guns, ZSU-57, flak, shotguns...), in an edited `WeaponTracerObjects.ini` and in the moved `WeaponObjects_ChaosForVanguard.ini`. Each changed line keeps the old value in a comment. Slow shells (mortars, artillery) keep their arcs, and so does the Railgun Artillery's beam (`KEEP_ARCS`; GenLauncher draws it at its 600 range too). Damage and range don't change; game data does, so an online Vanguard game needs the same build on every player |
| Vanguard draws `Building: 65%` (and other captions over objects) in a hardcoded "Arial Unicode MS", then Arial (`Drawable.cpp ResolveDrawableCaptionFont`, marked `TEST`), and ignores `DrawableCaptionFont`, which Chaos sets to Comic Sans MS. This PC has no Arial Unicode MS, so Windows drew Arial (seen 2026-12-17) | with the Tactical tip font on, the builder writes `Documents\GeneralsX\GeneralsZH\Fonts\CCNCaption.otf`: CCN Tip Mono's letters under the name "Arial Unicode MS" (`tip_font.build_caption_font`), and `Language.ini` loads it with `LocalFontFile` while the game runs. Vanguard also tries that name first for letters above Latin-1 in any font, so Russian and Greek letters come from Comic Relief (SIL OFL) |
| Vanguard's own player HUD (income per minute, power, cash, XP over a bar without art; `SpectatorUI = generalsx` in `GXHud.ini`) shows only in skirmish, LAN and online games (`GXSpectatorHud.h decideMode`: "never the campaign, whose scripts hide and force parts of the bar themselves"). A map with fewer than 2 start spots, picked in the Skirmish menu, starts as a **campaign** game (`SkirmishGameOptionsMenu reallyDoStart`: `isSkirmish = m_isMultiplayer`, EA's "solo campaign maps in Skirmish"), so udr's missions and our play-as copies (1 start spot each) keep the old Ctrl Bar Pro bar with `$ 15000` (seen 2026-12-22 on `China01 Chaos Infantry`; the HUD showed on CrownFlat32) | the fixes archive carries `Data\INI\Weather\ChaosIncomePerMinute.ini`: `GameData` `AllowMoneyPerMinuteForPlayer = Yes` (Weather loads after the mod, like the GameData row). With `ShowMoneyPerMinute = yes` in Vanguard's `Options.ini` (no menu switch; the Options screen keeps the value) the old bar's money box then reads `$ 15000 +1200/min` (`InGameUI.cpp`, TheSuperHackers' money per minute: over 100,000 the cash shows as `420k`, over 10,000 a minute as `12k`; the minute is the last 60 seconds of income). The build stops if the mod's own GameData sets that field. GameData is part of an online game's check, so online Vanguard needs the same build on every player |
| Launcher: a mod folder with `.big` files **and** loose files is listed as "cannot start: it holds loose files but no game" (`.txt` is fine) | Chaos's 10 own loose movies (intro, Generals Challenge background, 8 general portraits) go into `V021_ChaosLooseFiles.big`, numbered last so it wins as loose files do in GenLauncher. Its other 41 loose movies are left out: the game folder already holds the same files, and Vanguard reads them from there. Vanguard opens movies through its file system (`FFmpegVideoPlayer::open`), so an archive works |
| Launcher, at PLAY: refuses while a loose file in the game folder would cover a mod archive's file ("Move them out of ...") | the builder prints any such file and exits 1. On this PC: `Data\Scripts\MultiplayerScripts.scb`, `Scripts.ini`, `SkirmishScripts.scb` (EA's AI scripts; `Scripts.ini` is the community patch's), which would replace Chaos's AI. Moved 2026-12-09 to `<game folder>\Data_Scripts_backup_2026-12-09\` (admin). GenLauncher hides these 3 itself on every mod start (renames them `.GLR`), so Chaos and Contra in GenLauncher don't change; plain Zero Hour in GenLauncher now uses the copies inside the game's archives. To undo, move them back |

## Unknowns (test in game)

- **60 ticks a second.** Vanguard says unit speeds, physics, superweapons and AI timers behave as at 30.
  Whether every Chaos INI timing and map-script timer (our 30 s strike warnings, the 20-minute truce) keeps
  its real-time length is not stated anywhere. One thing it did change is how fast projectiles are drawn: see
  the flat bullets row above.
- Vanguard's patch files that Chaos does not override stay in (e.g. HD models of vanilla objects Chaos kept).
- The GameData fix relies on a GameData block in another file being read the way stock Zero Hour reads it
  (`GlobalData::parseGameDataDefinition`, checked in Vanguard's source); not yet seen in game.
- Saves made before this fix, or in GenLauncher, won't load: Vanguard refuses a save that names an object it
  doesn't have, and the data differs anyway. Start fresh games.
- Movies from an archive: the Shockwave intro plays from `V021_ChaosLooseFiles.big` (seen 2026-12-09); the
  Generals Challenge background and the 8 Chaos general portraits are not yet seen on screen.
- Starting a map can't be tested without a window: `-file` is a debug-build switch, and a headless LAN match
  would advertise itself on Vanguard's relay. Instead, a static check: with the fixes Vanguard defines the same
  3,801 objects as GenLauncher's game (none missing either way), so a challenge map's `map.ini` meets the same
  objects as in GenLauncher. Some `map.ini` files name objects Chaos doesn't define (China 10's `GLAStatue`,
  China02 Tank's `ChinaVehiclePOWTruck`): Vanguard, like retail, then makes a new object, so they behave as in
  GenLauncher.
- The launcher's messages (from 0.9.93's exe): "holds loose files but no game", "holds no .big files and no
  Zero Hour folder", ".big files are inside a subfolder", "archives end in .BIG", "Files in your game folder
  would replace the mod's own". The first one showed up as "Shockwave Chaos (cannot start)" in the Mod list.

## In-game checklist

1. Open the Vanguard launcher, pick **Shockwave Chaos** under Mod, PLAY.
2. At start: the Shockwave intro **video** plays (before the fix: only a still picture), then the Chaos menu
   backdrop (ShellMapSHW), not vanilla Zero Hour. **Passed 2026-12-09.** The video starts only after the game
   has loaded Chaos (about 8 s): the game makes the intro in `GameClient::init` and plays it from
   `GameClient::update`, which runs after every INI file has loaded, so it waits in GenLauncher too.
3. Generals Challenge: pick any general. The map starts (the second build said the map was unreadable). The
   challenge background movie and the Chaos general portraits show.
4. Skirmish vs one Hard AI as Tao: the AI builds and attacks (Chaos AI scripts), Cameo Names Tactical on the
   build buttons, Ctrl Bar Pro bottom bar. Sell one building: Chaos gives $0 back.
5. `China 01 Chaos Artillery General - Warned` starts (it crashed in the second build).
6. A 30 s strike warning clock: time it against a watch (60 ticks a second).
7. Skirmish map list: the 12 `China0N Chaos Nuke` maps (`China0N Chaos Tank - Tao` until 2026-12-15) and United
   Factions Missions 7 and 8 show (copied 2026-12-09).
8. Tactical look (fifth build): hover a build button. The tooltip draws CCN Tip Mono with icons (arrows,
   heart, boot, clock, crosshair), not Comic Sans with `¦ ¨ ¬`. A bit smaller than in GenLauncher (12 points).
   **Passed 2026-12-10** (the player: "icon shown").
9. Flat bullets (sixth build): in any match, watch a machine gun fire (a GLA Rebel, a Gattling tank, a
   Comanche). The bullets go straight from the gun to the target, as in GenLauncher, not up into the sky. A
   Railgun Artillery (Laser General) still shoots its high arc.
10. Start a building: `Building: 65%` over it is in the Tactical tooltip's letters, not Arial.
11. Income per minute (2026-12-22): play `China01 Chaos Infantry` (or any mission from the Skirmish menu) for 2
    minutes with supply trucks working. The money box on the old bar reads `$ 15000 +600/min` or so; the number
    after `+` climbs as the trucks deliver and drops about a minute after they stop. The text fits in the box (not
    cut off). On a real skirmish map (CrownFlat32) Vanguard's own HUD still shows, with one money readout.
12. Report back: what looked wrong, and the FPS. If it fails, the reason is in
   `Documents\GeneralsX\GeneralsZH\generals-stderr.log` (and `ReleaseCrashInfo.txt` after a crash).

## Load check without a window

After every rebuild, before the player tries it:

```powershell
powershell -File tools\vanguard_load_check.ps1 -OutDir <scratch folder>
```

It starts Vanguard's game with `-headless` (a release-build switch: no window, no sound) and the Chaos mod the
way the launcher does, waits for the main menu, then stops it. "result: marker" = every INI file loaded;
"crash report: True" prints the reason (the same `ReleaseCrashInfo.txt` the player would get). It copies the
player's logs into the new folder first, because the game rotates them. About 8 seconds.

## As built (2026-12-09)

22 archives: 13 Chaos + Zoom Out, Tooltip Marks, Cameo Names Tactical + its tip font, Avenger Reach, Private
Tweaks, Ctrl Bar Pro, `V021_ChaosLooseFiles.big` (Chaos's 10 own movies, checked byte for byte against
Chaos's loose copies) and `V022_VanguardFixes.big` (2,194 files: 2,179 emptied, 10 unit files moved, `AIData.ini`
+ `Weather.ini` from the base game, `ChaosGameData.ini`, and 2 edited Chaos files: `HellStorm.ini`'s number and
`Video.ini`'s intro slot). No loose files. The load check reaches the main menu in 8 s with no error line.

History, same day: the first build wrote 54 loose files and the launcher listed "Shockwave Chaos (cannot
start)". The second build (no loose files) started, after the 3 game-folder AI script files were moved to
`<game folder>\Data_Scripts_backup_2026-12-09\`. In that build Chaos's units were missing: every Generals
Challenge map was refused as "unreadable" (Vanguard's "the map file is damaged", log `generals-stderr.log`),
China 01 Artillery - Warned crashed (`ReleaseCrashInfo.txt`), and an old save was refused
(`GLAKarlGeratSuperweapon` missing). The third build adds `V022_VanguardFixes.big`; it crashed at start on
HellStorm's number (13:34). The fourth build edits that number and moves the intro to the slot Vanguard plays.

In game, fourth build (2026-12-09): the intro video plays (check 2). `GLA01 Chaos Stealth ver2` (udr's GLA
Stealth mission, started from Skirmish) played about a minute with Chaos's units fighting, 165 FPS, 60 ticks a
second; the log has no error line and the game closed cleanly. Checks 3 to 8 are still open.

Fifth build (2026-12-10): 23 archives (Heavy Weapons Plant is now on too, so the loose files and fixes are
`V022_ChaosLooseFiles.big` and `V023_VanguardFixes.big`). The fixes archive (2,195 files) adds Chaos's
`Language.ini` with `UnicodeFontName = "CCN Tip Mono"`, for the Tactical tooltip icons. The load check reaches
the main menu in 7 s with no crash report. In game the same day the Tactical tooltip shows its icons (check 8).

Sixth build (2026-12-12): flat bullets. The same 23 archives; only `V023_VanguardFixes.big` changed (2,196 files):
it adds an edited `WeaponTracerObjects.ini`, and the moved `WeaponObjects_ChaosForVanguard.ini` now carries
flattened heights too. 36 projectiles are flat (the manifest lists them on its `flat bullets` line); the Railgun
Artillery's beam is not. The load check reaches the main menu in 7 s with no crash report. The previous fixes
archive and manifest are kept in `dist\backup\2026-12-12-vanguard-before-flat-bullets\` (copy them back to undo).
Check 9 is not yet played.

Seventh build (2026-12-17): the `Building: 65%` font. Only `Language.ini` inside `V023_VanguardFixes.big` changed
(one `LocalFontFile` line), plus the font file in `Fonts`. The previous fixes archive is kept in
`dist\backup\2026-12-17-vanguard-before-caption-font\`. Installed 2026-12-17 22:45; load check passed (menu
after 7-8 s, no crash). Proof that the game loads the font: unloaded from Windows, the name gave Arial; after a
headless run it gave ours. A stopped run leaves the font loaded in Windows until sign-out, so unload it
(`RemoveFontResource`) before repeating that check. Check 10 passed in game 2026-12-18 (user: "the font is now working").

Eighth build (2026-12-22): income per minute in mission maps. Only `V023_VanguardFixes.big` changed: 2,197 files,
the 2,196 of the installed archive byte for byte plus `Data\INI\Weather\ChaosIncomePerMinute.ini` (checked by
rebuilding the fixes for the 21 archives the manifest lists, with `V024_StartingBaseTest.big` from the
starting-base test left alone). `Options.ini` got `ShowMoneyPerMinute = yes`; the manifest got its `income per
minute` line. The previous fixes archive, manifest and `Options.ini` are kept in
`dist\backup\2026-12-22-vanguard-before-income\` (copy them back to undo). Load check: main menu after 9 s, no
crash report. Check 11 is not yet played.

# commandcenter-uk-port: what was built, what to test, what is next

Last update: 2027-01-01, by the chat **commandcenter-uk-port** (claude-personal account), which keeps this file up to date.
It started with borrowing from [Zero Hour Remastered](https://commandcenter.uk/) and went on with other ideas for our own
build, now named Comrade and Conquest. Any Claude account may pick work from here: start with "Before you start".

## Right now

| | |
|---|---|
| Installed game | read `C:\dev\GeneralsX-run\BUILD.txt`, it moves often. Since 2027-01-02: fork `next-build-2027-01-02` **2229993f** (60 exe `AF5E0359`, 30 exe `09AED535`), with every row up to 16 in it |
| **Who installs** | **only the chat `vanguard-mod-manager`** (user's rule, 2027-01-01). Every other chat builds, tests and hands over |
| Next installed build | must contain the commit in `BUILD.txt`, or features get lost |
| This chat's last build pair, `better-sound` c67863b8 (`C:\dev\gx-artifacts`) | `53257801284-better-sound-60` (exe `1525DB6F`), `53257805934-better-sound-30` (exe `D9AE8992`), `SWEEP OK` on both |
| Backup of the build before the installed one | `C:\dev\gx-artifacts\staged-before-53249212429` |
| Field Desk | branch `vanguard-mods-list` 40c694a, local, not pushed |
| Built, not installed | **Better battle sound** (row 17), handed to vanguard-mod-manager for the next joined build |
| Waiting for | the next joined build, and the user's own matches |

## What was built

"Seen" means seen in a loaded save on the hidden desktop. The game's log was last written on 2026-12-30 at 00:25, so nothing
installed after that has been in a match of the user yet.

| # | What the player gets | Switch in `GXHud.ini` | Fork branch | State |
|---|---|---|---|---|
| 1 | Battlefield looks, round one: scars, wrecks, craters, shockwave rings, flying turrets, helicopter dust, wakes, rain, snow | one each, see [round one](vanguard-borrow-from-remastered.md) | `battlefield-looks` 0fa5812 | installed, seen |
| 2 | Busier skirmish AI | `BusierEnemyAI`, **off** | same | installed, never tried |
| 3 | Battlefield looks, round two: fire, camera shake, limp bodies, wind, tracers, round fog edge, ground dust | one each, see [round two](vanguard-borrow-from-remastered-2.md) | `battlefield-looks-2` 926131f | installed, seen |
| 4 | Field Desk page "Battle effects" for 1 and 3 | none | Field Desk only | in use |
| 5 | Field Desk Keys page: change keys and build letters, locked until Edit | none | Field Desk only | merged, seen |
| 6 | 3D toxin fog, only on the Native renderer | `ToxinFog` 0 / 1 fast / 2 fine, off without the line; the user's is 1 | `toxin-fog-more` 6beff8b | installed, seen |
| 7 | Favourite maps: a star in the game's map lists, starred maps first | none, always on (user's call) | `favourite-maps` 5f75e26 | installed, seen |
| 8 | Shot-down planes skid over the ground | `PlaneSkid`, on | `plane-skid` d811995 | installed, seen |
| 9 | Automatic saves, three files in turn | `AutoSaveMinutes`, 5; 0 = off | `auto-save` 64b70f0 | installed, seen |
| 10 | Fair eyes: enemy units pick only targets their own side can see | `FairEyes`, off without the line; the user has it on | `fair-eyes` 3e6805d | installed, seen |
| 11 | GLA06: the win no longer waits for 15 hidden Demo Traps | none, three lines in `map.ini` | repo branch `gla06-win` 732c976 | installed in both Maps folders, seen; **not merged** |
| 12 | Flamethrower jet | `FlameJet` | `flame-jet` fc1c078, Field Desk `flame-jet-desk` dc212b3 | **parked: the user said no.** Do not offer it again |
| 13 | Big 3D explosions: fuel air bomb and MOAB are one rolling cloud of fire, dust and smoke. Native renderer only | `BigBlasts`, **off** without the line | `big-blasts` 538eb2fb, Field Desk `big-blasts-desk` | seen; installed 2027-01-02 |
| 14 | Big 3D nukes: the Nuclear Missile keeps Chaos's white flash, then one 3D mushroom. Native renderer only | `BigNukes`, **off** without the line | `big-nukes` c85e3e42 (contains row 13), builds 53182612899 / 53182617662, Field Desk `big-nukes-desk` 519a120 (merged) | seen hidden, a real missile too; SWEEP OK on both; FPS on / off, battle frozen: 278 / 271 in the flash (0.8 s), 375 / 321 under the mushroom (3.7 s). A second nuke on a spot that still burns is half hidden by the first one's radiation haze for about 4 s. Installed 2027-01-02. The cap's shadow was cut off in a straight line on the ground with a low sun: fixed in row 15's branch, so ship this one from there |
| 15 | Small 3D nukes: Nuke Cannon, nuclear MiG and Helix, Demolition bomb truck, dying reactor, nuclear tank and missile silo raise a small 3D mushroom in five sizes. Native renderer only | `SmallNukes`, **off** without the line | `small-nukes` 98ca37e0 (contains rows 13 and 14), builds 53233573157 / 53233577307, Field Desk `small-nukes-desk` (on `big-nukes-desk`, merged) | seen hidden: a real Nuke Cannon shot, a reactor, a nuclear Overlord and a silo killed, 20 in a row (16 in 3D, 4 classic), a real missile with both switches on; SWEEP OK on both. FPS on / off with 12 at once, battle frozen: about 163 / 245 right after the blasts, 218 / 302 later. A save loaded while a mushroom stands shows what is left of the old one. Installed 2027-01-02 |
| 16 | Fire blasts in 3D: the GLA bomb truck, oil derricks, refineries and some other buildings go up in a rolling 3D fire cloud. Trucks with anthrax keep their blue blast; the Demolition general's truck is row 15. Native renderer only | `FireTrucks`, **off** without the line | `fire-trucks` bd0912e6, built by the chat vanguard-mod-manager (contains rows 13 to 15), builds 53238764128 / 53238781342, Field Desk `fire-trucks-desk` 0176f56 (merged) | seen hidden: a real truck, an anthrax truck (unchanged), a derrick, a refinery and an oil tank killed, a MOAB, a fuel air bomb and a small nuke beside them; SWEEP OK on both; no FPS cost measured with two at once (about 366 on, 359 off). Most 8 at once, the rest classic. Installed 2027-01-02 |
| 17 | Better battle sound: zoomed out, fights at the edge of the screen and just outside it are heard; more guns at once; a limiter for the loudest moments. Engines, fires and wind stay as they were | `BetterSound`, **off** without the line | `better-sound` b16174d4 (builds are c67863b8; only a comment differs), Field Desk `better-sound-desk` 1a3dbc2 (not merged) | not heard by anyone yet, measured: a 72-unit battle recorded to a file, farthest zoom, two rounds. Just outside the screen +9 to +10 dB, at the edge +2 dB, in the middle -4 dB (limiter; without the switch it passes the highest level by 8 dB). 71 sounds at once on average instead of 53 |
| 18 | Master volume: one slider over music, sounds and voices, first row of Audio in the game's Options (also during a match) and of Field Desk's Sound page. The other volumes keep their own values | `MasterVolume` 0 to 100 in `Options.ini` (not GXHud.ini), **100** without the line = the sound as before; so no on/off row | `master-volume` 1c0164eb, builds 53291489454 (60, exe 58030AB4) / 53291502133 (30, exe D94DF2B1), Field Desk `master-volume-desk` 0bc1fe7 (not merged) | seen hidden in a loaded save: slider, Accept (saved), Cancel, Defaults; the same scene recorded at 100 and at 40: about 8 dB quieter, as 40% should be; SWEEP OK on both |

Where each Field Desk row is described: [chaos-desk.md](chaos-desk.md), on `vanguard-mods-list` for the newest ones.

## What the user still has to test

Rounds one and two have their own checks: B1 to B12 and B13 to B20 in their files. The rest:

| Check | Do this | Right when |
|---|---|---|
| CC1 Fair eyes | A mission, sitting just outside an enemy base with long-range units | Enemies leave you alone until they see you or you hit them. Are defenders too passive? |
| CC2 Automatic saves | Play longer than 5 minutes, also into a big battle | "Auto-save" at the top left, no hitch that bothers |
| CC3 Automatic saves | Load one from the Load list | The same fight goes on |
| CC4 Skidding planes | Shoot down jets; one over water if possible | They slide, leave dust and fire, then break up |
| CC5 Favourite maps | Click stars, leave the list, open it again | Starred maps stand first. Also with words in the search box |
| CC6 Toxin fog | A Toxin match with Renderer = Native | Fog on the ground, units readable, FPS fine |
| CC7 Toxin fog | Alt+Tab, then a second match, fields on water | Still right |
| CC8 GLA06 | Destroy the enemy's main base | The win banner comes although traps are left in the west corner |
| CC9 Keys page | Edit keys, change Scatter to Ctrl+D, Save, play | Ctrl+D scatters, X does nothing (checks 6 to 9 in chaos-desk.md) |
| CC10 Big explosions | Renderer = Native, switch on, drop a fuel air bomb and a MOAB, some on a hill or over water | One cloud without stripes or green gas in it, no stutter, units readable afterwards |
| CC11 Big 3D nukes | Renderer = Native, switch on, fire a Nuclear Missile, zoomed in and out | White flash, one mushroom on a stem, no stutter; orange haze strong after 12 to 17 s |
| CC12 Small 3D nukes | Renderer = Native, switch on, play the nuclear general: Nuke Cannons in a fight, lose a reactor | A small mushroom per shell, no dark square on the ground, no stutter with many shells; radiation still visible |
| CC13 Fire blasts in 3D | Renderer = Native, switch on, play GLA or against it: bomb trucks with and without anthrax, blow up oil derricks | One rolling fire cloud and a black smoke column, green poison stays on the ground, blue blast with anthrax |
| CC14 Better battle sound (after installing) | Switch on, zoom all the way out, a big fight at the edge of the screen and one just outside | You hear it clearly, no crackling, voices still easy to understand; if it is too busy, switch it off |
| CC15 Master volume (after installing) | In a match: Esc, Options, pull Master Volume down, Accept | Music, sounds and voices get quieter together, at once; after the next start it is still so |

If one fails: the switch in Field Desk turns it off. Write the mission and the minute here.

## Ideas that can be picked up

Nobody has started these. The user decides which one comes next.

| Idea | What is known | Size |
|---|---|---|
| **More big explosions** (Remastered 1.1.0): neutron shell, EMP, bomb trucks, Aurora and the other fuel air weapons, black napalm, SCUD Storm | The fuel air bomb and the MOAB are row 13; the way is open now: a new kind of cloud beside `gx_fog_blast.frag`, and Chaos's effect names in `W3DRemasterFuelAirMath.h`. Remastered itself switches these off for a mod with its own effects, so each one must be matched to Chaos by hand | medium each |
| Smaller nukes in 3D | Done, row 15 | done |
| Fire blasts in 3D | Done, row 16 | done |
| **Mission difficulty row** (Easy / Medium / Hard) | Missions from the Skirmish menu always start on Medium: `SkirmishGameOptionsMenu.cpp`, `reallyDoStart` sets `DIFFICULTY_NORMAL`. Of 36 missions looked at, 15 have big differences between the levels, 16 small ones, 5 none (China02, 04, 07, USA02, 05). Shown to the user, who picked Fair eyes first: do not push it | small |
| **Mark strike targets by hand**, and a screen button for the strike plan key K | Named as follow-ups of the strike plan, nothing worked out | unknown |
| **Grass, new water, day and night** | Remastered ties them to its own renderer. Vanguard has water options of its own: try those first | large |

### Comfort features from Remastered (looked up 2027-01-02; C1 and C2 built the same day, row 17)

Read in Remastered's commits and compared with our code at 98ca37e0. None of it tried. "Commit" is theirs.

| # | Idea | Commit | Ours today | Size |
|---|---|---|---|---|
| C1 | **Battles stay loud when zoomed out** | 6eb47fe4 | `GameAudio.cpp` takes off up to 20 % as the camera rises, and the listening point stays at 50 above the middle of the screen. At the user's height (setting 450, 570 in the log) the full 20 % is off | **built, row 17**. Not the volume part: with engines and fires nearer too, a zoomed-out base was 7 dB louder |
| C2 | **More battle sounds at once**, with a limiter against crackling | d2a0cf52 | 25, but urgent sounds pass it (77 seen) (`SampleCount3D` in Chaos's `AudioSettings.ini`). Theirs: 24 to 48. Check first what OpenAL Soft's own limiter already does | **built, row 17** |
| C3 | **Same scroll speed in every direction** | ca7830c8 | Sideways factor 1.6, up and down 2.0, and diagonal is the sum of both (`LookAtXlat.cpp`) | small |
| C4 | **Team colours at full strength on dark maps** | b4eae85b | Map light darkens them. Theirs is nine lines in `W3DAssetManager.cpp`, `Recolor_Vertex_Material`; not checked on the Native renderer | small |
| C5 | Skip the EA logo at the start | 9c6914da | **Dropped 2027-01-02**: nothing to skip. Our 64-bit Windows build plays no `.bik` film at all (built without FFmpeg, Bink is 32-bit only). Timed on the installed build: the menu loads equally fast with and without `-nologo`, with Chaos and with plain Zero Hour. The finished Field Desk row stays on the local branch `skip-logo-desk` a7b8357, in case films ever play | - |
| C6 | Alt+Enter switches window / borderless / fullscreen in the game | aaf85173 | Field Desk's Window row, needs a restart. Theirs is tied to its own DirectX 11 renderer | medium |
| C7 | One master volume | 9c6914da | **Built 2027-01-02**, row 18 above | - |

Already ours: replay pause, speed and seek; camera tilt (Options, Extras); scroll speed; sound that follows a changed output
device; borderless; map search and favourites; key editor; frame rate, clock and money per minute on screen; saves newest first.

Looked at and dropped:

| Idea | Why |
|---|---|
| Fewer freezes (loading things early) | It does not fit the lag that was measured |
| Brutal AI, a smarter skirmish brain | Missions do not use the skirmish AI, they follow the map's scripts |
| Taking over a replay | Missions record no replays. Automatic saves came instead |
| Building debris, turning tank wheels | Need Remastered's art files |
| Sentry Drone fix, map search, weapon-fire crash fix | Already in our build |

## Before you start

1. **The user's rule for every new idea:** its own branch, its own on/off row in Field Desk, and pictures to the user before
   anything is installed. Installing, merging into `vanguard-mods-list` and pushing `main` each wait for the user's word.
2. **Branch off the installed build.** Read `C:\dev\GeneralsX-run\BUILD.txt`, do not trust this file: the installed build moves often.
3. **Worktrees** only in `.claude\worktrees\` of the project, never beside it. Search with `rg`, never `grep`.
4. **Never merge or stage a `-probe` branch.** It carries the step player for the hidden test.
5. **Do not install a game build yourself.** Make builds with 60 and 30 steps of the same commit, check that both load a save and
   that the switch sweep says `SWEEP OK` (everything off, then everything on; a new switch is a new line in the skill's
   `switches.txt`). Then send `vanguard-mod-manager`: branch and commit, the run ids of both builds, the `SWEEP OK` line, what is
   new, and what the user said about installing. That chat not open? Tell the user. Add-ons and Field Desk are not part of this.
6. **Hidden test:** skill `vanguard-hidden-test`. One run at a time, and only with 5 GB of memory commit free. If the game is
   already running, wait: it is the user's match or another chat's test.
7. **Never install Remastered on this PC.** Its source is read on GitHub only.
8. **This repo is public:** no game pictures, no machine or personal names.

## Learned the hard way

| Topic | Fact |
|---|---|
| Fog of war | Never ask `getShroudedStatus` for a computer player: it takes the local player's fog pictures. `isAnyCellClearForPlayer` only reads |
| Who hit me | The engine's last-damage note is overwritten by every self-repair. Fair eyes keeps its own (`gxGetLastHitter`) |
| Saving | Code that calls `saveGame()` itself must also call `appendBuildTrailer()`, or the save is refused on load |
| Native renderer | It does not start with `d3d9.textureMemory` in `dxvk.conf`. Field Desk works around it; leave the old game's file alone |
| Native renderer | Slower than Classic by itself: 13 % and 28 % in two runs |
| Fire in Chaos | Its fire pictures are grey, so our code adds the orange. The particle limit is always full in a big base |
| Fuel air bomb in Chaos | In a real drop the gas's own ignite and explode effects are never shown, only the parachute's `FX_FuelAirBombExplosion`. Our bomb runs on its own clock from there (1.1 s) |
| Hidden test | A bomb put on the map by hand shows no effects at all. Call the bomber instead (`drop` in the step player of `big-blasts-probe`) |
| Measuring FPS | Separate runs of one scene differ too much. Freeze the battle and switch the effect within one run |
| Win conditions | A Demo Trap or a sentry gun can count as a building and hold up a mission's win |
| `GXUserKeys.ini` | An unknown action name in it stops the game from starting |

- A hidden run can write the game's sound to a file: `-Sound` of `hidden_run.ps1`. `-noaudio` does nothing in release builds; until
  2027-01-02 every hidden run opened the real speakers. The runner now uses OpenAL Soft's "null" driver.
- A test battle needs a real enemy: `players` first. Player 1 is a neutral civilian in save 44, and nobody shot.

## Where the code is

Fork `Broo37/GeneralsVanguard`, on this PC `C:\dev\gx`. Rule tests are in `tests\gx` and run before each GitHub build.

| Feature | Start reading at |
|---|---|
| Battlefield looks | `GXBattlefieldLooks.h` (all switches), `W3DRemaster*.cpp` |
| Toxin fog | `W3DRemasterGasFog.cpp` (where the fog goes), `GXRender\Device\GxNativeFog.cpp` and `shaders\gx_fog_*` (drawing) |
| Big explosions | `W3DRemasterBigBlast.cpp` (which bomb, which old particles give way), `W3DRemasterFuelAirMath.h` (its life), `shaders\gx_fog_blast.frag` (drawing) |
| Favourite maps | `GXFavouriteMaps.h`, `SkirmishMapSelectMenu.cpp` |
| Skidding planes | `GXPlaneSkid.h`, `JetSlowDeathBehavior.cpp` |
| Automatic saves | `GXAutoSave.h`, `GXAutoSave.inl`, `XferSave.cpp` |
| Fair eyes | `GXFairEyes.h`, `PartitionFilterGXSeen` in `PartitionManager.cpp`, `getNextMoodTarget` in `AIUpdate.cpp` |
| GLA06 win | `tools/trap_win.py`, `build_gla06_win.py`, `docs/gla06-win-fix.md`, all on branch `gla06-win` |

Log lines to look for: `[GXLOOKS]`, `[GXFAIR]`, `[GXNATIVE]`.

## Watching Remastered

Last looked: 2027-01-01, source at `ce08826` (2027-01-01), game 1.1.0 (2026-12-31). Taken so far: rounds one and two from
`4e8db2b`, the parked flamethrower from `4793112`, the fuel air bomb from `ce08826`. To see what is new, without downloading anything:

```powershell
gh api "repos/DoMiNaToRuk2/ZeroHourRemastered-Engine/compare/ce08826...main" --jq '.commits[].commit.message | split("\n")[0]'
```

Source: [ZeroHourRemastered-Engine](https://github.com/DoMiNaToRuk2/ZeroHourRemastered-Engine) by DoMiNaToR and the 0 Hour Remastered
contributors, GPL-3.0 with EA's terms. Keep the notices in the `W3DRemaster*` and `Remaster*` files.

## Open housekeeping, on the user's word only

- Merge `gla06-win` into `main` after the full test suite, then push.
- Push `vanguard-mods-list`. It carries other chats' rows too.
- Remove this chat's `-probe` branches, `big-blasts-shaders` (it only compiles shaders) and its merged worktrees.

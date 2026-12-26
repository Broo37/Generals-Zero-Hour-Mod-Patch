# What to borrow from Zero Hour Remastered for our Vanguard build

Written 2026-12-26 by the claude-personal chat. **Status: all ten items are handled and pushed to the fork: nine are built,
one was already in Vanguard. Nobody has seen any of it in a match. Not staged and not merged: that is claude-team's part.**

The user, 2026-12-26: "build them bro, let we complete it all test it, then make md about this so Claude-team account that
work on merged it to our vanguard".

## Handover to claude-team

**What to check:** fork branch `battlefield-looks`, commit `c2df25f`, on top of `try-all-reforged-objectives` `b9c79e2`:

```bash
git -C C:/dev/gx diff b9c79e2 c2df25f
```

Two commits: `febc3e5` = the nine that only draw, `c2df25f` = the busier enemy AI, the only one that touches a match.
To leave the AI out, take `febc3e5` alone. About 10,500 lines, but some 10,000 of them are Remastered's own files or the
test; the changes to files we already had are small. Read those first:

```bash
git -C C:/dev/gx diff b9c79e2 c2df25f --diff-filter=M
```

**The pair to stage** (both of commit `c2df25f`):

| Steps | Folder | exe SHA-256 starts |
|---|---|---|
| 60 | `C:\dev\gx-artifacts\51889845637\generalszh-win64` | `AC91CCDF` |
| 30 | `C:\dev\gx-artifacts\51889849665-30steps\generalszh-win64` | `279D0341` |

**Then,** with the game closed: check the code, back up the staged pair, `tools\vanguard_exe\stage.ps1 -Build <60> -Build30 <30>`,
copy the Rajdhani font back, and tell the user which checks B1 to B12 to play. This pair also holds everything from
[vanguard-borrow-from-reforged.md](vanguard-borrow-from-reforged.md), so the checks R1 to R21 there can be played on it too.
If `try-all` has moved past `b9c79e2`, merge it in and build again first.

**Photo mode** (`photo-mode` `289fbe0`, another chat's work, same base) clashes with this branch in one file, `InGameUI.cpp`:
both add code there, so keep both sides. The rest merges by itself (tried 2026-12-26, nothing merged or pushed).

**Worktree:** `C:\dev\gx\.claude\worktrees\battlefield-looks`.

## The ten

Each has its own switch in `GXHud.ini`, read once when the game starts. No line = the default.

| # | What the player sees | Switch | Default |
|---|---|---|---|
| 1 | Battle scars: scorch marks of 16 shapes that stay for 15 minutes | `BattleScars` (also `BattleScarsSeconds` 900, `BattleScarsMax` 1500) | on |
| 2 | Burning wrecks: hulks char, glow and smoulder | `BurningWrecks` (2 = a log line for each) | on |
| 3 | Craters from big blasts | `Craters` | on |
| 4 | Shockwave rings: a dust ring runs out from the biggest blasts | `ShockwaveRings` | on |
| 5 | Tank deaths: the turret flies off, fire, small blasts after | `TankDeaths` (2 = a log line for each) | on |
| 6 | Dust, or spray over water, under low helicopters | `HelicopterDust` | on |
| 7 | Wakes behind boats and splashes in water | `WaterWakes` | on |
| 8 | Rain, and softer snow | `Rain` (0 off, 1 some maps, 2 every map without snow), `BetterSnow` | rain **off**, snow on |
| 9 | Busier enemy AI: an idle skirmish AI builds one more allowed team | `BusierEnemyAI` | **off** |
| 10 | Sentry Drone fix | none | Already in Vanguard, nothing built |

- **Rain is off** because mode 1 picks maps by name, and the names of our mission copies do not tell a desert from a green map.
- **The AI is off** because it makes the enemy stronger, and that is the user's call. It never runs in a game with other people,
  nor in the replay of one. A skirmish replay needs the switch as it was when the game was played.
- **10:** `Locomotor::rotateObjAroundLocoPivot` already writes `*relAngle = 0.0f` where Remastered had to add it.

Preview, painted by the real code of 1, 3 and 4: `previews/vanguard-battlefield-looks-1.png`. The brown ground in it is made up;
it is not a picture of the game.

## Changed for Shockwave Chaos

Remastered was made for the plain game. Checked against Chaos v49's own files (995 effect lists):

- **Nuke tank shells** are named like the nuke missile's effect, so every shot would have drawn the giant ring. The big ring now
  also needs a burn mark of 150 or more, or a very strong camera shake.
- **Big Chaos bombs** that no list names get a ring from the size of their burn mark and shake.
- **Chaos's own helicopters** (Little Bird, Hind, MI8, Sky Crane, Medic, Dragonfly, Heli Train) raise dust. Kirovs do not.
- After that: 237 effects leave a scar, 236 a crater, 63 a ring. To print the whole list again, give the host test's exe the effect file.

## Worth a hard look

- `W3DScene.cpp`, `renderPreparedObject` (2): a wreck's scene lights are dimmed while it is drawn and put back after. Those lights
  are shared, so such wrecks are kept off the collection worker (`gxCollectRun`, `!p.wreckLit`).
- `BaseHeightMap.cpp`, `HeightMap.cpp`, `FlatHeightMap.cpp` (1, 3, 4): scars take over the game's scorch drawing, and craters and
  rings are drawn right after it. Look for ground, roads, bibs or water drawn wrongly after it, and for alt-tab.
- `FXList.cpp` (1, 3, 4): the end of `doFXPos` and `doFXObj` tells the drawing side about a blast. `m_looks` is swapped with the
  effects, so what a `map.ini` changes is undone after the match.
- `W3DTankDraw.cpp`, `W3DTankTruckDraw.cpp`, `W3DTruckDraw.cpp`, `W3DModelDraw.cpp` (5): called when a drawing goes away. They
  must do nothing while a match is being cleared or on a sold or loaded unit.
- `W3DScene.cpp`, `Flush` (6, 7, 8): new drawing between the water and the see-through objects, and before the particles.
- `AISkirmishPlayer.cpp`, `selectTeamToBuild` (9): with the switch off it must go straight to the old code.
- **The simulation id changes,** as some of the touched files count for it. The build is offline only, but expect the
  "made by another build" question when loading an old save.

## Left out, and why

- **The 3D nuke cloud, bloom on the big bombs, clouds, grass, night lights, new water, aurora:** they need Remastered's Direct3D 11 renderer.
- **Remastered's charred turret models** are in an art pack we do not have. Ours throws a copy of the tank's own turret.

## Checks

Done, 2026-12-26:

- `tests/gx/battlefield_looks_core_test.cpp`: names, sizes, limits and Chaos cases. Passed here; GitHub runs it before each build.
- Chaos's effect lists and aircraft read through the rules, see above.
- Threads, by reading the source: the new drawing runs on the main thread.
- GitHub builds: both green (runs `51889845637` and `51889849665`).
- Load check without a window: passed, 60 and 30: each starts with Chaos and loads `00000044.sav` (13 and 12 s), no crash report. The log
  shows scars and craters switched on and a first crater from a tank shell. It ran only about 2 s after the load and draws nothing.

**None of this shows how it looks or what it costs in frame rate.** Only a match does.

In game, by the user:

- B1. Any battle: scorch marks stay, in different shapes, and do not flicker or float on hills.
- B2. A big strike (nuke, MOAB, SCUD Storm): a crater, a dust ring running out once, a big scar.
- B3. Nuke tanks firing: **no** giant ring at each shot.
- B4. Tanks destroyed: some turrets fly off, fire, small blasts. Sold units and buildings: nothing. Trucks: smaller, no turret.
- B5. Wrecks darken and smoulder, then clear away as before. Units next to them keep their normal colours.
- B6. A Chinook, Comanche and a Chaos helicopter landing or hovering low: dust; over water: spray. Jets and Kirovs: none.
- B7. A map with water: wakes and splashes lie on the water, not above it or on the shore.
- B8. A snow map: softer snow, no slower than before.
- B9. `Rain = 2`: rain looks right, does not cover the interface, then back to 0.
- B10. Alt-tab out and back, save and load, then a second match: ground, roads, water and marks still right, no marks from the
  match before.
- B11. Frame rate in a big late fight, with these on and with all set to 0. If it drops, switch off one at a time.
- B12. `BusierEnemyAI = 1` in a skirmish: the enemy keeps sending teams after its waves run dry, and its base still gets built.

## Not done

- No Field Desk rows. Wanted: one per switch above, with rain as off / some maps / every map.

## Source and credit

- [ZeroHourRemastered-Engine](https://github.com/DoMiNaToRuk2/ZeroHourRemastered-Engine), v1.0.4, commit `4e8db2b`, by DoMiNaToR
  and the 0 Hour Remastered contributors. GPL-3.0 with EA's terms, as is Vanguard: keep the notices in the `W3DRemaster*` files.
- What our engine gives those files in place of theirs: `Core/GameEngine/Include/GameClient/GXBattlefieldLooks.h`.
- Log lines start with `[GXLOOKS]`.

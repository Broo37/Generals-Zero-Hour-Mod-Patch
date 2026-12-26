# What to borrow from Zero Hour Reforged for our Vanguard build

Written 2026-12-25. **Status (2026-12-26): the list is complete. 1, 2, 3, 5, 6, 7, 8 and 9 are written and pushed to the fork; 2 and 3 are proven by
a before and after run without a window, 6 and 8 by orders given in a loaded save without a window, 7 by pictures it took of a
loaded save; 1, 5, 8 and 9 were played with keys and clicks in a loaded save and looked at in pictures (S7). Still never tried: the
click of 6. The user has played none of it yet. 4 is not needed.
Not staged: the claude-team account checks the work and stages it (the user's plan, 2026-12-26).** See the handover.

## Handover to claude-team

The user, 2026-12-26: "i plan to make our work complete then checked by claude-team, let them staged it bro".

**`try-all` has moved on (2026-12-26, 09:40): `d9e8150` adds the objective list (another chat's work).** The pair to stage
has it too, and item 7 on top: `photo-mode` `9b34d7a` = `try-all-reforged-objectives` `b9c79e2` + item 7, photo mode;
`b9c79e2` = `1db03a9` + `d9e8150`. The only clash was two `#include` lines side by
side in `InGameUI.cpp`, both kept. Our own work to read is `1db03a9`, as below, and item 7; the objective list has its own checks
(O1 to O6 in `docs/chaos-desk.md`). If `try-all` is past `d9e8150` when you read this, merge it in and build again first.

**What to check:** fork branch `try-all-reforged-patrol`, commit `1db03a9`, against the staged `try-all` `b3ee8eb`:

```bash
git -C C:/dev/gx diff b3ee8eb 1db03a9   # items 1, 2, 3, 5, 6, 8 and 9
git -C C:/dev/gx diff b9c79e2 9b34d7a   # item 7, photo mode
```

**Already looking at an older one?** That work still counts, each is the one before plus one item: `20fa7e0`
(`try-all-reforged`), then `619490f` (`try-all-reforged-fog`) = + item 6, orders into the fog, then `1db03a9` = + item 8,
patrol routes. So only this is left to read:

```bash
git -C C:/dev/gx diff 20fa7e0 619490f   # item 6
git -C C:/dev/gx diff 619490f 1db03a9   # item 8
```

**The pair to stage** (both of commit `9b34d7a`, green 2026-12-26; each loads `00000044.sav` with no window and no crash
report, but that run draws nothing, so it says nothing about the look):

| Steps | Folder | exe SHA-256 starts |
|---|---|---|
| 60 | `C:\dev\gx-artifacts\51893801808\generalszh-win64` | `3F5BC6F4` |
| 30 | `C:\dev\gx-artifacts\51893806595-30steps\generalszh-win64` | `7FD4B9E1` |

To stage without photo mode, use the pair of `b9c79e2`: 60 = `C:\dev\gx-artifacts\51885771880\generalszh-win64`
(`33B2DD86`), 30 = `C:\dev\gx-artifacts\51885775516-30steps\generalszh-win64` (`8310C97B`).
To stage without the objective list, use the pair of `1db03a9`: 60 = `C:\dev\gx-artifacts\51884379629\generalszh-win64`
(`4A351523`), 30 = `C:\dev\gx-artifacts\51884383533-30steps\generalszh-win64` (`BB82B69F`).
To stage without item 8, use the pair of `619490f`: 60 = `C:\dev\gx-artifacts\51875181545\generalszh-win64`
(`A623E94A`), 30 = `C:\dev\gx-artifacts\51875185957-30steps\generalszh-win64` (`CCEBBDEF`).
To stage without 6 and 8, use the pair of `20fa7e0`: 60 = `C:\dev\gx-artifacts\51866634964\generalszh-win64`
(`0A4CEC18`), 30 = `C:\dev\gx-artifacts\51866638735-30steps\generalszh-win64` (`DA27F4F4`).

**Worth a hard look:**

- `GXAimRings.h` (9) sends its own triangles to the graphics card, in the middle of the terrain's drawing
  (`W3DWaypointBuffer::drawWaypoints`). Look for anything drawn wrongly right after it (building bibs, water, bridges).
  Its small picture (`edgePicture()`) is made the same way as the range rings' dash picture; by the source it is never
  thrown away for being unused.
- `InGameUI.cpp`, `setRadiusCursor` and `handleRadiusCursor` (9): the game switches the circle off and on at every mouse
  move; `GXAimCircle::start` treats that as the same aiming for 250 ms.
- `GXLoadUpKey.h` (5): it changes the selection, sends orders and puts the selection back.
- (7) `GXPhotoMode.inl`, `Translator`: it sees every key and mouse message before the rest of the game, also while photo mode is
  off. Look for a key or a button that could stay stuck. `W3DView.cpp`, `gxPhotoFrame`: it switches the global
  `m_drawEntireTerrain` on and puts it back. `W3DScene.cpp`, `Visibility_Check`: what it hides.
- Patrol routes (8) and orders into the fog (6) are the two items that add to the rules of a running match.
- (8) `AIStates.cpp`, `AIAttackMoveToState::update`: the end of a leg sends a patrol to its next point instead of ending the
  attack move. `AIUpdate.cpp`: `gxClosePatrol`, `gxOnPatrol`. A closed route sits in the unit's ordinary list of points with
  its first point once more at the end; only that marks a patrol, so look for another way such a list could come about.
- (8) `W3dWaypointBuffer.cpp`: draws the round of selected patrols without the waypoint key.
- (6) `GameLogic.cpp` (`gxFogEndOfFrame`, just before the
  destroyed objects are cleared away), `Object.cpp` (`onDie`) and `GameLogicDispatch.cpp` (attack, dock, special power at an
  object); the code is at the end of `ActionManager.cpp`. Look for a way it could tell the player what the fog hides.
- `W3DGhostObject.cpp`, `loadPostProcess` (6): after a load it makes the dark pictures of buildings clickable.
- `Drawable.cpp`, `gxDrawFactoryPictures` (1): its cached texts must all be let go at the end of a match.

**Then stage it,** with the game closed: back up the staged pair, `tools\vanguard_exe\stage.ps1 -Build <60> -Build30 <30>`,
copy the Rajdhani font back, and tell the user which checks R1 to R27 to play. Afterwards `try-all` can go on from
`photo-mode`, which holds everything; otherwise the next combined build drops them.

**Not done:** no Field Desk rows for `FactoryPictures`, `AimCircles`, `FogOrders`, `PatrolRoutes` and `PhotoMode` (all in `GXHud.ini`, all on by default).

**You can look at the game without a window on the user's screen:** use the project skill `vanguard-hidden-test`
(`.claude\skills\vanguard-hidden-test`, both accounts have it). It plays a build on an invisible Windows desktop, with keys, clicks and
pictures from a text file. A build that has all of this list plus the step player is ready: `C:\dev\gx-artifacts\51899817162-probe`
(branch `step-player-probe`, never merge or stage it).

Zero Hour Reforged ([zerohour.gg](https://zerohour.gg/)) is another 64-bit build of EA's released source, by
olcayseygan. Its code is public: `https://github.com/olcayseygan/CnCGeneralsZH-Reforged`. What follows comes from its
`CHANGELOG.md` and source at commit `959203c` (2026-12-25), compared with our fork's source (`C:\dev\gx`, Vanguard
0.9.96). Only part of the changelog was read in full, so there may be more worth taking.

## The list

Sizes are guesses from reading, not from trying.

| # | What | What the player gets | Size |
|---|---|---|---|
| 1 | Factory pictures | A picture over each of your buildings of what it is making, a progress bar, "x8" for a run in the queue; a charging superweapon gets one with its seconds | Medium |
| 2 | Save/load fix | Team members keep their order after a load | Small |
| 3 | Bad map script fix | A script line naming an unknown unit kind is switched off; today it throws while the map loads | Small |
| 4 | Evacuate on the spot | Everyone gets out where the transport stands, no second click (an option; Alt does the other way) | Small |
| 5 | Transport comes to you | Click a soldier and the Humvee or Chinook goes to them; Ctrl+V loads everyone up | Medium |
| 6 | Orders into the fog | Attack, capture or gather at a building seen earlier but fogged now | Medium |
| 7 | Photo mode (BUILT) | Free camera with the interface hidden | Medium |
| 8 | Patrol routes (BUILT, with Alt) | Shift-click the first point of a route again and the units loop it | Medium |
| 9 | Moving aim circles | Asked by the user from a video (`Ge1JaWm8MWs`, at 2:40 and 4:00): the guard circle in gold, and the same movement for every other circle you aim with | Medium |

Suggested first round: 1, 2 and 3.

## Progress

2026-12-25, by the claude-personal chat. Fork `Broo37/GeneralsVanguard`, one branch per change, each off `95560b4`:

| # | Branch | Commit | State |
|---|---|---|---|
| 1 | `factory-pictures` | `78f8d8e` | Written; layout and text rules tested on GitHub (run `51798569605`, passed); seen in a loaded save (S7) |
| 2 | `team-order-load` | `eeb906e` | Tested (S2): works |
| 3 | `script-unknown-kind` | `638845c` | Tested (S3): works |
| 4 | none | | Dropped: Vanguard's Evacuate already empties the transport on the spot; the "asks where" click it switches off is Reforged's own |
| 9 | `aim-circles` (off `try-all` `b3ee8eb`) | `117b277` | Timing, shapes and colours tested on GitHub (run `51866553993`, passed), which also drew `previews/vanguard-aim-circles-3-real-code.png` with the real code; seen in a loaded save (S7) |
| 5 | `load-up-key` (off `guard-close-key`) | `63422e4` | Seating rule tested on GitHub (run `51807409784`, passed); the key tried in a loaded save (S7) |
| 6 | `fog-orders` (off `try-all` `b3ee8eb`) | `ffb5577` | The rule tested on GitHub (run `51874049780`, passed); the orders tested in a loaded save (S4); the click never tried in a match |
| 7 | `photo-mode` (off `try-all-reforged-objectives` `b9c79e2`) | `9b34d7a` | The camera rule tested on GitHub (run `51890092893`, passed); flown and photographed in a loaded save (S6); the real mouse never tried |
| 8 | `patrol-routes` (off `try-all` `b3ee8eb`) | `66285a6` | The rule tested on GitHub (passed); patrols tested in a loaded save (S5), the clicks and the drawn route too (S7) |

- **With everything:** branch `photo-mode` (`9b34d7a`), worktree `C:\dev\gx\.claude\worktrees\photo-mode`. Builds: see the handover.
  The branch `photo-mode-probe` is the throwaway test of S6: never merge it.
- **With items 6 and 8:** branch `try-all-reforged-patrol` (`1db03a9`) = `try-all-reforged-fog` + `patrol-routes`, worktree
  `C:\dev\gx\.claude\worktrees\try-all-reforged-patrol`. Builds: see the handover. The branch `patrol-routes-probe` is the
  throwaway test of S5: never merge it.
- **With item 6:** branch `try-all-reforged-fog` (`619490f`) = `try-all-reforged` + `fog-orders`, worktree
  `C:\dev\gx\.claude\worktrees\try-all-reforged-fog`. Builds: see the handover. The branch `fog-orders-probe` is the
  throwaway test of S4: never merge it.
- **Test build:** branch `try-all-reforged` (`20fa7e0`) = the staged `try-all` `b3ee8eb` + the five. It has its own
  worktree `C:\dev\gx\.claude\worktrees\try-all-reforged`; `try-all` itself was not touched. Merge the five branches
  into `try-all` when the next combined build is made, or go on from `try-all-reforged`.
- **Builds without 6 (1, 2, 3, 5 and 9), commit `20fa7e0`:** see the handover.
- **Older builds (1, 2, 3 and 5), commit `ed3c8f3`:** both green 2026-12-25.
  60 steps: `C:\dev\gx-artifacts\51807416419` (exe `B8F1732D`). 30 steps:
  `C:\dev\gx-artifacts\51807421705-30steps` (exe `C46FBF7E`).
- **Older builds (1, 2, 3):** both green 2026-12-25, commit `0eb352b`, source id `ZH=0x364701BC G=0x8F0C882D`.
  60 steps: `C:\dev\gx-artifacts\51798574276` (exe `DF6A0F25`). 30 steps:
  `C:\dev\gx-artifacts\51798580071-30steps` (exe `C4BCE244`). The exe is in the `generalszh-win64` folder of each.
- **Not staged.** claude-team stages after its check, with the game closed: the pair, with
  `stage.ps1 -Build <60> -Build30 <30>`, then copy the Rajdhani font back.

How 1 works: over your own finished buildings (or the watched player's) a dark frame in the player's colour holds the
button picture of what is being made, a green bar under it, and "x8" for a run of the same unit. A power with a public
timer that is still charging gets its own frame with the time left ("4:05"); a building doing both shows two side by side.
Reforged's frame pictures are not used. On by default; `FactoryPictures = 0` in `GXHud.ini` turns it off. There is no
Field Desk row yet. Rules: `GXFactoryPicture.h`; drawing: `Drawable.cpp`, `gxDrawFactoryPictures`.

How 5 works: Ctrl+V. Reforged's way (transport selected, click a soldier) is not possible here, because that click selects
the soldier. Soldiers only: each gets into the nearest transport of yours with a free seat, at most about a screen away
(600 units); nearest pairs first, and never a Chinook that is bringing in supplies. Transports selected too: only those are
used, any unit that fits rides, and they drive or fly to the middle of their riders, who walk to meet them. It only sends
orders the game already has (select, move, enter), so saves and replays are not affected. The key is `GXLoadUpKey` in
`CommandButtonHotKeys.ini` and shows up in the key list. Rule: `GXLoadUp.h`; key: `GXLoadUpKey.h`, `MetaEvent.cpp`.

How 9 works: the game has 29 circles for aiming (guard, General's powers, superweapons, area weapons like the Helix bomb or
mine clearing). Each now gets a thin ring that closes in and breathes, ticks that turn slowly, four brackets that sway and
four arrows. On the click the brackets snap in, the ring flashes thick and it all fades in 1.2 seconds. Guard is gold
(`#FFC43C`, the user's pick) with a shield in the middle. Every other circle keeps the colour the game or mod gives it, a
little brighter, and its own picture (nuke sign, bombs, radar) small in the middle, so powers are still told apart. While
units that guard are selected, a faint gold ring shows the spot they hold, up to 6 spots. The double-click guard flashes too.
Display only: no order, save or replay changes. `AimCircles = 0` in `GXHud.ini` gives the old still circles back. Not
touched: the circles the game leaves on the ground after a strike is ordered, and the red rings of our strike warning.
Rules and shapes: `GXAimCircle.h`; drawing: `GXAimRings.h`; hooks: `InGameUI.cpp`, `CommandXlat.cpp`, `GUICommandTranslator.cpp`.

How 6 works: a building that the fog has taken back still stands there as a dark picture. A click on it used to be a click
on the ground; now it is the order it would be in sight: gather at a supply pile, attack an enemy, else capture, and the
capture button works on it too. The cursor and the choice go by the picture alone (whose it was, supplies in it, men seen
inside), so they never tell that the building has changed since. The order carries the spot. If the building is gone or no
longer fits, the units go to the spot: whoever was to attack fights their way there, a jet drops one load, the others move. The same
happens when a building falls unseen while they are on the way; if any of your units sees it fall, everything is as before.
`FogOrders = 0` in `GXHud.ini` gives the old click. The save format is unchanged. Limit: the memory of the picture is not in
the save, so after a load it is taken from the building as it stands then; a building already gone by then stays a
click on the ground, and one that changed hands unseen is judged as it is now. Rule: `GXFogRule.h`; the rest: `GXFogOrder.h`,
`ActionManager.cpp` (end), `CommandXlat.cpp` (`gxOrderInFog`).

How 8 works: hold Alt and click the points of a route, as before; Alt-click the first point once more and the route is
closed ("Patrol route set"). Two points are a back-and-forth patrol, three or more a round. Any other order ends it. Reforged
hangs this on its Shift order queue, which Vanguard does not have, so ours stands on Vanguard's own Alt routes. A patrol is an
attack move that sets off for its next point whenever one is over, so units stop for the enemies they meet and go on after
that; unarmed ones just go round. A point out of reach costs 3 seconds a round. While patrols are selected their round is
drawn, without the Alt key too; in Alt mode the first point stays in sight after it is passed. The save format is unchanged
and a patrol goes on after a load. `PatrolRoutes = 0` in `GXHud.ini` makes the closing click one more waypoint. By the source,
not tried: a jet that is out of ammo flies home and its patrol is over. Rule: `GXPatrolRule.h`; the rest: `AIUpdate.cpp`,
`AIStates.cpp`, `CommandXlat.cpp` (`gxClosesPatrol`), `GameLogicDispatch.cpp` (`onAddWaypoint`), `W3dWaypointBuffer.cpp`.

How 7 works: Ctrl+P, in a mission, a skirmish or a replay. The interface, health bars, rings and cursor go, the battle stands
still and the camera flies free over the whole map. Mouse: look. W A S D or arrows: fly. E and Q (or Page Up and Page Down): up and down.
Wheel: zoom. Shift fast, Ctrl slow. Space lets the battle run or stops it. F12 takes the picture (Ctrl+F12 a PNG); the help text at the
bottom is never on it. H shows the help. Esc or Ctrl+P: back to the player's own camera, which never moved. The fog of war
stays. A map that switched its sky off gets it back in photo mode only. A mod's range and repair circles go too: they are objects marked
`FS_FAKE` and `CLICK_THROUGH`, and Chaos' `AirpadRepairDecal` hangs as a brown sheet over the whole map, about 2000 up. Ends by
itself for a menu, a film scene or the end of the match. Not while playing against people. No order, save or replay changes.
`PhotoMode = 0` in `GXHud.ini` turns it off; the key is `GXPhotoModeKey` in `CommandButtonHotKeys.ini` and in the key list. Rule:
`GXPhotoRule.h`; the mode: `GXPhotoMode.h`, `GXPhotoMode.inl`; the camera: `W3DView.cpp` (`gxPhotoFrame`, `gxPhotoAim`).

### Checks

Without a window, 2026-12-25, old = the staged `b3ee8eb`, new = `0eb352b` (60 steps), the user's own data folder not used
for S2 and S3 (`GX_USERDATA_DIR`):

- S1. Passed for the 60 build: save `00000044.sav` loads, no crash report. The newest pair
  (`ed3c8f3`, 60 and 30) loads it too, and the key list has Load up on Ctrl+V.
- S2. (2) Passed. `00000044.sav` loaded and saved again at once: the old build changed the order of 3 of its 11 teams (13,
  489 and 549 units), the new one kept all 11.
- S3. (3) Passed. A copy of `00000031.sav` with `SELECTABLE` misspelt in 3 script lines of its map: the old build fails to
  load it and closes, the new one logs 3 `[GXSCRIPT] unknown kind of object` lines and loads it. (`-file <map>` does
  nothing in a release build, so a save was used.)
- S4. (6) Passed, 2026-12-26. Save `00000044.sav` in a throwaway build (`fog-orders-probe` `acc26a2`, 60 steps) that puts four
  buildings on spots out of sight and gives the orders itself, as the click would. Attack: a tank sets off for the building.
  Capture: Black Lotus ignores the old order and takes the new one. Gather: a Chinook sets off for the pile. Building gone before
  the order: tank and Comanche fight their way to the spot. Building falls unseen on the way: tank, Black Lotus and Chinook
  go on to its spot. Not covered: the mouse click and cursor, a jet's one load, Rangers, arriving at the building, and a
  dark picture after a load.
- S5. (8) Passed, 2026-12-26. Save `00000044.sav` in a throwaway build (`patrol-routes-probe` `96e3e6b`, 60 steps) that makes a
  Crusader, a Comanche and a Chinook and gives the waypoints and the closing order itself, as the clicks would. All three go
  round (4, 7-8 and 7 legs in 23 s). The same route left open: the tank stops at the last point, as before. A move order ends
  the patrol. Saved in the middle of it and loaded: all three go on. Fights, away from the base: the Comanche stops for a
  Battlemaster and for a Rebel, kills it and goes on; the Crusader shot at the Rebel too, in one run of two, and drove past the
  Battlemaster. Point out of reach: a tank stood still there for over 11 s (seen in the build before, `05343fcc`); now it
  gives up after about 3 s and finishes its round. Not covered: the Alt clicks, the text, the drawn route, big groups,
  soldiers, jets.
- S6. (7) Passed, 2026-12-26. Save `00000044.sav`, drawn on an invisible desktop, in a throwaway build (`photo-mode-probe`, 60 steps)
  that sends the keys itself. In: the battle stands still, same view. S and Q fly, the wheel zooms, Space runs and stops the battle, F12
  takes clean pictures, Esc brings back the same camera, zoom and speed and does not open the menu; the next Esc does, and Ctrl+P does
  nothing while the menu is open. Seen in the pictures: help text, sky, low and high shots, the interface back afterwards. The keys
  were tried with the first build (`289fbe0`), the pictures looked at again with the last (`9b34d7a`). Not covered: turning with the
  real mouse, Shift and Ctrl, Alt+Tab, a replay.
- S7. (1, 5, 8, 9) Passed, 2026-12-26. Save `00000044.sav`, `9b34d7a` with the step player, keys and clicks sent the way the real ones
  come in, every picture looked at. (1) War Factory "x5", Barracks "x8", Arms Dealer "x3" with their bars, Scud Storms counting down from
  4:59; readable at 2560x1600. (9) Guard Close (Ctrl+G), Spectre, MOAB, Scud Storm: own colours, own symbols, they follow the hills,
  buildings and units stand over them; guard: a flash on the click, then the faint ring; right click: gone; ground and bibs look normal
  after. (8) Alt and three clicks, a click on the first point: "Patrol route set", the round drawn (once for a group), three tanks drive
  it, a move order ends it for the one it was given to. (5) Ctrl+V: three Rangers into the Humvee beside them; with a far Humvee selected
  it drives over and takes its two. Nothing had to be changed. Pictures: `previews/vanguard-factory-pictures-ingame.png`,
  `vanguard-aim-circles-4-ingame.png`, `vanguard-patrol-route-ingame.png`. Not covered: an upgrade's picture (R2), the other circles, the
  frame rate (R5, R13), Chinooks, the click of 6.

In game, by the user:

- R1. A War Factory with several of one tank queued: picture, filling bar, "x" number.
- R2. A building researching an upgrade shows the upgrade's picture.
- R3. A charging superweapon: its picture and a countdown that agrees with the timer list. Ready: the picture goes away.
- R4. Size and place are okay at 2560x1600, near and zoomed out; nothing over enemy buildings.
- R6. Soldiers selected, a Humvee near: Ctrl+V, they get in; more soldiers than seats: the rest take the next one.
- R7. Soldiers and a far Humvee selected: Ctrl+V, it drives to them. The same with a Chinook: it flies over and lands.
- R8. After Ctrl+V the selection is still the same and a move order still works. No seat: a line of text says so.
- R9. Guard (G) with some tanks: the gold circle follows the mouse and moves; click: it flashes and fades. Hills: it follows
  the ground. Buildings and units stand over it.
- R10. Select those tanks again: a faint gold ring round the spot they guard. A move order: it is gone.
- R11. A few powers and superweapons: own colour, own symbol in the middle, a flash on the click, the right size (the strike
  lands inside the ring). Right click to cancel: no flash.
- R12. After R9 and R11: ground, water, bridges and building edges look normal, also after switching to the desktop and back.
- R13. The frame rate while aiming feels the same with `AimCircles = 0` and without it.
- R14. Scout an enemy building, leave, wait for it to go dark. Tanks selected, mouse over the dark picture: the attack cursor;
  click: they drive there and attack it.
- R15. The same with Rangers that can capture (or Black Lotus), and with a Chinook or supply truck at a dark supply pile.
- R16. Destroy a dark building with a power or artillery while tanks are on the way to it: they go on to the spot.
- R17. Load a save and do R14 again. Then dark buildings of your allies, and dark ground without a building: a click there is a
  move, as before.
- R18. Some tanks: hold Alt, click three points, Alt-click the first again: "Patrol route set", they go round and round.
- R19. Let go of Alt with them selected: the round is drawn on the ground. A move order: it is gone and they stop patrolling.
- R20. An enemy near the route: they stop, fight, and go on. Do they stray too far after it?
- R21. A bigger group, and aircraft: no pile-up at the points. Save, load: they still patrol.
- R22. Ctrl+P in a match: the interface goes, the battle stands still. The mouse turns the view smoothly, all the way round, and it does
  not drift when the mouse lies still.
- R23. W A S D, E, Q, wheel, Shift, Ctrl: is the speed right, near the ground and high up?
- R24. F12: "Picture saved", and the picture in the Screenshots folder has no text on it.
- R25. Space: the battle runs and the camera stays free. Space again: it stops.
- R26. Esc: the old view is back, the cursor too, and orders, scrolling and the menu work as before.
- R27. Alt+Tab out of photo mode and back: the mouse is free outside, nothing flies on by itself.
- R5. The frame rate in a big base feels the same with `FactoryPictures = 0` and without it.

## Where to look

Paths are under `GeneralsMD/Code/GameEngine/Source/`.

- **1:** Reforged `GameClient/Drawable.cpp`, `drawBusyBadges` and the `BADGE_*` block (about lines 6271-6800). It uses
  Reforged's own frame pictures (`ReforgedProductionBadge.ini`); we would need our own, or a check of that art's licence.
- **2, confirmed in Vanguard:** `Common/RTS/Team.cpp`, `Team::loadPostProcess`: the line that would put the list back in
  order is commented out. Reforged rebuilds the saved order there. By its notes, a script's "team stop" groups members
  in list order, so a loaded game can move them differently.
- **3, confirmed in Vanguard:** `GameLogic/ScriptEngine/Scripts.cpp`, about line 2288: an unknown kind name ends in
  `throw ERROR_BUG`. Reforged: `namesUnknownKindOf`, same file.
- **4:** Reforged `GameClient/GUI/ControlBar/ControlBarCommandProcessing.cpp`, about line 281 (`m_evacuateOrder`).
- **9:** Reforged `W3DGroundMarkers.cpp`, `drawZone` and `drawGlyph` (`GLYPH_GUARD`). Ours is own code
  after that look and timing, no Reforged art. Previews: `previews/vanguard-guard-circle-1.png` and `-2-moving.gif`.
- **7:** Reforged `setFreeCamera` in `GameEngine/Include/GameClient/View.h` and
  `GameEngineDevice/Source/W3DDevice/GameClient/W3DView.cpp`.
- **6:** Reforged `FogOrder.h`, `FogOrder.cpp`, and `CommandXlat.cpp`, about lines 1807-1925. Ours is own code after its rules.
- **8:** Reforged `OrderQueue.cpp` (`OrderQueue_closesPatrol`, `advance`). Ours is own code after the idea.
- **5:** read in the changelog only ("A Humvee that comes and gets you"); the code was not located.

The files for 2 and 3 have the same text in Vanguard 0.9.97, so both bugs are still in the newest release. They could
go to Vanguard's developer as a pull request, but upstream pull requests are on hold: ask the user first.

## Before porting

- Reforged runs 30 steps a second and our build 60 (with a 30 option), so every timing needs a look.
- 2, 3, 5, 6 and 8 are in or touch game logic, so expect Vanguard's simulation id to change. Our build is offline
  only, but old replays may play out differently.
- Reforged and Vanguard are both GPL-3.0: keep the notices and credit olcayseygan in the commit.
- Reforged's repository moves daily; read the code at commit `959203c` or check again.

## Left out, and why

- **Wrecks that stay, snow tracks, the capture effect:** by the changelog they need Reforged's Direct3D 11 renderer.
- **Speed work and smarter AI:** spread through its engine. Its balance changes would clash with Chaos.
- **Runaway soldier, circling jets, convoys leaving the road:** these look like repairs to Reforged's own movement
  code. Not tested in Vanguard.
- **Stats card on build buttons:** our tooltip colours and Cameo Names already cover most of it.

## Mods on Reforged itself

Its help page says mods do not load. Its source says otherwise: `-mod <folder>` adds a mod's armies beside the stock
ones, and the changelog lists ShockWave 1.201, Contra X Beta 2 and Rise of the Reds 1.86 as tried. Chaos was not seen
in the parts read, and some of the mod work landed on 2026-12-25, so the 6.0.1 download may not have it. Not tried here.

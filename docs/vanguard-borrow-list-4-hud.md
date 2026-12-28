# Borrow list 4: the HUD of Zero Hour Reforged

Written 2026-12-27. The user sent four pictures of the video `Ge1JaWm8MWs` (at 12:46) and asked what is already in our build.
**Items 1 to 6 are BUILT, and a bar with the time left on buildings being put up (the user's own idea). See the end. The rest waits for the user.** Read from Reforged's `CHANGELOG.md` and source at `959203c`, and from our
`all-in-one-tanks` `883e12f` (staged). All of it is Reforged's "Reforged" layout; newer versions of it moved some of these buttons.

| # | Thing | What it does there | Ours today | Size |
|---|---|---|---|---|
| 1 | Selection by type | One picture per selected type with its count. Click = keep only that type, Shift+click = drop that type | No. E = more of the same type | Small to medium, display and selection only |
| 2 | Production strip over the radar | Four next things of the whole base, soonest first: seconds, x3, "+7" more. Click = camera to the building, right-click = cancel the newest | Only pictures over each factory | Medium; cancelling needs care |
| 3 | Superweapon pictures, top right | Everybody's: mine, allies', enemies'. Border and number in the owner's colour, soonest first, six a row. Click on my own = camera there | The same list as text (`Scud 0:00 x8`), also everybody's | Medium |
| 4 | Powers tray | Bottom right over the star button, three a row, from the corner up, seconds on each | One tall column on the right edge | Medium |
| 5 | Four select buttons, right of the commands | Select army; next idle soldier, vehicle, aircraft. Shift = all idle ones, right-click = all of that kind | Keys only: Q all, W aircraft, Ctrl+I infantry, Ctrl+J ready aircraft | Small to medium |
| 6 | "!" button | Camera to the last alert, again = the one before | Space | Small |
| 7 | Three tabs over the commands | Buildings, ground units, aircraft: build from anywhere without selecting the factory; the shortest line gets it | No | Large, changes match rules (replays, simulation id) |
| 8 | Three buttons over the radar | Signals to allies: attack, defend, look here | No (only the beacon, Ctrl+B) | Low value offline |
| 9 | Stat card | Name, cost, time, health, armour kind, damage, damage a second, range, speed, strong and weak | Already: bars, GND/AIR, strong and weak, the faction girl | Only armour kind and damage per shot are missing |

Left column there: options, last alert, idle worker, chat. Ours has options, idle worker, chat.
The two green buttons over the unit picture: arrow = hide the bar (F9 in ours), stars = the general's powers shop.

Reforged's own keys Ctrl+Q, Ctrl+W, Ctrl+E for the tabs clash with our Ctrl+E (a unit's eyes).

Where: Reforged `ControlBarMultiSelect.cpp` (`clickMultiSelectTile`), `InGameUI.cpp` (superweapon and production trays), `ControlBar.cpp`.
Ours: `Core/GameEngine/Source/GameClient/GUI/ControlBar/ControlBarMultiSelect.cpp`, `GXSpectatorHud.inl`, `InGameUI.cpp`.

Suggested order: 1, 2, 3 + 4 together (they share the right edge), then 5 + 6. 7 on its own, last.

## Built 2026-12-27: branch `hud-list-4` `9588980` (= `all-in-one-tanks` `883e12f` + this). Staged as part of `hud-pictures`

| Build | Run | exe |
|---|---|---|
| 60 | `C:\dev\gx-artifacts\52114218508` | `81AF2BC0` |
| 30 | `C:\dev\gx-artifacts\52114223056-30steps` | `AC08BE03` |

- **Building bar**: `GXBuildClock.h`, drawn in `Drawable.cpp`; the panel of a selected building says "Ready in 0:24" or "No builder: 0:24 left". Off: `BuildBar = 0`.
- **Queue strip**: `GXQueueStrip.h`, `GXHudPicks.inl`. Five pictures, one per run in one building. Cancelling selects the building, cancels, and selects the old units again, all with the game's own orders. Off: `QueueStrip = 0`.
- **Pick a kind**: `GXPickTypes.h`, `GXHudPicks.inl`. Off: `PickTypes = 0`.
- The three switches go in `GXHud.ini` by hand; Field Desk has no rows for them yet.
- The strip and the kinds need the player HUD look, so they are not there in the game's own campaigns, as the rest of that HUD.
- No order or rule of the match was added. Whether the build's simulation id stayed the same was not compared.
- Checked: rule test `test-hud-list-4.yml` (run 52114212863), hidden runs `hud4a`, `hud4b`, `hud4c`, both builds load save 44.
- Not tried: GLA worker, angry mob, enemy buildings, skirmish, replay, a factory without power.
- `hud-list-4-probe` (run 52114227499) has the step player: never merge or stage it.
- Pictures: `previews/vanguard-hud-4-all-three.png`, `previews/vanguard-hud-4-building-bar.png`.

**Smaller tooltip card**: the user finds it too big. That is for vanguard-mod-manager, who made it; not started here.

## Built 2026-12-27, second part: branch `hud-pictures` `dd1beb8` (= `hud-list-4` `9588980` + this). STAGED 2026-12-27

It holds everything of `hud-list-4`, so stage only this pair.

| Build | Run | exe |
|---|---|---|
| 60 | `C:\dev\gx-artifacts\52120613864` | `6AD51C94` |
| 30 | `C:\dev\gx-artifacts\52120619005-30steps` | `6CB98AF1` |

- **Superweapon pictures** (item 3): `GXWeaponPictures.h`, `drawWeapons` in `GXHudPicks.inl`. It draws what `InGameUI::postDraw` gathered for the text list, so the Options setting for the timers still counts. Off (text again): `WeaponPictures = 0`.
- **Powers three a row** (item 4): `GXPowersGrid.h`, `gxPlaceShortcuts` in `ControlBar.cpp`, `placePowers` in `GXSpectatorHud.inl`. All power buttons now live under one parent window, also the second column's. Off (one column): `PowersGrid = 0`. The faction's order is kept for the buttons; the block keeps the order they came in.
- Fixed on the way: the steel frames round the powers were lost, because the second set of buttons has the same window names (`chromeKey`).
- The alert cards of the faction girl go under the superweapon pictures, and to the right edge when the powers are a block.
- Only with the player HUD look, as the rest of that HUD. No order or rule of the match was added; the simulation id was not compared.
- Checked: rule test `test-hud-list-4.yml` (run 52120608908), hidden runs `pic5b`, `pic5c`, both builds load save 44.
- Not tried: allies, the switches at 0, hotkeys of the powers, other screen sizes, a skirmish, a replay.
- `hud-pictures-probe` has the step player: never merge or stage it.
- Picture: `previews/vanguard-hud-5-weapons-powers.png`.

## Built 2026-12-27, third part: branch `hud-buttons` `1b59ff3` (= `hud-pictures` `dd1beb8` + this). NOT staged

| Build | Run | exe |
|---|---|---|
| 60 | `C:\dev\gx-artifacts\52139802069` | `F6BBE9D2` |
| 30 | `C:\dev\gx-artifacts\52139807328-30steps` | `283D82B0` |

- **Select buttons** (item 5): `GXSelectKeys.h`, `GXHudKeys.inl`. A column right of the commands: whole army; next soldier, vehicle, aircraft without an order. Click = next one and the camera goes there, Shift+click = all of those, right click = everyone of the kind (screen, then map). The gold number = how many wait. Off: `SelectKeys = 0`.
- **"!"** (item 6): stands in the beacon button's place, which the game hides offline. Same as Space: last alert, again soon after = the one before. Beats red while a fight is on. In a match against people the beacon keeps its place and there is no "!". Off: `AlertKey = 0`.
- Aircraft use the rule of Ctrl+J (`GXIdleJets.h`). Counted out: builders, supply trucks, drones that follow a vehicle (`NO_SELECT`). Not `DRONE`: Chaos gives that to the MEGA Marauder.
- The icons are painted in code, no picture files.
- Also: the battlefield's own hover text no longer lies over the HUD pictures (queue strip, superweapons, kinds, these buttons).
- No room between the commands and the unit panel (narrow screens): the column is left out.
- Selecting only, with the messages a click or key sends; the simulation id was not compared.
- Checked: rule test `test-hud-list-4.yml` (run 52139791012), hidden runs `btn6a`, `btn6b`, both builds load save 44.
- Not tried: China and GLA colours, other screen sizes, a skirmish, a replay, the switches at 0.
- `hud-buttons-probe` has the step player: never merge or stage it.
- Picture: `previews/vanguard-hud-6-select-buttons.png`.
- The smaller tooltip (`tooltip-tight`) starts from `hud-pictures`: it needs `hud-buttons` merged in, or the buttons go again.

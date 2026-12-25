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

## The Mods list on the main menu

Nothing in the game said which mod, add-ons and fixes it really loaded (2026-12-22, the user: "mods manager that
patch/add-on has been applied ingame", "list only for now"). Design and plan:
`docs/superpowers/specs/2026-12-22-vanguard-mods-list-design.md`, `docs/superpowers/plans/2026-12-22-vanguard-mods-list.md`.

`tools/vanguard_exe/mods-list.patch` (four commits, `git am`; squash them for a PR) adds a small **MODS** button at the bottom left of the main
menu. It opens a list of what this start loaded, in groups:

- **Mod**: the mod picked in the launcher. Chaos's own 13 archives are one row, "Shockwave Chaos 49 (13 archives)".
- **Add-ons** and **Fixes**: our add-on archives by their GenLauncher names, Chaos's movies and the Chaos for Vanguard fixes.
- **Other**: an archive in the mod folder that has no name (shown by its file name).
- **Vanguard**: Vanguard's own patch archives (community patch, HD art, Control Bar Pro).
- **Game**: one row with the count of Zero Hour's own archives.

Under a row, a grey line says what it changes (asked 2026-12-22: "add description, mod in the list is affecting
what"): our add-ons' notes are in `ADDON_NOTES` in `tools/vanguard_mod.py`, Vanguard's own patches' in `GXModList.h`.

Close it with the X or Esc. It is a list only: nothing is switched there, and a change still needs
`build_vanguard_chaos.py` and a restart.

- The rows come from the archives the game mounted. The names come from `gxmodlist.txt` in the mod folder
  (`<archive file> | <group> | <name>` per line, and a fourth field with a note on what the archive changes), which `build_vanguard_chaos.py` writes on every build;
  `python -I build_vanguard_chaos.py --names` writes only that file, for the archives that are in the folder now.
  A line for an archive that is not loaded is ignored, so the list never shows something that is not there.
- Any other mod, with no names file, shows its folder name and its archives' file names.
- The file is read with limits (64 KB, 256 lines, 96 characters a field, other bytes as `?`).
- Screen code only; the simulation id is still `0x6F0DE24F`. The panel is one header (`GXModsPanel.h`) on purpose: a new
  `.cpp` needs a line in the engine's `CMakeLists.txt`, a file that id is computed from, and the first build (2026-12-22)
  came out as `0x91193FA5` because of it. The id can be read without building: the `cmake -P` command in Vanguard's
  `SOURCE.md`.
- The rules (`GXModList.h`) have their own test: `tools/vanguard_exe/gxmodlist_test.cpp`, run on GitHub with
  `gh workflow run test-modlist.yml -R Broo37/GeneralsVanguard -f ref=mods-list` (both files live on the fork's `main`).
- Fork branch `mods-list` = Vanguard's source plus this change only; `my-build` now holds all three changes.
## The powers side bar: a second column

Chaos's side bar has 11 buttons. A general with 11 powers of their own had no room for an extra one (USA Laser lost the
ship bombardment after taking Paradrop; user, 2026-12-23, picked "a second column"). Design:
`docs/superpowers/specs/2026-12-23-vanguard-sidebar-second-column-design.md`.

`tools/vanguard_exe/sidebar-second-column.patch` loads the side's own bar layout a second time and stands it one bar
width toward the middle of the screen; powers that do not fit the first column go there. It shows only while it holds a
button. Only `ControlBar.cpp` changes: `ControlBar.h` is part of the source id, so the second column's state is
file-static.

## Tooltips: a colour per part, colour pictures

Cameo Names packs role, strong/weak, numbers, weapons and cooldowns into one build tooltip, and the game draws it all in
one colour. In our build each part has its own (user, 2026-12-22/23; table approved "its good bro"). Design and plan:
`docs/superpowers/specs/2026-12-23-vanguard-tooltip-colours-design.md`,
`docs/superpowers/plans/2026-12-23-vanguard-tooltip-colours.md`.

| Part | Colour |
|---|---|
| Role (first line) | white |
| Description | grey |
| STRONG vs. / WEAK vs. | green / red |
| HP, Speed, Build, Power | gold |
| Weapon lines | light blue, the label (`Ground:`, `Air:`, `Inside:`) white |
| Cooldown, Research, Affects, Seats, Garrison, Max | light purple |
| Requires | orange |
| The number after an upgrade arrow | bright green |

`tools/vanguard_exe/tooltip-colours.patch` adds two headers and three lines in `ControlBarPopupDescription.cpp`:

- `GXTooltipParts.h` recognises the parts from the words and icon letters already in the text (nothing in
  `Generals.str` changes, so the official exe and GenLauncher show the same files as before). A text with none of them
  is drawn in the stock colour. Tested on GitHub: `gxtooltipparts_test.cpp` + `test-tooltip-parts.yml` (both live on
  the fork's `main`).
- `GXTooltipDraw.h` draws it: one string per coloured run, a thin grey line for the blank row above the numbers, and a
  colour picture where the Tactical look has an icon letter. A line too long for one row is drawn in its main colour
  only, exactly as the box was measured, so the last row stays inside the box.
- The pictures: 16 Noto Emoji (`tools/pictures/emoji/`, licence beside them), packed by `build_vanguard_chaos.py` as
  `V0NN_TooltipEmoji.big` (`vm.emoji_files()`), listed in the MODS list. Without that archive the icon letters show as
  before. The money bag (cost) and warning sign (Requires) show only beside the Tactical look's other pictures.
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
   `my-build` = all of them together: the one to build and play.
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

**After a Vanguard update:** the launcher updates only the installed game. Apply the patches in `tools/vanguard_exe` to the new release's source,
build and stage again, until Vanguard ships them; then delete the shortcut and `C:\dev\GeneralsX-run`.

## As built: the Mods list (2026-12-22)

- GitHub run `51025092451`, fork commit `c8fefdf` (`my-build`), exe `22FB83F5...3726`, source id `0x6F0DE24F`. Staged in
  `C:\dev\GeneralsX-run`; the build before it (`AEAF3778`) is still in `C:\dev\gx-artifacts\51007440002`.
- `GXModList.h`'s test passes on GitHub (run `51022874586`); the builder's names tests pass.
- `gxmodlist.txt` written into the installed mod folder: 23 of its 24 archives have a name. The one without,
  `V024_StartingBaseTest.big` (a test archive from 2026-12-17), will show under Other.
- `tests/test_vanguard_mod.py` `test_real_layout` fails, and did before this work: the Chaos Private Tweaks add-on folder
  also holds `!!!!StartingBaseTest.gib`, which that test does not expect.
- Load check with no window, 2026-12-22 16:57: main menu after 8 s, no crash report (the menu's set-up, which makes the
  button, ran). In game the same day (the user, with a screenshot of the menu):
  the MODS button shows at the bottom left of Chaos's menu and covers nothing (check 7 passed), and "i see the list"
  (check 8, the rows not compared one by one). The X and Esc close it (check 9 passed). Check 10 (after a skirmish) waits:
  no match at the office.

- Notes build, same day: run `51032075370`, fork commit `727254f`, exe `0A541BB9...1E74`, source id `0x6F0DE24F`, staged.
  Not started yet (no load check); the build before it (`22FB83F5`) is in `C:\dev\gx-artifacts\51025092451`. To see in
  game: a grey line under each row.

## As built: second column and tooltip colours (2026-12-23)

- Fork branches `sidebar-col2` and `tooltip-colours` (each off `my-build`); test branch `try-all` = both merged.
- Second column alone (with the throwaway tooltip test): run `51157070271`, commit `fd6c512`, exe `654E075C...6AE9`,
  staged 2026-12-23. A first build (run `51155041352`) had edited `ControlBar.h` and its source id changed; rejected.
- Both: run `51196749316`, commit `3586790`, exe `5BE221F8...FD1B`, source id `ZH=0x6F0DE24F G=0xB3732330` in the
  build log. In `C:\dev\gx-artifacts\51196749316`.
- Review (one fresh reader of the whole change, 2026-12-23), two fixes: the engine's own lines under ours ("not enough
  money", "queue full") were grey, now orange like Requires (test failed first, run `51200004488`, passes, run
  `51200225117`); a full-width picture line lost its pictures, now it keeps them in the letters' own places. Rebuilt:
  run `51200391113`, commit `2244d4e`, same source id, in `C:\dev\gx-artifacts\51200391113`. Left as is: a text of
  another mod holding `Strong vs` or one of the 14 icon letters is coloured too.
- `GXTooltipParts.h` test on GitHub: failed first without the header (run `51196297035`), passes (run `51196675715`).
- `tests/test_vanguard_mod.py`: 60 tests, the 7 new picture tests pass; `test_real_layout` still fails as before.
- In the installed mod folder: `V026_TooltipEmoji.big` written by hand from `vm.emoji_files()` (sha256
  `f0b03d78...6ff1`), the test archive `V025_TooltipEmojiTest.big` removed, `gxmodlist.txt` rewritten. A full
  `build_vanguard_chaos.py` run will renumber it.
- Not seen in game yet: nothing of the second column or the colours of this build (four earlier throwaway tooltip
  builds were; the last one showed the last row inside the box).
## The player HUD row: INCOME and POWER share by need (2026-12-23)

User, 2026-12-23, in a mission with the player HUD on (screenshot): **the second column works** (ship bombardment and
ICBM sit side by side under the side bar), but in the HUD row `POWER USED 127 / 210` ran under the CASH box: the last
digit was cut off. Income was `+$11,330 /MIN`.

Cause (`GXSpectatorHud.inl::drawOwnStrip`): INCOME and POWER each got exactly half of the room left of the money box,
whatever they held. Chaos's five-figure income leaves POWER too little.

Fix, fork branch `hud-row-fit` (commit `611e76f`): the two cells share by what their text needs
(`GXOwnRowFit.h::split`, pure, 7 checks in `ci/gxownrowfit_test.cpp` on the fork's `main`; RED run `51256809975`,
GREEN `51256998749`). While both fit their even half nothing moves. When both are long the heading reads `POWER`
instead of `POWER USED`. The `.inl` is on the source-id exclusion list and the header is new: source id unchanged
(`ZH=0x6F0DE24F G=0xB3732330`, checked locally on the branch and on `try-all`).
## The player HUD: income per second, rank marks (2026-12-23)

Asked for by the user on 2026-12-23. Both are display only; the source id stays `ZH=0x6F0DE24F G=0xB3732330`.

- **Income per second.** Fork branch `income-per-second` (on top of `hud-row-fit`), header `GXIncomeRate.h`. The engine
  keeps one figure per player: the money received in the last 60 seconds. The HUD now shows it divided by 60, with the
  label `/SEC`: whole dollars from $100 a second (`+$189`), one decimal below that (`+$2.5`). It is still a one-minute
  average, so it moves smoothly and takes up to a minute to settle after a supply source is added or lost. A faster
  figure would need a change in the game's money code, which changes the source id. Changed on every screen that
  shows income (own row, own stats panel, spectator cards and boards, the customise panel's wording).
- **Rank marks.** Fork branch `rank-marks`, header `GXRankMark.h`. The HUD drew one gold star per rank level (ten in
  Chaos). It now draws one short mark and the level number: levels 1-3 one to three stripes, 4-6 one to three bars,
  7-9 one to three stars, level 10 three stars in a gold frame, then `RANK 10`. A data set with fewer levels (plain
  Zero Hour has 5) is spread over the same ladder and ends on three stars. The stripes and bars are drawn by the
  game; the stars are the game's own star picture. The three stars on the general-points button are unchanged.
- Tests (fork only): `ci/gxincomerate_test.cpp`, `ci/gxrankmark_test.cpp`; both failed without the headers and pass
  with them (runs 51274382983, 51274388156).
## Our own HUD look: pictures for words, a power bar choice, your picture (2026-12-23)

Asked for by the user on 2026-12-23 ("new hud base on vanguard ... reduce using word", "i want picture in the emblem
box", the bar "as choice in launcher"). Previews they saw: `previews/vanguard-hud-icons*.png`. Fork branch `hud-icons`
(on top of `income-per-second` and `rank-marks`), header `GXOwnLook.h`. Display only, source id unchanged.

Vanguard's own look stays the default. Three lines in the game's `GXHud.ini` (Documents\GeneralsX\GeneralsZH) switch
ours on; Chaos Desk writes them (its "Game screen" box), the game reads them when it starts and leaves them alone when
it saves its own lines.

| Line | Values | What it does |
|---|---|---|
| `PlayerHudIcons` | 0 / 1 | The row shows a picture for INCOME, POWER, CASH and XP, the figures centred, the rank mark with just its number. Needs the four pictures (`CCNEmoji_Hud*`, in the tooltip pictures archive); without them the words stay. |
| `PlayerPowerBar` | 0 / 1 / 2 | 0 the game's own green bar; 1 our slim bar that fills by power used out of power made (green, yellow from 90 %, red when over); 2 no bar. |
| `PlayerPicture` | 0 or the picture's width / height x 1000 | Your picture in the box where the faction emblem is, while nothing is selected. The file is `Textures\GXOwnPicture.tga` in the same Documents folder (512 x 512, stretched; the game crops it back so it fills the box, keeping the top of a tall picture). |

- The Tab board and the stats panel still use words; pictures there are a later round.
- Not known until seen in game: whether the emblem box is exactly the window the picture is drawn in
  (`ControlBar.wnd:RightHUD`), and whether hiding the old bar leaves a gap in the bar's art.
- Tests (fork only): `ci/gxownlook_test.cpp` (bar fill and colours, centring, picture crop, the three lines).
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
7. Main menu: a small **MODS** button at the bottom left, covering nothing of Chaos's menu.
8. Click it: the list shows Shockwave Chaos 49 (13 archives), the add-ons that are on, the two Fixes rows, Vanguard's
   patches and the Game row. An archive without a name shows under Other by its file name.
9. The X and Esc close it. While it is open, the menu behind it does not react.
10. The other menu buttons still work; start a skirmish, come back to the menu, open the list again.
11. (SEEN by the user 2026-12-23: the second column shows; firing and count-down not reported.) USA Laser save, after Paradrop: the ship bombardment button sits in a second column beside the side bar; it fires,
    its countdown runs, its tooltip shows. A general with few powers still has one column.
12. A unit's build tooltip (Laser Crusader): role white, description grey, a thin line, STRONG green, WEAK red, the
    HP line gold, weapon lines light blue with a white label; colour pictures where the icon letters were.
13. An upgrade tooltip: Research and Affects light purple; a weapon button with an upgrade: the number after the arrow
    bright green.
14. A general power: Cooldown light purple. A building: Power gold.
15. A button of something not allowed yet: the Requires line orange with a warning sign; the cost has a money bag when
    there is room.
16. The longest tooltip you know: the last row is inside the box. A long line that wraps is one colour: that is meant.
17. A button with none of our lines (a plain order button): reads as before.
18. Player HUD row with a big income (Chaos mission): INCOME, POWER and CASH all read in full, nothing runs under the money box.
19. Income reads per second: the label says `/SEC`, and the figure is about the old per-minute one divided by 60.
20. Rank: one mark and `RANK n` beside the XP figure, no long row of stars. Level 10 in Chaos is three stars in a gold frame. Hold Tab: the board shows the same mark.
21. Chaos Desk, Game screen: "Pictures instead of words" on. In a match the row shows four small pictures, no words, figures in the middle of their boxes.
22. Power bar: Usage bar = a slim bar under the row, about as full as used / made; No bar = nothing there; Old bar = the green bar as before.
23. Choose picture: with nothing selected your picture fills the emblem box, not squashed; select a unit and its portrait shows as before.

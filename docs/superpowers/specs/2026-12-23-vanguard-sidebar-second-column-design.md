# Vanguard side bar: a second column when it is full (short design)

Date: 2026-12-23. For our own Vanguard build (fork `Broo37/GeneralsVanguard`, branch off `my-build`).

## Why

The general-powers side bar has a fixed number of button slots. Our side-bar fix adds the powers of captured and
other-faction buildings after the general's own powers. When the slots run out, the remaining powers are dropped
without any sign, so the player owns a power that has no button (user report 2026-12-23: "if the sidebar full,
there is another general power is missing from bar").

## What the player sees

- Nothing changes while the powers fit in the first column.
- When they do not fit, a second column appears beside the first, on the side that faces the middle of the screen,
  top-aligned with it. It fills from the top. It goes away again when it is no longer needed.
- Buttons in the second column look and behave like the first: same size, picture, countdown, flash when ready,
  hotkey letter, tooltip, click sound.
- Order stays as today: the general's own powers first, then the extra ones in INI order.

## Goals, non-goals, anti-goals

- Goal: every power the player can fire from the side bar has a visible button, up to 22.
- Non-goal: paging, smaller buttons, reordering, a setting to turn it off. Beyond 22, powers are still dropped.
- Anti-goal: a changed source id (it must stay `ZH=0x6F0DE24F G=0xB3732330`), any change to which powers fire or
  how, any file the mod must ship.

## Approaches

| | Trade-off |
|---|---|
| A. Second column (picked by the user, 2026-12-23) | Everything visible, no extra clicks; uses a strip of screen |
| B. Pages with a "more" button | No extra space; hidden countdowns, one more click in a fight |
| C. Shrink the buttons | Simple; unreadable past about 14 |

Within A, the second column's buttons are **made by the engine** as copies of the layout's own buttons, not drawn
in a new `.wnd` file: that works for every general and every mod, and the mod ships nothing. (Claude's call.)

## How (as found in the source)

- `ControlBar::initSpecialPowershortcutBar` loads the side's layout and looks up `ButtonCommand1..11` and
  `ButtonParent1..11`; `MAX_SPECIAL_POWER_SHORTCUTS = 11` (`Core/GameEngine/Include/GameClient/ControlBar.h`).
  A layout may hold fewer than 11.
- `ControlBar::populateSpecialPowerShortcut` fills the faction's own buttons, then appends extra powers while
  `currentButton < capacity` (the number of buttons the layout really has). That bound is where powers are lost.
- Change: raise the array size to 22. After the layout's buttons are found, create the missing ones up to 22 as
  children of the same bar parent, each a copy of the matching first-column button (size, status bits, draw and
  input callbacks, images, font), placed one column step to the side. They start hidden. `capacity` then counts
  them, and every existing loop over `m_currentlyUsedSpecialPowersButtons` covers them unchanged.
- The bar parent window is widened (and moved) while the second column shows, so clicks and the slide-in
  animation include it.
- `GameClient` is outside the source-id digest; no new `.cpp` (the digest covers the engine `CMakeLists.txt`).

## Left to the builder

- The exact way to copy a button window (window manager create call versus a second layout instance).
- Column step and which side it opens on, read from the first column's own positions.
- A way to reach more than one column of powers for the in-game check (the user's report gives no map yet).

## Checks

- Source id unchanged in the build log.
- In game: a match with more powers than the first column holds shows the second column; each button fires its
  power, counts down, and shows its tooltip; a general with few powers looks as before.

## As built (2026-12-23)

- Fork branch `sidebar-col2` (off `my-build`), two commits (`d45c3b5` + "keep its state out of ControlBar.h"); only
  `ControlBar.cpp` differs from `my-build`. The first build edited `ControlBar.h`, which is part of the source id, and
  the id changed (run 51155041352, rejected). The second column's state is now file-static in `ControlBar.cpp`;
  the rebuilt exe (run 51157070271, commit `fd6c512`) has the id `ZH=0x6F0DE24F G=0xB3732330`.
- The second column is a **second instance of the side's own layout** (`winCreateLayout` on the same `.wnd`), not
  hand-made windows: its buttons, frames and tray are the mod's own. Its buttons take the array slots right after
  the first column's.
- It fills in the layout's own direction (Chaos's three layouts stack from the bottom up, 11 buttons each), so the
  design's "from the top" is wrong for Chaos.
- `gxSyncShortcutColumn2` runs every frame and after each fill: the second column sits one bar width toward the
  middle of the screen from wherever the first is (so it slides with it), hidden when the first is hidden or
  still has room.
- Test build branch `try-all` = `sidebar-col2` + the throwaway tooltip test. Staged 2026-12-23 (exe 654E075C); not checked in game yet.

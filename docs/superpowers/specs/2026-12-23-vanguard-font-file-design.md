# One font for the whole game, from a font file (short design)

Date: 2026-12-23. For our own Vanguard build (fork `Broo37/GeneralsVanguard`). Windows only.

## Why

The user wants to choose the font of the whole game, and to choose it from font **files in a folder they pick**, not
from the fonts installed in Windows ("i want we can select the font for whole game, the font needed is not looking by
installed in windows but we select folder to find supported font"). This was impossible on GenLauncher (original exe).

## What the player gets

- The game reads one small settings file at start. If it names a font file, every text in the game is drawn with that
  font: menus, buttons, chat and mission messages, captions, countdowns, unit labels.
- The size of each text stays what the game or the mod set. Only the face changes.
- Our Tactical tooltip icons keep working: the fonts that carry icons are never replaced (see "Kept faces").
- A missing or broken font file never stops the game: it starts with the normal fonts and says why in the log.
- A changed choice shows at the next game start.

## Goals, non-goals, anti-goals

- Goal: the choice works by editing the settings file by hand, before any picker exists.
- Goal: the launcher session (Chaos Desk) can add a "Font" row with no further engine change (contract below).
- Non-goal: an in-game FONT panel, switching while the game runs, a different font per kind of text, changing sizes,
  `.ttc` collections, macOS/Linux.
- Anti-goal: a changed source id (must stay `ZH=0x6F0DE24F G=0xB3732330`), installing a font into Windows, a crash or a
  blank screen from a bad file, tooltip icons turning into `¦ ¨ ¬`.

## Approaches

| | Trade-off |
|---|---|
| A. In-game FONT panel next to MODS | Preview in game; folder window must pop over a fullscreen game; restart after picking |
| B. Settings file only | Smallest; no preview |
| C. Live switch in game | Every open window keeps its old font, so all screens must be rebuilt on the fly: biggest, riskiest |
| **Picked 2026-12-23: B in the engine + the picker in the launcher** | Pick before PLAY, so the restart is never felt; normal folder window; small engine change. Cannot change the font without closing the game |

The user first picked A, then, told that another session is building a launcher, "okay bro picker in the launcher, go
your pick".

## How (decided)

- **Settings file:** `<user data>\GXFont.ini` (`Documents\GeneralsX\GeneralsZH\GXFont.ini`), UTF-8 without BOM, same
  `Key = value` lines and `;` comments as `GXHud.ini`. An own file, so the official launcher's writes to `GXHud.ini`
  can never drop it. (Claude's call.)

  ```ini
  ; one font for the whole game (our own Vanguard build)
  FontFile = C:\Users\me\Fonts\Rajdhani-SemiBold.ttf
  ; optional
  Face = Rajdhani SemiBold
  Keep = CCN*
  ```

  - `FontFile`: full path of a `.ttf` or `.otf`. Missing key, empty value or missing file = game default.
  - `Face`: the name to ask Windows for. Normally left out: the engine reads the family name from the file itself.
  - `Keep`: `;`-separated face names that are never replaced; a trailing `*` matches any ending. Missing key = `CCN*`.
- **Kept faces.** Our icon fonts are all named "CCN ..." (CCN Tip Code, CCN Tip Mono, CCN Caption), so the default
  `CCN*` protects them without the mod shipping anything. (Claude's call.)
- **Loading:** `AddFontResourceExW(path, FR_PRIVATE)` in `GlobalLanguage::init`, beside the code that already loads
  Vanguard's own Russo One that way. Private = Windows never lists it and it is gone when the game closes.
- **Swapping:** one line at the top of `FontLibrary::getFont` (`Core/GameEngine/Source/GameClient/GUI/GameFont.cpp`):
  the asked-for name becomes the chosen face unless it is a kept face. All ~100 callers go through it.
- **Code shape:** the rules (ini lines, kept-face match, reading the family name from a font file's `name` table) in one
  header, `GeneralsMD/Code/GameEngine/Include/GameClient/GXFontFile.h`, with no engine types, so it compiles alone.
  Header-only keeps the source id (a new `.cpp` moved it on the mods list).
- **Log lines** (for the load check): `[GXFONT] user font face='<name>' file=<path> OK keep=<list>` or
  `[GXFONT] user font file=<path> REFUSED: <reason>`.
- **Fork branch** `font-file`, one change on upstream `95560b4`, no AI lines. It goes into the next combined test
  build (`try-all`), per the agreed build strategy; the exe is staged only when the game is closed.

## Contract for the launcher session (Chaos Desk)

- List `.ttf` / `.otf` files of a folder the user chooses (remember the folder in the launcher's own settings).
- Write `GXFont.ini` as above (`FontFile = <full path>`; delete the line or the file for "Game default").
  Keep any `Keep` / `Face` line that is already there. Refuse while `generalszh.exe` runs, like its other switches.
- The preview can use the file directly in the page (`@font-face`).

## Left to the builder

- Text drawn outside `FontLibrary::getFont` (direct `Get_FontChars` / `CreateFont` callers, Vanguard's own HUD panels):
  find them, route the ones the player sees, list any left out.
- Which `name` record wins when a file has several (Windows platform, English, family id 1; fall back sensibly).
- Wording of the refuse reasons.

## Checks

- Fork-only unit test `ci/gxfontfile_test.cpp` + `test-font-file.yml` (like the mods list test): ini parsing, `Keep`
  matching, family name from a real `.ttf` and a real `.otf`, a truncated file, a non-font file.
- Source id computed locally equals `0x6F0DE24F`.
- Load check on the staged exe with a `GXFont.ini` in a test user-data folder: the OK line appears, menu reached, no
  crash; again with a path that does not exist: the REFUSED line, menu reached.
- By the user: main menu, a skirmish (buttons, messages, countdown) in the chosen font; a Tactical tooltip still shows
  its icons; remove the line, restart, the old fonts are back.

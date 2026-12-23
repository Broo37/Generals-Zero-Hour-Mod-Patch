# Our own Vanguard build: one font for the whole game, from a font file

Part of [our own Vanguard build](vanguard-exe-fix.md). Design:
`docs/superpowers/specs/2026-12-23-vanguard-font-file-design.md`.

## What it does

The game reads `Documents\GeneralsX\GeneralsZH\GXFont.ini` at start. If it names a font file, all game text (menus,
buttons, messages, captions, countdowns, unit labels) is drawn with that font. Sizes stay as the game set them. The
font is loaded for the game only: nothing is installed in Windows.

```ini
; one font for the whole game (our own Vanguard build)
FontFile = D:\Fonts\Rajdhani-Bold.ttf
```

| Line | Meaning |
|---|---|
| `FontFile = <full path>` | A `.ttf` or `.otf`. No line, no value or no file = the normal fonts. Quotes around the path are fine |
| `Face = <name>` | Optional. The name to ask Windows for; normally read from the file |
| `Keep = CCN*; Russo One` | Optional. Fonts never replaced (`*` at the end = any ending). Default `CCN*`: our tooltip and caption icon fonts |

A change shows at the next game start. To go back, delete the `FontFile` line or the file.

The picker (choose a folder, see the fonts, click one) is a "Font" row in the launcher, built in the launcher's own
session; it only writes this file.

## When the font is refused

The game starts with its normal fonts and writes one line to `generals-stderr.log`:

| Log line ends with | Cause |
|---|---|
| `the file cannot be opened` | Wrong path, or the file is gone |
| `not a TrueType or OpenType font file` | Not a font (or a renamed file) |
| `font collections (.ttc) are not supported...` | Use a single `.ttf` / `.otf` |
| `the font file is cut short or damaged` | Broken download |
| `the font file has no family name` | Add a `Face =` line |
| `the font's name is longer than 31 letters` | Windows' limit for a font name |
| `the file is larger than 64 MB` | Not a normal font file |

A font that works logs `[GXFONT] user font face='<name>' file=<path> OK keep=CCN*`.

## As built (2026-12-23)

- Fork branch `font-file` (commit `0b96c62`, one change on upstream `95560b4`): header
  `Core/GameEngine/Include/GameClient/GXFontFile.h`, a call in `GlobalLanguage::init`, a swap in
  `FontLibrary::getFont`. Windows only. Source id unchanged (`ZH=0x6F0DE24F G=0xB3732330`, computed locally).
- Not replaced on purpose: the Unicode fallback chain (it only fills letters a font lacks), and the kept faces.
- Fork-only test `ci/gxfontfile_test.cpp` (`Test font file` workflow, with AddressSanitizer): run 51240314550, 0 failed.
  The test was first run after the header existed, so its "fails without the code" step was skipped.

## Checks

| # | Check | Result |
|---|---|---|
| F1 | Load check, `FontFile` = `tools\fonts\Rajdhani-Bold.ttf`: OK line, main menu reached, no crash | PASSED 2026-12-23 (test build CDA8BF71, run 51240318877: `face='Rajdhani' ... OK keep=CCN*`, menu in 8 s) |
| F2 | Load check, `FontFile` = a path that does not exist: REFUSED line, main menu reached | PASSED 2026-12-23 (`REFUSED: the file cannot be opened`, menu in 7 s) |
| F3 | In game: main menu and a skirmish (buttons, messages, countdown clock) show the chosen font | pending (user) |
| F4 | In game: a Tactical tooltip still shows its icons, not `¦ ¨ ¬` | pending (user) |
| F5 | In game: a narrow or odd font (Tiny5): text still readable, nothing important cut off; note what spills | pending (user) |
| F6 | Delete the `FontFile` line, restart: the normal fonts are back | pending (user) |

The load checks ran with no window, so they prove the font file loads and the game starts; that the text is really
drawn in the font is checks F3-F6 (the user's eyes), on a combined build that includes branch `font-file`.

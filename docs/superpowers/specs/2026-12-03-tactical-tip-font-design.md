# Cameo Names Tactical: a symbol font for the tooltips (short design)

## Intent

User (2026-12-03): "can we use maple mono font on tooltips?", then "i need maple mono font for tooltip so we can use
symbol bro", then picked Comic Shanns Mono instead ("let we use comicshans bro", the Nerd Font zip in
`D:\Downloads\Compressed\ComicShannsMono.zip`). The point is symbols in the tooltips: a real arrow for upgrades,
marks for STRONG / WEAK and an icon in front of each number, which Arial and Latin-1 cannot give.

## What the engine allows (read in the EA source, tested with the same GDI calls)

- **Text:** `Generals.str` is read one byte per character (`GameText.cpp` `translateCopy`, `*inbuf & 0x00FF`): only
  the 256 Latin-1 characters reach the screen. A font's arrows and icons at higher code points cannot be named.
- **Font:** the tooltip box is `Window\ControlBarPopupDescription.wnd`; its three text boxes (name, cost,
  description) name their font, `"Arial"` size 8, and the `LabelSmall` header template, whose font wins at `END`
  (`GameWindowManagerScript.cpp`; Chaos's `HeaderTemplate.ini`: Comic Sans MS 8, so that is what tooltips show
  today; found by the final review). The engine asks Windows for that name (`render2dsentence.cpp`
  `CreateFont`, `ANTIALIASED_QUALITY`), draws one character at a time (`ExtTextOutW`, so no ligatures) and squeezes
  letters only for its own font name "Generals". A header template's size scales with the screen
  (`GlobalLanguage::adjustFontSize`, 0.7 of the rate, at most 2x: size 7 is 14, 19 px at 2560 wide); a `FONT` line's
  size is used as written.
- **Which copy wins:** the first archive by name. The user's Chaos add-on "Ctrl Bar Pro" (`!!!!!ControlBarPro
  SHW.gib`, on in GenLauncher) carries its own copy of the tooltip box (512 wide at 1920x1080, 683 px on the user's
  screen; still Arial 8) and sorts before every Cameo Names archive. It shares no other file with them.
- **Tested (spike, scratchpad):** Maple Mono NF's icons draw as boxes through GDI (its main character table lacks
  them); Comic Shanns Mono NF's draw. Characters 0x80-0x9F draw with zero width in every font (GDI control codes),
  so icons go on printable Latin-1 characters. Comic Shanns has no `·` (0xB7) at all: it draws nothing.

## Approaches

- **Picked: our own font with the symbols on spare Latin-1 characters.** A renamed copy of Comic Shanns Mono NF
  Propo (MIT; icons full size) whose characters `¤ ¦ ¨ ¬ ¯ ´ ¶ ¸ Þ þ Ð`, never used in Chaos's text, draw icons,
  installed in Windows for the user; the Tactical look's tooltip box names it.
- Plain Maple Mono / Comic Shanns, no symbols: the look changes, the symbols the user wants do not come. Offered
  first, superseded by the user's "so we can use symbol".
- Unicode text (`Generals.csf`): the engine prefers `Generals.str` when one exists, and Chaos ships one; ruled out.

## Rules (user's picks)

- **Only the Tactical look** ("tactical only for now"). Modern and Classic are built byte for byte as before.
- **Font "CCN Tip Mono", size 7** (user's pick: 23 px lines, Arial's are 24; at the 683 px box 70 tooltips wrap a
  line, 48 today, none of our number lines). Re-confirmed after the final review against the real Comic Sans MS 8:
  23 px lines vs 29, 75 of Chaos's lines wrap at the game's 672 px vs 72 today (7.5 and 8 offered: 138 / 184, and 8
  wraps 3 of our lines). Built from `ComicShannsMonoNerdFontPropo-Regular.otf`, cut down to
  the characters tooltips use (ASCII, Latin-1 and the icons), renamed in every name record.
- **Symbols, icon + word** (user's picks: all four sets, "Icon + word"):

  | Where | Shows | Character | Icon (Nerd Font) |
  |---|---|---|---|
  | upgrade arrow, `35 » 53` | `35 → 53` | `¤` 0xA4 | Comic Shanns' own → (U+2192) |
  | `+ STRONG vs.` | `▲ STRONG vs.` | `¦` 0xA6 | fa-caret_up (U+F0D8) |
  | `- WEAK vs.` | `▼ WEAK vs.` | `¨` 0xA8 | fa-caret_down (U+F0D7) |
  | HP | heart | `¬` 0xAC | fa-heart (U+F004) |
  | Speed | gauge | `¯` 0xAF | fa-tachometer (U+F0E4) |
  | Build | clock | `´` 0xB4 | fa-clock (U+F017) |
  | Range | crosshair | `¶` 0xB6 | fa-crosshairs (U+F05B) |
  | Dmg | bomb | `¸` 0xB8 | fa-bomb (U+F1E2) |
  | Research | flask | `Þ` 0xDE | fa-flask (U+F0C3) |
  | Cooldown | hourglass | `þ` 0xFE | fa-hourglass (U+F254) |
  | Power | lightning | `Ð` 0xD0 | fa-bolt (U+F0E7) |

  `·` (0xB7) draws the font's bullet (U+2022). Comic Shanns has no ▲ / ▼, so the carets stand in.
- **Only our own lines change:** the number lines, Cooldown, Research and weapon lines get the icon before the word
  (`Ground: ¶ Range 150 · ¸ Dmg 60 [30/s]`); Tooltip Marks' `+ STRONG vs.` / `- WEAK vs.` become `¦ STRONG vs.` /
  `¨ WEAK vs.`. `Ground:` / `Air:` / `Inside:` and every word of Chaos's text stay as they are ("Power Required: 1",
  "Research ramjet-assisted shells."). The build stops if Chaos's text ever uses one of the 11 characters.
- **The font switch:** a copy of Ctrl Bar Pro's tooltip box with the three text boxes' fonts set to
  `"CCN Tip Mono"` size 14 (7 scaled for the user's screen) and their header template to `"[NONE]"`, alone in a second archive `!!!!!!ChaosTipFont.gib` shipped in the Tactical add-on folder;
  six `!` sort before Ctrl Bar Pro's five, so it wins and nothing else changes order. With Tactical on, the box keeps
  Ctrl Bar Pro's layout even if Ctrl Bar Pro is turned off (for the user it is always on).
- **Font install:** the built `.otf` goes into Windows' per-user fonts (no UAC); with it missing, Windows draws a
  stand-in font and the icons show as `¤ ¦ ¨...` (no crash).

## Left to the builder

File and function names; how the font is cut down; the test that every Tactical number line still fits the 683 px
box (from the font's own widths).

## Non-goals

Modern and Classic; icons for `Ground:` / `Air:` / `Inside:`; any other window's font (messages, timers, menus);
Chaos's own text; a Unicode string file.

## Checks

In-game check 36 (Tactical on): the tooltip draws in Comic Shanns with the icons and `→`, the `·` shows, nothing
is a box, and GenLauncher linked the second archive. Not provable in code: that GenLauncher links two files from
one add-on folder, and that the game sees a per-user font.

## As built (2026-12-03)

- `tools/tip_font.py` (icons, `iconize`, `mark_icons`, `check_unused`, `popup_wnd`, `build_font`, `text_px`);
  `cameo_names.tooltip_texts(..., iconize)` and `build_files` call it for `"tactical"` only; `build_cameo_names`
  writes `!!!!!!ChaosTipFont.gib` and `CCNTipMono.otf` next to the Tactical archive.
- Builder's call: Comic Shanns lacks 20 Latin-1 characters; the only one Chaos's text uses is `©` (once), so it
  draws fa-copyright (U+F1F9), as `·` draws the bullet. A test checks the font maps every character the Tactical
  text uses (0x80-0x9F aside: Chaos's Windows ellipsis and quotes, zero width in every font).
- The font: 127,632 bytes (subset to ASCII, Comic Shanns' Latin-1 and the 13 glyphs), name records 1, 3, 4, 6
  renamed (the source has no 16), MIT records 0 and 13 kept.
- Widest of our Tactical lines 586 px of the 682 px box (Burton's minigun line); the GDI mock of five real tips
  showed every icon, `→` and `·`.
- Modern and Classic unchanged (`A150079B...`, `5EA65E93...`); Tactical 71,600,044 bytes (`3EDD4800...`),
  `!!!!!!ChaosTipFont.gib` 12,844 bytes (`9CEE80B1...`). 577 tests pass (560 before).
- Final review fix: the boxes' `LabelSmall` template would have kept Comic Sans MS and shown the bare `¤ ¦ ¨...`
  letters, so `popup_wnd` sets each box to `HEADERTEMPLATE = "[NONE]"` and `SIZE: 14` (`tip_font.POINT`, size 7
  scaled; a `FONT` size is not scaled, so a screen narrower than 2229 px gets the same 14) and refuses unless all three
  boxes pair Arial 8 with LabelSmall. Also: Ctrl Bar Pro's archive is found next to `--chaos`, and fontTools is
  imported only to build the font, so Modern, Classic and the Unit Lookup page build without it. Rebuilt: the three
  look archives unchanged, `!!!!!!ChaosTipFont.gib` 12,835 bytes (`5CD4483F...`); 580 tests pass.

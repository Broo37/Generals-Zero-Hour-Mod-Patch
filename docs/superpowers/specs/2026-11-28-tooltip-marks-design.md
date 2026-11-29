# Chaos Tooltip Marks: short design

Approved by the user 2026-11-28 ("go A bro"). Small change.

## Why

When the user hovers a build or upgrade button, the tooltip lists "Strong vs. ..." and "Weak vs. ..." in the same
plain text as the rest of the description, so the most useful two lines are easy to miss. The user wants them to
stand out.

## Goals

- Every "Strong vs" / "Weak vs" line in Chaos v49's tooltips starts with a mark: `+ STRONG vs.` / `- WEAK vs.`
  (style A, the user's pick on 2026-11-27, confirmed 2026-11-28).
- A separate GenLauncher add-on, **Chaos Tooltip Marks**, that can be turned on or off by itself and works with any
  Cameo Names look.

## Non-goals and anti-goals

- No color, no emoji, no symbols outside Latin-1: the engine reads `Generals.str` one byte per letter
  (`GameText.cpp` translateCopy, `*inbuf & 0x00FF`) and draws the whole description in one color. Not possible
  without a modified game exe, which the user declined before.
- No rewording of any tooltip. Every other byte of Chaos's file stays as it is. Exception (user's call 2026-11-28,
  after the final review found it): the stray quote before the Rebel RPD upgrade's Strong/Weak lines is dropped,
  so those lines show in game.
- The 5 "Effective against ..." lines (tank shell buttons HE / AP / HESH, Flak Trooper's description) stay unmarked:
  they are part of the description, not the strong/weak summary (my call, told to the user).
- Failure even if it works: the add-on hides Chaos's own text changes after a Chaos update (stale copy). Rebuild
  after every Chaos update, as with Cameo Names.

## Facts found (2026-11-28)

- All tooltip text comes from Chaos's `Data\Generals.str` in `!Shw_ini.gib` (808,194 bytes, LF line ends). The
  engine reads a `Generals.str` before any `Generals.csf` (`GameText.cpp` init: string file first), so the
  game-folder `.csf` files (EnglishZH.big, !HotkeysLeikezeZH.big) do not matter. No other Chaos archive, map
  `.str` or installed add-on carries a "Strong vs" / "Weak vs" line.
- In that file: 391 "Strong vs" and 366 "Weak vs", every one at the start of a line: right after the string's
  opening quote, or after a `\n` escape followed by 0-2 spaces and, once, a stray quote (`\n "Strong vs.`,
  Rebel RPD upgrade; the engine ends that string at the stray quote, `GameText.cpp` readToEndOfQuote, so its
  Strong/Weak lines never show in game, with or without marks: 390 / 365 show; found in the final review). 15 of
  them have no dot ("Strong vs Tanks"). Each is followed by a space.
- The tooltip box grows taller to fit its text (`ControlBarPopupDescription.cpp`), so a line made longer by the
  mark wraps instead of being cut.
- The file is text only; no game rules change, so it should not cause a mismatch online with players who lack it.

## Approaches

1. **Separate add-on with a patched copy of `Generals.str`** (picked). Can be switched on/off alone; ours is the
   only add-on that ships this file.
2. Put the file into Chaos Private Tweaks: one add-on fewer, but marks could not be turned off without losing the
   mission tweaks.
3. Put it into each Cameo Names look: three copies to keep in step, and no marks without names.

## How (decided)

- `+ STRONG vs.` replaces `Strong vs.` / `Strong vs`; `- WEAK vs.` replaces `Weak vs.` / `Weak vs` (the dot is
  added where missing, my call so all lines look the same). Leading spaces stay; a stray quote just before the words
  is dropped (user's call 2026-11-28; today only the Rebel RPD upgrade).
- Archive `dist\!!ChaosTooltipMarks.gib` holding only `Data\Generals.str`. `!!` sorts before Chaos's
  `!Shw_ini.gib`, so the game keeps our copy. GenLauncher add-on folder `Addons\Chaos Tooltip Marks\1\`.
- Build from the installed Chaos archive (read only), like `build_cameo_names.py`.

## Left to the builder

File and function names, the exact pattern, test layout, install doc wording. Install itself waits for the user's
go (UAC prompt).

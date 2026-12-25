# Vanguard tooltips: a colour and an emoji per part (design, round 1)

Date: 2026-12-23. For our own Vanguard build (fork `Broo37/GeneralsVanguard`) and the Chaos-for-Vanguard package
(`tools/vanguard_mod.py`). Rounds 2 (drawing fixes) and 3 (live numbers) are separate, later designs.

## Why

Cameo Names packs a lot into each build tooltip (role, strong/weak, HP, speed, weapons, cooldowns), but the game
draws the whole text in one colour, so the parts run together. The user asked for a different colour per part and
for colour emoji (2026-12-22), tried four throwaway test builds, and approved the part table below on 2026-12-23
("its good bro"). Stock GenLauncher Chaos cannot do this; it works only in our own Vanguard build.

## What the player sees

The table the user approved:

| Part | Example | Colour (R,G,B) | Emoji |
|---|---|---|---|
| Unit name (title) | Laser Crusader | unchanged (white, yellow hotkey letter) | none |
| Cost | Dosh: 900 | white | money bag |
| Role (first text line) | Medium Tank. | white 255,255,255 | none |
| Description | Armed with a laser cannon. | grey 176,182,192 | none |
| Strong against | STRONG vs. Vehicles | green 96,224,96 | check mark |
| Weak against | WEAK vs. Infantry | red 255,96,88 | cross |
| Body numbers | HP 480 · Speed 40 · Build 10s | gold 255,208,64 | heart, dash, hammer |
| Weapon numbers | Ground: Range 150 · Dmg 80 | light blue 120,200,255 | target, burst |
| Power | Power -3 | gold | lightning |
| Cooldown, Research | Cooldown 4:00 | light purple 200,160,255 | stopwatch, microscope |
| Affects, Seats, Garrison, Max | Affects: Crusader, Paladin | light purple | people for seats |
| Requires / cannot build yet | Requires: Strategy Center | orange 255,160,48 | warning sign |
| Upgraded value | Dmg 80 » 100 | the number after » in bright green 144,255,144 | none |

Also approved:

- The weapon label ("Ground:", "Air:", "Ground + Air:", "Inside:") is white; its numbers are light blue.
- A thin grey line replaces the blank row between the description and the numbers block.
- The emoji pictures ship inside the Chaos-for-Vanguard package, not in a separate test archive.

## Goals, non-goals, anti-goals

- Goal: every build tooltip Cameo Names writes for Chaos is drawn with these colours and pictures in our build.
- Goal: a tooltip the code does not understand (another mod, plain Zero Hour, a line with none of the known words)
  still shows completely, in the stock colour.
- Non-goal: the generals' promotion screen, the unit-info panel, any tooltip outside the control-bar build popup.
- Non-goal: live numbers, line-length changes, box layout changes other than the divider line (rounds 2 and 3).
- Non-goal: emoji in the Classic and default Cameo Names looks. Emoji appear where the Tactical look puts its icon
  letters; other looks get colours only. (Claude's call: the user's Vanguard install uses Tactical.)
- Anti-goal: a changed source id (`ZH=0x6F0DE24F G=0xB3732330`); any text change in `Generals.str` that would look
  wrong in the official Vanguard exe or in GenLauncher; a missing or cut-off line.

## Approaches

| | Trade-off |
|---|---|
| A. The engine recognises the parts from the words and icon letters already in the text (picked) | No change to the text, so the same mod files look right in the official exe; a new wording needs a code change |
| B. The builder writes hidden tags into the text and the engine reads them | Exact, but the official exe and GenLauncher would show the tags as junk |
| C. A second text file with the colours, next to Generals.str | Exact and no junk, but two files to keep in step and a new loader |

A is what the four test builds proved on screen. The user left the how to Claude; this is Claude's call.

## How

Found in the source and proved by the test (`tooltip-spike` branch, commit `0bd9501`):

- `ControlBar::populateBuildTooltipLayout` (`ControlBarPopupDescription.cpp`) sets the whole description on one
  static text, `ControlBarPopupDescription.wnd:StaticTextDescription`, and sizes the box from ONE string of the
  whole text. A draw callback set on that window replaces the stock one-colour draw.
- The text is split at line breaks; each line is its own string in its own colour. Rows advance by the row pitch
  measured inside one multi-row string, and the block is pulled up if it would leave the box (the fix for the cut
  last row). The font is the gadget's own text font, not the window's.
- A picture is a mapped image drawn over blanks that replace the icon letter.

New in the real build:

- **Two files.** `GXTooltipParts.h`: pure text logic with no engine types (which part a line is; the runs inside a
  line: label, numbers, upgraded number; where pictures go). `GXTooltipDraw.h`: the engine drawing. The first is
  tested on GitHub like `ci/gxmodlist_test.cpp`. No new `.cpp`; where the headers live is the builder's choice as
  long as the source id check passes (it failed once this week for `ControlBar.h`).
- **Runs inside a line.** A line can hold more than one colour (white label + blue numbers, green upgraded number).
  Each run is its own string, placed after the width of the runs before it.
- **Missing picture.** If a mapped image is not found, the icon letter is drawn as text, as today. Nothing is blanked.
- **Divider.** The first blank row after the description is drawn as a 1-pixel grey line in the middle of that row.
- **Cost and Requires.** The cost is its own window in the popup; its picture is drawn to the left of it only if
  there is room, else skipped. "Requires" lines are found by word.
- **Pictures.** 16 Noto emoji (OFL-1.1) at 64 px in one texture, mapped as `CCNEmoji_<Name>`, built by the
  Chaos-for-Vanguard builder into its own archive in the mod folder and listed in the MODS list. The source PNGs
  and the licence text are committed under `tools/pictures/emoji/`.
- **Off switch.** None. The official exe ignores all of it.

## Left to the builder

- Exact word lists per part (from `tools/cameo_names.py` wording), and the order of the checks.
- The archive name and number in the Vanguard mod folder; removing the test archive `V025_TooltipEmojiTest.big`.
- Whether the divider needs a different row than the first blank one for upgrade and power tooltips.

## Checks

- Unit tests for `GXTooltipParts.h` on GitHub (every part in the table, an unknown line, a line with `»`, empty
  text, a line of only blanks, a very long line).
- Builder tests for the emoji archive (16 names, texture size, licence file present).
- Source id unchanged in the build log.
- In game (user): a unit, an upgrade, a general power and a building tooltip, each compared with the table; a plain
  tooltip without our lines still reads normally.

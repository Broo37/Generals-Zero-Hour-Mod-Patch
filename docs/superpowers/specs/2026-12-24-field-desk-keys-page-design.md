# Field Desk: a Keys page, read only (design, 2026-12-24)

Planned in the field-desk-app chat; built by the `vanguard-mod-manager` chat (Field Desk on branch
`vanguard-mods-list`, the game part on a new fork branch).

## Why

User, after the new look ("looks great bro"): "can we continue on keyboard shortcut but only view and cant edit?",
then "i want to know what combination of key shortcut and key shortcut available to game". They want one place that
answers "which keys and key combinations does my game have", without being able to break anything.

## What the user decided

- General game keys and their combinations (camera, groups, selecting, screen), not the letter on every build button.
- View only.
- Approach A below ("your pick bro go build bro"): the user handed the how to the planner and gave the go.

## Approaches

| | What | Trade-off |
|---|---|---|
| **A. The game writes its own list (picked)** | Our game build saves its final key table to a file at every start; Field Desk shows it | Always true, in the game's own names; needs a small game-build change and one game start per mod |
| B. Field Desk reads the files | Parse the mod's `CommandMap.ini`, `GXUserKeys.ini`, `Options.ini`, plus a hand-kept list of the built-in keys | Shows at once, no new build; a re-implementation of the engine's rules that goes stale |
| C. B now, A later | Both | Twice the work for a page read now and then |

Why A: the final table is mixed from four places (checked in `MetaEvent.cpp::generateMetaMap` on fork `my-build`
727254f): every shipped `CommandMap.ini` (the mod's wins: Chaos ships 93 records; `Data\English\CommandMap.ini`
adds `SELECT_HERO`), then `<user data>\GXUserKeys.ini`, then about 20 defaults written in code for records still
unbound (lines 1164-1390), then Vanguard's "general" chords from `Options.ini` (`GXSelectInfantryKey`,
`GXSelectAllKey`, `GXIdleWorkerKey`, `GXCameraResetKey`, `GXFriendsKey`, the spectator keys). Only the game knows the
result for certain.

## Part 1: the game writes `GXKeyList.txt` (fork branch `key-list`)

At the end of `MetaMap::generateMetaMap()`, after the defaults and the chord checks, write
`<user data>\GXKeyList.txt` (the folder of `GXHud.ini`), replacing the old one. UTF-8, `\n` lines, tab-separated,
written to a temporary name and renamed. A failed write is one `[GXKEYS]` line on stderr and nothing else: it must
never stop the game. Render-side only: nothing the simulation reads.

```text
# GXKeyList 1
# mod=<the -mod argument as given, empty for none>
<source>\t<action>\t<key>\t<mods>\t<transition>\t<usable>\t<category>\t<name>\t<description>
```

| Field | Content |
|---|---|
| `source` | `map` = a meta-map record (from a CommandMap file, `GXUserKeys.ini`, or a code default; the reader does not need to know which); `general` = one of Vanguard's chords held outside the meta map (`s_gxSelectInfantry` and the others in `MetaEvent.cpp`, the friends key, the spectator keys); `ours` = a key of our own features (the range-rings hold key, and any other key our branches read) |
| `action` | `map`: `GameMessage::getCommandTypeAsString` without the `MSG_META_` prefix. `general` / `ours`: the setting's name (`GXSelectInfantryKey`, `RingsHoldKey`) |
| `key` | The INI spelling (`KEY_F1`, `KEY_KP8`, `KEY_NONE`) |
| `mods` | `NONE`, `CTRL`, `ALT`, `SHIFT`, `SHIFT_CTRL`, `CTRL_ALT`, `SHIFT_ALT`, `SHIFT_ALT_CTRL` |
| `transition` | `DOWN`, `UP`, `DOUBLEDOWN` |
| `usable` | The record's places, space separated (`GAME`, `SHELL`, `OBSERVER`) |
| `category` | The record's category name, `-` for none |
| `name`, `description` | The record's translated `DisplayName` / `Description` as UTF-8, tabs and line breaks turned into spaces, empty when the record has none. For `general` / `ours`: a short English name written in the code |

Every meta-map record is written, bound or not (`KEY_NONE` + `NONE` = unbound); the reader decides what to show.
The exe then contains the bytes `GXKeyList.txt`, which is how Field Desk knows the build can do it.

## Part 2: the Keys page in Field Desk

- A second page in the top bar, **Keys**, after Library. It reads only; it has no control that changes anything, so
  unlike every other page it also works while the game runs.
- First line: "Keys of <mod>, as the game had them at its last start (<date and time of the file>)." When the file's
  mod is not the picked mod: "This list is from <mod>. Start the game with <picked mod> to refresh it."
- No file: "Start the game once to fill this list." The staged exe lacks the bytes `GXKeyList.txt`
  (`chaos_desk.build_has`): "This game build cannot list its keys yet. Stage a newer build."
- A search box filters by key or by action text. A count: "64 keys shown, 12 actions have no key."
- **Rows:** the key combination as key caps ("Ctrl" + "F1"), then the name, then the description in smaller text.
  Words for keys in plain form: `KEY_KP8` -> "Numpad 8", `KEY_TICK` -> "` (backtick)", `KEY_ESC` -> "Esc",
  arrows as words. A modifier with `KEY_NONE` reads "Hold Ctrl".
- **Folding** (planner's call): records whose actions differ only by a trailing number and whose keys run in order
  become one row: "Ctrl + 0-9, Make group". `BEGIN_X` / `END_X` pairs become one row for X ("Hold Numpad 8, Zoom in").
- **Sections** (planner's call), in this order, each a heading with its rows; an empty section is not drawn:
  Camera, Saved views, Groups, Selecting, Orders, Screen, Chat and beacons, Speed and replay, Vanguard extras
  (`general`), Our build (`ours`). A table in `chaos_desk.py` maps action names to a section; an action it does not
  know goes by its category, else to a last section "Other".
- **Names:** the file's `name` when it has one (the mod's own words stay, even odd ones: Chaos calls the X key
  "Scatter"); else a plain name from a table in `chaos_desk.py` for the records that ship without one (camera,
  chat, beacon, the code defaults); else the action name in sentence case.
- **"Changed by you"** mark on a row whose action has a block in `<user data>\GXUserKeys.ini` (Field Desk reads the
  block names; today `TOGGLE_GAME_HUD` and `TOGGLE_HUD_OVERLAY`).
- Unbound actions are listed folded at the end ("12 actions have no key"), names only.
- Debug-only records (`DEMO_*`, `DEBUG_*`, `CHEAT_*`) are not shown.
- Looks: the new look's own components (the brief on the branch,
  `docs/superpowers/specs/2026-12-24-field-desk-new-look-brief.md`, and its direction contract); two columns of
  sections at 1300 px wide, one below about 900.

## Non-goals

Changing a key (stays with Vanguard's launcher). The letters on build buttons and per-general command sets. Printing
or exporting the list.

## Checks for the user

1. With the new game build staged: start Chaos once, close it, open Field Desk -> Keys shows the list with
   "Keys of Shockwave Chaos".
2. F10 and F11 carry "changed by you"; Caps Lock (range rings) is under Our build.
3. Type "group" in the search box: only the four group rows stay.
4. Pick Zero Hour in Library, open Keys: it says the list is from Shockwave Chaos.
5. With the game running, the Keys page still opens and shows the list.

## Left to the builder

Names of functions and of the `ours` actions; which of our branches read a key (list them all); the exact plain
names; whether the unbound list is shown at all if it is long. The fork branch joins `try-all` for the next combined
build; staging and the load check follow the usual rules (game closed, ask before starting the game).

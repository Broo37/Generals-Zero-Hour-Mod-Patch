# Field Desk: settings on their own page (short design, 2026-12-24)

Planned in the field-desk-app chat; built by the `vanguard-mod-manager` chat on branch `vanguard-mods-list`.

## Why

The user opened the real window after the Graphics box was built: "the settings is mixed with mod bro i rather have
setting outside the mods because it is global setting for game". Today every box hangs under the picked mod's name
on one long sheet, although only two of them change with the mod.

## What the user approved ("this is right bro", shown as a sketch and a table)

- Two pages with a switch at the top of the window: **Mods** and **Settings**.
- **Mods** keeps what changes per mod: the mod list on the left; on the sheet the mod's name and facts, Add-ons
  (Chaos only, with the build log and "Build again"), and "In this mod".
- **Settings** holds what is the same for every mod: **Graphics** (with Speed and extras), **Game screen** (HUD look
  and its example, your picture, range rings, strike warnings, hotkey letters, zoom-out, font, names, flight
  recorder), **Vanguard patches**.
- Settings has its own short list on the left (Graphics / Game screen / Patches) instead of one long scroll.
- Build and Play stay at the bottom of both pages.
- Nothing changes in what is saved or how: this only moves things on the page.

## Approaches

| | What | Trade-off |
|---|---|---|
| **Switch at the top (picked)** | Mods / Settings as two pages | A setting never looks like one more mod |
| "Settings" entry in the left mod list | One page, settings as a list entry | Less new chrome, but settings sit among mods again, which is the complaint |
| Keep one sheet, reorder | Settings first, mod parts last | Still mixed under the mod's name |

## Planner's calls (not picked by the user row by row)

- The window opens on **Mods** every time (the picked page is not saved). The pending hint, the message bar and the
  footer are shared.
- On Settings the left list shows one section at a time; it opens on Graphics. Section and page are kept while the
  window is open (the half-second state poll must not jump back).
- The sheet's "Ours" / "From Vanguard" owner lines go: on Mods the left list already says it. On Settings, Graphics
  and Patches carry the small caption "Vanguard's own settings" / "Only for this copy of the game", Game screen
  "Our build's extras".
- The footer button "Game settings" (it opens Vanguard's launcher) is renamed **Vanguard's launcher**, with its
  caption "Sound, keys, updates", so it is not confused with the new Settings page.
- The Names rows stay under Game screen (the user was asked and did not move them); their line already says they
  need the Live names add-on.
- When Build is waiting ("Changes not built yet") and the user is on Settings, the Mods switch shows a small dot, so
  the reason Play is disabled is findable.
- The Settings page is the same for Zero Hour and every mod; "Open mod folder" / "Open maps folder" stay on Mods.

## Not changed

Python (`chaos_desk.py`, `app.py`), the state, every saved file, the tests' behaviour. Keyboard use must keep
working: the two switches are real buttons with `aria-pressed` (or a tablist), reachable by Tab.

## Checks for the user

1. Field Desk opens on Mods: only the mod list, Add-ons and "In this mod".
2. Settings shows Graphics; the left list switches to Game screen and Patches; every row still shows your values.
3. Change one setting, switch to Mods and back: it kept the value, and you are still on Settings while you work.
4. Play works from both pages.

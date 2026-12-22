# Vanguard: a "Mods" list on the main menu (design)

2026-12-22. The user: "mods manager that patch/add-on has been applied ingame", then "list only for now bro", then
"button on the main menu bro, your pick".

## Why

The user plays Shockwave Chaos on Generals Vanguard with add-ons we copy in by hand (`build_vanguard_chaos.py`).
Nothing in the game says which mod, add-ons and fixes it really loaded. Vanguard's launcher (a closed program, not
in the fork) shows only the mod's folder name.

## Goals

- A **MODS** button on the main menu of our own Vanguard build. It opens a panel that lists what the game loaded at
  this start: the mod, its add-ons, our fixes, and Vanguard's own patch archives.
- Friendly names ("Chaos Zoom Out") for a mod folder our builder wrote; raw archive names for any other mod.
- Small and self-contained, on its own branch of the fork, so it can become a PR later.

## Non-goals

- No switches: nothing is turned on or off here (maybe a later round, built on this list).
- Nothing during a match, no hotkey.
- No change to the official install or to Vanguard's launcher.
- Map copies are not listed: maps are not loaded at start.

## Anti-goals

- The simulation must not change: Vanguard's source id stays `0x6F0DE24F`, as with the two earlier patches.
- The list must never claim something that is not loaded. It is built from the archives the game mounted, not from
  the names file alone.

## Approaches

| | What | Verdict |
|---|---|---|
| A | Button on the main menu, panel drawn with the engine's code-built menu kit (`CodeGui`) | **Picked by the user.** Needs no menu art, so it also works on Chaos's own menu |
| B | Hotkey, also during a match | Declined: the loaded set cannot change mid-match, and Chaos + Ctrl Bar Pro already use many keys |
| C | Separate manager program outside the game | Not what the user asked for ("in game"); stays an option for the switches round |

## Design

**Engine (fork `Broo37/GeneralsVanguard`, branch `mods-list` on upstream `95560b4`, no AI lines in commits):**

- New `GXModsPanel.h/.cpp` next to `GXProRulesPanel` (GameClient GUI, client code only).
- `MainMenu.cpp` adds one small button, made the way the "update" button is made (`CodeGuiRetailButton`, placed
  with `CodeGuiMapAuthoredRect`). The button must not cover Chaos's or stock Zero Hour's menu buttons, nor the
  update button (bottom right) and the version line (bottom centre). Builder's call where; bottom left is the
  first try.
- The panel is a modal root window, like the Pro Rules panel: a title, a scrolling list, a CLOSE button. Esc closes
  it. It is closed and destroyed when the main menu shuts down.
- Rows come from `TheArchiveFileSystem->forEachMountedArchive`, sorted into groups:
  - **Mod**: archives under `TheGlobalData->m_modDir` (or the single `m_modBIG`). Header = the mod's name
    (`GENERALSX_MOD_NAME`, else the folder name, as `gxModName` in `LANAPICallbacks.cpp` does). No mod: "Mod: none".
  - **Vanguard**: archives for which `isOverlayArchive` is true or that lie in the patch overlay folder.
  - **Game**: one summary row with the count of the rest (Zero Hour's and Generals' own archives).
- **Names file** (optional): `<mod folder>\gxmodlist.txt`, plain text, one line per archive:
  `<archive file name> | <group> | <display name>`. Lines sharing group + display name fold into one row with a
  count (Chaos's 13 archives = one row "Shockwave Chaos 49"). A mounted mod archive without a line shows its file
  name under the group "Other". A line whose archive is not mounted is ignored. The file is untrusted text: cap its
  size (64 KB), line length and row count, and show unreadable bytes as `?`.
- All text is hard-coded English through `FETCH_OR_SUBSTITUTE`, as Vanguard's own new screens do.

**Builder (this repo):**

- `vanguard_mod.build` also writes `gxmodlist.txt`: Chaos's own archives as "Mod | Shockwave Chaos 49", each
  add-on archive as "Add-ons | <GenLauncher add-on name>", the loose-files and fixes archives as
  "Fixes | Chaos for Vanguard ...". The launcher accepts `.txt` in a mod folder (the manifest already lies there).
- `python -I build_vanguard_chaos.py --names` writes only that file (no archive is touched).
- `write_caption_font` skips the write when the file already holds the same bytes. Today a real build stops with
  "permission denied" while Windows still has the font loaded (seen 2026-12-22).

**Build and install:** as in `docs/vanguard-exe-fix.md`: GitHub Actions on the fork, `my-build` = side-bar fix +
player HUD + mods list, `stage.ps1` into `C:\dev\GeneralsX-run`. Patch file `tools/vanguard_exe/mods-list.patch`.

## Tests and checks

- Engine: the grouping and the names-file reader are plain functions in a header, with no window code, so a small
  standalone test program can compile and run them in the fork's workflow.
- Builder: unittest for the names file (every archive the build writes has exactly one line; names come from the
  add-on folders), for `--names`, and for the font skip.
- Source id printed by the build = `0x6F0DE24F`.
- Load check with no window (ask the user first: it makes a sound).
- In game (the user): MODS button shows on Chaos's main menu and covers nothing; the panel lists Shockwave Chaos,
  the 7 add-ons that are on, the fixes, Vanguard's patches; CLOSE and Esc work; the other menu buttons still work;
  the official Vanguard is unchanged.

## Left to the builder

Exact button place and size, panel size and fonts, row wording, how the standalone test is wired into the workflow.

## Size

A small project: one new engine file pair, a few lines in `MainMenu.cpp`, a small builder change, tests, one doc.

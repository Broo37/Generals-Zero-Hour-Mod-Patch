# Vanguard Mods List Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A MODS button on the main menu of our own Vanguard build that lists the mod, add-ons, fixes and Vanguard patches the game loaded at this start.

**Architecture:** The engine reads the archives it mounted and sorts them into groups with a header-only, window-free module (`GXModList.h`); a small panel (`GXModsPanel`) draws the rows. Friendly names come from an optional `gxmodlist.txt` in the mod folder, which our Chaos for Vanguard builder writes.

**Tech Stack:** C++ (Vanguard 0.9.96 engine, fork `Broo37/GeneralsVanguard`, clone `C:\dev\gx`, built by GitHub Actions), Python 3 unittest (this repo).

**Spec:** `docs/superpowers/specs/2026-12-22-vanguard-mods-list-design.md`

## Global Constraints

- Engine branch `mods-list` starts at upstream `95560b4` and holds this change only; commits there carry no AI lines and no personal names (Vanguard's PR rules). The CI workflow and the test program live on the fork's `main`, never on `mods-list`.
- Client code only. The build's source id must stay `0x6F0DE24F`.
- The list shows only archives the game mounted; a names line for an archive that is not mounted is ignored.
- Names file: `<mod folder>\gxmodlist.txt`, lines `<archive file name> | <group> | <display name>`, `;` starts a comment. Caps: 64 KB, 256 lines, 96 characters per field; a byte outside 0x20-0x7E shows as `?`.
- The official install (`%LOCALAPPDATA%\Programs\GeneralsVanguard`) is never changed. The game is never started without asking the user first.
- Searches use `rg`, never grep. Worktrees only under `.claude\worktrees\`.
- Correction to the spec: `write_caption_font` already skips an unchanged file, so the "skip when same" item is dropped. The 2026-12-22 "permission denied" means main's font bytes differ from the installed file; that is a separate question and is not touched here. `--names` never writes the font.

## Review Focus

1. Game started with no mod: the panel shows "Mod: none" plus the Vanguard and Game rows, never an empty panel. (Task 2 test.)
2. `gxmodlist.txt` is damaged, huge, has a BOM, CRLF ends or binary bytes: the caps apply and the list still builds from the mounted archives. (Task 2 tests.)
3. A mod folder without the names file (any other mod), or a mounted archive with no line: raw file names under "Other". (Task 2 test.)
4. The mod folder's path is spelled differently from the mounted paths (case, `/` against `\`, trailing slash), or the mod is one `.big` file (`-mod x.big`): archives still land in the mod's groups. (Task 2 tests.)
5. The panel is open when every window is destroyed at once (match start, quit): no stale pointer, and the next main menu can open it again. (Task 3: same pattern as `GXProRulesPanel`, checked by the reviewer and in game.)

---

> **As built (2026-12-22), where it differs from the tasks below:** no `CMakeLists.txt` line and no `GXModsPanel.cpp`.
> The engine's `CMakeLists.txt` is part of the source id, so a new line there moved it (first build: `0x91193FA5`).
> Both headers are header-only and `GXModsPanel.h` holds the whole panel; `MainMenu.cpp` alone includes it.
> Added after the plan, on the user's ask: a fourth names-file field, a note on what each row changes.

### Task 1: Builder writes the names file

**Files:**
- Modify: `tools/vanguard_mod.py`, `build_vanguard_chaos.py`
- Test: `tests/test_vanguard_mod.py`

**Interfaces:**
- Produces: `vanguard_mod.MOD_LIST = "gxmodlist.txt"`; `mod_list_lines(paths, loose, fixes) -> list[str]`; `write_mod_list(mod_dir, paths, loose, fixes, log=print) -> str` (the path); `build()` calls it; `build_vanguard_chaos.py --names`.

- [ ] **Step 1: Failing tests** in a new `ModListTests` class (temp folders, as `BuildTests` does):
  - `test_every_archive_the_build_writes_has_one_line`: for Chaos archives + two add-on folders + loose + fixes, the first fields of the lines equal `set(target_names(paths).values()) | set(extra_names(...).values())`, each once.
  - `test_groups_and_names`: a path under `...\GLM\Shockwave Chaos Mod\49\` gives `| Mod | Shockwave Chaos 49`; under `...\Addons\Chaos Zoom Out\1\` gives `| Add-ons | Chaos Zoom Out`; the loose archive `| Fixes | Chaos's own movies`; the fixes archive `| Fixes | Chaos for Vanguard fixes`.
  - `test_fields_stay_inside_the_engine_caps`: no field over 96 characters, all ASCII, no `|` inside a field; an add-on folder name that breaks this raises `VanguardMismatch`.
  - `test_build_writes_the_file_and_names_only_touches_nothing_else`: after `build()`, `gxmodlist.txt` exists and `stray_files(mod_dir)` is still empty; `write_mod_list` on a built folder changes no `.big` (mtime and size).
- [ ] **Step 2:** Run `python -I -u -m unittest discover -s tests -t . -p "test_vanguard_mod.py"`; the new tests fail.
- [ ] **Step 3:** Implement. The mod row's version comes from `CHAOS_VERSION`; the add-on name is the folder two levels above the archive. File is ASCII, CRLF, first line a `;` comment saying who wrote it. `--names` in `main()` runs `write_mod_list` and `warn()` only.
- [ ] **Step 4:** Run the same file; all pass.
- [ ] **Step 5:** Commit.

### Task 2: `GXModList.h`, the window-free list logic

**Files (fork):**
- Create on `mods-list`: `GeneralsMD/Code/GameEngine/Include/GameClient/GXModList.h` (std headers only), plus its line in `GeneralsMD/Code/GameEngine/CMakeLists.txt` next to `GXProRulesPanel.h`.
- Create on `main`: `ci/gxmodlist_test.cpp`, `.github/workflows/test-modlist.yml` (input `ref`; checks out `main` and the ref, compiles the test with `cl /std:c++20 /W4 /WX /EHsc` against the ref's header, runs it). Copies of both go in this repo's `tools/vanguard_exe/`.

**Interfaces:**
- Produces, in `namespace GXModList`:
  - `struct Mounted { std::string path; bool overlay; };`
  - `struct NameLine { std::string archive, group, name; };`
  - `struct Row { std::string group, name; int archives; };`
  - `std::vector<NameLine> parseNames(const char *text, size_t length);`
  - `std::vector<Row> build(const std::vector<Mounted> &mounted, const std::string &modDir, const std::string &modBig, const std::string &modName, const std::vector<NameLine> &names);`
- Row order: the names file's groups in first-seen order, rows in file order (lines with the same group and name fold into one row, `archives` = how many are mounted); then group `Other` (mod archives with no line, by file name); then `Vanguard` (overlay archives, by file name); then one `Game` row, name `Zero Hour's own files`, `archives` = the rest. With no mod: first row group `Mod`, name `none`, `archives` 0. With a mod and no `Mod`-group line, a first row `Mod` / `modName` with `archives` 0.
- An archive is the mod's when its path lies under `modDir` or equals `modBig`, comparing without case, with `/` = `\`, ignoring a trailing separator. Names lines match on the file name only, without case.

- [ ] **Step 1: Failing test program** `ci/gxmodlist_test.cpp` (plain `main`, exits 1 on the first failed check, prints its name). Cases: Chaos-like set (3 `Mod` lines fold to one row of 3; 2 add-ons; 1 fix; 2 overlay; 4 game); no mod; no names file; unmounted line ignored; mixed-case and forward-slash `modDir`; single-file `modBig`; `parseNames` on BOM + CRLF, a `;` line, a line with 2 fields (skipped), a 200-character field (cut to 96), bytes 0x01 and 0xE9 (`?`), 300 lines (256 kept), a 100 KB text (only the first 64 KB read).
- [ ] **Step 2:** Push `main`; run `gh workflow run test-modlist.yml -R Broo37/GeneralsVanguard -f ref=main`; it fails (no header).
- [ ] **Step 3:** Write the header on `mods-list`, push.
- [ ] **Step 4:** Run the workflow with `-f ref=mods-list`; it passes.
- [ ] **Step 5:** Commit (fork: both branches; this repo: the two copies).

### Task 3: The panel and the main-menu button

**Files (fork, `mods-list`):**
- Create: `GeneralsMD/Code/GameEngine/Include/GameClient/GXModsPanel.h`, `GeneralsMD/Code/GameEngine/Source/GameClient/GUI/GXModsPanel.cpp` (+ CMake lines next to `GXProRulesPanel`).
- Modify: `GeneralsMD/Code/GameEngine/Source/GameClient/GUI/GUICallbacks/Menus/MainMenu.cpp` (create the button where the menu is set up; destroy next to `updateNotifyButton` at the shutdown; open the panel in the `GBM_SELECTED` chain next to `updateNotifyButton`).

**Interfaces:**
- Consumes: Task 2's `GXModList`; `TheArchiveFileSystem->forEachMountedArchive` and `isOverlayArchive`; `TheGlobalData->m_modDir`, `m_modBIG`; env `GENERALSX_MOD_NAME` (name rule as `gxModName` in `LANAPICallbacks.cpp`); `CodeGuiRetailButton`, `CodeGuiMapAuthoredRect`, `CodeGuiListbox`, `CodeGuiRetailCloseButton`.
- Produces: `namespace GXModsPanel { GameWindow *createButton( GameWindow *parent ); void destroy( void ); Bool handleSelected( GameWindow *control ); Bool isOpen( void ); }`

- [ ] **Step 1:** Button: label `MODS`, tooltip `What this game loaded`, 70x24 at authored rect (8, 568)-(78, 592) (bottom left; the update button owns the bottom right and the version line the bottom centre). Created once per main-menu init, child of `parentMainMenu`.
- [ ] **Step 2:** Panel: modal root window with `panelSystem`/`panelInput` as in `GXProRulesPanel.cpp` (Esc closes; survives `winDestroyAll` the way that file documents). Authored size 440x380, centred. Title `LOADED MODS`; one list box, a group header line then its rows indented, a row with `archives` > 1 ends in ` (N archives)`; CLOSE button. The names file is read with the engine's file API from `m_modDir`, at most 64 KB.
- [ ] **Step 3:** Build: merge `mods-list` into `my-build`, `gh workflow run build-win64.yml -R Broo37/GeneralsVanguard -f ref=my-build`. Expected: green, and the log line `SimID source digest: ZH=0x6F0DE24F`.
- [ ] **Step 4:** Commit on `mods-list`; export `tools/vanguard_exe/mods-list.patch` (`git diff 95560b4..mods-list`) into this repo and commit.

### Task 4: Stage, check, document

**Files:** `docs/vanguard-exe-fix.md`, `README.md` row, memory note `vanguard-exe-fix.md` (+ a new `vanguard-mods-list.md`), `tools/vanguard_exe/` copies.

- [ ] **Step 1:** Download the artifact, back up the staged exe to `dist\backup\2026-12-22-vanguard-run-before-mods-list\`, run `stage.ps1` (as in `docs/vanguard-exe-fix.md`), compare SHA-256 with `BUILD.txt`.
- [ ] **Step 2:** `python -I build_vanguard_chaos.py --names`; check `gxmodlist.txt` names exactly the `V###_*.big` files in the mod folder.
- [ ] **Step 3:** Ask the user, then the no-window load check with `-Exe C:\dev\GeneralsX-run\generalszh.exe`. Expected: `result: marker`, no crash report.
- [ ] **Step 4:** Doc section "The Mods list" + in-game checks 7-10 (button shows and covers nothing on Chaos's menu; rows = Shockwave Chaos 49, the 7 add-ons on, 2 fixes, Vanguard's patches, the game row; CLOSE and Esc; other menu buttons still work, start a skirmish and come back, open it again).
- [ ] **Step 5:** Full suite in parallel parts, in the background; commit; one fresh reviewer on the whole branch (both repos); fix findings test-first.

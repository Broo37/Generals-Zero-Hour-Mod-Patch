# Vanguard Live Button Names Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Our Vanguard build draws unit names and badges on button pictures at draw time, fed by a small list the Cameo Names builder writes, replacing the 75 MB of redrawn pictures.

**Architecture:** Engine side, one new client header holds the list reader, the fit rule and the drawing; each push button carries a "name source" that the control bar sets and the push-button draw code reads. Builder side, `build_cameo_names.py` gets a fourth look, `live`, that ships the list, a badge sheet and the unchanged tooltip text.

**Tech Stack:** C++ (fork `Broo37/GeneralsVanguard`, branch `live-names` off `95560b4`, CI workflow `build-win64.yml`), Python 3 + Pillow (cnc-generals branch `vanguard-live-names`), unittest.

**Spec:** `docs/superpowers/specs/2026-12-24-vanguard-live-names-design.md`

## Global Constraints

- Search with `rg` or the Grep tool only; never grep / `git grep`. Shell = PowerShell.
- Git worktrees only inside `<project>\.claude\worktrees\<name>`, path written literally.
- Fork commits: no AI attribution lines, no personal names. cnc-generals commits: repo-local noreply identity plus the two attribution lines.
- No edit to any file inside the simulation source digest (`ControlBar.h`, anything under `Core/GameEngine/Include/Common`, GameLogic). After the engine branch builds, the source id must equal the id of its base (`95560b4`).
- Never start the game, even headless, without telling the user first, except where the user has already said to go on without asking for the task at hand.
- Never stage a build while the game runs. Back up the staged exe and BUILD.txt first.
- `dist\` is never committed. Chaos's and Vanguard's files are read, never edited.
- Tooltip text (`Data\Generals.str`) of the live look equals the Tactical look's, byte for byte.
- A row with an empty name means "draw no name"; the game-text fallback is only for sources with no row.

## Review Focus

1. A queue, passenger or garrison slot whose button data is a cancel/exit command: the name must be the pictured unit's, never the command's, and must clear when the slot empties.
2. A General's Power with science levels on the shortcut bar: the name must follow the level shown.
3. A button whose list row has an empty name, and a `NonCommand_*` button: nothing is drawn, not the raw game text.
4. A name too long for one line, and one too long for two: wraps to two balanced lines, then shrinks, never spills outside the button.
5. No `GXNames.ini`, a malformed one, and `NameSize` outside 60..160: defaults, clamped, no crash.

---

### Task 1: The list format and the fit rule (engine, pure code + host test)

**Files:**
- Create: `Core/GameEngine/Include/GameClient/GXButtonNamesCore.h` (no engine includes: `<string>`, `<vector>`, `<unordered_map>` only)
- Create: `tests/gx/button_names_core_test.cpp`, `tests/gx/README.md` (how to compile and run it with the CI's MSVC or any C++17 compiler)

**Interfaces (namespace `gxnames`):**
- `struct Row { std::string name; std::string kind; std::string air, ground, detect, hide; bool power; };`
- `struct List { std::unordered_map<std::string, Row> buttons, things, upgrades; };` keys lowercased.
- `List parseList(const char *text, size_t size);` tab-separated rows `B`/`T`/`U` as in the spec; `#` comment lines, blank lines, CRLF, a UTF-8 BOM and rows with too few fields are tolerated (missing fields = empty).
- `const Row *find(const std::unordered_map<std::string, Row> &, const char *key);` case-blind.
- `struct Settings { bool names = true, badges = true; int nameSize = 100; std::string nameFont; };`
- `Settings parseSettings(const char *text, size_t size);` keys `Names`, `Badges`, `NameSize`, `NameFont`, case-blind, `;`/`#` comments, On/Off/Yes/No/True/False/1/0; `nameSize` clamped to 60..160.
- `std::vector<std::string> twoLines(const std::string &name);` the split `tools/cameo_names.py::_two_lines` makes (port it exactly; read that function first).
- `template <class Measure> Fit fit(const std::string &name, int width, int fullPoints, int minPoints, Measure widthOf);` with `struct Fit { int points; std::vector<std::string> lines; };` and `widthOf(line, points) -> int`: one line at `fullPoints` if it fits, else `twoLines` at the largest size from `fullPoints` down to `minPoints` at which every line fits, else `minPoints` (the rule of `tactical_fit`).

- [ ] **Step 1:** Write the host test: a list with all three row kinds, a comment, a short row, CRLF and a BOM; settings with every key, a bad `NameSize` (5 and 900) and an unknown key; `twoLines` on the same inputs the Python tests of `_two_lines` use; `fit` with a fake measure (`len * points / 2`).
- [ ] **Step 2:** Compile it and see it fail (header missing).
- [ ] **Step 3:** Write the header.
- [ ] **Step 4:** Test passes.
- [ ] **Step 5:** Commit on fork branch `live-names`.

### Task 2: A button's name source

**Files:**
- Modify: `Core/GameEngine/Include/GameClient/Gadget.h` (`PushButtonData`: add `UnsignedByte gxNameKind; const void *gxNameRef;` after `hotKeyLabel`)
- Modify: `Core/GameEngine/Include/GameClient/GadgetPushButton.h`, `Core/GameEngine/Source/GameClient/GUI/Gadget/GadgetPushButton.cpp`
- Modify: `Core/GameEngine/Source/GameClient/GUI/ControlBar/ControlBar.cpp` (`setControlCommand`, the two `copyImagesFrom` call sites via the side table, `setPortraitByObject` is Task 6)
- Modify: `Core/GameEngine/Source/GameClient/GUI/ControlBar/ControlBarCommand.cpp` (`populateBuildQueue`, `populateInvDataCallback`, the queue reset), `ControlBarStructureInventory.cpp` (`populateButtonProc`)

**Interfaces:**
- `enum GXNameKind { GX_NAME_NONE = 0, GX_NAME_BUTTON, GX_NAME_THING, GX_NAME_UPGRADE };`
- `void GadgetButtonSetNameSource(GameWindow *g, GXNameKind kind, const void *ref);` (creates the `PushButtonData` like `GadgetButtonSetHotKeyLabel` does; `getNewPushButtonData` zeroes the two fields)
- `GXNameKind GadgetButtonGetNameSource(GameWindow *g, const void **ref);`
- In the new client header of Task 3: `void gxnames::noteLevelButton(const CommandButton *shortcut, const CommandButton *level);` and `const CommandButton *gxnames::levelButtonOf(const CommandButton *shortcut);` (side table; cleared in `ControlBar::reset`).

Rules: `setControlCommand` sets `GX_NAME_BUTTON` with the command, or `GX_NAME_NONE` when the command's name starts with `NonCommand_` or its type is an exit/cancel command (`GUI_COMMAND_EXIT_CONTAINER`, `GUI_COMMAND_EVACUATE`, `GUI_COMMAND_CANCEL_UNIT_BUILD`, `GUI_COMMAND_CANCEL_UPGRADE`: check the enum names in `ControlBar.h`). The queue sets `GX_NAME_THING` / `GX_NAME_UPGRADE` right after it overwrites the picture and `GX_NAME_NONE` where it resets a slot. Passenger and garrison callbacks set `GX_NAME_THING` after the picture; an empty slot stays `GX_NAME_NONE`.

- [ ] **Step 1:** Add the fields, setter, getter. **Step 2:** Set them at each site above. **Step 3:** Compile via CI (`gh workflow run build-win64.yml -R Broo37/GeneralsVanguard --ref main -f ref=live-names -f target=z_generals`). **Step 4:** Commit.

### Task 3: Reading the list and settings, and drawing

**Files:**
- Create: `Core/GameEngineDevice/Include/W3DDevice/GameClient/GXButtonNames.h` (includes `GameClient/GXButtonNamesCore.h`)
- Modify: `Core/GameEngineDevice/Source/W3DDevice/GameClient/GUI/Gadget/W3DPushButton.cpp` (`W3DGadgetPushButtonImageDrawOne`: call after the picture block, before the overlay image)
- Modify: `Core/GameEngine/Source/GameClient/GlobalLanguage.cpp` (register `fonts\Rajdhani-Bold.ttf` beside the exe, next to Russo One) and add `Rajdhani-Bold.ttf` + its OFL text wherever `RussoOne-Regular.ttf` lives in the repo and is copied into the build artifact.

**Interfaces (namespace `gxnames`):**
- `void drawOnButton(GameWindow *window, const ICoord2D &start, const ICoord2D &size);` reads the window's name source; returns at once when names and badges are both off or the source is none.
- `void reload();` drops the list, settings and caches; called from `ControlBar::reset` (match start/end) so a new mod or map picks up its list.
- Internals: list loaded lazily from `Data\GXButtonNames.txt` via `TheFileSystem->openFile` (open and check for null; no `doesFileExist`); settings from `<user data>GXNames.ini` via `fopen`; `DisplayString` cache keyed by (text, font); font cache keyed by points; face = `Settings::nameFont`, else `"Rajdhani"`, falling back to `"Arial"` when `getFont` returns null.
- Name for a source: its row's name (empty = draw none); with no row: the CommandButton text label through `HotKeyManager::labelWithHotKey(label, AsciiString::TheEmptyString)`, `ThingTemplate::getDisplayName()`, or `TheGameText->fetch(upgrade->getDisplayNameLabel())`; empty or `MISSING:` text draws none. For `GX_NAME_BUTTON`, look up `levelButtonOf(command)` first.
- Geometry: points = `size.y * 0.156 * nameSize / 100` (15 px on a 96 px picture, as Tactical), minimum 6; strip = lines * step + 4 px scaled, fill `GameMakeColor(0,0,0,165)`; text white, centred; a disabled window uses text 165 grey and strip alpha 120. Badges: `TheMappedImageCollection->findImageByName("GXBadge_<kind>")` etc., sizes as `tools/cameo_names.py` (`ICON = 0.13` of the height); a missing image draws nothing.

- [ ] **Step 1:** Write the header. **Step 2:** Hook the draw call and `reload`. **Step 3:** Font file + registration. **Step 4:** CI build green. **Step 5:** Source id check: equal to the base's. **Step 6:** Commit.

### Task 4: The `live` look of the builder

**Files:**
- Modify: `tools/cameo_names.py` (`build_files(chaos, "live")`, new `names_list(chaos, entries, skipped) -> str`, `badge_sheet() -> (tga bytes, mapped images ini)`), `build_cameo_names.py` (`OUTS["live"] = dist\!!ChaosCameoNamesLive.gib`, `--style live`)
- Test: `tests/test_cameo_names_live.py`

**Interfaces:**
- `names_list` returns the text of `Data\GXButtonNames.txt` (format in the spec): a `B` row per button of a used command set (entries with their name; skipped ones and the buttons the picture looks leave plain with an empty name), a `T` row per object with a display name (`_object_name`), a `U` row per upgrade.
- `build_files(chaos, "live")` returns the same tuple as the other looks; its file dict has the list, `Art\Textures\GXBadges.tga`, `Data\INI\MappedImages\HandCreated\GXBadges.ini`, the Tactical look's `Data\Generals.str`, a `CommandButton.ini` with only the plant overlay and own-art `ButtonImage` changes, the own pictures, and no `CCN_*` name sheets.

- [ ] **Step 1:** Tests: every `collect()` entry has a `B` row with its name; a skipped button has an empty-name `B` row; each build button's `T` row equals its `B` name unless the button is one of the own-art buttons; `Generals.str` equals the Tactical build's; no name sheet in the file dict; no tab, CR or LF inside any field; the archive is under 2 MB.
- [ ] **Step 2:** See them fail. **Step 3:** Implement. **Step 4:** `python -I -u -m unittest discover -s tests -t . -p "test_cameo_names*.py"` passes. **Step 5:** Commit.

### Task 5: Test build, install, user check

- [ ] Merge `live-names` into `try-all` (fetch first), build, silent load check (with the user's go), stage with a backup.
- [ ] Build the live look, copy it to `<ZH>\GLM\Shockwave Chaos Mod\Addons\Chaos Cameo Names Live\1\`, compare hashes. Tell the vanguard-mod-manager chat: new add-on folder, belongs in the exclusive LOOKS group, new `GXNames.ini` keys for a Field Desk row.
- [ ] Write `docs/vanguard-live-names-install.md` with the in-game checklist from the spec; update the README table and memory.

### Task 6: Portrait, upgrade pictures, live low-power badge

**Files:** `ControlBar.cpp` (`setPortraitByObject`, `setPortraitByImage`), the file holding `W3DCameoMovieDraw`, `GXButtonNames.h`.

- `setPortraitByObject` sets `GX_NAME_THING` on `CameoWindow` (the disguise-aware template) and `GX_NAME_UPGRADE` on each `UnitUpgrade1..5` it fills, `GX_NAME_NONE` on those it clears and in `setPortraitByImage`.
- `W3DCameoMovieDraw` and whatever draws `UnitUpgrade%d` call `gxnames::drawOnButton`.
- The low-power badge: yellow only while `ThePlayerList->getLocalPlayer()->getEnergy()->hasSufficientPower()` is false; otherwise the plain kind icon.
- [ ] Build, load check, stage, user check.

### Task 7: HD rows

**Files:** `tools/cameo_names.py` (`hd_rows(chaos, hd_archive) -> (ini text, matched, repainted)`), test in `tests/test_cameo_names_live.py`.

- For each Chaos button picture whose MappedImage name exists in `!!GXCameoHD.big`: cut both pictures, scale the HD one to Chaos's size, compare (mean absolute difference per channel under a threshold chosen from the histogram of all 279; report both counts). Matching names get a MappedImage row pointing at the HD sheet, written to `Data\INI\MappedImages\HandCreated\GXCameoHDChaos.ini`.
- Tests: a name Chaos repainted is not re-pointed (pick one from the report by hand and pin it); a re-pointed row's coordinates equal the HD pack's; the build prints the two counts.
- [ ] Build, install, user check.

## Self-review notes

- Spec coverage: goals 1-2 Tasks 2-4; goal 3 Task 4; goal 4 Task 3 (fallback); goal 5 Tasks 1 and 3; goal 6 Task 3 (face from settings, `GXFont.ini` replaces faces inside `getFont`); goal 7 Task 7. Portrait = Task 6.
- Review Focus items 1-3 are behaviour in the running game with no harness: they are on the in-game checklist of Task 5. Items 4-5 are covered by the host test of Task 1.

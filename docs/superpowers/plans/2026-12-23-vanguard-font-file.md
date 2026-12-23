# Vanguard Font File Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Our own Vanguard build draws all game text in one font read from a font file named in `GXFont.ini`.

**Architecture:** One self-contained header holds the rules (ini lines, kept faces, family name from a font file). Two
small engine edits use it: `GlobalLanguage::init` loads the file privately, `FontLibrary::getFont` swaps the face name.
The picker is not in this plan: the launcher session writes `GXFont.ini`.

**Tech Stack:** C++20 (MSVC, the fork's GitHub Actions), Win32 GDI (`AddFontResourceExW`), PowerShell load check.

**Spec:** `docs/superpowers/specs/2026-12-23-vanguard-font-file-design.md`

## Global Constraints

- Fork clone `C:\dev\gx`; work in a worktree `C:\dev\gx\.claude\worktrees\font-file`, branch `font-file` off upstream
  `95560b4`. Commits there carry NO AI attribution lines and no personal names (Vanguard's PR rules).
- Fork-only files (`ci/`, `.github/workflows/`) go on the fork's `main` through the existing worktree
  `C:\dev\gx\.claude\worktrees\fork-main`, message prefix `Fork only:` and `[skip ci]`.
- Source id must stay `ZH=0x6F0DE24F G=0xB3732330`: no new `.cpp`, no edit under `Core/GameEngine/Include/Common`,
  `Source/Common`, `GameLogic`, `GameNetwork`. Compute it with the `cmake -P` command from `SOURCE.md` before pushing.
- Windows only: every engine edit sits inside `#if defined(_WIN32)`; other platforms compile unchanged.
- Never start the game without the user's OK; never swap the staged exe while the game runs; one combined test build
  (`try-all`) per play session. `try-all` belongs to another session: do not push to it, ask.
- Searches: `rg` only, never `grep`. cnc-generals worktrees only under `.claude\worktrees\`.
- Settings file name `GXFont.ini`; keys `FontFile`, `Face`, `Keep`; default keep list `CCN*`; log tag `[GXFONT]`.

## Review Focus

1. A path with non-ASCII letters or spaces (`C:\Users\Dé\My Fonts\A B.ttf`): the font loads (UTF-8 to wide, no ANSI).
2. A font whose only family record is Mac-platform or non-English: a face name is still found, or the file is refused
   with a reason; never an empty face that makes Windows pick a random font.
3. A kept face asked for in different letter case (`ccn tip code`): still kept.
4. `FontFile` pointing at a huge or non-font file (a 2 GB `.mkv` renamed `.ttf`): refused quickly, no big read.
5. A font without the glyphs Chaos uses (Latin-1 marks, `»`): text falls back per glyph as today, no boxes-only menus
   (checked by the user's eyes; note in the checklist).

---

### Task 1: The rules header and its test

**Files:**
- Create: `GeneralsMD/Code/GameEngine/Include/GameClient/GXFontFile.h` (branch `font-file`)
- Create: `ci/gxfontfile_test.cpp`, `.github/workflows/test-font-file.yml` (fork `main`; copy `test-modlist.yml`,
  default ref `font-file`, exe name `gxfontfile_test.exe`)

**Interfaces (namespace `gxfont`, std-only, no engine or Windows headers):**

```cpp
struct Settings { std::string fontFile, face; std::vector<std::string> keep; };   // keep defaults to {"CCN*"}
Settings parseSettings(std::string_view iniText);            // GXHud.ini rules: ';' '#' comments, key CI, "KeyX" != "Key"
bool isKept(std::string_view face, const std::vector<std::string>& keep);          // CI; trailing '*' = prefix
enum class NameResult { Ok, NotAFont, Truncated, NoFamilyName, Collection };
NameResult familyName(const unsigned char* data, size_t size, std::string& outUtf8);
const char* reason(NameResult r);                            // short plain sentence for the log
std::string choose(std::string_view asked, std::string_view chosenFace, const std::vector<std::string>& keep);
                                                             // chosenFace empty or asked kept -> asked, else chosenFace
```

`familyName`: sfnt versions `0x00010000`, `OTTO`, `true`; `ttcf` -> `Collection`. Prefer name id 1 on platform 3
(UTF-16BE) language `0x0409`, then any platform 3, then platform 1 (Mac Roman, ASCII range only). Every offset is
bounds-checked against `size` before reading.

- [ ] **Step 1: Write `ci/gxfontfile_test.cpp`** in the style of `ci/gxmodlist_test.cpp` (plain `main`, a `check`
  macro, exit code = failures). Cases:
  - `parseSettings("FontFile = C:\\a b\\X.ttf\n")` -> fontFile `C:\a b\X.ttf`, face empty, keep `{"CCN*"}`
  - `"; c\nfontfile=A.ttf\nFace = My Face \nKeep = CCN*; Russo One\n"` -> `A.ttf`, `My Face`, `{"CCN*","Russo One"}`
  - `"FontFileX = no\n"` -> fontFile empty; `"Keep =\n"` -> keep empty (user turned protection off)
  - `isKept("ccn tip code", {"CCN*"})` true; `isKept("Arial", {"CCN*"})` false; `isKept("Russo One", {"russo one"})` true
  - `choose("Arial","Rajdhani",{"CCN*"})` = `Rajdhani`; `choose("CCN Caption","Rajdhani",{"CCN*"})` = `CCN Caption`;
    `choose("Arial","",{})` = `Arial`
  - `familyName` on a hand-built minimal sfnt (helper in the test builds table directory + `name` table): Windows
    English record -> `Ok`, `"Test Sans"`; Mac-only record -> `Ok`; no id-1 record -> `NoFamilyName`; bytes `ttcf...`
    -> `Collection`; 3 random bytes -> `NotAFont`; the valid buffer cut at every length `0..size-1` -> never `Ok`
    with a wrong name and never reads out of bounds (run under `/fsanitize=address` in the workflow)
  - UTF-16BE name with `é` -> UTF-8 `C3 A9`
- [ ] **Step 2: Push the test + workflow to fork `main`, run the workflow against a branch without the header.**
  Expected: compile error "GXFontFile.h: No such file".
- [ ] **Step 3: Write `GXFontFile.h`** to the interfaces above.
- [ ] **Step 4: Push `font-file`, run `test-font-file.yml` with ref `font-file`.** Expected: green, `0 failed`.
- [ ] **Step 5: Commit** (`font-file`: "Font file: the rules for one user-chosen font").

### Task 2: Load the file and swap the face

**Files:**
- Modify: `Core/GameEngine/Source/GameClient/GlobalLanguage.cpp` (inside the existing `#if defined(_WIN32)` block
  that loads Russo One, after it)
- Modify: `Core/GameEngine/Source/GameClient/GUI/GameFont.cpp` (`FontLibrary::getFont`, before the list search)
- Modify: `GeneralsMD/Code/GameEngine/Include/GameClient/GXFontFile.h` (add the small Windows glue below, inside
  `#if defined(_WIN32)`, `inline`)

**Interfaces:**
- Consumes: Task 1's `parseSettings`, `familyName`, `reason`, `choose`.
- Produces: `void gxfont::loadUserFont(const char* userDataDirUtf8);` (reads `<dir>GXFont.ini`, caps the font read at
  64 MB, UTF-8 -> wide for every path, `AddFontResourceExW(..., FR_PRIVATE, nullptr)`, stores face + keep in a
  function-local static, prints exactly one `[GXFONT] user font ...` line; no ini or empty `FontFile` prints nothing)
  and `const std::string& gxfont::activeFace();`, `const std::vector<std::string>& gxfont::activeKeep();`.

- [ ] **Step 1:** `GlobalLanguage::init`: call `gxfont::loadUserFont(TheGlobalData->getPath_UserData().str())`.
- [ ] **Step 2:** `FontLibrary::getFont`: `name = gxfont::choose(name.str(), gxfont::activeFace(), gxfont::activeKeep()).c_str();`
  only when `activeFace()` is not empty.
- [ ] **Step 3: Find text that bypasses `getFont`:**
  `rg -n "Get_FontChars|CreateFont|Initialize_GDI_Font" Core GeneralsMD/Code -g "*.cpp" -g "!**/Tools/**"`.
  Route each player-visible caller through `gxfont::choose`; leave the Unicode fallback chain
  (`LoadUnicodeFallbackFont`) alone; list what was left and why in the commit body.
- [ ] **Step 4: Source id:** run the `SOURCE.md` command. Expected: `ZH=0x6F0DE24F G=0xB3732330`.
- [ ] **Step 5: Commit** ("Font file: draw the game's text in the user's font") and push `font-file`.
- [ ] **Step 6: Build** with `build-win64.yml`, ref `font-file`. Expected: success, `generalszh.exe` artifact.

### Task 3: Prove it on this PC, document, hand over

**Files (cnc-generals, branch `vanguard-font`):**
- Modify: `docs/vanguard-exe-fix.md` (new section "One font from a file": what it does, `GXFont.ini`, checks)
- Modify: `README.md` table row for the own Vanguard build, if it lists features

- [ ] **Step 1 (needs the user's OK to start the game):** load check of the Task 2 artifact from a scratch folder
  (NOT staged over `C:\dev\GeneralsX-run`): copy the run folder's layout as `tools\vanguard_exe\stage.ps1` does into
  the scratchpad, set `GX_USERDATA_DIR` to a scratch user-data folder holding `GXFont.ini` ->
  `tools\vanguard_load_check.ps1 -Exe <scratch exe>`. Run twice:
  - `FontFile` = a real `.ttf` from `tools/` fonts of this repo. Expected log: `[GXFONT] user font face='...' ... OK`,
    result `marker`, no crash report.
  - `FontFile = C:\nope\x.ttf`. Expected: `[GXFONT] user font file=C:\nope\x.ttf REFUSED: ...`, result `marker`.
- [ ] **Step 2:** write the doc section with the in-game checklist from the spec's "By the user" line plus Review
  Focus 5 (a font with few glyphs).
- [ ] **Step 3:** tell the user it is ready for the next combined build; ask the `try-all` session (through the user)
  to merge `font-file`. After staging: user checks in game; record the result in the doc and memory.
- [ ] **Step 4: Commit** the docs on `vanguard-font`. Merge into local main only on the user's word.

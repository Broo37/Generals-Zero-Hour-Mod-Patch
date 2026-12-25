# Vanguard Tooltip Colours Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Our own Vanguard build draws each part of a Cameo Names build tooltip in its own colour, with a colour emoji where the Tactical look has an icon letter.

**Architecture:** A pure header splits the tooltip text into lines and coloured runs (no engine types, tested on GitHub). A second header draws those runs as the draw callback of the tooltip's description window. The Chaos-for-Vanguard builder packs 16 emoji pictures into one more archive of the mod folder.

**Tech Stack:** C++ (fork `Broo37/GeneralsVanguard`, MSVC on GitHub Actions), Python 3 + Pillow (cnc-generals builder, unittest).

**Spec:** `docs/superpowers/specs/2026-12-23-vanguard-tooltip-colours-design.md`

## Global Constraints

- Source id stays `ZH=0x6F0DE24F G=0xB3732330`. No new `.cpp`, no CMake change, no edit to `ControlBar.h`. Run the local digest check (project memory `vanguard-sidebar-second-column`) on the committed tree before every push that asks for a build.
- No change to any text in `Generals.str`: the same mod files must look right in the official exe and in GenLauncher.
- A tooltip the code does not understand shows completely in the stock colour; no line is ever dropped or cut.
- Fork commits and branch text: no AI co-author line, no personal names. cnc-generals commits: repo-local noreply identity + the session's attribution lines; never commit `dist\`.
- Searches: `rg` or the Grep tool only, never `grep`. Worktrees only under `<project>\.claude\worktrees\`.
- Never start the game and never swap `C:\dev\GeneralsX-run\generalszh.exe` without the user's word.
- Fork work happens in a new worktree `C:\dev\gx\.claude\worktrees\tooltip-colours`, branch `tooltip-colours` off `my-build`. The spike branch `tooltip-spike` is read for reference only and is not merged.

## Review Focus

1. A tooltip of plain Zero Hour or another mod (no known words): expected stock look, one colour, every row present. Test: `parse_unknown_text_is_all_stock` (Task 1).
2. A long line that wraps: its runs must wrap like the one-string text the box was sized from, or the last row leaves the box. Rule + test: a line that would wrap is drawn as ONE run in the line's main colour (Task 2 step 3; pure helper tested in Task 1 `wrapping_line_collapses`).
3. An emoji picture missing (official mod folder, old package): the icon letter is drawn as text. Test: `missing_picture_keeps_letter` (Task 1, via the `havePicture` callback).
4. `»` or the Tactical arrow letter with no number after it, or several on one line: no crash, only numbers turn bright green. Test: `arrow_cases` (Task 1).
5. Empty text, a text of only blanks and line breaks, a trailing line break: no rows drawn, no divider. Test: `empty_and_blank` (Task 1).

---

### Task 1: `GXTooltipParts.h` (pure text logic) and its GitHub test

**Files:**
- Create: `Core/GameEngine/Include/GameClient/GXTooltipParts.h` (branch `tooltip-colours`)
- Create: `ci/gxtooltipparts_test.cpp`, `.github/workflows/test-tooltip-parts.yml` (fork branch `main`, worktree `fork-main`; copy `test-modlist.yml`, sparse path `Core/GameEngine/Include/GameClient`, include dir `src\Core\GameEngine\Include`, default ref `tooltip-colours`)

**Interfaces (Produces):** only `<string>`, `<vector>`; no engine include.

```cpp
namespace GXTooltipParts
{
	enum Part { PART_PLAIN, PART_ROLE, PART_DESCRIPTION, PART_STRONG, PART_WEAK, PART_BODY, PART_WEAPON, PART_EXTRA, PART_REQUIRES, PART_BLANK };
	enum Tone { TONE_STOCK, TONE_WHITE, TONE_GREY, TONE_GREEN, TONE_RED, TONE_GOLD, TONE_BLUE, TONE_PURPLE, TONE_ORANGE, TONE_BRIGHT_GREEN };
	struct Rgb { unsigned char r, g, b; };
	Rgb rgbOf( Tone tone );                         // TONE_STOCK returns white; the drawer uses the window's own colour for it
	const char *pictureName( wchar_t iconLetter );  // "CCNEmoji_HP" ... or nullptr
	struct Run { std::wstring text; Tone tone; const char *picture; };  // picture != nullptr: the run is one icon letter
	struct Line { Part part; Tone main; std::vector<Run> runs; bool divider; };
	typedef bool (*HavePicture)( const char *name );
	std::vector<Line> parse( const std::wstring &text, HavePicture havePicture );
	Line collapsed( const Line &line );             // one run, the line's own letters, tone = line.main, no pictures
}
```

Values pinned by the spec:

| Part | Found by | Tone |
|---|---|---|
| STRONG / WEAK | `STRONG vs`, `Strong vs` / `WEAK vs`, `Weak vs`, or letters `A6` / `A8` | green 96,224,96 / red 255,96,88 |
| WEAPON | letters `B6 B8`, or `Range `, `Dmg `; also a line starting `Inside:` | label up to the first `:` white 255,255,255 when it is `Ground`, `Air`, `Ground + Air`, `Inside`; rest light blue 120,200,255 |
| BODY | letters `AC AF B4 D0`, or `HP `, `Power ` at a field start | gold 255,208,64 |
| EXTRA | letters `DE FE A2 A5 A7 AA`, or `Cooldown `, `Research `, `Affects:`, `Seats `, `Garrison `, `Max ` at a field start | light purple 200,160,255 |
| REQUIRES | the line starts with the word the engine's requirement line starts with (read `CONTROLBAR:Requirements` in Chaos's `Generals.str` and `populateBuildTooltipLayout`; today `Requires`) | orange 255,160,48 |
| ROLE | the first non-blank line, when none of the above | white |
| DESCRIPTION | other lines, when the text has at least one line of the kinds above | grey 176,182,192 |
| PLAIN | every line of a text with no line of the kinds above | TONE_STOCK |
| upgraded number | the number token after `»` (0xBB) or the Tactical arrow letter 0xA4 | bright green 144,255,144 |

Check order is the table's order. Picture names by letter: `A6` Strong, `A8` Weak, `AC` HP, `AF` Speed, `B4` Build, `B6` Range, `B8` Dmg, `DE` Research, `FE` Cooldown, `D0` Power, `A2` Seats, `A5` Garrison, `A7` Max, `AA` Affects (all `CCNEmoji_<Name>`; `CCNEmoji_Cost` and `CCNEmoji_Requires` have no letter). `divider` is true on the first PART_BLANK line that comes after a ROLE or DESCRIPTION line and before a line of another kind; nowhere else.

- [ ] **Step 1: Write the failing test** `ci/gxtooltipparts_test.cpp`, same shape as `ci/gxmodlist_test.cpp` (a `check` helper, exit code = failures). Cases, each with the exact tones above: one real Tactical unit tooltip and one non-Tactical one (take the texts from the installed `V017_!!ChaosCameoNamesTactical.big` and from a Modern-look build, `Generals.str`); `weapon_label_white_numbers_blue` (all four labels); `arrow_cases` (`Dmg 80 » 100`, arrow letter form, arrow at line end, two arrows); `requires_line_orange`; `parse_unknown_text_is_all_stock`; `missing_picture_keeps_letter` (callback returns false: run has `picture == nullptr` and the letter in `text`); `divider_only_first_blank_after_description`; `empty_and_blank`; `wrapping_line_collapses` (`collapsed()` of a three-run line gives one run with the same letters); a 2000-letter line.
- [ ] **Step 2:** Commit and push the two `ci` files to fork `main`; run `gh workflow run test-tooltip-parts.yml -R Broo37/GeneralsVanguard --ref main -f ref=tooltip-colours`. Expected: FAIL, header not found.
- [ ] **Step 3:** Implement `GXTooltipParts.h` (all `inline`, `#pragma once`).
- [ ] **Step 4:** Commit, push `tooltip-colours`, rerun the workflow. Expected: success, 0 failures.

### Task 2: `GXTooltipDraw.h` and the hook

**Files:**
- Create: `Core/GameEngine/Include/GameClient/GXTooltipDraw.h`
- Modify: `Core/GameEngine/Source/GameClient/GUI/GUICallbacks/ControlBarPopupDescription.cpp` (the three lines the spike added there: include, `win->winSetDrawFunc( GXTooltipDraw::draw )` on `StaticTextDescription`, `GXTooltipDraw::release()`; plus the cost picture)

**Interfaces:** Consumes `GXTooltipParts::parse`, `collapsed`, `rgbOf`. Produces `GXTooltipDraw::draw( GameWindow *, WinInstanceData * )`, `GXTooltipDraw::release()`, `GXTooltipDraw::drawCostPicture( GameWindow *costWindow )`.

- [ ] **Step 1:** Start from `tooltip-spike:Core/GameEngine/Include/GameClient/GXTooltipSpike.h` (commit `0bd9501`). Keep unchanged: the font taken from the gadget's `TextData`, the row pitch measured inside one three-row string, the cache keyed by source text + font + wrap, the pull-up / clamp / squeeze of the start row, the clip region, the picture standing on blanks.
- [ ] **Step 2:** Replace `kindOf` and the colour switch with `GXTooltipParts::parse` (`havePicture` = `TheMappedImageCollection->findImageByName( name ) != nullptr`). A PART_PLAIN line draws in the window's enabled text colour.
- [ ] **Step 3:** Runs. Measure each line twice: as one string with the wrap width, and the sum of its runs' widths unwrapped. If the one-string form takes more than one row, or the sum is wider than the wrap width, draw `collapsed( line )` with word wrap (spike behaviour). Otherwise draw each run as its own DisplayString at `left + width of the runs before it`, no wrap.
- [ ] **Step 4:** Divider: on a line with `divider`, draw `TheDisplay->drawLine` 1 px, colour 176,182,192 at alpha 128, from `left` to `origin.x + size.x - 10`, at the middle of that row. The row keeps its height.
- [ ] **Step 5:** Cost picture: `drawCostPicture` draws `CCNEmoji_Cost` at row-height size directly left of `ControlBarPopupDescription.wnd:StaticTextCost`'s text only when the image exists and that spot does not overlap `StaticTextName`'s drawn text width; otherwise nothing. Call it from the description draw callback (one callback, no second hook). The Requires picture: `CCNEmoji_Requires` is drawn in the left margin of a REQUIRES line only if `leftMargin` is at least the picture size; otherwise skipped (the orange colour alone marks it).
- [ ] **Step 6:** Commit. Run the local digest check; expected `ZH=0x6F0DE24F G=0xB3732330`. Push.

No unit test here (engine drawing); it is covered by Task 1's tests, the build, and the in-game checks of Task 4.

### Task 3: Emoji archive in the Chaos-for-Vanguard builder

**Files:**
- Create: `tools/pictures/emoji/<Name>.png` x16 (64 px, RGBA) and `tools/pictures/emoji/LICENSE.txt`
- Modify: `tools/vanguard_mod.py` (`extra_names`, `build`, `mod_list_lines`), `tests/test_vanguard_mod.py`

Pictures (Noto Emoji, `googlefonts/noto-emoji`, `png/72` scaled or `png/128` reduced to 64): Cost 1F4B0, Strong 2705, Weak 274C, HP 2764, Speed 1F4A8, Build 1F528, Range 1F3AF, Dmg 1F4A5, Power 26A1, Cooldown 23F1, Research 1F52C, Seats 1F465, Garrison 1F3F0, Max 1F512, Affects 1F449, Requires 26A0. **Licence:** copy the licence file the repo gives for its image resources as it stands on download day (the spec says OFL-1.1; the repo's README names Apache-2.0 for images and OFL for the fonts: ship the text that applies to the PNGs and correct the spec line).

**Interfaces (Produces):**
- `EMOJI_NAMES` (tuple of the 16 names, the order above), `EMOJI_ARCHIVE = "TooltipEmoji"`, `EMOJI_NOTE = "Colour pictures for the tooltips (our own Vanguard build only)"`.
- `emoji_files(folder=EMOJI_DIR) -> dict[str, bytes]`: `Art\Textures\CCNEmoji.tga` (256x256, 32-bit, 4x4 cells of 64 px in `EMOJI_NAMES` order, row by row) and `Data\INI\MappedImages\TextureSize_512\CCNEmoji.ini` (one `MappedImage CCNEmoji_<Name>` block per picture, `Texture = CCNEmoji.tga`, `TextureWidth = 256`, `TextureHeight = 256`, `Coords = Left:.. Top:.. Right:.. Bottom:..`, `Status = NONE`; same block layout as `CCNEmojiTest.ini` in the user's `V025_TooltipEmojiTest.big`). Raises `VanguardMismatch` when a PNG is missing or not 64x64.
- `extra_names(...)` gains key `"emoji"`, numbered after the copied archives and before `loose` and `fixes`; `build(...)` writes it with `_write_archive`; `mod_list_lines` lists it in the add-ons group with `EMOJI_NOTE`.

- [ ] **Step 1: Failing tests** in `tests/test_vanguard_mod.py`: `test_emoji_files_16_names_in_order` (INI holds exactly the 16 `CCNEmoji_<Name>` blocks, coords of `Cost` = 0,0,64,64 and of `Requires` = 192,192,256,256); `test_emoji_texture_is_256_tga` (18-byte header: type 2, 256x256, 32 bit; length 18 + 256*256*4); `test_emoji_missing_png_stops` (temp folder with 15 PNGs raises `VanguardMismatch`); `test_licence_file_present`; `test_build_writes_emoji_archive_and_lists_it` (temp mod folder: `V0NN_TooltipEmoji.big` exists, is before the loose and fixes archives, and `gxmodlist.txt` has its line with `EMOJI_NOTE`); update the existing expected-file-list tests.
- [ ] **Step 2:** Run `python -I -m unittest discover -s tests -t . -p "test_vanguard_mod.py"`. Expected: the new tests fail (no `emoji_files`).
- [ ] **Step 3:** Add the PNGs + licence, implement.
- [ ] **Step 4:** Rerun the file. Expected: all pass except the known `RealChaosTests.test_real_layout` (the user's `!!!!StartingBaseTest.gib`).
- [ ] **Step 5:** Commit.
- [ ] **Step 6 (needs the user's word, game closed):** the real builder run removes every `V###_` file it does not want, which today includes the user's `V024_StartingBaseTest.big` and my `V025_TooltipEmojiTest.big`, and it stops with a PermissionError on `Fonts\CCNCaption.otf`. Ask the user about V024 first; find the cause of the font error with the game closed before running. If either is still open, write only the emoji archive and the mod-list line into the mod folder by hand-calling `emoji_files` + `_write_archive` + `write_mod_list`, delete `V025_TooltipEmojiTest.big` (mine), and check the SHA-256 of what was written.

### Task 4: Test build, in-game checks, docs

- [ ] **Step 1:** In the `try-all` worktree: reset `try-all` to `my-build`, merge `sidebar-col2` and `tooltip-colours` (not `tooltip-spike`), push, run `gh workflow run build-win64.yml -R Broo37/GeneralsVanguard --ref main -f ref=try-all`. Download to `C:\dev\gx-artifacts\<run id>`. Expected in the log: `ZH=0x6F0DE24F G=0xB3732330`; exe hash = `BUILD.txt`.
- [ ] **Step 2:** Ask the user; when the game is closed, `tools\vanguard_exe\stage.ps1 -Build C:\dev\gx-artifacts\<run id>`.
- [ ] **Step 3:** Hand the user the checklist: a unit (Laser Crusader), an upgrade, a general power and a building tooltip, each against the spec's table; the divider line; a tooltip with `»`; a Requires line (a building not yet allowed); a button of something with no Cameo Names lines reads as before; last row inside the box on the longest tooltip they know.
- [ ] **Step 4:** Docs: `docs/vanguard-exe-fix.md` section (what it does, as-built numbers, checklist, results as the user reports them), the spec's licence line if Task 3 found Apache-2.0, `tools/vanguard_exe/` patch file for the new branch if the others have one, README row, memory note `vanguard-tooltips-idea`, project skill note (new headers in `Core/GameEngine/Include/GameClient` do not change the source id; `ControlBar.h` does). Commit.
- [ ] **Step 5:** One fresh reviewer over the fork branch and the builder change, only with the user's agreement. Merge to `my-build` / local main only on the user's word.

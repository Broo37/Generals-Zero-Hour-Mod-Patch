# Faction girls, stage 1: the cards in the game - Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Our Vanguard build shows the played side's girl on danger cards, side notes and special moments, switched and fed with pictures from Field Desk; stage 1 runs with one stand-in girl and two faces.

**Architecture:** The sums (which design, face and colour for a moment, the limits, side to girl, settings and lines) live in a header that uses nothing of the game, `GXGirl.h`, tested on its own. `GXSpectatorHud.inl` feeds it from the strike warnings, the attack alerts, the EVA events and construction, and draws the three designs. Field Desk writes `GXGirl.ini` and puts the pictures into the user-data `Textures` folder.

**Tech Stack:** C++20 (fork `Broo37/GeneralsVanguard`, built only on GitHub; the header test also with local MSVC), Python 3.14 + pywebview (Field Desk), unittest.

**Spec:** `docs/superpowers/specs/2026-12-25-vanguard-faction-girls-design.md`

## Global Constraints

- Text search with ripgrep (`rg`) or the built-in search tool only. Worktrees only under `<project>\.claude\worktrees\`.
- Fork commits: no AI co-author line, no personal names. cnc-generals commits: the two trailer lines, repo-local identity, never `dist\`.
- No picture of a girl, and no preview that shows one, is committed anywhere. The user's pictures live in the user-data folder only.
- A warning may never show later or be harder to read than today: with `Girls = Off` the strike box and the attack alerts draw exactly as before.
- No new sound. No change to game data. Drawing and reading only.
- Any new `GX_*` environment switch needs a line in `GXEnvAllowList.h` (none is planned).
- Staging only on the user's word with the game closed; never press Play, Apply or Build in Field Desk.
- User-data folder: `%USERPROFILE%\Documents\GeneralsX\GeneralsZH`. Files: `GXGirl.ini`, `Textures\GXGirl_<girl>_<face>.tga` with girl `usa` / `china` / `gla` and face `calm` / `happy` / `worried` / `panic` / `angry`; 512 x 512, 32-bit with alpha, whole body.
- Limits (spec "How often"), at 30 logic frames a second: same kind of note not again within 20 s; finished buildings inside 3 s become one note; at most 3 notes; a note lives 4 s; a buddy lives 5 s, at most one per 60 s, never while a danger card shows, and one that cannot show becomes a note.

## Review Focus

- A side that is not America, China or GLA (a mod's own faction, an observer): cards without a face, no crash, no buddy.
- A picture file that is missing, empty or not a TGA: that card draws without a face; the others still show theirs.
- `GXGirl.ini` with odd bytes, very long lines, an unknown moment name, or a line for one side only: ignored where wrong, never a crash; built-in lines fill the gaps.
- Many moments in one frame (a base dying): at most 3 notes, no flood, the danger card untouched.
- A match start while the last match's cards are still alive: the state is reset on a new match.

---

### Task 1: `GXGirl.h`, the sums

**Files:**
- Create: `Core/GameEngine/Include/GameClient/GXGirl.h` on a new fork branch `faction-girls`, worktree `C:\dev\gx\.claude\worktrees\faction-girls`, cut from `attack-alert` with `strike-warn` merged in (it holds the harmless-power filter).
- Create (branch `ci-main`, worktree `fork-main`): `ci/gxgirl_test.cpp`, `.github/workflows/test-girl.yml` (copy of `test-strike-warn.yml`, names swapped, default ref `faction-girls`).

**Interfaces (Produces), all in `namespace GXGirl`, nothing of the game included:**

```cpp
enum Moment { M_STRIKE_FIRED, M_STRIKE_SOON, M_UNDER_ATTACK, M_BUILDING_LOST, M_UNIT_LOST, M_LOW_POWER, M_NO_MONEY,
              M_STOLEN, M_BUILDING_DONE, M_UPGRADE_DONE, M_MATCH_START, M_RANK_UP, M_OWN_SUPER_READY, M_VICTORY, M_COUNT };
enum Design { D_SPEECH, D_NOTE, D_BUDDY };
enum Face   { F_CALM, F_HAPPY, F_WORRIED, F_PANIC, F_ANGRY, F_COUNT };
enum Tone   { T_RED, T_AMBER, T_GREEN };
enum Girl   { G_NONE = -1, G_USA, G_CHINA, G_GLA, G_COUNT };
enum { MAX_NOTES = 3, LINE_CHARS = 120, NOTE_SECONDS = 4, BUDDY_SECONDS = 5, SAME_NOTE_SECONDS = 20,
       BUDDY_GAP_SECONDS = 60, MERGE_SECONDS = 3 };

Design designOf( Moment );  Face faceOf( Moment );  Tone toneOf( Moment );          // the spec's Moments table
const char *momentName( Moment );            // "StrikeFired", "BuildingDone", ... : the key in GXGirl.ini and the diary
Girl girlOf( const char *baseSide );         // "America" / "China" / "GLA", any letter case; anything else G_NONE
void fileName( Girl, Face, char *out );      // "GXGirl_usa_happy.tga"; out holds 32
struct Settings { bool on; bool goodNews; };
Settings settingsIn( const char *iniText );  // "Girls = Off", "GoodNews = Off"; default both on; first line of a key counts
int builtInCount( Moment );  const char *builtInLine( Moment, int index );          // at least 2 lines per moment
/// The line to say: from "Line.<moment>.<girl> = text" or "Line.<moment> = text" lines of iniText (several allowed,
/// the girl's own first), else a built-in one. `pick` chooses; never the same index as `last` when there are two.
void lineFor( const char *iniText, Moment, Girl, unsigned pick, int last, char *out, int *index );
struct Note  { Moment moment; int count; unsigned from, until; char line[LINE_CHARS]; };
struct State { Note notes[MAX_NOTES]; int noteCount; Note buddy; bool buddyOn; unsigned lastBuddy;
               unsigned lastNote[M_COUNT]; int lastLine[M_COUNT]; };
void reset( State & );
void tick( State &, unsigned frame );                       // drops what is over
/// A moment happened. Returns the design it shows in, or -1 when the limits (or goodNews off for a green one)
/// swallow it. A D_SPEECH moment is never stored here: the strike box shows it; the answer is D_SPEECH so the
/// caller knows a face and a line are wanted. `dangerShowing`: an A card is on screen now.
int tell( State &, const Settings &, Moment, unsigned frame, unsigned fps, bool dangerShowing );
void headBox( float &u0, float &v0, float &u1, float &v1 );  // the part of a picture the A and C cards draw
```

- [ ] **Step 1: Write the failing test** `ci/gxgirl_test.cpp` in the style of `ci/gxstrikewarn_test.cpp` (`CHECK`, one function per behaviour, "all checks passed" / "N check(s) FAILED", exit code). Assertions:
  - the Moments table of the spec, every row: `designOf`, `faceOf`, `toneOf` (strike fired: speech, panic, red; strike soon: speech, worried, red; under attack, low power, no money: note, worried, amber; building lost, unit lost, stolen: note, angry, amber; building done, upgrade done: note, happy, green; match start: buddy, calm, green; rank up, own super ready, victory: buddy, happy, green);
  - `girlOf("America") == G_USA`, `"china"`, `"GLA"`, `"gla"`; `"Boss"`, `""`, `nullptr` give `G_NONE`;
  - `fileName( G_CHINA, F_PANIC )` is `GXGirl_china_panic.tga`;
  - settings: empty text both on; `"Girls = Off"`, `"girls=no"`, `"GoodNews = 0"`; a second line of the same key is ignored;
  - limits with fps 30: a second `M_BUILDING_LOST` 19 s later returns -1, 20 s later shows; three `M_BUILDING_DONE` within 3 s leave one note with `count == 3`; a fourth different note pushes the oldest out (`noteCount == 3`); a note is gone after `tick` at 4 s; `M_RANK_UP` shows as buddy, a second special moment 30 s later comes back as `D_NOTE`; any buddy moment while `dangerShowing` comes back as `D_NOTE`; `tell` of `M_STRIKE_FIRED` returns `D_SPEECH`, clears `buddyOn` and stores no note; with `goodNews` false every green moment returns -1 and amber still shows; with `on` false everything returns -1;
  - lines: no text gives a built-in line; `"Line.BuildingDone = Yay"` gives `Yay`; with also `"Line.BuildingDone.usa = Built!"` the USA girl says `Built!` and China `Yay`; two lines and `last == 0` never give index 0 again; a line longer than `LINE_CHARS` is cut and ends in 0; `"Line.Nonsense = x"` changes nothing; a text of odd bytes does not crash;
  - `reset` empties everything.
- [ ] **Step 2: Run it to see it fail.** Local MSVC as for the other header tests (`cl /nologo /std:c++20 /W4 /WX /EHsc /I <branch>\Core\GameEngine\Include`). Expected: the header is missing.
- [ ] **Step 3: Write `GXGirl.h`.** `valueOf` / `sameWord` come from `GameClient/GXStrikeWarn.h`, as `GXAttackAlert.h` uses them.
- [ ] **Step 4: Run the test.** Expected: `GXGirl.h: all checks passed`.
- [ ] **Step 5: Commit** on `faction-girls` ("Faction girls: the sums") and on `ci-main` (test + workflow), push both (`ci-main:main`), run `test-girl.yml` with `-f ref=faction-girls`. Expected: green.

### Task 2: the game feeds it and draws the cards

**Files:**
- Modify: `GeneralsMD/Code/GameEngine/Source/GameClient/GXSpectatorHud.inl` (branch `faction-girls`), and the one-line calls named below.

**Interfaces:**
- Consumes: Task 1's whole block.
- Produces: `GXSpecHud::girlTell( GXGirl::Moment )` (callable from the engine files that include the HUD header), `drawGirlCards()`.

Steps (the game only compiles on GitHub: one push, then read the build log):

- [ ] **Step 1: State and settings.** A static `GXGirl::State`, the text of `GXGirl.ini` read once per match from the user-data folder (as `strikeSettings()` reads `GXStrikes.ini`), `reset` when a new match starts (where the strike state is reset).
- [ ] **Step 2: The girl and her pictures.** `GXGirl::girlOf( local player's template ->getBaseSide() )`, looked up once per match. A picture is loaded the first time it is wanted, from `<user data>\Textures\<fileName>`, the way `drawOwnPicture()` loads `GXOwnPicture.tga` on branch `hud-icons` (read it there: an `Image` made by hand over a texture found by file name); a failed load is remembered and not tried again in that match.
- [ ] **Step 3: Feed.** `girlTell` is called from: `strikeLanded` (`M_STRIKE_FIRED`); `gxStrikeSoon` when `GXStrikeWarn::soon` answers true (`M_STRIKE_SOON`); the attack alerts where a front is told (`M_UNDER_ATTACK`); `Eva::setShouldPlay` by message (`EVA_BuldingLost`, `EVA_UnitLost`, `EVA_LowPower`, `EVA_InsufficientFunds`, `EVA_CashStolen` / `EVA_VehicleStolen` / `EVA_BuildingStolen`, `EVA_UpgradeComplete`, `EVA_GeneralLevelUp`, `EVA_SuperweaponReady_Own_*`); `Player::onStructureConstructionComplete` for the local player, not for the building a match starts with (`M_BUILDING_DONE`); match start 3 s in (`M_MATCH_START`); the local player's victory (`M_VICTORY`; where the game shows its own victory text).
- [ ] **Step 4: Draw.** In `drawPlayerMode`, after `drawAttackAlerts()`: `drawGirlCards()` draws the notes (right edge, under the game clock, newest on top, tone colour as left edge, head crop at the left, headline = the moment in words, the line under it; a merged note says "3 buildings ready") and the buddy (whole picture above the portrait box, bubble to its left, tone colour as border). In `drawStrikeWarning`: when the girl is on and a face is loaded, the plate grows to the left by the face and a third text row holds her line; with the girl off the function draws what it draws today.
- [ ] **Step 5: Commit, push, build.** `gh workflow run build-win64.yml -R Broo37/GeneralsVanguard --ref main -f ref=faction-girls`. Expected: green. Then merge into `try-all` (fetch first), add the diary lines there (`GXRecorder::note( "girl.card", "%s %s", design, momentName )` in `girlTell`, as the recorder is not on this branch), push, build `try-all`. Expected: green.

### Task 3: Field Desk row

**Files:**
- Modify: `tools/chaos_desk.py`, `tools/chaos_desk_app/app.py`, `tools/chaos_desk_app/ui/index.html`, `ui/app.js`, `ui/style.css`, `ui/sample.js`
- Test: `tests/test_chaos_desk.py`, `tests/test_chaos_desk_app.py`
- Doc: `docs/chaos-desk.md`

**Interfaces (Produces):**

```python
GIRLS_FILE = "GXGirl.ini"
GIRL_NAMES = ("usa", "china", "gla");  GIRL_FACES = ("calm", "happy", "worried", "panic", "angry")
def girls_state(user_dir) -> dict      # {"on": bool, "good_news": bool, "have": ["usa_happy", ...], "missing": [...]}
def set_girls(user_dir, on, running=None)          # writes "Girls = On/Off", keeps every other line of the file
def set_girl_news(user_dir, on, running=None)      # "GoodNews = On/Off"
def import_girls(user_dir, folder, running=None) -> dict   # {"copied": [...], "skipped": [(name, why), ...]}
```

`import_girls` takes `<girl>_<face>.png` (any letter case) from `folder`, makes each a 512 x 512 32-bit TGA with its transparency kept (the way the HUD picture is made, see `HUD_PICTURE`), and writes `Textures\GXGirl_<girl>_<face>.tga`; other files are skipped with a reason. `Api.set_girls`, `Api.set_girl_news`, `Api.choose_girls_folder` (the folder picker the font row uses); state key `"girls"` (the `girls_state` dict; `None` in the error state). All three refuse while the game runs, with the usual message.

- [ ] **Step 1: Failing tests.** `GirlTests` in `tests/test_chaos_desk.py`: no file means on and good news on with 15 missing; `set_girls(False)` writes `Girls = Off` and keeps a `Line.BuildingDone = Yay` line already there; `set_girl_news`; import of a folder with `usa_happy.png`, `USA_Panic.PNG`, `notes.txt`, `usa_sad.png` and a broken png: two copied (files exist, 512 x 512, 32-bit), three skipped with reasons; a second import replaces; every writer raises `DeskError` while running. App tests: the three methods are public and in the method list test, the state has `"girls"`, a refused change gives the message.
- [ ] **Step 2: Run.** `python -I -u -m unittest discover -s tests -t . -p "test_chaos_desk*.py"`. Expected: the new tests fail.
- [ ] **Step 3: Implement** the four functions and the three `Api` methods.
- [ ] **Step 4: The row.** In the settings page's "Game screen" section, a row "Faction girls": switch, a second switch "Good news too", "Choose pictures folder" and a line "2 of 15 pictures" (which are missing in its title). Icons via `data-icon` and `setIcon` (`ui/icons.js`); never set `textContent` on a button that holds an icon. Sample state in `ui/sample.js`.
- [ ] **Step 5: Run.** Same command. Expected: OK. A headless screenshot of the settings page with sample data, looked at.
- [ ] **Step 6: Doc + commit.** Section "Faction girls" in `docs/chaos-desk.md` with the user checks below. Commit.

### Task 4: stand-in pictures and the hand-over

- [ ] **Step 1:** Two stand-in pictures for one girl (`usa_happy`, `usa_panic`) in a scratch folder outside the repository: the user's own example picture with its white background made transparent, the panic one tinted so the two can be told apart. Import them with `import_girls` (game closed). Nothing of this is committed.
- [ ] **Step 2:** Tell the user the build is ready; staging waits for their word. After staging: the two silent load checks, and the diary of the save-39 check read for `girl.card` lines.
- [ ] **Step 3: User checks** (as USA, any skirmish map): 1. a few seconds in, she stands above the portrait and greets; 2. a finished building gives a green note at the right; three at once give one note; 3. an enemy power fired shows the red card with her face and a line; 4. Field Desk: "Good news too" off, then only amber and red show; 5. "Faction girls" off: the strike box looks as it did before.

## After stage 1 (not tasks of this plan)

Stage 2: three character sheets with Codex, approved by the user one by one. Stage 3: the 15 pictures from the sheets, cut out, imported. Stage 4: each girl's own lines in `GXGirl.ini`.

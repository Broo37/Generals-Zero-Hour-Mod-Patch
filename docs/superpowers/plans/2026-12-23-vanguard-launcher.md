# Chaos Desk (launcher for our own Vanguard build) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One window that picks the mod, shows its details, switches Chaos add-ons and Vanguard's optional patches, and starts our own Vanguard build.

**Architecture:** All logic is a plain Python module (`tools/chaos_desk.py`) with no window code, tested with unittest on temp folders; it calls the existing package builder (`tools/vanguard_mod.py`) for Apply. A thin pywebview app (`tools/chaos_desk_app/`) shows an HTML page and forwards clicks to that module.

**Tech Stack:** Python 3.14, pywebview (WebView2), HTML/CSS/JS without a framework or build step, unittest, PowerShell (`stage.ps1`).

**Spec:** `docs/superpowers/specs/2026-12-23-vanguard-launcher-design.md`

## Global Constraints

- Never write inside `%LOCALAPPDATA%\Programs\GeneralsVanguard` (official install) or GenLauncher's files; both are read only.
- Nothing is changed while a `generalszh.exe` runs: Apply, patch switches and PLAY refuse with one plain sentence.
- Never start the game from a test or a check without the user's word; the PLAY button is only pressed by the user.
- No admin rights, no console window (`pythonw`).
- Own name ("Chaos Desk") and own look; no logo, wording or layout copied from the official launcher.
- `tools/chaos_desk.py` imports no `webview`; every path it uses is a parameter with a default, so tests pass temp folders.
- Tests: `python -I -u -m unittest discover -s tests -t . -p "test_chaos_desk.py"`. Searches with `rg` only. Commits: repo-local noreply identity + the session's attribution lines; never commit `dist\`.
- Work on branch `vanguard-mods-list` (this worktree): it carries the unmerged builder changes the launcher needs.

## Review Focus

1. Apply fails halfway (a locked file, a Chaos mismatch): the page shows the error line, the saved add-on list is not marked applied, and the next Apply can run. Test: `test_apply_failure_keeps_pending` (Task 3).
2. The saved add-on list names an add-on folder that was deleted: it is dropped with a note, not a crash. Test: `test_clean_addons_drops_missing` (Task 2).
3. `optional.txt` names an archive that exists neither as `.big` nor `.big.off`: the row is shown as missing and cannot be switched. Test: `test_patch_missing_file` (Task 2).
4. A mod folder with no `gxmodlist.txt`, an empty mod folder, no Mods folder at all: details show archive file names / "no archives" / only "Zero Hour". Tests in Task 2.
5. The game is running: `apply_addons`, `set_patch`, `play_command` callers get `DeskError("Close the game first.")`. Tests in Tasks 2 and 3.

---

### Task 1: A real package build runs clean (the caption font error)

**Files:** Modify `tools/vanguard_mod.py` (`write_caption_font`), `tests/test_vanguard_mod.py`.

- [ ] **Step 1:** With the game closed, reproduce: `python -I build_vanguard_chaos.py --dry-run` (works today), then call only `vm.write_caption_font()` from a scratch script. Read the full traceback; find what holds or protects `Documents\GeneralsX\GeneralsZH\Fonts\CCNCaption.otf` (superpowers:systematic-debugging: cause first; likely the font is still loaded by Windows from the last game run, or the file is read-only).
- [ ] **Step 2:** Write the failing test for the cause found (for a locked or loaded font: `write_caption_font` with a same-content file returns without writing; with a different file that cannot be replaced it raises `VanguardMismatch` naming the file and saying to close the game, never a bare `PermissionError`).
- [ ] **Step 3:** Fix; run `test_vanguard_mod.py`. Expected: only the known `test_real_layout` failure.
- [ ] **Step 4:** Commit.

### Task 2: `tools/chaos_desk.py`, the logic without Apply

**Files:** Create `tools/chaos_desk.py`, `tests/test_chaos_desk.py`.

**Interfaces (Produces):**

```python
RUN_DIR = r"C:\dev\GeneralsX-run"
SETTINGS = os.path.join(os.environ.get("LOCALAPPDATA", ""), "ChaosDesk", "settings.json")
ZERO_HOUR = "Zero Hour"                       # the entry that plays without -mod
LOOKS = ("Chaos Cameo Names", "Chaos Cameo Names Classic", "Chaos Cameo Names Tactical")   # one at most
class DeskError(Exception): ...               # every message is one plain sentence for the page

def load_settings(path=SETTINGS) -> dict      # {"mod": str, "addons": list[str] | None, "applied": list[str] | None}; missing/bad file -> defaults
def save_settings(settings, path=SETTINGS) -> None
def list_mods(mods_dir) -> list[dict]         # [{"name": ZERO_HOUR, "path": None}] + one per folder, by name; no folder -> only Zero Hour
def mod_details(path) -> dict                 # {"archives": int, "bytes": int, "built": float | None, "rows": [{"group","name","note","archives": int}]}
def list_addons(game_dir=vm.GAME_DIR) -> list[dict]   # [{"name", "note"}] for every folder under GLM\<Chaos>\Addons, by name
def clean_addons(chosen, available) -> tuple[list[str], list[str]]   # (kept in available's order, dropped)
def toggle_addon(chosen, name, on) -> list[str]       # LOOKS exclude each other; unknown name is added as is
def list_patches(patch_dir=RUN_DIR + r"\GeneralsXPatch") -> list[dict]   # [{"file","label","on": bool,"required": bool,"missing": bool}]
def set_patch(file, on, patch_dir=..., running=game_running) -> None     # rename name.big <-> name.big.off
def game_running(run=subprocess.run) -> bool          # tasklist /FI "IMAGENAME eq generalszh.exe" /FO CSV /NH
def play_command(mod_path, run_dir=RUN_DIR, game_dir=vm.GAME_DIR) -> dict   # {"args": [...], "cwd": game_dir, "env": {"CNC_GENERALS_ZH_PATH": game_dir + "\\"}}
def build_info(run_dir=RUN_DIR) -> dict               # {"ref","commit","sha256"} from BUILD.txt; missing file -> {}
```

Pinned details:
- `mod_details`: `rows` come from `gxmodlist.txt` (`archive | group | name | note`, `;` lines skipped; rows with the same group + name fold into one with `archives` counted; only lines whose archive file exists count). Without that file: one row per `.big`, group `"Other"`, name = file name. `built` = newest `.big` modification time; `path None` (Zero Hour) -> `{"archives": 0, "bytes": 0, "built": None, "rows": []}`.
- `list_addons`: note from `vm.ADDON_NOTES` (lower-cased folder name), else `""`.
- `list_patches`: `required.txt` lines are bare file names (`required: True`, `label` = file name); `optional.txt` lines are `file|label|default`. `on` = `file` exists; `missing` = neither `file` nor `file + ".off"` exists. Order: optional as listed, then required.
- `set_patch`: `DeskError` for a required file, a file not in `optional.txt`, a missing file, or the game running ("Close the game first."). Already in the wanted state: no error, nothing renamed.
- `play_command`: `args` = `[run_dir\generalszh.exe, "-mod", mod_path, "-useCwd"]`, or `[exe, "-useCwd"]` for `None`; `DeskError` when the exe or (for a mod) the folder is missing.
- `load_settings` default: `{"mod": "Shockwave Chaos", "addons": None, "applied": None}`; `addons None` means "not chosen yet" (Task 3 fills it from GenLauncher's yaml).

- [ ] **Step 1:** Write `tests/test_chaos_desk.py` (temp folders only): one test per function for the normal case, plus `test_clean_addons_drops_missing`, `test_patch_missing_file`, `test_set_patch_refuses_required`, `test_set_patch_refuses_while_running`, `test_set_patch_round_trip` (off then on gives the original file name and bytes), `test_toggle_looks_exclude` (turning Tactical on removes Classic and plain; turning one off leaves none), `test_details_without_list_file`, `test_details_empty_folder`, `test_list_mods_no_folder`, `test_settings_bad_json_gives_defaults`, `test_game_running_parses_tasklist` (a fake `run` returning `"generalszh.exe","123",...` -> True; `INFO: No tasks` -> False), `test_play_command_zero_hour`.
- [ ] **Step 2:** Run. Expected: errors, module not found.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run. Expected: OK.
- [ ] **Step 5:** Commit.

### Task 3: Apply

**Files:** Modify `tools/chaos_desk.py`, `tests/test_chaos_desk.py`.

**Interfaces (Produces):**

```python
def first_addons(available, yaml_path=vm.YAML) -> list[str]   # GenLauncher's switched-on add-ons that exist; unreadable yaml -> []
def pending(settings) -> bool                                  # settings["addons"] != settings["applied"]
def apply_addons(chosen, mod_dir=None, log=print, running=game_running, builder=vm) -> list[str]
```

`apply_addons` order: refuse while running; `paths = builder.chaos_archives(builder.GAME_DIR, chosen)`; `loose = builder.chaos_loose_files(...)`; `fixes = builder.vanguard_fixes(GAME_DIR, OVERLAY_DIR, paths)`; `emoji = builder.emoji_files()`; `builder.write_caption_font(log)` only when `b"LocalFontFile"` is in the fixes' Language.ini (as `build_vanguard_chaos.py` does); `builder.build(mod_dir, paths, loose, fixes, log=log, emoji=emoji)`; returns `chosen`. `mod_dir` default = `vanguard_mods_dir()\Shockwave Chaos`. A `VanguardMismatch` or `OSError` becomes `DeskError` with the original message. The caller (the app) saves `settings["applied"] = chosen` only on return.

- [ ] **Step 1:** Tests with a fake `builder` object recording calls: `test_apply_calls_the_builder_in_order`, `test_apply_refuses_while_running` (no builder call), `test_apply_failure_keeps_pending` (builder.build raises `VanguardMismatch`: `DeskError` raised; a settings dict the test then checks with `pending` is still pending), `test_first_addons_from_yaml` (reuse the YAML sample of `tests/test_vanguard_mod.py`), `test_first_addons_unreadable_yaml`.
- [ ] **Step 2:** Run, expect failures; implement; run, expect OK. Commit.
- [ ] **Step 3 (needs the user's word; game closed):** real check on this PC from a scratch script: `apply_addons(<the add-ons in the mod folder now>)` into a COPY of nothing: instead build into a temp folder (`mod_dir=<scratch>`), then compare every `.big` name-after-number and SHA-256 with the installed mod folder for the archives both have. Record the time it took (the page needs it for its wording). Do not write the installed mod folder in this step.

### Task 4: `stage.ps1` keeps the patch switches

**Files:** Modify `tools/vanguard_exe/stage.ps1`.

- [ ] **Step 1:** Before the `robocopy ... GeneralsXPatch /MIR`, read which `*.big.off` and `*.big` names exist in `$Run\GeneralsXPatch`; after it, for every file named in the mirrored `optional.txt` whose state differs from before (and that existed before in either form), rename it back. Required files are never renamed. A first staging (no folder before) changes nothing.
- [ ] **Step 2:** Verify without touching the real run folder: stage twice into a scratch `-Run` folder with `-NoShortcut`; between the runs rename `340_ControlBarProZH.big` to `.off` and `!GXUI.big.off` to `.big` there; after the second run both are still as renamed, every other file's name equals the official folder's, and `(Get-FileHash)` of the exe matches. Expected output pasted into the ledger.
- [ ] **Step 3:** Commit.

### Task 5: The page's look, with sample data

**Files:** Create `tools/chaos_desk_app/ui/index.html`, `style.css`, `app.js`, `sample.js`.

- [ ] **Step 1:** Use the frontend-design skill. Content and regions are the spec's sketch: header (name, build line), left column (mod list, two folder buttons), right column (mod title + facts, ADD-ONS with Apply and a "changes not applied" state, VANGUARD PATCHES with locked required rows, a log area that appears during Apply), footer (Game settings, PLAY), one message bar for refusals. Window 1100x720, resizable, readable at 150% scaling. `app.js` renders everything from one state object `{build, mods, mod, details, addons, pending, patches, busy, log, message}` and calls `window.pywebview.api.*`; when that is absent (a browser) it uses `sample.js`.
- [ ] **Step 2:** Open `index.html` in a browser (playwright-cli or chrome-devtools), screenshot at 1100x720 in three states: normal, changes pending, Apply running. No console errors.
- [ ] **Step 3:** Show the user the three pictures. Their changes come back as edits here before Task 6 wires anything. Commit.

### Task 6: The window, the shortcut, the docs

**Files:** Create `tools/chaos_desk_app/app.py`, `tools/chaos_desk_app/make_shortcut.ps1`, `docs/chaos-desk.md`; modify `README.md`, `docs/vanguard-exe-fix.md` (one pointer line).

**Interfaces:** Consumes everything Tasks 2-3 produce. `class Api` methods, each returning the full state object of Task 5 (or `{"message": str}` merged into it on `DeskError`): `state()`, `pick_mod(name)`, `toggle_addon(name, on)`, `apply()` (starts a worker thread, returns at once with `busy: True`; the page polls `state()` every 500 ms while busy), `set_patch(file, on)`, `play()` (`subprocess.Popen(args, cwd=, env=)`, then `window.destroy()`), `open_settings()` (starts the official `GeneralsXLauncher.exe`), `open_folder(kind)` (`"mod"` or `"maps"`, `os.startfile`).

- [ ] **Step 1:** `pip install pywebview` for the user's Python (no admin). Write `app.py`: builds the state from `chaos_desk`, `webview.create_window("Chaos Desk", ui/index.html, js_api=Api(), width=1100, height=720)`, `webview.start()`. Settings are saved on every change. First run: `addons = applied = first_addons(...)` cleaned against `list_addons`.
- [ ] **Step 2:** Add to `tests/test_chaos_desk.py`: `Api` built with temp paths and a fake window/builder (no `webview` import in the test: `app.py` imports `webview` only inside `main()`): `test_api_state_shape`, `test_api_toggle_marks_pending`, `test_api_apply_success_clears_pending`, `test_api_apply_error_sets_message_and_keeps_pending`, `test_api_play_refuses_while_running`. Run, expect OK.
- [ ] **Step 3:** `make_shortcut.ps1`: desktop shortcut "Chaos Desk" -> `pythonw.exe -I <repo>\tools\chaos_desk_app\app.py`, working folder = the repo checkout that holds it, icon = `C:\dev\GeneralsX-run\generalszh.exe,0`. Decide which checkout the shortcut points at: after the branch is merged, the main checkout; until then this worktree (say so in the doc).
- [ ] **Step 4:** Start the app once (it is not the game; no word needed), check with a screenshot that real data shows: the mods, the add-ons with the current set ticked, the patches matching the files, the build line. Close it. Do not press PLAY or Apply.
- [ ] **Step 5:** `docs/chaos-desk.md` (what it does, how to start, where its settings live, the user's checklist from the spec's Checks), README row, pointer in `docs/vanguard-exe-fix.md`, memory note. Full `test_chaos_desk.py` + `test_vanguard_mod.py`. Commit.
- [ ] **Step 6:** Hand the checklist to the user: PLAY with Chaos and with Zero Hour; switch an add-on off, Apply, look at the in-game MODS list, switch it back; ControlBar Pro off and on; Game settings opens the official launcher.

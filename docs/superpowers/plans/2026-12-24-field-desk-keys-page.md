# Field Desk Keys Page Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A read-only Keys page in Field Desk that lists the keys and key combinations the game really has, from a
file our own game build writes at every start.

**Architecture:** The fork gains a branch `key-list`: `MetaMap::generateMetaMap()` ends by writing
`<user data>\GXKeyList.txt`. Field Desk parses that file in `tools/chaos_desk.py` into sections of rows (folding
runs and hold pairs, naming, the "changed by you" mark), puts the result in the state, and the page draws it. No
Field Desk control writes anything.

**Tech Stack:** C++ (fork `C:\dev\gx`), Python 3 stdlib, pywebview, plain HTML/CSS/JS, `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-24-field-desk-keys-page-design.md` (written in the main checkout; copy it
and this plan onto branch `vanguard-mods-list` in Task 2 and commit them there). The file contract is in the spec,
"Part 1"; it is binding for both sides.

**Where:** Field Desk in worktree `.claude\worktrees\vanguard-mods-list` (on top of 4dde73e or later); the game part
in `C:\dev\gx` on a new branch `key-list` cut from the same base as the other feature branches. Any git worktree ever
needed goes under `<project>\.claude\worktrees\` only. Search with `rg`, never `grep`.

## Global Constraints

- The Keys page writes nothing: no file, no setting. It is never refused because the game runs.
- `GXKeyList.txt`: UTF-8, `\n`, tab-separated, header `# GXKeyList 1` then `# mod=...`, nine fields per row, exactly
  as the spec's table. A failed write never stops the game.
- The game change is client-side only: nothing the simulation or a CRC reads.
- One fork branch per change; it joins `try-all` for the next combined build; stage only with the game closed; ask
  the user before any game start, the no-window load check included.
- Field Desk tests: `python -I -u -m unittest discover -s tests -t . -p "test_chaos_desk*.py"` (125 before).
- Commit messages: Field Desk commits start `Field Desk:`; all end with the session's attribution lines; no push of
  the mod repo. The fork follows its own usual push-to-build routine.

## Review Focus

1. The file is from another mod than the one picked, or from an older game start: the page says so instead of
   showing it as current. (Task 2)
2. A broken or half-written file (wrong header, a row with fewer than nine fields, bytes that are not UTF-8): the
   good rows show, the bad ones are skipped, nothing raises. (Task 2)
3. Two actions on the same key combination: both rows show (the game may use one in the menu and one in a match);
   neither is dropped by the folding. (Task 2)
4. A run with a gap (groups 0-9 but group 5 rebound to another key): the run folds only its unbroken part and the
   odd one keeps its own row. (Task 2)
5. A mod whose names are not English or hold odd characters: shown as written, escaped on the page. (Tasks 2, 4)

---

### Task 1: The game writes `GXKeyList.txt` (fork branch `key-list`)

**Files:**
- Modify: `Core/GameEngine/Source/GameClient/MessageStream/MetaEvent.cpp` (end of `MetaMap::generateMetaMap`)
- Create, if the fork's pure-header test pattern fits (as `gx_upscaler_resolve_test` does for
  `GXGraphicsSettings.h`): `Core/GameEngine/Include/GameClient/GXKeyList.h` with the row formatter, and its test

**Interfaces:**
- Produces: `<user data>\GXKeyList.txt` per the spec; the exe holds the bytes `GXKeyList.txt`.

- [ ] **Step 1: Write the row formatter and its test** (pure function: source, action, key name, mods name,
  transition name, usable names, category name, name, description -> one line; tabs, `\r`, `\n` in the two texts
  become spaces). Test rows: a full record (`map`, `SAVE_VIEW1`, `KEY_F1`, `CTRL`, `DOWN`, `GAME`, `INTERFACE`,
  `Set Bookmark 1`, its description); an unbound record (`KEY_NONE`, `NONE`, category `-`, empty texts); a name
  holding a tab and a line break.
- [ ] **Step 2: Call it at the end of `generateMetaMap()`**: header lines, then every meta-map record, then the
  `general` chords (`s_gxSelectInfantry`, `s_gxSelectAllUnits`, the idle-worker chord, `s_gxCameraReset`, the
  friends key, the spectator keys, any other `GX...Key` this file reads), then the `ours` keys (range-rings hold key
  and every other key our own branches read: list them from `try-all`). Write to `GXKeyList.txt.new`, rename; on
  failure one `[GXKEYS]` stderr line.
- [ ] **Step 3: Build** the fork's test target locally if it builds here, else rely on the GitHub build. Expected:
  the formatter test passes.
- [ ] **Step 4: Commit on `key-list`, merge into `try-all`** with the other waiting changes, push for the combined
  build. Stage when the user says the game is closed; the load check and a look at the written file need the user's
  yes first. Expected in the file: about 100 `map` rows for Chaos, `TOGGLE_GAME_HUD` on `KEY_F10`.

### Task 2: Parse the list and shape the page's rows

**Files:**
- Modify: `tools/chaos_desk.py`
- Test: `tests/test_chaos_desk.py` (new class `KeyListTests`, temp folder as `GraphicsTests`)
- Create (copy from the main checkout): the spec and this plan under `docs/superpowers/`

**Interfaces:**
- Produces:

```python
KEYS_LIST = "GXKeyList.txt"
KEYS_MARK = b"GXKeyList.txt"                 # a game build that writes the list names the file
USER_KEYS = "GXUserKeys.ini"

def read_key_list(user_dir) -> dict
# {"found": bool, "mod": str, "when": float | None, "rows": [ {source, action, key, mods, transition, usable,
#   category, name, description} ]}   bad rows skipped; a missing or headerless file: found False, rows []

def user_key_actions(user_dir) -> set[str]   # the CommandMap block names of GXUserKeys.ini, upper case

def keys_page(user_dir, picked_mod, run_dir=RUN_DIR) -> dict
# {"can": bool (build_has(KEYS_MARK)), "found": bool, "mod": str, "same_mod": bool, "when": float | None,
#  "sections": [ {"title": str, "rows": [ {"keys": [str, ...], "hold": bool, "name": str, "description": str,
#                                           "yours": bool} ]} ],
#  "unbound": [str, ...], "shown": int}
```

  `keys`: the caps of one combination, modifiers first in the order Ctrl, Alt, Shift, then the key in plain words
  (`KEY_F1` -> "F1", `KEY_KP8` -> "Numpad 8", `KEY_TICK` -> "`", `KEY_ESC` -> "Esc", `KEY_BACKSPACE` ->
  "Backspace", `KEY_DEL` -> "Delete", `KEY_LEFT` -> "Left arrow", `KEY_COMMA` -> ","); a folded run's key is
  "0-9" / "F1-F8". `hold` is true for a modifier-only record and for a `BEGIN_X` / `END_X` pair.
  `same_mod`: the file's mod names the picked mod's folder (compare the last path part, case-insensitive; an empty
  mod matches Zero Hour).
  Section titles and order, the action-to-section table, the plain-name table, folding and the hidden debug
  records: as the spec's Part 2 says.

- [ ] **Step 1: Copy the spec and this plan into the worktree's `docs/superpowers/`.**
- [ ] **Step 2: Write the failing tests.** Helper `keys(text)` writes `GXKeyList.txt` as UTF-8; `ROW =
  "{}\t{}\t{}\t{}\tDOWN\tGAME\t{}\t{}\t{}\n"`. Cases, one test each:

```python
def test_no_file_and_wrong_header(self):
    self.assertEqual(cd.read_key_list(self.user), {"found": False, "mod": "", "when": None, "rows": []})
    self.keys("something else\n")
    self.assertFalse(cd.read_key_list(self.user)["found"])

def test_rows_and_bad_rows(self):
    self.keys("# GXKeyList 1\n# mod=C:\\Mods\\Shockwave Chaos\n"
              + ROW.format("map", "SAVE_VIEW1", "KEY_F1", "CTRL", "INTERFACE", "Set Bookmark 1", "Saves a view")
              + "map\tBROKEN\tKEY_F2\n" + ROW.format("map", "STOP", "KEY_S", "NONE", "CONTROL", "Stop Object", ""))
    got = cd.read_key_list(self.user)
    self.assertEqual((got["found"], got["mod"], len(got["rows"])), (True, "C:\\Mods\\Shockwave Chaos", 2))
    self.assertEqual(got["rows"][0]["name"], "Set Bookmark 1")

def test_runs_fold_and_a_gap_breaks_the_run(self):
    rows = "".join(ROW.format("map", f"CREATE_TEAM{n}", f"KEY_{n}", "CTRL", "TEAM", f"Create Team {n}", "")
                   for n in (0, 1, 2, 3, 4, 6, 7, 8, 9))
    rows += ROW.format("map", "CREATE_TEAM5", "KEY_G", "CTRL", "TEAM", "Create Team 5", "")
    self.keys("# GXKeyList 1\n# mod=\n" + rows)
    groups = [s for s in cd.keys_page(self.user, cd.ZERO_HOUR, self.run)["sections"] if s["title"] == "Groups"][0]
    self.assertEqual([r["keys"] for r in groups["rows"]],
                     [["Ctrl", "0-4"], ["Ctrl", "G"], ["Ctrl", "6-9"]])

def test_hold_pairs_and_modifier_only(self):
    self.keys("# GXKeyList 1\n# mod=\n"
              + ROW.format("map", "BEGIN_CAMERA_ZOOM_IN", "KEY_KP8", "NONE", "-", "", "")
              + ROW.format("map", "END_CAMERA_ZOOM_IN", "KEY_KP8", "NONE", "-", "", "")
              + ROW.format("map", "BEGIN_FORCEATTACK", "KEY_NONE", "CTRL", "-", "", "")
              + ROW.format("map", "END_FORCEATTACK", "KEY_NONE", "CTRL", "-", "", ""))
    rows = [r for s in cd.keys_page(self.user, cd.ZERO_HOUR, self.run)["sections"] for r in s["rows"]]
    self.assertEqual([(r["keys"], r["hold"]) for r in rows], [(["Numpad 8"], True), (["Ctrl"], True)])
    self.assertTrue(all(r["name"] for r in rows))                 # the plain-name table fills them

def test_same_key_twice_keeps_both_and_yours_is_marked(self):
    self.keys("# GXKeyList 1\n# mod=\n"
              + ROW.format("map", "TOGGLE_GAME_HUD", "KEY_F10", "NONE", "MISC", "", "")
              + ROW.format("map", "OPTIONS", "KEY_F10", "NONE", "INTERFACE", "OPTIONS", ""))
    with open(os.path.join(self.user, "GXUserKeys.ini"), "w") as f:
        f.write("; note\nCommandMap TOGGLE_GAME_HUD\n  Key = KEY_F10\nEnd\n")
    rows = [r for s in cd.keys_page(self.user, cd.ZERO_HOUR, self.run)["sections"] for r in s["rows"]]
    self.assertEqual(sorted(r["yours"] for r in rows), [False, True])

def test_unbound_debug_and_other_mod(self):
    self.keys("# GXKeyList 1\n# mod=D:\\x\\Shockwave Chaos\n"
              + ROW.format("map", "SELECT_HERO", "KEY_NONE", "NONE", "SELECTION", "Select Hero", "")
              + ROW.format("map", "DEMO_INSTANT_QUIT", "KEY_BACKSPACE", "SHIFT_CTRL", "-", "", "")
              + ROW.format("ours", "RingsHoldKey", "KEY_CAPSLOCK", "NONE", "-", "Range rings", "Hold to see ranges"))
    page = cd.keys_page(self.user, cd.ZERO_HOUR, self.run)
    self.assertEqual((page["found"], page["same_mod"], page["unbound"], page["shown"]),
                     (True, False, ["Select Hero"], 1))
    self.assertEqual(page["sections"][-1]["title"], "Our build")
    self.assertTrue(cd.keys_page(self.user, "Shockwave Chaos", self.run)["same_mod"])

def test_odd_bytes_do_not_raise(self):
    with open(os.path.join(self.user, "GXKeyList.txt"), "wb") as f:
        f.write(b"# GXKeyList 1\n# mod=\nmap\tSTOP\tKEY_S\tNONE\tDOWN\tGAME\tCONTROL\t\xff\xfe<b>Stop</b>\t\n")
    rows = [r for s in cd.keys_page(self.user, cd.ZERO_HOUR, self.run)["sections"] for r in s["rows"]]
    self.assertEqual(len(rows), 1)
```

  (`self.run` = a temp run folder holding a `generalszh.exe` whose bytes include `GXKeyList.txt`; a second small
  test with an exe lacking them expects `"can": False`.)
- [ ] **Step 3: Run.** Expected: FAIL, `module 'tools.chaos_desk' has no attribute 'read_key_list'`.
- [ ] **Step 4: Implement.**
- [ ] **Step 5: Run the launcher tests.** Expected: all pass (125 before, plus these).
- [ ] **Step 6: Commit** `Field Desk: read the game's own key list`.

### Task 3: The Keys page

**Files:**
- Modify: `tools/chaos_desk_app/app.py` (`_read_state`: `"keys": cd.keys_page(self._user_dir, self._settings["mod"],
  self._run_dir)`; the error state: `"keys": None`), `tools/chaos_desk_app/ui/index.html`, `ui/app.js`,
  `ui/style.css`, `ui/sample.js`, `tests/test_chaos_desk_app.py`, `docs/chaos-desk.md`
- Create: `previews/field-desk-keys-page.png`

**Interfaces:**
- Consumes: `cd.keys_page` (Task 2). No new Api method.

- [ ] **Step 1: One Api test:** the state has `keys` with `found` false and `can` matching the fake exe; no public
  Api method was added (the method-list test stays as it is).
- [ ] **Step 2: Build the page** as the spec's Part 2 says, in the new look's components: the "Keys" entry in the
  top bar after Library; the first line (mod and time, or one of the three empty messages: no build support / no
  file / other mod); the search box (filters rows by key caps or text as you type, client side; sections with no
  match hide; the count line updates); sections in two columns at 1300 px, one below about 900; key caps as small
  bordered boxes, "Hold" before a held combination; the "changed by you" tag; the folded unbound list. All text
  from the file is put in with `textContent`, never as HTML. The page must not jump or lose the search text on the
  half-second state poll: redraw the list only when the `keys` block changed.
- [ ] **Step 3: `sample.js`:** a `keys` block made from the real Chaos list (camera, saved views, groups, selecting,
  orders, screen with F10 / F11 marked yours, an Our build row, three unbound), plus `?keys=none`, `?keys=old`
  (other mod) and `?keys=nobuild` for the three messages.
- [ ] **Step 4: Open `ui/index.html` in a browser** at 1300 x 900 and 2560 x 1600: the page, the three messages,
  search for "group" (only the group rows stay), Tab order (top bar, search, then the page), no console error.
- [ ] **Step 5: Save a screenshot** to `previews/field-desk-keys-page.png`.
- [ ] **Step 6: `docs/chaos-desk.md`:** a section "Keys page (2026-12-24)": where the list comes from, that the page
  changes nothing, what the three messages mean, the file contract in two lines with a pointer to the spec, "page
  checked with sample data only" until the new game build is staged, and the spec's five user checks.
- [ ] **Step 7: Run the launcher tests.** Expected: all pass.
- [ ] **Step 8: Commit** `Field Desk: a Keys page that shows the game's own key list`.

After Task 3: tell the user what is built, that the page stays on "This game build cannot list its keys yet" until
the build with `key-list` is staged, and give them the five checks.

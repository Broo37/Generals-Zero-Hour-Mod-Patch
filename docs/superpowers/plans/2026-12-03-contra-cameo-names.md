# Contra Cameo Names Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three Contra X add-ons (Modern, Classic, Tactical) that put Cameo Names' names, icons, badge, panel names and
tooltip numbers on Contra's HD Cameos pictures. Contra's own `Countdown Timer` / `Power Required` lines get the real
numbers instead of a second line.

**Architecture:** A `Contra` reader in `tools/contra.py` subclasses `cameo_names.Chaos`. It gives `build_files` the same
six members, read from Contra's archives in the game's order. Contra-only behavior is switched on by reader
attributes that the `Chaos` class doesn't have, so every Chaos output stays byte-identical. Those attributes are
`SELECT_ALL_AS_UNITS`, `INLINE_STRONG_WEAK_OK`, `TITLE` and the `adjust_tip` method. A new
`build_contra_cameo_names.py` writes the three archives.

**Tech Stack:** Python 3.14, Pillow, `unittest` (run with `python -I -m unittest discover -s tests -t .`).

**Spec:** `docs/superpowers/specs/2026-12-03-contra-cameo-names-design.md`. Read it first; this plan argues from it.

## Global Constraints

- **Chaos stays unchanged.** All three Chaos looks rebuild **byte-identical** to the baseline from the branch's base
  commit (SHA-256 compare). Every existing test still passes.
- **Game files are only read.** Nothing under `C:\Program Files\EA Games\...` is written, except at install, which
  happens only on the user's word.
- **Paths:**
  - Contra: `<game>\GLM\Contra\10.0.2 Beta 2 Patch 1`.
  - HD Cameos: `<game>\GLM\Contra\Addons\HD Cameos\10.0.2 Beta 2 Patch 1\!!ContraXBeta2_CameosHD.gib`.
  - `<game>` = `C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour`.
- **Outputs:** `dist\!!ContraCameoNames.gib` (Modern), `dist\!!ContraCameoNamesClassic.gib`,
  `dist\!!ContraCameoNamesTactical.gib`.
- **Generals.str** is Latin-1. Keep Contra's wording and spelling. Change only the numbers in `Countdown Timer:` /
  `Power Required:` / `Power Supplied:` lines, plus the Strong/Weak marks.
- **Contra's countdown format** is `m:ss`, always (`0:30`, `5:00`, `10:00`). Our own Cooldown line keeps Chaos's format.
- **Read only `Data\INI\...`.** Never `Maps\GC_*\map.ini` or `Data\English\*.ini`. Within it, `Data\INI\Default\*`
  files are parsed before all others.
- **Search rule for anyone working on this:** use `rg` or the Grep tool, never `grep`/`egrep`/`fgrep`/`git grep`.
- Work in a git worktree on branch `contra-cameo-names` from `main`. The main folder holds another session's uncommitted
  weapon-buttons work: don't touch it.

## Review Focus

1. **A text with two `Countdown Timer:` lines** (e.g. a normal and an upgraded time). Leave it unchanged rather than set
   both to one number. Test: `test_two_countdowns_left_alone` (Task 3).
2. **`Power Required` on something that makes power, or `Power Supplied` on something that uses it.** Leave Contra's
   line. Test: `test_power_word_and_sign_must_agree` (Task 3).
3. **A build stub whose variations disagree on power.** `numbers()` drops Power, so Contra's line stays and the top
   line still has no Power. Test: `test_stub_power_disagreement_keeps_contra_line` (Task 3).
4. **A countdown under a minute.** It reads `0:30`, not `30s`. Test: `test_countdown_text` (Task 3).
5. **Our archive must sort before Contra's Patch 1.** Otherwise the game keeps Contra's `CommandButton.ini` and no names
   show. Test: `test_output_names_sort_before_patch1` (Task 4).

---

### Task 1: Worktree, baseline and the Contra reader

**Files:**
- Create: `tools/contra.py`
- Create: `tests/test_contra.py`
- Modify: `tests/paths.py` (append Contra paths)
- Add: `docs/superpowers/specs/2026-12-03-contra-cameo-names-design.md`, `docs/superpowers/plans/2026-12-03-contra-cameo-names.md`.
  Both are untracked in the main folder; copy them into the worktree.

**Interfaces:**
- Produces, in `tools/contra.py`:
  - `ini_archives(contra_dir: str, hd_gib: str | None, game_dir: str) -> list[str]`. Every `*.gib` in `contra_dir`
    plus `hd_gib` (if given), sorted by lower-case base name (the game's rule), then `<game_dir>\INIZH.big`.
  - `ini_load_order(keys: Iterable[str]) -> list[str]`. Lower-case archive paths under `data\ini\`; `\default\` ones
    first, then the rest, each group sorted.
  - `class Contra(cameo_names.Chaos)`, `__init__(self, contra_dir: str, hd_gib: str | None, game_dir: str)`. Sets:
    - `self.contra_dir`, `self.hd_gib`;
    - `self.ini`: `parse_ini` over the winning copy of each path, in `ini_load_order`;
    - `self.strings`: `str_entries` of `generals_str()`;
    - `self._dirs = (contra_dir, game_dir[, Generals folder])`, `self._arch = None`, `self._sheets = {}`;
    - `self.corrections = collections.Counter()`.
  - `Contra.command_button_ini() -> bytes`: the first archive (in `ini_archives` order) holding
    `Data\INI\CommandButton.ini`.
  - `Contra.generals_str() -> bytes`: `Data\Generals.str` from `tooltip_marks.source_archive(contra_dir)`.
  - `kind()` and `picture()` are inherited from `Chaos`.
- Produces, in `tests/paths.py`: `CONTRA_DIR`, `HD_CAMEOS_GIB`, `HAVE_CONTRA` (true when `!ContraXBeta2_INI.gib` and the
  HD gib exist).

- [ ] **Step 1: Create the worktree.** Use superpowers:using-git-worktrees: branch `contra-cameo-names` from `main`
  (a339378 or later). Copy the spec and the plan into it.
- [ ] **Step 2: Record the Chaos baseline.** In the worktree, build all three Chaos looks into
  `.superpowers\contra-baseline\` (git-ignored) and save their SHA-256 values to
  `.superpowers\contra-baseline\hashes.txt`:

```powershell
foreach ($s in "modern","classic","tactical") { python -I build_cameo_names.py --style $s --out ".superpowers\contra-baseline\$s.gib" }
Get-FileHash .superpowers\contra-baseline\*.gib -Algorithm SHA256 | Format-Table Hash, Path -AutoSize | Out-File .superpowers\contra-baseline\hashes.txt
```

  Expected: three "Wrote ..." lines and three hashes.

- [ ] **Step 3: Write the failing tests** in `tests/test_contra.py`. Build small archives with `bigfile.write_big` in a
  temp folder.
  - `test_first_archive_by_lower_case_name_wins`: `!!b.gib` and `!A.gib` both hold `Data\INI\CommandButton.ini`. The
    `!!b.gib` copy wins (`!!` sorts first), and `command_button_ini()` returns its bytes.
  - `test_default_parsed_before_main`: `Data\INI\Default\CommandButton.ini` and `Data\INI\CommandButton.ini` both define
    `CommandButton X`, with `TextLabel = A` and `TextLabel = B`. `ini["CommandButton"]["x"]` has `TextLabel = B`.
  - `test_map_and_language_ini_ignored`: a `Maps\GC_X\map.ini` that redefines `Object Tank` with one line, and a
    `Data\English\Language.ini`, change nothing. `Tank`'s `MaxHealth` is still read.
  - `test_hd_gib_wins_mapped_images`: an HD gib (name `!!ContraXBeta2_CameosHD.gib`) and `!!ContraXBeta2_Patch1.gib`
    both define `MappedImage SAChinook`. The HD coords win.
  - `test_ini_archives_order`: the result is the sorted gibs (HD gib included), then `INIZH.big` last.
  - Under `@unittest.skipUnless(HAVE_CONTRA, ...)`, class `ContraInstalledTests`, with one `Contra(CONTRA_DIR,
    HD_CAMEOS_GIB, GAME_DIR)` in `setUpClass`:
    - `Nuke_ChinaDozerCommandSet` has more than one field;
    - `_first(ini["Object"], "Boss_ChinaNuclearMissileLauncher", "EnergyProduction")` starts with `-10`;
    - `picture()` of `SAChinook`'s MappedImage is `(120, 96)`;
    - `strings["controlbar:tooltipa10strike"]` contains `Countdown Timer: 5:45`.

- [ ] **Step 4: Run the tests and see them fail.**

```powershell
python -I -m unittest tests.test_contra -v
```

  Expected: ImportError / failures (`tools.contra` doesn't exist).

- [ ] **Step 5: Implement `tools/contra.py` and the `tests/paths.py` additions.** Same module docstring style as
  `tools/cameo_names.py`.
- [ ] **Step 6: Run the tests and see them pass.**

```powershell
python -I -m unittest tests.test_contra -v
```

  Expected: all pass. With Contra installed, `ContraInstalledTests` runs and is not skipped.

- [ ] **Step 7: Commit** the spec, the plan, `tools/contra.py`, `tests/test_contra.py` and `tests/paths.py`, with the
  message "Contra Cameo Names: Contra reader (archives in game order, Default first, Data\INI only)".

---

### Task 2: Select-all buttons, the tilde menu name, inline Strong/Weak

**Files:**
- Modify: `tools/cameo_names.py`: `collect`, `button_lines`, `_clean`, `build_files`, plus new `SELECT_ALL`,
  `built_objects` and `unit_object`.
- Modify: `tools/tooltip_marks.py`: `leftovers`, `build_files`.
- Modify: `tools/contra.py` (the reader attributes).
- Test: `tests/test_cameo_names.py`, `tests/test_tooltip_marks.py`, `tests/test_contra.py`.

**Interfaces:**
- Produces, in `cameo_names`:
  - `SELECT_ALL = "SELECT_ALL_UNITS_OF_TYPE"`.
  - `built_objects(chaos) -> frozenset[str]`: lower-case `Object` of every `BUILD` button in a used command set. It is
    cached on the reader as `chaos._ccn_built`.
  - `unit_object(chaos, d: dict) -> str`: `d["Object"]` for a `BUILD` command. For `SELECT_ALL`, it is `d["Object"]`
    only when `getattr(chaos, "SELECT_ALL_AS_UNITS", False)` and the object is in `built_objects`. Otherwise `""`.
- Produces, in `tooltip_marks`: `leftovers(text, inline_ok=False)` and `build_files(raw, inline_ok=False)`. With
  `inline_ok`, a Strong/Weak inside a sentence (not right after the opening quote or a `\n` plus spaces) is allowed
  and stays unmarked.
- `Contra` class attributes: `SELECT_ALL_AS_UNITS = True`, `INLINE_STRONG_WEAK_OK = True`.

- [ ] **Step 1: Write the failing tests.**
  - `test_select_all_unit_like_build_button` (fake reader with `SELECT_ALL_AS_UNITS = True`). A select-all button whose
    `Object = Tank` is also built by a used `UNIT_BUILD` button: `collect` gives it the build button's kind and hit,
    and `button_lines` gives the same lines as the build button.
  - `test_select_all_holder_name_only`. A select-all button whose object no build button makes: kind `""`, hit `None`,
    `button_lines` is `[]`.
  - `test_select_all_off_for_chaos`. The same fake without the attribute (a plain `cn.Chaos.__new__`): kind `""` and
    `[]`.
  - `test_clean_drops_trailing_tilde_hotkey`. `_clean("Special Powers &`")` is `"Special Powers"`, and
    `_clean("M.L.E.M&.")` is still `"M.L.E.M."` (Chaos's name).
  - In `tests/test_tooltip_marks.py`, `test_inline_ok_allows_sentence_strong`:
    `'X\n"Armed with lasers. Strong vs. vehicles."\nEND'` raises without `inline_ok`. With it, no error, and the inline
    words stay unmarked.
  - In `tests/test_tooltip_marks.py`, `test_inline_ok_still_raises_on_line_start_variant`: `'"\\n Strong versus X"'`
    still raises with `inline_ok`.
  - `ContraInstalledTests.test_select_all_entries` (in `test_contra.py`), using `collect(contra)`:
    - `AirF_SelectAurorasFromShortcut` has kind `"Aircraft"` and a non-None `hit`;
    - `AirF_SelectSpecialPowersFromShortcut` has name `"Special Powers"`, kind `""` and hit `None`.
- [ ] **Step 2: Run the tests and see the new ones fail.**

```powershell
python -I -m unittest tests.test_cameo_names tests.test_tooltip_marks tests.test_contra -v
```

- [ ] **Step 3: Implement.**
  - `collect`: `obj = unit_object(chaos, d)` replaces the `BUILD`-only line.
  - `button_lines`: if `unit_object(chaos, d)`, call `numbers_lines` on it. That covers the `BUILD` case too, with an
    empty object giving `[]`, as today.
  - `_clean`: first `re.sub(r"\s*&`\s*$", "", raw)`.
  - `build_files`: `tooltip_marks.build_files(chaos.generals_str(), inline_ok=getattr(chaos, "INLINE_STRONG_WEAK_OK", False))`.
- [ ] **Step 4: Run the whole suite and see it pass.**

```powershell
python -I -m unittest discover -s tests -t .
```

- [ ] **Step 5: Commit** with "Cameo Names: select-all buttons as units and inline Strong/Weak, for readers that ask
  (Contra)".

---

### Task 3: Contra's own lines corrected (`adjust_tip`)

**Files:**
- Modify: `tools/cameo_names.py`: `numbers_lines` (new `without` parameter) and `tooltip_texts` (the hook).
- Modify: `tools/contra.py`: `countdown_text`, `fix_countdown`, `fix_power`, `Contra.adjust_tip`.
- Test: `tests/test_contra.py`, `tests/test_cameo_names.py`.

**Interfaces:**
- Consumes: `unit_object` (Task 2), and `numbers`, `numbers_lines`, `button_lines`, `_power`, `_number` and `_first`
  (existing).
- Produces, in `cameo_names`:
  - `numbers_lines(chaos, obj, without=())`: fields named in `without` (e.g. `("Power",)`) are left out of the top
    line. The default keeps today's output.
  - `tooltip_texts`: when the reader has `adjust_tip`, call `text, lines = chaos.adjust_tip(d, text, lines)` after
    `button_lines`. A tip is made when `lines` is non-empty **or** the adjusted text differs from the marked text.
    Shape of the change:

```python
lines = button_lines(chaos, d)
text = marked[label.lower()] if label is not None else None
adjust = getattr(chaos, "adjust_tip", None)
new = adjust(d, text, lines) if adjust else (text, lines)
if new[1] or (text is not None and new[0] != text):
    out[e.button] = (TIP_PREFIX + e.button, tip_text(new[0], new[1]) if new[0] is not None else "\\n".join(new[1]))
```

- Produces, in `contra`:
  - `COUNTDOWN = re.compile(r"Countdown Timer:\s*(\d+):(\d\d)")` and
    `POWER_LINE = re.compile(r"Power (Required|Supplied):\s*(\d+)")`.
  - `countdown_text(ms: float) -> str`: `m:ss` with whole seconds rounded like `cooldown_text` (`int(s + 0.5)`).
  - `fix_countdown(text: str, ms: float | None) -> tuple[str, bool]`. Returns the new text and whether Contra's text
    states a countdown. The number is only rewritten when there is exactly one `COUNTDOWN` match and `ms > 0`.
  - `fix_power(text: str, power: str | None) -> tuple[str, bool]`, where `power` is `numbers()`'s signed value
    (`"-10"`, `"+5"`) or `None`. Returns the new text and whether Contra's text states power. The number is rewritten
    only with exactly one `POWER_LINE` match, where `Required` goes with `-` and `Supplied` with `+`.
  - `Contra.adjust_tip(self, d: dict, text: str | None, lines: list[str]) -> tuple[str | None, list[str]]`:
    - **Power button** (`_power(d)`): when `fix_countdown` says the text states a countdown, drop our `Cooldown ...`
      line. Count `self.corrections["Countdown Timer"]` when the text changed.
    - **Unit object** (`unit_object(self, d)`): when `fix_power` says the text states power, swap `lines` for
      `numbers_lines(self, obj, without=("Power",))`. Count `self.corrections["Power"]` when the text changed.
    - Anything else is returned unchanged; `None` text is returned as is.

- [ ] **Step 1: Write the failing tests** (`tests/test_contra.py`, fake `Contra` via `contra.Contra.__new__` plus
  `parse_ini` like `_fake_units`).
  - `test_countdown_text`: `[30000, 59000, 60000, 300000, 600000]` gives `["0:30", "0:59", "1:00", "5:00", "10:00"]`.
  - `test_wrong_countdown_corrected_no_cooldown_line`: text `"Strong vs. Buildings. \\n\\n Countdown Timer: 5:45"`
    and ReloadTime 300000 give a tip `"... Countdown Timer: 5:00"` with no `Cooldown` line, and
    `corrections["Countdown Timer"] == 1`.
  - `test_right_countdown_no_tip`: `Countdown Timer: 5:00` with ReloadTime 300000 gives no entry in `tooltip_texts`.
    The button keeps Contra's label.
  - `test_no_countdown_gets_cooldown_line`: power text without a countdown gets `Cooldown 3:00`, as for Chaos.
  - `test_two_countdowns_left_alone`: two `Countdown Timer:` matches leave the text unchanged and drop our
    `Cooldown` line (Contra states one).
  - `test_power_required_corrected_top_line_without_power`: building `EnergyProduction = -4` with text
    `"Uplink. \\n\\n Power Required: 8"` gives the tip `"... Power Required: 4\\n HP ... \xb7 Build ..."`, with no
    `Power` in the top line, and `corrections["Power"] == 1`.
  - `test_power_word_and_sign_must_agree`: `Power Required: 5` on `EnergyProduction = 5` leaves the text unchanged,
    with no Power in the top line.
  - `test_stub_power_disagreement_keeps_contra_line`: a stub whose two variations have `-4` and `-6` leaves the text
    unchanged, with no Power in the top line.
  - `test_shared_label_corrected_per_button`: two power buttons share one label, with ReloadTime 240000 and 300000.
    Each tip has its own number.
  - In `tests/test_cameo_names.py`, `test_numbers_lines_without_power`: `numbers_lines(chaos, obj, without=("Power",))`
    leaves out `Power -2`, and the default still includes it.
  - `ContraInstalledTests.test_real_corrections`, from `collect` + marked text + `tooltip_texts` on the real Contra:
    - `Command_A10ThunderboltMissileStrikeFromShortcut`'s tip has `Countdown Timer: 5:00` and no `Cooldown`;
    - the `DOZER_CONSTRUCT` button whose object is `Boss_AmericaParticleCannonUplink` has `Power Required: 4`, and its
      top line has no `Power`;
    - `AirF_SelectAurorasFromShortcut`'s tip contains `HP `;
    - `corrections["Countdown Timer"] == 14`. The 2026-12-03 probe found 14. If the count differs, find out which
      line changed in Contra before editing the number.
- [ ] **Step 2: Run the tests and see the new ones fail.**

```powershell
python -I -m unittest tests.test_contra tests.test_cameo_names -v
```

- [ ] **Step 3: Implement** the interfaces above.
- [ ] **Step 4: Run the whole suite and see it pass.**

```powershell
python -I -m unittest discover -s tests -t .
```

- [ ] **Step 5: Commit** with "Contra Cameo Names: Contra's Countdown Timer and Power lines get the real number".

---

### Task 4: Build script, titles, the three archives, Chaos unchanged

**Files:**
- Create: `build_contra_cameo_names.py`
- Modify: `tools/cameo_names.py` (`build_files`: the title from the reader)
- Modify: `tools/contra.py` (`TITLE = "Contra Cameo Names"`)
- Test: `tests/test_contra.py`

**Interfaces:**
- Consumes: `Contra` (Task 1) and `build_files` / `cell_key` / `str_entries` (existing).
- Produces:
  - `build(contra_dir, hd_gib, game_dir, out_path, style="modern") -> (entries, skipped, redraws, left, corrections)`
    in `build_contra_cameo_names.py`.
  - Command line: `--style modern|classic|tactical`, `--out`, `--contra`, `--hd`, `--game`, with defaults from Global
    Constraints.
  - `OUTS = {"modern": dist\!!ContraCameoNames.gib, "classic": ...Classic.gib, "tactical": ...Tactical.gib}`.
- `build_files` titles: when the reader has `TITLE`, the two INI title comments say `TITLE` instead of
  "Chaos Cameo Names", and the redraw one says "Contra pictures". The Chaos titles stay byte for byte.

- [ ] **Step 1: Write the failing tests.**
  - `test_output_names_sort_before_patch1`: every `OUTS` base name, lower-cased, sorts before
    `"!!contraxbeta2_patch1.gib"` and before `"!!contraxbeta2_cameoshd.gib"`.
    - HD Cameos holds only MappedImage files we don't ship, so the second check is a guard.
    - If a name fails the check, change the name, not the test.
  - `ContraInstalledTests.test_build_classic` (writes to a temp file):
    - the archive holds `Data\INI\CommandButton.ini`, `Data\Generals.str`, the CCN INIs and at least 15 sheets;
    - the CCN INI's first line contains "Contra Cameo Names";
    - every `ButtonImage` in the written `CommandButton.ini` that starts with `CCN_` is defined in the CCN INI.
- [ ] **Step 2: Run the tests and see them fail.**

```powershell
python -I -m unittest tests.test_contra -v
```

- [ ] **Step 3: Implement** `build_contra_cameo_names.py`, modelled on `build_cameo_names.py`. Its summary prints:
  - buttons, named pictures, sheets and badges;
  - Contra pictures named in place;
  - tooltips;
  - a last line: `  {n} Contra lines corrected ({c} Countdown Timer, {p} Power)`.

  Also implement the title change.
- [ ] **Step 4: Build the three looks.**

```powershell
foreach ($s in "modern","classic","tactical") { python -I build_contra_cameo_names.py --style $s }
```

  Expected: three "Wrote dist\!!ContraCameoNames*.gib" lines and the corrected line with 14 Countdown Timer.
- [ ] **Step 5: Check that Chaos is unchanged.** Rebuild the three Chaos looks into `.superpowers\contra-after\` and
  compare SHA-256 values with `.superpowers\contra-baseline\hashes.txt`. Expected: all three identical. If any differs,
  find the change that leaked into Chaos and fix it before going on.
- [ ] **Step 6: Look at the pictures.** Crop a few cells from a Classic sheet (Aurora, a select-all, the Special Powers
  button, a Boss Particle Cannon) into the scratchpad and view them. The names should be sharp on HD pictures.
- [ ] **Step 7: Run the whole suite and commit** with "Contra Cameo Names: build script and three looks".

---

### Task 5: Docs and install steps

**Files:**
- Create: `docs/contra-cameo-names-install.md`
- Modify: `README.md`: a "Contra add-ons" section with the row, build line and credit to the
  [Contra](https://www.moddb.com/mods/contra) team.
- Modify: `docs/superpowers/specs/2026-12-03-contra-cameo-names-design.md`: an "As built" section with counts and
  hashes.

- [ ] **Step 1: Write the install doc**, modelled on `docs/cameo-names-install.md`.
  - **Copy:** each look goes to `<game>\GLM\Contra\Addons\Contra Cameo Names[ Classic| Tactical]\1\`.
  - **GenLauncher entries:** back up `GenLauncherCfg.yaml`, then add two entries per look. Copy them from a "Chaos
    Cameo Names" item, with both `Name:` lines changed, `DependenceName: Contra` and the outer `IsSelected: false`.
  - **Turn on:** only one look. Keep HD Cameos on.
  - **In-game checklist:**
    1. Names on HD pictures.
    2. Panel, queue and passenger names with HD Cameos on.
    3. A-10 Strike tooltip `Countdown Timer: 5:00`.
    4. Boss General Particle Cannon `Power Required: 4`.
    5. A select-all button on the side strip has the icon, badge and numbers; the tilde menu button shows only
       "Special Powers".
    6. Top line and badge on a unit.
    7. The Classic look.
    8. Works with Contra's Control Bar Pro.
    9. Online needs everyone to have it.
- [ ] **Step 2: README and "As built".** Fill both with the numbers the builds printed and the hashes of the three
  `dist` files.
- [ ] **Step 3: Commit** with "Contra Cameo Names: install guide, README section, as-built notes".

---

### Task 6: Catch up with the weapon-buttons round

Do this when `main` has the weapon-buttons commit; check with `git log main`. If it isn't there yet, stop and report.

- [ ] **Step 1:** `git rebase main` in the worktree. Resolve the conflicts in `tools/cameo_names.py`. Keep both sides:
  weapon lines, plus `unit_object` / `adjust_tip`.
- [ ] **Step 2: Rebuild the baseline.** Make a new Chaos baseline from `main` (Task 1 Step 2 commands, run in a
  temporary `git worktree add` of `main`). Compare it with the rebased branch's Chaos builds: they must be identical.
- [ ] **Step 3:** Run the whole suite, rebuild the three Contra looks, and update "As built" with the new numbers
  (Contra weapon buttons now get lines too).
- [ ] **Step 4: Commit.** Then use superpowers:finishing-a-development-branch. Merge, push and install happen only on
  the user's word.

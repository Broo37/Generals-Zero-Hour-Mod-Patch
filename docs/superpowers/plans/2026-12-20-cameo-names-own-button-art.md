# Cameo Names own button art Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 36 Chaos build buttons (20 units) that share a picture with a differently named unit get their own picture
(18 Codex drawings, Chaos's `SUFanatic` and `SRBrdm`), drawn with Cameo Names' name, icon and badges in all 3 looks.

**Architecture:** A Chaos-only table maps each button to (the shared Chaos picture it must still have, its new
picture). `own_button_pictures(chaos)` checks the table against Chaos and returns an in-memory overlay (a sheet and a
MappedImage per Codex picture, never shipped) plus {button: new picture}; `Chaos.add_overlay(..., buttons=)` stores
the map and `collect()` uses it instead of the button's `ButtonImage`. Everything downstream (cells, names, badges,
`CommandButton.ini` patch, tooltips) is unchanged.

**Tech Stack:** Python 3 (stdlib + Pillow), unittest against the installed Chaos v49.

**Spec:** `docs/superpowers/specs/2026-12-20-cameo-names-own-button-art-design.md`

## Global Constraints

- Chaos only; Contra's reader never gets a button map (Contra archives stay byte for byte the same).
- The Codex pictures and their overlay sheet/INI are **not** shipped; only cells (our sheets), `CCN_CameoNames.ini`
  and our `CommandButton.ini` copy change.
- Repo pictures: `tools\pictures\ccn_<slug>.png`, 600 x 480 RGB, approved versions only (see Task 1).
- Demolition Jarmen Kell is **not** in the table (user: keeps the "Ricardmen Kellos" meme picture); Fire Marker
  Cannon / Marker Cannon not either (one power).
- A Chaos change to a listed button stops the build with `ButtonPictureMismatch` (no silent skip).
- Line endings: `tools/cameo_names.py`, `build_cameo_names.py` CRLF; `tests/test_cameo_names.py`, docs, README LF.
- Search with `rg` only; never `grep`. Worktree: `.claude\worktrees\cameo-own-art` only.
- Tests: `python -I -m unittest discover -s tests -t . -p "test_cameo_names.py" -k <Class>` (memory: one python at a
  time; the whole suite file by file with the scratchpad `suite_by_file.ps1`).

## Review Focus

- Cell names shift: a button leaving a shared picture can rename the other user's cell (`CCN_SUStinger_2` ->
  `CCN_SUStinger`); compare old/new builds **per button**, not per MappedImage name (Task 3).
- `add_overlay` called again without `buttons=` (another builder or a test) must clear the map, not keep a stale one
  (Task 2 test `test_overlay_without_buttons_clears`).
- An own picture under the top-left badges/top-right icon: visual check of the built cells (Task 3 sheet).
- The new Chaos pictures must not become a new look-alike: no other build button may use `SUFanatic` / `SRBrdm`
  (Task 1 mismatch test).
- Contra unchanged: rebuild Contra Modern and compare bytes with the installed one (Task 3).

---

### Task 1: The pictures and the table

**Files:**
- Create: `tools/pictures/ccn_<slug>.png` (18 files, copied from the worktree's `dist\own-art\`)
- Modify: `tools/cameo_names.py` (after `own_pictures`, before `collect_redraws`)
- Test: `tests/test_cameo_names.py` (new class `OwnButtonPictureTests` after `OwnPictureTests`)

**Interfaces:**
- Produces: `OWN_ART: dict[str, str]` {MappedImage name: file name in `tools\pictures`};
  `OWN_BUTTON_PICTURES: dict[str, tuple[str, str]]` {button: (shared Chaos picture, new picture)};
  `class ButtonPictureMismatch(ValueError)`;
  `own_button_pictures(chaos, own=None) -> tuple[dict[str, bytes], dict[str, str]]`: (overlay files {archive path:
  bytes}: `Art\Textures\<name>.tga` per used `OWN_ART` picture at 600 x 480 + one INI
  `Data\INI\MappedImages\TextureSize_512\zz_CCN_OwnArt.ini` with a MappedImage block each (Texture, 600 x 480, Coords
  0 0 600 480, Status NONE), {button lower-case: new picture name}).

- [ ] **Step 1: Copy the approved pictures** (user's picks): from `dist\own-art\` to `tools\pictures\ccn_<slug>.png`:
  `walking_stuka_meme.png` -> `ccn_walking_stuka.png`, `fire_drill_meme.png` -> `ccn_fire_drill.png`,
  `mega_man_cannon_meme.png` -> `ccn_mega_man_cannon.png`; the other 15 slugs (frog_rocket_launcher's first version
  included) `<slug>.png` -> `ccn_<slug>.png`.

- [ ] **Step 2: Write the failing tests** (`OwnButtonPictureTests`, setUpClass: `cls.chaos = cn.Chaos(CHAOS_DIR,
  GAME_DIR)`, `cls.files, cls.buttons = cn.own_button_pictures(cls.chaos)`):

```python
def test_table(self):
    self.assertEqual(len(cn.OWN_BUTTON_PICTURES), 36)
    self.assertEqual(len(cn.OWN_ART), 18)
    self.assertEqual(sorted({n for _s, n in cn.OWN_BUTTON_PICTURES.values()} - set(cn.OWN_ART)),
                     ["SRBrdm", "SUFanatic"])
    self.assertNotIn("demo_command_constructglainfantryjarmenkell", {b.lower() for b in cn.OWN_BUTTON_PICTURES})

def test_pictures_in_repo(self):
    for name, file in cn.OWN_ART.items():
        with Image.open(os.path.join(cn.PICTURES_DIR, file)) as im:
            self.assertEqual((im.size, im.mode), ((600, 480), "RGB"), name)

def test_overlay_files(self):
    self.assertEqual(len([p for p in self.files if p.lower().endswith(".tga")]), 18)
    ini = self.files["Data\\INI\\MappedImages\\TextureSize_512\\zz_CCN_OwnArt.ini"].decode("latin-1")
    self.assertEqual(sorted(k.lower() for k in blocks(ini, "MappedImage")), sorted(n.lower() for n in cn.OWN_ART))

def test_buttons(self):
    self.assertEqual(self.buttons["command_construct_chinavehiclewalkingstuka"], "OwnArt_WalkingStuka")
    self.assertEqual(self.buttons["command_crazy_demo_constructglainfantryfanatic"], "SUFanatic")
    self.assertEqual(len(self.buttons), 36)

def test_mismatch_stops(self):
    for own in ({"Command_ConstructGLAInfantryFlakTrooper": ("SUCamel", "OwnArt_FlakTrooper")},      # wrong shared
                {"No_Such_Button": ("SUStinger", "OwnArt_FlakTrooper")},                           # gone
                {"Command_ConstructGLAInfantryFlakTrooper": ("SUStinger", "NoSuchPicture")},        # no picture
                {"Command_ConstructGLAInfantryFlakTrooper": ("SUStinger", "SUCamel")}):             # used elsewhere
        with self.assertRaises(cn.ButtonPictureMismatch):
            cn.own_button_pictures(self.chaos, own)
```

- [ ] **Step 3: Run to verify they fail**

Run: `python -I -m unittest discover -s tests -t . -p "test_cameo_names.py" -k OwnButtonPictureTests`
Expected: errors, `module 'tools.cameo_names' has no attribute 'own_button_pictures'` (and `OWN_ART`, ...).

- [ ] **Step 4: Implement** in `tools/cameo_names.py`: `PICTURES_DIR` (= `tools\pictures`), `OWN_ART` (names
  `OwnArt_<CamelCase>`: FlakTrooper, AdvancedHumvee, CruiseMissileSilo, LaserUplinkCannon, CommandTank,
  ImmolatorCannon, AirSupportCenter, SentinelTower, RamjetTankHunter, NuclearWarfareBunker, FireDrill,
  PhosphorusDemoTrap, AngryMan, WalkingStuka, FrogRocketLauncher, MegaManCannon, AntiTankRedoubt, ScudPosition),
  `OWN_BUTTON_PICTURES` (the spec's 36 buttons; shared picture per button: Flak Trooper `SUStinger` for the plain,
  `Slth_`, `Salv_` buttons, `SUToxinStingerSite` for `Chem_`, `Demo_StingerSite` for `Demo_`; every other button its
  row's picture), `ButtonPictureMismatch`, `own_button_pictures`. Checks, each raising `ButtonPictureMismatch` with
  the button in the message: the button is in `chaos.ini["CommandButton"]`; its `ButtonImage` equals the shared
  picture (case-insensitive); the new picture is in `OWN_ART` or in Chaos's MappedImage; a Chaos new picture is the
  `ButtonImage` of no CommandButton outside the table. Sheet bytes with `tga_bytes`; INI with `mapped_images_ini`'s
  block format or the same lines written directly.

- [ ] **Step 5: Run to verify they pass** (same command). Expected: `OK` (5 tests).

- [ ] **Step 6: Commit** `tools/pictures/ccn_*.png`, `tools/cameo_names.py`, `tests/test_cameo_names.py`:
  "Cameo Names own button art: the 18 approved pictures and the button table (own_button_pictures)".

### Task 2: Use the new pictures in the build

**Files:**
- Modify: `tools/cameo_names.py` (`Chaos.add_overlay`, class attribute `button_pictures = {}`, `collect`)
- Modify: `build_cameo_names.py` (`build`; docstring line)
- Test: `tests/test_cameo_names.py` (`OwnButtonPictureTests`, `CameoBuildTests` pins)

**Interfaces:**
- Consumes: `own_button_pictures(chaos) -> (files, buttons)` (Task 1).
- Produces: `Chaos.add_overlay(files, strings, images=None, buttons=None)`: sets `self.button_pictures =
  dict(buttons or {})` (keys lower-case); `collect()` picks `MI.get(chaos.button_pictures.get(key,
  d.get("ButtonImage", "")).lower())`.

- [ ] **Step 1: Write the failing tests**, in `OwnButtonPictureTests` (add to setUpClass: `cls.chaos.add_overlay(
  cls.files, {}, None, cls.buttons)`; `cls.entries, _ = cn.collect(cls.chaos)`):

```python
def test_entries_use_the_new_pictures(self):
    by_button = {e.button.lower(): e for e in self.entries}
    for b, pic in self.buttons.items():
        self.assertEqual(by_button[b].picture.lower(), pic.lower(), b)

def test_only_two_pictures_still_shared(self):          # Marker Cannon (one power) and the Kell meme (user)
    names = collections.defaultdict(set)
    for e in self.entries:
        if e.kind not in ("Upgrade", "General", ""):
            names[e.picture.lower()].add(e.name)
    shared = {p for p, n in names.items() if len(n) > 1 and not cn._agreed_name(n)}
    self.assertEqual(shared, {"ssearthshaker", "suricardmenkellos_l"})

def test_overlay_without_buttons_clears(self):
    c = cn.Chaos(CHAOS_DIR, GAME_DIR)
    c.add_overlay(self.files, {}, None, self.buttons)
    c.add_overlay({}, {})
    self.assertEqual(c.button_pictures, {})
```

  In `CameoBuildTests` (built archive): every table button's `ButtonImage` in `self.ours` starts with
  `"CCN_" + new picture`; `self.names` has no `OwnArt` sheet or `zz_CCN_OwnArt.ini`; the Walking Stuka cell's pixels
  equal `cn.paint(Image.open(<ccn_walking_stuka.png>).convert("RGB"), "Walking Stuka", e.kind, e.hit, e.stealth,
  e.power)` cut from our sheet (as `test_redraw_*` cut cells).

- [ ] **Step 2: Run to verify they fail**: `-k OwnButtonPictureTests` and `-k CameoBuildTests`. Expected:
  `add_overlay() takes ... positional arguments` / pictures still the shared ones.

- [ ] **Step 3: Implement** `add_overlay(..., buttons=None)` and `collect()` as in Interfaces; in `build()`:
  `art_files, buttons = own_button_pictures(chaos)`; add `art_files` to the clash check and to the one `add_overlay`
  call (`buttons=buttons`); do not add them to `files`.

- [ ] **Step 4: Run `test_cameo_names.py` whole**: the new tests pass; pins that move get the new value with a dated
  comment ("2026-12-20 own button art: ..."): expected movers `test_redraw_counts` (the Fanatic's unit picture
  `SUFanatic` now shares the Fanatic button's cell: new cells - 1 if so; redraws and left unchanged), cell or sheet
  counts if pinned. Any other failure: debug, do not re-pin.

- [ ] **Step 5: Commit** "Cameo Names own button art: 36 buttons drawn from their own pictures".

### Task 3: Build, compare, Contra check

**Files:** none in the repo (scratchpad scripts; builds into the worktree's `dist\`).

- [ ] **Step 1:** Build the 3 looks: `python -I build_cameo_names.py --style modern|classic|tactical`. Expected: the
  summary line shows the same redraw numbers as Task 2's pin.
- [ ] **Step 2:** Compare each look with the installed one **per CommandButton** (the cell its `ButtonImage` names,
  cut from each archive's sheets) and per redraw name: differ exactly the 36 table buttons; redraws all the same
  pixels; `Generals.str` byte for byte the same; `CommandButton.ini` differs only in those 36 `ButtonImage` lines
  (and any cell renamed by a `_2` shift, listed).
- [ ] **Step 3:** Contra Modern rebuild = installed bytes.
- [ ] **Step 4:** Sheet of the 36 built cells (3 looks) for a visual check (subject not under badges); keep it in the
  scratchpad unless it shows something the user should see.

### Task 4: Docs

**Files:** `docs/cameo-names-install.md` (new section "## Own build-button pictures (2026-12-20)": what, picks,
as-built numbers and hashes, side effects: build queue / portrait keep Chaos's art; check row 51), `README.md` (one
bullet in the Chaos Cameo Names part), the spec's "as built" line.

- [ ] **Step 1:** Write them. **Step 2:** Commit "Cameo Names own button art: docs (as built, check 51)".

After Task 4: the whole suite file by file, then the final review (if the user agrees to a reviewer), then merge /
install / push only on the user's go.

# Field Desk Graphics Box Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Graphics box in Field Desk that reads and writes the game's graphics settings, so the user no longer
opens Vanguard's launcher for them.

**Architecture:** Two small tables in `tools/chaos_desk.py` (switch rows, choice rows) drive one reader
(`graphics_settings`) and one writer (`set_graphics`) over `Options.ini`, with the existing one-key writer
`_hud_write` and gate `_hud_gate`. The window mode is Field Desk's own setting and becomes a flag on the Play command.
The page draws the box from the state, with dropdowns for rows of four or more choices.

**Tech Stack:** Python 3 (stdlib, `ctypes` for the monitor's modes), pywebview, plain HTML/CSS/JS, `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-24-field-desk-graphics-design.md` (written in the main checkout; copy it
and this plan onto branch `vanguard-mods-list` in Task 1 and commit them there).

**Where:** worktree `.claude\worktrees\vanguard-mods-list` (branch `vanguard-mods-list`). No new worktree. Any worktree
ever needed goes under `<project>\.claude\worktrees\` only. Search with `rg`, never `grep`.

## Global Constraints

- Nothing is written while `generalszh.exe` runs, or without the settings folder: `_hud_gate` first, always.
- One key per write; every other line of `Options.ini` stays byte for byte (`GXDisplayMode` and unknown keys too).
- Switches are written `yes` / `no`. Reading: retail keys are on only for `yes` (any case); `GX` keys are on for
  `1`, `t`, `true`, `y`, `yes`, `ok` (any case).
- Key names are written in the exact case of the tables below.
- Never write `GXGraphicsBackend`, `GXDisplayMode`, `IdealStaticGameLOD`, `Gamma`, `FPSLimit`, or `gxgraphics.txt`.
- Never start the game or press Play / Apply in the real window; ask the user first.
- Run tests with `python -I -u -m unittest discover -s tests -t . -p "test_chaos_desk*.py"` from the worktree root.
- Commit messages start with `Field Desk:` and end with the session's attribution lines; no push.

## Review Focus

1. `Options.ini` does not exist yet: every row shows the game's default and the first click creates the file. (Task 1)
2. A value in odd case or with spaces (`StaticGameLOD = veryhigh`, `GXRenderer = NATIVE `): shown as that choice,
   not as unknown. (Task 1)
3. `Resolution` that does not parse (`1920x1080`, `abc`, `0 0`, one number): the row says "Monitor's own size", no
   error. (Task 1)
4. A key written by hand in the wrong case (`resolution = 1024 768`): after a click on that row the file holds one
   line, in the right case. (Task 1)
5. `display_mode` in `settings.json` is junk or missing: Play behaves as Borderless. (Task 2)
6. `gxgraphics.txt` missing, empty, or carrying the crash-marker lines: the status line is empty or shows the first
   line only. (Task 1)

---

### Task 1: Read and write the graphics rows

**Files:**
- Modify: `tools/chaos_desk.py` (after the zoom-out block, near line 488)
- Test: `tests/test_chaos_desk.py` (new class `GraphicsTests`, set up like `RingsAndFontTests`)
- Create (copy from the main checkout): `docs/superpowers/specs/2026-12-24-field-desk-graphics-design.md`,
  `docs/superpowers/plans/2026-12-24-field-desk-graphics.md`

**Interfaces:**
- Consumes: `_hud_lines(user_dir, OPTIONS_FILE)` (keys lower case), `_hud_write(user_dir, key, value, OPTIONS_FILE)`,
  `_hud_gate(user_dir, running)`, `DeskError`.
- Produces:

```python
GRAPHICS_SWITCHES = {            # what: (key, default when the key is absent, is a GX key)
    "shadows3d": ("UseShadowVolumes", True, False),   "shadows_flat": ("UseShadowDecals", True, False),
    "clouds": ("UseCloudMap", True, False),           "ground_light": ("UseLightMap", True, False),
    "soft_shore": ("ShowSoftWaterEdge", True, False), "trees": ("ShowTrees", True, False),
    "animations": ("ExtraAnimations", True, False),   "heat": ("HeatEffects", True, False),
    "auto_particles": ("DynamicLOD", True, False),    "outlines": ("BuildingOcclusion", True, False),
    "water_ra3": ("GXWaterRA3", True, True),          "water_live": ("GXWaterLive", True, True),
    "water_clear": ("GXWaterClear", True, True),      "ground": ("GXGround", True, True),
    "soft_fog": ("GXFogInterpolation", True, True),   "fx_light": ("GXFxLight", False, True),
    "governor": ("GXLookGovernor", True, True),
}
GRAPHICS_CHOICES = {             # what: (key, the values written, default when absent)
    "renderer": ("GXRenderer", ("classic", "native"), "classic"),
    "smooth": ("AntiAliasing", (0, 2, 4, 8), 0),
    "detail": ("StaticGameLOD", ("Low", "Medium", "High", "VeryHigh", "Custom"), None),
    "particles": ("MaxParticleCount", (500, 1500, 2500, 3000, 5000), 2500),
    "textures": ("TextureReduction", (0, 1, 2), 0),
}
CUSTOM_ONLY = ("shadows3d", "shadows_flat", "clouds", "ground_light", "soft_shore", "trees", "animations", "heat",
               "auto_particles", "outlines", "particles", "textures")
GRAPHICS_STATUS = "gxgraphics.txt"
MIN_SIZE = (800, 600)

def graphics_settings(user_dir, modes=()) -> dict
def set_graphics(user_dir, what, value, running=None, modes=()) -> None
```

`graphics_settings` returns every key of both tables plus:
`"size"`: `[w, h]` or `None` (absent / not two positive integers); `"sizes"`: `modes` filtered to `MIN_SIZE` or
larger, sorted, without doubles, plus the current size when it is not among them; `"custom_only"`: `list(CUSTOM_ONLY)`;
`"choices"`: `{what: list(values)}` for `GRAPHICS_CHOICES`; `"route"`: the first line of `gxgraphics.txt`, stripped,
`""` when the file is missing or empty. `user_dir` empty or `None` gives the defaults.

Reading rules: `detail` matches its values in any case, anything else is `None` (the page shows "Game's pick");
`renderer` matches in any case, anything else `"classic"`; `smooth` is clamped to 0-8 and rounded down to 0/2/4/8;
`particles` is the integer in the file, at least 100 (a value outside the five choices is returned as it is);
`textures` outside 0-2 or not a number is `0`.

`set_graphics`: `what` is a switch (value must be a real `bool`), a choice (value must be one of its values), or
`"size"` (value must be a `[w, h]` found in `graphics_settings(...)["sizes"]`), else `DeskError("That is not a
graphics choice.")`. Gate, then write. `size` is written `Resolution = W H`. Setting `detail` to `"Custom"` first
writes `TextureReduction` (the file's value when it is `0`, `1` or `2`, else `0`), then `StaticGameLOD`.

- [ ] **Step 1: Copy the spec and this plan from the main checkout into the worktree's `docs/superpowers/`.**

- [ ] **Step 2: Write the failing tests** in `GraphicsTests` (`self.user` = a temp folder; helper `options(text)`
  writes `Options.ini` as latin-1 with `\r\n`; `quiet = lambda: False`):

```python
def test_no_file_gives_the_games_defaults(self):
    g = cd.graphics_settings(self.user)
    self.assertEqual((g["renderer"], g["smooth"], g["detail"], g["particles"], g["textures"], g["size"]),
                     ("classic", 0, None, 2500, 0, None))
    self.assertTrue(all(g[w] == d for w, (_, d, _) in cd.GRAPHICS_SWITCHES.items()))
    self.assertEqual(g["route"], "")

def test_first_click_creates_the_file(self):
    cd.set_graphics(self.user, "water_live", False, running=quiet)
    self.assertEqual(self.read(), "GXWaterLive = no\r\n")

def test_switch_words(self):
    self.options("UseShadowVolumes = 1\r\nShowTrees = YES\r\nGXGround = true\r\nGXWaterRA3 = on\r\nGXFxLight = ok\r\n")
    g = cd.graphics_settings(self.user)
    self.assertEqual((g["shadows3d"], g["trees"], g["ground"], g["water_ra3"], g["fx_light"]),
                     (False, True, True, False, True))

def test_every_row_writes_its_exact_text(self):
    for what, (key, _, _) in cd.GRAPHICS_SWITCHES.items():
        for value, word in ((True, "yes"), (False, "no")):
            cd.set_graphics(self.user, what, value, running=quiet)
            self.assertIn(f"{key} = {word}", self.read().splitlines())
    for what, (key, values, _) in cd.GRAPHICS_CHOICES.items():
        for value in values:
            cd.set_graphics(self.user, what, value, running=quiet)
            self.assertIn(f"{key} = {value}", self.read().splitlines())
            self.assertEqual(cd.graphics_settings(self.user)[what], value)

def test_other_lines_stay(self):
    self.options("GXDisplayMode = borderless\r\nResolution = 2560 1600\r\nSomething = else\r\nAntiAliasing = 2\r\n")
    cd.set_graphics(self.user, "smooth", 4, running=quiet)
    self.assertEqual(self.read(),
                     "GXDisplayMode = borderless\r\nResolution = 2560 1600\r\nSomething = else\r\nAntiAliasing = 4\r\n")

def test_odd_case_and_spaces_are_read(self):
    self.options("StaticGameLOD = veryhigh\r\nGXRenderer = NATIVE \r\nAntiAliasing = 3\r\nMaxParticleCount = 4000\r\n"
                 "TextureReduction = -1\r\n")
    g = cd.graphics_settings(self.user)
    self.assertEqual((g["detail"], g["renderer"], g["smooth"], g["particles"], g["textures"]),
                     ("VeryHigh", "native", 2, 4000, 0))

def test_custom_writes_the_texture_line_first(self):
    self.options("StaticGameLOD = High\r\n")
    cd.set_graphics(self.user, "detail", "Custom", running=quiet)
    self.assertEqual(self.read(), "StaticGameLOD = Custom\r\nTextureReduction = 0\r\n")
    self.options("StaticGameLOD = High\r\nTextureReduction = 2\r\n")
    cd.set_graphics(self.user, "detail", "Custom", running=quiet)
    self.assertEqual(self.read(), "StaticGameLOD = Custom\r\nTextureReduction = 2\r\n")

def test_sizes(self):
    modes = [(640, 480), (1920, 1080), (800, 600), (1920, 1080), (2560, 1600)]
    for bad in ("1920x1080", "abc", "0 0", "1920", "-5 600"):
        self.options(f"Resolution = {bad}\r\n")
        self.assertIsNone(cd.graphics_settings(self.user, modes)["size"])
    self.options("Resolution = 1234 777\r\n")
    g = cd.graphics_settings(self.user, modes)
    self.assertEqual(g["size"], [1234, 777])
    self.assertEqual(g["sizes"], [[800, 600], [1234, 777], [1920, 1080], [2560, 1600]])
    cd.set_graphics(self.user, "size", [1920, 1080], running=quiet, modes=modes)
    self.assertEqual(self.read(), "Resolution = 1920 1080\r\n")

def test_a_wrong_case_key_ends_as_one_right_line(self):
    self.options("resolution = 1024 768\r\n")
    cd.set_graphics(self.user, "size", [800, 600], running=quiet, modes=[(800, 600)])
    self.assertEqual(self.read(), "Resolution = 800 600\r\n")

def test_refusals(self):
    for what, value in (("smooth", 3), ("smooth", True), ("detail", "Ultra"), ("trees", "yes"), ("trees", 1),
                        ("size", [640, 480]), ("size", "800 600"), ("backend", "dxvk"), ("particles", 4000)):
        with self.assertRaises(cd.DeskError):
            cd.set_graphics(self.user, what, value, running=quiet, modes=[(800, 600), (640, 480)])
    with self.assertRaisesRegex(cd.DeskError, cd.CLOSE_FIRST):
        cd.set_graphics(self.user, "trees", False, running=lambda: True)
    with self.assertRaisesRegex(cd.DeskError, cd.NO_USER_DIR):
        cd.set_graphics(os.path.join(self.user, "gone"), "trees", False, running=quiet)
    self.assertFalse(os.path.exists(os.path.join(self.user, "Options.ini")))

def test_route_line(self):
    for text, want in (("dxvk vulkan-ok\r\n", "dxvk vulkan-ok"), ("", ""),
                       ("compat crashed\r\npending=1\r\nfailures=2\r\n", "compat crashed")):
        with open(os.path.join(self.user, "gxgraphics.txt"), "w") as f:
            f.write(text)
        self.assertEqual(cd.graphics_settings(self.user)["route"], want)
```

- [ ] **Step 3: Run them.** Expected: FAIL, `module 'tools.chaos_desk' has no attribute 'graphics_settings'`.
- [ ] **Step 4: Implement the tables, `graphics_settings` and `set_graphics`** as the Interfaces block says.
- [ ] **Step 5: Run the launcher tests.** Expected: all pass (94 before, plus the new ones).
- [ ] **Step 6: Commit** `Field Desk: read and write the game's graphics settings`.

### Task 2: Window mode and the monitor's sizes on Play

**Files:**
- Modify: `tools/chaos_desk.py` (`_defaults`, `load_settings`, `play_command`; new `monitor_modes`)
- Test: `tests/test_chaos_desk.py` (`SettingsTests`, `PlayTests`)

**Interfaces:**
- Produces:

```python
DISPLAY_MODES = ("borderless", "window", "fullscreen")
DISPLAY_FLAGS = {"borderless": [], "window": ["-win"], "fullscreen": ["-fullscreen"]}
BAD_FULLSCREEN = "Pick a screen size your monitor has."

def monitor_modes(enum=None) -> list[tuple[int, int]]      # the primary monitor's sizes; [] when Windows gives none
def fullscreen_ok(size, modes) -> bool                     # True when modes is empty, or size is None, or size in modes
def play_command(mod_path, run_dir=RUN_DIR, game_dir=vm.GAME_DIR, recorder=False, display_mode="borderless")
```

`settings.json` gains `"display_mode"`; `load_settings` turns anything outside `DISPLAY_MODES` into `"borderless"`.
`play_command` puts the flag after `-useCwd`; an unknown `display_mode` is treated as `"borderless"`.
`monitor_modes` calls `user32.EnumDisplaySettingsW(None, i, byref(DEVMODEW))` for i = 0, 1, ... until it returns 0 and
collects `(dmPelsWidth, dmPelsHeight)`; `enum` replaces that call in tests (a function `i -> (w, h) or None`); any
`OSError` / `AttributeError` gives `[]`.

- [ ] **Step 1: Write the failing tests:**

```python
def test_display_mode_in_the_settings(self):            # SettingsTests
    self.assertEqual(cd.load_settings(self.path)["display_mode"], "borderless")
    for junk in ("Fullscreen", 3, None, ""):
        self.write_json({"display_mode": junk})
        self.assertEqual(cd.load_settings(self.path)["display_mode"], "borderless")
    self.write_json({"display_mode": "window"})
    self.assertEqual(cd.load_settings(self.path)["display_mode"], "window")

def test_play_command_window_modes(self):               # PlayTests
    for mode, flags in (("borderless", []), ("window", ["-win"]), ("fullscreen", ["-fullscreen"]), ("junk", [])):
        args = cd.play_command(self.mod, self.run, self.game, display_mode=mode)["args"]
        self.assertEqual(args, [self.exe, "-mod", self.mod, "-useCwd"] + flags)

def test_monitor_modes(self):
    listed = [(800, 600), (1920, 1080), (1920, 1080)]
    self.assertEqual(cd.monitor_modes(enum=lambda i: listed[i] if i < len(listed) else None), listed)
    def broken(i): raise OSError("no display")
    self.assertEqual(cd.monitor_modes(enum=broken), [])

def test_fullscreen_ok(self):
    self.assertTrue(cd.fullscreen_ok([1920, 1080], [(1920, 1080)]))
    self.assertFalse(cd.fullscreen_ok([1234, 777], [(1920, 1080)]))
    self.assertTrue(cd.fullscreen_ok([1234, 777], []))      # no answer from Windows must not lock Play
    self.assertTrue(cd.fullscreen_ok(None, [(1920, 1080)]))
```

(`write_json` is the way `SettingsTests` already writes a settings file; use its existing helper or inline it.)

- [ ] **Step 2: Run.** Expected: FAIL (`display_mode` key missing, unexpected keyword).
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the launcher tests.** Expected: all pass, the three older `play_command` tests unchanged.
- [ ] **Step 5: Commit** `Field Desk: the window mode goes on the Play command`.

### Task 3: The window's Api

**Files:**
- Modify: `tools/chaos_desk_app/app.py` (`Api.__init__`, `_read_state`, the error state near line 85, `play`)
- Test: `tests/test_chaos_desk_app.py`

**Interfaces:**
- Consumes: Task 1 and Task 2 functions.
- Produces: `Api(..., modes=cd.monitor_modes)` (a callable, called once per state read is too slow: call it once in
  `__init__` and keep the list); `Api.set_graphics(what, value)`; `Api.set_display_mode(mode)`; state key
  `"graphics"` = `dict(cd.graphics_settings(user_dir, modes), display_mode=..., display_modes=list(cd.DISPLAY_MODES),
  fullscreen_ok=cd.fullscreen_ok(size, modes))`. The error state gets `"graphics": None`.
  `set_display_mode` refuses a mode outside `DISPLAY_MODES` ("That is not a window choice.") and, like every other
  change, a running game (`CLOSE_FIRST`); it saves `settings.json`.
  `play` raises `cd.DeskError(cd.BAD_FULLSCREEN)` when the mode is `"fullscreen"` and `fullscreen_ok` is false, and
  passes `display_mode` to `cd.play_command`.

- [ ] **Step 1: Write the failing tests** (the fixture already builds an `Api` over temp folders with a fake
  `start`; pass `modes=lambda: [(800, 600), (1920, 1080)]`):

```python
def test_graphics_in_the_state_and_a_click(self):
    s = self.api.state()["graphics"]
    self.assertEqual((s["display_mode"], s["display_modes"], s["fullscreen_ok"]),
                     ("borderless", ["borderless", "window", "fullscreen"], True))
    self.assertEqual(s["sizes"], [[800, 600], [1920, 1080]])
    s = self.api.set_graphics("smooth", 4)
    self.assertEqual((s["graphics"]["smooth"], s["message"]), (4, ""))
    self.assertEqual(self.api.set_graphics("smooth", 5)["message"], "That is not a graphics choice.")

def test_window_mode_reaches_play(self):
    self.assertEqual(self.api.set_display_mode("sideways")["message"], "That is not a window choice.")
    self.api.set_display_mode("window")
    self.assertEqual(cd.load_settings(self.settings)["display_mode"], "window")
    self.api.play()
    self.assertEqual(self.started[0][0][-1], "-win")

def test_fullscreen_needs_a_size_the_monitor_has(self):
    self.write_options("Resolution = 1234 777\r\n")
    self.api.set_display_mode("fullscreen")
    self.assertFalse(self.api.state()["graphics"]["fullscreen_ok"])
    self.assertEqual(self.api.play()["message"], cd.BAD_FULLSCREEN)
    self.assertEqual(self.started, [])
    self.api.set_graphics("size", [1920, 1080])
    self.api.play()
    self.assertEqual(self.started[0][0][-1], "-fullscreen")

def test_changes_wait_for_the_game_to_close(self):
    self.game_runs = True
    self.assertEqual(self.api.set_graphics("trees", False)["message"], cd.CLOSE_FIRST)
    self.assertEqual(self.api.set_display_mode("window")["message"], cd.CLOSE_FIRST)
```

  Adapt `self.started`, `self.game_runs` and `self.write_options` to the fixture's own names; add the two method
  names to the test near line 63 that lists the Api's public methods.

- [ ] **Step 2: Run.** Expected: FAIL (`'Api' object has no attribute 'set_graphics'`).
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the launcher tests.** Expected: all pass.
- [ ] **Step 5: Commit** `Field Desk: graphics and window mode in the window's Api`.

### Task 4: The Graphics box on the page

**Files:**
- Modify: `tools/chaos_desk_app/ui/index.html`, `ui/app.js`, `ui/style.css`, `ui/sample.js`
- Create: `previews/field-desk-graphics.png`

**Interfaces:**
- Consumes: state `graphics` (Task 3), `Api.set_graphics`, `Api.set_display_mode`.

What the page shows (spec sections "Controls" and "The rows"):

- A box titled **Graphics** in the "From Vanguard" part of the sheet, above the patches, with three headed groups:
  Screen, Detail, Water and ground. Hidden when `state.graphics` is `null`.
- **Dropdowns** (`<select>`, styled in the page's olive / khaki / brass, visible keyboard focus): Screen size
  (`W x H`; first entry "Monitor's own size", shown and disabled, selected when `size` is `null`), Smooth edges
  (Off, 2x, 4x, 8x), Detail (Low, Medium, High, Very high, Custom; a disabled "Game's pick" entry selected when
  `detail` is `null`), Particles, Textures (Full, Half, Quarter).
- **Buttons** (the page's existing `choice` radiogroup): Window (Borderless / Window / Fullscreen), New renderer
  (Classic / Native).
- **Switches** (the page's existing switch): every `GRAPHICS_SWITCHES` row, with the labels of the spec.
- A value outside a dropdown's choices (Particles 4000) is added as a selected entry "now 4000".
- Rows named in `custom_only` are disabled, with the caption "Pick Custom to change", unless `detail` is `"Custom"`.
- Under Detail one line for the preset (spec, "Detail"); each row has its one-line note. Clearer water's note says it
  has no effect while RA3-style water is on.
- With Window = Fullscreen and `fullscreen_ok` false, the Screen size row carries the warning "Your monitor does not
  have this size. Pick one from the list."
- A dim last line: `route` in plain words (`dxvk vulkan-ok` -> "Graphics route: DXVK (Vulkan works)"; a first word
  `compat` -> "Graphics route: safe mode"; anything else as it is; nothing when empty), and the "Game settings"
  button's caption becomes "Sound, keys, updates: Vanguard's launcher".
- `sample.js`: a `graphics` block with the user's real values (2560 x 1600, borderless, native, smooth 2, Custom,
  particles 2500, textures 0, 3D shadows off, water switches off, route `dxvk vulkan-ok`) and handlers for
  `set_graphics` / `set_display_mode`; `?state=fullscreen` gives Window = Fullscreen with `fullscreen_ok` false.

- [ ] **Step 1: Add the sample data and the box.**
- [ ] **Step 2: Open `ui/index.html` in a browser** (plain, and with `?state=fullscreen`), as the page was checked
  before. Expected: every row draws with the sample values; changing a dropdown, a button and a switch changes the
  sample state; Detail = High disables the twelve Custom-only rows; no error in the console.
- [ ] **Step 3: Save a screenshot** of the box to `previews/field-desk-graphics.png`.
- [ ] **Step 4: Run the launcher tests.** Expected: all pass (nothing in Python changed).
- [ ] **Step 5: Commit** `Field Desk: a Graphics box with dropdowns`.

### Task 5: Write it down

**Files:**
- Modify: `docs/chaos-desk.md`

- [ ] **Step 1: Add a section "Graphics box (2026-12-24)"**: what each group writes and where, the Custom rule and
  the `TextureReduction` line, the window mode living in `settings.json`, the Fullscreen guard, what is left to
  Vanguard's launcher, "page checked with sample data only", and the five user checks of the spec.
- [ ] **Step 2: Add one row** "Graphics" to the table "What each part does".
- [ ] **Step 3: Commit** `Field Desk: the Graphics box, as built`.

After Task 5: tell the user it is built and not seen in the real window yet, and give them the five checks. The real
window is opened by the user (the desktop shortcut runs the worktree's code), never by starting the game ourselves.

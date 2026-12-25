# Field Desk Graphics Box, Round Two Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A "Speed and extras" group in Field Desk's Graphics box for the settings Vanguard keeps in
`GXGraphics.ini`: upscaler, upscale level, sharpness, sun shadow map, smooth leaf and fence edges.

**Architecture:** `graphics_settings` and `set_graphics` (round one, `tools/chaos_desk.py`) gain five rows that read
and write a second file with the same one-key writer. The Api and its state need no new method: the rows travel in
the existing `graphics` block and through `Api.set_graphics`. The page draws one more group.

**Tech Stack:** Python 3 stdlib, pywebview, plain HTML/CSS/JS, `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-24-field-desk-graphics-round2-design.md` (written in the main checkout;
copy it and this plan onto branch `vanguard-mods-list` in Task 1 and commit them there).

**Where:** worktree `.claude\worktrees\vanguard-mods-list`, on top of round one (c3bafbb or later). No new worktree;
any worktree ever needed goes under `<project>\.claude\worktrees\` only. Search with `rg`, never `grep`.

## Global Constraints

- Gate first (`_hud_gate`): no write without the settings folder or while `generalszh.exe` runs.
- These rows write `GXGraphics.ini` only, one key per write, every other line kept; `Options.ini` is never touched
  by them.
- Exact texts: `GXUpscaler = off|bilinear|fsr1`, `GXUpscaleQuality = native|quality|balanced|performance|ultra`,
  `GXUpscaleSharpness = 0|20|40|60|80|100`, `GXShadowMap = on|off`, `GXAlphaToCoverage = yes|no`.
- Never write `GXRemastered`, `GXFrameGen`, `GXReflex`, `GXRenderScale`, or `GXUpscaleQuality = custom`.
- Never start the game or press Play / Apply in the real window; ask the user first.
- Tests: `python -I -u -m unittest discover -s tests -t . -p "test_chaos_desk*.py"` from the worktree root.
- Commit messages start with `Field Desk:` and end with the session's attribution lines; no push.

## Review Focus

1. No `GXGraphics.ini` (the user's case today): every row shows the game's default and the first click creates the
   file. (Task 1)
2. `GXUpscaler = dlss` (or `fsr3`, `xess`, a typo): shown as off with the asked name, and the first click on a real
   choice replaces it. (Task 1)
3. `GXUpscaleQuality` absent or `custom` with `GXRenderScale = 45`: the level reads as custom 45 %; switching the
   upscaler on writes `quality` first; picking a level never leaves `custom`. (Task 1)
4. `GXUpscaleSharpness = 250`, `abc`, or `35`: read as 100, 20, 35 (the game's clamp and default); 35 is shown as
   "now 35". (Task 1)
5. A round-one click (`trees`) must not create or change `GXGraphics.ini`, and a round-two click must not change
   `Options.ini`. (Task 1)

---

### Task 1: The five rows in `chaos_desk.py`

**Files:**
- Modify: `tools/chaos_desk.py` (the graphics block, lines 501-600)
- Test: `tests/test_chaos_desk.py` (`GraphicsTests`; add helpers `extras(text)` / `read_extras()` beside `options` /
  `read`, for `GXGraphics.ini`)
- Create (copy from the main checkout): the spec and this plan under `docs/superpowers/`

**Interfaces:**
- Consumes: `_hud_lines(user_dir, GRAPHICS_FILE)`, `_hud_write(user_dir, key, value, GRAPHICS_FILE)`, `_hud_gate`.
- Produces:

```python
GRAPHICS_FILE = "GXGraphics.ini"                 # GXGraphicsSettings.cpp: same Key = value format, read once at start
UPSCALERS = ("off", "bilinear", "fsr1")          # the kinds this build can run (GXGraphicsSettings.h resolveUpscaler)
UPSCALE_LEVELS = {"native": 100, "quality": 67, "balanced": 59, "performance": 50, "ultra": 33}
SHARPNESS = (0, 20, 40, 60, 80, 100)
```

`graphics_settings(...)` also returns:
`"upscaler"`: one of `UPSCALERS` (any case in the file; anything else is `"off"`);
`"upscaler_asked"`: the file's value in lower case when it is not one of `UPSCALERS`, else `""`;
`"upscale_level"`: a key of `UPSCALE_LEVELS` (any case), else `"custom"` (absent too: the game's default);
`"upscale_percent"`: the level's percent, or for custom `GXRenderScale` clamped to 33-100 (67 when absent or not a
whole number);
`"sharpness"`: 0-100 clamped, 20 when absent or not a whole number;
`"shadow_map"`: true for `on`, `1`, `yes` (any case), default false;
`"leaf_edges"`: true for `yes`, `on`, `1` (any case), default true (absent), false for anything else;
and under `"choices"`: `"upscaler"`, `"upscale_level"` (the five names, in the order above), `"sharpness"`.

`set_graphics(user_dir, what, value, ...)` accepts `"upscaler"` (a member of `UPSCALERS`), `"upscale_level"` (a key
of `UPSCALE_LEVELS`), `"sharpness"` (an `int`, not `bool`, in `SHARPNESS`), `"shadow_map"` and `"leaf_edges"` (real
`bool`); other values raise the existing `DeskError("That is not a graphics choice.")`. Setting `upscaler` to
`bilinear` or `fsr1` while `upscale_level` reads `"custom"` first writes `GXUpscaleQuality = quality`, then
`GXUpscaler`.

- [ ] **Step 1: Copy the spec and this plan into the worktree's `docs/superpowers/`.**
- [ ] **Step 2: Write the failing tests** in `GraphicsTests`:

```python
def test_extras_defaults_with_no_file(self):
    g = cd.graphics_settings(self.user)
    self.assertEqual((g["upscaler"], g["upscaler_asked"], g["upscale_level"], g["upscale_percent"], g["sharpness"],
                      g["shadow_map"], g["leaf_edges"]), ("off", "", "custom", 67, 20, False, True))
    self.assertEqual(g["choices"]["upscale_level"], ["native", "quality", "balanced", "performance", "ultra"])

def test_extras_write_their_exact_text(self):
    for what, value, line in (("upscale_level", "balanced", "GXUpscaleQuality = balanced"),
                              ("upscaler", "fsr1", "GXUpscaler = fsr1"), ("upscaler", "off", "GXUpscaler = off"),
                              ("sharpness", 60, "GXUpscaleSharpness = 60"),
                              ("shadow_map", True, "GXShadowMap = on"), ("shadow_map", False, "GXShadowMap = off"),
                              ("leaf_edges", False, "GXAlphaToCoverage = no"),
                              ("leaf_edges", True, "GXAlphaToCoverage = yes")):
        cd.set_graphics(self.user, what, value, running=quiet)
        self.assertIn(line, self.read_extras().splitlines())
        self.assertEqual(cd.graphics_settings(self.user)[what], value)

def test_the_first_upscaler_click_sets_a_level(self):
    cd.set_graphics(self.user, "upscaler", "fsr1", running=quiet)
    self.assertEqual(self.read_extras(), "GXUpscaleQuality = quality\r\nGXUpscaler = fsr1\r\n")
    self.extras("GXUpscaleQuality = custom\r\nGXRenderScale = 45\r\nGXUpscaler = off\r\n")
    g = cd.graphics_settings(self.user)
    self.assertEqual((g["upscale_level"], g["upscale_percent"]), ("custom", 45))
    cd.set_graphics(self.user, "upscaler", "bilinear", running=quiet)
    self.assertEqual(self.read_extras(), "GXUpscaleQuality = quality\r\nGXRenderScale = 45\r\nGXUpscaler = bilinear\r\n")
    cd.set_graphics(self.user, "upscale_level", "ultra", running=quiet)
    cd.set_graphics(self.user, "upscaler", "fsr1", running=quiet)
    self.assertIn("GXUpscaleQuality = ultra", self.read_extras().splitlines())     # a chosen level is kept

def test_extras_odd_values_are_read_as_the_game_reads_them(self):
    self.extras("GXUpscaler = DLSS\r\nGXUpscaleQuality = Performance\r\nGXUpscaleSharpness = 250\r\n"
                "GXShadowMap = YES\r\nGXAlphaToCoverage = maybe\r\nGXRemastered = 1\r\n")
    g = cd.graphics_settings(self.user)
    self.assertEqual((g["upscaler"], g["upscaler_asked"], g["upscale_level"], g["upscale_percent"], g["sharpness"],
                      g["shadow_map"], g["leaf_edges"]), ("off", "dlss", "performance", 50, 100, True, False))
    for text, want in (("abc", 20), ("35", 35), ("-4", 0)):
        self.extras(f"GXUpscaleSharpness = {text}\r\n")
        self.assertEqual(cd.graphics_settings(self.user)["sharpness"], want)
    self.extras("GXUpscaler = DLSS\r\nGXRemastered = 1\r\n")
    cd.set_graphics(self.user, "upscaler", "off", running=quiet)
    self.assertEqual(self.read_extras(), "GXUpscaler = off\r\nGXRemastered = 1\r\n")

def test_extras_refusals(self):
    for what, value in (("upscaler", "dlss"), ("upscaler", "FSR1"), ("upscale_level", "custom"), ("sharpness", 35),
                        ("sharpness", True), ("shadow_map", "on"), ("leaf_edges", 1), ("remastered", True),
                        ("framegen", 2)):
        with self.assertRaises(cd.DeskError):
            cd.set_graphics(self.user, what, value, running=quiet)
    with self.assertRaisesRegex(cd.DeskError, cd.CLOSE_FIRST):
        cd.set_graphics(self.user, "shadow_map", True, running=lambda: True)
    self.assertFalse(os.path.exists(os.path.join(self.user, "GXGraphics.ini")))

def test_each_round_keeps_to_its_own_file(self):
    self.options("Resolution = 2560 1600\r\n")
    cd.set_graphics(self.user, "trees", False, running=quiet)
    self.assertFalse(os.path.exists(os.path.join(self.user, "GXGraphics.ini")))
    before = self.read()
    cd.set_graphics(self.user, "sharpness", 40, running=quiet)
    self.assertEqual(self.read(), before)
```

- [ ] **Step 3: Run.** Expected: FAIL (`KeyError: 'upscaler'`).
- [ ] **Step 4: Implement** as the Interfaces block says.
- [ ] **Step 5: Run the launcher tests.** Expected: all pass (113 before, plus six).
- [ ] **Step 6: Commit** `Field Desk: upscaler, shadow map and leaf edges from GXGraphics.ini`.

### Task 2: The "Speed and extras" group on the page, and the doc

**Files:**
- Modify: `tools/chaos_desk_app/ui/app.js` (`drawGraphics`), `ui/index.html`, `ui/style.css`, `ui/sample.js`,
  `docs/chaos-desk.md`, `tests/test_chaos_desk_app.py`
- Create: `previews/field-desk-graphics-extras.png`

**Interfaces:**
- Consumes: the Task 1 keys in `state.graphics`; `Api.set_graphics(what, value)` unchanged.

The group, after Water and ground (spec, "The rows"):

- **Upscaler**: buttons Off / Simple / FSR (`off` / `bilinear` / `fsr1`). Line: "Draws the 3D world smaller and
  stretches it: more FPS, a softer picture. The bars and text stay sharp." With `upscaler_asked` not empty the line
  starts "Off (this build cannot run <name>)."
- **Upscale level**: dropdown Full size (100 %) / Quality (67 %) / Balanced (59 %) / Performance (50 %) /
  Fastest (33 %); with `upscale_level` = `custom` a disabled selected entry "Custom (NN %)".
- **Upscale sharpness**: dropdown of `choices.sharpness`; a value outside them is added as "now NN".
- Level and sharpness are disabled with "Pick an upscaler first" while `upscaler` is `off`.
- **Sun shadow map**: switch; disabled with "New renderer only" while `renderer` is `classic`. Line: "Needs a game
  restart."
- **Smooth leaf and fence edges**: switch; disabled with "New renderer and Smooth edges 2x or more" while `renderer`
  is `classic` or `smooth` is 0.
- `sample.js`: the five keys at the game's defaults, the three `choices`, and `set_graphics` handling for them
  (the sample also sets `upscale_level` to `quality` when the upscaler is switched on from `custom`).

- [ ] **Step 1: One Api test** in `tests/test_chaos_desk_app.py`:

```python
def test_extras_reach_the_state_through_set_graphics(self):
    s = self.api.set_graphics("upscaler", "fsr1")["graphics"]
    self.assertEqual((s["upscaler"], s["upscale_level"], s["upscale_percent"]), ("fsr1", "quality", 67))
    self.assertEqual(self.api.set_graphics("upscaler", "dlss")["message"], "That is not a graphics choice.")
```

  Expected: PASS at once if Task 1 is in (the Api passes the block through); if it fails, fix the Api, not the test.
- [ ] **Step 2: Add the sample data and the group.**
- [ ] **Step 3: Open `ui/index.html` in a browser.** Expected: the group draws; Upscaler FSR enables the two
  dropdowns and the level shows Quality (67 %); New renderer Classic greys the two switches; no console error.
- [ ] **Step 4: Save a screenshot** to `previews/field-desk-graphics-extras.png`.
- [ ] **Step 5: `docs/chaos-desk.md`**: under the Graphics box section add "Speed and extras (round two)": the file,
  the five rows and their texts, what is left out and why (remastered look not drawn yet, frame generation and Reflex
  not in this build), "page checked with sample data only", and the spec's four user checks.
- [ ] **Step 6: Run the launcher tests.** Expected: all pass.
- [ ] **Step 7: Commit** `Field Desk: a Speed and extras group in the Graphics box`.

After Task 2: tell the user it is built and not seen in the real window or the game, and give them the four checks.
